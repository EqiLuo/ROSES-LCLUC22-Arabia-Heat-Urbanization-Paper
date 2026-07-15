import xarray as xr
import rioxarray
import numpy as np
from pathlib import Path

# Define input data paths
data_paths = {
    'population': '/home/m63q478/00_code/ROSES-LCLUC22-Arabia/03_dataAnalysis/input/02_raster/01_ocean_masked/GHSPOP-ArabianPeninsula-2000.tif',
    'lst': '/home/m63q478/00_code/ROSES-LCLUC22-Arabia/03_dataAnalysis/input/02_raster/01_ocean_masked/Mean-Annual-LST-ArabianPeninsula-2000.tif',
    'lst_rmse': '/home/m63q478/00_code/ROSES-LCLUC22-Arabia/03_dataAnalysis/input/02_raster/01_ocean_masked/RMSE-ArabianPeninsula-2000.tif',
    'lst_count': '/home/m63q478/00_code/ROSES-LCLUC22-Arabia/03_dataAnalysis/input/02_raster/01_ocean_masked/ObsCount-ArabianPeninsula-2000.tif',
    'lulc': '/home/m63q478/00_code/ROSES-LCLUC22-Arabia/03_dataAnalysis/input/02_raster/01_ocean_masked/GLAD-LCLU-ArabianPeninsula-2000.tif',
    'focus_area': '/home/m63q478/00_code/ROSES-LCLUC22-Arabia/03_dataAnalysis/input/02_raster/00_keyarea_masked/FocusArea-ArabianPeninsula.tif'
}

# Process each variable
year_data = {}
for var_name, file_path in data_paths.items():
    print(f"Processing {var_name}...")
    
    # Load data
    da = rioxarray.open_rasterio(file_path)
    
    # Drop band dimension if it exists
    if 'band' in da.dims:
        da = da.squeeze('band')
    
    # Add time dimension
    da = da.expand_dims(time=[2000])
    
    # Store in dictionary
    year_data[var_name] = da

# Create dataset
dataset = xr.Dataset(year_data)
dataset = dataset.drop_vars(['band'])

# # Apply temperature thresholds to LST data
# MIN_KELVIN = -20 + 273.15  # -20°C in Kelvin
# MAX_KELVIN = 80 + 273.15   # 80°C in Kelvin
# dataset['lst'] = dataset.lst.where(
#     (dataset.lst >= MIN_KELVIN) & (dataset.lst <= MAX_KELVIN),
#     np.nan
# )

# Convert all nodata to NaN and change to float32
for var in dataset.data_vars:
    # Replace fill values with NaN
    fill_value = dataset[var].attrs.get('_FillValue', None)
    if fill_value is not None:
        dataset[var] = dataset[var].where(dataset[var] != fill_value, np.nan)
    
    # Convert to float32
    dataset[var] = dataset[var].astype('float32')

# Create masked version using focus area
masked_dataset = dataset.where(dataset.focus_area == 1.0)

# Save the dataset with compression
encoding = {var: {'zlib': True, 'complevel': 5} for var in dataset.data_vars}

masked_dataset.to_netcdf('/home/m63q478/00_code/ROSES-LCLUC22-Arabia/03_dataAnalysis/input/02_raster/01_ocean_masked/output/arabia_variables_keyarea_2000.nc', encoding=encoding)
dataset.to_netcdf('/home/m63q478/00_code/ROSES-LCLUC22-Arabia/03_dataAnalysis/input/02_raster/01_ocean_masked/output/arabia_variables_updated_2000.nc', encoding=encoding)
