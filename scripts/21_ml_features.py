"""
21 - Module D: input table for the soil-moisture prediction test (German mean, 1950-2024).

Question of Module D
A model learns how rain, evaporation and temperature drive root-zone soil moisture in
1950-1999. Does it still work in 2000-2024, when the climate is warmer and evaporation
takes a larger share (Module A, Figure A5)?

What this script does
1. Reads the monthly German-mean table from script 01 (sm_germany_monthly.csv).
2. Computes anomalies against a 1950-1999 climatology. The training period only, so the
   test period (2000-2024) gives the model no information through the climatology.
   (Module A used 1991-2020; that would leak test-period information here.)
3. Builds the inputs (features):
   - precipitation anomaly summed over 1, 3, 6 and 12 months
   - potential evaporation (PET) anomaly summed over 1, 3, 6 and 12 months
   - temperature anomaly, mean over 1 and 3 months
   - calendar month as sine and cosine (December sits next to January)
4. Adds last month's soil-moisture anomaly as an extra column. It is NOT used in the main
   model, only in one comparison run ("with persistence") in script 22.
5. Drops the first 11 months (no full 12-month sums yet) and saves the table.

Target: root-zone soil-moisture anomaly (m3/m3, 0-100 cm).

Run from the project folder:  python scripts/21_ml_features.py
"""
from pathlib import Path
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
IN_TABLE = ROOT / "data" / "processed" / "sm_germany_monthly.csv"
OUT_TABLE = ROOT / "data" / "processed" / "ml_features_germany_monthly.csv"
CLIM = (1950, 1999)          # climatology = training period only
WINDOWS = [1, 3, 6, 12]      # months

# 1. Read
df = pd.read_csv(IN_TABLE, parse_dates=["date"]).set_index("date").sort_index()
df = df[["sm", "precip_mm", "pet_mm", "t2m_c"]].copy()
df["month"] = df.index.month

# 2. Anomalies against the 1950-1999 monthly climatology
ref = df[(df.index.year >= CLIM[0]) & (df.index.year <= CLIM[1])]
for var in ["sm", "precip_mm", "pet_mm", "t2m_c"]:
    clim = ref.groupby("month")[var].mean()
    df[f"{var}_a"] = df[var] - df["month"].map(clim)

# 3. Features
out = pd.DataFrame(index=df.index)
for w in WINDOWS:
    out[f"P_{w}m"] = df["precip_mm_a"].rolling(w).sum()
    out[f"PET_{w}m"] = df["pet_mm_a"].rolling(w).sum()
out["T_1m"] = df["t2m_c_a"]
out["T_3m"] = df["t2m_c_a"].rolling(3).mean()
out["month_sin"] = np.sin(2 * np.pi * df["month"] / 12)
out["month_cos"] = np.cos(2 * np.pi * df["month"] / 12)

# 4. Persistence column (comparison only) and target
out["sm_lag1"] = df["sm_a"].shift(1)
out["target_sm_anom"] = df["sm_a"]

# 5. Drop incomplete rows and save
out = out.dropna()
OUT_TABLE.parent.mkdir(parents=True, exist_ok=True)
out.to_csv(OUT_TABLE)

train = out[out.index.year <= 1999]
test = out[out.index.year >= 2000]
print(f"Rows: {len(out)} months, {out.index.min():%Y-%m} to {out.index.max():%Y-%m}")
print(f"Training {train.index.min():%Y}-1999: {len(train)} months | Test 2000-2024: {len(test)} months")
print(f"Features: {len([c for c in out.columns if c not in ('sm_lag1', 'target_sm_anom')])} (+ sm_lag1 for the comparison run)")
print(f"Target mean, training: {train['target_sm_anom'].mean():+.4f} | test: {test['target_sm_anom'].mean():+.4f} m3/m3")
print(f"Test months drier than the driest training month: {(test['target_sm_anom'] < train['target_sm_anom'].min()).sum()}")
print(f"Saved: {OUT_TABLE.relative_to(ROOT)}")
