import dask.array as da
import numpy as np
import rasterio
from rasterio.windows import Window
import os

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
        dask_array = da.from_array(src.read(), chunks=(1, tile_size, tile_size))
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

    print(f"Finished tiling. Tiles saved in {output_folder}")

# click and run
if __name__ == "__main__":
    # Update this path
    in_path = '/home/m63q478/grp-ct/data/interim/ROSES-LCLUC22-Arabia/GHS_POP/02_by_country/00_original_100m/2020/ghs_pop_100m_2020_Saudi_Arabia.tif'  
    
    # Define your tile size here
    tile_size = 13000  
    
    # Update this path
    out_folder = '/home/m63q478/grp-ct/data/interim/ROSES-LCLUC22-Arabia/GHS_POP/02_by_country/00_original_100m/2020/subtiles'
    
    # run the function
    create_tiles_dask(in_path, tile_size, output_folder)