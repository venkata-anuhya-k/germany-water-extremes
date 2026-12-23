"""
17 - Do CDO and Python give the same anomalies? (Module B6 check)

Compares the German-mean root-zone soil-moisture anomaly
  - from CDO (script 16: grid -> fldmean -> ymonsub, climatology 1991-2020), and
  - from Python (script 01: Earth Engine German-mean table, same climatology).

Small differences are expected: CDO averages the 0.1-degree grid cells weighted by
cell area; the Earth Engine mean (script 01) is computed by Earth Engine over the
Germany polygon. A correlation close to 1 and differences far smaller than the
anomalies themselves mean the two workflows agree.

Run:    python scripts/17_compare_cdo_python.py
Needs:  data/processed/cdo_sm_anomaly_germany_monthly.txt (script 16)
        data/processed/sm_germany_monthly.csv (script 01)
Output: data/processed/cdo_vs_python_anomalies.csv
"""
from pathlib import Path
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
CDO = ROOT / "data" / "processed" / "cdo_sm_anomaly_germany_monthly.txt"
PY = ROOT / "data" / "processed" / "sm_germany_monthly.csv"
OUT = ROOT / "data" / "processed" / "cdo_vs_python_anomalies.csv"

cdo = pd.read_csv(CDO, sep=r"\s+", comment="#", names=["date", "anom_cdo"])
cdo["date"] = pd.to_datetime(cdo["date"]).dt.to_period("M")
py = pd.read_csv(PY, parse_dates=["date"])[["date", "sm_anom"]].rename(columns={"sm_anom": "anom_python"})
py["date"] = py["date"].dt.to_period("M")

m = cdo.merge(py, on="date", how="inner")
m["diff"] = m.anom_cdo - m.anom_python
m.to_csv(OUT, index=False)

r = np.corrcoef(m.anom_cdo, m.anom_python)[0, 1]
sd = m.anom_python.std()
print(f"Months compared: {len(m)} ({m.date.iloc[0]} - {m.date.iloc[-1]})")
print(f"Correlation CDO vs Python:     r = {r:.4f}")
print(f"Mean difference (CDO - Python): {m['diff'].mean():+.5f} m3/m3")
print(f"Largest difference:             {m['diff'].abs().max():.5f} m3/m3 "
      f"({m['diff'].abs().max() / sd:.2f} x the standard deviation of the anomalies, {sd:.4f})")
for label, period in [("Driest month 2018-2020", (2018, 2020))]:
    sub = m[(m.date.dt.year >= period[0]) & (m.date.dt.year <= period[1])]
    print(f"{label}: CDO {sub.loc[sub.anom_cdo.idxmin(), 'date']} ({sub.anom_cdo.min():.4f}), "
          f"Python {sub.loc[sub.anom_python.idxmin(), 'date']} ({sub.anom_python.min():.4f})")
print(f"\nSaved {OUT.name}")
