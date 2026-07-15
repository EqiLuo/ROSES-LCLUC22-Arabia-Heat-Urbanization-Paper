import os
import rasterio
import numpy as np
import pandas as pd
import dask.array as da

def calculate_population_on_lclu_change(lcluc_path, pop_path, chunks='auto'):
    # Open the LCLU change raster
    with rasterio.open(lcluc_path) as lcluc_src:
        lcluc_data = da.ma.masked_equal(da.from_array(lcluc_src.read(1), chunks=chunks), lcluc_src.nodatavals[0])

    # Open the population change raster
    with rasterio.open(pop_path) as pop_src:
        pop_data = da.ma.masked_equal(da.from_array(pop_src.read(1), chunks=chunks), pop_src.nodatavals[0])

    # Get unique LCLU change classes from the matrix
    unique_lcluc = da.unique(lcluc_data).compute()

    # Initialize a dictionary to hold the total population change for each LCLU change class
    pop_distribution = {lcluc: 0 for lcluc in unique_lcluc}

    # Calculate the total population change for each LCLU change class
    for lcluc in unique_lcluc:
        mask = lcluc_data == lcluc  # Create a mask for the current LCLU change class
        # Use the mask to select the corresponding population changes and sum them up
        pop_distribution[lcluc] = pop_data[mask].sum().compute()

    return pop_distribution

# click and run
if __name__ == "__main__":
    # Directories containing your raster files
    lclu_change_dir = '/home/m63q478/00_code/ROSES-LCLUC22-Arabia/03_dataAnalysis/input/02_raster/country_level/lcluc_2000-2020'
    pop_dir = '/home/m63q478/00_code/ROSES-LCLUC22-Arabia/03_dataAnalysis/input/02_raster/country_level/pop_2020'
    
    results = []  # To store the results of each file pair
    
    # Iterate through each country
    for lcluc_file in os.listdir(lclu_change_dir):
        if lcluc_file.endswith(".tif"):
            # Extract the base name without extension
            base_name_lcluc = os.path.splitext(lcluc_file)[0]
            # Split on underscore and drop the first 3 part and last part (.tif already removed)
            parts = base_name_lcluc.split('_')[3:]
            country_name = '_'.join(parts)
        
            pop_file = f"ghs_pop_2020_{country_name}_30m.tif"  # Match with the naming convention of pop change layer
        
            lcluc_path = os.path.join(lclu_change_dir, lcluc_file)
            pop_path = os.path.join(pop_dir, pop_file)
        
            print(lcluc_path)
            print(pop_path)
        
            # Calculate the population change distribution for the current pair
            pop_distribution = calculate_population_on_lclu_change(lcluc_path, pop_path)
        
            # Convert the distribution to a DataFrame and append to the results list
            df_pop = pd.DataFrame(list(pop_distribution.items()), columns=['LCLU Change Class', 'Pop 2020'])
            df_pop['Country'] = country_name  # Optionally, add the file name for reference
            results.append(df_pop)

    # Concatenate all DataFrames in the results list into a single DataFrame
    final_df = pd.concat(results, ignore_index=True)
    
    # Save the final DataFrame to a CSV file
    final_csv_path = '/home/m63q478/00_code/ROSES-LCLUC22-Arabia/03_dataAnalysis/pop_with_lcluc/ghspop_2020_on_lclu_country_level.csv'
    final_df.to_csv(final_csv_path, index=False)


