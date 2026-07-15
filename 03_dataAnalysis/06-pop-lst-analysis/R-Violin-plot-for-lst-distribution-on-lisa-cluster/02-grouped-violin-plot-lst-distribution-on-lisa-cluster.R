# Load necessary libraries
library(ggplot2)
library(readr)
library(dplyr)

# Read the data
df <- read_csv("../../00-input/03_csv/03-LISA-Analysis/02-lisa-analysis-inputs-YEM.csv")

# Calculate the overall mean of lst_2020
overall_mean <- mean(df$lst_2020, na.rm = TRUE)

# Filter to only include the three key LCLUC classes
subset_df <- df %>%
  filter(lclu_change %in% c(11, 41, 44))

# Create custom color palette for LCLUC classes (matching your Python palette)
lcluc_colors <- c(
  "Built-up Unchanged" = "#899DA4",
  "Barren to Built-up" = "#972D15", 
  "Barren Unchanged" = "#C7B19C"
)

# Alternative version with separate boxplots if you prefer the inner='box' look more explicitly
# Uncomment the code below if you want boxplots overlaid instead of quantile lines

ggplot(subset_df, aes(x = lisa_desc, y = lst_2020, fill = lclu_change_desc)) +
  # Violin plot
  geom_violin(width = 0.8,
              trim = TRUE,
              adjust = 0.8,
              alpha = 0.6,
              position = position_dodge(width = 0.68),
              colour = "white",
              size = 0.3)  +
  # Boxplot
  geom_boxplot(width = 0.1,
               position = position_dodge(width = 0.68),
               alpha = 0.7,
               outlier.shape = NA,
               colour = "#808080",
               size = 0.3) +
  
  # Overall mean line
  geom_hline(aes(yintercept = overall_mean, linetype = "Overall Mean LST"),
             color = "#788d7c", alpha = 0.7) +
  
  # Correct x-axis order
  scale_x_discrete(limits = c(
    "Not Significant",
    "High ΔPop - High ΔLST",
    "High ΔPop - Low ΔLST",
    "Low ΔPop - High ΔLST",
    "Low ΔPop - Low ΔLST"), 
    ) +
  
  # Color scales
  scale_fill_manual(values = lcluc_colors, name = "Major LCLUC") +
  
  scale_linetype_manual(name = NULL, values = "dashed",
                        guide = guide_legend(override.aes = list(color = "#788d7c"))) +
  
  labs(title = "2020 Absolute Temperature Distributions by LISA Cluster and Key LCLUC Classes",
       x = "LISA Cluster",
       y = "Land Surface Temperature 2020 (°C)") +
  theme_minimal() +
  theme(
    axis.text.x = element_text(angle = 45, hjust = 1, size = 9),
    panel.grid.major.x = element_blank(),
    panel.grid.minor.x = element_blank(),
    panel.grid.major.y = element_line(color = "#E5E5E5", linetype = "dotted"),
    panel.grid.minor.y = element_blank(),
    legend.position = "right",
    legend.box = "vertical",
    legend.spacing.y = unit(0.1, "cm"),
    legend.margin = margin(0, 0, 0, 0),
    plot.title = element_text(hjust = 0.5, size = 10),
    plot.margin = margin(20, 20, 20, 20))

