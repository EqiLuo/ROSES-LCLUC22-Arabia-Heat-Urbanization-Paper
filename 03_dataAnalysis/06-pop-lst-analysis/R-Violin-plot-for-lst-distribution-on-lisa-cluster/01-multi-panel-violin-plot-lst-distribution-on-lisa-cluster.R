# Load necessary libraries
library(ggplot2)
library(ggforce)
library(ggdist)
library(gghalves)
library(readr)
library(patchwork)  # For arranging multiple plots
library(stringr)    # For string manipulation
library(dplyr)      # For data manipulation

# Set the directory path
csv_dir <- "../../00-input/03_csv/03-LISA-Analysis/"

# List all CSV files matching the pattern
csv_files <- list.files(csv_dir, pattern = "02-lisa-analysis-inputs-.*\\.csv", 
                        full.names = TRUE)

# Make sure the Arabian Peninsula file is first (if it exists)
ap_file <- csv_files[grep("AP\\.csv$", csv_files)]
country_files <- csv_files[!csv_files %in% ap_file]
# Sort country files alphabetically
country_files <- sort(country_files)
# Combine with AP first, then countries
all_files <- c(ap_file, country_files)

# Custom color palette for lisa_desc
lisa_colors <- c(
  "Not Significant" = "#979797",
  "High ΔPop - High ΔLST" = "#B34848",
  "High ΔPop - Low ΔLST" = "#FFCC80",
  "Low ΔPop - High ΔLST" = "#C3B3D8",
  "Low ΔPop - Low ΔLST" = "#3a256e"
)

# Function to read and preprocess a CSV file
read_and_preprocess <- function(file_path) {
  # Extract region name from file name
  region_code <- str_extract(basename(file_path), "(?<=inputs-).*(?=\\.csv)")
  
  # Special case for AP
  if(region_code == "AP") {
    region_name <- "Arabian Peninsula"
  } else {
    region_name <- region_code
  }
  
  # Read CSV file
  data <- read_csv(file_path)
  
  # Return the region name and preprocessed data
  return(list(region_name = region_name, data = data))
}

# determine common y-axis range
y_min <- 19
y_max <- 61

# Create a violin plot from preprocessed data
create_violin_plot <- function(data_item, position) {
  region_name <- data_item$region_name
  processed_data <- data_item$data
  
  # Format region name for display (e.g., "BAH" -> "Bahrain")
  # Simply use the region name directly
  display_name <- region_name
  
  # Determine if this is the first plot (for legend)
  is_first_plot <- position == 1
  
  # Determine position in grid
  is_left_column <- position %in% c(1, 5)  # Positions 1 and 5 are in the left column
  is_bottom_row <- position %in% c(5, 6, 7, 8)  # Positions 5-8 are in the bottom row
  
  # Calculate mean LST for this region
  region_mean <- mean(processed_data$lst_2020, na.rm = TRUE)
  
  # Create the violin plot
  p <- ggplot(processed_data, aes(x = lisa_desc, y = lst_2020, fill = lisa_desc)) +
    geom_violin(trim = TRUE, adjust = .7, colour = "#C5C5C5", alpha = 0.8) +
    geom_boxplot(width = 0.07, fill = "white", alpha = 0.5, outlier.shape = NA, colour = "#808080") +
    geom_hline(aes(yintercept = region_mean, linetype = "Mean LST"), color = "#788d7c", alpha = 0.7) +
    scale_x_discrete(limits = c(
      "Not Significant", 
      "High ΔPop - High ΔLST", 
      "High ΔPop - Low ΔLST", 
      "Low ΔPop - High ΔLST", 
      "Low ΔPop - Low ΔLST")) +
    scale_y_continuous(
      breaks = c(30, 40, 50), # Only show 30, 40, and 50 on y-axis
      limits = c(y_min, y_max) # Set consistent y-axis limits across all plots
                       ) +  
    scale_fill_manual(values = lisa_colors, name = "LISA Clusters") +
    scale_linetype_manual(name = NULL, 
                          values = c("Mean LST" = "dashed"),
                          guide = guide_legend(override.aes = list(
                            color = c("Mean LST" = "#788d7c")
                          ))) +
    labs(title = display_name,
         x = NULL,
         y = NULL) +
    theme_minimal() +
    theme(
      axis.text.x = element_blank(),  # Remove x-axis labels
      axis.ticks.x = element_blank(),  # Remove x-axis ticks 
      panel.grid.major.x = element_blank(),  # Remove vertical grid lines
      panel.grid.minor.x = element_blank(),  # Remove minor vertical grid lines
      panel.grid.major.y = element_line(color = "#E5E5E5", linetype = "dotted"),
      panel.grid.minor.y = element_blank(),
      legend.position = ifelse(is_first_plot, "right", "none"),
      legend.spacing.y = unit(0.1, "cm"),  # Reduce vertical spacing between legend items
      legend.text = element_text(size = 8), 
      legend.title = element_text(size = 10), 
      legend.key.height = unit(0.5, 'cm'), #change legend key height
      legend.key.width = unit(0.5, 'cm'), #change legend key width
      plot.title = element_text(hjust = 0.5, size = 10, face = "bold"),
      plot.margin = margin(10, 10, 10, 10)
    )
  
  return(p)
}

# Try-catch wrapper to handle cases where some files might be missing
process_file_safely <- function(file_path, position) {
  tryCatch({
    data_item <- read_and_preprocess(file_path)
    plot <- create_violin_plot(data_item, position)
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
plots_grid <- wrap_plots(plot_list, ncol = 4, nrow = 2)

# Add a y-axis title plot for more space between y-axis labels and plot
y_axis_title_left <- ggplot() + 
  annotate("text", x = 1, y = 1, 
           label = "Land Surface Temperature in 2020 (°C)", 
           angle = 90, size = 4) + 
  theme_void()

# Combine everything with patchwork
combined_plot <- y_axis_title_left + plots_grid +
  plot_layout(ncol = 2, widths = c(0.05, 1), guides = "collect") +
  plot_annotation(
    title = "2020 Absolute Land Surface Temperature Distributions by LISA Cluster",
    subtitle = "Comparison across different regions",
    # caption = "Note: Dashed line shows region-specific mean LST",
    theme = theme(
      plot.title = element_text(size = 12, face = "bold", hjust = 0.5),
      plot.subtitle = element_text(size = 10, hjust = 0.5),
    )
  )

# Display the combined plot
print(combined_plot)
