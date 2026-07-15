from rasterio.merge import merge
import rasterio as rio
from pathlib import Path

def mosaic_rasters(path, output_path):
    """
    Mosaics raster tiles from a specified directory and saves the output to a given path.

    Parameters:
    path (Path or str): Path where the TIFF files are stored.
    output_path (str): Output location for the mosaic file.
    common_nodata (int): Nodata value for the output mosaic data.
    """

    # Get a list of raster files from the path folder
    raster_files = list(Path(path).iterdir())

    # Initialize a list to hold the opened raster files
    raster_to_mosaic = []

    # Iterate through raster files, open them, and append to the list
    for p in raster_files:
        src = rio.open(p)
        raster_to_mosaic.append(src)

    # Merge the rasters with the specified NoData value
    mosaic, output = merge(raster_to_mosaic, nodata=common_nodata)

    # Copy metadata and update to match mosaic dimensions
    output_meta = raster_to_mosaic[0].meta.copy()
    output_meta.update(
        {"driver": "GTiff",
         "height": mosaic.shape[1],
         "width": mosaic.shape[2],
         "transform": output,
         "compress": "DEFLATE"  # Set NoData value in output metadata
        }
    )

    # Write the mosaic to the output file
    with rio.open(output_path, "w", **output_meta) as m:
        m.write(mosaic)

    print("Mosaic created and saved to", output_path)

if __name__ == "__main__":
    # Set the path to the raster files
    path = Path("/home/group/cascadetuholske/data/raw/population/GHS_pop/100m/2000")

    # Set the output path
    output_path = "/home/group/cascadetuholske/data/interim/ROSES-LCLUC22-Arabia/GHS_Pop/mosaic/mosaic_ghs_pop_100m_2000.tif"

    # Run the mosaic function
    mosaic_rasters(path, output_path, common_nodata)
  