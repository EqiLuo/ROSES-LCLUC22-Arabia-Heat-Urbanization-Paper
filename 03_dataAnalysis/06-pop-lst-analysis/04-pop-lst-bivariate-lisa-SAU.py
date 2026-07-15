"""
BiLISA (Bivariate Local Indicators of Spatial Association) Analysis Script
---------------------------------------------------------------------------
This script processes multiple spatial tiles to analyze the relationship between population 
change and land surface temperature (LST) change in the Arabian Peninsula from 2000-2020.

The BiLISA analysis identifies statistically significant spatial clusters and outliers 
in the relationship between these two variables. This helps detect areas where:
- High population growth correlates with high temperature increases (High-High)
- Low population growth correlates with low temperature changes (Low-Low)
- Areas with contrasting patterns (High-Low or Low-High spatial outliers)

The script:
1. Finds all NetCDF tiles in the specified directory
2. For each tile, calculates population and LST changes between 2000-2020
3. Applies spatial statistics to identify significant spatial associations
4. Exports results as TIF files for visualization in GIS software

Output classification:
- 1: High-High (hot spots)
- 2: Low-Low (cold spots) 
- 3: Low-High (spatial outliers)
- 4: High-Low (spatial outliers)
- 0: Not significant

Author: Eqi Luo
Date: May 2025
"""


# Import libraries
import xarray as xr
import rioxarray as rio
import numpy as np
import os
from pysal.explore import esda
from pysal.lib import weights
from libpysal.weights import raster
import pandas as pd
import glob

def signed_log(x):
    """Log transformation that preserves sign for skewed data distributions."""
    return np.sign(x) * np.log1p(np.abs(x))

def create_weights_matrix(raster_data):
    """Create a spatial weights matrix from a raster DataArray."""
    w_surface_sp = weights.Queen.from_xarray(raster_data)
    
    w_surface_all = weights.WSP2W(
        weights.WSP(
            w_surface_sp.sparse.astype(float),
            id_order=w_surface_sp.index.tolist()
        )
    )
    w_surface_all.index = w_surface_sp.index
    
    return w_surface_all

def filter_and_prepare_data(pop_series, lst_series, weights_matrix):
    """Filter NoData and zero values, then subset weights matrix accordingly."""
    combined_mask = np.logical_and.reduce((
        pop_series.notna(),      # Remove NoData values in population
        lst_series.notna(),      # Remove NoData values in LST
        pop_series != 0          # Remove zero population change areas
    ))
    
    pop_filtered = pop_series[combined_mask]
    lst_filtered = lst_series[combined_mask]
    
    w_subset = weights.w_subset(weights_matrix, pop_filtered.index)
    w_subset.index = pop_filtered.index
    
    return pop_filtered, lst_filtered, w_subset

def process_tile(netcdf_fn, output_fn):
    """Process a single NetCDF tile and generate BiLISA output."""
    print(f"Processing: {netcdf_fn}")
    
    try:
        # 1. Load input NetCDF data
        ds = xr.open_dataset(netcdf_fn)
        
        # 2. Calculate change values between 2000-2020
        pop_2000 = ds['population'].sel(time=2000)
        pop_2020 = ds['population'].sel(time=2020)
        lst_2000 = ds['lst'].sel(time=2000)
        lst_2020 = ds['lst'].sel(time=2020)
        
        # Calculate change
        pop_change = pop_2020 - pop_2000
        lst_change = lst_2020 - lst_2000
        
        # 3. Coarsen resolution to reduce computational load
        factor = 2  # Default 30m → 60m resolution
        pop_change = pop_change.coarsen(x=factor, y=factor, boundary='pad').sum()
        lst_change = lst_change.coarsen(x=factor, y=factor, boundary='pad').mean()
        
        # Save template for potential empty output
        template = pop_change.copy()
        
        # 4. Create spatial weights matrix using Queen contiguity
        w_surface_all = create_weights_matrix(pop_change)
        
        # 5. Convert DataArrays to Series format for statistical analysis
        pop_values = pop_change.to_series()
        lst_values = lst_change.to_series()
        
        # 6. Filter out NoData and zero values (keeping your original criteria)
        pop_values_filtered, lst_values_filtered, w_surface = filter_and_prepare_data(
            pop_values, lst_values, w_surface_all
        )
        
        # Check if we have any valid data after filtering
        if len(pop_values_filtered) == 0:
            print(f"No valid data after filtering for tile {netcdf_fn}. Creating empty output.")
            # Create empty output
            empty_result = template.copy()
            empty_result.values[:] = np.nan
            empty_result.rio.write_crs("EPSG:4326", inplace=True)
            empty_result.rio.write_nodata(np.nan, encoded=True, inplace=True)
            empty_result.rio.to_raster(output_fn, compress="DEFLATE")
            print(f"Created empty result file: {output_fn}")
            return
        
        # 7. Apply log transformation to population data to handle skewness
        pop_transformed = signed_log(pop_values_filtered)
        
        # 8. Standardize variables (z-score normalization)
        # Handle cases of zero standard deviation
        pop_std = pop_transformed.std()
        lst_std = lst_values_filtered.std()
        
        if pop_std == 0 or lst_std == 0 or np.isnan(pop_std) or np.isnan(lst_std):
            print(f"Warning: Zero or NaN standard deviation in data for tile {netcdf_fn}. Creating empty output.")
            # Create empty output
            empty_result = template.copy()
            empty_result.values[:] = np.nan
            empty_result.rio.write_crs("EPSG:4326", inplace=True)
            empty_result.rio.write_nodata(np.nan, encoded=True, inplace=True)
            empty_result.rio.to_raster(output_fn, compress="DEFLATE")
            print(f"Created empty result file: {output_fn}")
            return
            
        pop_z = (pop_transformed - pop_transformed.mean()) / pop_std
        lst_z = (lst_values_filtered - lst_values_filtered.mean()) / lst_std
        
        # Ensure correct data type for LISA calculation
        pop_z = pop_z.astype(np.float64)
        lst_z = lst_z.astype(np.float64)
        
        # 9. Calculate bivariate local Moran's I
        sig_level = 0.05  # 95% confidence level for significance testing
        bv_lisa = esda.moran.Moran_Local_BV(
            pop_z,              # x variable (standardized population change)
            lst_z,              # y variable (standardized LST change)
            w_surface,          # spatial weights
            n_jobs=-1           # use all available cores for parallel processing
        )
        
        # 10. Create a Series for significant clusters
        sig_bv = pd.Series(
            bv_lisa.q * (bv_lisa.p_sim <= sig_level),
            index=pop_z.index,
        )
        
        # 11. Convert results to spatial format for export
        lisa_da = raster.w2da(
            sig_bv,
            w_surface,
        ).rio.write_crs("EPSG:4326")  # Set coordinate reference system to WGS84
        
        # 12. Prepare and export LISA results
        lisa_da = lisa_da.astype('float32')
        lisa_da = lisa_da.where(lisa_da != -1, np.nan)
        lisa_da.rio.write_nodata(np.nan, encoded=True, inplace=True)
        lisa_da.rio.to_raster(
            output_fn, 
            compress="DEFLATE"
        )
        
        print(f"Successfully exported: {output_fn}")
        
    except Exception as e:
        print(f"Error processing tile {netcdf_fn}: {str(e)}")
        # Create empty output to maintain file structure
        try:
            # If we got to the point of having template defined
            if 'template' in locals():
                empty_result = template.copy()
                empty_result.values[:] = np.nan
                empty_result.rio.write_crs("EPSG:4326", inplace=True)
                empty_result.rio.write_nodata(np.nan, encoded=True, inplace=True)
                empty_result.rio.to_raster(output_fn, compress="DEFLATE")
                print(f"Created empty result file: {output_fn}")
            else:
                # If error occurred before template was created
                ds = xr.open_dataset(netcdf_fn)
                pop_change = ds['population'].sel(time=2020) - ds['population'].sel(time=2000)
                pop_change = pop_change.coarsen(x=factor, y=factor, boundary='pad').sum()
                empty_result = pop_change.copy()
                empty_result.values[:] = np.nan
                empty_result.rio.write_crs("EPSG:4326", inplace=True)
                empty_result.rio.write_nodata(np.nan, encoded=True, inplace=True)
                empty_result.rio.to_raster(output_fn, compress="DEFLATE")
                print(f"Created empty result file: {output_fn}")
        except Exception as inner_e:
            print(f"Could not create empty result file for {netcdf_fn}: {str(inner_e)}")

# Main
if __name__ == "__main__":
    # Define input and output directories
    input_dir = '/home/m63q478/00-code/ROSES-LCLUC22-Arabia/03_dataAnalysis/input/02_raster/01-Country-level/SAU/sau_tiles/'
    output_dir = '/home/m63q478/00-code/ROSES-LCLUC22-Arabia/03_dataAnalysis/input/02_raster/01-Country-level/SAU/sau_tiles/BiLISA-60m/'
    
    # Create output directory if it doesn't exist
    os.makedirs(output_dir, exist_ok=True)
    
    # Find all NetCDF files matching the tile pattern
    tile_pattern = os.path.join(input_dir, "*_tile_*_*.nc")
    tile_files = glob.glob(tile_pattern)
    
    print(f"Found {len(tile_files)} tile files to process")
    
    # Process each tile
    for tile_file in tile_files:
        # Extract tile info from filename
        basename = os.path.basename(tile_file)
        tile_info = os.path.splitext(basename)[0]  # Remove .nc extension
        
        # Create output filename
        output_filename = f"{tile_info}-BiLISA-2025-60m.tif"
        output_path = os.path.join(output_dir, output_filename)
        
        # Process the tile
        process_tile(tile_file, output_path)
        print(f"Completed processing {basename}")
    
    print("All tiles processed successfully!")