"""
04 - Does GRACE confirm the drought? Total water storage vs ERA5-Land soil moisture (Figure A4).

What it does
1. Reads GRACE/GRACE-FO total water storage (TWS) for Germany: JPL mascons, cm of water,
   one solution about every month, Apr 2002 - Sep 2024. There is a gap Jul 2017 - May 2018
   between the two missions and some missing months.
2. Puts each GRACE solution in its calendar month (two solutions in one month are averaged).
3. Converts ERA5-Land root-zone soil moisture (m3/m3 over 0-100 cm) to cm of water,
   so both are in the same unit: 1 m3/m3 over 1 m of soil = 100 cm of water.
4. Removes the seasonal cycle from both (climatology over the common months, 2002-2024),
   so we compare dry and wet years, not winter and summer.
5. Compares them: correlation, and the difference TWS minus root-zone water.
   The difference is water stored below 1 m (deep soil, groundwater, lakes, rivers):
   it shows whether the deep store recovered after 2018.
6. Saves the monthly table and draws Figure A4.

Run from the project folder:  python scripts/04_grace_vs_era5.py
Needs: data/processed/sm_germany_monthly.csv (from script 01)
"""
from pathlib import Path
import pandas as pd
import matplotlib.pyplot as plt
import figstyle as fs

ROOT = Path(__file__).resolve().parents[1]
GRACE = ROOT / "data" / "raw" / "grace_mascon_cri_germany_monthly.csv"
SM = ROOT / "data" / "processed" / "sm_germany_monthly.csv"
OUT_TABLE = ROOT / "data" / "processed" / "grace_vs_era5_germany_monthly.csv"
OUT_FIG = ROOT / "figures" / "A4_grace_vs_era5_2002_2024.png"

# 1-2. GRACE: one value per calendar month
g = pd.read_csv(GRACE, parse_dates=["date"])
g["month_start"] = g["date"].dt.to_period("M").dt.to_timestamp()
tws = g.groupby("month_start")["lwe_thickness"].mean().rename("tws_cm")
print(f"GRACE: {len(g)} solutions -> {len(tws)} months, {tws.index.min():%b %Y} - {tws.index.max():%b %Y}")

# 3. ERA5-Land root-zone water in cm (0-100 cm layer)
sm = pd.read_csv(SM, parse_dates=["date"]).set_index("date")
rz = (sm["sm"] * 100).rename("rootzone_cm")

# Full monthly timeline 2002-04 to 2024-09; GRACE gaps stay empty (no interpolation)
months = pd.date_range("2002-04-01", "2024-09-01", freq="MS")
df = pd.DataFrame(index=months)
df["tws_cm"] = tws
df["rootzone_cm"] = rz
both = df.dropna()
print(f"Months with both: {len(both)} of {len(df)}")

# 4. Remove the seasonal cycle, using only months where both exist
for col in ["tws_cm", "rootzone_cm"]:
    clim = both.groupby(both.index.month)[col].mean()
    df[f"{col}_anom"] = df[col] - df.index.month.map(clim).to_numpy()

# 5. Comparison
ok = df.dropna(subset=["tws_cm_anom", "rootzone_cm_anom"])
r = ok["tws_cm_anom"].corr(ok["rootzone_cm_anom"])
df["deep_cm_anom"] = df["tws_cm_anom"] - df["rootzone_cm_anom"]
low = df["tws_cm_anom"].idxmin()
pre = df.loc["2010":"2017", "tws_cm_anom"].mean()
post = df.loc["2021":"2024", "tws_cm_anom"].mean()
deep_pre = df.loc["2010":"2017", "deep_cm_anom"].mean()
deep_post = df.loc["2021":"2024", "deep_cm_anom"].mean()
print(f"Correlation of deseasonalised TWS and root-zone water: r = {r:.2f}")
print(f"Lowest TWS anomaly: {low:%b %Y} ({df.loc[low, 'tws_cm_anom']:.1f} cm)")
print(f"Mean TWS anomaly 2010-2017: {pre:+.1f} cm; 2021-2024: {post:+.1f} cm")
print(f"Mean deep-storage anomaly (TWS minus root zone) 2010-2017: {deep_pre:+.1f} cm; 2021-2024: {deep_post:+.1f} cm")
yearly = df[["tws_cm_anom", "rootzone_cm_anom", "deep_cm_anom"]].groupby(df.index.year).mean().round(1)
print("Yearly means 2017-2024 (cm): TWS | root zone | below 1 m")
for y, row in yearly.loc[2017:2024].iterrows():
    print(f"  {y}: {row.tws_cm_anom:+5.1f} | {row.rootzone_cm_anom:+5.1f} | {row.deep_cm_anom:+5.1f}")

OUT_TABLE.parent.mkdir(parents=True, exist_ok=True)
df.to_csv(OUT_TABLE, index_label="date")

# 6. Figure A4
fs.apply()
fig, axes = plt.subplots(2, 1, figsize=(7.2, 5.4), sharex=True, gridspec_kw={"height_ratios": [3, 2]})
gap = (pd.Timestamp("2017-07-01"), pd.Timestamp("2018-05-31"))

ax = axes[0]
ax.axhline(0, color="black", lw=0.6)
ax.axvspan(*gap, color=fs.GREY, alpha=0.15, lw=0)
ax.plot(df.index, df["tws_cm_anom"], color=fs.BLUE, lw=1.2, label="GRACE total water storage")
ax.plot(df.index, df["rootzone_cm_anom"], color=fs.ORANGE, lw=1.2, label="ERA5-Land root-zone water (0–100 cm)")
ax.set_ylabel("Anomaly (cm of water)")
ax.legend(loc="lower left")
ax.set_title("Soil water recovered in 2021, but water below 1 m stayed low until 2024", loc="left")
ax.text(0.99, 0.95, f"r = {r:.2f} (deseasonalised, {len(ok)} months)", transform=ax.transAxes,
        ha="right", va="top", fontsize=8)
fs.panel_label(ax, "a")

ax = axes[1]
ax.axhline(0, color="black", lw=0.6)
ax.axvspan(*gap, color=fs.GREY, alpha=0.15, lw=0)
d = df["deep_cm_anom"]
ax.fill_between(df.index, d, 0, where=d < 0, color=fs.ORANGE, alpha=0.6, lw=0)
ax.fill_between(df.index, d, 0, where=d >= 0, color=fs.BLUE, alpha=0.5, lw=0)
ax.plot(df.index, d, color="black", lw=0.7)
ax.set_ylabel("Below 1 m\n(TWS − root zone, cm)")
fs.panel_label(ax, "b")

fig.text(0.01, -0.02, "Data: GRACE/GRACE-FO JPL mascons (CRI) and ERA5-Land monthly, German means, via Google Earth Engine. "
         "Seasonal cycle removed\n(common months 2002–2024). Grey: gap between GRACE and GRACE-FO (Jul 2017 – May 2018); "
         "missing months are left empty.", fontsize=7, color=fs.GREY, va="top")
OUT_FIG.parent.mkdir(parents=True, exist_ok=True)
fig.savefig(OUT_FIG)
print(f"Saved {OUT_FIG}")
