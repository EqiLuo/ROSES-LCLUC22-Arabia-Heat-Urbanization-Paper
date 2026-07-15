import pandas as pd
import glob

def concat_csvs_pandas(input_pattern, output_file):
    """
    Concatenate multiple CSVs using pandas.
    Note: This loads all files into memory, so use only for smaller datasets.
    
    Parameters:
    - input_pattern: Glob pattern to match input CSV files (e.g., "path/to/*.csv")
    - output_file: Path to the output concatenated file
    """
    # Get all matching CSV files
    all_files = glob.glob(input_pattern)
    
    if not all_files:
        print(f"No files found matching pattern: {input_pattern}")
        return
    
    # Read and concatenate all CSV files
    df_list = [pd.read_csv(file) for file in all_files]
    combined_df = pd.concat(df_list, ignore_index=True)
    
    # Write to output file
    combined_df.to_csv(output_file, index=False)
    
    print(f"All files concatenated to: {output_file}")

# Example usage:
input_pattern = '/home/m63q478/00-code/ROSES-LCLUC22-Arabia/03_dataAnalysis/input/03_csv/03-lisa-analysis-inputs-clean-*.csv'
output_file = '/home/m63q478/00-code/ROSES-LCLUC22-Arabia/03_dataAnalysis/input/03_csv/03-lisa-analysis-inputs-ArabianPeninsula-clean-combined.csv'

concat_csvs_pandas(input_pattern, output_file)