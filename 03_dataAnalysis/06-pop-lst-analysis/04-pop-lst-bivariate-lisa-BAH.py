# Import libraries
import xarray as xr
import rioxarray as rio
import numpy as np
import os
from pysal.explore import esda
from pysal.lib import weights
from libpysal.weights import raster
import pandas as pd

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

# Main
if __name__ == "__main__":
    
    # Define input/output file paths
    netcdf_fn = '/home/m63q478/00-code/ROSES-LCLUC22-Arabia/03_dataAnalysis/input/02_raster/01-Country-level/BAH/input-var-BAH-outliers-removed.nc'  # Your netCDF file path
    output_fn = '/home/m63q478/00-code/ROSES-LCLUC22-Arabia/03_dataAnalysis/input/02_raster/01-Country-level/BAH/BAH-BiLISA-2025-60m.tif'  # Update with your desired output path
    
    # 1. Load input NetCDF data
    ds = xr.open_dataset(netcdf_fn)
    
    # 2. Calculate change values between 2000-2020
    # Extract population data for years 2000 and 2020
    pop_2000 = ds['population'].sel(time=2000)
    pop_2020 = ds['population'].sel(time=2020)
    
    # Extract LST data for years 2000 and 2020
    lst_2000 = ds['lst'].sel(time=2000)
    lst_2020 = ds['lst'].sel(time=2020)
    
    # Calculate change
    pop_change = pop_2020 - pop_2000
    lst_change = lst_2020 - lst_2000
    
    # 3. Optional: Crop to specific extent
    # Uncomment if needed
    # x_min, x_max = 54.8656766, 55.8298603
    # y_min, y_max = 24.7672000, 25.6377066
    # pop_change = pop_change.sel(x=slice(x_min, x_max), y=slice(y_max, y_min))
    # lst_change = lst_change.sel(x=slice(x_min, x_max), y=slice(y_max, y_min))
    
    # 4. Optional: Coarsen resolution to reduce computational load
    # Uncomment if needed
    factor = 2  # Default 30m → 60m resolution
    pop_change = pop_change.coarsen(x=factor, y=factor, boundary='trim').sum()
    lst_change = lst_change.coarsen(x=factor, y=factor, boundary='trim').mean()
    
    # 5. Create spatial weights matrix using Queen contiguity
    w_surface_all = create_weights_matrix(pop_change)
    
    # 6. Convert DataArrays to Series format for statistical analysis
    pop_values = pop_change.to_series()
    lst_values = lst_change.to_series()
    
    # 7. Filter out NoData and zero values
    pop_values_filtered, lst_values_filtered, w_surface = filter_and_prepare_data(
        pop_values, lst_values, w_surface_all
    )
    
    # 8. Apply log transformation to population data to handle skewness
    pop_transformed = signed_log(pop_values_filtered)
    
    # 9. Standardize variables (z-score normalization)
    pop_z = (pop_transformed - pop_transformed.mean()) / pop_transformed.std()
    lst_z = (lst_values_filtered - lst_values_filtered.mean()) / lst_values_filtered.std()
    
    # Ensure correct data type for LISA calculation
    pop_z = pop_z.astype(np.float64)
    lst_z = lst_z.astype(np.float64)
    
    # 10. Calculate bivariate local Moran's I
    sig_level = 0.05  # 95% confidence level for significance testing
    bv_lisa = esda.moran.Moran_Local_BV(
        pop_z,              # x variable (standardized population change)
        lst_z,              # y variable (standardized LST change)
        w_surface,          # spatial weights
        n_jobs=-1           # use all available cores for parallel processing
    )
    
    # 11. Create a Series for significant clusters
    sig_bv = pd.Series(
        bv_lisa.q * (bv_lisa.p_sim <= sig_level),
        index=pop_z.index,
    )
    
    # 12. Convert results to spatial format for export
    lisa_da = raster.w2da(
        sig_bv,
        w_surface,
    ).rio.write_crs("EPSG:4326")  # Set coordinate reference system to WGS84
    
    # 13. Prepare and export LISA results
    lisa_da = lisa_da.astype('float32')
    lisa_da = lisa_da.where(lisa_da != -1, np.nan)
    lisa_da.rio.write_nodata(np.nan, encoded=True, inplace=True)
    lisa_da.rio.to_raster(
        output_fn, 
        compress="DEFLATE"
    )