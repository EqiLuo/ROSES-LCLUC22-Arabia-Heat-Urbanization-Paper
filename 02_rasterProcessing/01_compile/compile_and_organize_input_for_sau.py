"""
Process geospatial raster files for Saudi Arabia, combine them into xarray datasets,
and save as netCDF files with standardized data types and fill values.
"""

# Import required libraries
import xarray as xr
import rioxarray
import numpy as np
from pathlib import Path

def filter_lst_outliers_by_lclu(ds, lclu_var='lulc', lst_var='lst', k=3):
    """
    Create a filtered version of the dataset with LST outliers removed
    
    Parameters:
    -----------
    ds : xarray.Dataset
        The dataset containing LCLU and LST change variables
    lclu_var : str
        Name of the LCLU variable
    lst_var : str
        Name of the LST variable
    k : float
        Factor to multiply IQR by for determining bounds
    
    Returns:
    --------
    xarray.Dataset
        Dataset with filtered LST change variable
    """
    # LCLU classification codes
    lclu_code = {
        1: 'Built-up',
        2: 'Cropland',
        3: 'Vegetation',
        4: 'Barren',
        5: 'Water'
    }
    
    # Create a copy of the dataset for the filtered result
    filtered_ds = ds.copy(deep=True)
    
    # For each LCLU code in our dictionary, calculate IQR bounds and filter outliers
    for code in lclu_code.keys():
        # Extract data for this code
        code_mask = (ds[lclu_var] == code)
        code_data = ds[lst_var].where(code_mask)
        
        # Skip if no data for this code
        if code_data.count().item() == 0:
            continue
        
        # Calculate quantiles for this LCLU code
        Q1 = code_data.quantile(0.25)
        Q3 = code_data.quantile(0.75)
        IQR = Q3 - Q1
        
        # Calculate bounds
        lower_bound = Q1 - k * IQR
        upper_bound = Q3 + k * IQR
        
        # Create outlier mask for this code
        outlier_mask = (code_mask & 
                       ((ds[lst_var] < lower_bound) | 
                        (ds[lst_var] > upper_bound)))
        
        # Replace outliers with NaN for this code
        filtered_ds[lst_var] = filtered_ds[lst_var].where(~outlier_mask, np.nan)
    
    return filtered_ds

if __name__ == "__main__":
    # Define the path to the data directory
    data_dir = Path('/home/m63q478/00-code/ROSES-LCLUC22-Arabia/03_dataAnalysis/input/02_raster/01-Country-level/SAU')
    
    # =================== 2000 DATA PROCESSING ===================
    print("Processing data for the year 2000...")
    
    # Define input data paths for 2000 (excluding lst_rmse and lst_count)
    data_paths_2000 = {
        'population': 'ghs_pop_2000_SAU.tif',
        'lulc': 'GLCLU_2000_SAU.tif',
        'lst': 'Mean_Annual_LST_2000_SAU.tif'
    }
    
    # Initialize dictionary to store DataArrays for 2000
    year_data_2000 = {}
    
    # Process each variable for 2000
    for var_name, file_name in data_paths_2000.items():
        file_path = data_dir / file_name
        print(f"Processing {var_name} for 2000...")
        da = rioxarray.open_rasterio(file_path)
        year_data_2000[var_name] = da
        print(f"  - Data type: {da.dtype}")
        print(f"  - Fill value: {da._FillValue if '_FillValue' in da.attrs else 'Not specified'}")
        print()
    
    # Create dataset for 2000
    dataset_2000 = xr.Dataset(year_data_2000)
    dataset_2000 = dataset_2000.rename({'band': 'time'})
    dataset_2000 = dataset_2000.assign_coords(time=[2000])
    
    # =================== 2020 DATA PROCESSING ===================
    print("\nProcessing data for the year 2020...")
    
    # Define input data paths for 2020 (excluding lst_rmse and lst_count)
    data_paths_2020 = {
        'population': 'ghs_pop_2020_SAU.tif',
        'lulc': 'GLCLU_2020_SAU.tif',
        'lst': 'Mean_Annual_LST_2020_SAU.tif'
    }
    
    # Initialize dictionary to store DataArrays for 2020
    year_data_2020 = {}
    
    # Process each variable for 2020
    for var_name, file_name in data_paths_2020.items():
        file_path = data_dir / file_name
        print(f"Processing {var_name} for 2020...")
        da = rioxarray.open_rasterio(file_path)
        year_data_2020[var_name] = da
        print(f"  - Data type: {da.dtype}")
        print(f"  - Fill value: {da._FillValue if '_FillValue' in da.attrs else 'Not specified'}")
        print()
    
    # Create dataset for 2020
    dataset_2020 = xr.Dataset(year_data_2020)
    dataset_2020 = dataset_2020.rename({'band': 'time'})
    dataset_2020 = dataset_2020.assign_coords(time=[2020])
    
    # =================== COMBINE DATASETS ===================
    print("\nCombining datasets along time dimension...")
    SAU = xr.concat([dataset_2000, dataset_2020], dim='time')
    
    # =================== STANDARDIZE DATA TYPES AND FILL VALUES ===================
    print("\nStandardizing data types and fill values...")
    
    # Process each variable to standardize fill values and data types
    for var_name in SAU.data_vars:
        # Get current DataArray
        da = SAU[var_name]
        
        # Check if _FillValue exists and is not already NaN
        if '_FillValue' in da.attrs and not np.isnan(da.attrs['_FillValue']):
            fill_value = da.attrs['_FillValue']
            da = da.where(da != fill_value)
            da.attrs['_FillValue'] = np.nan
            print(f"Converted {var_name} fill value from {fill_value} to NaN")
        
        # Convert to float32 (only if not already float32)
        if da.dtype != np.float32:
            da = da.astype(np.float32)
            print(f"Converted {var_name} dtype to float32")
        
        # Update the dataset
        SAU[var_name] = da
    
    # =================== SAVE RAW DATA ===================
    print("\nSaving raw input variables...")
    raw_output_path = data_dir / 'input-var-SAU-raw.nc'
    SAU.to_netcdf(raw_output_path)
    print(f"Saved raw data to {raw_output_path}")
    
    # =================== FILTER OUTLIERS ===================
    print("\nFiltering outliers using IQR method...")
    filtered_SAU = filter_lst_outliers_by_lclu(SAU, k=3)
    
    # =================== SAVE FILTERED DATA ===================
    print("\nSaving filtered data...")
    filtered_output_path = data_dir / 'input-var-SAU-outliers-removed.nc'
    filtered_SAU.to_netcdf(filtered_output_path)
    print(f"Processing complete!")