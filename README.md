# Germany's water extremes: multi-year drought from ERA5-Land and GRACE

An exploratory analysis of soil-moisture drought in Germany, 1950–2024, built on open data
(ERA5-Land reanalysis and GRACE/GRACE-FO satellite gravimetry, both via Google Earth Engine).

**Status: v0.1 — Module A (drought) complete.** Planned next: Module B (soil moisture before the
2016 and 2021 floods) and Module C (GNSS ground motion as a water-storage signal).

This is a preliminary, independent analysis, not peer-reviewed. Methods are deliberately simple
and every limitation is stated next to the result it affects.

## Key results

| | Result | Figure |
|---|---|---|
| 1 | Germany's root zone (0–100 cm) was in drought for 24 of the 36 months of 2018–2020; Nov 2018 is the driest month relative to normal since 1950. | A2 |
| 2 | Mar 2018 – Apr 2019 is the most severe of 32 drought events since 1950, ahead of 2003–04. With one-month pooling, 2018–2020 splits into three events. | A3 |
| 3 | The drought moved: nationwide in 2018, eastern Germany in 2019, western Germany in 2020. Only the east was dry in all three years; 73% of the country was in drought for at least 18 of 36 months. | A1 |
| 4 | GRACE total water storage agrees with ERA5-Land (r = 0.49). The root zone recovered in 2021, but water below 1 m stayed about 6 cm short until 2023. | A4 |
| 5 | Every major drought had a similar rain deficit, but the share of the deficit explained by extra evaporation rose from 17% on average before 2000 to 55% in 2018–19 and about 70% in 2020 and 2022. | A5 |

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

## Data

| Dataset | Use | Access |
|---|---|---|
| ERA5-Land monthly aggregates (Copernicus/ECMWF), 1950–2024 | Root-zone soil moisture (layers 1–3, thickness-weighted), precipitation, 2 m temperature, potential evaporation | Google Earth Engine `ECMWF/ERA5_LAND/MONTHLY_AGGR` |
| GRACE/GRACE-FO JPL mascons (CRI filtered), 2002–2024 | Total water storage | Google Earth Engine `NASA/GRACE/MASS_GRIDS_V04/MASCON_CRI` |
| Germany boundary | Area means and clipping | Google Earth Engine `USDOS/LSIB_SIMPLE/2017` |

`scripts/00_gee_export_monthly.js` exports all inputs from the Earth Engine Code Editor to
`data/raw/`. The exported files are included so the analysis runs without Earth Engine.

## Methods (short)

- **Anomalies:** value minus the 1991–2020 mean of the same calendar month.
- **Drought month:** root-zone soil moisture below the 20th percentile for that calendar month (1950–2024), for the German mean and for every 0.1° grid cell.
- **Events:** runs of drought months; gaps of one month bridged; minimum length two months; severity = sum of negative anomalies.
- **GRACE comparison:** both series in cm of water, seasonal cycle removed over common months; "below 1 m" = GRACE anomaly minus root-zone anomaly. Missing GRACE months are not filled.
- **Drivers:** linear regression of the soil-moisture anomaly on 4-month sums of precipitation and potential-evaporation anomalies (window chosen by best R², 0.76), split into a rain part and an evaporation part.

## How to run

```
conda env create -f environment.yml
conda activate drought
python scripts/01_soil_moisture_anomalies.py
python scripts/02_drought_catalogue.py
python scripts/03_drought_maps.py
python scripts/04_grace_vs_era5.py
python scripts/05_drought_drivers.py
```

Run from the repository folder, in this order (02, 04 and 05 use outputs of 01 and 02).
Each script prints its key numbers and writes one figure to `figures/` and its tables to `data/processed/`.

## Repository structure

```
data/raw/          Earth Engine exports (inputs)
data/processed/    tables and GeoTIFFs written by the scripts
figures/           A1–A5
scripts/           00 Earth Engine export, 01–05 analysis, figstyle.py (shared figure style)
environment.yml    conda environment
```

## Limitations

- ERA5-Land is a reanalysis: its soil moisture is modelled, not measured, and it has no groundwater.
- German means smooth out regional droughts; the grid is 0.1° (about 11 km).
- Event results depend on three choices (20th percentile, one-month pooling, two-month minimum); only the pooling rule has been tested so far (2018–19 stays first with two-month pooling).
- GRACE resolution is roughly 300 km; the "below 1 m" series carries the errors of both datasets. Long-term GRACE trends depend on processing, so the 2018–2024 pattern is discussed, not the trend since 2002.
- The driver split is statistical: rain and evaporation anomalies are correlated (r = −0.34), the model underestimates the 2018 peak, and ERA5-Land potential evaporation is too high in absolute terms (only anomalies are used).

## Citation

See `CITATION.cff`. Data: Muñoz Sabater (2019), ERA5-Land monthly averaged data, Copernicus Climate Change Service; Watkins et al. (2015) and Wiese et al. (2016), JPL GRACE mascons.

## Author

Venkata Anuhya Kavalakuntla · [ORCID 0009-0007-1109-9041](https://orcid.org/0009-0007-1109-9041) · [Portfolio](https://venkata-anuhya-k.github.io)

Licence: MIT (code). Data remain under their original licences (Copernicus licence for ERA5-Land; NASA open data for GRACE).
