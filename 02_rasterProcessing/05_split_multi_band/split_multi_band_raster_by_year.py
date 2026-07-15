import rasterio

def split_multi_band_rst_by_year(input_file, output_folder):
    """
    Splits a multi-band raster file into individual single-band raster files, each named according to an 
    incrementing year starting from 2000.

    Parameters:
    - input_file (str): Path to the input multi-band raster file.
    - output_folder (str): Directory where the output single-band raster files will be saved.

    This function reads each band from the input multi-band raster, creates a new single-band raster file
    for each band, and saves it to the specified output directory with the year included in the filename.
    The year starts at 2000 and increments with each band. The output rasters inherit the 'nodata' value from
    the input raster.
    """
    # Open the multi-band raster file
    with rasterio.open(input_file) as src:
        # Get the starting year
        start_year = 2000

        # Iterate through each band
        for band_number in range(1, src.count + 1):
            # Read the band data
            band = src.read(band_number)

            # Define the output file path for the band including the year
            output_file = f'{output_folder}LCLU_UMD_{start_year}.tif'

            # Create a new single-band raster file
            with rasterio.open(
                    output_file,
                    'w',
                    driver='GTiff',
                    width=src.width,
                    height=src.height,
                    count=1,
                    crs=src.crs,
                    transform=src.transform,
                    dtype=band.dtype,
                    nodata=src.nodata 
            ) as dst:
                # Write the band data to the new raster file
                dst.write(band, 1)

            # Increment the year for the next band
            start_year += 1

# Example usage
if __name__ == "__main__":
    input_file = '/home/group/cascadetuholske/data/interim/ROSES-LCLUC22-Arabia/MCD12Q1v061/masked/masked_reprj_compile_MCD12Q1.061_LC_Type2.tif'
    output_folder = '/home/group/cascadetuholske/data/interim/ROSES-LCLUC22-Arabia/MCD12Q1v061/umd_lulc_type2/'
    split_multi_band_rst_by_year(input_file, output_folder)
