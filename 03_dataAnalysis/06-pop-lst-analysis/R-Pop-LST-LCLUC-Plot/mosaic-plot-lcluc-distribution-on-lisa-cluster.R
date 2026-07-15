# Load necessary packages
library(ggplot2)
library(ggmosaic)
library(colorspace)  # For better color palettes
library(vcd)

# Read original data with all LCLUC types
data_original <- read.csv("../../00-input/03_csv/03-LISA-Analysis/04-lcluc-distribution-on-lisa-cluster-ArabianPeninsula.csv")

# Create a new category column that aggregates less important types
data_original$category_aggregated <- as.character(data_original$lclu_change_desc)

# Define which categories to keep separate and which to group
categories_to_keep <- c(
  "Built-up Unchanged", 
  "Barren to Built-up", 
  "Barren Unchanged")

# Aggregate everything else into "Others"
data_original$category_aggregated[!data_original$category_aggregated %in% categories_to_keep] <- "Others"

# Convert to factor with desired order
data_original$category_aggregated <- factor(data_original$category_aggregated, 
                                            levels = c("Built-up Unchanged", 
                                                       "Barren to Built-up", 
                                                       "Barren Unchanged", 
                                                       "Others"))

# Filter out non-significant clusters
significant_data <- data_original[data_original$lisa_desc != "Not Significant", ]

# Define custom colors for each category
custom_colors <- c(
  "Built-up Unchanged" = "#899DA4",    # grey navy
  "Barren to Built-up" = "#F4B5BD",    # pink
  "Barren Unchanged" = "#FDD262",      # yellow
  "Others" = "#D9D0D3"                 # grey
)

# Now use this new column in your plot
mosaic_plot_modified <- ggplot(significant_data) +
  geom_mosaic(aes(x = product(lisa_desc), 
                  fill = category_aggregated, 
                  weight = count),
              offset = 0.03) +
  labs(title = "Distribution of LCLUC Types Across Population-Temperature Change Clusters",
       x = "LCLUC Category", 
       y = "Proportion") +
  scale_fill_manual(values = custom_colors, name = "LCLUC Types") +
  theme_minimal() +
  theme(axis.text.x = element_text(angle = 45, hjust = 1),
        legend.position = "right",
        plot.title = element_text(hjust = 0.5, size = 14),
        legend.title = element_text(size = 10),
        panel.grid.major = element_blank(), # Remove gridlines for cleaner look
        panel.grid.minor = element_blank())

# Display the plot
print(mosaic_plot_modified)