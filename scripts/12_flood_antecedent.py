"""
12 - How wet was the soil before Germany's recent flash floods? (Figure B4)

Events: Braunsbach (29 May 2016), Simbach am Inn (1 Jun 2016), Ahr (14 Jul 2021).

What it does
1. ERA5-Land daily root-zone soil moisture (0-100 cm, layers weighted 7/21/72 cm, as in
   Module A) for each flood region, 1991-2024 (from 00_gee_export_floods.js).
2. Antecedent state on the day before each flood and over the 30 days before, ranked
   against the same calendar dates in all 34 years (percentile: 100 = wettest).
3. Rain before the event (5 and 30 days) ranked the same way.
4. Event rain (3-day total around the flood day) from ERA5-Land vs DWD rain gauges
   (median and highest gauge) - how much does a ~10 km dataset smooth a flash-flood rain?

Run:   python scripts/12_flood_antecedent.py
Needs: data/raw/era5land_daily_flood_regions_1991_2024.csv (Earth Engine export)
       data/raw/dwd_daily_rain_flood_events.csv (script 11)
"""
from pathlib import Path
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
import figstyle as fs

ROOT = Path(__file__).resolve().parents[1]
ERA5 = ROOT / "data" / "raw" / "era5land_daily_flood_regions_1991_2024.csv"
DWD = ROOT / "data" / "raw" / "dwd_daily_rain_flood_events.csv"
OUT_TABLE = ROOT / "data" / "processed" / "flood_antecedent_conditions.csv"
OUT_FIG = ROOT / "figures" / "B4_flood_antecedent_conditions.png"
EVENTS = {"Braunsbach_2016": "2016-05-29", "Simbach_2016": "2016-06-01", "Ahr_2021": "2021-07-14"}
LABELS = {"Braunsbach_2016": "Braunsbach, 29 May 2016", "Simbach_2016": "Simbach am Inn, 1 Jun 2016",
          "Ahr_2021": "Ahr, 14 Jul 2021"}
BEFORE, AFTER = 90, 10

era = pd.read_csv(ERA5, parse_dates=["date"])
era["sm"] = (7 * era.volumetric_soil_water_layer_1 + 21 * era.volumetric_soil_water_layer_2
             + 72 * era.volumetric_soil_water_layer_3) / 100
era["rain_mm"] = era.total_precipitation_sum * 1000
dwd = pd.read_csv(DWD, parse_dates=["date"])


def window(series, day, start, end):
    """Values from day+start to day+end (inclusive), indexed by day offset."""
    w = series.loc[day + pd.Timedelta(days=start): day + pd.Timedelta(days=end)]
    return pd.Series(w.values, index=(w.index - day).days)


def percentile(value, others):
    """Share of other years with a lower value (0 = driest/least, 100 = wettest/most)."""
    others = np.asarray(others)
    return 100 * (others < value).mean()


rows, curves = [], {}
for event, day in EVENTS.items():
    d = pd.Timestamp(day)
    e = era[era.event == event].set_index("date").sort_index()
    sm, rain = e["sm"], e["rain_mm"]
    years = [y for y in range(1991, 2025) if y != d.year]
    same_day = [pd.Timestamp(year=y, month=d.month, day=d.day) for y in years]

    def metric(series, start, end, how):
        this = getattr(window(series, d, start, end), how)()
        other = [getattr(window(series, sd, start, end), how)() for sd in same_day]
        return this, percentile(this, other), float(np.median(other))

    sm1, sm1_p, sm1_med = metric(sm, -1, -1, "mean")
    sm30, sm30_p, _ = metric(sm, -30, -1, "mean")
    r5, r5_p, r5_med = metric(rain, -5, -1, "sum")
    r30, r30_p, r30_med = metric(rain, -30, -1, "sum")
    era3 = window(rain, d, -1, 1).sum()

    g = dwd[(dwd.event == event) & (dwd.date >= d - pd.Timedelta(days=1)) & (dwd.date <= d + pd.Timedelta(days=1))]
    per_station = g.groupby("station_id").rain_mm.sum(min_count=3).dropna()
    rows.append({"event": event, "date": day,
                 "sm_day_before": round(sm1, 3), "sm_day_before_pct": round(sm1_p),
                 "sm_day_before_median_other_years": round(sm1_med, 3),
                 "sm_30d_pct": round(sm30_p),
                 "rain_5d_mm": round(r5, 1), "rain_5d_pct": round(r5_p), "rain_5d_median_mm": round(r5_med, 1),
                 "rain_30d_mm": round(r30, 1), "rain_30d_pct": round(r30_p), "rain_30d_median_mm": round(r30_med, 1),
                 "event_rain_3d_era5land_mm": round(era3, 1),
                 "event_rain_3d_gauge_median_mm": round(per_station.median(), 1) if len(per_station) else np.nan,
                 "event_rain_3d_gauge_max_mm": round(per_station.max(), 1) if len(per_station) else np.nan,
                 "gauges": len(per_station)})
    curves[event] = (window(sm, d, -BEFORE, AFTER),
                     pd.concat([window(sm, sd, -BEFORE, AFTER) for sd in same_day], axis=1))

table = pd.DataFrame(rows)
OUT_TABLE.parent.mkdir(parents=True, exist_ok=True)
table.to_csv(OUT_TABLE, index=False)
pd.set_option("display.width", 200)
print("Antecedent conditions (percentile: 100 = wettest of 34 years for these dates):\n")
print(table[["event", "sm_day_before_pct", "sm_30d_pct", "rain_5d_mm", "rain_5d_pct",
             "rain_30d_mm", "rain_30d_pct"]].to_string(index=False))
print("\nEvent rain, 3-day total around the flood day (mm):\n")
print(table[["event", "event_rain_3d_era5land_mm", "event_rain_3d_gauge_median_mm",
             "event_rain_3d_gauge_max_mm", "gauges"]].to_string(index=False))

# ---- Figure B4
fs.apply()
fig, axes = plt.subplots(2, 2, figsize=(7.6, 5.6), gridspec_kw={"hspace": 0.55, "wspace": 0.35})
for ax, (letter, event) in zip(axes.flat[:3], zip("abc", EVENTS)):
    this, others = curves[event]
    ax.fill_between(others.index, others.quantile(0.1, axis=1), others.quantile(0.9, axis=1),
                    color=fs.GREY, alpha=0.25, lw=0, label="Other years, 10–90%")
    ax.plot(others.index, others.median(axis=1), color=fs.GREY, lw=1, label="Other years, median")
    ax.plot(this.index, this.values, color=fs.BLUE, lw=1.6, label="Flood year")
    ax.axvline(0, color=fs.RED, lw=1, ls="--")
    r = table[table.event == event].iloc[0]
    ax.text(0.02, 0.04, f"Day before: wetter than {r.sm_day_before_pct:.0f}% of years",
            transform=ax.transAxes, fontsize=7)
    ax.set_title(f"({letter}) {LABELS[event]}", loc="left")
    ax.set_xlabel("Days relative to the flood")
    ax.set_ylabel("Root-zone soil moisture\n(m³/m³)")
axes[0, 0].legend(fontsize=6, loc="upper right")

ax = axes[1, 1]
x = np.arange(len(table))
ax.bar(x - 0.27, table.event_rain_3d_era5land_mm, width=0.27, color=fs.ORANGE, label="ERA5-Land (~10 km)")
ax.bar(x, table.event_rain_3d_gauge_median_mm, width=0.27, color=fs.BLUE, alpha=0.6, label="Gauges, median")
ax.bar(x + 0.27, table.event_rain_3d_gauge_max_mm, width=0.27, color=fs.BLUE, label="Gauges, highest")
ax.set_xticks(x, [LABELS[e].split(",")[0] for e in table.event], fontsize=7)
ax.set_ylabel("Rain, 3 days around the flood (mm)")
ax.set_title("(d) Event rain: grid vs gauges", loc="left")
ax.set_ylim(0, np.nanmax(table[["event_rain_3d_era5land_mm", "event_rain_3d_gauge_max_mm"]].values) * 1.45)
ax.legend(fontsize=6, loc="upper left")

fig.text(0.01, 0.0, "Data: ERA5-Land daily (Earth Engine), regions: 15 km around Braunsbach and Simbach, box over the Ahr catchment; "
         "DWD daily rain gauges (Climate Data Center).\nPercentiles against the same dates in 1991–2024. Small 2016 catchments are "
         "only roughly resolved by ~10 km ERA5-Land cells. Exploratory, not peer-reviewed.",
         fontsize=6.3, color=fs.GREY, va="top")
OUT_FIG.parent.mkdir(parents=True, exist_ok=True)
fig.savefig(OUT_FIG)
print(f"\nSaved {OUT_TABLE.name} and {OUT_FIG.name}")
