"""
01 - Root-zone soil moisture anomalies and percentiles, German mean, 1950-2024.

What it does
1. Reads the ERA5-Land monthly German-mean table exported from Earth Engine.
2. Converts units: precipitation and evaporation m -> mm, temperature K -> degC.
3. Builds a monthly climatology for the WMO reference period 1991-2020.
4. Computes anomalies (value minus the climatology of that calendar month).
5. Computes percentiles per calendar month over 1950-2024 (is this July dry compared with all Julys?).
6. Flags drought months: root-zone soil moisture below the 20th percentile.
7. Saves a processed table and Figure A2 (2015-2022 overview).

Run from the project folder:  python scripts/01_soil_moisture_anomalies.py
"""
from pathlib import Path
import pandas as pd
import matplotlib.pyplot as plt
import matplotlib.dates as mdates
import figstyle as fs

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw" / "era5land_germany_monthly_1950_2024.csv"
OUT_TABLE = ROOT / "data" / "processed" / "sm_germany_monthly.csv"
OUT_FIG = ROOT / "figures" / "A2_germany_soil_moisture_2015_2022.png"
REF = (1991, 2020)
DROUGHT_PCT = 20

# 1. Read
df = pd.read_csv(RAW)
df["date"] = pd.to_datetime(df["date"], format="%Y-%m")
df = df.set_index("date").sort_index()

# 2. Units
df["precip_mm"] = df["total_precipitation_sum"] * 1000          # monthly sum, m -> mm
df["t2m_c"] = df["temperature_2m"] - 273.15                       # K -> degC
df["pet_mm"] = -df["potential_evaporation_sum"] * 1000            # ERA5 sign: negative = upward flux
df["sm"] = df["sm_rootzone"]                                      # m3/m3, 0-100 cm

df["month"] = df.index.month
ref = df[(df.index.year >= REF[0]) & (df.index.year <= REF[1])]

# 3-4. Climatology and anomalies
for var in ["sm", "precip_mm", "t2m_c", "pet_mm"]:
    clim = ref.groupby("month")[var].mean()
    df[f"{var}_anom"] = df[var] - df["month"].map(clim)

# 5. Percentile per calendar month (0-100), across all years
df["sm_pct"] = df.groupby("month")["sm"].rank(pct=True) * 100

# 6. Drought flag
df["drought"] = df["sm_pct"] < DROUGHT_PCT

OUT_TABLE.parent.mkdir(parents=True, exist_ok=True)
df.to_csv(OUT_TABLE)

# Quick numbers for the console (used in the figure title and the report)
p = df.loc["2018-01":"2020-12"]
n_dry = int(p["drought"].sum())
driest = df["sm_anom"].idxmin()
print(f"Months 1950-2024: {len(df)}")
print(f"Drought months in 2018-2020: {n_dry} of {len(p)}")
print(f"Lowest anomaly on record: {driest:%b %Y} ({df.loc[driest, 'sm_anom']:.3f} m3/m3)")

# 7. Figure A2
fs.apply()
w = df.loc["2015-01":"2022-12"]
fig, axes = plt.subplots(3, 1, figsize=(7.2, 6.2), sharex=True,
                         gridspec_kw={"height_ratios": [2, 1, 1]})

ax = axes[0]
ax.axhline(0, color="black", lw=0.6)
ax.fill_between(w.index, w["sm_anom"], 0, where=w["sm_anom"] < 0, color=fs.ORANGE, alpha=0.6, lw=0, step="mid")
ax.fill_between(w.index, w["sm_anom"], 0, where=w["sm_anom"] >= 0, color=fs.BLUE, alpha=0.5, lw=0, step="mid")
ax.plot(w.index, w["sm_anom"], color="black", lw=0.8, drawstyle="steps-mid")
for d in w.index[w["drought"]]:
    ax.axvspan(d - pd.Timedelta(days=15), d + pd.Timedelta(days=15), color=fs.GREY, alpha=0.12, lw=0)
ax.set_ylabel("Soil moisture anomaly\n(m³/m³, 0–100 cm)")
ax.set_title(f"Root-zone soil moisture in Germany was in drought for {n_dry} of 36 months in 2018–2020", loc="left")
fs.panel_label(ax, "a")

ax = axes[1]
ax.axhline(0, color="black", lw=0.6)
ax.bar(w.index, w["precip_mm_anom"], width=25, color=[fs.BLUE if v >= 0 else fs.ORANGE for v in w["precip_mm_anom"]])
ax.set_ylabel("Precipitation\nanomaly (mm)")
fs.panel_label(ax, "b")

ax = axes[2]
ax.axhline(0, color="black", lw=0.6)
ax.bar(w.index, w["t2m_c_anom"], width=25, color=[fs.RED if v >= 0 else fs.BLUE for v in w["t2m_c_anom"]])
ax.set_ylabel("Temperature\nanomaly (°C)")
ax.xaxis.set_major_locator(mdates.YearLocator())
ax.xaxis.set_major_formatter(mdates.DateFormatter("%Y"))
fs.panel_label(ax, "c")

fig.text(0.01, -0.02, "Data: ERA5-Land monthly (Copernicus/ECMWF) via Google Earth Engine. Anomalies relative to 1991–2020.\n"
         "Grey bands: drought months (root-zone soil moisture below the 20th percentile for that calendar month, 1950–2024).",
         fontsize=7, color=fs.GREY, va="top")
OUT_FIG.parent.mkdir(parents=True, exist_ok=True)
fig.savefig(OUT_FIG)
print(f"Saved {OUT_FIG}")
