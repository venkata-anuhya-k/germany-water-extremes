"""
14 - Study area: where the analysis looks (Figure 0 in the repository, Figure 2-1 in the report).

What it does
1. Reads the ERA5-Land drought-months grid written by script 03 and uses its land cells as the
   outline of Germany (exactly the cells averaged for the drought indicators).
2. Draws the box over which the CMIP6 models were averaged (47-55.5 N, 5.5-15.5 E).
3. Draws the three flash-flood areas used in Module B2: 15 km circles around Braunsbach and
   Simbach am Inn and the box over the Ahr valley (same values as scripts/00_gee_export_floods.js).
4. Adds the DWD rain gauges used for each flood (from data/raw/dwd_daily_rain_flood_events.csv,
   written by script 11), and prints how many gauges belong to each event.

Run from the project folder:  python scripts/14_study_area_map.py
"""
from pathlib import Path
import numpy as np
import pandas as pd
import rasterio
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
from matplotlib.patches import Patch, Rectangle
import figstyle as fs

ROOT = Path(__file__).resolve().parents[1]
GRID = ROOT / "data" / "processed" / "drought_months_2018_2020.tif"
GAUGES = ROOT / "data" / "raw" / "dwd_daily_rain_flood_events.csv"
OUT_FIG = ROOT / "figures" / "A0_study_area.png"

MODEL_BOX = (5.5, 15.5, 47.0, 55.5)                 # lon min, lon max, lat min, lat max (script 07)
CIRCLE_KM = 15                                      # flood areas (script 00_gee_export_floods.js)
GAUGE_KM = 25                                       # gauge search radius (script 11)
FLOODS = {
    "Braunsbach_2016": dict(label="Braunsbach, 29 May 2016", lon=9.790, lat=49.199, colour=fs.ORANGE),
    "Simbach_2016":    dict(label="Simbach am Inn, 1 June 2016", lon=13.023, lat=48.266, colour=fs.RED),
    "Ahr_2021":        dict(label="Ahr valley, 14 July 2021", box=(6.60, 7.20, 50.30, 50.60), colour=fs.BLUE),
}
CITIES = {"Berlin": (13.40, 52.52), "Hamburg": (10.00, 53.55), "Munich": (11.58, 48.14),
          "Cologne": (6.96, 50.94), "Frankfurt": (8.68, 50.11), "Leipzig": (12.37, 51.34)}


def circle(lon, lat, km, n=180):
    """Circle of radius km around (lon, lat) in degrees (good enough at this scale)."""
    a = np.linspace(0, 2 * np.pi, n)
    dlat = km / 111.2
    dlon = km / (111.2 * np.cos(np.deg2rad(lat)))
    return lon + dlon * np.cos(a), lat + dlat * np.sin(a)


# 1. Germany as the ERA5-Land land cells
with rasterio.open(GRID) as src:
    grid = src.read(1)
    b = src.bounds
inside = ~np.isnan(grid)
print(f"ERA5-Land grid: {inside.sum()} land cells in Germany (0.1 deg)")

# 4. Gauges: one row per station and event
g = pd.read_csv(GAUGES)
stations = g.drop_duplicates(["event", "station_id"])[["event", "station_id", "name", "lat", "lon"]]
for ev, n in stations.groupby("event").size().items():
    print(f"  {ev}: {n} gauges")
print(f"  total: {len(stations)} gauges")

# Figure: (a) Germany overview, (b)-(d) zoom on each flood area
fs.apply()
aspect = 1 / np.cos(np.deg2rad(51))                 # keeps Germany's shape right at 51 deg N
fig = plt.figure(figsize=(6.3, 6.4))
gs = fig.add_gridspec(3, 2, width_ratios=[2.1, 1], hspace=0.35, wspace=0.08)
ax = fig.add_subplot(gs[:, 0])
extent = [b.left, b.right, b.bottom, b.top]
land = np.where(inside, 1.0, np.nan)


def draw_land(a, asp):
    a.imshow(land, extent=extent, origin="upper", cmap="Greys", vmin=0, vmax=4,
             aspect=asp, interpolation="nearest")


def draw_flood(a, key, f, zoom=False):
    if "box" in f:
        bx0, bx1, by0, by1 = f["box"]
        a.add_patch(Rectangle((bx0, by0), bx1 - bx0, by1 - by0, fill=True, alpha=0.2,
                              fc=f["colour"], ec=f["colour"], lw=1.4))
    else:
        cx, cy = circle(f["lon"], f["lat"], CIRCLE_KM)
        a.fill(cx, cy, color=f["colour"], alpha=0.2, lw=0)
        a.plot(cx, cy, color=f["colour"], lw=1.4)
        if zoom:                                    # gauge search radius (script 11)
            gx, gy = circle(f["lon"], f["lat"], GAUGE_KM)
            a.plot(gx, gy, color=f["colour"], lw=0.8, ls=":")
            a.plot(f["lon"], f["lat"], "*", ms=7, color=f["colour"])
    s = stations[stations["event"] == key]
    a.plot(s["lon"], s["lat"], "^", ms=4 if zoom else 3, mfc="white", mec=f["colour"], mew=0.9, ls="none")


# (a) overview
draw_land(ax, aspect)
x0, x1, y0, y1 = MODEL_BOX
ax.add_patch(Rectangle((x0, y0), x1 - x0, y1 - y0, fill=False, ls="--", lw=1.0, ec=fs.GREY))
ax.text(x0 + 0.1, y1 - 0.12, "CMIP6 averaging box", fontsize=7, color=fs.GREY, va="top")
for key, f in FLOODS.items():
    draw_flood(ax, key, f)
for letter, (key, f) in zip("bcd", FLOODS.items()):
    lx = f["box"][1] if "box" in f else f["lon"]
    ly = f["box"][3] if "box" in f else f["lat"]
    ax.text(lx + 0.25, ly + 0.15, f"({letter})", fontsize=8, fontweight="bold", color=f["colour"])
for city, (x, y) in CITIES.items():
    ax.plot(x, y, "o", ms=2.5, color="black")
    ax.text(x - 0.12 if city == "Munich" else x + 0.12, y + 0.08, city, fontsize=7,
            ha="right" if city == "Munich" else "left")
ax.set_xlim(x0 - 0.3, x1 + 0.3)
ax.set_ylim(y0 - 0.3, y1 + 0.3)
ax.set_xlabel("Longitude (°E)")
ax.set_ylabel("Latitude (°N)")
ax.grid(alpha=0.2)
ax.set_title("(a) Germany", loc="left", fontsize=9)

# (b)-(d) zooms
for row, (letter, (key, f)) in enumerate(zip("bcd", FLOODS.items())):
    z = fig.add_subplot(gs[row, 1])
    draw_land(z, aspect)
    draw_flood(z, key, f, zoom=True)
    if "box" in f:
        cxm, cym = (f["box"][0] + f["box"][1]) / 2, (f["box"][2] + f["box"][3]) / 2
    else:
        cxm, cym = f["lon"], f["lat"]
    half_lat = 0.32
    half_lon = half_lat / np.cos(np.deg2rad(cym))
    z.set_xlim(cxm - half_lon, cxm + half_lon)
    z.set_ylim(cym - half_lat, cym + half_lat)
    z.set_xticks([]); z.set_yticks([]); z.grid(False)
    for sp in z.spines.values():
        sp.set_visible(True); sp.set_color(f["colour"])
    n = (stations["event"] == key).sum()
    z.set_title(f"({letter}) {f['label']}", loc="left", fontsize=7.5, color=f["colour"])
    z.text(0.03, 0.04, f"{n} gauges", transform=z.transAxes, fontsize=7, color=f["colour"])
    # 10 km scale bar
    sb = 10 / (111.2 * np.cos(np.deg2rad(cym)))
    xs, ys = cxm + half_lon * 0.35, cym - half_lat * 0.85
    z.plot([xs, xs + sb], [ys, ys], color="black", lw=1.5)
    z.text(xs + sb / 2, ys + 0.03, "10 km", fontsize=7, ha="center")

handles = [Patch(fc="lightgrey", ec="none", label="ERA5-Land land cells of Germany (drought indicators)"),
           Line2D([], [], ls="--", color=fs.GREY, label="CMIP6 averaging box (land cells only)"),
           Patch(fc="white", ec="black", label="Flood areas: 15 km circles, Ahr box"),
           Line2D([], [], ls=":", color="black", label="25 km gauge search radius"),
           Line2D([], [], marker="^", ls="none", mfc="white", mec="black",
                  label=f"DWD rain gauges ({len(stations)} in total)")]
fig.legend(handles=handles, loc="lower left", bbox_to_anchor=(0.06, -0.03), ncol=2, fontsize=7)
OUT_FIG.parent.mkdir(parents=True, exist_ok=True)
fig.savefig(OUT_FIG)
print(f"Saved {OUT_FIG}")
