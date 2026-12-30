"""
25 - Module D: where do the models fail in the 2018-2020 drought? (Figure D5, maps)

What it does
1. Reads the soil moisture, precipitation and PET grids (as script 23) and builds the same
   inputs for every cell (anomalies against 1950-1999; rain and PET summed over 1-12 months).
2. Trains the linear model and the random forest on 1951-1999 only, using the same 0.3 deg
   sample of cells as script 23 (every 3rd cell, about 530 cells).
3. Predicts every one of the 4,742 cells for 2018-2020. Most cells were never in training,
   so this is the "new place + new period" test of script 23, shown as a map.
4. Per cell: mean error in 2018-2020 (bias = predicted - observed; positive = model too wet).
5. Per cell: how many of the 36 months were drier than the driest month that cell had in
   1951-1999. In those months a model must go beyond what it has seen.
6. Saves the maps as GeoTIFFs and draws Figure D5 (four maps).

Run time: about 1 minute.
Run from the project folder:  python scripts/25_ml_error_maps.py
"""
from pathlib import Path
import numpy as np
import pandas as pd
import rasterio
import matplotlib.pyplot as plt
from matplotlib.colors import ListedColormap
from sklearn.linear_model import LinearRegression
from sklearn.ensemble import RandomForestRegressor
from sklearn.preprocessing import StandardScaler
from sklearn.pipeline import make_pipeline
import figstyle as fs

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
OUT_DIR = ROOT / "data" / "processed"
OUT_FIG = ROOT / "figures" / "D5_ml_error_maps_2018_2020.png"
SEED, STEP = 42, 3
CLIM = (1950, 1999)
WINDOWS = [1, 3, 6, 12]
PERIOD = ("2018-01-01", "2020-12-31")
CITIES = {"Berlin": (13.40, 52.52), "Hamburg": (10.00, 53.55), "Munich": (11.58, 48.14),
          "Cologne": (6.96, 50.94), "Frankfurt": (8.68, 50.11), "Leipzig": (12.37, 51.34)}


def read_stack(name):
    with rasterio.open(RAW / name) as src:
        a = src.read().astype("float32")
        dates = pd.to_datetime([n[:6] for n in src.descriptions], format="%Y%m")
        return a, dates, src.profile, src.bounds


# 1. Read and build inputs for all land cells
sm, dates, profile, b = read_stack("era5land_sm_rootzone_germany_grid_1950_2024.tif")
pr, d2, _, _ = read_stack("era5land_precip_germany_grid_1950_2024.tif")
pet, d3, _, _ = read_stack("era5land_pet_germany_grid_1950_2024.tif")
assert (dates == d2).all() and (dates == d3).all(), "Grid stacks have different months"
pr *= 1000
pet *= -1000
nt, ny, nx = sm.shape
inside = ~np.isnan(sm[0])
cells = np.where(inside.ravel())[0]
S, P, E = (a.reshape(nt, -1)[:, cells] for a in (sm, pr, pet))
month = dates.month.values
clim = (dates.year >= CLIM[0]) & (dates.year <= CLIM[1])


def anom(a):
    out = np.empty_like(a)
    for m in range(1, 13):
        sel = month == m
        out[sel] = a[sel] - a[sel & clim].mean(axis=0)
    return out


def rolling_sum(a, w):
    c = np.cumsum(np.vstack([np.zeros((1, a.shape[1]), a.dtype), a]), axis=0)
    out = np.full_like(a, np.nan)
    out[w - 1:] = c[w:] - c[:-w]
    return out


S, P, E = anom(S), anom(P), anom(E)
feat = []
for w in WINDOWS:
    feat += [rolling_sum(P, w), rolling_sum(E, w)]
feat += [np.repeat(np.sin(2 * np.pi * month / 12)[:, None], len(cells), 1).astype("float32"),
         np.repeat(np.cos(2 * np.pi * month / 12)[:, None], len(cells), 1).astype("float32")]
F = np.stack(feat, axis=-1)                 # (months, cells, inputs)
print(f"Grid: {nt} months, {len(cells)} land cells, {F.shape[-1]} inputs")

# 2. Training sample: every 3rd cell, 1951-1999 (first 11 months have no 12-month sum)
r_all, c_all = cells // nx, cells % nx
sample = (r_all % STEP == 0) & (c_all % STEP == 0)
train_t = (dates.year <= 1999) & ~np.isnan(F[:, 0, -3])   # -3 = PET_12m column
Xtr = F[train_t][:, sample].reshape(-1, F.shape[-1])
ytr = S[train_t][:, sample].ravel()
ok = ~np.isnan(Xtr).any(1)
Xtr, ytr = Xtr[ok], ytr[ok]
print(f"Training: {sample.sum()} cells x {train_t.sum()} months = {len(ytr):,} rows (1951-1999)")

models = {
    "Linear": make_pipeline(StandardScaler(), LinearRegression()),
    "Random forest": RandomForestRegressor(n_estimators=100, min_samples_leaf=10, max_samples=20000,
                                           n_jobs=-1, random_state=SEED),
}

# 3-4. Predict all cells in 2018-2020, mean error per cell
per = (dates >= PERIOD[0]) & (dates <= PERIOD[1])
Xte = F[per].reshape(-1, F.shape[-1])
obs = S[per]                                         # (36, cells)
bias, rmse = {}, {}
for name, m in models.items():
    m.fit(Xtr, ytr)
    pred = m.predict(Xte).reshape(obs.shape)
    bias[name] = (pred - obs).mean(axis=0)
    rmse[name] = np.sqrt(((pred - obs) ** 2).mean(axis=0))
    print(f"{name}: 2018-2020 bias per cell median {np.median(bias[name]):+.4f}, "
          f"RMSE median {np.median(rmse[name]):.4f} m3/m3; cells too wet by > 0.01: "
          f"{(bias[name] > 0.01).mean() * 100:.0f}%")

# 5. Months drier than anything the cell had in 1951-1999
train_min = np.nanmin(np.where(train_t[:, None], S, np.nan), axis=0)
beyond = (obs < train_min).sum(axis=0)
print(f"Months in 2018-2020 drier than the cell's driest 1951-1999 month: median {np.median(beyond):.0f}, "
      f"max {beyond.max()} of 36; cells with at least one: {(beyond > 0).mean() * 100:.0f}%")
gap = bias["Random forest"] - bias["Linear"]
r = np.corrcoef(beyond, gap)[0, 1]
print(f"Correlation across cells: months beyond the training range vs extra RF bias = {r:.2f}")
for k in [0, 1, 3]:
    sel = beyond >= k if k else beyond == 0
    print(f"  cells with {'0' if k == 0 else '>= ' + str(k)} such months ({sel.sum()}): "
          f"RF bias {np.median(bias['Random forest'][sel]):+.4f}, linear {np.median(bias['Linear'][sel]):+.4f}")


def to_grid(v):
    g = np.full(ny * nx, np.nan, dtype="float32")
    g[cells] = v
    return g.reshape(ny, nx)


obs_mean = to_grid(obs.mean(axis=0))
grids = {"lin": to_grid(bias["Linear"]), "rf": to_grid(bias["Random forest"]), "beyond": to_grid(beyond)}

# 6a. GeoTIFFs
profile.update(count=1, dtype="float32", nodata=np.nan)
for name, g in [("ml_bias_linear_2018_2020", grids["lin"]), ("ml_bias_random_forest_2018_2020", grids["rf"]),
                ("ml_months_beyond_training_2018_2020", grids["beyond"])]:
    with rasterio.open(OUT_DIR / f"{name}.tif", "w", **profile) as dst:
        dst.write(g, 1)

# 6b. Figure D5
fs.apply()
fs.report()
extent = [b.left, b.right, b.bottom, b.top]
aspect = 1 / np.cos(np.deg2rad(51))
blim = 0.03
fig, axes = plt.subplots(2, 2, figsize=(6.3, 7.0))
panels = [
    (obs_mean, "Observed soil moisture, 2018–2020", plt.get_cmap("BrBG", 12), -0.06, 0.06, "Mean anomaly (m³/m³)"),
    (grids["lin"], "Linear model: mean error", plt.get_cmap("RdBu_r", 12), -blim, blim, "Bias (m³/m³), red = too wet"),
    (grids["rf"], "Random forest: mean error", plt.get_cmap("RdBu_r", 12), -blim, blim, "Bias (m³/m³), red = too wet"),
    (grids["beyond"], "Months drier than any in 1951–1999", plt.get_cmap("YlOrBr", 10), 0, 10, "Months (of 36)"),
]
for ax, (g, title, cmap, lo, hi, lab), letter in zip(axes.flat, panels, "abcd"):
    im = ax.imshow(g, extent=extent, origin="upper", cmap=cmap, vmin=lo, vmax=hi,
                   aspect=aspect, interpolation="nearest")
    for city, (x, yy) in CITIES.items():
        ax.plot(x, yy, "o", ms=2.5, color="black")
        ax.text(x + 0.12, yy + 0.08, city, fontsize=8)
    ax.set_title(f"({letter}) {title}", loc="left", fontsize=9.5)
    ax.set_xticks([]); ax.set_yticks([]); ax.grid(False)
    for s in ax.spines.values():
        s.set_visible(False)
    cb = fig.colorbar(im, ax=ax, shrink=0.75, pad=0.02, extend="both" if letter in "abc" else "max")
    cb.set_label(lab, fontsize=9)
fig.tight_layout()
OUT_FIG.parent.mkdir(parents=True, exist_ok=True)
fig.savefig(OUT_FIG)
print(f"Saved {OUT_FIG.relative_to(ROOT)} and three GeoTIFFs in data/processed/")
