"""
20 - How intense was the rain, minute by minute? (Module B7, Figure B6)

Events: Braunsbach (29 May 2016), Simbach am Inn (1 Jun 2016), Ahr (14 Jul 2021).

What it does
1. Reads the 10-minute gauge rain (script 18) for the day before to the day after each flood.
2. For every gauge with nearly complete data, finds the largest rain totals over
   10 min, 1 h, 3 h, 6 h, 12 h and 24 h (moving windows of 10-minute steps).
3. Places each total against KOSTRA-DWD-2020 at that gauge (script 19): the return
   period is interpolated on a log scale between the KOSTRA levels (1-100 years);
   ">100" means above the 100-year level.
4. Figure B6: (a-c) depth-duration plot of the gauge with the highest 1-hour total
   in each event, against the KOSTRA 1-, 10- and 100-year curves at that place;
   (d) cumulative rain of the same gauges over the day before and the flood day.
5. Adds the soil-moisture percentile before each flood (script 12) to the table, so
   rain intensity and antecedent soil moisture can be read side by side.

Limits: gauges measure points and can miss a storm core (radar would be better);
KOSTRA levels are for the 5-km cell around the gauge; return periods above 100 years
are extrapolations and are only reported as ">100".

Run:    python scripts/20_subhourly_rain.py
Needs:  data/raw/dwd_10min_rain_flood_events.csv (script 18)
        data/raw/kostra_dwd_2020_flood_gauges.csv (script 19)
        data/processed/flood_antecedent_conditions.csv (script 12)
Output: data/processed/subhourly_rain_flood_gauges.csv, figures/B6_subhourly_rain.png
"""
from pathlib import Path
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
import figstyle as fs

ROOT = Path(__file__).resolve().parents[1]
RAIN = ROOT / "data" / "raw" / "dwd_10min_rain_flood_events.csv"
KOSTRA = ROOT / "data" / "raw" / "kostra_dwd_2020_flood_gauges.csv"
ANTE = ROOT / "data" / "processed" / "flood_antecedent_conditions.csv"
OUT_TABLE = ROOT / "data" / "processed" / "subhourly_rain_flood_gauges.csv"
OUT_FIG = ROOT / "figures" / "B6_subhourly_rain.png"
EVENTS = {"Braunsbach_2016": "2016-05-29", "Simbach_2016": "2016-06-01", "Ahr_2021": "2021-07-14"}
LABELS = {"Braunsbach_2016": "Braunsbach, 29 May 2016", "Simbach_2016": "Simbach am Inn, 1 Jun 2016",
          "Ahr_2021": "Ahr, 14 Jul 2021"}
DURATIONS = [10, 60, 180, 360, 720, 1440]       # minutes
MIN_COMPLETE = 0.95                             # share of 10-minute values needed in the 3 days
STEPS = 3 * 144                                 # 10-minute steps from the day before to the day after


def return_period(depth, levels):
    """Interpolate T (years) on log scale between KOSTRA depths; '<1' / '>100' outside."""
    lv = levels.sort_values("T_years")
    d, T = lv.depth_mm.values, lv.T_years.values
    if depth < d[0]:
        return "<1", np.nan
    if depth >= d[-1]:
        return ">100", np.inf
    t = float(np.exp(np.interp(depth, d, np.log(T))))
    return f"{t:.0f}", t


rain = pd.read_csv(RAIN, parse_dates=["time_utc"])
kostra = pd.read_csv(KOSTRA)
ante = pd.read_csv(ANTE).set_index("event")

rows, series = [], {}
for (event, sid), g in rain.groupby(["event", "station_id"]):
    g = g.set_index("time_utc").sort_index()
    complete = g.rain_mm.notna().sum() / STEPS      # against all 432 steps: a gauge whose record
    if complete < MIN_COMPLETE:                     # stops during the flood is not complete
        print(f"  skip {event} {g.name.iloc[0]}: {g.rain_mm.notna().sum()} of {STEPS} values "
              f"(record ends {g.index.max():%d %b %H:%M} UTC)")
        continue
    r = g.rain_mm.fillna(0)
    row = {"event": event, "station_id": sid, "name": g.name.iloc[0], "dist_km": g.dist_km.iloc[0],
           "complete_pct": round(100 * complete)}
    for dur in DURATIONS:
        roll = r.rolling(dur // 10, min_periods=dur // 10).sum()
        depth = float(roll.max())
        lv = kostra[(kostra.station_id == sid) & (kostra.duration_min == dur)]
        label, _ = return_period(depth, lv) if len(lv) else ("n/a", np.nan)
        row[f"max_{dur}min_mm"] = round(depth, 1)
        row[f"T_{dur}min"] = label
        if dur == 60:
            row["peak_1h_end_utc"] = roll.idxmax()
    rows.append(row)
    series[(event, sid)] = r

table = pd.DataFrame(rows).sort_values(["event", "max_60min_mm"], ascending=[True, False])
table["soil_moisture_pct_day_before"] = table.event.map(ante["sm_day_before_pct"])
OUT_TABLE.parent.mkdir(parents=True, exist_ok=True)
table.to_csv(OUT_TABLE, index=False)

pd.set_option("display.width", 220)
cols = ["event", "name", "dist_km"] + [c for d in (10, 60, 180, 1440) for c in (f"max_{d}min_mm", f"T_{d}min")]
print("\nLargest rain totals per gauge (T = return period in years from KOSTRA-DWD-2020):\n")
print(table[cols].to_string(index=False))
top = table.groupby("event").head(1).set_index("event")
print("\nHighest 1-hour gauge per event, with soil moisture before the flood:\n")
print(top[["name", "max_60min_mm", "T_60min", "max_360min_mm", "T_360min",
           "soil_moisture_pct_day_before"]].to_string())

# ---- Figure B6
fs.apply()
fig, axes = plt.subplots(2, 2, figsize=(6.3, 5.4), gridspec_kw={"hspace": 0.6, "wspace": 0.35})
colours = {"Braunsbach_2016": fs.BLUE, "Simbach_2016": fs.ORANGE, "Ahr_2021": fs.GREEN}
for ax, (letter, event) in zip(axes.flat[:3], zip("abc", EVENTS)):
    if event not in top.index:
        ax.text(0.5, 0.5, "no complete gauge", ha="center", transform=ax.transAxes)
        continue
    t = top.loc[event]
    lv = kostra[kostra.station_id == t.station_id]
    for T, ls in [(1, ":"), (10, "--"), (100, "-")]:
        k = lv[lv.T_years == T].sort_values("duration_min")
        ax.plot(k.duration_min, k.depth_mm, color=fs.GREY, ls=ls, lw=1, label=f"KOSTRA {T}-year")
    obs = [t[f"max_{d}min_mm"] for d in DURATIONS]
    ax.plot(DURATIONS, obs, "o-", color=colours[event], lw=1.6, ms=4, label="Gauge, largest total")
    ax.set_xscale("log")
    ax.set_xticks(DURATIONS, ["10 min", "1 h", "3 h", "6 h", "12 h", "24 h"], fontsize=7)
    ax.minorticks_off()
    ax.set_ylabel("Rain (mm)")
    ax.set_title(f"({letter}) {LABELS[event]}", loc="left")
    p = t.soil_moisture_pct_day_before
    soil = "soil wettest of 34 years" if p >= 100 else f"soil wetter than {p:.0f}% of years"
    ax.text(0.02, 0.96, f"{t['name']}, {t.dist_km:.0f} km\n{soil}", transform=ax.transAxes,
            va="top", fontsize=6.8)
h, l = axes[0, 0].get_legend_handles_labels()
fig.legend(h[:3], l[:3], loc="upper center", ncol=3, bbox_to_anchor=(0.5, 0.02), fontsize=7.5)

ax = axes[1, 1]
for event, day in EVENTS.items():
    if event not in top.index:
        continue
    r = series[(event, top.loc[event, "station_id"])]
    d = pd.Timestamp(day)
    start = d - pd.Timedelta(days=1)
    r = r[(r.index > start) & (r.index <= d + pd.Timedelta(days=1))]    # day before + flood day, UTC
    ax.plot((r.index - start) / pd.Timedelta(hours=1), r.cumsum(), color=colours[event], lw=1.6,
            label=LABELS[event].split(",")[0])
ax.set_xlim(0, 48)
ax.set_xticks([0, 12, 24, 36, 48])
ax.axvline(24, color=fs.GREY, lw=0.8, ls=":")
ax.text(24.8, 0.04, "flood day \u2192", transform=ax.get_xaxis_transform(), fontsize=6.8, color=fs.GREY)
ax.set_xlabel("Hours from 00 UTC on the day before")
ax.set_ylabel("Cumulative rain (mm)")
ax.set_title("(d) Rain over two days", loc="left")
ax.legend(fontsize=7, loc="upper left")
ax.set_ylim(bottom=0)

OUT_FIG.parent.mkdir(parents=True, exist_ok=True)
fig.savefig(OUT_FIG)
print(f"\nSaved {OUT_TABLE.name} and {OUT_FIG.name}")
