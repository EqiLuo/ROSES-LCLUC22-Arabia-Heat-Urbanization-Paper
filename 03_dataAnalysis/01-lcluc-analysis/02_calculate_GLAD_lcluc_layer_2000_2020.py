########################################################################################
#
#   calculate_GLAD_lcluc_2000_2020.py
# 
#   Eqi Luo, February 2024
#
#   iterate over two directories of LCLU dataset (two different year) to calculate the 
#   LCLU change at pixel level. 
#
#   This script processes Land Cover Land Use (LCLU) change between the years 2000 and 2020 for multiple countries.
#   The input rasters are pre-classified LCLU data with pixel values representing specific land cover classes:
#   1. Built-up
#   2. Cropland
#   3. Vegetation
#   4. Barren
#   5. Water
#
#   The goal is to calculate the LCLU change matrix for each country, indicating the transition of land cover classes from 2000 to 2020.
#   The output raster will have pixel values representing these changes according to the following matrix:
#   - 11, 22, 33, 44, 55 represent no change in the respective classes.
#   - Other combinations (e.g., 12, 21, 13, etc.) indicate transitions from one class to another.
#
#   Input rasters are named following the convention: "GLCLU<year>_<CountryName>.tif" (e.g., GLCLU2000_Lebanon.tif).
#   Output rasters will be saved with the naming convention: "LCLUC_2000_2020_<CountryName>.tif", indicating the change between the two years.
#
#
########################################################################################


import os
import dask.array as da
import rasterio
from glob import glob

def read_raster_to_dask_array(raster_path, chunks='auto'):
    """
    Reads a raster file into a Dask array, masking out the nodata values.
    
    Parameters:
        raster_path (str): Path to the raster file.
        chunks (str or tuple): Chunk size for Dask array. 'auto' lets Dask decide.
    
    Returns:
        tuple: A tuple containing the Dask array with data and the raster profile.
    """
    with rasterio.open(raster_path) as src:
        # Mask out the nodata value to avoid interference in calculations
        data = da.ma.masked_equal(da.from_array(src.read(1), chunks=chunks), src.nodata)
        profile = src.profile.copy()
    return data, profile

def calculate_change_code(lclu_old, lclu_new):
    """
    Calculates the change code between two Dask arrays representing LCLU data.
    
    Parameters:
        lclu_old (Dask Array): The Dask array for the earlier LCLU data.
        lclu_new (Dask Array): The Dask array for the later LCLU data.
    
    Returns:
        Dask Array: The Dask array representing the LCLU change code.
    """
    # Calculate change codes and ensure the result is of type 'uint8'
    return (lclu_old * 10 + lclu_new).astype('uint8')

def process_country_lcluc_change(year_2000_dir, year_2020_dir, output_dir):
    """
    Processes LCLU change between two years for multiple countries and saves the output.
    
    Parameters:
        year_2000_dir (str): Directory containing LCLU data for the year 2000.
        year_2020_dir (str): Directory containing LCLU data for the year 2020.
        output_dir (str): Directory where the output change files will be saved.
    """
    # Find all tif files in the year 2000 directory
    files_2000 = glob(os.path.join(year_2000_dir, "GLCLU2000_*.tif"))
    
    for file_2000 in files_2000:
        # Extract country name from the file name
        country_name = os.path.basename(file_2000).split("_")[1].split(".")[0]
        file_2020 = os.path.join(year_2020_dir, f"GLCLU2020_{country_name}.tif")
        
        if os.path.exists(file_2020):
            print(f"Processing {country_name}...")
            
            # Read the raster datasets into Dask arrays, masking nodata values
            lclu_2000, profile_2000 = read_raster_to_dask_array(file_2000)
            lclu_2020, profile_2020 = read_raster_to_dask_array(file_2020)
            
            # Check if the nodata values are consistent between the two datasets
            if profile_2000['nodata'] != profile_2020['nodata']:
                print(f"Nodata values for {country_name} do not match.")
                continue
            
            # Calculate the change codes using the Dask arrays
            change_matrix_code = calculate_change_code(lclu_2000, lclu_2020)
            
            # Prepare the output raster's profile
            profile_2000.update(dtype='uint8', count=1, compress='DEFLATE')
            
            # Define the output file path
            output_path = os.path.join(output_dir, f"LCLUC_2000_2020_{country_name}.tif")
            
            # Write the LCLUC change layer to a new raster file
            with rasterio.open(output_path, 'w', **profile_2000) as dst:
                dst.write(change_matrix_code.compute(), 1)
            
            print(f"Completed processing for {country_name}. Output saved to {output_path}")
        else:
            print(f"2020 raster for {country_name} not found.")

if __name__ == "__main__":
    # Define the directories containing the input data and where to save the output
    year_2000_dir = '/home/m63q478/grp-ct/data/interim/ROSES-LCLUC22-Arabia/GLCLU2000-2020/country_level/2000'
    year_2020_dir = '/home/m63q478/grp-ct/data/interim/ROSES-LCLUC22-Arabia/GLCLU2000-2020/country_level/2020'
    output_dir = '/home/m63q478/grp-ct/data/interim/ROSES-LCLUC22-Arabia/GLCLU2000-2020/country_level/change_2000_2020'
    
    # Ensure the output directory exists
    if not os.path.exists(output_dir):
        os.makedirs(output_dir)
    
    # Process each country's LCLU change and save the results
    process_country_lcluc_change(year_2000_dir, year_2020_dir, output_dir)
