import os
import geopandas as gpd
import rasterio
from rasterio.mask import mask

# Disable the use of PYGEOS for Geopandas to avoid any potential compatibility issues.
os.environ['USE_PYGEOS'] = '0'

# function to clip a raster by a single polygon
def clip_rst_by_plg(rst_path, shp_path, out_path, all_touched=True):
    """
    Clips a raster dataset using a single polygon from a shapefile.

    Parameters:
    - rst_path (str): Path to the raster file to be clipped.
    - shp_path (str): Path to the shapefile containing the clipping polygon.
    - out_path (str): Path where the clipped raster will be saved.
    - all_touched (bool): If True (default), all pixels touched by the polygon will be included in the mask.
                          If False, only pixels whose center is within the polygon are included.

    """
    # Load the polygon shapefile
    gdf = gpd.read_file(shp_path)

    # Get the geometry of the polygon
    polygon_geom = gdf.geometry[0]  # Assuming there is only one polygon in the shapefile

    # Clip the raster
    with rasterio.open(rst_path) as src:
        out_image, out_transform = mask(src, [polygon_geom], crop = True, all_touched = all_touched, nodata = src.nodata)
        out_meta = src.meta.copy()

    # Update metadata for the clipped image
    out_meta.update({"driver": "GTiff",
                     "height": out_image.shape[1],
                     "width": out_image.shape[2],
                     "transform": out_transform,
                     "compress": "deflate"
                    })

    # Write the clipped image to disk
    with rasterio.open(out_path, "w", **out_meta) as dest:
        dest.write(out_image)

def clip_rst_by_multi_plgs(rst_path, shp_folder, out_folder, all_touched = True):
    """
    Clips a single raster by multiple polygons, each from different shapefiles stored in a folder.

    Parameters:
    - rst_path (str): Path to the raster file to be clipped.
    - shp_folder (str): Directory containing multiple shapefiles, each with one or more polygons.
    - out_folder (str): Directory where the clipped rasters will be saved.
    - all_touched (bool): If True (default), all pixels touched by the polygons will be included in the mask.
                          If False, only pixels whose center is within the polygons are included.

    The function iterates over all shapefiles in the given folder, clipping the specified
    raster with each polygon from each shapefile. Each clipped raster is saved with a name
    that combines the base names of the raster and the shapefile for identification.
    """
    for shapefile_filename in os.listdir(shp_folder):
        if shapefile_filename.endswith(".shp"):
            shp_path = os.path.join(shp_folder, shapefile_filename)
            
            # Define output path and name
            raster_base_name = os.path.splitext(os.path.basename(rst_path))[0]
            shapefile_base_name = os.path.splitext(shapefile_filename)[0]
            output_name = f"{raster_base_name}_{shapefile_base_name}.tif"
            out_path = os.path.join(out_folder, output_name)

            # Clip the raster using the specified polygon and all_touched parameter
            clip_rst_by_plg(rst_path, shp_path, out_path, all_touched = all_touched)

# click and run
if __name__ == "__main__":
    # specify the raster path to be clipped
    in_path = '/home/group/cascadetuholske/data/interim/ROSES-LCLUC22-Arabia/DynamicWorld_2020/reclassify_dw_2020.tif'

    # specify the folder containing multiple shapefiles
    shp_folder = '/home/group/cascadetuholske/data/interim/ROSES-LCLUC22-Arabia/0_Country_shp/'

    # specify the output path to store the clipped tiffs
    out_folder = '/home/group/cascadetuholske/data/interim/ROSES-LCLUC22-Arabia/0_Country_shp/'

    clip_rst_by_multi_plgs(in_path, shp_folder, out_folder)

