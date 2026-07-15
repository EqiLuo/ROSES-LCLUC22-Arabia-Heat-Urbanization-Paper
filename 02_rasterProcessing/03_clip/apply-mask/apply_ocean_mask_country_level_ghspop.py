import os
import glob
import numpy as np
import rasterio

def apply_ocean_mask(input_raster, ocean_mask, output_raster):
    """
    Apply ocean mask to input raster, setting ocean areas to NoData (np.nan).
    Both ocean pixels (mask == 1) and nodata pixels (mask == 255) are excluded.

    Parameters:
    input_raster (str): Path to input raster file
    ocean_mask (str): Path to ocean mask file (0 = land, 1 = ocean, 255 = nodata)
    output_raster (str): Path where the masked output will be saved
    """
    try:
        with rasterio.open(input_raster) as src, \
             rasterio.open(ocean_mask) as mask:

            data = src.read(1).astype('float32')
            mask_data = mask.read(1)

            # Exclude ocean pixels (mask == 1) and nodata pixels (mask == 255);
            # only land pixels (mask == 0) are retained
            exclude = (mask_data == 1) | (mask_data == 255)
            masked_data = np.where(exclude, np.nan, data).astype('float32')

            kwargs = src.meta.copy()
            kwargs.update({
                'dtype': 'float32',
                'compress': 'deflate',
                'nodata': np.nan,
                #'BIGTIFF': 'YES'
            })

            with rasterio.open(output_raster, 'w', **kwargs) as dst:
                dst.write(masked_data, 1)

        print(f"Masked raster successfully created and saved to: {output_raster}")

    except Exception as e:
        print(f"Error applying ocean mask: {str(e)}")

def batch_process(input_dir, mask_file, output_dir):
    """
    Apply a single peninsula-wide ocean mask to all input rasters in a directory.

    Input naming:  01-GHSPOP-ArabianPeninsula-<year>.tif
    """
    os.makedirs(output_dir, exist_ok=True)

    input_files = sorted(glob.glob(os.path.join(input_dir, "*.tif")))

    for input_file in input_files:
        filename = os.path.basename(input_file)
        output_file = os.path.join(output_dir, filename)

        if os.path.exists(output_file):
            print(f"Skipping {filename}, output already exists.")
            continue

        print(f"Processing {filename}...")
        apply_ocean_mask(input_file, mask_file, output_file)

if __name__ == "__main__":
    input_directory = "/home/m63q478/04-Eqi-Data-Folder/ROSES-LCLUC22-Arabia/01-Revision/POP"
    mask_file = "/home/m63q478/00-code/ROSES-LCLUC22-Arabia/03_dataAnalysis/00-input/02_raster/01-Whole-AP/GLAD-Ocean-Mask-ArabianPeninsula-2020.tif"
    output_directory = "/home/m63q478/04-Eqi-Data-Folder/ROSES-LCLUC22-Arabia/01-Revision/POP/masked"

    batch_process(input_directory, mask_file, output_directory)