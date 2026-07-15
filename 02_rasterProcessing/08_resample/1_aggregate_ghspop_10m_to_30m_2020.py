########################################################################################
#
#   aggregate_worldpop_10m_to_30m_2000.py
# 
#   Eqi Luo, February 2024
#
#   iterate over a list of raster paths, applying the resampling and redistribution process
#   to aggregate 10m grid pop to 30m grid (30m_pop_count = sum of 3 by 3 10m grids ) 
#
########################################################################################


from osgeo import gdal
import glob
import os

def resample_raster(target_raster_path, output_resampled_path):
    """
    Resamples a given raster file to a new resolution, scaling the pixel size by 3,
    and saves the resampled raster to a new file.

    Parameters:
    - target_raster_path: str, path to the input raster file.
    - output_resampled_path: str, path where the resampled raster will be saved.
    
    The function modifies the pixel size by scaling the original dimensions by 3. It uses 
    GDAL's Warp function with the 'sum' resampling algorithm.
    """
    # Open the input dataset to get its geo-transform
    input_ds = gdal.Open(target_raster_path)
    geo_transform = input_ds.GetGeoTransform()

    # Original pixel size
    original_pixel_width = geo_transform[1]  # Pixel width
    original_pixel_height = abs(geo_transform[5])  # Pixel height, ensure positive

    # Scale the pixel size by 3 for the 30m resolution
    pixel_width = original_pixel_width * 3
    pixel_height = original_pixel_height * 3

    # Resample the target raster using the scaled pixel resolution
    resampled_ds = gdal.Warp(output_resampled_path, target_raster_path,
                             xRes=pixel_width, yRes=pixel_height,
                             resampleAlg='sum',  # Aggregates using the sum
                             creationOptions=['COMPRESS=DEFLATE'])

    # Close the datasets
    resampled_ds = None
    input_ds = None

def process_directory(input_dir, output_dir):
    """
    Processes all `.tif` raster files in the specified directory, resampling each
    from 10m to 30m resolution and saving them to the output directory.

    Parameters:
    - input_dir: str, path to the directory containing input raster files.
    - output_dir: str, path to the directory where output files will be saved.
    """
    # Ensure the output directory exists
    if not os.path.exists(output_dir):
        os.makedirs(output_dir)

    # Find all `.tif` files in the input directory
    for target_raster_path in glob.glob(os.path.join(input_dir, '*.tif')):
        base_name = os.path.basename(target_raster_path)
        output_resampled_path = os.path.join(output_dir, base_name.replace('_10m.tif', '_30m.tif'))
        
        print(f"Processing {target_raster_path}...")
        resample_raster(target_raster_path, output_resampled_path)
        print(f"Finished processing. Output saved to {output_resampled_path}")

if __name__ == "__main__":
    input_dir = '/home/m63q478/grp-ct/data/interim/ROSES-LCLUC22-Arabia/GHS_POP/02_by_country/01_redistribute_10m/2020'  # Update this path
    output_dir = '/home/m63q478/grp-ct/data/interim/ROSES-LCLUC22-Arabia/GHS_POP/02_by_country/02_sum_30m/2020'  # Update this path

    process_directory(input_dir, output_dir)
