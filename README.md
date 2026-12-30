# Germany's water extremes: multi-year drought from ERA5-Land, GRACE and CMIP6

[![DOI](https://zenodo.org/badge/github/1500401750.svg)](https://doi.org/10.5281/zenodo.25321770)

An exploratory analysis of soil-moisture drought in Germany built on open data: ERA5-Land
reanalysis and GRACE/GRACE-FO satellite gravimetry (via Google Earth Engine) for 1950–2024, and
CMIP6 climate-model simulations (via the public Pangeo archive) for 1950–2100. Module D tests how
well simple machine-learning models of soil moisture transfer to a new period and a new region.

**Status:**
- **Module A — observed drought, 1950–2024 (ERA5-Land, GRACE):** complete (v0.1.0; driver maps A6 added in v0.4.0).
- **Module B — climate models and flash floods:** complete. B1: drought in CMIP6 climate models (evaluation, large-ensemble rarity, drivers). B2: soil moisture and rain before the Braunsbach and Simbach (2016) and Ahr (2021) flash floods, including 10-minute rain against KOSTRA-DWD-2020 return levels (v0.3.0). B3: the anomaly step repeated with CDO as a cross-check (v0.3.0).
- **Module C — GNSS ground motion as a water-storage signal:** planned.
- **Module D — prediction under a changing climate (machine learning):** complete (v0.4.0). Linear regression vs random forest, tested with random, temporal, spatial and space-time splits.

The results reproduce and extend known findings (see *Related work*); they are not new published science.

This is a preliminary, independent analysis, not peer-reviewed. Methods are deliberately simple
and every limitation is stated next to the result it affects.

## Reports

- [Kavalakuntla_Drought_FlashFloods_Report_2026.pdf](Kavalakuntla_Drought_FlashFloods_Report_2026.pdf): the 2018–2020 drought and soil moisture before recent flash floods (Modules A and B).
- [Kavalakuntla_Drought_ML_Validation_Report_2027.pdf](Kavalakuntla_Drought_ML_Validation_Report_2027.pdf): how well machine learning predicts soil-moisture drought under random, temporal and spatial cross-validation (Module D).

## Module A — key results

| | Result | Figure |
|---|---|---|
| 1 | Germany's root zone (0–100 cm) was in drought for 24 of the 36 months of 2018–2020; Nov 2018 is the driest month relative to normal since 1950. | A2 |
| 2 | Mar 2018 – Apr 2019 is the most severe of 32 drought events since 1950, ahead of 2003–04. With one-month pooling, 2018–2020 splits into three events. | A3 |
| 3 | The drought moved: nationwide in 2018, eastern Germany in 2019, western Germany in 2020. Only the east was dry in all three years; 73% of the country was in drought for at least 18 of 36 months. | A1 |
| 4 | GRACE total water storage agrees with ERA5-Land (r = 0.49). The root zone recovered in 2021, but water below 1 m stayed about 6 cm short through 2023 and returned to about normal in early 2024. | A4 |
| 5 | Every major drought had a similar rain deficit, but the share of the deficit explained by extra evaporation rose from 17% on average before 2000 to 55% in 2018–19 and about 70% in 2020 and 2022. | A5 |
| 6 | The same split fitted in every grid cell reproduces the national result (54% from evaporation for 2018–19). In 2018–2020 extra evaporation outweighed missing rain in every well-fitted cell (median 67%). Missing rain mattered most in the east (evaporation share about 58%); in the south rain was close to normal and evaporation dominated (about 80% in Franconia, 85–90% in south-eastern Bavaria and the Palatinate). The fit is weak in the Alpine foreland (R² < 0.5, 7% of cells). | A6 |

### A1 — Where the 2018–2020 drought was
![Drought months per grid cell, 2018–2020](figures/A1_drought_months_map_2018_2020.png)

### A2 — German-mean soil moisture, rain and temperature, 2015–2022
![Soil moisture, precipitation and temperature anomalies](figures/A2_germany_soil_moisture_2015_2022.png)

### A3 — Drought event catalogue, 1950–2024
![Drought events by severity](figures/A3_drought_catalogue_1950_2024.png)

### A4 — GRACE total water storage vs ERA5-Land root-zone water
![GRACE vs ERA5-Land](figures/A4_grace_vs_era5_2002_2024.png)

### A5 — Missing rain vs extra evaporation
![Drought drivers](figures/A5_drought_drivers.png)

### A6 — Missing rain vs extra evaporation per grid cell, 2018–2020
![Rain part, evaporation part, evaporation share and model fit per grid cell](figures/A6_drought_driver_maps_2018_2020.png)

## Module B — key results

| | Result | Figure |
|---|---|---|
| 7 | Six CMIP6 models reproduce the seasonal cycle of German soil moisture, but their driest month is September (ERA5-Land: August) and they keep anomalies longer (lag-1 autocorrelation 0.80–0.93 vs 0.70). | B1 |
| 8 | ERA5-Land's longest drought (15 months, 1950–2014) lies inside the spread of 29 CanESM5 runs of the same climate (10–37 months): the observed record is one draw of natural variability. | B1 |
| 9 | In the 29-member CanESM5 ensemble, a drought at least as severe as 2018–19 occurs about once in 166 years in 1951–1990 and once in 64 years in 1995–2034 (5–95% range 46–105). | B2 |
| 10 | By 2061–2100 (SSP3-7.0, thresholds fixed at 1950–2014) four of six models spend 60–80% of months in drought; CanESM5 39%; IPSL-CM6A-LR barely changes. | B2 |
| 11 | Warming dries the soil in every model by a similar amount; whether winters still refill the soil decides the outcome. Across the six models, more extra winter rain goes with fewer winters that fail to refill (r = −0.84). | B3 |
| 12 | Before the 2021 Ahr flood the root-zone soil was the wettest of 34 years (1991–2024) for mid-July, after the wettest 30 days in the record; before Simbach 2016 it was wetter than 85% of years, before Braunsbach 2016 than 64%. | B4 |
| 13 | ERA5-Land caught only about half of the highest gauge's rain in the two local 2016 thunderstorms (58 vs 106 mm, 47 vs 112 mm) but matched the large-scale Ahr rain (102 mm vs 96 mm gauge median). | B4 |
| 14 | In a simple curve-number storyline the same event rain gives 3–4 times more runoff on wet than on dry soil; the classic 5-day rain rule would have rated all three soils drier than the soil-moisture record shows. | B5 |
| 15 | Braunsbach 2016 was a short convective burst: two 10-minute gauges exceeded the KOSTRA-DWD-2020 100-year level for 1 hour (47.6 and 47.2 mm) and two for 3 hours (73.5 and 71.7 mm), on soil only moderately wet (64th percentile). | B6 |
| 16 | Simbach 2016 and the Ahr 2021 were long rains: only 1- to 13-year levels for 1 hour, but above the 100-year level over 24 hours (Simbach/Inn 140.7 mm; Ahr 101–120 mm at three gauges), on wet (85th percentile) and record-wet soil. | B6 |
| 17 | The 10-minute gauges fill gaps in the daily record: Simbach/Inn and Rodder have no daily value for the flood day, so the highest daily gauge values in B4 and B5 are lower bounds. Two Ahr 10-minute records stop during the flood and are left out. | B6 |
| 18 | Cross-check: German-mean soil-moisture anomalies computed with CDO (Linux, WSL) agree with the Python workflow (r = 0.9999 over 899 months; largest difference 0.07 standard deviations; both give Nov 2018 as the driest month). | – |

### B1 — Model evaluation against ERA5-Land, 1950–2014
![Seasonal cycle, persistence and longest droughts in CMIP6 vs ERA5-Land](figures/B1_model_evaluation.png)

### B2 — How rare is a 2018–20-like drought?
![Return period and drought frequency in past, present and future](figures/B2_ensemble_rarity.png)

### B3 — Winter refill and drivers
![Failed winter refill, winter rain vs refill, rain vs warming](figures/B3_model_drivers.png)

### B4 — Soil moisture before the flash floods, and event rain grid vs gauges
![Soil moisture before Braunsbach, Simbach and Ahr floods; event rain ERA5-Land vs DWD gauges](figures/B4_flood_antecedent_conditions.png)

### B5 — Same rain, different soil: runoff storyline
![Curve-number runoff for dry, normal and wet soil](figures/B5_runoff_storyline.png)

### B6 — How intense was the rain? 10-minute gauges against KOSTRA-DWD-2020
![Largest rain totals from 10 minutes to 24 hours against KOSTRA 1-, 10- and 100-year levels; cumulative rain over two days](figures/B6_subhourly_rain.png)

## Module D — key results

**Question:** a model learns how rain, evaporation and temperature drive root-zone soil moisture in 1951–1999. Does it still work in 2000–2024, which is warmer and includes the 2018–2020 drought, and in regions it has not seen?

| | Result | Figure |
|---|---|---|
| 19 | German mean: with a random 10-fold split the random forest looks slightly better than linear regression (RMSE 0.0102 vs 0.0108 m³/m³). Trained on 1951–1999 and tested on 2000–2024 it is worse (0.0130 vs 0.0113), and in 2018–2020 its error almost doubles (0.0191 vs 0.0123). | D1 |
| 20 | The random forest cannot predict beyond its training range: its driest prediction for 2000–2024 is −0.067 m³/m³, against an observed −0.104 and a driest training month of −0.099. The linear model follows the drought. | D2 |
| 21 | The inputs that matter are the same in 1951–1999 and 2000–2024 (3-month rain, then 3- and 6-month evaporation). In the linear model 6-month evaporation gains some weight. The relationship shifted modestly; it did not break. | D3 |
| 22 | Grid cells (525 cells, 6 spatial blocks): the random forest is better than linear regression on single cells, but a random split hides much of its skill loss. From the random split to a new region in a new period its error grows by 31%, the linear model's by 7%, and its lead shrinks from 27% to 11%. A new period hurts more than a new region. | D4 |
| 23 | Maps for 2018–2020: both models predict the drought too wet, the random forest more so (median bias +0.0088 vs +0.0037 m³/m³). Its wet bias is strongest in the east, where up to 9 of 36 months were drier than anything in 1951–1999; in cells with 3 or more such months its bias is +0.0125 (others +0.0073), while the linear model stays near +0.004. The link is partial (r = 0.18 across cells). | D5 |

### D1 — Random split vs time split, German mean
![RMSE and R² for random split, time split 2000–2024 and 2018–2020](figures/D1_ml_skill_random_vs_time_split.png)

### D2 — Predictions for 2000–2024 from models trained on 1951–1999
![Observed and predicted soil-moisture anomaly 2000–2024](figures/D2_ml_predicted_vs_observed_2000_2024.png)

### D3 — Which inputs matter in each period
![Permutation importance for models trained on 1951–1999 and 2000–2024](figures/D3_ml_importance_by_period.png)

### D4 — Grid cells: new region, new period, or both
![RMSE for random split, spatial blocks, time split and space-time split; map of the six blocks](figures/D4_ml_skill_grid_space_time.png)

### D5 — Where the models fail in 2018–2020
![Observed soil moisture, bias of both models and months beyond the training range, per grid cell](figures/D5_ml_error_maps_2018_2020.png)

## Data

| Dataset | Use | Access |
|---|---|---|
| ERA5-Land monthly aggregates (Copernicus/ECMWF), 1950–2024 | Root-zone soil moisture (layers 1–3, thickness-weighted), precipitation, 2 m temperature, potential evaporation | Google Earth Engine `ECMWF/ERA5_LAND/MONTHLY_AGGR` |
| GRACE/GRACE-FO JPL mascons (CRI filtered), 2002–2024 | Total water storage | Google Earth Engine `NASA/GRACE/MASS_GRIDS_V04/MASCON_CRI` |
| Germany boundary | Area means and clipping | Google Earth Engine `USDOS/LSIB_SIMPLE/2017` |
| CMIP6 monthly `mrso`, `pr`, `evspsbl`, `tas` (historical + SSP3-7.0), 6 models, 44 runs | Model soil moisture, rain, evaporation and temperature | Pangeo CMIP6 archive on Google Cloud (public, anonymous) |
| ERA5-Land monthly precipitation and potential evaporation grids, 1950–2024 | Driver maps (A6) and the grid tests of Module D | Google Earth Engine `ECMWF/ERA5_LAND/MONTHLY_AGGR` |
| ERA5-Land daily aggregates, 1991–2024 | Soil moisture and rain around the three flash floods | Google Earth Engine `ECMWF/ERA5_LAND/DAILY_AGGR` |
| DWD daily precipitation, 37 rain gauges | Event rain at gauges | DWD Climate Data Center open data, `climate/daily/more_precip/historical` |
| DWD 10-minute precipitation, 24 gauges | Rain intensity from 10 minutes to 24 hours | DWD Climate Data Center open data, `climate/10_minutes/precipitation/historical` |
| KOSTRA-DWD-2020 (5 × 5 km) | Heavy-rain return levels, 1–100 years, 10 min to 24 h | DWD Climate Data Center open data, `grids_germany/return_periods/precipitation/KOSTRA/KOSTRA_DWD_2020/tab` |

`scripts/00_gee_export_monthly.js` exports the ERA5-Land and GRACE inputs from the Earth Engine
Code Editor to `data/raw/`; `scripts/00_gee_export_grid_drivers.js` adds the precipitation and
potential-evaporation grids on the same 0.1° grid as soil moisture. `scripts/07_get_cmip6.py` reads the CMIP6 data (Germany box,
47–55.5° N, 5.5–15.5° E, land cells only) and saves one small table per run to `data/raw/cmip6/`.
All inputs are included, so the analysis runs without Earth Engine or cloud access.

CMIP6 models used: CanESM5 (29 runs, the large ensemble), EC-Earth3, IPSL-CM6A-LR,
MPI-ESM1-2-LR, MRI-ESM2-0, UKESM1-0-LL (3 runs each).

## Methods (short)

**Module A**


- **Anomalies:** value minus the 1991–2020 mean of the same calendar month.
- **Drought month:** root-zone soil moisture below the 20th percentile for that calendar month (1950–2024), for the German mean and for every 0.1° grid cell.
- **Events:** runs of drought months; gaps of one month bridged; minimum length two months; severity = sum of negative anomalies.
- **GRACE comparison:** both series in cm of water, seasonal cycle removed over common months; "below 1 m" = GRACE anomaly minus root-zone anomaly. Missing GRACE months are not filled.
- **Drivers:** linear regression of the soil-moisture anomaly on 4-month sums of precipitation and potential-evaporation anomalies (window chosen by best R², 0.76), split into a rain part and an evaporation part.
- **Driver maps (A6):** the same regression fitted in each of the 4,742 grid cells with the same 4-month window; parts summed over Jan 2018 – Dec 2020; the evaporation share is shown only where the cell fit has R² ≥ 0.5. One cell without soil-moisture variation (probably a lake) is left out.

**Module B**

- **Comparable units:** models give total-column soil water (kg/m²), ERA5-Land the top 1 m (m³/m³). Every dataset is converted to monthly z-scores against its own 1950–2014 climate.
- **Drought rules:** as in Module A, with thresholds from 1950–2014 (the period shared by models and ERA5-Land). With these thresholds the ERA5-Land benchmark event is Mar 2018 – Sep 2019 (19 months).
- **Rarity:** events at least as severe as the benchmark are counted in 40-year windows (1951–1990, 1995–2034, 2061–2100); return period = simulated years ÷ events; 5–95% range from bootstrapping the runs.
- **Failed winter refill:** March soil moisture below the 1950–2014 March 20th percentile.
- **Drivers (B1):** soil-moisture z regressed on k-month rain sums and temperature means (k = 1–12, best R², 0.61–0.73), fitted on 1950–2014; temperature stands in for evaporative demand because the models do not provide potential evaporation.
- **Before the floods (B2):** ERA5-Land daily root-zone soil moisture (7/21/72 cm weights) averaged over 15 km around Braunsbach and Simbach and a box over the Ahr; percentiles against the same dates in all other years 1991–2024. Event rain compared as 3-day totals (DWD and ERA5-Land days differ).
- **Runoff storyline (B2):** SCS curve number, illustrative CN = 75 (dry 57, wet 88), rain = highest gauge; soil state from ERA5-Land soil-moisture terciles.
- **Rain intensity (B2):** DWD 10-minute gauges (same areas as the daily gauges), day before to day after each flood; a gauge is used if it has at least 95% of the 432 values. Largest moving totals for 10 min, 1, 3, 6, 12 and 24 h; return period interpolated on a log scale between the KOSTRA-DWD-2020 levels of the nearest 5-km cell; above the 100-year level reported as ">100", not extrapolated. Times in UTC.
- **CDO cross-check (B3):** the ERA5-Land grid written to NetCDF (script 16) and processed with CDO 2.0.4 in Ubuntu (WSL): `fldmean`, `ymonmean` over 1991–2020, `ymonsub`; compared with script 01 (script 17).

**Module D**

- **Target and inputs:** root-zone soil-moisture anomaly; rain and potential-evaporation anomalies summed over 1, 3, 6 and 12 months, temperature anomaly (1 and 3 months, German mean only) and month as sine/cosine. Anomalies use a 1950–1999 climatology (the training years only), so the test period gives the model no information through the climatology. Last month's soil moisture is left out of the main model and used only in one comparison run.
- **Models:** linear regression (standardised inputs) and random forest (scikit-learn; 500 trees for the German mean, 100 trees with at most 20,000 rows per tree on the grid).
- **Tests:** random 10-fold split; time split (train 1951–1999, test 2000–2024); rolling forward by decade. Grid (every 3rd cell, 525 cells): random 5-fold, 6 spatial blocks, time split, and new block + new period.
- **Interpretation:** permutation importance (20 repeats) for models trained separately on 1951–1999 and 2000–2024; maps of the 2018–2020 bias for all 4,742 cells and of the months drier than anything in a cell's training period.

## How to run

```
conda env create -f environment.yml
conda activate drought
python scripts/01_soil_moisture_anomalies.py
python scripts/02_drought_catalogue.py
python scripts/03_drought_maps.py
python scripts/04_grace_vs_era5.py
python scripts/05_drought_drivers.py
python scripts/24_drought_driver_maps.py      # A6; needs the grids from 00_gee_export_grid_drivers.js (included)

# Module B (06 and 07 need internet; their outputs are included)
python scripts/06_cmip6_check.py
python scripts/07_get_cmip6.py
python scripts/08_model_evaluation.py
python scripts/09_ensemble_rarity.py
python scripts/10_model_drivers.py

# Module B2 (00_gee_export_floods.js runs in the Earth Engine Code Editor; 11 needs internet; outputs included)
python scripts/11_get_dwd_rain.py
python scripts/12_flood_antecedent.py
python scripts/13_runoff_storyline.py

# Module B2, rain intensity (18 and 19 need internet; outputs included)
python scripts/18_get_dwd_10min_rain.py
python scripts/19_get_kostra.py
python scripts/20_subhourly_rain.py

# Module B3, CDO cross-check (the .sh step runs in Linux or WSL with CDO installed)
python scripts/16_tif_to_netcdf.py
bash scripts/16_cdo_anomalies.sh
python scripts/17_compare_cdo_python.py

# Module D (machine learning; 23 takes about 3 minutes)
python scripts/21_ml_features.py
python scripts/22_ml_validation.py
python scripts/23_ml_spatial_and_drivers.py
python scripts/25_ml_error_maps.py
```

Run from the repository folder, in this order. Each analysis script prints its key numbers and
writes one figure to `figures/` and its tables to `data/processed/`. `drought_tools.py` holds the
shared drought rules for Module B.

## Repository structure

```
data/raw/          Earth Engine exports (inputs)
data/processed/    tables and GeoTIFFs written by the scripts
data/raw/cmip6/    one table per CMIP6 run (Germany land mean)
figures/           A0, A00, A1–A6, B1–B6, D1–D5
scripts/           00 Earth Engine exports, 01–05 and 24 Module A, 06–10 Module B1, 11–13 and 18–20 Module B2,
                   16–17 Module B3 (CDO), 21–23 and 25 Module D, 14–15 report figures,
                   drought_tools.py (shared drought rules), figstyle.py (shared figure style)
environment.yml    conda environment
```

## Limitations

- ERA5-Land is a reanalysis: its soil moisture is modelled, not measured, and it has no groundwater.
- German means smooth out regional droughts; the grid is 0.1° (about 11 km).
- Event results depend on three choices (20th percentile, one-month pooling, two-month minimum); only the pooling rule has been tested so far (2018–19 stays first with two-month pooling).
- GRACE resolution is roughly 300 km; the "below 1 m" series carries the errors of both datasets. Long-term GRACE trends depend on processing, so the 2018–2024 pattern is discussed, not the trend since 2002.
- The driver split is statistical: rain and evaporation anomalies are correlated (r = −0.38 for the 4-month sums; −0.34 month by month), the model underestimates the 2018 peak, and ERA5-Land potential evaporation is too high in absolute terms (only anomalies are used).
- Module B compares total-column model soil water with the top 1 m in ERA5-Land; part of the models' higher persistence may come from this difference.
- Model grids are coarse (Germany is a handful of cells); five of the six models have only three runs, so their return periods are very uncertain.
- CanESM5 warms more than most CMIP6 models (+4.2 °C over Germany from 1995–2034 to 2061–2100 in these runs).
- With strong drying, events merge, so counting events can understate change; months in drought is the more robust measure. The cross-model link between winter rain and refill rests on six models.
- A6 splits the drought statistically, cell by cell; it cannot be checked against independent soil-moisture observations, and the evaporation share is best read as relative.
- Module D: one country-mean series of 888 strongly autocorrelated months, so the German-mean scores are uncertain. ERA5-Land soil moisture is itself model output driven by the same rain and temperature. Two simple models without tuning. The grid test uses a 0.3° sample and 6 blocks; neighbouring blocks share weather along their borders, so the spatial test is milder than one on a distant region. There is no temperature grid, so on the grid PET carries the temperature signal.
- B2 regions are simple circles and a box, not exact catchments; ERA5-Land only roughly resolves the small 2016 catchments. Gauges can miss a storm's core (radar would be better); at the Ahr only 8 of 12 gauges had complete data, so the highest value is a lower bound. The curve number is illustrative, not calibrated: B5 is a storyline, not a runoff model of the real floods. In B6 the nearest 10-minute gauge to Braunsbach is 9 km away and no gauge measured the storm core over the town; KOSTRA levels are for the 5-km cell around each gauge.

## Related work

The main Module A results are known from published studies; this project reproduces them independently with simple, open methods:

- Rakovec, O. et al. (2022): The 2018–2020 multi-year drought sets a new benchmark in Europe. *Earth's Future*, 10.
- Boergens, E. et al. (2020): Quantifying the Central European droughts in 2018 and 2019 with GRACE Follow-On. *Geophysical Research Letters*, 47, e2020GL087285.
- van der Wiel, K. et al. (2023): Large increases of multi-year droughts in north-western Europe in a warmer climate. *Climate Dynamics*, 60, 1781–1800.
- Bevacqua, E. et al. (2023): Advancing research on compound weather and climate events via large ensemble model simulations. *Nature Communications*, 14, 2145.

Module D follows the case for testing models on the prediction horizon they are meant for, rather than on randomly mixed data:

- Brenning, A. (2012): Spatial cross-validation and bootstrap for the assessment of prediction rules in remote sensing: the R package sperrorest. *IGARSS 2012*, 5372–5375.
- Roberts, D. R. et al. (2017): Cross-validation strategies for data with temporal, spatial, hierarchical, or phylogenetic structure. *Ecography*, 40, 913–929.
- Ploton, P. et al. (2020): Spatial validation reveals poor predictive performance of large-scale ecological mapping models. *Nature Communications*, 11, 4540.
- Brenning, A. (2023): Spatial machine-learning model diagnostics: a model-agnostic distance-based approach. *International Journal of Geographical Information Science*, 37, 584–606.

## Citation

Cite all versions with the concept DOI [10.5281/zenodo.25321770](https://doi.org/10.5281/zenodo.25321770), which always points to the latest release.

See `CITATION.cff`. Data: Muñoz Sabater (2019), ERA5-Land monthly averaged data, Copernicus Climate Change Service; Watkins et al. (2015) and Wiese et al. (2016), JPL GRACE mascons.

## Author

Venkata Anuhya Kavalakuntla · [ORCID 0009-0007-1109-9041](https://orcid.org/0009-0007-1109-9041) · [Portfolio](https://venkata-anuhya-k.github.io)

Licence: MIT (code). Data remain under their original licences (Copernicus licence for ERA5-Land; NASA open data for GRACE).
