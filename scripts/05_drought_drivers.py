"""
05 - What drove the droughts: missing rain or extra evaporation? (Figure A5)

What it does
1. Reads the monthly anomalies from script 01 and the event catalogue from script 02.
2. Soil has memory, so this month's soil moisture depends on rain and evaporation over
   the last few months. For a window of k months (k = 1 ... 12) it sums the anomalies of
   precipitation (P) and potential evaporation (PET) and fits a linear regression:
       soil-moisture anomaly = a + b_P * P_sum + b_E * PET_sum
   The window with the best fit (highest R2) is kept.
3. Splits the modelled anomaly into a rain part (b_P * P_sum) and an evaporation part
   (b_E * PET_sum), month by month.
4. Adds the two parts up over each of the seven most severe drought events and reports
   which share of the modelled deficit came from extra evaporation.
5. Saves the monthly contributions and draws Figure A5.

Run from the project folder:  python scripts/05_drought_drivers.py
Needs: data/processed/sm_germany_monthly.csv (script 01) and
       data/processed/drought_events_germany_1950_2024.csv (script 02)
"""
from pathlib import Path
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
import figstyle as fs

ROOT = Path(__file__).resolve().parents[1]
SM = ROOT / "data" / "processed" / "sm_germany_monthly.csv"
EVENTS = ROOT / "data" / "processed" / "drought_events_germany_1950_2024.csv"
OUT_TABLE = ROOT / "data" / "processed" / "drought_drivers_germany_monthly.csv"
OUT_FIG = ROOT / "figures" / "A5_drought_drivers.png"
N_EVENTS = 7

df = pd.read_csv(SM, parse_dates=["date"]).set_index("date")
events = pd.read_csv(EVENTS, parse_dates=["start", "end"])


def fit(k):
    """Least-squares fit of soil-moisture anomaly on k-month sums of P and PET anomalies."""
    d = pd.DataFrame({"sm": df["sm_anom"],
                      "P": df["precip_mm_anom"].rolling(k).sum(),
                      "E": df["pet_mm_anom"].rolling(k).sum()}).dropna()
    X = np.column_stack([np.ones(len(d)), d["P"], d["E"]])
    coef, *_ = np.linalg.lstsq(X, d["sm"], rcond=None)
    pred = X @ coef
    r2 = 1 - ((d["sm"] - pred) ** 2).sum() / ((d["sm"] - d["sm"].mean()) ** 2).sum()
    return r2, coef, d, pred


# 2. Choose the memory window
scores = {k: fit(k)[0] for k in range(1, 13)}
k = max(scores, key=scores.get)
r2, coef, d, pred = fit(k)
print("R2 by window (months): " + ", ".join(f"{w}: {s:.2f}" for w, s in scores.items()))
print(f"Best window: {k} months, R2 = {r2:.2f}")
print(f"b_P = {coef[1]:+.6f} (m3/m3 per mm rain), b_E = {coef[2]:+.6f} (m3/m3 per mm PET)")

# 3. Monthly contributions
d["rain_part"] = coef[1] * d["P"]
d["evap_part"] = coef[2] * d["E"]
d["modelled"] = pred
d.to_csv(OUT_TABLE, index_label="date")

# 4. Contributions per event (seven most severe), in time order
top = events.nsmallest(N_EVENTS, "rank").sort_values("start")
rows = []
for _, e in top.iterrows():
    s = d.loc[e["start"]:e["end"]]
    rain, evap = -s["rain_part"].sum(), -s["evap_part"].sum()     # deficits as positive numbers
    label = f"{e['start']:%Y}" if e["start"].year == e["end"].year else f"{e['start']:%Y}–{e['end']:%y}"
    rows.append({"event": label, "rank": e["rank"], "rain_deficit": rain, "evap_deficit": evap,
                 "evap_share": 100 * evap / (rain + evap), "observed": -s["sm"].sum()})
ev = pd.DataFrame(rows)
print(f"\nShare of the modelled deficit from extra evaporation ({N_EVENTS} most severe events):")
for _, r in ev.iterrows():
    print(f"  {r.event:8s} (rank {r['rank']}): rain {r.rain_deficit:.3f}, evaporation {r.evap_deficit:.3f} "
          f"-> {r.evap_share:.0f}% evaporation")
old = ev[ev["event"].str[:4].astype(int) < 2000]["evap_share"].mean()
e18 = ev.loc[ev["event"].str.startswith("2018"), "evap_share"].iloc[0]
print(f"Mean evaporation share, events before 2000: {old:.0f}%; 2018-19: {e18:.0f}%")

# 5. Figure A5
fs.apply()
fig, axes = plt.subplots(2, 1, figsize=(7.2, 6.0), gridspec_kw={"height_ratios": [1.2, 1]})

ax = axes[0]
w = d.loc["2015":"2022"]
ax.axhline(0, color="black", lw=0.6)
ax.plot(w.index, w["sm"], color="black", lw=1.2, label="Observed (ERA5-Land)")
ax.plot(w.index, w["rain_part"], color=fs.BLUE, lw=1.2, label="Rain part")
ax.plot(w.index, w["evap_part"], color=fs.RED, lw=1.2, label="Evaporation part")
ax.plot(w.index, w["modelled"], color=fs.GREY, lw=1.0, ls="--", label="Modelled (sum)")
ax.set_ylabel("Soil moisture anomaly\n(m³/m³)")
ax.legend(loc="upper left", ncol=4, fontsize=7.5)
ax.set_title(f"Extra evaporation explains {e18:.0f}% of the 2018–19 deficit, "
             f"{old:.0f}% in droughts before 2000", loc="left")
ax.text(0.99, 0.04, f"Model: {k}-month sums of rain and PET anomalies, R² = {r2:.2f} (1950–2024)",
        transform=ax.transAxes, ha="right", fontsize=7.5, color=fs.GREY)
fs.panel_label(ax, "a")

ax = axes[1]
x = np.arange(len(ev))
ax.bar(x, ev["rain_deficit"], color=fs.BLUE, label="Missing rain")
ax.bar(x, ev["evap_deficit"], bottom=ev["rain_deficit"], color=fs.RED, label="Extra evaporation")
for i, r in ev.iterrows():
    ax.text(i, r.rain_deficit + r.evap_deficit + 0.01, f"{r.evap_share:.0f}%", ha="center", fontsize=8, color=fs.RED)
ax.set_xticks(x)
ax.set_xticklabels(ev["event"])
ax.set_ylabel("Modelled deficit\n(m³/m³ × months)")
ax.set_ylim(0, (ev["rain_deficit"] + ev["evap_deficit"]).max() * 1.2)
ax.legend(loc="upper left")
ax.grid(axis="x", visible=False)
fs.panel_label(ax, "b")

fig.text(0.01, -0.02, "Data: ERA5-Land monthly, German means, anomalies vs 1991–2020. Events: the seven most severe in Figure A3. "
         "Percent labels: share of the\nmodelled deficit from extra potential evaporation. Linear regression; rain and evaporation "
         "anomalies are correlated, so the split is approximate.", fontsize=7, color=fs.GREY, va="top")
fig.tight_layout()
OUT_FIG.parent.mkdir(parents=True, exist_ok=True)
fig.savefig(OUT_FIG)
print(f"Saved {OUT_FIG}")
