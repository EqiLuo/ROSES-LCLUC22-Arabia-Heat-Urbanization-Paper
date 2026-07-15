# Import libraries
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import seaborn as sns
import os

# Load data
df = pd.read_csv('/home/m63q478/00-code/ROSES-LCLUC22-Arabia/03_dataAnalysis/00-input/03_csv/01-Pop-Analysis/00-pop-analysis-inputs-AP.csv')
print(f"Data loaded. Shape: {df.shape}")

# Define transition types to check
transition_types_to_check = ['Cropland to Water',
                   'Barren to Water',
                   'Vegetation to Water',
                   'Barren to Vegetation',
                   'Barren to Cropland',
                   'Vegetation to Cropland',
                   'Vegetation Unchanged',
                   'Vegetation to Built-up',
                   'Barren to Built-up',
                   'Water Unchanged',
                   'Water to Vegetation',
                   'Built-up Unchanged',
                   'Cropland Unchanged',
                   'Cropland to Built-up',
                   'Cropland to Vegetation',
                   'Barren Unchanged',
                   'Vegetation to Barren',
                   'Water to Cropland',
                   'Cropland to Barren',
                   'Water to Barren',
                   'Water to Built-up']

# Filter to only include transition types that exist in the data
available_transitions = df['lclu_change_desc'].unique()
valid_transitions = [t for t in transition_types_to_check if t in available_transitions]
print(f"Found {len(valid_transitions)} valid transitions out of {len(transition_types_to_check)}")

# Plot 1: LST change distributions
plt.figure(figsize=(18, 32))

for i, transition in enumerate(valid_transitions):
    plt.subplot(7, 3, i+1)
    subset = df[df['lclu_change_desc'] == transition]['lst_change']
    
    # Calculate the 1st and 99th percentiles
    p1 = np.percentile(subset, 1)
    p99 = np.percentile(subset, 99)
    
    # Create histogram with KDE
    sns.histplot(subset, bins="auto", kde=True, alpha=0.4,)
    
    # Add vertical lines for percentiles
    plt.axvline(x=p1, color='r', linestyle='--', alpha=0.6, label=f'1 percentile: {p1:.2f}°C')
    plt.axvline(x=p99, color='g', linestyle='--', alpha=0.6, label=f'99 percentile: {p99:.2f}°C')
    plt.axvline(x=0, color='k', linestyle='-', alpha=0.5)
    
    plt.title(f'{transition}\n(n={len(subset):,}, mean={subset.mean():.2f}°C, std={subset.std():.2f}°C)')
    plt.xlabel('LST Change (°C)')
    plt.legend()
    plt.grid(True, alpha=0.3)

plt.tight_layout()
plt.savefig('/home/m63q478/00-code/ROSES-LCLUC22-Arabia/03_dataAnalysis/05-lst-lcluc-analysis/out-fig-histgram/00-multi-panel-hist-lst-change-on-lcluc-BAH.png', dpi=300, bbox_inches='tight')
plt.show()

# Plot 2: LST 2000 vs 2020 distributions
plt.figure(figsize=(18, 32))

for i, transition in enumerate(valid_transitions):
    plt.subplot(7, 3, i+1)
    
    # Get subsets for both years
    subset_2000 = df[df['lclu_change_desc'] == transition]['lst_2000']
    subset_2020 = df[df['lclu_change_desc'] == transition]['lst_2020']
    
    # Calculate stats
    mean_2000 = subset_2000.mean()
    std_2000 = subset_2000.std()
    mean_2020 = subset_2020.mean()
    std_2020 = subset_2020.std()
    delta_mean = mean_2020 - mean_2000
    delta_std = std_2020 - std_2000
    
    # Plot histograms with transparency
    sns.histplot(subset_2000, bins="auto", color='#0A9F9D', alpha=0.4, kde=True, label=None)
    sns.histplot(subset_2020, bins="auto", color='#E54E21', alpha=0.4, kde=True, label=None)
    
    # Add vertical lines for means
    plt.axvline(x=mean_2000, color='#0A9F9D', linestyle='--', alpha=0.7, label=f'Mean 2000: {mean_2000:.2f}°C')
    plt.axvline(x=mean_2020, color='#E54E21', linestyle='--', alpha=0.7, label=f'Mean 2020: {mean_2020:.2f}°C')
    
    plt.title(f'{transition} (n={len(subset_2000):,})\n'
              f'Δ Mean: {delta_mean:.2f}°C, Δ Std: {delta_std:.2f}°C')
    plt.xlabel('Land Surface Temperature (°C)')
    plt.legend()
    plt.grid(True, alpha=0.3)

plt.tight_layout()
plt.savefig('/home/m63q478/00-code/ROSES-LCLUC22-Arabia/03_dataAnalysis/05-lst-lcluc-analysis/out-fig-histgram/00-multi-panel-hist-lst-values-on-lcluc-BAH.png', dpi=300, bbox_inches='tight')
plt.show()

print("Done!")