# Load required libraries
library(ggplot2)
library(ggmosaic)
library(dplyr)
library(scales)
library(patchwork)
library(stringr)
library(data.table)

# Set the directory path where your LISA cluster CSV files are stored
csv_dir <- "../../00-input/03_csv/03-LISA-Analysis/"

# List all CSV files matching your pattern (update pattern as needed)
csv_files <- list.files(csv_dir, pattern = "04-lcluc-distribution-on-lisa-cluster-.*\\.csv", 
                        full.names = TRUE)

# Define the desired order
desired_order <- c('ArabianPeninsula', 'BAH', 'KWT', 'OMN', 'SAU', 'UAE', 'YEM', 'QTR')

# Extract region names from file paths and create a mapping
file_regions <- sapply(csv_files, function(x) {
  str_extract(basename(x), "(?<=cluster-).*(?=\\.csv)")
})

# Create a named vector for easy lookup
names(csv_files) <- file_regions

# Reorder files according to desired order
all_files <- csv_files[desired_order]

# Remove any NA values in case some files are missing
all_files <- all_files[!is.na(all_files)]

# Define which categories to keep separate and which to group
categories_to_keep <- c(
  "Built-up Unchanged", 
  "Barren to Built-up", 
  "Barren Unchanged")

# Define custom colors to match your existing plots
custom_colors <- c(
  "Built-up Unchanged" = "#9f9f9f",    # grey navy
  "Barren to Built-up" = "#cfb47f",    # orange-red (from your example)
  "Barren Unchanged" = "#FDD262",      # yellow-orange (from your example)
  "Others" = "#D9D0D3"                 # grey
)

# Function to read and preprocess a CSV file
read_and_preprocess <- function(file_path) {
  # Extract region name from file name
  region_name <- str_extract(basename(file_path), "(?<=cluster-).*(?=\\.csv)")
  
  # Read CSV file
  data <- read.csv(file_path)
  
  # Create a new category column that aggregates less important types
  data$category_aggregated <- as.character(data$lclu_change_desc)
  
  # Aggregate everything else into "Others"
  data$category_aggregated[!data$category_aggregated %in% categories_to_keep] <- "Others"
  
  # Convert to factor with desired order
  data$category_aggregated <- factor(data$category_aggregated, 
                                     levels = c("Built-up Unchanged", 
                                                "Barren to Built-up", 
                                                "Barren Unchanged", 
                                                "Others"))
  
  # Filter out non-significant clusters
  filtered_data <- data[data$lisa_desc != "Not Significant", ]
  
  # Return the region name and preprocessed data
  return(list(region_name = region_name, data = filtered_data))
}

# Create a mosaic plot from preprocessed data
create_mosaic_plot <- function(data_item, position) {
  region_name <- data_item$region_name
  filtered_data <- data_item$data
  
  # Format region name for display (e.g., "ArabianPeninsula" -> "AP")
  display_name <- ifelse(region_name == "ArabianPeninsula", 
                         "AP", 
                         region_name)
  
  # Determine if this is the first plot (for legend)
  is_first_plot <- position == 1
  
  # Determine position in grid
  is_left_column <- position %in% c(1, 5)  # Positions 1 and 5 are in the left column
  is_bottom_row <- position %in% c(5, 6, 7, 8)  # Positions 5-8 are in the bottom row
  
  # Create the mosaic plot
  p <- ggplot(filtered_data) +
    geom_mosaic(aes(x = product(lisa_desc), 
                    fill = category_aggregated, 
                    weight = count),
                offset = 0.02) +
    labs(
      title = display_name,
      x = "",
      y = ""
    ) +
    scale_fill_manual(values = custom_colors, name = "LCLUC Types") +
    theme_minimal() +
    theme(
      # Show x-axis text only for bottom row
      axis.text.x = if(is_bottom_row) {
        element_text(angle = 45, hjust = 1, size =6)
      } else {
        element_blank()
      },
      # Show y-axis text only for left column
      axis.text.y = if(is_left_column) {
        element_text(size = 6)
      } else {
        element_blank()
      },
      legend.position = ifelse(is_first_plot, "right", "none"),
      plot.title = element_text(hjust = 0.5, size = 7, face = "bold"),
      panel.grid.major = element_blank(),
      panel.grid.minor = element_blank(),
      plot.margin = margin(2, 2, 2, 2),
      # Make legend smaller
      legend.text = element_text(size = 6),
      legend.title = element_text(size = 7),
      legend.key.size = unit(0.4, "cm"),
      legend.margin = margin(0, 0, 0, 0)
    )

  
  return(p)
}

# Try-catch wrapper to handle cases where some files might be missing
process_file_safely <- function(file_path, position) {
  tryCatch({
    data_item <- read_and_preprocess(file_path)
    plot <- create_mosaic_plot(data_item, position)
    return(plot)
  }, error = function(e) {
    # Create an empty plot with error message if file processing fails
    warning(paste("Error processing file:", file_path, "-", e$message))
    return(ggplot() + 
             annotate("text", x = 0.5, y = 0.5, label = "Data unavailable") +
             theme_void())
  })
}

# Create plots for each file
plot_list <- vector("list", length(all_files))
for (i in seq_along(all_files)) {
  plot_list[[i]] <- process_file_safely(all_files[i], i)
}

# Arrange the plots in a 2×4 grid
plots_grid <- wrap_plots(plot_list, ncol = 4, nrow = 2) +
  plot_layout(heights = c(1, 1))


# Combine everything with patchwork
combined_plot <- plots_grid +
  plot_layout(guides = "collect") 

# Display the combined plot
print(combined_plot)