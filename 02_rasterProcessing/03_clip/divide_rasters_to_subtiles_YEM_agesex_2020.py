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

def create_tiles_dask(input_raster_path, tile_size, output_folder):
    """
    Divides the input raster into smaller tiles using Dask, ensuring that tiles at the edges
    are handled correctly if the raster size cannot be evenly divided by the tile size.

    Parameters:
    - input_raster_path: str, path to the input raster file.
    - tile_size: int, the size of the tile in pixels (assumes square tiles).
    - output_folder: str, the directory to save the tiled rasters.

    Returns:
    - None. Tiles are saved directly to the specified output folder.
    """
    with rasterio.open(input_raster_path) as src:
        width, height = src.width, src.height
        dask_array = da.from_array(src.read(), chunks='auto')
        profile = src.profile

    # Calculate the number of tiles needed
    num_tiles_vertically = np.ceil(height / tile_size).astype(int)
    num_tiles_horizontally = np.ceil(width / tile_size).astype(int)

    # Ensure the output directory exists
    os.makedirs(output_folder, exist_ok=True)
    
    base_name_no_extention = os.path.splitext(os.path.basename(input_raster_path))[0]

    for j in range(num_tiles_vertically):
        for i in range(num_tiles_horizontally):
            # Calculate window bounds, considering partial tiles on edges
            row_start, col_start = j * tile_size, i * tile_size
            row_end = min((j+1) * tile_size, height)
            col_end = min((i+1) * tile_size, width)
            
            # Compute the window
            window = Window(col_start, row_start, col_end - col_start, row_end - row_start)
            data = dask_array[:, row_start:row_end, col_start:col_end].compute()

            # Update the profile for the output tile
            tile_profile = profile.copy()
            tile_profile.update({
                'height': row_end - row_start,
                'width': col_end - col_start,
                'transform': rasterio.windows.transform(window, src.transform)
            })

            output_path = os.path.join(output_folder, f"{base_name_no_extention}_{j}_{i}.tif")
            with rasterio.open(output_path, 'w', **tile_profile) as dst:
                dst.write(data)
        
            # Clean up memory
            data = None
    # Free up space
    dask = None
    
    print(f"Finished tiling. Tiles saved in {output_folder}")

# Main function to process all TIFF files in the input directory
def process_all_tiffs(input_folder, output_base_folder, tile_size):
    """
    Processes all TIFF files in the input folder, dividing each into smaller tiles
    and saving them into a corresponding output directory named after the TIFF file's basename.

    Parameters:
    - input_folder: str, the directory containing input TIFF files.
    - output_base_folder: str, the base directory where output directories will be created.
    - tile_size: int, the size of the tile in pixels.

    Returns:
    - None. Tiles are saved in directories within the specified output base folder.
    """
    tiff_files = glob.glob(os.path.join(input_folder, "*.tif"))

    for tiff_file in tiff_files:
        base_name = os.path.splitext(os.path.basename(tiff_file))[0]
        output_folder = os.path.join(output_base_folder, base_name)
        print(f"Processing {tiff_file}...")
        create_tiles_dask(tiff_file, tile_size, output_folder)
        print(f"Finished processing {tiff_file}, tiles saved in {output_folder}")

# click and run
if __name__ == "__main__":
    # Update these paths
    input_folder = '/home/m63q478/grp-ct/data/raw/population/worldpop_agesex_arabia_100m/YEM_2020'  # Update this path
    output_base_folder = '/home/m63q478/grp-ct/data/interim/Population/WP-AgeSex/Arabian_Peninsula/YEM_2020_100m_Subtiles'  # Update this path
    
    # Define your tile size here
    tile_size = 8000  

    # Run the function
    process_all_tiffs(input_folder, output_base_folder, tile_size)