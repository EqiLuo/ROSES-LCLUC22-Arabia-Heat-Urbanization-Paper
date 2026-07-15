# this code was adpoted from an R code I found online by @scbrown86
# https://gist.github.com/scbrown86/2779137a9378df7b60afd23e0c45c188
# to make the bivariate plot of Δ LST and Δ Pop

# Load required libraries
library(terra)
library(classInt)
library(data.table)
library(ggplot2)
library(raster)
library(patchwork)
library(Cairo)

colmat <- function(nbreaks = 3, breakstyle = "equal",
                   upperleft = "#0096EB", upperright = "#820050",
                   bottomleft = "#BEBEBE", bottomright = "#FFE60F",
                   xlab = "x label", ylab = "y label", plotLeg = TRUE,
                   saveLeg = FALSE) {
  # Using data.table instead of tidyverse
  library(data.table)
  require(ggplot2)
  require(classInt)
  
  if (breakstyle == "sd") {
    warning("SD breaks style cannot be used.\nWill not always return the correct number of breaks.\nSee classInt::classIntervals() for details.\nResetting to quantile",
            call. = FALSE, immediate. = FALSE)
    breakstyle <- "quantile"
  }
  
  # The colours can be changed by changing the HEX codes for:
  # upperleft, upperright, bottomleft, bottomright
  my.data <- seq(0, 1, .01)
  
  # Default uses terciles (Lucchesi and Wikle [2017] doi: 10.1002/sta4.150)
  my.class <- classInt::classIntervals(my.data,
                                       n = nbreaks,
                                       style = breakstyle)
  
  my.pal.1 <- classInt::findColours(my.class, c(upperleft, bottomleft))
  my.pal.2 <- classInt::findColours(my.class, c(upperright, bottomright))
  
  col.matrix <- matrix(nrow = 101, ncol = 101, NA)
  for (i in 1:101) {
    my.col <- c(paste(my.pal.1[i]), paste(my.pal.2[i]))
    col.matrix[102 - i, ] <- classInt::findColours(my.class, my.col)
  }
  
  # Calculate indices for the breaks - THIS IS THE FIXED PART
  seqs <- round(seq(1, 101, length.out = nbreaks))
  
  # Extract the reduced matrix at the break points
  reduced_matrix <- col.matrix[seqs, seqs]
  
  # Create a data.table with explicit coordinates just like the original
  legend_dt <- data.table(
    Y = rep(seq(from = 1, to = nbreaks, by = 1), each = nbreaks),
    X = rep(seq(from = 1, to = nbreaks, by = 1), times = nbreaks)
  )
  
  # Add colors from the reduced matrix, ensuring the Y orientation is correct
  for (i in 1:nrow(legend_dt)) {
    x_idx <- legend_dt[i, X]
    y_idx <- legend_dt[i, Y]
    legend_dt[i, HEXCode := reduced_matrix[nbreaks + 1 - y_idx, x_idx]]
  }
  
  # THIS IS THE SIMPLEST APPROACH:
  # Just create a data frame in the same way as the original code,
  # but use data.table syntax - keeping it as close as possible
  # to the original working version
  
  # Convert matrix to data.table
  col.dt <- as.data.table(reduced_matrix)
  
  # Add row information
  col.dt[, Y := .I]
  
  # Convert wide format to long
  col.dt_long <- melt(col.dt,
                      id.vars = "Y",
                      variable.name = "X",
                      value.name = "HEXCode")
  
  # Extract numeric value from X
  col.dt_long[, X := as.integer(gsub("V", "", X))]
  
  # Use plotLeg if you want a preview of the legend
  if (plotLeg) {
    p <- ggplot(col.dt_long, aes(X, Y, fill = HEXCode)) +
      geom_tile() +
      scale_fill_identity() +
      coord_equal(expand = FALSE) +
      theme_void() +
      theme(aspect.ratio = 1,
            axis.title = element_text(size = 10, colour = "black", hjust = 0.5,
                                      vjust = 1),
            axis.title.y = element_text(angle = 90, hjust = 0.5)) +
      xlab(bquote(.(xlab) ~ symbol("\256"))) +
      ylab(bquote(.(ylab) ~ symbol("\256")))
    print(p)
    assign(
      x = "BivLegend",
      value = p,
      pos = .GlobalEnv
    )
  }
  
  # Use saveLeg if you want to save a copy of the legend
  if (saveLeg) {
    ggsave(filename = "bivLegend.pdf", plot = p, device = "pdf",
           path = "./", width = 4, height = 4, units = "in",
           dpi = 300)
  }
  
  # Return the reduced matrix with attributes
  attr(reduced_matrix, "breakstyle") <- breakstyle
  attr(reduced_matrix, "nbreaks") <- nbreaks
  return(reduced_matrix)
}


# Function to assign colour-codes to raster data revised from original codes
# IN THIS CODE, THE BREAK VALUES OF 'X', 'Y' WILL BE RETURNED FOR INSPECTION
bivariate.map.optimized <- function(rasterx, rastery, colourmatrix = col.matrix,
                                    export.colour.matrix = TRUE,
                                    outname = paste0("colMatrix_rasValues", names(rasterx))) {
  # Still using raster package for compatibility
  require(raster)
  require(classInt)
  
  # Create a mask for non-NA values in both rasters
  mask_x <- !is.na(getValues(rasterx))
  mask_y <- !is.na(getValues(rastery))
  mask <- mask_x & mask_y
  
  # Get values only for non-NA cells
  quanx <- getValues(rasterx)[mask]
  quany <- getValues(rastery)[mask]
  
  # Skip processing if no valid data
  if(length(quanx) == 0 || length(quany) == 0) {
    warning("No valid data in rasters")
    return(rasterx)
  }
  
  # Calculate breaks for x
  brks_x <- classIntervals(quanx,
                           n = attr(colourmatrix, "nbreaks"),
                           style = attr(colourmatrix, "breakstyle"))$brks
  
  # Add small epsilon to avoid boundary issues
  brks_x[-1] <- brks_x[-1] + seq_along(brks_x[-1]) * .Machine$double.eps
  
  # Calculate breaks for y
  brks_y <- classIntervals(quany,
                           n = attr(colourmatrix, "nbreaks"),
                           style = attr(colourmatrix, "breakstyle"))$brks
  
  brks_y[-1] <- brks_y[-1] + seq_along(brks_y[-1]) * .Machine$double.eps
  
  # Directly calculate class membership
  class_x <- findInterval(quanx, brks_x, all.inside = TRUE)
  class_y <- findInterval(quany, brks_y, all.inside = TRUE)
  
  # Process color matrix
  col.matrix2 <- colourmatrix
  cn <- unique(colourmatrix)
  for (i in 1:length(col.matrix2)) {
    ifelse(is.na(col.matrix2[i]),
           col.matrix2[i] <- 1, 
           col.matrix2[i] <- which(col.matrix2[i] == cn)[1])
  }
  
  # Export the colour matrix if requested
  if (export.colour.matrix) {
    exportCols <- as.data.frame(cbind(
      as.vector(col.matrix2), as.vector(colourmatrix),
      t(col2rgb(as.vector(colourmatrix)))
    ))
    colnames(exportCols)[1:2] <- c("rasValue", "HEX")
    assign(x = outname, value = exportCols, pos = .GlobalEnv)
  }
  
  # Create all values vector, starting with NA
  all_values <- rep(NA, ncell(rasterx))
  
  # Get color values for valid cells only
  valid_indices <- which(mask)
  for (i in 1:length(valid_indices)) {
    idx <- valid_indices[i]
    all_values[idx] <- as.numeric(col.matrix2[class_y[i], class_x[i]])
  }
  
  # Create result raster
  result <- rasterx
  result[] <- all_values
  
  return(list(
    raster = result,
    breaks_x = brks_x,
    breaks_y = brks_y
  ))
}


###################### RUN THE ANALYSIS #######################


# Load the Raster Data
pop_change <- raster("../../00-input/02_raster/00-UAE-Trial/Population_Change_2000_2020_UAE.tif")
lst_change <- raster("../../00-input/02_raster/00-UAE-Trial/LST_Change_2000_2020_UAE.tif")

pop_change_masked <- pop_change
pop_change_masked[pop_change_masked == 0] <- NA

# pop_change[pop_change == 0] <-NA

# # For now, clip to extent of Greater Dubai region
# clipExt <- extent(54.8656766, 55.8298603, 24.7674433, 25.6377066)
# pop_change_small <- crop(pop_change, clipExt)
# lst_change_small <- crop(lst_change, clipExt)

# # Mask the pixels where there is no population change (Δpop = 0)
# pop_change_small_masked <- pop_change_small
# pop_change_small_masked[pop_change_small_masked == 0] <- NA

# Define the number of breaks
nBreaks <- 6

# Create the colour matrix
col.matrixQ <- colmat(nbreaks = nBreaks, breakstyle = "fisher",
                      xlab = "Δ LST", ylab = "Δ POP", 
                      upperleft = "#240d5e", upperright = "#b30000", 
                      bottomleft = "#c3b3d8", bottomright = "#ffcc80",
                      saveLeg = FALSE, plotLeg = TRUE)


# Run the function to get the result (raster & break values)
biv_result <- bivariate.map.optimized(rasterx = lst_change, 
                                      rastery = pop_change_masked,
                                      export.colour.matrix = FALSE,
                                      colourmatrix = col.matrixQ)

# Access the raster and breaks
bivmapQ <- biv_result$raster
lst_breaks <- biv_result$breaks_x
pop_breaks <- biv_result$breaks_y

# Print the breaks
print(lst_breaks)
print(pop_breaks)

# Convert to dataframe for plotting with ggplot
bivMapDFQ <- setDT(as.data.frame(bivmapQ, xy = TRUE))
colnames(bivMapDFQ)[3] <- "BivValue"
bivMapDFQ <- melt(bivMapDFQ, id.vars = c("x", "y"),
                  measure.vars = "BivValue",
                  value.name = "bivVal",
                  variable.name = "Variable")

# Make the map using ggplot
map_q <- ggplot(bivMapDFQ, aes(x = x, y = y)) +
  geom_raster(aes(fill = bivVal)) +
  scale_fill_gradientn(colours = col.matrixQ, na.value = "transparent") + 
  theme_bw() +
  theme(text = element_text(size = 10, colour = "black")) +
  # Add country boundaries if you have them
  # borders(colour = "black", size = 0.5) +  # You may need a UAE-specific shapefile
  coord_quickmap(expand = FALSE) +
  theme(legend.position = "none",
        plot.background = element_blank(),
        strip.text = element_text(size = 10, colour = "black"),
        axis.text.y = element_text(angle = 90, hjust = 0.5),
        axis.text = element_text(size = 10, colour = "black"),
        axis.title = element_text(size = 10, colour = "black")) +
  labs(x = "Longitude", y = "Latitude", 
       title = "Bivariate Map of LST Change vs Population Change in Dubai, UAE 2000-2020")

# Combine the map with the legend
final_map <- map_q + 
  inset_element(BivLegend + theme(plot.background = element_rect(fill = "white",
                                                                 colour = NA)), 
                left = 1.01, bottom = -0.05, right = 1.16, top = 0.16,
                align_to = "panel")

# Display the final map
print(final_map)

##############SAVE OUTPUTS###############

# Save the final plot
ggsave(plot = final_map, 
       filename = 'BivariatePlot-LST-Change-POP-Change-masked-UAE.pdf', path = "./",
       width = 10, height = 6, units = "in",
       device = cairo_pdf,
       dpi = 320)

# Save the bivmapQ raster 
# bivmapQ is the raster output from the bivariate.map.optimized() function 
# that contains the classified values representing the combined relationship 
# between LST change and population change

# check the crs 
terra::crs(bivmapQ)

# Save as a geotiff file
terra::writeRaster(bivmapQ, 
                   filename = "bivariate_class.tif", 
                   overwrite = TRUE,
                   options = c("COMPRESS=DEFLATE"))

# 1. Get the color matrix and pixel values
nBreaks <- attr(col.matrixQ, "nbreaks")

# 2. Extract all the color information
# Set export.colour.matrix = TRUE to get the mapping
biv_result <- bivariate.map.optimized(rasterx = lst_change_small, 
                                      rastery = pop_change_small_masked,
                                      export.colour.matrix = TRUE,  # Changed to TRUE
                                      colourmatrix = col.matrixQ)

# This creates a global object with color mapping - check what it's called
# Look for objects that start with "colMatrix_rasValues"
ls(pattern = "colMatrix_rasValues")

# Or extract manually:
color_mapping <- data.frame(
  PixelValue = 1:(nBreaks^2),
  HEXColor = as.vector(col.matrixQ)
)

# 3. Get the classification breaks  
lst_breaks <- biv_result$breaks_x
pop_breaks <- biv_result$breaks_y

# 4. Create a comprehensive lookup table
# Get unique values from your classified raster
unique_values <- unique(values(bivmapQ))
unique_values <- unique_values[!is.na(unique_values)]

# Create lookup table
lookup_table <- data.frame(
  PixelValue = unique_values,
  HEXColor = col.matrixQ[unique_values]
)

# 5. Print everything you need for ArcGIS
cat("=== CLASSIFICATION BREAKS ===\n")
cat("LST Change Breaks:\n")
print(lst_breaks)
cat("\nPopulation Change Breaks:\n") 
print(pop_breaks)

cat("\n=== COLOR MAPPING FOR ARCGIS ===\n")
print(lookup_table)

# 6. Save the color mapping to CSV for easy import
write.csv(lookup_table, "bivariate_color_mapping.csv", row.names = FALSE)

# 7. Also save break values
breaks_info <- data.frame(
  Variable = c(rep("LST_Change", length(lst_breaks)), 
               rep("Pop_Change", length(pop_breaks))),
  BreakValue = c(lst_breaks, pop_breaks)
)
write.csv(breaks_info, "classification_breaks.csv", row.names = FALSE)