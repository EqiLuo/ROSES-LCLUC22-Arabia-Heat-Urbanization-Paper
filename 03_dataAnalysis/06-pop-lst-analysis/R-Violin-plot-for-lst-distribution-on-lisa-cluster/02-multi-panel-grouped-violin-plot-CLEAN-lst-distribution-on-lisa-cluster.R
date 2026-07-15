# Load necessary libraries
library(ggplot2)
library(readr)
library(dplyr)
library(patchwork)  # For arranging multiple plots
library(stringr)    # For string manipulation

# Set the directory path
csv_dir <- "../../00-input/03_csv/03-LISA-Analysis/"

# List all CSV files matching the pattern
csv_files <- list.files(csv_dir, pattern = "03-lisa-analysis-inputs-clean-.*\\.csv", 
                        full.names = TRUE)

# Make sure the Arabian Peninsula file is first (if it exists)
ap_file <- csv_files[grep("AP\\.csv$", csv_files)]
country_files <- csv_files[!csv_files %in% ap_file]
# Sort country files alphabetically
country_files <- sort(country_files)
# Combine with AP first, then countries
all_files <- c(ap_file, country_files)

# Create custom color palette for LCLUC classes
lcluc_colors <- c(
  "Built-up Unchanged" = "#899DA4",
  "Barren to Built-up" = "#972D15", 
  "Barren Unchanged" = "#C7B19C"
)

# Function to read and preprocess a CSV file
read_and_preprocess <- function(file_path) {
  # Extract region name from file name
  region_code <- str_extract(basename(file_path), "(?<=inputs-clean-).*(?=\\.csv)")
  
  # Special case for AP
  if(region_code == "AP") {
    region_name <- "Arabian Peninsula"
  } else {
    region_name <- region_code
  }
  
  # Read CSV file
  data <- read_csv(file_path)
  
  # Filter to only include the three key LCLUC classes
  filtered_data <- data %>%
    filter(lclu_change %in% c(11, 41, 44))
  
  # Return the region name and preprocessed data
  return(list(region_name = region_name, data = filtered_data))
}

# Determine common y-axis range (you may need to adjust these based on your data)
y_min <- 19
y_max <- 61

# Create a violin plot from preprocessed data
create_lcluc_plot <- function(data_item, position) {
  region_name <- data_item$region_name
  processed_data <- data_item$data
  
  # Format region name for display
  display_name <- region_name
  
  # Determine if this is the first plot (for legend)
  is_first_plot <- position == 1
  
  # Determine position in grid
  is_bottom_row <- position %in% c(5, 6, 7, 8)  # Positions 5-8 are in the bottom row
  
  # Calculate mean LST for this region
  region_mean <- mean(processed_data$lst_2020, na.rm = TRUE)
  
  # Create the violin plot
  p <- ggplot(processed_data, aes(x = lisa_desc, y = lst_2020, fill = lclu_change_desc)) +
    # Violin plot
    geom_violin(width = 0.8,
                trim = TRUE,
                adjust = 0.8,
                alpha = 0.6,
                position = position_dodge(width = 0.68),
                colour = "white",
                size = 0.3) +
    # Boxplot
    geom_boxplot(width = 0.1,
                 position = position_dodge(width = 0.68),
                 alpha = 0.7,
                 outlier.shape = NA,
                 colour = "#808080",
                 size = 0.3) +
    
    # Regional mean line
    geom_hline(aes(yintercept = region_mean, linetype = "Mean LST"), 
               color = "#788d7c", alpha = 0.7) +
    
    # X-axis order
    scale_x_discrete(
      limits = c(
      "High ΔPop - High ΔLST",
      "High ΔPop - Low ΔLST",
      "Low ΔPop - High ΔLST",
      "Low ΔPop - Low ΔLST"),
      labels = c(
        "High ΔPop -\nHigh ΔLST",
        "High ΔPop -\nLow ΔLST",
        "Low ΔPop -\nHigh ΔLST", 
        "Low ΔPop -\nLow ΔLST"
      )
      ) +
    
    # Y-axis with consistent range
    scale_y_continuous(
      breaks = c(30, 40, 50), # Adjust breaks as needed
      limits = c(y_min, y_max)
    ) +
    
    # Color scales
    scale_fill_manual(values = lcluc_colors, name = "Major LCLUC") +
    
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
      axis.text.x = if(is_bottom_row) element_text(angle = 0, hjust = 0.5, vjust = 1, size = 8, lineheight = 1) else element_blank(),
      axis.ticks.x = if(is_bottom_row) element_line() else element_blank(), 
      panel.grid.major.x = element_blank(),
      panel.grid.minor.x = element_blank(),
      panel.grid.major.y = element_line(color = "#E5E5E5", linetype = "dotted"),
      panel.grid.minor.y = element_blank(),
      legend.position = ifelse(is_first_plot, "right", "none"),
      legend.spacing.y = unit(0.1, "cm"),
      legend.text = element_text(size = 8), 
      legend.title = element_text(size = 10), 
      legend.key.height = unit(0.5, 'cm'),
      legend.key.width = unit(0.5, 'cm'),
      plot.title = element_text(hjust = 0.5, size = 10, face = "bold", margin = margin(b = -1)),
      plot.margin = margin(0, 7, 0, 7)
    )
  
  return(p)
}

# Try-catch wrapper to handle cases where some files might be missing
process_file_safely <- function(file_path, position) {
  tryCatch({
    data_item <- read_and_preprocess(file_path)
    plot <- create_lcluc_plot(data_item, position)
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


# Arrange the plots in a 2×4 grid (adjust ncol/nrow as needed)
plots_grid <- wrap_plots(plot_list, ncol = 4, nrow = 2)


# Add a y-axis title plot
y_axis_title_left <- ggplot() + 
  annotate("text", x = 1, y = 1, 
           label = "Land Surface Temperature 2020 (°C)", 
           angle = 90, size = 4) + 
  theme_void()

# Combine everything with patchwork
combined_plot <- y_axis_title_left + plots_grid +
  plot_layout(ncol = 2, widths = c(0.05, 1), guides = "collect") +
  plot_annotation(
    title = "2020 Temperature Distributions by LISA Cluster and Key LCLUC Classes",
    subtitle = "Comparison across different regions",
    theme = theme(
      plot.title = element_text(size = 12, face = "bold", hjust = 0.5),
      plot.subtitle = element_text(size = 10, hjust = 0.5),
    )
  )

# Display the combined plot
print(combined_plot)
