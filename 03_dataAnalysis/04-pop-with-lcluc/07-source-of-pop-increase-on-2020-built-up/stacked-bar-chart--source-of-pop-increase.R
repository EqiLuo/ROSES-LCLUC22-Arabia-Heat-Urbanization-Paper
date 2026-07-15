# Step 1: Load required libraries
library(tidyverse)
library(ggplot2)
library(dplyr)
library(scales)

# Step 2: Load and examine the data
df <- read.csv('06_pop_growth_sources_with_regional.csv')
print(paste("Data shape:", nrow(df), "rows,", ncol(df), "columns"))
print("First few rows:")
print(head(df))
print("Unique source classes:")
print(unique(df$class_2000))
print("Unique countries/regions:")
print(unique(df$Country))

# Step 3: Filter for NEW conversions to built-up areas (exclude built-up unchanged)
built_up_conversions <- df 

# Step 4: Prepare data for plotting
# Country mapping for abbreviations
country_mapping <- c(
  'Arabian_Peninsula' = 'AP',
  'Bahrain' = 'BAH', 
  'Kuwait' = 'KWT',
  'Oman' = 'OMN',
  'Saudi_Arabia' = 'SAU',
  'United_Arab_Emirates' = 'UAE',
  'Yemen' = 'YEM',
  'Qatar' = 'QTR'
)

# Prepare the data
conversion_data <- built_up_conversions %>%
  mutate(
    region = recode(Country, !!!country_mapping),
    source = class_2000,
    percentage = proportion_pop_increase
  ) %>%
  filter(!is.na(percentage) & percentage > 0) %>%  # Only positive conversions
  # Set region order (AP first, then countries)
  mutate(region = factor(region, levels = c('AP', 'BAH', 'KWT', 'OMN', 'SAU', 'UAE', 'YEM', 'QTR'))) %>%
  # Set source order for stacking  (top to bottom in the plot)
  mutate(source = factor(source, levels = c('Water', 'Vegetation', 'Cropland', 'Barren', 'Built Up')))

print("Conversion data preview:")
print(conversion_data)

# Step 5: Create the stacked bar chart with percentages
# Define colors to match your Python plot exactly
source_colors <- c(
  "Built Up" = "#9f9f9f",     # Gray for Built-Up Unchanged
  "Barren" = "#df6020",       # Orange/red for Barren to Built-Up
  "Cropland" = "#F5CDB4",     # Light orange for Cropland to Built-Up
  "Vegetation" = "#81A88D",   # Green for Vegetation to Built-Up  
  "Water" = "#78B7C5"         # Light blue for Water to Built-Up
)

# Calculate label positions for segments > 5%
label_data <- conversion_data %>%
  filter(percentage > 5) %>%  # Only label segments > 5%
  group_by(region) %>%
  arrange(desc(source)) %>%  # Make sure order matches the stacking
  mutate(
    cumsum_prev = lag(cumsum(percentage), default = 0),  # Previous cumulative sum
    label_position = cumsum_prev + percentage/2,         # Middle of current segment
    label_text = paste0(round(percentage, 0), "%")       # Format as percentage
  ) %>%
  ungroup()

# Create the plot
p1 <- ggplot(conversion_data, aes(x = region, y = percentage, fill = source)) +
  geom_bar(stat = "identity", alpha = 0.7, width = 0.5) +
  geom_text(data = label_data, 
            aes(x = region, y = label_position, label = label_text),
            inherit.aes = FALSE,  # Don't inherit the fill aesthetic
            size = 2.5, color = "black", fontface = "bold", alpha = 0.6) +
  scale_fill_manual(values = source_colors, 
                    name = "LCLU in 2000",
                    labels = function(x) paste(x)) +
  labs(
    x = "Region/Country",
    y = "% of Population Increase"
  ) +
  theme_minimal() +
  theme(
    axis.title = element_text(size = 10),
    axis.title.x = element_text(margin = margin(t = 10)),
    axis.text.x = element_text(hjust = 0.5, margin = margin(t = -5)),
    legend.position = "right",
    legend.justification.right = "bottom",
    legend.text = element_text(size = 7),
    legend.title = element_text(size = 8.5),
    legend.key.size = unit(0.5, "cm"),
    legend.margin = margin(l = 10),
    panel.grid.major.x = element_blank(),
    panel.grid.minor = element_blank(),
    panel.border = element_blank(),
  ) +
  scale_y_continuous(labels = scales::percent_format(scale = 1))

print(p1)

# ggsave('stacked-barplot-source-of-pop-increase.jpg', width = 8, height = 4, dpi = 600)