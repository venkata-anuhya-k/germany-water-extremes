"""
03 - Where was the 2018-2020 drought? Maps of drought months per grid cell (Figure A1).

What it does
1. Reads the ERA5-Land root-zone soil moisture grid (0.1 deg, about 11 km; one band per month,
   Feb 1950 - Dec 2024) exported from Earth Engine.
2. For every grid cell, ranks each month against the same calendar month in all years
   (percentile, exactly as script 01 does for the German mean).
3. Flags drought months per cell: below the 20th percentile.
4. Counts drought months per cell in 2018, 2019 and 2020, and in all three years together.
5. Saves the counts as GeoTIFFs and draws Figure A1 (four maps).

Run from the project folder:  python scripts/03_drought_maps.py
"""
from pathlib import Path
import numpy as np
import pandas as pd
import rasterio
import matplotlib.pyplot as plt
import figstyle as fs

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw" / "era5land_sm_rootzone_germany_grid_1950_2024.tif"
OUT_DIR = ROOT / "data" / "processed"
OUT_FIG = ROOT / "figures" / "A1_drought_months_map_2018_2020.png"
DROUGHT_PCT = 20
YEARS = [2018, 2019, 2020]
CITIES = {"Berlin": (13.40, 52.52), "Hamburg": (10.00, 53.55), "Munich": (11.58, 48.14),
          "Cologne": (6.96, 50.94), "Frankfurt": (8.68, 50.11), "Leipzig": (12.37, 51.34)}

# 1. Read the grid stack: shape (months, rows, cols)
with rasterio.open(RAW) as src:
    sm = src.read().astype("float32")
    profile = src.profile
    b = src.bounds
    names = src.descriptions                    # e.g. '201807_sm_rootzone'
dates = pd.to_datetime([n[:6] for n in names], format="%Y%m")
inside = ~np.isnan(sm[0])                       # cells inside Germany
print(f"Grid: {sm.shape[0]} months, {sm.shape[1]} x {sm.shape[2]} cells, {inside.sum()} cells in Germany")

# 2-3. Percentile per cell within each calendar month, then drought flag
pct = np.full(sm.shape, np.nan, dtype="float32")
for m in range(1, 13):
    idx = np.where(dates.month == m)[0]
    block = sm[idx]                                          # all Julys, say
    ranks = block.argsort(axis=0).argsort(axis=0) + 1        # 1 = driest year in that cell
    pct[idx] = ranks / len(idx) * 100
drought = (pct < DROUGHT_PCT) & inside

# 4. Drought months per cell
counts = {y: drought[dates.year == y].sum(axis=0).astype("float32") for y in YEARS}
total = sum(counts.values())
for c in list(counts.values()) + [total]:
    c[~inside] = np.nan

share_half = (total[inside] >= 18).mean() * 100   # share of German cells in drought >= half of the 36 months
print(f"Drought months 2018-2020 per cell: median {np.nanmedian(total):.0f}, max {np.nanmax(total):.0f} of 36")
print(f"Share of Germany in drought for at least 18 of 36 months: {share_half:.0f}%")
for y in YEARS:
    print(f"  {y}: median {np.nanmedian(counts[y]):.0f} of 12 months")
r, c = np.unravel_index(np.nanargmax(total), total.shape)
lon = b.left + (c + 0.5) * (b.right - b.left) / total.shape[1]
lat = b.top - (r + 0.5) * (b.top - b.bottom) / total.shape[0]
print(f"Most drought months: {np.nanmax(total):.0f} of 36 at about {lat:.1f} N, {lon:.1f} E")

# 5a. Save the count grids (for later use in QGIS or other scripts)
profile.update(count=1, dtype="float32", nodata=np.nan)
for name, grid in [(f"drought_months_{y}", counts[y]) for y in YEARS] + [("drought_months_2018_2020", total)]:
    with rasterio.open(OUT_DIR / f"{name}.tif", "w", **profile) as dst:
        dst.write(grid, 1)

# 5b. Figure A1
fs.apply()
extent = [b.left, b.right, b.bottom, b.top]
aspect = 1 / np.cos(np.deg2rad(51))          # keeps Germany's shape right at 51 deg N
fig, axes = plt.subplots(2, 2, figsize=(7.2, 8.0))
panels = [(counts[2018], "2018", 12), (counts[2019], "2019", 12),
          (counts[2020], "2020", 12), (total, "2018–2020 together", 36)]
for ax, (grid, label, vmax), letter in zip(axes.flat, panels, "abcd"):
    cmap = plt.get_cmap("YlOrBr", vmax if vmax == 12 else 12)
    im = ax.imshow(grid, extent=extent, origin="upper", cmap=cmap, vmin=0, vmax=vmax,
                   aspect=aspect, interpolation="nearest")
    for city, (x, y) in CITIES.items():
        ax.plot(x, y, "o", ms=2.5, color="black")
        ax.text(x + 0.12, y + 0.08, city, fontsize=6.5)
    ax.set_title(f"({letter}) {label}", loc="left", fontsize=9)
    ax.set_xticks([]); ax.set_yticks([]); ax.grid(False)
    for s in ax.spines.values():
        s.set_visible(False)
    cb = fig.colorbar(im, ax=ax, shrink=0.75, pad=0.02)
    cb.set_label(f"Drought months (of {vmax})", fontsize=8)
fig.suptitle(f"In {share_half:.0f}% of Germany the root zone was in drought for at least half of 2018–2020",
             x=0.02, ha="left", fontweight="bold", fontsize=10)
fig.text(0.02, 0.0, "Data: ERA5-Land monthly root-zone soil moisture (0–100 cm), 0.1° grid. Drought month: below the 20th "
         "percentile for that\ncalendar month in that grid cell (1950–2024).", fontsize=7, color=fs.GREY, va="top")
fig.tight_layout(rect=(0, 0.01, 1, 0.97))
OUT_FIG.parent.mkdir(parents=True, exist_ok=True)
fig.savefig(OUT_FIG)
print(f"Saved {OUT_FIG}")
