"""
18 - 10-minute rain from DWD gauges near the three flash floods (Module B7)

Downloads, from the DWD Climate Data Center (open data, no account), the 10-minute
precipitation of all automatic gauges that
  - lie within 25 km of Braunsbach or Simbach, or inside the Ahr box (as script 11), and
  - were measuring on the event day.
Keeps the day before to the day after each flood (3 days, 432 ten-minute steps).

Why: daily totals (script 11) hide how fast the rain fell. Flash floods respond to
rain over minutes to hours; KIT's km-scale simulations are evaluated at sub-hourly steps.

DWD columns: MESS_DATUM = end of the 10-minute interval, in UTC (since 2000);
RWS_10 = rain in mm in those 10 minutes; -999 = missing.

Output: data/raw/dwd_10min_rain_flood_events.csv
Run:    python scripts/18_get_dwd_10min_rain.py   (needs internet, a few minutes: one zip
        of several MB per gauge)
"""
import io
import re
import urllib.request
import zipfile
from pathlib import Path
import numpy as np
import pandas as pd

BASE = "https://opendata.dwd.de/climate_environment/CDC/observations_germany/climate/10_minutes/precipitation/historical/"
EVENTS = {   # event: (date, lat, lon, radius_km, box) - same areas as script 11
    "Braunsbach_2016": ("2016-05-29", 49.199, 9.790, 25, None),
    "Simbach_2016":    ("2016-06-01", 48.266, 13.023, 25, None),
    "Ahr_2021":        ("2021-07-14", 50.45, 6.90, None, (6.60, 50.30, 7.20, 50.60)),
}
OUT = Path(__file__).resolve().parents[1] / "data" / "raw" / "dwd_10min_rain_flood_events.csv"


def get(url):
    with urllib.request.urlopen(url, timeout=120) as r:
        return r.read()


def km(lat1, lon1, lat2, lon2):
    p = np.pi / 180
    a = (np.sin((lat2 - lat1) * p / 2) ** 2 +
         np.cos(lat1 * p) * np.cos(lat2 * p) * np.sin((lon2 - lon1) * p / 2) ** 2)
    return 12742 * np.arcsin(np.sqrt(a))


# 1. Archive index: station list file and data files
index = get(BASE).decode("latin-1")
desc = re.search(r'href="([^"]*Beschreibung_Stationen\.txt)"', index).group(1)
files = {}
for m in re.finditer(r"10minutenwerte_nieder_(\d{5})_(\d{8})_(\d{8})_hist\.zip", index):
    files.setdefault(int(m.group(1)), set()).add((pd.Timestamp(m.group(2)), pd.Timestamp(m.group(3)), m.group(0)))

# 2. Station list
text = get(BASE + desc).decode("latin-1")
rows = []
for line in text.splitlines()[2:]:
    parts = line.split()
    if len(parts) < 7 or not parts[0].isdigit():
        continue
    rows.append({"station_id": int(parts[0]), "from": pd.Timestamp(parts[1]), "to": pd.Timestamp(parts[2]),
                 "lat": float(parts[4]), "lon": float(parts[5]), "name": parts[6]})
stations = pd.DataFrame(rows)
print(f"DWD 10-minute rain stations in the list: {len(stations)} (file {desc})")

out = []
for event, (day, lat, lon, radius, box) in EVENTS.items():
    d = pd.Timestamp(day)
    t0, t1 = d - pd.Timedelta(days=1), d + pd.Timedelta(days=2)          # day before .. day after
    s = stations[(stations["from"] <= t0) & (stations["to"] >= d + pd.Timedelta(days=1))].copy()
    s["dist_km"] = km(lat, lon, s.lat.values, s.lon.values)
    s = s[(s.lon >= box[0]) & (s.lat >= box[1]) & (s.lon <= box[2]) & (s.lat <= box[3])] if box else s[s.dist_km <= radius]
    print(f"\n{event}: {len(s)} stations")
    for _, st in s.iterrows():
        cand = [f for f in files.get(st.station_id, []) if f[0] <= t0 and f[1] >= d + pd.Timedelta(days=1)]
        if not cand:
            print(f"  {st.station_id:5d} {st['name'][:28]:28s} no historical file covering the event")
            continue
        try:
            z = zipfile.ZipFile(io.BytesIO(get(BASE + cand[0][2])))
            member = [n for n in z.namelist() if n.startswith("produkt")][0]
            df = pd.read_csv(z.open(member), sep=";", skipinitialspace=True)
            df.columns = [c.strip() for c in df.columns]
            df["time_utc"] = pd.to_datetime(df["MESS_DATUM"].astype(str), format="%Y%m%d%H%M")
            df = df[(df.time_utc > t0) & (df.time_utc <= t1)]
            rain = df["RWS_10"].where(df["RWS_10"] > -999)
            for t, v in zip(df.time_utc, rain):
                out.append({"event": event, "station_id": st.station_id, "name": st["name"],
                            "lat": st.lat, "lon": st.lon, "dist_km": round(st.dist_km, 1),
                            "time_utc": t, "rain_mm": v})
            print(f"  {st.station_id:5d} {st['name'][:28]:28s} {st.dist_km:5.1f} km  ok "
                  f"({rain.notna().sum()} of {len(df)} steps, {rain.sum():.1f} mm in 3 days)")
        except Exception as err:
            print(f"  {st.station_id:5d} failed: {err}")

result = pd.DataFrame(out)
OUT.parent.mkdir(parents=True, exist_ok=True)
result.to_csv(OUT, index=False)
print(f"\nSaved {OUT.name}: {result.station_id.nunique()} stations, {len(result)} ten-minute values")
