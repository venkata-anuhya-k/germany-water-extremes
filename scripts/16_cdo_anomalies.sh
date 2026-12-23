#!/usr/bin/env bash
# 16 - Soil-moisture anomalies with CDO (Climate Data Operators) (Module B6)
#
# Repeats a step from script 01 with CDO instead of Python, to check that both give
# the same German-mean anomalies:
#   1. German mean of the grid (area-weighted)            cdo fldmean
#   2. Monthly climatology 1991-2020 (as in script 01)     cdo ymonmean -selyear
#   3. Anomaly = value minus climatology of its month      cdo ymonsub
#   4. Map of the mean anomaly over 2018-2020              cdo timmean -selyear (grid)
#   5. Text tables for Python                              cdo outputtab
#
# Run in Linux / WSL from the project folder:
#   bash scripts/16_cdo_anomalies.sh
# Needs: cdo (sudo apt install cdo), data/raw/era5land_sm_rootzone_germany_1950_2024.nc (script 16)
# Output: data/processed/cdo/*.nc and data/processed/cdo_sm_anomaly_germany_monthly.txt
set -euo pipefail

IN=data/raw/era5land_sm_rootzone_germany_1950_2024.nc
OUT=data/processed/cdo
mkdir -p "$OUT"

echo "CDO version:"; cdo --version 2>&1 | head -1
echo; echo "Input file (first lines):"; cdo sinfon "$IN" | head -12 || true   # head cuts the listing short; ignore the broken pipe

# 1. German mean (CDO weights each 0.1-degree cell by its area)
cdo -O fldmean "$IN" "$OUT/sm_germany_fldmean.nc"

# 2. Climatology 1991-2020, one value per calendar month
cdo -O ymonmean -selyear,1991/2020 "$OUT/sm_germany_fldmean.nc" "$OUT/sm_germany_clim_1991_2020.nc"

# 3. Anomalies of the German mean
cdo -O ymonsub "$OUT/sm_germany_fldmean.nc" "$OUT/sm_germany_clim_1991_2020.nc" "$OUT/sm_germany_anom.nc"

# 4. Grid: anomalies per cell, then the mean anomaly 2018-2020 (map)
cdo -O ymonmean -selyear,1991/2020 "$IN" "$OUT/sm_grid_clim_1991_2020.nc"
cdo -O ymonsub "$IN" "$OUT/sm_grid_clim_1991_2020.nc" "$OUT/sm_grid_anom.nc"
cdo -O timmean -selyear,2018/2020 "$OUT/sm_grid_anom.nc" "$OUT/sm_grid_anom_mean_2018_2020.nc"

# 5. Text table for the comparison in script 17
cdo -s outputtab,date,value "$OUT/sm_germany_anom.nc" > data/processed/cdo_sm_anomaly_germany_monthly.txt

echo; echo "Lowest German-mean anomaly in 2018-2020 (m3/m3; the month is listed by script 17):"
cdo -s outputtab,value -timmin -selyear,2018/2020 "$OUT/sm_germany_anom.nc"
echo; echo "Mean anomaly 2018-2020 over Germany (m3/m3):"
cdo -s outputtab,value -fldmean "$OUT/sm_grid_anom_mean_2018_2020.nc"
echo; echo "Done. Files in $OUT and data/processed/cdo_sm_anomaly_germany_monthly.txt"
