"""
Export common valid pixels to flat CSVs for downstream analysis.

Columns: lclu_2000, lclu_2010, lclu_2020, lclu_change, lst_2000, lst_2010, lst_2020
Only pixels valid across all three LST epochs are retained.

All input rasters are float32 with NaN as nodata.
LST inputs are in Kelvin; converted to Celsius on export.
LCLU kept as float through dropna, then cast to int.
"""
import sys
import logging
from pathlib import Path
 
import numpy as np
import dask
import rioxarray as rxr
import xarray as xr
from dask.diagnostics import ProgressBar
 
# ---------------------------------------------------------------------------
# Configuration
# ---------------------------------------------------------------------------
BASE_DIR = Path(
    "/home/m63q478/04-Eqi-Data-Folder/ROSES-LCLUC22-Arabia/"
    "01-Revision/2010-revision"
)
OUT_DIR = BASE_DIR / "output"

LST_PATHS = {
    2000: BASE_DIR / "07-Mean-Annual-LST-2000-filtered-ArabianPeninsula.tif",
    2010: BASE_DIR / "07-Mean-Annual-LST-2010-filtered-ArabianPeninsula.tif",
    2020: BASE_DIR / "07-Mean-Annual-LST-2020-filtered-ArabianPeninsula.tif",
}
LCLU_PATHS = {
    2000: BASE_DIR / "02-GLAD-LCLU-ArabianPeninsula-2000.tif",
    2010: BASE_DIR / "02-GLAD-LCLU-ArabianPeninsula-2010.tif",
    2020: BASE_DIR / "02-GLAD-LCLU-ArabianPeninsula-2020.tif",
}

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
)
log = logging.getLogger(__name__)


# ---------------------------------------------------------------------------
# Helper
# ---------------------------------------------------------------------------
def load_lazy(path: Path) -> xr.DataArray:
    log.info("Lazy-loading %s", path.name)
    return rxr.open_rasterio(
        path, masked=True, chunks="auto"
    ).squeeze("band", drop=True)


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------
def main() -> int:
    OUT_DIR.mkdir(parents=True, exist_ok=True)

    # --- Lazy-load (all float32, NaN nodata) ---
    lst = {yr: load_lazy(p) for yr, p in LST_PATHS.items()}
    lclu = {yr: load_lazy(p) for yr, p in LCLU_PATHS.items()}

    # --- Build Dataset (keep everything float32 to preserve NaN) ---
    log.info("Building lazy Dataset")
    ds = xr.Dataset({
        "lclu_2000": lclu[2000],
        "lclu_2010": lclu[2010],
        "lclu_2020": lclu[2020],
        "lst_2000":  lst[2000] - 273.15,
        "lst_2010":  lst[2010] - 273.15,
        "lst_2020":  lst[2020] - 273.15,
    })

    # --- To dask DataFrame, drop NaN (= common valid pixel mask) ---
    log.info("Converting to dask DataFrame")
    ds = ds.unify_chunks()
    ddf = ds.to_dask_dataframe().reset_index(drop=True)
    ddf = ddf.dropna()

    # --- Now safe to cast LCLU to int ---
    ddf["lclu_2000"] = ddf["lclu_2000"].astype(np.int8)
    ddf["lclu_2010"] = ddf["lclu_2010"].astype(np.int8)
    ddf["lclu_2020"] = ddf["lclu_2020"].astype(np.int8)
    ddf["lclu_change"] = (ddf["lclu_2000"] * 10 + ddf["lclu_2020"]).astype(np.int16)

    # Round LST to 2 decimals
    for col in ["lst_2000", "lst_2010", "lst_2020"]:
        ddf[col] = ddf[col].round(2)

    ddf = ddf[["lclu_2000", "lclu_2010", "lclu_2020", "lclu_change",
               "lst_2000", "lst_2010", "lst_2020"]]

    # --- Write ---
    out_pattern = str(OUT_DIR / "pixels-*.csv")
    log.info("Writing to %s (up to 10 partitions in parallel)", out_pattern)
    with dask.config.set(scheduler="threads", num_workers=10), ProgressBar():
        ddf.to_csv(out_pattern, index=False)

    log.info("Done.")
    return 0


if __name__ == "__main__":
    sys.exit(main())