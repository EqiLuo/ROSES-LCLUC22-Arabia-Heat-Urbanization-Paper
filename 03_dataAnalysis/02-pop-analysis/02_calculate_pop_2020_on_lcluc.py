import rasterio
import numpy as np
import pandas as pd
import dask.array as da

def calculate_population_change_by_lclu_change(lclu_change_raster_path, population_change_raster_path, chunks='auto'):
    # Open the LCLU change raster
    with rasterio.open(lclu_change_raster_path) as lclu_change_src:
        lclu_change_data = da.ma.masked_equal(da.from_array(lclu_change_src.read(1), chunks=chunks), lclu_change_src.nodatavals[0])

    # Open the population change raster
    with rasterio.open(population_change_raster_path) as pop_change_src:
        population_change_data = da.ma.masked_equal(da.from_array(pop_change_src.read(1), chunks=chunks), pop_change_src.nodatavals[0])

    # Get unique LCLU change classes from the matrix
    unique_lclu_changes = da.unique(lclu_change_data).compute()

    # Initialize a dictionary to hold the total population change for each LCLU change class
    population_change_distribution = {lclu_change: 0 for lclu_change in unique_lclu_changes}

    # Calculate the total population change for each LCLU change class
    for lclu_change in unique_lclu_changes:
        mask = lclu_change_data == lclu_change  # Create a mask for the current LCLU change class
        # Use the mask to select the corresponding population changes and sum them up
        population_change_distribution[lclu_change] = population_change_data[mask].sum().compute()

    return population_change_distribution

# Paths to your raster files
lcluc_path = '/home/m63q478/00_code/ROSES-LCLUC22-Arabia/03_dataAnalysis/input/02_raster/LCLUC_Arabian_Peninsula_2000-2020.tif'
pop_path = '/home/m63q478/00_code/ROSES-LCLUC22-Arabia/03_dataAnalysis/input/02_raster/ghspop_Arabian_Peninsula_30m_2020.tif'

if __name__ == "__main__":
    # Calculate the population change distribution by LCLU change
    population_change_distribution = calculate_population_change_by_lclu_change(lcluc_path, pop_path)

    # Create a pandas DataFrame to store the results
    df_population_change = pd.DataFrame(list(population_change_distribution.items()), columns=['LCLU Change Class', 'Total Pop_2020'])
    
    # save the dataframe
    df_population_change.to_csv('pop_2020_on_lcluc_Arabian_Peninsula.csv', index = False)
    
    

