"""
11 - Daily rain from DWD rain gauges near the three flash floods (Module B2)

Downloads, from the DWD Climate Data Center (open data, no account), the daily
precipitation of all rain gauges that
  - lie within 25 km of Braunsbach or Simbach, or inside the Ahr box, and
  - were measuring on the event days.
Keeps 35 days before to 3 days after each event.

Why: ERA5-Land rain is an average over about 10 km cells; gauges measure at a point.
Comparing both shows how much a coarse dataset smooths a flash-flood rain.

DWD daily value "RS" = rain in mm for one measurement day (the exact 24-hour window
differs from ERA5-Land's calendar day), so later scripts compare 3-day totals.

Output: data/raw/dwd_daily_rain_flood_events.csv
Run:    python scripts/11_get_dwd_rain.py   (needs internet, about 1-3 minutes)
"""
import io
import re
import urllib.request
import zipfile
from pathlib import Path
import numpy as np
import pandas as pd

BASE = "https://opendata.dwd.de/climate_environment/CDC/observations_germany/climate/daily/more_precip/historical/"
EVENTS = {   # event: (date, lat, lon, radius_km or box)
    "Braunsbach_2016": ("2016-05-29", 49.199, 9.790, 25, None),
    "Simbach_2016":    ("2016-06-01", 48.266, 13.023, 25, None),
    "Ahr_2021":        ("2021-07-14", 50.45, 6.90, None, (6.60, 50.30, 7.20, 50.60)),
}
OUT = Path(__file__).resolve().parents[1] / "data" / "raw" / "dwd_daily_rain_flood_events.csv"


def get(url):
    with urllib.request.urlopen(url, timeout=60) as r:
        return r.read()


def km(lat1, lon1, lat2, lon2):
    p = np.pi / 180
    a = (np.sin((lat2 - lat1) * p / 2) ** 2 +
         np.cos(lat1 * p) * np.cos(lat2 * p) * np.sin((lon2 - lon1) * p / 2) ** 2)
    return 12742 * np.arcsin(np.sqrt(a))


# 1. Station list
text = get(BASE + "RR_Tageswerte_Beschreibung_Stationen.txt").decode("latin-1")
rows = []
for line in text.splitlines()[2:]:
    parts = line.split()
    if len(parts) < 7 or not parts[0].isdigit():
        continue
    rows.append({"station_id": int(parts[0]), "from": pd.Timestamp(parts[1]), "to": pd.Timestamp(parts[2]),
                 "lat": float(parts[4]), "lon": float(parts[5]), "name": parts[6]})
stations = pd.DataFrame(rows)
print(f"DWD daily rain stations in the list: {len(stations)}")

# 2. Files available in the archive
index = get(BASE).decode("latin-1")
files = {int(m.group(1)): m.group(0) for m in re.finditer(r"tageswerte_RR_(\d{5})_\d{8}_\d{8}_hist\.zip", index)}

out = []
for event, (day, lat, lon, radius, box) in EVENTS.items():
    d = pd.Timestamp(day)
    s = stations[(stations["from"] <= d - pd.Timedelta(days=35)) & (stations["to"] >= d + pd.Timedelta(days=3))].copy()
    s["dist_km"] = km(lat, lon, s.lat.values, s.lon.values)
    if box:
        s = s[(s.lon >= box[0]) & (s.lat >= box[1]) & (s.lon <= box[2]) & (s.lat <= box[3])]
    else:
        s = s[s.dist_km <= radius]
    print(f"\n{event}: {len(s)} stations")
    for _, st in s.iterrows():
        fname = files.get(st.station_id)
        if not fname:
            continue
        try:
            z = zipfile.ZipFile(io.BytesIO(get(BASE + fname)))
            member = [n for n in z.namelist() if n.startswith("produkt_nieder_tag")][0]
            df = pd.read_csv(z.open(member), sep=";", skipinitialspace=True)
            df.columns = [c.strip() for c in df.columns]
            df["date"] = pd.to_datetime(df["MESS_DATUM"].astype(str), format="%Y%m%d")
            df = df[(df.date >= d - pd.Timedelta(days=35)) & (df.date <= d + pd.Timedelta(days=3))]
            rs = df["RS"].where(df["RS"] > -999)
            for dt_, v in zip(df.date, rs):
                out.append({"event": event, "station_id": st.station_id, "name": st["name"],
                            "lat": st.lat, "lon": st.lon, "dist_km": round(st.dist_km, 1),
                            "date": dt_.date(), "rain_mm": v})
            print(f"  {st.station_id:5d} {st['name'][:28]:28s} {st.dist_km:5.1f} km  ok")
        except Exception as err:
            print(f"  {st.station_id:5d} failed: {err}")

result = pd.DataFrame(out)
OUT.parent.mkdir(parents=True, exist_ok=True)
result.to_csv(OUT, index=False)
print(f"\nSaved {OUT.name}: {result.station_id.nunique()} stations, {len(result)} station-days")
