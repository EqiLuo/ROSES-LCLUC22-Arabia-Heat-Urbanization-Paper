# %% Import libraries
import xarray as xr
import rioxarray as rxr
import numpy as np
from pathlib import Path
from pysal.explore import esda
from pysal.lib import weights
from libpysal.weights import raster
import pandas as pd

# %% Define helper functions
def signed_log(x):
    """Log transformation that preserves sign for skewed data distributions."""
    return np.sign(x) * np.log1p(np.abs(x))

def create_weights_matrix(raster_data):
    """Create a spatial weights matrix from a raster DataArray."""
    w_surface_sp = weights.Queen.from_xarray(raster_data)
    
    w_surface_all = weights.WSP2W(
        weights.WSP(
            w_surface_sp.sparse.astype(float),
            id_order=w_surface_sp.index.tolist()
        )
    )
    w_surface_all.index = w_surface_sp.index
    
    return w_surface_all

def filter_and_prepare_data(pop_series, lst_series, weights_matrix):
    """Filter NoData and zero values, then subset weights matrix accordingly."""
    combined_mask = np.logical_and.reduce((
        pop_series.notna(),      # Remove NoData values in population
        lst_series.notna(),      # Remove NoData values in LST
        pop_series != 0          # Remove zero population change areas
    ))
    
    pop_filtered = pop_series[combined_mask]
    lst_filtered = lst_series[combined_mask]
    
    w_subset = weights.w_subset(weights_matrix, pop_filtered.index)
    w_subset.index = pop_filtered.index
    
    return pop_filtered, lst_filtered, w_subset

# %% Set file paths
data_dir = Path('/path/to/your/folder')  # Update this path

# Input files at 100m (all resampled to match)
ghspop_2000_path = data_dir / 'ghspop_Arabian_Peninsula_100m_2000.tif'
ghspop_2020_path = data_dir / 'ghspop_Arabian_Peninsula_100m_2020.tif'
lst_2000_path = data_dir / '03-Mean-Annual-LST-2000-Arabian-Peninsula-100m.tif'
lst_2020_path = data_dir / '03-Mean-Annual-LST-2020-Arabian-Peninsula-100m.tif'

# Output path
output_path = data_dir / 'ArabianPeninsula-BiLISA-100m.tif'

# %% Load GHS-POP at 100m (native resolution - no disaggregation)
pop_2000 = rxr.open_rasterio(
    ghspop_2000_path,
    chunks='auto',
    masked=True
).squeeze()

pop_2020 = rxr.open_rasterio(
    ghspop_2020_path,
    chunks='auto',
    masked=True
).squeeze()

print(f"Population 2000 shape: {pop_2000.shape}")
print(f"Population 2020 shape: {pop_2020.shape}")

# %% Load LST at 100m (resampled)
lst_2000 = rxr.open_rasterio(
    lst_2000_path,
    chunks='auto',
    masked=True
).squeeze()

lst_2020 = rxr.open_rasterio(
    lst_2020_path,
    chunks='auto',
    masked=True
).squeeze()

print(f"LST 2000 shape: {lst_2000.shape}")
print(f"LST 2020 shape: {lst_2020.shape}")

# %% Calculate change values (2020 - 2000)
pop_change = pop_2020 - pop_2000
lst_change = lst_2020 - lst_2000

print(f"Population change range: {float(pop_change.min())} to {float(pop_change.max())}")
print(f"LST change range: {float(lst_change.min())} to {float(lst_change.max())}")

# %% Optional: Crop to specific extent if needed
# Uncomment and adjust coordinates if you want to test on a subset first
# x_min, x_max = 54.8656766, 55.8298603
# y_min, y_max = 24.7672000, 25.6377066
# pop_change = pop_change.sel(x=slice(x_min, x_max), y=slice(y_max, y_min))
# lst_change = lst_change.sel(x=slice(x_min, x_max), y=slice(y_max, y_min))

# %% NO COARSENING - Already at 100m target resolution
# (This is the key difference from your original 60m workflow)

print("Working at 100m resolution - no coarsening applied")

# %% Create spatial weights matrix using Queen contiguity
w_surface_all = create_weights_matrix(pop_change)

print(f"Weights matrix created: {w_surface_all.n} observations")

# %% Convert DataArrays to Series format for statistical analysis
pop_values = pop_change.to_series()
lst_values = lst_change.to_series()

print(f"Series length before filtering: {len(pop_values)}")

# %% Filter out NoData and zero values
pop_values_filtered, lst_values_filtered, w_surface = filter_and_prepare_data(
    pop_values, lst_values, w_surface_all
)

print(f"Series length after filtering: {len(pop_values_filtered)}")
print(f"Filtered out: {len(pop_values) - len(pop_values_filtered)} pixels")

# %% Apply log transformation to population data to handle skewness
pop_transformed = signed_log(pop_values_filtered)

print(f"Population change transformed (log)")

# %% Standardize variables (z-score normalization)
pop_z = (pop_transformed - pop_transformed.mean()) / pop_transformed.std()
lst_z = (lst_values_filtered - lst_values_filtered.mean()) / lst_values_filtered.std()

# Ensure correct data type for LISA calculation
pop_z = pop_z.astype(np.float64)
lst_z = lst_z.astype(np.float64)

print(f"Variables standardized")
print(f"Pop mean: {pop_z.mean():.6f}, std: {pop_z.std():.6f}")
print(f"LST mean: {lst_z.mean():.6f}, std: {lst_z.std():.6f}")

# %% Calculate bivariate local Moran's I
sig_level = 0.05  # 95% confidence level for significance testing

print(f"Running bivariate LISA with {len(pop_z)} observations...")
print("This may take a while for the full Arabian Peninsula at 100m...")

bv_lisa = esda.moran.Moran_Local_BV(
    pop_z,              # x variable (standardized population change)
    lst_z,              # y variable (standardized LST change)
    w_surface,          # spatial weights
    n_jobs=-1           # use all available cores for parallel processing
)

print("LISA calculation complete")

# %% Create a Series for significant clusters
sig_bv = pd.Series(
    bv_lisa.q * (bv_lisa.p_sim <= sig_level),
    index=pop_z.index,
)


# %% Convert results to spatial format for export
lisa_da = raster.w2da(
    sig_bv,
    w_surface,
).rio.write_crs("EPSG:4326")  # Set coordinate reference system to WGS84

print(f"LISA raster shape: {lisa_da.shape}")

# %% Prepare and export LISA results
lisa_da = lisa_da.astype('float32')
lisa_da = lisa_da.where(lisa_da != -1, np.nan)
lisa_da.rio.write_nodata(np.nan, encoded=True, inplace=True)

lisa_da.rio.to_raster(
    output_path, 
    compress="DEFLATE"
)

print(f"\nSaved: {output_path}")
print(f"Resolution: 100m")
print("Cluster codes: 0=Non-sig, 1=HH (Growth-Warming), 2=LH (Warming-dominated), 3=LL (Stable), 4=HL (Growth-dominated)")