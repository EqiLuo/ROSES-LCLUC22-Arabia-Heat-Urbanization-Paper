library(ggplot2)
library(tidyr)
library(dplyr)

# Read the data
data <- read.csv("country_summary_comparison.csv")

# Define colors
class_colors <- c(
  'built-up' = '#B2B2B2',     # grey 
  'cropland' = '#FF5500',     # orange
  'vegetation' = '#267300',   # dark green
  'barren' = '#FFD37F',       # beige
  'water' = '#0084A8'         # blue
)


# Reshape data to long format
data_long <- data %>%
  select(Country, ends_with("_change_km2")) %>%
  pivot_longer(cols = ends_with("_change_km2"), 
               names_to = "LCLU_type", 
               values_to = "change_km2") %>%
  mutate(
    LCLU_type = gsub("_change_km2", "", LCLU_type),
    LCLU_type = gsub("\\s+", "-", LCLU_type),  # Replace spaces with hyphens
    LCLU_type = tolower(LCLU_type)
  )


# Create the plot
ggplot(data_long, aes(x = Country, y = change_km2, fill = LCLU_type)) +
  geom_col(position = "dodge", width = 0.7) +
  scale_fill_manual(values = class_colors, name = "LCLU Class") +
  scale_y_continuous(
    trans = "asinh",  # asinh transformation handles negative values well
    breaks = c(-20000, -5000, -1000, -100, 0, 100, 1000, 5000, 20000),
    labels = c("-20", "-5k", "-1k", "-100", "0", "100", "1k", "5k", "20k")
  ) +
  geom_hline(yintercept = 0, linetype = "dashed", alpha = 0.5, color = "black") +
  theme_minimal() +
  labs(
    y = "Area Change (km²)", 
    x = "Country",
    title = "Absolute Land Cover Change by Country (2000-2020)"
  ) +
  theme(
    axis.text.x = element_text(angle = 45, hjust = 1),
    legend.position = "bottom",
    panel.grid.minor = element_blank()
  )




