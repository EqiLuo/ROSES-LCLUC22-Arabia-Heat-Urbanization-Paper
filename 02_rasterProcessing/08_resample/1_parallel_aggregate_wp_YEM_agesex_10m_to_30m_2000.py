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
    print(f"Starting to process {target_raster_path}...")

    input_ds = gdal.Open(target_raster_path)
    geo_transform = input_ds.GetGeoTransform()

    pixel_width = geo_transform[1] * 3
    pixel_height = abs(geo_transform[5]) * 3

    resampled_ds = gdal.Warp(output_resampled_path, target_raster_path,
                             xRes=pixel_width, yRes=pixel_height,
                             resampleAlg='sum',
                             creationOptions=['COMPRESS=DEFLATE'])

    resampled_ds = None
    input_ds = None
    print(f"Finished processing {target_raster_path}")

def process_directory(input_base_dir, output_base_dir, n_cpus):
    """
    Recursively processes each TIFF file in subdirectories of the base input directory,
    maintaining the same directory structure in the output directory.
    """
    # Ensure the output base directory exists
    if not os.path.exists(output_base_dir):
        os.makedirs(output_base_dir)

    # Prepare raster paths and associated output paths
    raster_paths = []
    for subdir, dirs, files in os.walk(input_base_dir):
        for file in files:
            if file.endswith('.tif'):
                input_raster_path = os.path.join(subdir, file)
                relative_path = os.path.relpath(subdir, input_base_dir)
                output_subdir = os.path.join(output_base_dir, relative_path)
                if not os.path.exists(output_subdir):
                    os.makedirs(output_subdir)
                output_raster_path = os.path.join(output_subdir, file.replace('_10m.tif', '_30m.tif'))
                raster_paths.append((input_raster_path, output_raster_path))

    # Process rasters in parallel
    with Pool(processes=n_cpus) as pool:
        pool.map(resample_raster, raster_paths)

    print("All rasters have been processed.")

if __name__ == "__main__":
    input_base_dir = '/home/m63q478/grp-ct/data/interim/Population/WP-AgeSex/Arabian_Peninsula/YEM_2000_10m'
    output_base_dir = '/home/m63q478/grp-ct/data/interim/Population/WP-AgeSex/Arabian_Peninsula/YEM_2000_30m'
    n_cpus = 20  # Adjust based on your system's capabilities

    process_directory(input_base_dir, output_base_dir, n_cpus)


