##################################################################################
#
#       Bivariate LISA Analysis
#       By Eqi Luo, April 2025
#
#       This script performs bivariate LISA analysis on population change and LST
#       change for the Arabian Peninsula/UAE region.
#
#       The analysis investigates the spatial relationship between population growth
#       and land surface temperature changes over a 20-year period (2000-2020).
#       Results are classified into significant hot/cold spots based on local
#       spatial autocorrelation patterns.
#       
#       The code is adopted from https://geographicdata.science/book/notebooks/07_local_autocorrelation.html
#
#       For large areas like the full UAE region, consider increasing the coarsening
#       factor (4-6) to manage computational requirements.
#
##################################################################################

# Dependencies
import pandas as pd
import rioxarray
import xarray
from pysal.explore import esda
from pysal.lib import weights
from libpysal.weights import raster
import numpy as np

def signed_log(x):
    """Log transformation that preserves sign for skewed data distributions.
    
    This transformation is particularly useful for population change data that
    may have both positive and negative values with a skewed distribution.
    
    Parameters:
    -----------
    x : array-like
        Input data array, typically population change values
        
    Returns:
    --------
    array-like
        Transformed values maintaining original sign: sign(x) * log(1 + |x|)
    """
    return np.sign(x) * np.log1p(np.abs(x))

def create_weights_matrix(raster_data):
    """Create a spatial weights matrix from a raster DataArray.
    
    Constructs a Queen contiguity weights matrix where neighbors share 
    at least one vertex, then converts it to the proper W format needed
    for spatial analysis.
    
    Parameters:
    -----------
    raster_data : xarray.DataArray
        Input raster data with spatial dimensions
        
    Returns:
    --------
    pysal.lib.weights.W
        Spatial weights matrix in W format with indices matching the input raster
    """
    # Create initial spatial weights with Queen contiguity
    w_surface_sp = weights.Queen.from_xarray(raster_data)
    
    # Convert to proper W object required for LISA analysis
    w_surface_all = weights.WSP2W(
        weights.WSP(
            w_surface_sp.sparse.astype(float),
            id_order=w_surface_sp.index.tolist()
        )
    )
    w_surface_all.index = w_surface_sp.index
    
    return w_surface_all

def filter_and_prepare_data(pop_series, lst_series, weights_matrix):
    """Filter NoData and zero values, then subset weights matrix accordingly.
    
    Creates a mask that removes:
    1. NoData values in population change
    2. NoData values in LST change
    3. Zero population change areas (often indicating no-population regions)
    
    Parameters:
    -----------
    pop_series : pandas.Series
        Population change data
    lst_series : pandas.Series
        LST change data
    weights_matrix : pysal.lib.weights.W
        Original spatial weights matrix
        
    Returns:
    --------
    tuple
        (filtered_pop_series, filtered_lst_series, filtered_weights_matrix)
    """
    # Create combined mask for valid data points
    combined_mask = np.logical_and.reduce((
        pop_series.notna(),      # Remove NoData values in population
        lst_series.notna(),      # Remove NoData values in LST
        pop_series != 0          # Remove zero population change areas
    ))
    
    # Apply mask to data series
    pop_filtered = pop_series[combined_mask]
    lst_filtered = lst_series[combined_mask]
    
    # Subset weights matrix to match filtered data
    w_subset = weights.w_subset(weights_matrix, pop_filtered.index)
    w_subset.index = pop_filtered.index
    
    return pop_filtered, lst_filtered, w_subset

# Main
if __name__ == "__main__":
    
    # Define input/output file paths
    lst_fn = '/home/m63q478/00-code/ROSES-LCLUC22-Arabia/03_dataAnalysis/input/02_raster/00-UAE-Trial/LST_Change_2000_2020_UAE.tif'
    pop_fn = '/home/m63q478/00-code/ROSES-LCLUC22-Arabia/03_dataAnalysis/input/02_raster/00-UAE-Trial/Population_Change_2000_2020_UAE.tif'
    output_fn = '/home/m63q478/00-code/ROSES-LCLUC22-Arabia/03_dataAnalysis/input/02_raster/00-UAE-Trial/UAE-BiLISA-2025-30m.tif'
    
    # 1. Load input GeoTIFF data
    # Both files should contain change values between 2000-2020
    pop = rioxarray.open_rasterio(pop_fn)
    lst = rioxarray.open_rasterio(lst_fn)
    
    # 2. Optional: Crop to specific extent
    # This section can be uncommented to focus on a smaller region
    # Current values for Dubai area: (y: 3482, x: 3856)
    # x_min, x_max = 54.8656766, 55.8298603
    # y_min, y_max = 24.7672000, 25.6377066
    # pop = pop.sel(x=slice(x_min, x_max), y=slice(y_max, y_min))
    # lst = lst.sel(x=slice(x_min, x_max), y=slice(y_max, y_min))
    
    # 3. Coarsen resolution to reduce computational load
    # For full UAE (y: 13752, x: 19930), consider factor=4 or factor=6
    # This reduces the matrix size from O(n²) to O((n/factor)²)
    # factor = 2  # Default 30m → 60m resolution
    # pop = pop.coarsen(x=factor, y=factor, boundary='trim').sum()  # SUM for population
    # lst = lst.coarsen(x=factor, y=factor, boundary='trim').mean()  # MEAN for temperature
    
    # 4. Create spatial weights matrix using Queen contiguity
    # This defines spatial neighbors (areas that share at least one vertex)
    w_surface_all = create_weights_matrix(pop)
    
    # 5. Convert DataArrays to Series format for statistical analysis
    pop_values = pop.to_series()
    lst_values = lst.to_series()
    
    # 6. Filter out NoData and zero values
    # This ensures we only analyze areas with valid data in both variables
    pop_values_filtered, lst_values_filtered, w_surface = filter_and_prepare_data(
        pop_values, lst_values, w_surface_all
    )
    
    # 7. Apply log transformation to population data to handle skewness
    # Population change can be highly skewed with extreme values
    pop_transformed = signed_log(pop_values_filtered)
    
    # 8. Standardize variables (z-score normalization)
    # This puts both variables on comparable scales with mean=0, std=1
    pop_z = (pop_transformed - pop_transformed.mean()) / pop_transformed.std()
    lst_z = (lst_values_filtered - lst_values_filtered.mean()) / lst_values_filtered.std()
    
    # Ensure correct data type for LISA calculation
    # PySAL functions expect float64 precision
    pop_z = pop_z.astype(np.float64)
    lst_z = lst_z.astype(np.float64)
    
    # 9. Calculate bivariate local Moran's I
    # This measures the local spatial association between:
    # - Population change at location i
    # - LST change in the neighborhood of location i
    sig_level = 0.05  # 95% confidence level for significance testing
    bv_lisa = esda.moran.Moran_Local_BV(
        pop_z,              # x variable (standardized population change)
        lst_z,              # y variable (standardized LST change)
        w_surface,          # spatial weights
        n_jobs=-1           # use all available cores for parallel processing
    )
    
    # 10. Create a Series for significant clusters
    # Quadrant values (1-4) correspond to different types of spatial association:
    # 1: High-High (hot spots) - High population change surrounded by high LST change
    # 2: Low-High - Low population change surrounded by high LST change
    # 3: Low-Low (cold spots) - Low population change surrounded by low LST change
    # 4: High-Low - High population change surrounded by low LST change
    # 0: Not significant at the specified level
    sig_bv = pd.Series(
        bv_lisa.q * (bv_lisa.p_sim <= sig_level),  # Quadrant value if significant, 0 otherwise
        index=pop_z.index,
    )
    
    # 11. Convert results to spatial format for export
    # This turns the Series back into a raster format with proper geospatial properties
    lisa_da = raster.w2da(
        sig_bv,
        w_surface,
    ).rio.write_crs("EPSG:4326")  # Set coordinate reference system to WGS84
    
    # 12. Prepare and export LISA results
    # Convert to float64 to properly handle NaN values
    lisa_da = lisa_da.astype('float32')
    
    # Replace the default Nodata value (from the BiLISA analysis the Nodata value is -1) with NaN
    lisa_da = lisa_da.where(lisa_da != -1, np.nan)
    
    # Set nodata value and export to GeoTIFF
    lisa_da.rio.write_nodata(np.nan, encoded=True, inplace=True)
    lisa_da.rio.to_raster(
        output_fn, 
        compress="DEFLATE"  # Use compression to reduce file size
    )
