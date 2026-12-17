"""
02 - Catalogue of soil-moisture drought events in Germany, 1950-2024 (Figure A3).

What it does
1. Reads the processed monthly table from script 01 (drought flag per month).
2. Joins drought months into events. A single non-drought month inside a run
   is bridged ("pooling"), so one wet month does not split one long drought into two.
3. For each event: start, end, duration (months), severity and peak.
   Severity = sum of the negative soil-moisture anomalies over the event (m3/m3 x months),
   i.e. how much water was missing, added up over time.
4. Ranks events, saves the catalogue and draws Figure A3.

Run from the project folder:  python scripts/02_drought_catalogue.py
Needs: data/processed/sm_germany_monthly.csv (from script 01)
"""
from pathlib import Path
import pandas as pd
import matplotlib.pyplot as plt
import figstyle as fs

ROOT = Path(__file__).resolve().parents[1]
IN_TABLE = ROOT / "data" / "processed" / "sm_germany_monthly.csv"
OUT_TABLE = ROOT / "data" / "processed" / "drought_events_germany_1950_2024.csv"
OUT_FIG = ROOT / "figures" / "A3_drought_catalogue_1950_2024.png"
MAX_GAP = 1          # months: bridge gaps of up to 1 non-drought month
MIN_LENGTH = 2       # months: shorter events are ignored

# 1. Read
df = pd.read_csv(IN_TABLE, parse_dates=["date"]).set_index("date")

# 2. Pooling: a gap of up to MAX_GAP non-drought months between two drought months
#    is counted as part of the event
flag = df["drought"].to_numpy().copy()
i = 0
while i < len(flag):
    if not flag[i] and i > 0 and flag[i - 1]:      # a gap starts after a drought month
        j = i
        while j < len(flag) and not flag[j]:        # find where the gap ends
            j += 1
        if j < len(flag) and (j - i) <= MAX_GAP:    # short gap, drought resumes: bridge it
            flag[i:j] = True
        i = j
    else:
        i += 1
df["in_event"] = flag

# 3. Give each run of consecutive event months an id, then summarise
df["event_id"] = (df["in_event"] != df["in_event"].shift()).cumsum()
df["month_date"] = df.index
ev = df[df["in_event"]].groupby("event_id")
events = pd.DataFrame({
    "start": ev["month_date"].min(),
    "end": ev["month_date"].max(),
    "duration_months": ev.size(),
    "severity": ev["sm_anom"].apply(lambda s: -s[s < 0].sum()),
    "peak_anom": ev["sm_anom"].min(),
    "min_percentile": ev["sm_pct"].min(),
})
events = events[events["duration_months"] >= MIN_LENGTH]
events = events.sort_values("severity", ascending=False).reset_index(drop=True)
events.index = events.index + 1
events.index.name = "rank"

OUT_TABLE.parent.mkdir(parents=True, exist_ok=True)
events.to_csv(OUT_TABLE, date_format="%Y-%m")

print(f"Drought events 1950-2024 (>= {MIN_LENGTH} months): {len(events)}")
print("Top 5 by severity:")
for r, e in events.head(5).iterrows():
    print(f"  {r}. {e.start:%b %Y} - {e.end:%b %Y}: {e.duration_months} months, "
          f"severity {e.severity:.3f}, peak {e.peak_anom:.3f} m3/m3")
longest = events.loc[events["duration_months"].idxmax()]
print(f"Longest: {longest.start:%b %Y} - {longest.end:%b %Y} ({longest.duration_months} months)")

# 4. Figure A3: each event as a bar starting at its start date, as wide as it lasted,
#    as tall as its severity. The five most severe are labelled.
fs.apply()
fig, ax = plt.subplots(figsize=(7.2, 3.4))
top = events.head(5)
for r, e in events.iterrows():
    width = (e.end - e.start).days + 30
    colour = fs.RED if r <= 5 else fs.GREY
    ax.bar(e.start, e.severity, width=width, align="edge", color=colour, alpha=0.9 if r <= 5 else 0.5, lw=0)
for r, e in top.iterrows():
    label = f"{e.start:%Y}" if e.start.year == e.end.year else f"{e.start:%Y}–{e.end:%y}"
    ax.annotate(f"{label}\n{e.duration_months} mo", (e.start, e.severity),
                xytext=(0, 3), textcoords="offset points", fontsize=7, ha="left", va="bottom")
first = events.iloc[0]
ax.set_title(f"The {first.start:%Y}–{first.end:%Y} event was Germany's most severe "
             f"soil-moisture drought since 1950", loc="left")
ax.set_ylabel("Severity\n(sum of deficits, m³/m³ × months)")
ax.set_xlim(pd.Timestamp("1950-01-01"), pd.Timestamp("2025-06-01"))
ax.set_ylim(0, events["severity"].max() * 1.25)
fig.text(0.01, -0.02, "Data: ERA5-Land monthly root-zone soil moisture (0–100 cm), German mean. Drought month: below the 20th percentile "
         "for that calendar month (1950–2024).\nEvents: runs of drought months, one-month gaps bridged, minimum 2 months. "
         "Bar width = duration; red = five most severe events.", fontsize=7, color=fs.GREY, va="top")
OUT_FIG.parent.mkdir(parents=True, exist_ok=True)
fig.savefig(OUT_FIG)
print(f"Saved {OUT_FIG}")
