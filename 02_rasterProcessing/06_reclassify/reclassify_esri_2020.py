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
        reclass_data = da.array(data)  # Create a Dask copy for reclassification 
                                      # It is BETTER to CREATE A COPY for the relcassification to avoid overwrite! 
                                      # only use DATA (the original) for specifying the reclassification conditions

        for value, new_val in reclass_scheme.items():
            reclass_data = da.where(data == value, new_val, reclass_data)  # Apply reclassification

        profile = src.profile  # Retrieve metadata of the input raster
        profile.update(dtype=rasterio.uint8, nodata=0, compress='deflate')  # Update data type, nodata value and add deflate compression

        with rasterio.open(output_file, 'w', **profile) as dst:
            dst.write(reclass_data.compute(), 1)  # Write reclassified data to the output file

# Define the reclassification scheme
reclass_scheme = {
    1: 5,  # Reclassify pixel value 1 to class 5 (water)
    2: 3,  # Reclassify pixel value 2 to class 3 (vegetation)
    4: 3,  # Reclassify pixel value 4 to class 3 (vegetation)
    5: 2,  # Reclassify pixel value 5 to class 2 (cropland)
    7: 1,  # Reclassify pixel value 7 to class 1 (built up)
    8: 4,  # Reclassify pixel value 8 to class 4 (barren)
    9: 4,  # Reclassify pixel value 9 to class 4 (barren)
    10: 0, # Reclassify pixel value 10 to class 0 (NoData)
    11: 3, # Reclassify pixel value 11 to class 3 (vwgetation)
}

# Files & Run
if __name__ == "__main__":
    # specify the input and output file path
    input_file = '/home/group/cascadetuholske/data/interim/ROSES-LCLUC22-Arabia/ESRI_2020/clip_esri_2020.tif'
    output_file = '/home/group/cascadetuholske/data/interim/ROSES-LCLUC22-Arabia/ESRI_2020/reclassify_esri_2020.tif'
    
    # run the function
    reclassify_raster(input_file, output_file, reclass_scheme)