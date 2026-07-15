# Load necessary libraries
library(ggplot2)
library(ggforce)
library(ggdist)
library(gghalves)
library(readr)

# Read the data
df <- read_csv("../../00-input/03_csv/03-LISA-Analysis/02-lisa-analysis-inputs-BAH.csv")

# Calculate the overall mean of lst_2020
overall_mean <- mean(df$lst_2020, na.rm = TRUE)

# Create custom color palette matching your specifications
lisa_colors <- c(
  "Not Significant" = "#979797",
  "High ΔPop - High ΔLST" = "#B34848",
  "High ΔPop - Low ΔLST" = "#FFCC80",
  "Low ΔPop - High ΔLST" = "#C3B3D8",
  "Low ΔPop - Low ΔLST" = "#3a256e"
)

# Create violin plot
ggplot(df, aes(x = lisa_desc, y = lst_2020, fill = lisa_desc)) +
  geom_violin(trim = TRUE, 
              adjust = .8, 
              colour = "#C5C5C5",
              alpha = 0.8
              ) +
  geom_boxplot(width = 0.07, fill = "white", alpha = 0.5, outlier.shape = NA, colour = "#808080") +  # Add boxplot inside violins
  # geom_hline(yintercept = overall_mean, linetype = "dashed", color = "#788d7c", alpha = 0.7) +
  geom_hline(aes(yintercept = overall_mean, linetype = "Mean LST"), 
             color = "#788d7c", alpha = 0.7) +
  scale_x_discrete(limits = c(
    "Not Significant",
    "High ΔPop - High ΔLST", 
    "High ΔPop - Low ΔLST", 
    "Low ΔPop - High ΔLST", 
    "Low ΔPop - Low ΔLST")) +
  scale_fill_manual(values = lisa_colors, name = "LISA Clusters") +
  # Add a scale for the linetype aesthetic
  scale_linetype_manual(name = NULL, values = "dashed", 
                        guide = guide_legend(override.aes = list(color = "#788d7c"))) +
  labs(title = "2020 Absolute Temperature Distributions by LISA Cluster",
       x = NULL,
       y = "Land Surface Temperature in 2020 (°C)") +
  theme_minimal() +
  theme(
    axis.text.x = element_blank(),  # Remove x-axis labels
    axis.ticks.x = element_blank(),  # Remove x-axis ticks for cleaner look
    panel.grid.major.x = element_blank(),  # Remove vertical grid lines
    panel.grid.minor.x = element_blank(),  # Remove minor vertical grid lines
    panel.grid.major.y = element_line(color = "#E5E5E5", linetype = "dotted"),
    panel.grid.minor.y = element_blank(),
    legend.position = "right",
    legend.box = "vertical", # Stack legends vertically
    legend.spacing.y = unit(0.1, "cm"),       # Reduce vertical spacing between legend items
    legend.margin = margin(0, 0, 0, 0), 
    plot.title = element_text(hjust = 0.5), # Center title
    plot.margin = margin(20, 20, 20, 20))  

