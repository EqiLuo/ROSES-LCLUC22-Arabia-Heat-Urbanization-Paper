import os
import geopandas as gpd
import rasterio
from rasterio.mask import mask

# Disable the use of PYGEOS for Geopandas to avoid any potential compatibility issues.
os.environ['USE_PYGEOS'] = '0'

# clip the raster dataset by a single polygon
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

# click and run
if __name__ == "__main__":
    # specify file paths
    rst_path = '/home/m63q478/04-Eqi-Data-Folder/ROSES-LCLUC22-Arabia/GLCLU2000-2020/00_raw/2005/Reclassified-LCLU-2005.tif'
    shp_path = '/home/m63q478/00-code/ROSES-LCLUC22-Arabia/03_dataAnalysis/00-input/01_shpfile/Arabian_Peninsula_Study_Area_merge.shp'
    out_path = '/home/m63q478/04-Eqi-Data-Folder/ROSES-LCLUC22-Arabia/GLCLU2000-2020/00_raw/2005/clipped-LCLU-2005.tif'
    
    # clip the raster
    clip_rst_by_plg(rst_path, shp_path, out_path)