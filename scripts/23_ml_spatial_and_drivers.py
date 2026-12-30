"""
23 - Module D: (A) did the rain-evaporation relationship change? (B) does the model transfer
     in space and time? (ERA5-Land grid cells, 0.1 deg, 1951-2024)

Part A - German mean (table from script 21)
1. Trains both models separately on 1951-1999 and on 2000-2024.
2. Permutation importance: how much worse the model gets when one input is shuffled.
   If the important inputs differ between the two periods, the relationship changed.
3. Linear model: standardised weights of the two periods side by side.

Part B - grid cells
4. Reads the soil moisture, precipitation and PET grid stacks (899 months, 4,742 land cells).
5. Builds the same inputs as script 21 for every cell (anomalies against 1950-1999).
6. Uses every 3rd cell in each direction (a 0.3 deg sample, about 530 cells) to keep the run short.
7. Splits Germany into 6 spatial blocks (west-east by north-south) and scores four tests:
   a. Random split (cell-months mixed at random)
   b. Spatial blocks (train on 5 blocks, test on the 6th; all years)
   c. Time split (all cells; train 1951-1999, test 2000-2024)
   d. Space and time (other blocks 1951-1999 -> held-out block 2000-2024). The hardest test:
      a new region in a new climate.
8. Saves tables and Figures D3 (importance shift) and D4 (grid skill by test, with block map).

Run time: about 2-5 minutes on a laptop (the random forest fits dominate).
Run from the project folder:  python scripts/23_ml_spatial_and_drivers.py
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
from sklearn.model_selection import KFold
from sklearn.inspection import permutation_importance
from sklearn.metrics import mean_squared_error, r2_score
import figstyle as fs

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
PROC = ROOT / "data" / "processed"
FEAT_TABLE = PROC / "ml_features_germany_monthly.csv"
OUT_IMP = PROC / "ml_importance_by_period.csv"
OUT_GRID = PROC / "ml_skill_grid.csv"
FIG_D3 = ROOT / "figures" / "D3_ml_importance_by_period.png"
FIG_D4 = ROOT / "figures" / "D4_ml_skill_grid_space_time.png"
SEED = 42
STEP = 3                   # every 3rd cell in each direction
CLIM = (1950, 1999)
WINDOWS = [1, 3, 6, 12]

rng = np.random.default_rng(SEED)


def linear():
    return make_pipeline(StandardScaler(), LinearRegression())


def forest(n_rows=None):
    # max_samples limits rows per tree so large grid tables stay fast
    ms = None if (n_rows is None or n_rows <= 20000) else 20000
    return RandomForestRegressor(n_estimators=100, min_samples_leaf=10, max_samples=ms,
                                 n_jobs=-1, random_state=SEED)


def scores(obs, pred):
    return {"rmse": float(np.sqrt(mean_squared_error(obs, pred))), "r2": float(r2_score(obs, pred)),
            "bias": float(np.mean(pred - obs)), "n": int(len(obs))}


# =================== Part A: German mean, importance by period ===================
df = pd.read_csv(FEAT_TABLE, parse_dates=["date"]).set_index("date")
TARGET = "target_sm_anom"
FEATURES = [c for c in df.columns if c not in (TARGET, "sm_lag1")]
periods = {"1951-1999": df.index.year <= 1999, "2000-2024": df.index.year >= 2000}

imp_rows = []
for pname, mask in periods.items():
    X, y = df.loc[mask, FEATURES], df.loc[mask, TARGET]
    for mname, model in [("Linear", linear()), ("Random forest", forest())]:
        model.fit(X, y)
        pi = permutation_importance(model, X, y, n_repeats=20, random_state=SEED,
                                    scoring="neg_root_mean_squared_error")
        for f, m, s in zip(FEATURES, pi.importances_mean, pi.importances_std):
            imp_rows.append({"period": pname, "model": mname, "feature": f,
                             "importance_rmse_increase": m, "std": s})
        if mname == "Linear":
            coefs = model[-1].coef_
            for f, c in zip(FEATURES, coefs):
                imp_rows.append({"period": pname, "model": "Linear weight (standardised)", "feature": f,
                                 "importance_rmse_increase": c, "std": np.nan})
imp = pd.DataFrame(imp_rows)
imp.to_csv(OUT_IMP, index=False)

print("Part A - permutation importance (RMSE increase, m3/m3), top inputs per period")
for mname in ["Linear", "Random forest"]:
    t = imp[imp.model == mname].pivot(index="feature", columns="period", values="importance_rmse_increase")
    t = t.sort_values("1951-1999", ascending=False)
    print(f"\n{mname}\n{t.round(4).head(6).to_string()}")
w = imp[imp.model == "Linear weight (standardised)"].pivot(index="feature", columns="period",
                                                           values="importance_rmse_increase")
print(f"\nLinear standardised weights by period\n{w.round(4).to_string()}")

# =================== Part B: grid cells ===================
def read_stack(name):
    with rasterio.open(RAW / name) as r:
        a = r.read().astype("float32")                      # (months, rows, cols)
        dates = pd.to_datetime([d[:6] for d in r.descriptions], format="%Y%m")
        transform = r.transform
    return a, dates, transform


sm, dates, transform = read_stack("era5land_sm_rootzone_germany_grid_1950_2024.tif")
pr, d2, _ = read_stack("era5land_precip_germany_grid_1950_2024.tif")
pet, d3, _ = read_stack("era5land_pet_germany_grid_1950_2024.tif")
assert (dates == d2).all() and (dates == d3).all(), "Grid stacks have different months"
pr *= 1000                    # m -> mm per month
pet *= -1000                  # ERA5 sign: negative = upward; -> positive mm per month

land = ~np.isnan(sm[0])
nt, ny, nx = sm.shape
print(f"\nPart B - grid: {nt} months, {ny} x {nx} cells, {land.sum()} land cells")

# Sample every STEP-th cell
rows_idx, cols_idx = np.meshgrid(np.arange(ny), np.arange(nx), indexing="ij")
pick = land & (rows_idx % STEP == 0) & (cols_idx % STEP == 0)
r_sel, c_sel = np.where(pick)
lon = transform.c + (c_sel + 0.5) * transform.a
lat = transform.f + (r_sel + 0.5) * transform.e
print(f"Sampled cells: {len(r_sel)} (every {STEP}rd cell)")

# Spatial blocks: 3 west-east x 2 north-south, split at the sample's terciles / median
lon_cut = np.quantile(lon, [1 / 3, 2 / 3])
lat_cut = np.median(lat)
block = (np.digitize(lon, lon_cut)) + 3 * (lat < lat_cut)        # 0-2 north, 3-5 south
block_names = ["NW", "N", "NE", "SW", "S", "SE"]

month = dates.month.values
clim_mask = (dates.year >= CLIM[0]) & (dates.year <= CLIM[1])


def anomalies(a):
    """Cell-wise anomaly against the 1950-1999 monthly climatology. a: (months, cells)"""
    out = np.empty_like(a)
    for m in range(1, 13):
        sel = month == m
        out[sel] = a[sel] - a[sel & clim_mask].mean(axis=0)
    return out


def rolling_sum(a, w):
    c = np.cumsum(np.vstack([np.zeros((1, a.shape[1]), a.dtype), a]), axis=0)
    out = np.full_like(a, np.nan)
    out[w - 1:] = c[w:] - c[:-w]
    return out


S = anomalies(sm[:, r_sel, c_sel])
P = anomalies(pr[:, r_sel, c_sel])
E = anomalies(pet[:, r_sel, c_sel])
T3 = None  # no temperature grid exported; PET carries the temperature signal on the grid

feats = {}
for w in WINDOWS:
    feats[f"P_{w}m"] = rolling_sum(P, w)
    feats[f"PET_{w}m"] = rolling_sum(E, w)
feats["month_sin"] = np.repeat(np.sin(2 * np.pi * month / 12)[:, None], len(r_sel), 1)
feats["month_cos"] = np.repeat(np.cos(2 * np.pi * month / 12)[:, None], len(r_sel), 1)
GFEAT = list(feats)

ncell = len(r_sel)
long = pd.DataFrame({k: v.ravel() for k, v in feats.items()})
long["target"] = S.ravel()
long["year"] = np.repeat(dates.year.values, ncell)
long["block"] = np.tile(block, nt)
long = long.dropna().reset_index(drop=True)
print(f"Grid table: {len(long):,} cell-months, {len(GFEAT)} inputs (no temperature grid; PET carries it)")

Xg, yg = long[GFEAT].to_numpy(), long["target"].to_numpy()
early, late = (long["year"] <= 1999).to_numpy(), (long["year"] >= 2000).to_numpy()
grid_rows = []

for mname in ["Linear", "Random forest"]:
    make = (lambda n: linear()) if mname == "Linear" else forest

    # a. Random 5-fold
    pred = np.empty_like(yg)
    for tr, te in KFold(5, shuffle=True, random_state=SEED).split(Xg):
        pred[te] = make(len(tr)).fit(Xg[tr], yg[tr]).predict(Xg[te])
    grid_rows.append({"model": mname, "test": "Random split", **scores(yg, pred)})

    # b. Spatial blocks, all years
    pred = np.empty_like(yg)
    for b in range(6):
        te = (long["block"] == b).to_numpy()
        pred[te] = make((~te).sum()).fit(Xg[~te], yg[~te]).predict(Xg[te])
    grid_rows.append({"model": mname, "test": "Spatial blocks", **scores(yg, pred)})

    # c. Time split
    p = make(early.sum()).fit(Xg[early], yg[early]).predict(Xg[late])
    grid_rows.append({"model": mname, "test": "Time split", **scores(yg[late], p)})

    # d. Space and time
    obs_all, pred_all = [], []
    for b in range(6):
        inb = (long["block"] == b).to_numpy()
        tr, te = early & ~inb, late & inb
        pred_all.append(make(tr.sum()).fit(Xg[tr], yg[tr]).predict(Xg[te]))
        obs_all.append(yg[te])
    grid_rows.append({"model": mname, "test": "Space and time",
                      **scores(np.concatenate(obs_all), np.concatenate(pred_all))})
    print(f"  {mname}: done")

grid = pd.DataFrame(grid_rows)
grid.round(5).to_csv(OUT_GRID, index=False)
print("\nGrid skill (RMSE m3/m3 | R2)")
print(grid.pivot(index="test", columns="model", values="rmse").loc[
    ["Random split", "Spatial blocks", "Time split", "Space and time"]].round(4).to_string())
print(grid.pivot(index="test", columns="model", values="r2").loc[
    ["Random split", "Spatial blocks", "Time split", "Space and time"]].round(2).to_string())

# =================== Figures ===================
fs.apply()
fs.report()
cols = {"Linear": fs.BLUE, "Random forest": fs.ORANGE}

# D3: importance by period (permutation, both models)
order = (imp[imp.model == "Linear"].groupby("feature")["importance_rmse_increase"].mean()
         .sort_values(ascending=True).index.tolist())
fig, axes = plt.subplots(1, 2, figsize=(6.3, 3.8), sharey=True)
for i, mname in enumerate(["Linear", "Random forest"]):
    ax = axes[i]
    t = imp[imp.model == mname].pivot(index="feature", columns="period", values="importance_rmse_increase").loc[order]
    yy = np.arange(len(order))
    ax.barh(yy + 0.2, t["1951-1999"], 0.4, color=fs.GREY, label="trained on 1951-1999")
    ax.barh(yy - 0.2, t["2000-2024"], 0.4, color=cols[mname], label="trained on 2000-2024")
    ax.set_yticks(yy, order)
    ax.set_xlabel("RMSE increase (m³/m³)")
    ax.xaxis.set_major_locator(plt.MaxNLocator(4))
    ax.set_title(mname, loc="left", x=0.06)
    ax.legend(loc="lower right")
    fs.panel_label(ax, "ab"[i])
fig.tight_layout()
FIG_D3.parent.mkdir(parents=True, exist_ok=True)
fig.savefig(FIG_D3)

# D4: grid skill by test + block map
fig = plt.figure(figsize=(6.3, 3.3))
ax = fig.add_axes([0.11, 0.20, 0.55, 0.72])
tests = ["Random split", "Spatial blocks", "Time split", "Space and time"]
x = np.arange(len(tests))
for j, mname in enumerate(cols):
    vals = [grid.query("model == @mname and test == @t")["rmse"].iloc[0] for t in tests]
    ax.bar(x + (j - 0.5) * 0.36, vals, 0.36, color=cols[mname], label=mname)
    for k in range(1, len(tests)):   # change against the random split, in percent
        ax.text(x[k] + (j - 0.5) * 0.36, vals[k], f"+{100 * (vals[k] / vals[0] - 1):.0f}%",
                ha="center", va="bottom", fontsize=8)
ax.set_xticks(x, ["Random\nsplit", "Spatial\nblocks", "Time split\n2000-2024", "New block\n+ 2000-2024"])
ax.set_ylabel("RMSE (m³/m³)")
ax.set_ylim(0, 0.025)
ax.legend(loc="upper left", ncol=2, fontsize=8.5)
fs.panel_label(ax, "a")
axm = fig.add_axes([0.70, 0.20, 0.29, 0.66])
bmap = np.full((ny, nx), np.nan)
bmap[r_sel, c_sel] = block
axm.imshow(np.where(land, -1, np.nan), cmap=ListedColormap(["#eeeeee"]),
           extent=[transform.c, transform.c + nx * transform.a, transform.f + ny * transform.e, transform.f])
axm.scatter(lon, lat, c=block, cmap=ListedColormap(["#0072B2", "#56B4E9", "#009E73", "#E69F00", "#D55E00", "#CC79A7"]), s=4)
for b in range(6):
    axm.text(lon[block == b].mean(), lat[block == b].mean(), block_names[b], ha="center", va="center",
             fontsize=8.5, fontweight="bold", color="k")
axm.set_xticks([]); axm.set_yticks([]); axm.grid(False)
for sp in axm.spines.values():
    sp.set_visible(False)
axm.set_title(f"6 test blocks\n({len(r_sel)} cells)", fontsize=9.5)
fs.panel_label(axm, "b")
fig.savefig(FIG_D4)
print(f"\nSaved: {OUT_IMP.relative_to(ROOT)}, {OUT_GRID.relative_to(ROOT)}, {FIG_D3.name}, {FIG_D4.name}")
