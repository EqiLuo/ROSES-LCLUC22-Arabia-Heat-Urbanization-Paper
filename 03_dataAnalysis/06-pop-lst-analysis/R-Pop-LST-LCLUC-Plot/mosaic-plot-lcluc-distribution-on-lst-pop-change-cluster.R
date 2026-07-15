# Load necessary packages
library(ggplot2)
library(ggmosaic)
library(colorspace)  # For better color palettes
library(vcd)

# Load your data
data <- read.csv("../../00-input/03_csv/03-LISA-Analysis/05-lcluc-distribution-on-lisa-cluster-summary-ArabianPeninsula.csv")

# Ensure categories are factors with proper ordering
data$category <- factor(data$category, 
                        levels = c("Built-up Unchanged", 
                                   "Barren to Built-up", 
                                   "Barren Unchanged", 
                                   # "Cropland to Barren",
                                   # "Vegetation to Barren",
                                   "Others"))

data$lisa_desc<- factor(data$lisa_desc,
                            levels = c(
                              # "Not Significant",
                              "High ΔPop - High ΔLST",
                              "High ΔPop - Low ΔLST",
                              "Low ΔPop - High ΔLST", 
                              "Low ΔPop - Low ΔLST"
                              ))

# Filter out non-significant clusters
significant_data <- data[data$lisa_desc != "Not Significant", ]

# Create a mosaic plot using ggmosaic
mosaic_plot <- ggplot(significant_data) +
  geom_mosaic(aes(x = product(lisa_desc), 
                  fill = category, 
                  weight = count)) +
  labs(title = "Distribution of LCLUC Types Across Population-Temperature Change Clusters",
       x = "LCLUC Category", 
       y = "Proportion") +
  theme_minimal() +
  theme(axis.text.x = element_text(angle = 45, hjust = 1),
        legend.position = "right",
        plot.title = element_text(hjust = 0.5, size = 14),
        legend.title = element_text(size = 10)) +
  scale_fill_brewer(palette = "Set3", name = "POP-LST Cluster")

# Display the plot
print(mosaic_plot)



# # Create a contingency table
# # Assuming your data is already in the right format
# # Create a contingency table
# mosaic_data <- xtabs(count ~ lisa_desc + category, data = data)
# 
# # Create a more continuous shading using the parameters that shading_hcl actually accepts
# custom_shading <- shading_hcl(
#   mosaic_data, 
#   h = c(260, 0),     # Hue: blue for positive, red for negative
#   c = 80,            # Chroma (color intensity)
#   l = c(45, 95),     # Luminance range
#   interpolate = TRUE # Enable interpolation for smoother transitions
# )
# 
# gargs <- list(interpolate=c(1,2,4,8))
# 
# # Create mosaic plot with custom continuous shading
# mosaic(mosaic_data,
#        main = "Distribution of LCLUC Types Within POP-LST Clusters",
#        gp = custom_shading,
#        shade=TRUE,
#        legend = TRUE,
#        dir = c("v", "h"),
#        rot_labels = c(45, 0, 0, 0))
# 
# summary(mosaic_data)

