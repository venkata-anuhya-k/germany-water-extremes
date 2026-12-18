"""
Shared drought functions for Module B (same rules as Module A, script 02).

Why a new helper: ERA5-Land soil moisture is in m3/m3 (top 1 m), the climate
models give total-column soil water in kg/m2. To compare them fairly, every
dataset is turned into STANDARDISED anomalies (z-scores) against its own
1950-2014 climate, month by month. A z of -1 means "one standard deviation
drier than normal for that calendar month" - in every dataset.

Rules (as in Module A):
  drought month = below the 20th percentile for that calendar month
                  (percentile thresholds from the 1950-2014 reference period)
  event         = run of drought months, 1-month gaps bridged, at least 2 months
  severity      = sum of the negative z-scores over the event months
"""
from pathlib import Path
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
REF = (1950, 2014)          # reference period shared by ERA5-Land and the models
Q = 0.20                    # drought threshold (20th percentile)
MAX_GAP, MIN_LENGTH = 1, 2  # same as Module A


def _ref(s):
    return s[(s.index.year >= REF[0]) & (s.index.year <= REF[1])]


def standardise(s):
    """Monthly z-scores against the 1950-2014 climate of the same series."""
    r = _ref(s)
    clim = r.groupby(r.index.month).agg(["mean", "std"])
    m = s.index.month
    return (s - clim["mean"].reindex(m).values) / clim["std"].reindex(m).values


def drought_flag(s):
    """True where the value is below the 1950-2014 20th percentile of its calendar month."""
    r = _ref(s)
    thr = r.groupby(r.index.month).quantile(Q)
    return pd.Series(s.values < thr.reindex(s.index.month).values, index=s.index)


def pool(flag, max_gap=MAX_GAP):
    """Bridge gaps of up to max_gap non-drought months between drought months."""
    f = np.asarray(flag, dtype=bool).copy()
    i = 0
    while i < len(f):
        if not f[i] and i > 0 and f[i - 1]:
            j = i
            while j < len(f) and not f[j]:
                j += 1
            if j < len(f) and (j - i) <= max_gap:
                f[i:j] = True
            i = j
        else:
            i += 1
    return f


def events(s):
    """Event table (start, end, duration_months, severity) for one monthly series."""
    z = standardise(s)
    in_event = pool(drought_flag(s))
    run_id = np.cumsum(np.r_[True, in_event[1:] != in_event[:-1]])
    rows = []
    for rid in np.unique(run_id[in_event]):
        idx = np.where((run_id == rid) & in_event)[0]
        if len(idx) < MIN_LENGTH:
            continue
        zz = z.iloc[idx]
        rows.append({"start": s.index[idx[0]], "end": s.index[idx[-1]],
                     "duration_months": len(idx), "severity": -zz[zz < 0].sum()})
    return pd.DataFrame(rows, columns=["start", "end", "duration_months", "severity"])


def load_era5():
    """ERA5-Land German-mean root-zone soil moisture (from script 01)."""
    df = pd.read_csv(ROOT / "data" / "processed" / "sm_germany_monthly.csv", parse_dates=["date"])
    return df.set_index("date")["sm_rootzone"]


def load_models():
    """All downloaded CMIP6 runs (script 07) in one table with a date index per run."""
    files = sorted((ROOT / "data" / "raw" / "cmip6").glob("*.csv"))
    if not files:
        raise SystemExit("No CMIP6 files found - run scripts/07_get_cmip6.py first.")
    df = pd.concat([pd.read_csv(f) for f in files], ignore_index=True)
    df["date"] = pd.to_datetime(dict(year=df.year, month=df.month, day=1))
    return df


def runs(df, var="mrso"):
    """Yield (model, member, monthly Series) for every run."""
    for (model, member), g in df.groupby(["model", "member"]):
        yield model, member, g.set_index("date")[var].sort_index()
