########################################################################################
#
#   reproject_raster.py
# 
#   Eqi Luo 2023 Fall
#
#   Take a bunch of .tif files and reproject them into the projection you want
#
########################################################################################

# Dependencies

import os
import rasterio
from rasterio.warp import calculate_default_transform, reproject, Resampling


# Functions 

import os
import rasterio
from rasterio.warp import calculate_default_transform, reproject, Resampling

def reproject_raster(input_file, output_file, target_crs):
    """
    Reprojects a raster file to the target CRS, inheriting the 'nodata' value from the input raster.

    Args:
        input_file (str): Path to the input raster file.
        output_file (str): Path to save the reprojected raster.
        target_crs (str): Target coordinate reference system (CRS).

    Returns:
        None
    """
    with rasterio.open(input_file) as src:
        # Calculate the transformation needed to reproject to the target CRS
        transform, width, height = calculate_default_transform(
            src.crs, target_crs, src.width, src.height, *src.bounds
        )

        # Define the options for reprojecting
        kwargs = {
            'src_crs': src.crs,
            'dst_crs': target_crs,
            'resampling': Resampling.nearest,
        }

        # Define metadata for the output raster
        out_meta = src.meta.copy()
        out_meta.update({
            'crs': target_crs,
            'transform': transform,
            'width': width,
            'height': height,
            'nodata': src.nodata 
        })

        # Create a new raster file with updated metadata
        with rasterio.open(output_file, 'w', **out_meta) as dst:
            # Reproject each band
            for i in range(1, src.count + 1):
                reproject(
                    source=rasterio.band(src, i),
                    destination=rasterio.band(dst, i),
                    **kwargs
                )

def batch_reproject_rasters(input_dir, output_dir, target_crs):
    """
    Batch reprojects all raster files in the input directory.

    Args:
        input_dir (str): Path to the directory containing input raster files.
        output_dir (str): Path to save the reprojected raster files.
        target_crs (str): Target coordinate reference system (CRS).

    Returns:
        None
    """
    # Create the output directory if it doesn't exist
    os.makedirs(output_dir, exist_ok=True)

    # Get a list of all TIFF files in the input directory
    input_files = [os.path.join(input_dir, f) for f in os.listdir(input_dir) if f.endswith('.tif')]

    # Process each input file
    for input_file in input_files:
        output_file = os.path.join(output_dir, 'reprj_' + os.path.basename(input_file))
        reproject_raster(input_file, output_file, target_crs)

# click & run 
if __name__ == "__main__":
    
    # Define the input parameters for function 
    input_dir = '/home/group/cascadetuholske/data/raw/LCLU/ESRI_2020/'
    output_dir = '/home/group/cascadetuholske/data/interim/ROSES-LCLUC22-Arabia/ESRI_2020/reproject/'
    target_crs = 'EPSG:4326'  # Change this to your desired target CRS

    # Run the functions 
    batch_reproject_rasters(input_dir, output_dir, target_crs)



