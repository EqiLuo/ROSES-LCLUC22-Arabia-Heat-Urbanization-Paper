# Filter LST outliers by LCLU class using the IQR method.
# Inputs : one LST GeoTIFF, one LCLU GeoTIFF (must share grid / CRS).
# Output : LST GeoTIFF with per-class outliers set to NaN.

import numpy as np
import rioxarray as rxr

# LCLU classes over which IQR filtering is applied
LCLU_CODES = {
    1: 'Built-up',
    2: 'Cropland',
    3: 'Vegetation',
    4: 'Barren',
    5: 'Water',
}


def filter_lst_outliers_by_lclu(lst_path, lclu_path, out_path, k=3):
    """
    Remove per-class LST outliers using Tukey's IQR rule.

    Parameters
    ----------
    lst_path : str
        Path to input LST GeoTIFF (single band, float).
    lclu_path : str
        Path to input LCLU GeoTIFF (single band, integer codes).
    out_path : str
        Path for the filtered LST GeoTIFF.
    k : float
        IQR multiplier for lower/upper bounds (default 3).
    """
    # Load both rasters; squeeze drops the singleton band dim
    lst = rxr.open_rasterio(lst_path, masked=True).squeeze()
    lclu = rxr.open_rasterio(lclu_path, masked=True).squeeze()

    # Sanity check: rasters must share the same grid
    if lst.shape != lclu.shape:
        raise ValueError(f"Shape mismatch: LST {lst.shape} vs LCLU {lclu.shape}")
    if lst.rio.crs != lclu.rio.crs:
        raise ValueError(f"CRS mismatch: LST {lst.rio.crs} vs LCLU {lclu.rio.crs}")

    # Work on a copy so the original DataArray is untouched
    filtered = lst.copy()

    # Per-class IQR filtering
    for code in LCLU_CODES:
        code_mask = (lclu == code)
        code_data = lst.where(code_mask)

        # Skip classes with no valid pixels
        if code_data.count().item() == 0:
            continue

        Q1 = code_data.quantile(0.25)
        Q3 = code_data.quantile(0.75)
        IQR = Q3 - Q1

        lower = Q1 - k * IQR
        upper = Q3 + k * IQR

        # Outlier = in this class AND outside [lower, upper]
        outlier_mask = code_mask & ((lst < lower) | (lst > upper))

        filtered = filtered.where(~outlier_mask, np.nan)

    # Preserve spatial metadata on export
    filtered.rio.write_crs(lst.rio.crs, inplace=True)
    filtered.rio.write_nodata(np.nan, inplace=True)
    filtered.rio.to_raster(out_path, compress='DEFLATE',BIGTIFF='YES')

    print(f"Saved filtered LST to: {out_path}")


if __name__ == '__main__':
    lst_in = '/home/m63q478/04-Eqi-Data-Folder/ROSES-LCLUC22-Arabia/Landsat-LST/07-Mosaic-AP-Full/2010/Mean-Annual-LST-2010-Arabian-Peninsula-aligned.tif'
    lclu_in = '/home/m63q478/04-Eqi-Data-Folder/ROSES-LCLUC22-Arabia/01-Revision/02-GLAD-LCLU-ArabianPeninsula-2010.tif'
    lst_out = '/home/m63q478/04-Eqi-Data-Folder/ROSES-LCLUC22-Arabia/Landsat-LST/07-Mosaic-AP-Full/2010/Mean-Annual-LST-2010-Arabian-Peninsula-outlier-filtered.tif'

    filter_lst_outliers_by_lclu(lst_in, lclu_in, lst_out, k=3)