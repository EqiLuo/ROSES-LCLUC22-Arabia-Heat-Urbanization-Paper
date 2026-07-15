########################################################################################
#
#   redistribute_worldpop_100m_to_10m_single_file.py
# 
#   Eqi Luo, February 2024
#
#
########################################################################################


import dask.array as da
import rasterio
from affine import Affine
import glob
import os

def read_raster_to_dask_array(raster_path, chunks='auto'):
    """
    Reads a raster file and returns its data as a Dask array, along with its metadata profile.
    It masks the no-data values to handle them properly during processing.

    Parameters:
    - raster_path: str, path to the raster file to read.
    - chunks: tuple, str, or 'auto', defines the chunking strategy for Dask.

    Returns:
    - A tuple of (data, profile), where `data` is a Dask array of the raster data,
      and `profile` is a dictionary containing the raster's metadata.
    """
    with rasterio.open(raster_path) as src:
        # Mask no-data values to avoid processing them, convert raster data to Dask array for lazy evaluation
        data = da.ma.masked_equal(da.from_array(src.read(1), chunks=chunks), src.nodata if src.nodata is not None else -99999)
        profile = src.profile.copy()  # Copy the metadata profile for later use
    return data, profile


def rescale_raster(input_raster_path, output_raster_path, scale_factor=10):
    """
    Rescales and redistributes the raster data from an input raster file and saves it to an output file.
    The function changes the spatial resolution by a specified scale factor and adjusts the population count accordingly.

    Parameters:
    - input_raster_path: str, path to the input raster file.
    - output_raster_path: str, path where the rescaled raster will be saved.
    - scale_factor: int, the factor by which the resolution will be increased (decreased if < 1).

    Returns:
    - None. The output is written directly to a file specified by `output_raster_path`.
    """
    # Load the raster data and its profile
    data, profile = read_raster_to_dask_array(input_raster_path)

    # Adjust the raster transformation to reflect the new spatial resolution
    new_transform = Affine(profile['transform'].a / scale_factor, profile['transform'].b, profile['transform'].c,
                           profile['transform'].d, profile['transform'].e / scale_factor, profile['transform'].f)
    new_width = data.shape[1] * scale_factor
    new_height = data.shape[0] * scale_factor
    # Update the profile with the new dimensions and transformation
    profile.update(transform=new_transform, width=new_width, height=new_height,
                   dtype=rasterio.float32, compression="DEFLATE")

    # Rescale and redistribute the raster data accordingly
    rescaled_data = da.repeat(da.repeat(data, scale_factor, axis=0), scale_factor, axis=1) / (scale_factor ** 2)

    # Write the processed data to the output raster file
    with rasterio.open(output_raster_path, 'w', **profile) as dst:
        dst.write(rescaled_data.compute(), 1)

    # Clear Dask's allocated memory to free up RAM
    del rescaled_data
        

if __name__ == "__main__":
    # Specify the paths to your input and output folders
    input_path = '/home/m63q478/grp-ct/data/interim/ROSES-LCLUC22-Arabia/WorldPop/reclip_by_country_100m/2000/worldpop_uncon_100m_2000_Iran.tif'  # Update this path
    output_path = '/home/m63q478/grp-ct/data/interim/ROSES-LCLUC22-Arabia/WorldPop/redistribute_10m/worldpop_uncon_2000_Iran_10m.tif'  # Update this path

    # Start the batch processing of raster files with the specified naming convention for output files
    rescale_raster(input_path, output_path)