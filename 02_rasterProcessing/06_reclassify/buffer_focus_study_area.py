import rasterio
import numpy as np
from scipy import ndimage

def create_circular_kernel(radius):
   """Create a circular kernel for buffering"""
   y, x = np.ogrid[-radius:radius + 1, -radius:radius + 1]
   return (x*x + y*y <= radius*radius).astype(np.uint8)

def create_buffered_raster(input_path, output_path, kernel_radius=33):
   """
   Creates a buffered raster where target pixels (value=1) are buffered with specified radius.
   Uses binary dilation with circular kernel to create smooth buffer areas.
   
   Args:
       input_path (str): Path to input raster
       output_path (str): Path to save output raster
       kernel_radius (int): Radius for circular buffer in pixels (default=33)
   
   Output raster values:
       255: Nodata areas
       0: Valid areas outside buffer
       1: Target areas and their buffers
   """
   
   with rasterio.open(input_path) as src:
       # Read first band of input raster
       data = src.read(1)
       
       # Create circular kernel for buffering
       kernel = create_circular_kernel(kernel_radius)
       
       # Identify valid (non-nodata) areas
       valid_mask = (data != 255)
       
       # Initialize output with nodata values
       result = np.full_like(data, 255)
       
       # Set valid areas to 0 initially
       result[valid_mask] = 0
       
       # Apply circular buffer to target pixels (value=1)
       # Uses binary dilation constrained by valid_mask
       dilated = ndimage.binary_dilation(
           data == 1,
           kernel,
           mask=valid_mask
       )
       
       # Set buffered areas to 1
       result[dilated] = 1
       
       # Copy metadata from input and set nodata value
       output_meta = src.meta.copy()
       output_meta.update({
           'nodata': 255,
           'compress': 'deflate'
           })
       
       # Save output raster
       with rasterio.open(output_path, 'w', **output_meta) as dst:
           dst.write(result, 1)


if __name__ == "__main__":
    input_path = "/home/m63q478/00_code/ROSES-LCLUC22-Arabia/03_dataAnalysis/input/02_raster/Focus_Area_Unbuffered_withAg.tif"
    output_path = "/home/m63q478/00_code/ROSES-LCLUC22-Arabia/03_dataAnalysis/input/02_raster/Focus_Area.tif"
    
    # Create buffer with 33-pixel radius
    create_buffered_raster(input_path, output_path, kernel_radius=33)
