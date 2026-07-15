# load packages
import rasterio
import glob
import os

# Function to check metadata consistency
def check_consistency(files):
    with rasterio.open(files[0]) as ref:
        ref_meta = (ref.width, ref.height, ref.crs, ref.transform)

    for file in files[1:]:
        with rasterio.open(file) as src:
            src_meta = (src.width, src.height, src.crs, src.transform)
            if src_meta != ref_meta:
                raise ValueError(f"Metadata mismatch found in file: {file}")
                

# Function to satck multiple rasters
def stack_rasters(input_files, output_path):
    """
    Stack multiple single-band rasters into a multi-band raster.

    Parameters:
    - input_files: List of paths to the raster files.
    - output_path: Full path to save the output multi-band raster.
    """
    # Check consistency of all input files
    check_consistency(input_files)

    # Read metadata from the first raster
    with rasterio.open(input_files[0]) as src0:
        meta = src0.meta
    
    # Update metadata to reflect the number of layers
    meta.update(count=len(input_files), compress='deflate')

    # Write output raster
    with rasterio.open(output_path, 'w', **meta) as dst:
        for id, layer in enumerate(input_files, start=1):
            with rasterio.open(layer) as src1:
                dst.write_band(id, src1.read(1))  # Write each layer
    print(f"Output saved to {output_path}")

# 
if __name__ == "__main__":
    # Define the directory containing the raster files
    in_dir = "/home/m63q478/grp-ct/data/raw/LCLU/MCD12Q1v061/LC_Type5"
    out_path = "/home/m63q478/grp-ct/data/interim/ROSES-LCLUC22-Arabia/MCD12Q1v061/compiled/compiled_MCD12Q1.061_LC_Type5.tif"
    
    # Create a list of raster files
    input_files = glob.glob(os.path.join(in_dir, '*.tif'))

    # Sort files if needed
    input_files.sort() 
    
    # Call the function to stack rasters
    stack_rasters(input_files, out_path)