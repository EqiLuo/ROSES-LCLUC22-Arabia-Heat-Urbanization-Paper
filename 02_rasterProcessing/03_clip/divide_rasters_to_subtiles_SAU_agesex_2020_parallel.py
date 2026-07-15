########################################################################################
#
#   divide_rasters_to_subtiles_SAU_agesex.py
# 
#   Eqi Luo, June 2024
#
#   iterate over a list of raster files and subtiling each tif into 4 pieces for computational ease
#   this pre-process is performed for the resampling of agesex layer of Saudi Arabia from 100m to 10m
########################################################################################

import dask.array as da
import numpy as np
import rasterio
from rasterio.windows import Window
import os
import glob
from multiprocessing import Pool

def create_tiles_dask(input_raster_path, tile_size, output_folder):
    with rasterio.open(input_raster_path) as src:
        width, height = src.width, src.height
        dask_array = da.from_array(src.read(), chunks='auto')
        profile = src.profile

    num_tiles_vertically = np.ceil(height / tile_size).astype(int)
    num_tiles_horizontally = np.ceil(width / tile_size).astype(int)

    os.makedirs(output_folder, exist_ok=True)
    
    base_name_no_extension = os.path.splitext(os.path.basename(input_raster_path))[0]

    for j in range(num_tiles_vertically):
        for i in range(num_tiles_horizontally):
            row_start, col_start = j * tile_size, i * tile_size
            row_end = min((j+1) * tile_size, height)
            col_end = min((i+1) * tile_size, width)

            window = Window(col_start, row_start, col_end - col_start, row_end - row_start)
            data = dask_array[:, row_start:row_end, col_start:col_end].compute()

            tile_profile = profile.copy()
            tile_profile.update({
                'height': row_end - row_start,
                'width': col_end - col_start,
                'transform': rasterio.windows.transform(window, src.transform)
            })

            output_path = os.path.join(output_folder, f"{base_name_no_extension}_{j}_{i}.tif")
            with rasterio.open(output_path, 'w', **tile_profile) as dst:
                dst.write(data)

            data = None

    print(f"Finished tiling {input_raster_path}. Tiles saved in {output_folder}")

def process_tiff(tiff_info):
    tiff_file, output_base_folder, tile_size = tiff_info
    base_name = os.path.splitext(os.path.basename(tiff_file))[0]
    output_folder = os.path.join(output_base_folder, base_name)
    print(f"Processing {tiff_file}...")
    create_tiles_dask(tiff_file, tile_size, output_folder)
    print(f"Finished processing {tiff_file}, tiles saved in {output_folder}")

def process_all_tiffs(input_folder, output_base_folder, tile_size, n_cpus=4):
    tiff_files = glob.glob(os.path.join(input_folder, "*.tif"))
    tiff_infos = [(tiff_file, output_base_folder, tile_size) for tiff_file in tiff_files]

    with Pool(processes=n_cpus) as pool:
        pool.map(process_tiff, tiff_infos)

if __name__ == "__main__":
    input_folder = '/path/to/your/input_directory'
    output_base_folder = '/path/to/your/output_directory'
    tile_size = 13000
    n_cpus = 8  # Adjust this based on your system's capability

    process_all_tiffs(input_folder, output_base_folder, tile_size, n_cpus)
