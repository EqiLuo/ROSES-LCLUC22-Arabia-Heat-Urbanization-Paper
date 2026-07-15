########################################################################################
#
#   calculate_pop_change_2000_2020_30m_country.py
# 
#   Eqi Luo, February 2024
#
#   This script calculates the population change between the years 2000 and 2020 across
#   multiple countries using WorldPop raster datasets. The analysis is performed at a
#   pixel level, comparing population data from two different years to identify increases
#   or decreases in population density.
#
#   Input rasters are named following the convention: "ghs_pop_<year>_<CountryName>_30m.tif",
#   where <CountryName> can contain underscores (e.g., ghs_pop_2000_United_Arab_Emirates_30m.tif).
#   The script outputs rasters named "pop_change_2000_2020_<CountryName>_30m.tif",
#   representing the population change over the two decades.
#
#   The process involves reading rasters into Dask arrays for efficient computation,
#   ensuring no-data values are properly handled to maintain accuracy.
#
########################################################################################


import os
import dask.array as da
import rasterio
from glob import glob

def read_raster_to_dask_array(raster_path, chunks='auto'):
    with rasterio.open(raster_path) as src:
        data = da.ma.masked_equal(da.from_array(src.read(1), chunks=chunks), src.nodata)
        profile = src.profile.copy()
    return data, profile

def process_population_change(year_2000_dir, year_2020_dir, output_dir):
    files_2000 = glob(os.path.join(year_2000_dir, "ghs_pop_2000_*_30m.tif"))
    
    for file_2000 in files_2000:
        country_name_parts = os.path.basename(file_2000).split('_')
        country_name = '_'.join(country_name_parts[3:-1])
        
        file_2020 = os.path.join(year_2020_dir, f"ghs_pop_2020_{country_name}_30m.tif")
        
        if os.path.exists(file_2020):
            print(f"Processing {country_name}...")
            
            pop_2000, profile_2000 = read_raster_to_dask_array(file_2000)
            pop_2020, profile_2020 = read_raster_to_dask_array(file_2020)
            
            if profile_2000['nodata'] != profile_2020['nodata']:
                print(f"No-data values for {country_name} do not match.")
                continue
            
            pop_change = (pop_2020 - pop_2000).astype('float32')
            
            metadata = profile_2000.copy()
            metadata.update(
                dtype='float32',
                compress='DEFLATE'
            )
            
            output_path = os.path.join(output_dir, f"ghspop_change_2000_2020_{country_name}_30m.tif")
            
            with rasterio.open(output_path, 'w', **metadata) as dst:
                dst.write(pop_change.compute(), 1)
            
            print(f"Completed processing for {country_name}. Output saved to {output_path}")
        else:
            print(f"2020 raster for {country_name} not found.")

if __name__ == "__main__":
    year_2000_dir = '/home/m63q478/grp-ct/data/interim/ROSES-LCLUC22-Arabia/GHS_POP/02_by_country/03_aligned_30m/2000'  # Update this path
    year_2020_dir = '/home/m63q478/grp-ct/data/interim/ROSES-LCLUC22-Arabia/GHS_POP/02_by_country/03_aligned_30m/2020'  # Update this path
    output_dir = '/home/m63q478/grp-ct/data/interim/ROSES-LCLUC22-Arabia/GHS_POP/02_by_country/03_aligned_30m/change_2000_2020'  # Update this path 
    
    if not os.path.exists(output_dir):
        os.makedirs(output_dir)
    
    process_population_change(year_2000_dir, year_2020_dir, output_dir)