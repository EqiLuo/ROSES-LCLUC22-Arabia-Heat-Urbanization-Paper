# Load necessary libraries
library(ggplot2)
library(dplyr)
library(scales)

# Read the CSV file
# Replace with your actual file path if different
df <- read.csv("../../00-input/03_csv/01-Pop-Analysis/01-pop-analysis-inputs-clean-UAE.csv")

# Define the land use classes of interest
lcluc_classes <- c("Barren Unchanged", "Built-up Unchanged", "Barren to Built-up")

# Filter to these classes and create a new dataframe we'll work with
filtered_df <- df %>%
  filter(lclu_change_desc %in% lcluc_classes)

# Define custom colors to match the Python plot
custom_colors <- c("Barren Unchanged" = "#DC863B", 
                   "Built-up Unchanged" = "#899DA4", 
                   "Barren to Built-up" = "#E54E21")

# Create the plot
ggplot(filtered_df, aes(x = lst_change, weight = pop_change, fill = lclu_change_desc)) +
  # Use position="identity" to overlay histograms and make them partially transparent
  geom_histogram(bins = 100, alpha = 0.3, position = "identity", 
                 color = NA) +  # No edge color for the bars themselves
  
  # Add a line on top of each histogram for better visibility
  geom_freqpoly(aes(color = lclu_change_desc), bins = 100, linewidth = 1) +
  
  # Add labels and title
  labs(x = "Change in Land Surface Temperature (∆LST °C)",
       y = "Population Change (sqrt transformed)",
       title = "Population Exposed to Temperature Changes by Land Use Change Type") +
  
  # Customize colors
  scale_fill_manual(values = custom_colors, name = "Land Use Class") +
  scale_color_manual(values = custom_colors, name = "Land Use Class") +
  
  # Add a grid and customize theme
  theme_minimal() +
  theme(
    panel.grid.major = element_line(color = "gray80", linetype = "dashed"),
    panel.grid.minor = element_line(color = "gray90", linetype = "dotted"),
    legend.position = "right",
    plot.title = element_text(hjust = 0.5, size = 12),
    axis.title = element_text(size = 10),
    legend.title = element_text(size = 10)
  ) +
  
  scale_y_continuous(trans = "sqrt", 
                     labels = scales::comma)+
  
  # Set x-axis limits similar to your plot
  scale_x_continuous(limits = c(-10, 20), breaks = seq(-10, 15, by = 5)) +
  coord_cartesian(xlim = c(-10, 15))