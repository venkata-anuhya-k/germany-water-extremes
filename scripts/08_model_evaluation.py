"""
08 - Do the climate models reproduce German soil-moisture drought? (Figure B1)

Compares every CMIP6 run with ERA5-Land over the shared period 1950-2014:
  (a) seasonal cycle  - when in the year is the soil wettest and driest?
  (b) persistence     - how long does a dry (or wet) anomaly last?
                        (autocorrelation of monthly z-scores at lags of 1-24 months;
                        multi-year droughts need high persistence)
  (c) longest drought - the longest event in each run vs ERA5-Land

Note: models give total-column soil water, ERA5-Land the top 1 m, so we
compare shapes and z-scores, not absolute amounts.

Run:   python scripts/08_model_evaluation.py
Needs: data/processed/sm_germany_monthly.csv (script 01), data/raw/cmip6/*.csv (script 07)
"""
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
import figstyle as fs
import drought_tools as dt

OUT_TABLE = dt.ROOT / "data" / "processed" / "cmip6_evaluation_1950_2014.csv"
OUT_FIG = dt.ROOT / "figures" / "B1_model_evaluation.png"
LAGS = np.arange(1, 25)
COLOURS = [fs.BLUE, fs.ORANGE, fs.GREEN, fs.RED, fs.PURPLE, "#56B4E9"]


def in_ref(s):
    return s[(s.index.year >= dt.REF[0]) & (s.index.year <= dt.REF[1])]


def seasonal_shape(s):
    """Monthly climatology scaled to 0 (driest month) ... 1 (wettest month)."""
    c = in_ref(s).groupby(in_ref(s).index.month).mean()
    return (c - c.min()) / (c.max() - c.min())


def acf(s):
    z = in_ref(dt.standardise(s)).dropna()
    return np.array([z.autocorr(lag) for lag in LAGS])


def summary(s):
    ev = dt.events(in_ref(s))
    z = in_ref(dt.standardise(s)).dropna()
    return {"lag1": z.autocorr(1), "lag12": z.autocorr(12),
            "n_events": len(ev),
            "mean_duration": ev.duration_months.mean() if len(ev) else 0,
            "longest_event": ev.duration_months.max() if len(ev) else 0,
            "driest_month": int(seasonal_shape(s).idxmin())}


# ---- ERA5-Land (reference)
era5 = dt.load_era5()
rows = [{"model": "ERA5-Land", "member": "-", **summary(era5)}]
era5_shape, era5_acf = seasonal_shape(era5), acf(era5)

# ---- all model runs
models = dt.load_models()
shapes, acfs = {}, {}
for model, member, s in dt.runs(models):
    rows.append({"model": model, "member": member, **summary(s)})
    shapes.setdefault(model, []).append(seasonal_shape(s))
    acfs.setdefault(model, []).append(acf(s))

table = pd.DataFrame(rows)
table.to_csv(OUT_TABLE, index=False)

per_model = (table[table.model != "ERA5-Land"]
             .groupby("model")[["lag1", "lag12", "n_events", "mean_duration", "longest_event"]]
             .mean().round(2))
per_model["members"] = table[table.model != "ERA5-Land"].groupby("model").size()
print("ERA5-Land 1950-2014:", table.iloc[0][["lag1", "lag12", "n_events", "mean_duration",
                                              "longest_event", "driest_month"]].to_dict())
print("\nModel means over members (1950-2014):")
print(per_model.to_string())

# ---- Figure B1
fs.apply()
fig, axes = plt.subplots(1, 3, figsize=(8.0, 3.0), gridspec_kw={"wspace": 0.45})
names = list(shapes)

ax = axes[0]
for i, m in enumerate(names):
    ax.plot(range(1, 13), pd.concat(shapes[m], axis=1).mean(axis=1), color=COLOURS[i % 6], lw=1)
ax.plot(range(1, 13), era5_shape, color="black", lw=2, label="ERA5-Land")
ax.set_xticks(range(1, 13), list("JFMAMJJASOND"))
ax.set_ylabel("Soil water (0 = driest,\n1 = wettest month)")
ax.set_title("(a) Seasonal cycle", loc="left")

ax = axes[1]
for i, m in enumerate(names):
    a = np.array(acfs[m])
    ax.plot(LAGS, a.mean(axis=0), color=COLOURS[i % 6], lw=1, label=m)
    if len(a) > 5:
        ax.fill_between(LAGS, a.min(axis=0), a.max(axis=0), color=COLOURS[i % 6], alpha=0.15, lw=0)
ax.plot(LAGS, era5_acf, color="black", lw=2, label="ERA5-Land")
ax.axhline(0, color=fs.GREY, lw=0.5)
ax.set_xlabel("Lag (months)")
ax.set_ylabel("Autocorrelation")
ax.set_title("(b) Persistence", loc="left")

ax = axes[2]
for i, m in enumerate(names):
    v = table[table.model == m].longest_event
    ax.scatter(np.full(len(v), i) + np.random.default_rng(i).uniform(-0.15, 0.15, len(v)), v,
               s=10, color=COLOURS[i % 6], alpha=0.8)
ax.axhline(table.iloc[0].longest_event, color="black", lw=1.5, zorder=0)
ax.set_xlim(-0.6, len(names) - 0.4)
ax.set_ylim(0, table.longest_event.max() * 1.25)
ax.text(-0.5, table.iloc[0].longest_event * 0.93, "ERA5-Land", va="top", ha="left", fontsize=7,
        bbox=dict(facecolor="white", edgecolor="none", pad=1))
ax.set_xticks(range(len(names)), [])
ax.set_xlabel("One column per model (colours as in legend)", fontsize=7)
ax.set_ylabel("Longest event (months)")
ax.set_title("(c) Longest drought", loc="left")

handles, labels = axes[1].get_legend_handles_labels()
fig.legend(handles, labels, loc="upper center", ncol=7, bbox_to_anchor=(0.5, 0.0), fontsize=6.5,
           handlelength=1.5, columnspacing=1.0)
fig.text(0.01, -0.09, "Data: ERA5-Land root-zone soil moisture (0–100 cm) and CMIP6 total-column soil moisture (mrso), "
         "German land mean, 1950–2014.\nPersistence and events use monthly z-scores against each dataset's own "
         "1950–2014 climate. Shading: range across CanESM5 members; dots: one run each.",
         fontsize=7, color=fs.GREY, va="top")
OUT_FIG.parent.mkdir(parents=True, exist_ok=True)
fig.savefig(OUT_FIG)
print(f"\nSaved {OUT_TABLE.name} and {OUT_FIG.name}")
