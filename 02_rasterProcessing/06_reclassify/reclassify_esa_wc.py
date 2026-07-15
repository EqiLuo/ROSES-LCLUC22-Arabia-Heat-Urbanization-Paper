# Load dependencies
import dask.array as da
import dask.bag as db
import rasterio

def reclassify_raster(input_file, output_file, reclass_scheme):
    """
    Reclassify a SINGLE-BAND raster file based on the provided reclassification scheme.

    Args:
        input_file (str): Path to the input raster file.
        output_file (str): Path to the output raster file.
        reclass_scheme (dict): Reclassification scheme.

    Returns:
        None
    """
    with rasterio.open(input_file) as src:
        data = da.from_array(src.read(1), chunks='auto')  # Use Dask array
        #reclass_data = da.from_array(data)  # Create a Dask copy for reclassification 
                                      # It is BETTER to CREATE A COPY for the relcassification to avoid overwrite! 
                                      # only use DATA (the original) for specifying the reclassification conditions

        for value, new_val in reclass_scheme.items():
            data = da.where(data == value, new_val, data)  # Apply reclassification

        profile = src.profile  # Retrieve metadata of the input raster
        profile.update(dtype=rasterio.uint8, nodata=0, compress='deflate')  # Update data type, nodata value and add deflate compression

        with rasterio.open(output_file, 'w', **profile) as dst:
            dst.write(data.compute(), 1)  # Write reclassified data to the output file
            
# Define the reclassification scheme
reclass_scheme = {
    10: 3,  # Reclassify pixel value 10 to class 3 (vegetation)
    20: 3,  # Reclassify pixel value 20 to class 3 (vegetation)
    30: 3,  # Reclassify pixel value 30 to class 3 (vegetation)
    40: 2,  # Reclassify pixel value 40 to class 2 (cropland)
    50: 1,  # Reclassify pixel value 50 to class 1 (build up)
    60: 4,  # Reclassify pixel value 60 to class 4 (barren)
    70: 4,  # Reclassify pixel value 70 to class 4 (barren)
    80: 5,  # Reclassify pixel value 80 to class 5 (water)
    90: 3,  # Reclassify pixel value 90 to class 3 (vegetation)
    95: 3,  # Reclassify pixel value 95 to class 3 (vegetation)
    100: 3  # Reclassify pixel value 100 to class 3 (vegetation)
}

# Files & Run
if __name__ == "__main__":
    # specify the input and output file path
    input_file = '/home/group/cascadetuholske/data/interim/ROSES-LCLUC22-Arabia/ESA_WC_2020/clip_esa_wc_2020.tif'
    output_file = '/home/group/cascadetuholske/data/interim/ROSES-LCLUC22-Arabia/ESA_WC_2020/reclassified_esa_wc_2020.tif'
    
    # run the function
    reclassify_raster(input_file, output_file, reclass_scheme)