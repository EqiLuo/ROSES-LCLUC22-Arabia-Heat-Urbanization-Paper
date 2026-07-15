# Load required libraries
library(ggplot2)
library(dplyr)
library(scales)  # For formatting
library(patchwork)  # For combining plots

stats_df <-read.csv('../../00-input/03_csv/02-LST-LCLUC-Analysis/01-lst-change-statistics-on-lcluc-analysis-inputs-AP.csv')

# Sort stats_df by lst_change_mean
stats_df <- stats_df %>% 
  arrange(lst_change_mean)

# Convert lclu_change_desc to a factor with levels in the desired order
stats_df$lclu_change_desc <- factor(stats_df$lclu_change_desc, 
                                    levels = rev(stats_df$lclu_change_desc))


# Create the plot
p_main <- ggplot(stats_df, aes(x = lst_change_mean, y = lclu_change_desc)) +
  # Add a vertical line at x=0
  geom_vline(xintercept = 0, linetype = "dotted", color = "black", alpha = 0.5) +
  # Create the bars with color based on lst_change_mean
  geom_bar(aes(fill = lst_change_mean), stat = "identity") +
  # Add text labels
  geom_text(aes(label = paste0(round(lst_change_mean, 2), "°C"),
                x = ifelse(lst_change_mean < 0,
                           lst_change_mean - 0.2,
                           lst_change_mean + 0.2)),
            hjust = ifelse(stats_df$lst_change_mean < 0, 1, 0),
            size = 3) +
  # Custom color scale (similar to your Python version)
  scale_fill_gradient2(low = "#3182BD", mid = "#e5e5e5", high = "#B30000",
                       midpoint = 0, guide = "none") +
  # Set x-axis limits
  scale_x_continuous(limits = c(-4.5, 14)) +
  # Add labels and title
  labs(title = "Mean Land Surface Temperature Change (2000-2020) by LCLUC Transition Type",
       x = "Mean LST Change (°C)",
       y = "LCLUC Transition Type") +
  # Theme customization
  theme_minimal() +
  theme(
    plot.title = element_text(size = 12, face = "bold"),
    axis.title = element_text(size = 10),
    axis.text = element_text(size = 8),
    panel.grid.major.y = element_blank(),
    panel.grid.minor = element_blank()
  )

p_main

# # Create the plot with dual axis
# p_main <- ggplot(stats_df, aes(x = lst_change_mean, y = lclu_change_desc)) +
#   # Add a vertical line at x=0
#   geom_vline(xintercept = 0, linetype = "dotted", color = "black", alpha = 0.5) +
#   # Create the bars with color based on lst_change_mean
#   geom_bar(aes(fill = lst_change_mean), stat = "identity") +
#   # Add text labels for LST change
#   geom_text(aes(label = paste0(round(lst_change_mean, 2), "°C"),
#                 x = ifelse(lst_change_mean < 0,
#                            lst_change_mean - 0.2,
#                            lst_change_mean + 0.2)),
#             hjust = ifelse(stats_df$lst_change_mean < 0, 1, 0),
#             size = 3) +
#   # Add points and connecting line for LST 2020 values
#   # Note: transformation factor will need adjustment based on your data ranges
#   geom_point(aes(x = lst_2020_mean/5 - 4, y = lclu_change_desc),
#              color = "darkblue", size = 2) +
#   geom_path(aes(x = lst_2020_mean/5 - 4, y = lclu_change_desc, group = 1),
#             color = "darkblue", linetype = "dashed") +
#   # Custom color scale for bars
#   scale_fill_gradient2(low = "#3182BD", mid = "#e5e5e5", high = "#B30000",
#                        midpoint = 0, guide = "none") +
#   # Set x-axis limits
#   scale_x_continuous(limits = c(-4.5, 12),
#                      # Add secondary axis for LST 2020
#                      sec.axis = sec_axis(~.*5 + 20, name = "Mean LST 2020 (°C)")) +
#   # Add labels and title
#   labs(title = "Mean Land Surface Temperature Change (2000-2020) by LCLUC Transition Type",
#        x = "Mean LST Change (°C)",
#        y = "LCLUC Transition Type") +
#   # Theme customization
#   theme_minimal() +
#   theme(
#     plot.title = element_text(size = 12, face = "bold"),
#     axis.title = element_text(size = 10),
#     axis.text = element_text(size = 8),
#     panel.grid.major.y = element_blank(),
#     panel.grid.minor = element_blank(),
#     axis.title.y.right = element_text(color = "darkblue"),
#     axis.text.x.top = element_text(color = "darkblue")
#   )
# 
p_main


############### PLOT THE POP 2020 AS MARGIN ##########################

# # Create the population 2020 bar plot with log scale
# p_pop <- ggplot(stats_df, aes(x = pop_2020_sum, y = lclu_change_desc)) +
#   geom_bar(stat = "identity", fill = "darkgreen", alpha = 0.7) +
#   # Add text labels with actual values (not log-transformed)
#   geom_text(aes(label = scales::comma(pop_2020_sum, accuracy=1)),
#             hjust = -0.15,  # Position labels to the right of bars
#             size = 2) +
#   # Use log scale for x-axis 
#   scale_x_log10(
#     # Add breaks at meaningful points (adjust these as needed)
#     # breaks = c(1, 100, 10000, 1000000),
#     # Format the axis labels with commas
#     labels = function(x) {
#       parse(text = paste0("10^", round(log10(x))))
#     },
#     # Handle zero values in log scale by adding a small value
#     oob = scales::squish_infinite,
#     # Expand the limits to make room for labels
#     expand = expansion(mult = c(0.05, 0.3))
#   ) +
#   # Specify additional arguments
#   labs(x = "Population in 2020 (log scale)", y = NULL) +
#   theme_minimal() +
#   theme(
#     axis.title.x = element_text(size = 8),
#     axis.text.y = element_blank(),  # Hide y-axis text since it's shared with the main plot
#     axis.text.x = element_text(size = 8, angle = 45, hjust = 1),  # Angled x-axis text for better readability
#     panel.grid.major.y = element_blank(),
#     panel.grid.minor = element_blank()
#   )

p_pop <- ggplot(stats_df, aes(x = pop_2020_sum, y = lclu_change_desc)) +
  geom_bar(stat = "identity", fill = "darkgreen", alpha = 0.7) +
  # Add text labels with actual values
  geom_text(aes(label = scales::comma(pop_2020_sum, accuracy=1)),
            hjust = -0.15,  # Position labels to the right of bars
            size = 2) +
  # Use regular continuous scale for x-axis with comma formatting
  scale_x_continuous(
    labels = function(x) x / 1000000,  # Convert to millions
    # Expand the limits to make room for labels
    expand = expansion(mult = c(0.05, 0.3))
  ) +
  # Specify additional arguments
  labs(x = "Pop. 2020 (×10^6)", y = NULL) +
  theme_minimal() +
  theme(
    axis.title.x = element_text(size = 8),
    axis.text.y = element_blank(),  # Hide y-axis text since it's shared with the main plot
    axis.text.x = element_text(size = 8, angle = 45, hjust = 1),  # Angled x-axis text for better readability
    panel.grid.major.y = element_blank(),
    panel.grid.minor = element_blank()
  )


############### PLOT THE POP CHANGE AS MARGIN ##########################

# # Create the population change bar plot with log scale
# p_pop <- ggplot(stats_df, aes(x = pop_change_sum, y = lclu_change_desc)) +
#   geom_bar(stat = "identity", fill = "darkgreen", alpha = 0.7) +
#   # Add text labels with actual values (not log-transformed)
#   geom_text(aes(label = scales::comma(pop_change_sum, accuracy=1)),
#             hjust = -0.15,  # Position labels to the right of bars
#             size = 2) +
#   # Use log scale for x-axis
#   scale_x_log10(
#     # Add breaks at meaningful points (adjust these as needed)
#     # breaks = c(1, 100, 10000, 1000000),
#     # Format the axis labels with commas
#     labels = function(x) {
#       parse(text = paste0("10^", round(log10(x))))
#     },
#     # Handle zero values in log scale by adding a small value
#     oob = scales::squish_infinite,
#     # Expand the limits to make room for labels
#     expand = expansion(mult = c(0.05, 0.3))
#   ) +
#   # Specify additional arguments
#   labs(x = "Pop. change 2000-2020 (log scale)", y = NULL) +
#   theme_minimal() +
#   theme(
#     axis.title.x = element_text(size = 8),
#     axis.text.y = element_blank(),  # Hide y-axis text since it's shared with the main plot
#     axis.text.x = element_text(size = 8, angle = 45, hjust = 1),  # Angled x-axis text for better readability
#     panel.grid.major.y = element_blank(),
#     panel.grid.minor = element_blank()
#   )

# p_pop <- ggplot(stats_df, aes(x = pop_change_sum, y = lclu_change_desc)) +
#   geom_bar(stat = "identity", fill = "darkgreen", alpha = 0.7) +
#   # Add text labels with actual values
#   geom_text(aes(label = scales::comma(pop_change_sum, accuracy=1)),
#             hjust = -0.15,  # Position labels to the right of bars
#             size = 2) +
#   # Use regular continuous scale for x-axis with comma formatting
#   scale_x_continuous(
#     labels = function(x) x / 1000000,  # Convert to millions
#     # Expand the limits to make room for labels
#     expand = expansion(mult = c(0.05, 0.3))
#   ) +
#   # Specify additional arguments
#   labs(x = "Pop. change 2000-2020 (×10^6)", y = NULL) +
#   theme_minimal() +
#   theme(
#     axis.title.x = element_text(size = 8),
#     axis.text.y = element_blank(),  # Hide y-axis text since it's shared with the main plot
#     axis.text.x = element_text(size = 8, angle = 45, hjust = 1),  # Angled x-axis text for better readability
#     panel.grid.major.y = element_blank(),
#     panel.grid.minor = element_blank()
#   )


# Combine plots using patchwork
# Set relative widths (main plot is 3x wider than population plot)
combined_plot <- p_main + p_pop + plot_layout(ncol = 2, widths = c(3.7, 1))

# Display the combined plot
combined_plot



