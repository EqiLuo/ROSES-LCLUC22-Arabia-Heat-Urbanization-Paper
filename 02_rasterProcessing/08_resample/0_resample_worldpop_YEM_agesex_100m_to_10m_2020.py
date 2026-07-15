########################################################################################
#
#   redistribute_worldpop_age/sex_100m_to_10m_2000.py
# 
#   Eqi Luo, June 2024
#
#   iterate over a list of raster paths, applying the resampling and redistribution process
#   to evenly redistribute 100m grid pop to 10m grid (10m_pop_count = 100m_pop_count / 100 ) 
#
########################################################################################


import dask.array as da
import rasterio
from affine import Affine
import glob
import os

def read_raster_to_dask_array(raster_path, chunks='auto'):
    with rasterio.open(raster_path) as src:
        data = da.ma.masked_equal(da.from_array(src.read(1), chunks=chunks), src.nodata if src.nodata is not None else -99999)
        profile = src.profile.copy()
    return data, profile

def rescale_raster(input_raster_path, output_raster_path, scale_factor=10):
    data, profile = read_raster_to_dask_array(input_raster_path)
    new_transform = Affine(profile['transform'].a / scale_factor, profile['transform'].b, profile['transform'].c,
                           profile['transform'].d, profile['transform'].e / scale_factor, profile['transform'].f)
    new_width = data.shape[1] * scale_factor
    new_height = data.shape[0] * scale_factor
    profile.update(transform=new_transform, width=new_width, height=new_height,
                   dtype=rasterio.float32, compression="DEFLATE")
    rescaled_data = da.repeat(da.repeat(data, scale_factor, axis=0), scale_factor, axis=1) / (scale_factor ** 2)

    with rasterio.open(output_raster_path, 'w', **profile) as dst:
        dst.write(rescaled_data.compute(), 1)
    del rescaled_data

def process_directory_subtiles(input_base_folder, output_base_folder, scale_factor=10):
    # Iterate over each sub-directory in the base input folder
    for subdir, dirs, files in os.walk(input_base_folder):
        for file in files:
            if file.endswith(".tif"):
                input_raster_path = os.path.join(subdir, file)
                relative_path = os.path.relpath(subdir, input_base_folder)
                output_folder = os.path.join(output_base_folder, relative_path)
                if not os.path.exists(output_folder):
                    os.makedirs(output_folder)
                # Append '_10m' to the base filename
                base_filename, ext = os.path.splitext(file)
                output_filename = f"{base_filename}_10m{ext}"
                output_raster_path = os.path.join(output_folder, output_filename)

                print(f"Processing {input_raster_path}...")
                rescale_raster(input_raster_path, output_raster_path, scale_factor)
                print(f"Finished processing {input_raster_path}, output saved to {output_raster_path}")

if __name__ == "__main__":
    input_base_folder = '/home/m63q478/grp-ct/data/interim/Population/WP-AgeSex/Arabian_Peninsula/YEM_2020_100m_Subtiles'  # Update this path
    output_base_folder = '/home/m63q478/grp-ct/data/interim/Population/WP-AgeSex/Arabian_Peninsula/YEM_2020_10m'  # Update this path
    scale_factor = 10  # Define scale factor for rescaling

    process_directory_subtiles(input_base_folder, output_base_folder, scale_factor)
