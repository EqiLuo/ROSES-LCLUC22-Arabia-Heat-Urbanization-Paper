# Load required libraries
library(ggplot2)
library(dplyr)
library(scales)
library(patchwork)
library(stringr)
library(data.table) # For fast reading of large CSVs

# Set the directory path
csv_dir <- "../../00-input/03_csv/01-Pop-Analysis/"

# List all CSV files matching the pattern
csv_files <- list.files(csv_dir, pattern = "01-pop-analysis-inputs-clean-.*\\.csv", 
                        full.names = TRUE)

# Make sure the Arabian Peninsula file is first
ap_file <- csv_files[grep("AP\\.csv$", csv_files)]
country_files <- csv_files[!csv_files %in% ap_file]
# Sort country files alphabetically
country_files <- sort(country_files)
# Combine with AP first, then countries
all_files <- c(ap_file, country_files)

# Define the numeric codes we're interested in
lcluc_codes <- c(11, 41, 44)

# Define the mapping from codes to descriptions
lcluc_mapping <- c(
  "11" = "Built-up Unchanged",
  "41" = "Barren to Built-up",
  "44" = "Barren Unchanged"
)

# Function to read and preprocess a CSV file
read_and_preprocess <- function(file_path) {
  # Extract region name from file name
  region_name <- str_extract(basename(file_path), "(?<=clean-).*(?=\\.csv)")
  
  # Get file size for reporting
  file_size_mb <- file.info(file_path)$size / (1024^2)
  message(paste("Reading", region_name, "- File size:", round(file_size_mb, 2), "MB"))
  
  # Read only the necessary columns
  df <- data.table::fread(
    file_path, 
    select = c("lclu_change", "lst_change", "pop_change"),
    colClasses = c("lclu_change" = "numeric", "lst_change" = "numeric", "pop_change" = "numeric")
  )
  
  # Filter to classes of interest
  filtered_df <- df[lclu_change %in% lcluc_codes]
  
  # Map codes to descriptions for plotting
  filtered_df[, lclu_change_desc := factor(
    lcluc_mapping[as.character(lclu_change)],
    levels = c("Barren Unchanged", "Built-up Unchanged", "Barren to Built-up")
  )]
  
  # Pre-aggregate data into bins for more efficient plotting
  # Define bins for LST change
  lst_bins <- seq(-10, 15, length.out = 81)  # 100 bins
  
  # Pre-aggregate data
  agg_data <- filtered_df %>%
    as_tibble() %>%
    mutate(lst_bin = cut(lst_change, breaks = lst_bins, include.lowest = TRUE)) %>%
    group_by(lclu_change_desc, lst_bin) %>%
    summarize(
      weighted_count = sum(pop_change, na.rm = TRUE),
      bin_center = mean(as.numeric(lst_change), na.rm = TRUE),
      .groups = "drop"
    ) %>%
    # Convert bin edges to numeric value (bin center)
    mutate(lst_change = bin_center)
  
  # Return the region name and preprocessed data
  return(list(region_name = region_name, data = agg_data))
}

# Read and preprocess all files at once
message("Starting to read all CSV files...")
preprocessed_data_list <- lapply(all_files, read_and_preprocess)
message("All CSV files have been read and preprocessed.")

# Function to create a plot from preprocessed data
create_histogram_plot <- function(data_item, position) {
  region_name <- data_item$region_name
  agg_data <- data_item$data
  
  # Determine if this is the first plot (for legend)
  is_first_plot <- position == 1
  
  # Define custom colors to match the original plot
  custom_colors <- c(
    "Barren Unchanged" = "#DC863B", 
    "Built-up Unchanged" = "#899DA4", 
    "Barren to Built-up" = "#E54E21"
  )
  
  # Create the plot using pre-aggregated data
  p <- ggplot(agg_data, aes(x = lst_change, y = weighted_count, fill = lclu_change_desc, color = lclu_change_desc)) +
    # Use geom_area for aggregated data
    geom_area(alpha = 0.3, position = "identity") +
    
    # Add lines on top for better visibility
    geom_line(linewidth = 1) +
    
    # Add labels
    labs(
      title = ifelse(region_name == "AP", "Arabian Peninsula", region_name),
      # Only show x-axis labels on bottom plots (positions 5-8)
      x = "",
      # x = ifelse(position > 4, "Change in Land Surface Temperature (∆LST °C)", ""),
      # No y-axis labels on individual plots (will add a global one)
      y = ""
    ) +
    
    # Customize colors
    scale_fill_manual(values = custom_colors, name = "Land Use Class") +
    scale_color_manual(values = custom_colors, name = "Land Use Class") +
    
    # Set consistent x-axis limits across all plots
    scale_x_continuous(limits = c(-10, 15), breaks = seq(-10, 15, by = 5)) +
    
    # Use sqrt transformation for y-axis
    scale_y_continuous(trans = "sqrt", labels = scales::comma) +
    
    # Add a grid and customize theme
    theme_minimal() +
    theme(
      panel.grid.major = element_line(color = "gray90", linetype = "dashed"),
      panel.grid.minor = element_blank(),
      legend.position = ifelse(is_first_plot, "right", "none"),  
      plot.title = element_text(hjust = 0.5, size = 10, face = "bold"),
      axis.title = element_text(size = 8),
      # Show y-axis text only on left-edge plots
      axis.text.y = element_text(size = 7),
      axis.text.x = element_text(size = 7),
      plot.margin = margin(5, 5, 5, 5)
    )
  
  return(p)
}

# Create plots from preprocessed data with position information
message("Creating plots...")
plot_list <- lapply(seq_along(preprocessed_data_list), function(i) {
  create_histogram_plot(preprocessed_data_list[[i]], position = i)
})
message("All plots created.")

# Arrange the 8 plots in a 2×4 grid
message("Combining plots into multi-panel figure...")
plots_grid <- wrap_plots(plot_list, ncol = 4, nrow = 2)


# Create a y-axis title plot
y_axis_title <- ggplot() + 
  annotate("text", x = 1, y = 1, 
           label = "Population Change (sqrt transformed)", 
           angle = 90, size = 4) + 
  theme_void()


# Simpler layout with just y-axis and plots
combined_plot <- y_axis_title + plots_grid +
  plot_layout(ncol = 2, widths = c(0.05, 1), guides = "collect") +
  plot_annotation(
    title = "Population Exposed to Land Surface Temperature Changes by Land Use Change Type (2000-2020)",
    subtitle = "Distribution of population change across different LST change",
    caption = "Change in Land Surface Temperature (∆LST °C)",
    theme = theme(
      plot.title = element_text(size = 14, face = "bold", hjust = 0.5),
      plot.subtitle = element_text(size = 10, hjust = 0.5),
      plot.caption = element_text(size = 10, hjust = 0.5, margin = margin(t = 10)),
    )
  )

combined_plot