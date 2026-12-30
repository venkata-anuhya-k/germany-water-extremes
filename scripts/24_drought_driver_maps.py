"""
24 - Where was the 2018-2020 drought driven by missing rain, and where by extra evaporation?
     (Figure A6, maps; the per-cell version of script 05 / Figure A5)

What it does
1. Reads the monthly ERA5-Land grids (0.1 deg): root-zone soil moisture, precipitation and
   potential evaporation (PET), Feb 1950 - Dec 2024.
2. Anomalies per cell against the 1991-2020 monthly climatology (as in Module A).
3. Uses the same model as script 05, fitted separately in every grid cell:
       soil-moisture anomaly = a + b_P * P_sum + b_E * PET_sum
   with P_sum and PET_sum the anomalies summed over the last k months. k is the window that
   fits the German mean best (chosen the same way as in script 05), so the maps and Figure A5
   use the same memory window.
4. Splits the modelled soil-moisture deficit in 2018-2020 into a rain part and an
   evaporation part per cell, and computes the evaporation share.
5. Shows the evaporation share only where the cell model fits reasonably (R2 >= 0.5);
   in the Alpine foreland it does not, and the deficits there are small.
6. Checks the result against Figure A5: the German average of the cell results for the
   Mar 2018 - Apr 2019 event should be close to the 55% evaporation share of script 05.
7. Saves the maps as GeoTIFFs and draws Figure A6 (four maps).

Units: deficits in m3/m3 x months (summed monthly deficits), as in Figure A5.
Run from the project folder:  python scripts/24_drought_driver_maps.py
Needs the three grid stacks in data/raw/ (00_gee_export_monthly.js, 00_gee_export_grid_drivers.js).
"""
from pathlib import Path
import numpy as np
import pandas as pd
import rasterio
import matplotlib.pyplot as plt
import figstyle as fs

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
OUT_DIR = ROOT / "data" / "processed"
OUT_FIG = ROOT / "figures" / "A6_drought_driver_maps_2018_2020.png"
REF = (1991, 2020)
PERIOD = ("2018-01", "2020-12")
R2_MIN = 0.5                          # panel (c): share shown only where the cell model fits reasonably
EVENT = ("2018-03", "2019-04")        # most severe event in the catalogue (script 02)
CITIES = {"Berlin": (13.40, 52.52), "Hamburg": (10.00, 53.55), "Munich": (11.58, 48.14),
          "Cologne": (6.96, 50.94), "Frankfurt": (8.68, 50.11), "Leipzig": (12.37, 51.34)}


def read_stack(name):
    with rasterio.open(RAW / name) as src:
        a = src.read().astype("float64")
        dates = pd.to_datetime([n[:6] for n in src.descriptions], format="%Y%m")
        return a, dates, src.profile, src.bounds


# 1. Read
sm, dates, profile, b = read_stack("era5land_sm_rootzone_germany_grid_1950_2024.tif")
pr, d2, _, _ = read_stack("era5land_precip_germany_grid_1950_2024.tif")
pet, d3, _, _ = read_stack("era5land_pet_germany_grid_1950_2024.tif")
assert (dates == d2).all() and (dates == d3).all(), "Grid stacks have different months"
pr *= 1000          # m -> mm per month
pet *= -1000        # ERA5 sign: negative = upward flux -> positive mm per month
inside = ~np.isnan(sm[0])
nt, ny, nx = sm.shape
cells = np.where(inside.ravel())[0]
S, P, E = (a.reshape(nt, -1)[:, cells] for a in (sm, pr, pet))
print(f"Grid: {nt} months, {ny} x {nx} cells, {len(cells)} cells in Germany")

# 2. Anomalies against 1991-2020
month = dates.month.values
ref = (dates.year >= REF[0]) & (dates.year <= REF[1])


def anom(a):
    out = np.empty_like(a)
    for m in range(1, 13):
        sel = month == m
        out[sel] = a[sel] - a[sel & ref].mean(axis=0)
    return out


S, P, E = anom(S), anom(P), anom(E)


def rolling_sum(a, k):
    c = np.cumsum(np.vstack([np.zeros((1, a.shape[1])), a]), axis=0)
    out = np.full_like(a, np.nan)
    out[k - 1:] = c[k:] - c[:-k]
    return out


# 3a. Memory window: best fit for the German mean (same rule as script 05)
s_m, p_m, e_m = S.mean(axis=1), P.mean(axis=1), E.mean(axis=1)


def r2_mean(k):
    ps = pd.Series(p_m).rolling(k).sum(); es = pd.Series(e_m).rolling(k).sum()
    ok = ps.notna().values
    X = np.column_stack([np.ones(ok.sum()), ps[ok], es[ok]])
    coef, *_ = np.linalg.lstsq(X, s_m[ok], rcond=None)
    res = s_m[ok] - X @ coef
    return 1 - (res ** 2).sum() / ((s_m[ok] - s_m[ok].mean()) ** 2).sum()


K = max(range(1, 13), key=r2_mean)
print(f"Memory window (best for the German mean): {K} months, R2 = {r2_mean(K):.2f}")

# 3b. Same regression in every cell (vectorised least squares)
Pk, Ek = rolling_sum(P, K), rolling_sum(E, K)
ok = ~np.isnan(Pk[:, 0])
y, x1, x2 = S[ok], Pk[ok], Ek[ok]
n = ok.sum()
# normal equations per cell for [1, x1, x2]
m1, m2, my = x1.mean(0), x2.mean(0), y.mean(0)
c11 = ((x1 - m1) ** 2).sum(0); c22 = ((x2 - m2) ** 2).sum(0); c12 = ((x1 - m1) * (x2 - m2)).sum(0)
c1y = ((x1 - m1) * (y - my)).sum(0); c2y = ((x2 - m2) * (y - my)).sum(0)
det = c11 * c22 - c12 ** 2
bP = (c22 * c1y - c12 * c2y) / det
bE = (c11 * c2y - c12 * c1y) / det
a0 = my - bP * m1 - bE * m2
pred = a0 + bP * x1 + bE * x2
ss_tot = ((y - my) ** 2).sum(0)
flat = ss_tot < 1e-12                    # cells whose soil moisture never departs from normal (e.g. lakes)
r2 = np.where(flat, np.nan, 1 - ((y - pred) ** 2).sum(0) / np.where(flat, 1, ss_tot))
bP[flat] = np.nan; bE[flat] = np.nan
print(f"Cells left out (no soil-moisture variation): {flat.sum()}")

# 4. Deficits in the period (positive = drying)
rain_part = bP * Pk
evap_part = bE * Ek


def deficits(start, end):
    sel = (dates >= start) & (dates <= pd.Timestamp(end) + pd.offsets.MonthEnd(0))
    rain = -rain_part[sel].sum(0)
    evap = -evap_part[sel].sum(0)
    return rain, evap


rain, evap = deficits(*PERIOD)
total = rain + evap
with np.errstate(invalid="ignore", divide="ignore"):
    share = np.where((rain > 0) & (evap > 0), 100 * evap / total, np.nan)
share = np.where((evap > 0) & (rain <= 0), 100.0, share)     # rain was normal or above: all from evaporation
share = np.where(evap <= 0, 0.0, share)                       # evaporation did not add to the deficit
share[np.isnan(total)] = np.nan

er, ee = deficits(*EVENT)
event_share_mean = 100 * np.nanmean(ee) / (np.nanmean(er) + np.nanmean(ee))

print(f"\n2018-2020 (36 months), per cell:")
print(f"  rain part: median {np.nanmedian(rain):.3f}, range {np.nanmin(rain):.3f} to {np.nanmax(rain):.3f}")
print(f"  evaporation part: median {np.nanmedian(evap):.3f}, range {np.nanmin(evap):.3f} to {np.nanmax(evap):.3f}")
print(f"  evaporation share: median {np.nanmedian(share):.0f}%, 10-90% range "
      f"{np.nanpercentile(share, 10):.0f}-{np.nanpercentile(share, 90):.0f}%")
print(f"  cells where rain was normal or above (all from evaporation): {int(np.nansum(rain <= 0))}")
print(f"  cells where evaporation is more than half: {np.nanmean(share[~np.isnan(share)] > 50) * 100:.0f}%")
print(f"  cell model R2: median {np.nanmedian(r2):.2f}, range {np.nanmin(r2):.2f} to {np.nanmax(r2):.2f}")
good = r2 >= R2_MIN
print(f"  cells with model fit R2 >= {R2_MIN}: {good.mean() * 100:.0f}%; share among them: median "
      f"{np.nanmedian(share[good]):.0f}%, 10-90% range {np.nanpercentile(share[good], 10):.0f}-{np.nanpercentile(share[good], 90):.0f}%")
print(f"Check against Figure A5 (event Mar 2018 - Apr 2019): German average of the cell parts "
      f"-> {event_share_mean:.0f}% from evaporation (script 05: 55%)")

# Where are the extremes? (north/south, east/west halves)
lon = b.left + ((cells % nx) + 0.5) * (b.right - b.left) / nx
lat = b.top - ((cells // nx) + 0.5) * (b.top - b.bottom) / ny
for lab, sel0 in [("north of 51 N", lat >= 51), ("south of 51 N", lat < 51),
                 ("west of 10.5 E", lon < 10.5), ("east of 10.5 E", lon >= 10.5)]:
    sel = sel0 & good
    print(f"  {lab:15s}: rain {np.nanmean(rain[sel]):.3f}, evaporation {np.nanmean(evap[sel]):.3f}, "
          f"share {np.nanmedian(share[sel]):.0f}%")


def to_grid(v):
    g = np.full(ny * nx, np.nan)
    g[cells] = v
    return g.reshape(ny, nx).astype("float32")


grids = {"rain": to_grid(rain), "evap": to_grid(evap), "share": to_grid(share), "r2": to_grid(r2)}

# 6a. Save GeoTIFFs (for QGIS or later scripts)
profile.update(count=1, dtype="float32", nodata=np.nan)
for name, g in [("drought_rain_part_2018_2020", grids["rain"]), ("drought_evap_part_2018_2020", grids["evap"]),
                ("drought_evap_share_2018_2020", grids["share"]), ("drought_driver_model_r2", grids["r2"])]:
    with rasterio.open(OUT_DIR / f"{name}.tif", "w", **profile) as dst:
        dst.write(g, 1)

# 6b. Figure A6
fs.apply()
extent = [b.left, b.right, b.bottom, b.top]
aspect = 1 / np.cos(np.deg2rad(51))
vmax = float(np.nanpercentile(np.r_[rain, evap], 99))
fig, axes = plt.subplots(2, 2, figsize=(6.3, 7.0))
panels = [
    (grids["rain"], "Missing rain", "YlOrBr", 0, vmax, "Deficit (m³/m³ × months)"),
    (grids["evap"], "Extra evaporation", "YlOrBr", 0, vmax, "Deficit (m³/m³ × months)"),
    (np.where(grids["r2"] >= R2_MIN, grids["share"], np.nan), "Share from extra evaporation", "RdBu_r", 0, 100,
     "Share of modelled deficit (%)"),
    (grids["r2"], f"Model fit per cell ({K}-month sums)", "Greys", 0, 1, "R²"),
]
for ax, (g, title, cmap, lo, hi, lab), letter in zip(axes.flat, panels, "abcd"):
    cm = plt.get_cmap(cmap, 10)
    if letter == "c":   # weak-fit cells in light grey underneath
        weak = np.where((grids["r2"] < R2_MIN) | (np.isnan(grids["r2"]) & ~np.isnan(grids["rain"])), 1.0, np.nan)
        ax.imshow(weak, extent=extent, origin="upper", cmap=plt.matplotlib.colors.ListedColormap(["#d9d9d9"]),
                  aspect=aspect, interpolation="nearest")
        ax.text(0.02, 0.02, f"grey: model fit R² < {R2_MIN}", transform=ax.transAxes, fontsize=7, color="#555555")
    im = ax.imshow(g, extent=extent, origin="upper", cmap=cm, vmin=lo, vmax=hi,
                   aspect=aspect, interpolation="nearest")
    for city, (x, yy) in CITIES.items():
        ax.plot(x, yy, "o", ms=2.5, color="black")
        ax.text(x + 0.12, yy + 0.08, city, fontsize=7)
    ax.set_title(f"({letter}) {title}", loc="left", fontsize=9)
    ax.set_xticks([]); ax.set_yticks([]); ax.grid(False)
    for s in ax.spines.values():
        s.set_visible(False)
    cb = fig.colorbar(im, ax=ax, shrink=0.75, pad=0.02)
    cb.set_label(lab, fontsize=8)
fig.suptitle("A6  What dried the soil in 2018–2020: missing rain or extra evaporation?",
             fontsize=9.5, fontweight="bold", x=0.02, ha="left")
fig.tight_layout(rect=(0, 0.01, 1, 0.97))
OUT_FIG.parent.mkdir(parents=True, exist_ok=True)
fig.savefig(OUT_FIG)
print(f"Saved {OUT_FIG.relative_to(ROOT)} and four GeoTIFFs in data/processed/")
