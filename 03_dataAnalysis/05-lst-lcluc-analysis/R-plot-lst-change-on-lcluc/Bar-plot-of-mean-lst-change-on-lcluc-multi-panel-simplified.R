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

# Check the result
print(paste("Number of files found:", length(csv_files)))
print(csv_files)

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

# Define the three LCLUC classes to include
selected_classes <- c("Barren to Built-up", "Barren Unchanged", "Built-up Unchanged")

# Define colors for each class
class_colors <- c(
  "Barren to Built-up" = "#FF7F7F",
  "Barren Unchanged" = "#B6AD90",
  "Built-up Unchanged" = "#4E4E4E"
)

# Read and process the Arabian Peninsula data first to establish reference order
ap_df <- read.csv(all_files[1])
ap_df <- ap_df %>% 
  filter(lclu_change_desc %in% selected_classes) %>%
  arrange(lst_change_mean)
reference_order <- rev(ap_df$lclu_change_desc)

# Function to create a plot for a given CSV file
create_region_plot <- function(file_path, index) {
  # Extract region name from file name
  region_name <- str_extract(basename(file_path), "(?<=inputs-).*(?=\\.csv)")
  
  # Read data and filter for selected classes only
  original_df <- read.csv(file_path) %>%
    filter(lclu_change_desc %in% selected_classes)
  
  # Create a complete dataframe with all reference LCLUC types
  stats_df <- data.frame(lclu_change_desc = reference_order)
  
  # Add lst_change_mean and pop_change_sum columns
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
  
  # Fixed x-axis limits
  x_min <- 0
  x_max <- 5.5
  
  # Determine if this plot is on the left side of the grid
  is_left_side <- (index - 1) %% 2 == 0
  
  # Create the main plot with discrete colors
  p_main <- ggplot(stats_df, aes(x = lst_change_mean, y = lclu_change_desc)) +
    geom_vline(xintercept = 0, linetype = "dotted", color = "black", alpha = 0.5) +
    geom_bar(aes(fill = lclu_change_desc), stat = "identity", width = 0.8, alpha = 0.7) +
    geom_text(aes(
      label = paste0(round(lst_change_mean, 2), "°C")
    ),
    hjust = 0,
    nudge_x = 0.15,
    color = "black",
    size = 2.5) +
    scale_fill_manual(values = class_colors, guide = "none") +
    scale_x_continuous(limits = c(x_min, x_max), 
                       breaks = c(0, 1, 2, 3, 4)) +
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
  pop_limit <- max_pop * 1.3
  
  # Create population plot 
  p_pop <- ggplot(stats_df, aes(x = pop_change_sum, y = lclu_change_desc)) +
    geom_bar(stat = "identity", fill = "#ac87a0", alpha = 0.7, width = 0.8) +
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
      labels = function(x) paste0(round(x/1000000, 1)),
      limits = c(0, pop_limit),
      breaks = if(region_name == "OMN") {
        c(0, 500000)
      } else if(region_name == "AP") {
        c(0, 10000000)
      } else if(region_name == "YEM") {
        c(0, 2000000)
      } else if(region_name == "QTR") {
        c(0, 500000)
      } else if(region_name == "KWT") {
        c(0, 1000000)
      } else if(region_name == "BAH") {
        c(0, 300000)
      } else if(region_name == "UAE") {
        c(0, 1000000, 2000000)
      } else {
        scales::pretty_breaks(n=3)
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
  
  # Return combined plot
  return(p_main + p_pop + plot_layout(ncol = 2, widths = c(4, 1)) &
           theme(plot.margin = margin(5, 0, 5, 0)))
}

# Apply the function to all files
plot_list <- lapply(seq_along(all_files), function(i) {
  create_region_plot(all_files[i], i)
})

# Arrange the 8 plots in a 2×4 grid
combined_plot <- wrap_plots(plot_list, ncol = 2, nrow = 4) +
  plot_annotation(
    theme = theme(
      plot.margin = margin(5, 5, 5, 5)
    )
  )

# Display the combined plot
combined_plot

# Save as PDF
ggsave("LST-Change-on-Major-LCLUC-Muti-Panel.pdf", combined_plot, device = cairo_pdf,
       width = 9, height = 4, units = "in", dpi = 300)
# 
# # Save as SVG
# ggsave("figure.svg", combined_plot, 
#        width = 11, height = 16, units = "in")