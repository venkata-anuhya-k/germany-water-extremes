"""
10 - Why do the models disagree about future drought? Winter refill and drivers (Figure B3)

Script 09 showed a large spread: by 2061-2100 some models spend 60-80% of months in
drought, CanESM5 39%, IPSL almost no change. A quick check suggested winter rain is the
key: models with much wetter winters refill the soil each year. This script tests that.

Part 1 - Failed winter refill
   A multi-year drought needs a winter that does NOT refill the soil.
   "Failed refill" = soil moisture in March is still below the 1950-2014 20th percentile
   for March. Share of failed winters in past, present and future windows.

Part 2 - Rain vs warming (as script 05 in Module A, adapted to the models)
   The models give actual evaporation, which falls when the soil is dry, so it cannot
   be used as a driver. Temperature is used instead as the measure of evaporative demand:
       soil-moisture z = a + b_P * (k-month rain anomaly sum) + b_T * (k-month temperature anomaly mean)
   fitted on 1950-2014 (best k from 1-12 months). The fitted relation then splits the
   change in mean soil moisture, present -> future, into a rain part and a warming part.

Run:   python scripts/10_model_drivers.py
Needs: data/raw/cmip6/*.csv (script 07)
"""
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
import figstyle as fs
import drought_tools as dt

WINDOWS = {"Past\n1951–90": (1951, 1990), "Present\n1995–2034": (1995, 2034),
           "Future\n2061–2100": (2061, 2100)}
PRESENT, FUTURE = (1995, 2034), (2061, 2100)
OUT_TABLE = dt.ROOT / "data" / "processed" / "cmip6_drivers_by_model.csv"
OUT_FIG = dt.ROOT / "figures" / "B3_model_drivers.png"
# label offsets (points) for panel (b), so names do not sit on each other
LABEL_POS = {"UKESM1-0-LL": (-6, -6, "right"), "EC-Earth3": (6, 3, "left"), "MRI-ESM2-0": (6, 0, "left"),
             "MPI-ESM1-2-LR": (6, 0, "left"), "IPSL-CM6A-LR": (0, 9, "center"), "CanESM5": (0, 9, "center")}
COLOURS = {"CanESM5": "black", "EC-Earth3": fs.ORANGE, "IPSL-CM6A-LR": fs.GREEN,
           "MPI-ESM1-2-LR": fs.RED, "MRI-ESM2-0": fs.PURPLE, "UKESM1-0-LL": "#56B4E9"}


def anomaly(s):
    """Anomaly against the 1950-2014 mean of the same calendar month."""
    r = s[(s.index.year >= dt.REF[0]) & (s.index.year <= dt.REF[1])]
    return s - r.groupby(r.index.month).mean().reindex(s.index.month).values


def window_mean(s, w):
    return s[(s.index.year >= w[0]) & (s.index.year <= w[1])].mean()


def failed_refill(sm):
    """Per winter (labelled by the year of its March): True if March is below the
    1950-2014 20th percentile for March."""
    march = sm[sm.index.month == 3]
    ref = march[(march.index.year >= dt.REF[0]) & (march.index.year <= dt.REF[1])]
    return pd.Series(march.values < ref.quantile(dt.Q), index=march.index.year)


def driver_fit(g):
    """Best k-month regression of soil-moisture z on rain sums and temperature means."""
    z = dt.standardise(g["mrso"])
    p, t = anomaly(g["pr"]), anomaly(g["tas"])
    best = None
    for k in range(1, 13):
        d = pd.DataFrame({"z": z, "P": p.rolling(k).sum(), "Tm": t.rolling(k).mean()}).dropna()
        fit_part = d[(d.index.year >= dt.REF[0]) & (d.index.year <= dt.REF[1])]
        X = np.column_stack([np.ones(len(fit_part)), fit_part.P, fit_part.Tm])
        coef, *_ = np.linalg.lstsq(X, fit_part.z, rcond=None)
        res = fit_part.z - X @ coef
        r2 = 1 - (res ** 2).sum() / ((fit_part.z - fit_part.z.mean()) ** 2).sum()
        if best is None or r2 > best[0]:
            best = (r2, k, coef, d)
    r2, k, coef, d = best
    rain = coef[1] * d.P
    warm = coef[2] * d.Tm
    return {"k": k, "r2": r2, "b_P": coef[1], "b_T": coef[2],
            "dz_actual": window_mean(d.z, FUTURE) - window_mean(d.z, PRESENT),
            "dz_rain": window_mean(rain, FUTURE) - window_mean(rain, PRESENT),
            "dz_warming": window_mean(warm, FUTURE) - window_mean(warm, PRESENT)}


def seasonal_change(g, months):
    s = g["pr"][g.index.month.isin(months)]
    return 100 * (window_mean(s, FUTURE) / window_mean(s, PRESENT) - 1)


rows = []
models = dt.load_models()
for (model, member), g in models.groupby(["model", "member"]):
    g = g.set_index("date").sort_index()
    fr = failed_refill(g["mrso"])
    flag = pd.Series(dt.pool(dt.drought_flag(g["mrso"])), index=g.index)
    row = {"model": model, "member": member,
           "winter_rain_change_pct": seasonal_change(g, [10, 11, 12, 1, 2, 3]),
           "summer_rain_change_pct": seasonal_change(g, [4, 5, 6, 7, 8, 9]),
           "warming_C": window_mean(g["tas"], FUTURE) - window_mean(g["tas"], PRESENT),
           "drought_months_change_pp": 100 * (window_mean(flag, FUTURE) - window_mean(flag, PRESENT))}
    for name, (y0, y1) in WINDOWS.items():
        key = name.split("\n")[0].lower()
        row[f"failed_refill_{key}_pct"] = 100 * fr[(fr.index >= y0 + 1) & (fr.index <= y1)].mean()
    row.update(driver_fit(g))
    rows.append(row)

per_run = pd.DataFrame(rows)
per_model = per_run.drop(columns="member").groupby("model").mean().round(2)
per_model["runs"] = per_run.groupby("model").size()
per_model.to_csv(OUT_TABLE)
pd.set_option("display.width", 200)
print("Per model (mean over runs), present 1995-2034 -> future 2061-2100:\n")
print(per_model[["runs", "winter_rain_change_pct", "summer_rain_change_pct", "warming_C",
                 "failed_refill_past_pct", "failed_refill_present_pct", "failed_refill_future_pct",
                 "drought_months_change_pp"]].to_string())
print("\nDriver split of the change in mean soil-moisture z (fitted 1950-2014):\n")
print(per_model[["k", "r2", "dz_actual", "dz_rain", "dz_warming"]].to_string())
r = np.corrcoef(per_model.winter_rain_change_pct, per_model.failed_refill_future_pct
                - per_model.failed_refill_present_pct)[0, 1]
print(f"\nAcross the {len(per_model)} models: correlation between winter-rain change and "
      f"change in failed-refill winters r = {r:.2f}")

# ---- Figure B3
fs.apply()
fig, axes = plt.subplots(1, 3, figsize=(8.4, 3.0), gridspec_kw={"wspace": 0.6})
names = list(per_model.index)
labels = list(WINDOWS)
x = np.arange(len(labels))

ax = axes[0]
for m in names:
    v = [per_model.loc[m, f"failed_refill_{l.split(chr(10))[0].lower()}_pct"] for l in labels]
    ax.plot(x, v, marker="o", ms=3, lw=1.8 if m == "CanESM5" else 1.0, color=COLOURS.get(m, fs.GREY), label=m)
ax.axhline(20, color=fs.GREY, lw=0.5, ls=":")
ax.set_xticks(x, labels, fontsize=6.5)
ax.set_ylabel("Winters that fail to refill (%)")
ax.set_title("(a) Failed winter refill", loc="left")
ax.legend(fontsize=6, loc="upper left")

ax = axes[1]
dfail = per_model.failed_refill_future_pct - per_model.failed_refill_present_pct
for m in names:
    ax.scatter(per_model.loc[m, "winter_rain_change_pct"], dfail[m], s=28, color=COLOURS.get(m, fs.GREY), zorder=3)
    dx, dy, ha = LABEL_POS.get(m, (5, 4, "left"))
    ax.annotate(m.split("-")[0], (per_model.loc[m, "winter_rain_change_pct"], dfail[m]),
                xytext=(dx, dy), textcoords="offset points", fontsize=6.5, ha=ha, va="center")
ax.axhline(0, color=fs.GREY, lw=0.5)
ax.set_xlabel("Change in winter rain (%)")
ax.set_ylabel("Change in failed refill\n(percentage points)")
ax.set_title("(b) Winter rain vs refill", loc="left")
ax.set_xlim(per_model.winter_rain_change_pct.min() - 3, per_model.winter_rain_change_pct.max() + 3)
ax.set_ylim(dfail.min() - 8, dfail.max() + 8)
ax.text(0.04, 0.05, f"r = {r:.2f}, {len(per_model)} models", transform=ax.transAxes, ha="left", va="bottom", fontsize=7)

ax = axes[2]
xi = np.arange(len(names))
ax.bar(xi - 0.2, per_model.dz_rain, width=0.4, color=fs.BLUE, label="Rain change")
ax.bar(xi + 0.2, per_model.dz_warming, width=0.4, color=fs.RED, label="Warming")
ax.scatter(xi, per_model.dz_actual, color="black", s=14, zorder=3, label="Actual change")
ax.axhline(0, color="black", lw=0.6)
ax.set_xticks(xi, [m.split("-")[0] for m in names], rotation=45, ha="right", fontsize=6.5)
ax.set_ylabel("Change in soil moisture (z)")
ax.set_title("(c) Rain vs warming", loc="left")
ax.legend(fontsize=6, loc="upper right")
ax.set_ylim(min(per_model.dz_warming.min(), per_model.dz_actual.min()) - 0.15, max(per_model.dz_rain.max(), 0) + 0.6)

fig.text(0.01, -0.14, "Data: CMIP6 historical + SSP3-7.0, German land mean; CanESM5 = mean of 29 runs, others 3 runs. Failed refill: March soil "
         "moisture below the 1950–2014 March 20th percentile.\nWinter = Oct–Mar. (b), (c): present 1995–2034 → future 2061–2100. "
         "(c): linear regression on rain sums and temperature means fitted 1950–2014; rain and temperature are correlated,\n"
         "so the split is approximate. Exploratory, not peer-reviewed.", fontsize=6.3, color=fs.GREY, va="top")
OUT_FIG.parent.mkdir(parents=True, exist_ok=True)
fig.savefig(OUT_FIG)
print(f"\nSaved {OUT_TABLE.name} and {OUT_FIG.name}")
