library(ggplot2)
library(dplyr)
library(scales)
library(patchwork)
library(stringr)

stats_dir <- "../../00-input/03_csv/02-LST-LCLUC-Analysis/"

box_all <- list.files(stats_dir, pattern = "01-lst-boxstats-.*\\.csv", full.names = TRUE)
pop_all <- list.files(stats_dir, pattern = "01-lst-change-statistics-on-lcluc-analysis-inputs-.*\\.csv", full.names = TRUE)

desired_order <- c('AP', 'BAH', 'KWT', 'OMN', 'SAU', 'UAE', 'YEM', 'QTR')

pick <- function(files, region) files[grep(paste0("-", region, "\\.csv$"), files)][1]
box_files <- unname(sapply(desired_order, function(r) pick(box_all, r)))
pop_files <- unname(sapply(desired_order, function(r) pick(pop_all, r)))

missing <- desired_order[is.na(box_files) | is.na(pop_files)]
if (length(missing) > 0) stop("Missing stats CSVs for: ", paste(missing, collapse = ", "))

selected_classes <- c("Barren to Built-up", "Barren Unchanged", "Built-up Unchanged")

class_colors  <- c("Barren to Built-up" = "#FF7F7F",
                   "Barren Unchanged"   = "#B6AD90",
                   "Built-up Unchanged" = "#4E4E4E")
median_colors <- c("Barren to Built-up" = "black",
                   "Barren Unchanged"   = "black",
                   "Built-up Unchanged" = "white")

# reference row order from AP means (Barren Unchanged bottom -> Barren to Built-up top)
ap_box <- read.csv(box_files[1]) %>%
  filter(lclu_change_desc %in% selected_classes) %>%
  arrange(lst_change_mean)
reference_order <- rev(ap_box$lclu_change_desc)

# shared x-range across all panels; whiskers can fall below 0 at the 5th percentile
whisk <- box_files %>%
  lapply(function(f) read.csv(f) %>%
           filter(lclu_change_desc %in% selected_classes) %>%
           summarise(lo = min(lst_change_whislo), hi = max(lst_change_whishi))) %>%
  bind_rows()
x_min <- floor(min(whisk$lo))
x_max <- ceiling(max(whisk$hi)) + 1
x_breaks <- sort(unique(c(seq(0, x_max, by = 2), seq(0, x_min, by = -2))))

box_h <- 0.30  # IQR box half-height

create_region_plot <- function(index) {
  region_name <- str_extract(basename(box_files[index]), "(?<=boxstats-).*(?=\\.csv)")
  
  box <- read.csv(box_files[index]) %>% filter(lclu_change_desc %in% selected_classes)
  pop <- read.csv(pop_files[index]) %>% select(lclu_change_desc, pop_change_sum)
  
  df <- data.frame(lclu_change_desc = reference_order) %>%
    left_join(box, by = "lclu_change_desc") %>%
    left_join(pop, by = "lclu_change_desc") %>%
    mutate(pop_change_sum = ifelse(is.na(pop_change_sum), 0, pop_change_sum),
           ypos = match(lclu_change_desc, reference_order))
  
  is_left_side <- (index - 1) %% 2 == 0
  
  p_main <- ggplot(df) +
    geom_vline(xintercept = 0, linetype = "dotted", color = "black", alpha = 0.5) +
    geom_segment(aes(x = lst_change_whislo, xend = lst_change_q1, y = ypos, yend = ypos),
                 linetype = "dashed", linewidth = 0.3, color = "grey30") +
    geom_segment(aes(x = lst_change_q3, xend = lst_change_whishi, y = ypos, yend = ypos),
                 linetype = "dashed", linewidth = 0.3, color = "grey30") +
    geom_rect(aes(xmin = lst_change_q1, xmax = lst_change_q3,
                  ymin = ypos - box_h, ymax = ypos + box_h, fill = lclu_change_desc),
              color = "grey30", linewidth = 0.3, alpha = 0.7) +
    geom_segment(aes(x = lst_change_median, xend = lst_change_median,
                     y = ypos - box_h, yend = ypos + box_h, color = lclu_change_desc),
                 linewidth = 0.5) +
    geom_point(aes(x = lst_change_mean, y = ypos),
               shape = 21, fill = "white", color = "black", size = 1.7, stroke = 0.5) +
    geom_text(aes(x = lst_change_whishi, y = ypos,
                  label = paste0(round(lst_change_mean, 2), "\u00B0C")),
              hjust = 0, nudge_x = 0.15, color = "black", size = 2.5) +
    scale_fill_manual(values = class_colors, guide = "none") +
    scale_color_manual(values = median_colors, guide = "none") +
    scale_x_continuous(limits = c(x_min, x_max), breaks = x_breaks) +
    scale_y_continuous(breaks = seq_along(reference_order), labels = reference_order,
                       limits = c(0.5, length(reference_order) + 0.5)) +
    labs(title = region_name, x = NULL, y = NULL) +
    theme_minimal() +
    theme(
      plot.title = element_text(size = 9, face = "bold", hjust = 0.35),
      axis.text.x = element_text(size = 7, face = "bold"),
      axis.text.y = if (is_left_side) element_text(size = 8, face = "bold") else element_blank(),
      panel.grid.major.y = element_blank(),
      panel.grid.minor = element_blank(),
      plot.margin = margin(5, 1, 5, 5))
  
  df$lclu_factor <- factor(df$lclu_change_desc, levels = reference_order)
  max_pop <- max(df$pop_change_sum)
  pop_limit <- max_pop * 1.3
  
  p_pop <- ggplot(df, aes(x = pop_change_sum, y = lclu_factor)) +
    geom_bar(stat = "identity", fill = "#ac87a0", alpha = 0.7, width = 0.8) +
    geom_text(aes(label = ifelse(pop_change_sum > 500000,
                                 paste0(round(pop_change_sum / 1000000, 1)), ""),
                  x = pop_change_sum + (max_pop * 0.05)),
              hjust = 0, vjust = 0.5, size = 2.3) +
    scale_x_continuous(
      labels = function(x) paste0(round(x / 1000000, 1)),
      limits = c(0, pop_limit),
      breaks = if (region_name == "OMN") c(0, 500000)
      else if (region_name == "AP")  c(0, 10000000)
      else if (region_name == "YEM") c(0, 2000000)
      else if (region_name == "QTR") c(0, 500000)
      else if (region_name == "KWT") c(0, 1000000)
      else if (region_name == "BAH") c(0, 300000)
      else if (region_name == "UAE") c(0, 1000000, 2000000)
      else scales::pretty_breaks(n = 3),
      expand = c(0, 0)) +
    labs(x = NULL, y = NULL) +
    theme_minimal() +
    theme(
      axis.text.y = element_blank(),
      axis.text.x = element_text(size = 6, angle = 45, hjust = 0.5, face = "bold"),
      panel.grid.major.y = element_blank(),
      panel.grid.minor = element_blank(),
      plot.margin = margin(0, -8, 5, -3))
  
  p_main + p_pop + plot_layout(ncol = 2, widths = c(4, 1)) &
    theme(plot.margin = margin(5, 0, 5, 0))
}

plot_list <- lapply(seq_along(box_files), create_region_plot)

combined_plot <- wrap_plots(plot_list, ncol = 2, nrow = 4) +
  plot_annotation(theme = theme(plot.margin = margin(5, 5, 5, 5)))

combined_plot