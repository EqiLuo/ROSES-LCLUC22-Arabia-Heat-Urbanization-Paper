from osgeo import gdal
import glob
import os

def mosaic_rasters_gdal_api(input_folder, output_path, nodata=None):
    """
    Mosaics raster tiles from a specified directory and saves the output to a given path using GDAL's Python API.

    Parameters:
    input_folder (str): Path where the TIFF files are stored.
    output_path (str): Output location for the mosaic file.
    nodata (int, optional): Nodata value for the output mosaic data. If None, the nodata value is not set explicitly.
    """

    # Find all TIFF files in the input directory
    input_files = glob.glob(os.path.join(input_folder, "*.tif"))
    if not input_files:
        raise ValueError("No TIFF files found in the specified directory.")

    # Create a virtual raster (VRT) to mosaic the input files
    vrt_options = gdal.BuildVRTOptions(srcNodata=nodata, VRTNodata=nodata)
    temp_vrt_path = os.path.join(input_folder, "temp_mosaic.vrt")
    vrt_result = gdal.BuildVRT(temp_vrt_path, input_files, options=vrt_options)
    vrt_result = None  # Close the VRT to flush to disk

    # Convert the VRT to the final output raster format (e.g., GeoTIFF)
    translate_options = gdal.TranslateOptions(format="GTiff", noData=nodata, creationOptions=['COMPRESS=DEFLATE'])
    gdal.Translate(output_path, temp_vrt_path, options=translate_options)

    # Optionally, remove the temporary VRT file
    os.remove(temp_vrt_path)

    print(f"Mosaic created and saved to {output_path}")

if __name__ == "__main__":
    # Set the path to the raster files
    input_folder = "/home/m63q478/grp-ct/data/interim/ROSES-LCLUC22-Arabia/WorldPop/redistribute_10m/Iran_2000/subset1"

    # Set the output path
    output_path = "/home/m63q478/grp-ct/data/interim/ROSES-LCLUC22-Arabia/WorldPop/redistribute_10m/Iran_2000/test1.tif"

    # Set the NoData value for the output mosaic, if necessary
    nodata = -99999  # Adjust as necessary or set to None if not needed

    # Run the mosaic function
    mosaic_rasters_gdal_api(input_folder, output_path, nodata)
