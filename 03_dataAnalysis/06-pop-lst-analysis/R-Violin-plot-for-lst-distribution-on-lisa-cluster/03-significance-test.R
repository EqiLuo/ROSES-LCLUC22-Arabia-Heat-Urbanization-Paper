# =============================================================
# Kruskal-Wallis test of 2020 LST distributions across Bi-LISA
# cluster types, run on full data for the Arabian Peninsula and
# seven countries.
# =============================================================

# Load packages
library(readr)
library(dplyr)
library(rstatix)
library(stringr)

# --- Configuration ---
csv_dir <- "../../00-input/03_csv/03-LISA-Analysis/"
output_csv <- "kw_lst_by_lisa_cluster_full_data.csv"

# --- Helper: run Kruskal-Wallis for a single region ---
run_kw_for_region <- function(file_path) {
  
  # Extract region label from filename
  region_code <- str_extract(basename(file_path), "(?<=inputs-clean-).*(?=\\.csv)")
  region_name <- ifelse(region_code == "AP", "Arabian Peninsula", region_code)
  
  message("Processing: ", region_name)
  
  # Read and clean
  data <- read_csv(file_path, show_col_types = FALSE) %>%
    filter(!is.na(lst_2020), !is.na(lisa_desc)) %>%
    mutate(lisa_desc = factor(lisa_desc, levels = c(
      "High ΔPop - High ΔLST",
      "High ΔPop - Low ΔLST",
      "Low ΔPop - High ΔLST",
      "Low ΔPop - Low ΔLST"
    )))
  
  # Kruskal-Wallis omnibus test on full data
  kw <- data %>% kruskal_test(lst_2020 ~ lisa_desc)
  
  # Effect size (eta-squared based on H)
  eff <- data %>% kruskal_effsize(lst_2020 ~ lisa_desc)
  
  # Per-cluster summary for sanity check
  cluster_summary <- data %>%
    group_by(lisa_desc) %>%
    summarise(
      n = n(),
      mean_lst = round(mean(lst_2020), 2),
      median_lst = round(median(lst_2020), 2),
      sd_lst = round(sd(lst_2020), 2),
      .groups = "drop"
    )
  
  # Print full result for this region
  cat("\n============================================================\n")
  cat("Region:", region_name, "\n")
  cat("============================================================\n")
  cat("\nPer-cluster summary:\n")
  print(cluster_summary)
  cat("\nKruskal-Wallis omnibus test:\n")
  print(kw)
  cat("\nEffect size:\n")
  print(eff)
  
  # Return one-row summary for the combined table
  data.frame(
    region = region_name,
    n_total = sum(cluster_summary$n),
    kw_chi2 = round(kw$statistic, 2),
    kw_df = kw$df,
    kw_p = format.pval(kw$p, digits = 3, eps = 0.001),
    eta2_H = round(eff$effsize, 3),
    magnitude = as.character(eff$magnitude),
    stringsAsFactors = FALSE
  )
}

# --- Identify and order the files (AP first, then countries A-Z) ---
csv_files <- list.files(csv_dir, pattern = "03-lisa-analysis-inputs-clean-.*\\.csv", 
                        full.names = TRUE)

ap_file <- csv_files[grep("AP\\.csv$", csv_files)]
country_files <- sort(csv_files[!csv_files %in% ap_file])
all_files <- c(ap_file, country_files)

# --- Run across all regions ---
results_list <- lapply(all_files, run_kw_for_region)
summary_table <- do.call(rbind, results_list)

# --- Print and save the combined summary ---
cat("\n============================================================\n")
cat("Combined summary across all regions:\n")
cat("============================================================\n")
print(summary_table)

write_csv(summary_table, output_csv)
cat("\nSummary saved to:", output_csv, "\n")