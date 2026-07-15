import os
import glob
import numpy as np
import rasterio

def apply_ocean_mask(input_raster, ocean_mask, output_raster):
    """
    Apply ocean mask to input raster, setting ocean areas to NoData (np.nan).
    Both ocean pixels (mask == 1) and nodata pixels (mask == 255) are excluded.
    Output values are rounded to two decimal places.

    Parameters:
    input_raster (str): Path to input raster file (float, nodata = np.nan)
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

            # Round to two decimal places; np.round preserves NaN values
            masked_data = np.round(masked_data, 2).astype('float32')

            kwargs = src.meta.copy()
            kwargs.update({
                'dtype': 'float32',
                'compress': 'deflate',
                'nodata': np.nan,
                'BIGTIFF': 'YES'
            })

            with rasterio.open(output_raster, 'w', **kwargs) as dst:
                dst.write(masked_data, 1)

        print(f"Masked raster successfully created and saved to: {output_raster}")

    except Exception as e:
        print(f"Error applying ocean mask: {str(e)}")

def batch_process(input_dir, mask_dir, output_dir):
    """
    Process all raster files in a directory, applying ocean masks based on country code.
    Input naming:  Mean_Annual_LST_<year>_<CODE>.tif
    Mask naming:   Ocean-Mask-2020-<CODE>.tif
    """
    os.makedirs(output_dir, exist_ok=True)

    input_files = glob.glob(os.path.join(input_dir, "*.tif"))

    for input_file in input_files:
        filename = os.path.basename(input_file)

        # Skip files already processed
        output_file = os.path.join(output_dir, filename)
        if os.path.exists(output_file):
            print(f"Skipping {filename}, output already exists.")
            continue

        # Extract country code from the last underscore-delimited token
        country_code = os.path.splitext(filename)[0].split("_")[-1]

        # Match the corresponding mask file (dash-delimited naming)
        mask_pattern = os.path.join(mask_dir, f"Ocean-Mask-*-{country_code}.tif")
        mask_files = glob.glob(mask_pattern)

        if mask_files:
            mask_file = mask_files[0]
            print(f"Processing {filename} with mask for {country_code}...")
            apply_ocean_mask(input_file, mask_file, output_file)
        else:
            print(f"No mask found for {filename} with country code {country_code}")

if __name__ == "__main__":
    input_directory = "/home/m63q478/04-Eqi-Data-Folder/ROSES-LCLUC22-Arabia/Landsat-LST/03-GEE-Mosaic-Country-Level/2010/Mean-Annual-LST"
    mask_directory = "/home/m63q478/04-Eqi-Data-Folder/ROSES-LCLUC22-Arabia/GLCLU2000-2020/country_level/ocean_mask_2020"
    output_directory = "/home/m63q478/04-Eqi-Data-Folder/ROSES-LCLUC22-Arabia/Landsat-LST/05-Ocean-Mask-Country-Level/2010/Mean-Annual-LST"

    batch_process(input_directory, mask_directory, output_directory)