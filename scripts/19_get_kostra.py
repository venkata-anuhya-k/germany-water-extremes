"""
19 - KOSTRA-DWD-2020 design rainfall at each 10-minute gauge (Module B7)

KOSTRA-DWD-2020 is the German Weather Service's official atlas of heavy-rain return
levels: for every 5 x 5 km grid cell, the rain depth (mm) that is reached on average
once in T years (T = 1 ... 100) for durations from 5 minutes to 7 days.
It is the reference used in German flood-protection and drainage design.

What it does
1. Downloads the KOSTRA tables (one zip per duration) and the table that links each
   grid cell index (INDEX_RC) to its coordinates.
2. Finds the grid cell nearest to every gauge from script 18.
3. Saves the return levels for 10 min, 1 h, 3 h, 6 h, 12 h and 24 h.

Run:    python scripts/19_get_kostra.py    (needs internet; the coordinate table is ~15 MB;
        needs openpyxl to read it: conda install -c conda-forge openpyxl)
Needs:  data/raw/dwd_10min_rain_flood_events.csv (script 18)
Output: data/raw/kostra_dwd_2020_flood_gauges.csv
"""
import io
import re
import sys
import urllib.request
import zipfile
from pathlib import Path
import numpy as np
import pandas as pd

BASE = ("https://opendata.dwd.de/climate_environment/CDC/grids_germany/return_periods/"
        "precipitation/KOSTRA/KOSTRA_DWD_2020/tab/")
DURATIONS = [10, 60, 180, 360, 720, 1440]          # minutes
ROOT = Path(__file__).resolve().parents[1]
GAUGES = ROOT / "data" / "raw" / "dwd_10min_rain_flood_events.csv"
OUT = ROOT / "data" / "raw" / "kostra_dwd_2020_flood_gauges.csv"


def get(url):
    with urllib.request.urlopen(url, timeout=180) as r:
        return r.read()


def read_table(raw):
    """KOSTRA csv: ';' separated; decimal comma possible."""
    text = raw.decode("latin-1")
    sep = ";" if text.count(";") > text.count(",") else ","
    df = pd.read_csv(io.StringIO(text), sep=sep, decimal="," if sep == ";" else ".")
    df.columns = [c.strip() for c in df.columns]
    return df


def km(lat1, lon1, lat2, lon2):
    p = np.pi / 180
    a = (np.sin((lat2 - lat1) * p / 2) ** 2 +
         np.cos(lat1 * p) * np.cos(lat2 * p) * np.sin((lon2 - lon1) * p / 2) ** 2)
    return 12742 * np.arcsin(np.sqrt(a))


# 1. Cell coordinates
xl = pd.read_excel(io.BytesIO(get(BASE + "KOSTRA-DWD-2020_geog_Bezug.xlsx")), sheet_name=None)
geo = None
for name, sheet in xl.items():
    cols = {c: str(c).upper() for c in sheet.columns}
    if any("INDEX_RC" in u for u in cols.values()):
        geo = sheet.rename(columns={c: u for c, u in cols.items()})
        break
if geo is None:
    sys.exit(f"No INDEX_RC column found. Sheets and columns: "
             f"{ {n: list(s.columns)[:12] for n, s in xl.items()} }")
# Cell centres in WGS84: X5_CENT_WGS84 = longitude, Y5_CENT_WGS84 = latitude
# (the table also gives the four corners, X1..X4 / Y1..Y4)
lat_cols = [c for c in geo.columns if re.match(r"Y\d*_CENT_WGS84", c)]
lon_cols = [c for c in geo.columns if re.match(r"X\d*_CENT_WGS84", c)]
if not lat_cols or not lon_cols:
    sys.exit(f"Could not find latitude/longitude columns. Columns are: {list(geo.columns)}")
print(f"Coordinate table: {len(geo)} rows; latitude from {lat_cols}, longitude from {lon_cols}")
idx_col = [c for c in geo.columns if "INDEX_RC" in c][0]
cells = pd.DataFrame({"INDEX_RC": geo[idx_col],
                      "lat": geo[lat_cols].astype(float).mean(axis=1),   # centre if corners are given
                      "lon": geo[lon_cols].astype(float).mean(axis=1)}).groupby("INDEX_RC").mean()

# 2. Nearest cell per gauge
g = pd.read_csv(GAUGES)[["event", "station_id", "name", "lat", "lon"]].drop_duplicates("station_id")
nearest = []
for _, r in g.iterrows():
    dist = km(r.lat, r.lon, cells.lat.values, cells.lon.values)
    i = int(np.argmin(dist))
    nearest.append((cells.index[i], round(float(dist[i]), 2)))
g["INDEX_RC"], g["cell_dist_km"] = zip(*nearest)
print(f"Gauges: {len(g)}; distance to nearest KOSTRA cell centre: max {g.cell_dist_km.max():.1f} km")

# 3. Return levels per duration
rows = []
for dur in DURATIONS:
    z = zipfile.ZipFile(io.BytesIO(get(BASE + f"StatRR_KOSTRA-DWD-2020_D{dur:05d}.csv.zip")))
    t = read_table(z.read(z.namelist()[0]))
    hn = [c for c in t.columns if re.match(r"HN_\d+A", c)]
    t = t.set_index([c for c in t.columns if "INDEX_RC" in c.upper()][0])
    for _, r in g.iterrows():
        for c in hn:
            rows.append({"station_id": r.station_id, "event": r.event, "INDEX_RC": r.INDEX_RC,
                         "duration_min": dur, "T_years": int(re.findall(r"\d+", c)[0]),
                         "depth_mm": float(t.loc[r.INDEX_RC, c])})
    periods = [int(re.findall(r"\d+", c)[0]) for c in hn]
    print(f"  D{dur:05d}: {len(t)} cells, return periods {periods} years")

out = pd.DataFrame(rows)
OUT.parent.mkdir(parents=True, exist_ok=True)
out.to_csv(OUT, index=False)
print(f"\nSaved {OUT.name}: {out.station_id.nunique()} gauges x {len(DURATIONS)} durations")
