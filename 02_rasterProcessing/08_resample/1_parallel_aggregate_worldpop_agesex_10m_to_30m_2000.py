########################################################################################
#
#   aggregate_worldpop_agesex_10m_to_30m_2000.py
#                                                *** with parallel processing
# 
#   Eqi Luo, June 2024
#
#   iterate over a list of raster paths, applying the resampling and redistribution process
#   to aggregate 10m grid pop to 30m grid (30m_pop_count = sum of 3 by 3 10m grids ) 
#
########################################################################################

from osgeo import gdal
import glob
import os
from multiprocessing import Pool

def resample_raster(args):
    target_raster_path, output_resampled_path = args
    print(f"Starting to process {target_raster_path}...")  # Print start message for each raster

    # Open the input dataset and fetch its geo-transform
    input_ds = gdal.Open(target_raster_path)
    geo_transform = input_ds.GetGeoTransform()

    # Calculate the new pixel size by scaling by 3
    pixel_width = geo_transform[1] * 3
    pixel_height = abs(geo_transform[5]) * 3  # Ensure pixel height is positive

    # Resample the raster
    resampled_ds = gdal.Warp(output_resampled_path, target_raster_path,
                             xRes=pixel_width, yRes=pixel_height,
                             resampleAlg='sum',
                             creationOptions=['COMPRESS=DEFLATE'])

    resampled_ds = None  # Close the resampled dataset
    input_ds = None  # Close the input dataset
    print(f"Finished processing {target_raster_path}")  # Print finish message for each raster

def prepare_and_process_rasters(input_dir, output_dir, n_cpus):
    """
    Prepares raster paths and initializes parallel processing.
    """
    # Ensure the output directory exists
    if not os.path.exists(output_dir):
        os.makedirs(output_dir)

    # Collect raster paths for processing
    raster_paths = [(os.path.join(input_dir, filename), 
                     os.path.join(output_dir, filename.replace('_10m.tif', '_30m.tif')))
                    for filename in os.listdir(input_dir) if filename.endswith('.tif')]

    # Set up the pool of workers and process rasters in parallel
    with Pool(processes=n_cpus) as pool:
        pool.map(resample_raster, raster_paths)

    print("All rasters have been processed.")

if __name__ == "__main__":
    input_dir = '/home/m63q478/grp-ct/data/interim/Population/WP-AgeSex/Arabian_Peninsula/2000_10m'  # Update this path
    output_dir = '/home/m63q478/grp-ct/data/interim/Population/WP-AgeSex/Arabian_Peninsula/2000_30m'  # Update this path
    n_cpus = 16  # Adjust based on your system's capabilities

    prepare_and_process_rasters(input_dir, output_dir, n_cpus)


