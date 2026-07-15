import rasterio
import numpy as np
import os
from pathlib import Path

def apply_keyarea_mask(input_raster, keyarea_mask, output_raster):
    """
    Apply key area mask to input raster, setting masked areas to NoData.
    """
    try:
        with rasterio.open(input_raster) as src, \
             rasterio.open(keyarea_mask) as mask:
            
            data = src.read(1)
            mask_data = mask.read(1)
            nodata_value = src.nodata
            
            masked_data = data.copy()
            masked_data[mask_data != 1] = nodata_value
            
            # Ensure output directory exists
            os.makedirs(os.path.dirname(output_raster), exist_ok=True)
            
            kwargs = src.meta.copy()
            kwargs.update({
                'compress': 'deflate',
                'nodata': nodata_value,
                "BIGTIFF": "YES"
            })
            
            with rasterio.open(output_raster, 'w', **kwargs) as dst:
                dst.write(masked_data, 1)
                
        print(f"Processed: {os.path.basename(input_raster)}")
        
    except Exception as e:
        print(f"Error processing {os.path.basename(input_raster)}: {str(e)}")

# Define paths
keyarea_mask = "/home/m63q478/00-code/ROSES-LCLUC22-Arabia/03_dataAnalysis/input/02_raster/04_focus_area/Updated_Focus_Area_Arabian_Peninsula.tif"
input_dir = "/home/m63q478/00-code/ROSES-LCLUC22-Arabia/03_dataAnalysis/input/02_raster/01_ocean_masked/data"
output_dir = "/home/m63q478/00-code/ROSES-LCLUC22-Arabia/03_dataAnalysis/input/02_raster/00_keyarea_masked"

# Process all TIF files in the directory
for input_file in Path(input_dir).glob("*.tif"):
    output_file = Path(output_dir) / input_file.name
    apply_keyarea_mask(str(input_file), keyarea_mask, str(output_file))