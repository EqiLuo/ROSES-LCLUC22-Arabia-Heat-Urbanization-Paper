import os 
import geopandas as gpd
from shapely.geometry import box
import rasterio
from rasterio.mask import mask

# Disable the use of PYGEOS for Geopandas to avoid any potential compatibility issues.
os.environ['USE_PYGEOS'] = '0'

#clip the merged raster file by the bounding box of the polygon (not the exact boundary of the polygon)
def clip_rst_by_plg_bbox(rst_path, shp_path, out_path, all_touched = True):
     """
    Clips a raster file by the bounding box of the first polygon in a shapefile. 
    
    Parameters:
    - rst_path (str): Path to the raster file to be clipped.
    - shp_path (str): Path to the shapefile containing the polygon.
    - out_path (str): Path where the clipped raster will be saved.

    The function reads the polygon's bounding box from the shapefile, creates a Shapely geometry
    for the bounding box, and clips the raster to this bounding box. The clipped raster is saved with updated
    metadata and compression. The output retains the nodata value from the original raster.
    """
    
    # Load the polygon shapefile
    gdf = gpd.read_file(shp_path)

    # Get the bounding box of the polygon geometry
    bbox = gdf.total_bounds  # total_bounds returns a tuple (minx, miny, maxx, maxy)

    # Create a Shapely geometry object for the bounding box
    bbox_polygon = box(*bbox)  # Unpack the tuple into the box function

    # Clip the raster using the bounding box
    with rasterio.open(rst_path) as src:
        out_image, out_transform = rasterio.mask.mask(src, [bbox_polygon], crop = True, all_touched = all_touched, nodata=src.nodata)
        out_meta = src.meta.copy()

    # Update metadata for the clipped image
    out_meta.update({
        "driver": "GTiff",
        "height": out_image.shape[1],
        "width": out_image.shape[2],
        "transform": out_transform,
        "compress": "deflate"
    })

    # Write the clipped image to disk
    with rasterio.open(out_path, "w", **out_meta) as dest:
        dest.write(out_image)

    print(f"Clipped GeoTIFF saved to {out_path}")
    
    
# click & run
if __name__ == "__main__":
    # specify the raster path to be clipped
    in_path = '/home/group/cascadetuholske/data/interim/ROSES-LCLUC22-Arabia/ESA_WC_2020/mosaic_esa_wc_2020_v2.tif'

    # specify the polygon path 
    plg_path = '/home/m63q478/analysis/Arabia/boundary/Arabia_analysis_area.shp'

    # specify the output path to store the merged tiff
    out_path = '/home/group/cascadetuholske/data/interim/ROSES-LCLUC22-Arabia/ESA_WC_2020/clip_esa_wc_2020.tif'
    
    # run the function 
    clip_rst_by_plg_bbox(in_path, plg_path, out_path)


