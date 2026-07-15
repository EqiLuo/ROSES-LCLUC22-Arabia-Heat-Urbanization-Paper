# Load required libraries
library(ggplot2)
library(dplyr)
library(scales)
library(patchwork)
library(stringr)

# Set the directory path
csv_dir <- "../../00-input/03_csv/02-LST-LCLUC-Analysis/"

# List all CSV files matching the pattern
csv_files <- list.files(csv_dir, pattern = "01-lst-change-statistics-on-lcluc-analysis-inputs-.*\\.csv", 
                        full.names = TRUE)

# Define your desired order
desired_order <- c('AP', 'BAH', 'KWT', 'OMN', 'SAU', 'UAE', 'YEM', 'QTR')

# Create an empty vector to store ordered files
all_files <- character(length(desired_order))

# Match files to desired order
all_files <- sapply(desired_order, function(region) {
  csv_files[grep(paste0(region, "\\.csv$"), csv_files)][1]
})

# Remove any empty slots (in case some files weren't found)
all_files <- unname(all_files[!is.na(all_files)])

# Read and process the Arabian Peninsula data first to get the reference order for lclu_change_desc
ap_df <- read.csv(all_files[1])
ap_df <- ap_df %>% arrange(lst_change_mean)
reference_order <- rev(ap_df$lclu_change_desc)

# Function to create a plot for a given CSV file
create_region_plot <- function(file_path, index) {
  # Extract region name from file name
  region_name <- str_extract(basename(file_path), "(?<=inputs-).*(?=\\.csv)")
  
  # Read data
  original_df <- read.csv(file_path)
  
  # Create a complete dataframe with all reference LCLUC types
  stats_df <- data.frame(lclu_change_desc = reference_order)
  
  # Add lst_change_mean and pop_change_sum columns, with values from original_df where available
  stats_df <- stats_df %>%
    left_join(original_df %>% select(lclu_change_desc, lst_change_mean, pop_change_sum),
              by = "lclu_change_desc") %>%
    mutate(
      lst_change_mean = ifelse(is.na(lst_change_mean), 0, lst_change_mean),
      pop_change_sum = ifelse(is.na(pop_change_sum), 0, pop_change_sum)
    )
  
  # Convert lclu_change_desc to a factor with levels in the reference order
  stats_df$lclu_change_desc <- factor(stats_df$lclu_change_desc, 
                                      levels = reference_order)
  
  # Fixed x-axis limits as requested
  x_min <- -6.5
  x_max <- 13
  
  # Determine if this plot is on the left side of the grid
  is_left_side <- (index - 1) %% 2 == 0
  
  # Create the main plot
  p_main <- ggplot(stats_df, aes(x = lst_change_mean, y = lclu_change_desc)) +
    geom_vline(xintercept = 0, linetype = "dotted", color = "black", alpha = 0.5) +
    geom_bar(aes(fill = lst_change_mean), stat = "identity", width = 0.8) +
    # Fixed temperature label positioning - ALL logic inside aes()
    geom_text(aes(
      label = paste0(round(lst_change_mean, 2), "°C"),
      x = ifelse(lst_change_mean < 0, 
                 lst_change_mean - 0.3, 
                 ifelse(abs(lst_change_mean) > 5, 
                        lst_change_mean - 1.5, 
                        lst_change_mean + 0.3)),
      hjust = ifelse(lst_change_mean < 0, 1, 
                     ifelse(abs(lst_change_mean) > 5, 0.5, 0)),
      color = ifelse(abs(lst_change_mean) > 5 & lst_change_mean > 0, 
                     "white", "black"),
      face = "bold"
    ),
    size = 3) +
    scale_color_identity() +  # Important to use the color defined inside aes
    scale_fill_gradient2(low = "#3182BD", mid = "#e5e5e5", high = "#B30000",
                         midpoint = 0, guide = "none") +
    #scale_x_continuous(limits = c(min_limit, max_limit)) 
    # Consistent x-axis limits and breaks across all subplots
    scale_x_continuous(limits = c(x_min, x_max), 
                       breaks = c(-2.5, 0, 5, 10))+
    labs(title = region_name,
         x = NULL,
         y = NULL) +
    theme_minimal() +
    theme(
      plot.title = element_text(size = 9, face = "bold", hjust = 0.35),
      axis.text.x = element_text(size = 7, face = "bold"),
      axis.text.y = if(is_left_side) element_text(size = 8, face = "bold") else element_blank(),
      panel.grid.major.y = element_blank(),
      panel.grid.minor = element_blank(),
      plot.margin = margin(5, 1, 5, 5)
    )
  
  
  # Find the maximum population for each region
  max_pop <- max(stats_df$pop_change_sum)
  # Add 30% padding to ensure labels are visible
  pop_limit <- max_pop * 1.3
  
  # Create population plot 
  p_pop <- ggplot(stats_df, aes(x = pop_change_sum, y = lclu_change_desc)) +
    geom_bar(stat = "identity", fill = "darkgreen", alpha = 0.7, width = 0.8) +
    geom_text(aes(
      label = ifelse(pop_change_sum > 500000, 
                     paste0(round(pop_change_sum/1000000, 1)),
                     ""),
      x = pop_change_sum + (max_pop * 0.05),
      face = "bold"
    ),
    hjust = 0,
    vjust = 0.5,
    size = 2.3) +
    scale_x_continuous(
      # Format labels in millions with 1 decimal place
      labels = function(x) paste0(round(x/1000000, 1)),
      limits = c(0, pop_limit),
      # Set custom breaks based on region
      breaks = if(region_name == "OMN") {
        c(0, 500000)  # Breaks at 0, 1M, and 2M for Oman
      } else if(region_name == "AP") {
        c(0, 10000000)  # Breaks at 0, 5M, and 10M for Yemen
      }else if(region_name == "YEM") {
        c(0, 2000000)  # Breaks at 0, 5M, and 10M for Yemen
      } else if(region_name == "QTR") {
        c(0, 500000)  # Breaks at 0, 1M, and 2M for Qatar
      } else if(region_name == "KWT") {
        c(0, 1000000)  # Breaks at 0, 1M, and 20M for Kuwait
      } else if(region_name == "BAH") {
        c(0, 400000)  # Breaks at 10M for Bahrain
      } else if(region_name == "UAE") {
        c(0, 1000000, 2000000)  # Breaks at 0, 2M ,4M for Bahrain
      } else {
        scales::pretty_breaks(n=3)  # Default for other regions
      },
      expand = c(0, 0)
    ) +
    labs(x = NULL, y = NULL) +
    theme_minimal() +
    theme(
      axis.text.y = element_blank(),
      axis.text.x = element_text(size = 6, angle = 45, hjust = 0.5, face = "bold"),
      panel.grid.major.y = element_blank(),
      panel.grid.minor = element_blank(),
      plot.margin = margin(0, -8, 5, -3)
    )
  
  # Return combined plot for all regions
  return(p_main + p_pop + plot_layout(ncol = 2, widths = c(4, 1)) &
           theme(plot.margin = margin(5, 0, 5, 0)))
}

# Apply the function to all files, passing the index
plot_list <- lapply(seq_along(all_files), function(i) {
  create_region_plot(all_files[i], i)
})

# Arrange the 8 plots in a 2×4 grid
combined_plot <- wrap_plots(plot_list, ncol = 2, nrow = 4) +
  plot_annotation(
    # title = "Mean Land Surface Temperature Change (2000-2020) by LCLUC Transition Type",
    # subtitle = "Temperature change (°C, left) and population distribution (millions, right) by land cover transition type",
    theme = theme(
      # plot.title = element_text(size =10, face = "bold", hjust = 0.5),
      # plot.subtitle = element_text(size = 8, hjust = 0.5),
      plot.margin = margin(5, 5, 5, 5)
    )
  )

# Display the combined plot
combined_plot

# Ysave as pdf
ggsave("figure.pdf", combined_plot, device = cairo_pdf, 
       width = 11, height = 14, units = "in", dpi = 300)

# Save as SVG
ggsave("figure.svg", combined_plot, 
       width = 11, height = 16, units = "in")