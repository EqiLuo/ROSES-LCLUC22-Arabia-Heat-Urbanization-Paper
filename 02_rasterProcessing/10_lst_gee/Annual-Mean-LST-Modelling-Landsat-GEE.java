//------------------------ 1. CONFIGURATION ------------------------//
// Study period and area definition
var startDate = '1999-01-01';
var endDate = '2001-12-31';
var boundary = Bahrain;
var base = lcluc_mask;

// LST threshold values (Kelvin)
var stThMin = ee.Number(-20 + 273.15);  // -20°C in Kelvin
var stThMax = ee.Number(80 + 273.15);  // 80°C in Kelvin

// Outlier removal configuration
var additional_cloud_filter = true;  // Enable outlier removal

//------------------- 2. DEFINE ALL FUNCTIONS FIRST ---------------//
// Scale thermal band and apply LST thresholds
function applyScaleFactors(image) {
  var thermalBand = image.select('ST_B6')
    .multiply(0.00341802)
    .add(149.0);
    
  return image
    .addBands(thermalBand, null, true);
}

// apply basic LST thresholds
function applyThreshold(image) {
  var lstMask = image.select('ST_B6').gte(stThMin)
    .and(image.select('ST_B6').lte(stThMax));
  
  return image
    .updateMask(lstMask);
}

// Cloud masking
function cloudMask(image) {
  var qa = image.select('QA_PIXEL');
  var cloudShadowBitmask = (1 << 3);  // cloud shadow
  var cloudBitmask = (1 << 4);  // cloud
  
  var mask = qa.bitwiseAnd(cloudShadowBitmask).eq(0)
    .and(qa.bitwiseAnd(cloudBitmask).eq(0));
  var saturationMask = image.select('QA_RADSAT').eq(0); // saturated pixels
  
  return image
    .updateMask(mask)
    .updateMask(saturationMask);
}

// Season metadata
function addDOY(image) {
  var doy = ee.Date(image.get('system:time_start'))
    .getRelative('day', 'year');
  return image
    .set('DOY', doy);
}

// Handle overlapping scenes
function mask_overlap(image) {
  var _next = ee.Image(image.get('match'));
  return ee.Image(image).updateMask(_next.mask().not());
}

// Define the overlap filter
var alongtrack_overlapfilter = ee.Filter.and(
  ee.Filter.equals("WRS_PATH", null, "WRS_PATH"),
  ee.Filter.greaterThan("system:time_start", null, "system:time_start"),
  ee.Filter.maxDifference(100000, "system:time_start", null, "system:time_start")
);

// Define harmonic variables function (needed for both initial and final analysis)
function addHarmonicVariables(image) {
  var doy = ee.Number(image.get('DOY')).float();
  
  // Calculate time in radians (phase-aligned to annual cycle)
  var timeRadians = doy.multiply(2 * Math.PI).divide(365.0);
  
  // Create bands for regression
  var constant = ee.Image.constant(1).float();
  var cos = ee.Image.constant(timeRadians.cos()).float();
  var sin = ee.Image.constant(timeRadians.sin()).float();
  
  return image
    .addBands(constant.rename('constant'))
    .addBands(cos.rename('cos'))
    .addBands(sin.rename('sin'))
    .copyProperties(image, ['DOY', 'system:time_start']);
}

// Define correction function for outlier removal
function correction(image) {
    // Use the already added harmonic bands
    var imageWithHarmonics = ee.Image(addHarmonicVariables(image));
    
    // Calculate predicted LST using same pattern as fittedHarmonic
    var predicted = imageWithHarmonics.select(harmonicIndependents)
        .multiply(initialCoefficients)
        .reduce('sum')
        .rename('predicted');
    
    // Get observed LST
    var observed = image.select('ST_B6');
    
    // Calculate residuals
    var residuals = observed.subtract(predicted).abs();
    
    var outlierMask = residuals.lt(hampelThreshold);
    
    return image.updateMask(outlierMask);
}

//------------------- 3. DATA LOADING AND INITIAL PREPROCESSING ---------------//
// Load and preprocess Landsat data
var ls5_2000 = ee.ImageCollection('LANDSAT/LT05/C02/T1_L2')
    .filterBounds(boundary)
    .select(['ST_B6', 'QA_PIXEL', 'QA_RADSAT'])
    .filterDate(startDate, endDate)
    .map(applyScaleFactors)
    .map(cloudMask)
    .map(applyThreshold)
    .map(addDOY);
    
// Handle overlapping scenes
var joined = ee.Join.saveBest("match", "measure", true)
    .apply(ls5_2000, ls5_2000, alongtrack_overlapfilter);

// Split into collections with and without matches
var noMatch = ee.ImageCollection(joined.filter(ee.Filter.notNull(['match']).not()));
var hasMatch = ee.ImageCollection(joined.filter(ee.Filter.notNull(['match'])));

// Apply overlap masking and combine collections
var ls5_2000_masked = hasMatch.map(mask_overlap)
    .merge(noMatch)
    .map(function(image) {
      return image.clip(boundary);
    });

//------------------- 4A. OUTLIER REMOVAL (if enabled) ---------------//
// Define variables needed for both initial and final harmonic analysis
var harmonicIndependents = ee.List(['constant', 'cos', 'sin']);
var dependent = ee.String('ST_B6');

if (additional_cloud_filter) {
    // First harmonic analysis to get coefficients for outlier detection
    var initialHarmonicTrend = ls5_2000_masked
        .map(addHarmonicVariables)
        .select(harmonicIndependents.add(dependent))
        .reduce(ee.Reducer.linearRegression({
            numX: harmonicIndependents.length(),
            numY: 1
        }));

    // Extract initial coefficients
    var initialCoefficients = initialHarmonicTrend.select('coefficients')
        .arrayProject([0])
        .arrayFlatten([harmonicIndependents]);
        
    // Calculate all residuals once
    var allResiduals = ls5_2000_masked.map(function(image) {
        // Cast the image to ensure we have an ee.Image
        var imageWithHarmonics = ee.Image(addHarmonicVariables(image));
    
        var predicted = imageWithHarmonics.select(harmonicIndependents)
           .multiply(initialCoefficients)
           .reduce('sum');
        
        return image.select('ST_B6').subtract(predicted).abs();
    });
    
    // Calculate MAD once
    var medianResidual = allResiduals.reduce(ee.Reducer.median());
    var absoluteDeviations = allResiduals.map(function(residual) {
        return residual.subtract(medianResidual).abs();
    });
    var mad = absoluteDeviations.reduce(ee.Reducer.median());
    
     // Calculate threshold once
    var hampelThreshold = mad.multiply(1.4826).multiply(3);
        
    // Remove outliers using the correction function
    ls5_2000_masked = ls5_2000_masked.map(correction);
}



//------------------- 4B. OBSERVATION COUNT ANALYSIS ---------------//
// Calculate total valid observation count
var validCount = ls5_2000_masked
  .select('ST_B6')
  .map(function(image) {
    return image.mask().rename('count');
  })
  .sum()
  .uint16()
  .clip(boundary);

//------------------- 5. FINAL HARMONIC ANALYSIS ---------------//
// Add harmonic variables to cleaned dataset
var ls5_harmonics = ls5_2000_masked.map(addHarmonicVariables);

// Perform final harmonic regression
var harmonicTrend = ls5_harmonics
    .select(harmonicIndependents.add(dependent))
    .reduce(ee.Reducer.linearRegression({
        numX: harmonicIndependents.length(),
        numY: 1
    }));

// Extract final coefficients
var coefficients = harmonicTrend.select('coefficients')
    .arrayProject([0])
    .arrayFlatten([harmonicIndependents]);

// Calculate fitted values
var fittedHarmonic = ls5_harmonics.map(function(image) {
    var fitted = image.select(harmonicIndependents)
        .multiply(coefficients)
        .reduce('sum')
        .rename('fitted');
        
    // Calculate squared error
    var error = image.select('ST_B6')
        .subtract(fitted)
        .pow(2)
        .rename('error');
    
    return image
        .addBands(fitted)
        .addBands(error)
        .set('doy_number', image.get('DOY'));
});

// Extract the Mean Fitted Annual LST, i.e., the constant
var meanFittedLST = coefficients.select('constant');

// Calculate RMSE
var rmse = fittedHarmonic.select('error')
    .reduce(ee.Reducer.mean())
    .sqrt()
    .multiply(100) // keep three decimal precision  
    .uint16();

// //------------------- 6. VISUALIZATION ---------------//
// var LSTVisualization = {
//     min: 285,
//     max: 320,
//     palette: ['0404ff', 'fff700', 'ff0000']
// };

// // Add results to map
// Map.addLayer(meanFittedLST, LSTVisualization, 'Mean LST 2000 Kelvin');


// var rmseVisualization = {
//     min: 0,
//     max: 1000,  // Adjust based on your RMSE values since it's multiplied by 100
//     palette: ['green', 'yellow', 'red']  // Low to high error
// };

// Map.addLayer(rmse, rmseVisualization, 'RMSE');


// //-------------Step 7: Organize and Reproject the output-------------------


// Get the projection and transform from reference raster
var referenceProjection = base.projection();
var referenceScale = referenceProjection.nominalScale();

// Reproject to match reference raster's grid
var meanFittedLST = meanFittedLST.reproject({
  crs: referenceProjection,
  scale: referenceScale
});

var rmse = rmse.reproject({
  crs: referenceProjection,
  scale: referenceScale
});

var counts =validCount.reproject({
  crs: referenceProjection,
  scale: referenceScale
});



//--------------------Step 5: Exporting the LST map-----------------------
// TO GOOGLE DRIVE

// Define a nodata value and replace masked pixels with it using "unmask".
// Set the "sameFootprint" parameter as "false" to include pixels outside of the
// image geometry in the unmasking operation.
var noDataVal = -99999;

var meanFittedLST = meanFittedLST.unmask({
  value: noDataVal, 
  sameFootprint: false
});

var rmse = rmse.unmask({
  value: noDataVal, 
  sameFootprint: false
});

var counts = counts.unmask({
  value: noDataVal, 
  sameFootprint: false
});

// Use the "noData" key in the "formatOptions" parameter to set the nodata value
// (GeoTIFF format only).

// Export MALST
Export.image.toDrive({
    image: meanFittedLST,
    description: 'MALST_2000_BAH',
    folder: 'GEE_Exports_LST',
    region: base.geometry().bounds(),
    scale: referenceScale,
    maxPixels: 1e13,
    fileFormat: 'GeoTIFF',
    formatOptions: {
    noData: noDataVal
  }
});

// Export RMSE
Export.image.toDrive({
    image: rmse,
    description: 'RMSE_2000_BAH',
    folder: 'GEE_Exports_LST_RMSE',
    region: base.geometry().bounds(),
    scale: referenceScale,
    maxPixels: 1e13,
    fileFormat: 'GeoTIFF',
    formatOptions: {
    noData: noDataVal
  }
});

// Export observation counts
Export.image.toDrive({
    image: counts,
    description: 'ObsCount_2000_BAH',
    folder: 'GEE_Exports_LST_COUNT',
    region: base.geometry().bounds(),
    scale: referenceScale,
    maxPixels: 1e13,
    fileFormat: 'GeoTIFF',
    formatOptions: {
    noData: noDataVal
  }
});
