########################################################################################
#
#   download_lclu_tiles.py
# 
#   Eqi Luo, March 2024
#
#   This script downloads and organizes Land Cover Land Use (LCLU) TIFF tiles by year 
#   (2005, 2010, and 2015)
#
########################################################################################


import os
import requests

def download_file(url, base_folder_path):
    """
    Downloads a file from a given URL and saves it in a specified base folder path, organizing by year.
    
    Parameters:
    - url (str): The URL of the file to be downloaded.
    - base_folder_path (str): The base folder path where the file will be saved, organized by year.
    """
    # Extract the year from the URL (assuming it's the directory just before the file name)
    year = url.split('/')[-2]
    folder_path = os.path.join(base_folder_path, year)
    
    # Create the year folder if it doesn't exist
    os.makedirs(folder_path, exist_ok=True)

    # Construct the filename for the downloaded file
    filename = os.path.join(folder_path, os.path.basename(url))

    # Download the file
    response = requests.get(url)
    if response.status_code == 200:  # Check if the request was successful
        with open(filename, 'wb') as file:
            file.write(response.content)
    else:
        print(f"Failed to download {url}")

def batch_download_from_file(file_path, base_folder_path):
    """
    Reads a list of URLs from a text file and proceeds with the download process, organizing downloads by year.
    
    Parameters:
    - file_path (str): The path to the text file containing URLs to be downloaded.
    - base_folder_path (str): The base folder path where files will be organized and saved by year.
    """
    with open(file_path, 'r') as file:
        urls = file.read().splitlines()

    for url in urls:
        download_file(url, base_folder_path)

if __name__ == "__main__":
    # Example usage:
    file_path = '/home/m63q478/00_code/ROSES-LCLUC22-Arabia/dataDownload/download_urls/GLAD_LCLU_2005_2010_2015.txt'  # Update this path to your text file
    base_folder_path = '/home/m63q478/grp-ct/data/raw/LCLU/GLCLU2000-2020/'  # Update this path to your base directory
    
    batch_download_from_file(file_path, base_folder_path)




