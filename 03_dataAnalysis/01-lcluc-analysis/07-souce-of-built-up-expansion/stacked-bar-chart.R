
# Step 1: Load required libraries
library(tidyverse)
library(ggplot2)
library(dplyr)
library(scales)


# Step 2: Load and examine the data
df <- read.csv('05_land_use_change_summary_sq_km_clean.csv')
print(paste("Data shape:", nrow(df), "rows,", ncol(df), "columns"))
print("First few rows:")
print(head(df))
print("Unique classes in 2000:")
print(unique(df$class_2000))
print("Unique classes in 2020:")
print(unique(df$class_2020))

# Step 3: Filter for NEW conversions to built-up areas (exclude built-up unchanged)
built_up_conversions <- df %>%
  filter(grepl("Built", class_2020, ignore.case = TRUE) & 
           !grepl("Built", class_2000, ignore.case = TRUE))

print(paste("Found", nrow(built_up_conversions), "rows with NEW conversions to built-up"))
print("NEW conversions to built-up (excluding built-up unchanged):")
print(built_up_conversions)

# Step 4: Reshape data for plotting
# Define regions to include
regions <- c('AP', 'BAH', 'KWT', 'OMN', 'SAU', 'UAE', 'YEM', 'QTR')

# Create long format data
conversion_data <- built_up_conversions %>%
  select(class_2000, all_of(paste0("area_change_", regions))) %>%
  pivot_longer(cols = starts_with("area_change_"), 
               names_to = "region", 
               values_to = "area") %>%
  mutate(region = gsub("area_change_", "", region)) %>%
  filter(!is.na(area) & area > 0) %>%  # Only positive conversions
  rename(source = class_2000)

print("Conversion data preview:")
print(head(conversion_data, 10))

# Step 5: Calculate percentages for each region and set factor orders
percentage_data <- conversion_data %>%
  group_by(region) %>%
  mutate(percentage = (area / sum(area)) * 100) %>%
  ungroup() %>%
  # Set region order
  mutate(region = factor(region, levels = c('AP', 'BAH', 'KWT', 'OMN', 'SAU', 'UAE', 'YEM', 'QTR'))) %>%
  # Set source order for stacking (bottom to top: Barren, Vegetation, Cropland, Water)
  mutate(source = factor(source, levels = c('Water', 'Cropland', 'Vegetation', 'Barren')))

print("Percentage data preview:")
print(head(percentage_data, 10))

# Step 6: Create the stacked bar chart with percentages
# Define colors for each source type
source_colors <- c(
  "Barren" = "#FFD37F",      # Dark brown
  "Vegetation" = "#267300",   # Forest green
  "Cropland" = "#FF5500",     # Dark orange
  "Water" = "#0084A8"         # Royal blue
)

# Create the plot
# First, calculate label positions for segments > 10%
label_data <- percentage_data %>%
  filter(percentage > 5) %>%  # Only label segments > 10%
  group_by(region) %>%
  arrange(desc(source)) %>%  # Make sure order matches the stacking
  mutate(
    cumsum_prev = lag(cumsum(percentage), default = 0),  # Previous cumulative sum
    label_position = cumsum_prev + percentage/2,         # Middle of current segment
    label_text = paste0(round(percentage, 0), "%")       # Format as percentage
  ) %>%
  ungroup()


p1 <- ggplot(percentage_data, aes(x = region, y = percentage, fill = source)) +
  geom_bar(stat = "identity", alpha = 0.7, width = 0.5) +
  geom_text(data = label_data, 
            aes(x = region, y = label_position, label = label_text),
            inherit.aes = FALSE,  # Don't inherit the fill aesthetic
            size = 2.5, color = "black", fontface = "bold", alpha=0.6) +  # White text, bold
  scale_fill_manual(values = source_colors, 
                    name = "Source Land Cover",
                    labels = function(x) paste(x, "→ Built-up")) +
  labs(
    x = "Region/Country",
    y = "Percentage of New Built-up Area (%)"
  ) +
  theme_minimal() +
  theme(
    axis.title = element_text(size = 10),
    axis.title.x = element_text( margin = margin(t = 10)),
    axis.text.x = element_text(hjust = 0.5, margin = margin(t = -5)),
    #legend.margin = margin(0, 0, 0, 0), # turned off for alignment
    legend.position = "right",
    legend.justification.right = "bottom",
    legend.text = element_text(size = 7),           # Smaller legend text
    legend.title = element_text(size = 8.5),         # Smaller legend title
    legend.key.size = unit(0.5, "cm"),             # Smaller legend color boxes
    legend.margin = margin(l = 10),                # Reduce left margin of legend
    panel.grid.major.x = element_blank(),
    panel.grid.minor = element_blank()
  ) +
  scale_y_continuous(labels = scales::percent_format(scale = 1))

print(p1)

# ggsave('Rplot.jpg', width = 8, height = 4, dpi = 600)

