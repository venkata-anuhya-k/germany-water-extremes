"""
Module B, step 1: get CMIP6 data for Germany.

Reads monthly data straight from the public Pangeo CMIP6 archive on Google
Cloud (free, anonymous) and keeps only a Germany box, averaged over LAND
cells (cells where the model has soil moisture). Global files are never
saved - only small CSV tables.

Large ensemble : CanESM5, all members (29)
Other models   : first N_OTHER members of 5 more models (model spread)
Period         : historical 1950-2014 + SSP3-7.0 2015-2100

Variables and the units we save:
  mrso     total soil moisture column  kg m-2  (= mm of water)
  pr       precipitation               mm per month
  evspsbl  evaporation                 mm per month
  tas      air temperature             deg C

Output: data/raw/cmip6/<model>_<member>.csv  (one file per run)
The script can be stopped and restarted: finished runs are skipped.
Expect 30-60 minutes for everything, depending on your internet.
"""
from pathlib import Path
import numpy as np
import pandas as pd
import xarray as xr
import gcsfs

LARGE_ENSEMBLE = "CanESM5"
OTHER_MODELS = ["MPI-ESM1-2-LR", "UKESM1-0-LL", "IPSL-CM6A-LR", "EC-Earth3", "MRI-ESM2-0"]
N_OTHER = 3                     # members per other model (raise later if wanted)
EXPERIMENTS = ["historical", "ssp370"]
VARS = {"mrso": "Lmon", "pr": "Amon", "evspsbl": "Amon", "tas": "Amon"}
LAT = (47.0, 55.5)              # Germany box
LON = (5.5, 15.5)
START_YEAR = 1950

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "data" / "raw" / "cmip6"
OUT.mkdir(parents=True, exist_ok=True)

fs = gcsfs.GCSFileSystem(token="anon")
cat = pd.read_csv("https://storage.googleapis.com/cmip6/pangeo-cmip6.csv")
cat = cat[cat.experiment_id.isin(EXPERIMENTS)
          & (cat.table_id == cat.variable_id.map(VARS))]


def members_complete(model):
    """Members that have all 4 variables in both experiments."""
    sub = cat[cat.source_id == model]
    sets = [set(sub[(sub.variable_id == v) & (sub.experiment_id == e)].member_id)
            for v in VARS for e in EXPERIMENTS]
    return sorted(set.intersection(*sets), key=lambda m: (len(m), m))


def zstore(model, member, exp, var):
    """Cloud address of one dataset (native grid 'gn' preferred, newest version)."""
    rows = cat[(cat.source_id == model) & (cat.member_id == member)
               & (cat.experiment_id == exp) & (cat.variable_id == var)]
    grid = "gn" if "gn" in set(rows.grid_label) else rows.grid_label.iloc[0]
    return rows[rows.grid_label == grid].sort_values("version").iloc[-1].zstore


def germany_box(da):
    """Cut the Germany box; renames coords to lat/lon, handles 0-360 longitudes."""
    da = da.rename({c: n for c, n in [("latitude", "lat"), ("longitude", "lon")] if c in da.dims})
    if float(da.lon.max()) > 180:        # 0..360 -> -180..180
        da = da.assign_coords(lon=((da.lon + 180) % 360) - 180)
    da = da.sortby("lat").sortby("lon")
    return da.sel(lat=slice(*LAT), lon=slice(*LON))


def land_mean(da, land):
    """Area-weighted (cos latitude) mean over land cells of the box."""
    mask = land.reindex(lat=da.lat, lon=da.lon, method="nearest")
    w = (np.cos(np.deg2rad(da.lat)) * mask).fillna(0)
    return da.where(mask).weighted(w).mean(["lat", "lon"])


def load_box(model, member, exp, var):
    ds = xr.open_zarr(fs.get_mapper(zstore(model, member, exp, var)), consolidated=True)
    return germany_box(ds[var]).load()


def process(model, member):
    out_file = OUT / f"{model}_{member}.csv"
    if out_file.exists():
        print(f"  skip {model} {member} (already done)")
        return
    land = None
    series = {}
    for var in VARS:                      # mrso first -> defines the land mask
        pieces = []
        for exp in EXPERIMENTS:
            da = load_box(model, member, exp, var)
            if land is None:
                land = da.isel(time=0).notnull() & (da.isel(time=0) > 0)   # sea = NaN or 0
            m = land_mean(da, land)
            idx = pd.MultiIndex.from_arrays([m.time.dt.year.values, m.time.dt.month.values],
                                            names=["year", "month"])
            pieces.append(pd.Series(m.values, index=idx))
        s = pd.concat(pieces)
        series[var] = s[~s.index.duplicated(keep="first")]
    df = pd.DataFrame(series).reset_index()
    df = df[df.year >= START_YEAR].reset_index(drop=True)
    days = pd.to_datetime(dict(year=df.year, month=df.month, day=1)).dt.days_in_month
    df["pr"] = df["pr"] * 86400 * days          # kg m-2 s-1 -> mm per month
    df["evspsbl"] = df["evspsbl"] * 86400 * days
    df["tas"] = df["tas"] - 273.15              # K -> deg C
    df.insert(0, "member", member)
    df.insert(0, "model", model)
    df.to_csv(out_file, index=False)
    print(f"  saved {out_file.name}: {len(df)} months, {int(land.sum())} land cells")


plan = [(LARGE_ENSEMBLE, m) for m in members_complete(LARGE_ENSEMBLE)]
for model in OTHER_MODELS:
    plan += [(model, m) for m in members_complete(model)[:N_OTHER]]
print(f"{len(plan)} runs to process")

for i, (model, member) in enumerate(plan, 1):
    print(f"[{i}/{len(plan)}] {model} {member}")
    try:
        process(model, member)
    except Exception as err:                    # keep going if one run fails
        print(f"  FAILED {model} {member}: {err}")

print("\nDone. Files in", OUT)
