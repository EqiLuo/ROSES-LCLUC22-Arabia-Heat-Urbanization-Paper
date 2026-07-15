# Dependencies 
import os
import glob 
import xarray as xr
import dask
import rioxarray as rio
import pandas as pd
import numpy as np
import geopandas as gpd
import rasterio
import matplotlib.pyplot as plt

fn_lst = "/home/m63q478/04-Eqi-Data-Folder/ROSES-LCLUC22-Arabia/Landsat-LST/07-Mosaic-AP-Full/2000/Mean-Annual-LST-2000-Arabian-Peninsula.tif"
fn_count = "/home/m63q478/04-Eqi-Data-Folder/ROSES-LCLUC22-Arabia/Landsat-LST/07-Mosaic-AP-Full/2000/ObsCount-2000-Arabian-Peninsula.tif"

lst_2000 = rio.open_rasterio(fn_lst, masked = True)
count_2000 = rio.open_rasterio(fn_count, masked = True)

# create a mask
mask = count_2000 > 12

# Apply pixel count mask to 2000 data
lst_2000_masked = lst_2000.where(mask)

lst_2000_masked.rio.to_raster(
    '/home/m63q478/04-Eqi-Data-Folder/ROSES-LCLUC22-Arabia/Landsat-LST/07-Mosaic-AP-Full/2000/Mean-Annual-LST-2000-Arabian-Peninsula-Maksed.tif',
    driver='GTiff',
    dtype='float32',
    nodata=np.nan,
    BIGTIFF='YES',
    compress='deflate'
)
