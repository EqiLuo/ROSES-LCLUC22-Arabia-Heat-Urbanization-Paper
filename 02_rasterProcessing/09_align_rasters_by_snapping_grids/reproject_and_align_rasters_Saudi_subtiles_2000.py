########################################################################################
#
#   reproject_and_align_rasters.py
#
#   Eqi Luo, February 2024
#
#   This script is designed to iterate over population raster files within a specified
#   directory, reprojecting and aligning each to its corresponding Land Cover Land Use
#   (LCLU) raster based on predefined naming conventions. 
#   
#   The goal is to ensure that the population layers match the spatial properties of 
#   the LCLU layers, facilitating accurate analysis across different geographic datasets. 
#
#   The output rasters are saved with float32 data type to maintain consistency with 
#   the input population layers, applying necessary spatial transformations to align 
#   with the reference LCLU grids.
#
#   The script supports flexibility in directory structure and file naming conventions,
#   requiring minimal adjustments for deployment in varied analytical contexts.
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
            "dtype": 'float32'  # Ensuring output data type is float32 for consistency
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

def main(population_dir, lclu_dir, output_dir):
    """
    Processes each population raster in a directory, reprojects and aligns it to its corresponding
    LCLU raster based on naming conventions, and saves the output in a specified directory.

    Parameters:
    - population_dir: Directory containing population raster files.
    - lclu_dir: Directory containing LCLU raster files.
    - output_dir: Directory where reprojected rasters will be saved.
    """
    for pop_file in os.listdir(population_dir):
        if pop_file.startswith("worldpop_uncon_2000") and pop_file.endswith(".tif"):
            # Inline extraction of the country name from the population file name
            parts = pop_file.split('_')
            country_name = '_'.join(parts[3:-1])  # Assumes country name may include underscores

            lclu_file = f"GLCLU2000_{country_name}.tif"
            
            if lclu_file in os.listdir(lclu_dir):
                target_raster_path = os.path.join(population_dir, pop_file)
                reference_raster_path = os.path.join(lclu_dir, lclu_file)
                # Constructing the output filename to retain 'worldpop', 'year', country name, and '30m'
                output_filename = f"{parts[0]}_{parts[2]}_{country_name}_{parts[-1]}"
                output_raster_path = os.path.join(output_dir, output_filename)
                
                print(f"Processing {pop_file} against {lclu_file}")
                reproject_raster(target_raster_path, reference_raster_path, output_raster_path)
                print(f"Output saved to {output_raster_path}")
            else:
                print(f"No corresponding LCLU file found for {pop_file}")
    

if __name__ == "__main__":
    # Directories containing the population and LCLU rasters and where to save outputs
    population_dir = '/home/m63q478/grp-ct/data/interim/ROSES-LCLUC22-Arabia/WorldPop/sum_30m/Saudi_Arabia/Saudi_Arabia_2000_30m'  # Update this path
    lclu_dir = '/home/m63q478/grp-ct/data/interim/ROSES-LCLUC22-Arabia/WorldPop/sum_30m/Saudi_Arabia/Saudi_Arabia_2000_glad_lclu_subtiles'  # Update this path
    output_dir = '/home/m63q478/grp-ct/data/interim/ROSES-LCLUC22-Arabia/WorldPop/aligned_30m/2000/Saudi_Aarabia_2000'  # Update this path
    
    # Execute the main function
    main(population_dir, lclu_dir, output_dir)
