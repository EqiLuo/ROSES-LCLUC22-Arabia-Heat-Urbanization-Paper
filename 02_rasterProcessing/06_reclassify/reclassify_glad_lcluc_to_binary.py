# Load dependencies
import dask.array as da
import rasterio

def reclassify_glad_lcluc(input_file, output_file):
    
    """
    Reclassify the GLAD LCLUC raster file to a binary map based on land cover change.
    Pixels with values 11, 22, 33, 44, and 55 will be classified as 0 (unchanged),
    and all other values as 1 (changed).

    Args:
        input_file (str): Path to the input raster file.
        output_file (str): Path to the output raster file.

    Returns:
        None
    """
    with rasterio.open(input_file) as src:
        # Load data into a Dask array and mask nodata values
        data = da.from_array(src.read(1), chunks='auto')
        nodata = src.nodata
        
        # Create a copy of the data for reclassification
        reclass_data = da.where(data == nodata, nodata, da.where(da.isin(data, [11, 22, 33, 44, 55]), 0, 1))

        profile = src.profile  # Retrieve metadata of the input raster
        profile.update(dtype=rasterio.uint8, compress='deflate', nodata=nodata)  # Update data type, compression, and nodata

        with rasterio.open(output_file, 'w', **profile) as dst:
            dst.write(reclass_data.compute(), 1)  # Write reclassified data to the output file
    
# Files & Run
if __name__ == "__main__":
    # specify the input and output file path
    input_file = '/home/m63q478/00_code/ROSES-LCLUC22-Arabia/03_dataAnalysis/input/02_raster/LCLUC_Arabian_Peninsula_2000-2020.tif'  # Update with your actual file path
    output_file = '/home/m63q478/00_code/ROSES-LCLUC22-Arabia/03_dataAnalysis/input/02_raster/LCLUC_Binary_Arabian_Peninsula_2000-2020.tif'  # Update with your actual file path
    
    # run the function
    reclassify_glad_lcluc(input_file, output_file)