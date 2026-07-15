########################################################################################
#
#   reproject_and_align_raster.py
#
#   Eqi Luo, February 2024
#
#
########################################################################################


import os
import rasterio
from rasterio.enums import Resampling
from rasterio.warp import reproject

def reproject_raster(target_raster_path, reference_raster_path, output_raster_path):
    """
    Reprojects a target raster to match the spatial properties of a reference raster.

    Parameters:
    - target_raster_path: Path to the target raster that needs to be reprojected.
    - reference_raster_path: Path to the reference raster whose properties will be adopted.
    - output_raster_path: Path where the reprojected raster will be saved.
    """

    # Open the reference raster to read its spatial properties like transform, CRS, width, and height
    with rasterio.open(reference_raster_path) as ref:
        affine = ref.transform
        crs = ref.crs
        width = ref.width
        height = ref.height

    # Open the target raster, reproject and align it to match the spatial properties of the reference raster
    with rasterio.open(target_raster_path) as target:
        # Copy the metadata from the target raster and update it based on the reference raster
        out_meta = target.meta.copy()
        out_meta.update({
            "driver": "GTiff",  # GeoTIFF format
            "height": height,  # Height from reference raster
            "width": width,  # Width from reference raster
            "transform": affine,  # Affine transform from reference raster
            "crs": crs,  # Coordinate Reference System from reference raster
            "compress": "DEFLATE",  # Compression to reduce file size
            #"dtype": 'float32'  # Ensuring output data type is float32 for consistency
        })

        # Perform the reprojection and save the output
        with rasterio.open(output_raster_path, "w", **out_meta) as dest:
            for i in range(1, target.count + 1):
                reproject(
                    source=rasterio.band(target, i),  # Source band from target raster
                    destination=rasterio.band(dest, i),  # Destination band in output raster
                    src_transform=target.transform,  # Original transform of target raster
                    src_crs=target.crs,  # Original CRS of target raster
                    dst_transform=affine,  # Target transform to align with reference raster
                    dst_crs=crs,  # Target CRS to align with reference raster
                    resampling=Resampling.nearest  # Resampling method
                )

if __name__ == "__main__":
    # Directories containing the population and LCLU rasters and where to save outputs
    input_path = '/home/m63q478/00-code/ROSES-LCLUC22-Arabia/03_dataAnalysis/input/02_raster/01-Whole-AP/BiLISA-Cluster-2000-2020-ArabianPeninsula.tif'  # Update this path
    ref_path = '/home/m63q478/00-code/ROSES-LCLUC22-Arabia/03_dataAnalysis/input/02_raster/01-Whole-AP/GLAD-LCLU-ArabianPeninsula-2000.tif'  # Update this path
    output_path = '/home/m63q478/00-code/ROSES-LCLUC22-Arabia/03_dataAnalysis/input/02_raster/01-Whole-AP/BiLISA-Cluster-2000-2020-ArabianPeninsula-snapped.tif'  # Update this path
    
    # Execute the main function
    reproject_raster(input_path, ref_path, output_path)
