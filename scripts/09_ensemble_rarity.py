"""
09 - How rare is a 2018-2020-like drought, and does warming make it common? (Figure B2)

Observations give only one such event in 75 years - too few to say how often it
can happen. A large ensemble gives many "parallel" climates: CanESM5 has 29 runs,
so a 40-year window holds 29 x 40 = 1,160 simulated years.

Steps
1. Benchmark: the ERA5-Land event that contains January 2019, measured the same
   way as in the models (z-score severity, duration).
2. In every model run, find all events in three 40-year windows:
   past 1951-1990, present 1995-2034, future 2061-2100 (SSP3-7.0).
   Thresholds stay those of 1950-2014, so a drier future shows up as more drought.
3. Return period = simulated years / number of events at least as severe as the
   benchmark. 90% range from resampling the members (bootstrap).
4. Also: share of months in drought per window.

Run:   python scripts/09_ensemble_rarity.py
Needs: outputs of scripts 01 and 07
"""
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
import figstyle as fs
import drought_tools as dt

WINDOWS = {"Past\n1951–90": (1951, 1990), "Present\n1995–2034": (1995, 2034),
           "Future\n2061–2100": (2061, 2100)}
LARGE = "CanESM5"
N_BOOT = 2000
OUT_TABLE = dt.ROOT / "data" / "processed" / "cmip6_rarity_by_window.csv"
OUT_EVENTS = dt.ROOT / "data" / "processed" / "cmip6_events_all_runs.csv"
OUT_FIG = dt.ROOT / "figures" / "B2_ensemble_rarity.png"
rng = np.random.default_rng(42)

# ---- 1. benchmark from ERA5-Land
era5 = dt.load_era5()
era5_ev = dt.events(era5)
bench = era5_ev[(era5_ev.start <= "2019-01-01") & (era5_ev.end >= "2019-01-01")].iloc[0]
print(f"Benchmark (ERA5-Land): {bench.start:%b %Y}-{bench.end:%b %Y}, "
      f"{bench.duration_months} months, severity {bench.severity:.1f} (sum of z)")
print(f"ERA5-Land events 1950-2024 at least that severe: {(era5_ev.severity >= bench.severity).sum()}")

# ---- 2. events in every run and window
models = dt.load_models()
rows, all_events = [], []
for model, member, s in dt.runs(models):
    ev = dt.events(s)
    ev["model"], ev["member"] = model, member
    all_events.append(ev)
    flag = pd.Series(dt.pool(dt.drought_flag(s)), index=s.index)
    for name, (y0, y1) in WINDOWS.items():
        e = ev[(ev.start.dt.year >= y0) & (ev.start.dt.year <= y1)]
        rows.append({"model": model, "member": member, "window": name.replace("\n", " "),
                     "years": y1 - y0 + 1,
                     "n_as_severe": int((e.severity >= bench.severity).sum()),
                     "n_as_long": int((e.duration_months >= bench.duration_months).sum()),
                     "drought_share": flag[(flag.index.year >= y0) & (flag.index.year <= y1)].mean(),
                     "longest_event": e.duration_months.max() if len(e) else 0})
per_run = pd.DataFrame(rows)
pd.concat(all_events).to_csv(OUT_EVENTS, index=False, date_format="%Y-%m")


def return_period(g):
    years, n = g.years.sum(), g.n_as_severe.sum()
    boot = []
    for _ in range(N_BOOT):
        pick = g.sample(len(g), replace=True, random_state=int(rng.integers(1e9)))
        k = pick.n_as_severe.sum()
        boot.append(pick.years.sum() / k if k else np.inf)
    lo, hi = np.percentile(boot, [5, 95])
    return pd.Series({"runs": len(g), "sim_years": years, "events_as_severe": n,
                      "return_period_yr": years / n if n else np.inf,
                      "rp_5pct": lo, "rp_95pct": hi,
                      "events_as_long": g.n_as_long.sum(),
                      "drought_share": g.drought_share.mean(),
                      "mean_longest_event": g.longest_event.mean()})


summary = per_run.groupby(["model", "window"], sort=False).apply(return_period, include_groups=False).reset_index()
summary.to_csv(OUT_TABLE, index=False)
pd.set_option("display.width", 160)
print("\nReturn period of a benchmark-severity event (years; inf = not found):")
print(summary[["model", "window", "runs", "sim_years", "events_as_severe", "return_period_yr",
               "rp_5pct", "rp_95pct", "drought_share"]].round(2).to_string(index=False))

# ---- 3. Figure B2
fs.apply()
fig, axes = plt.subplots(1, 3, figsize=(8.0, 3.0), gridspec_kw={"wspace": 0.45})
big = pd.concat(all_events)
big = big[big.model == LARGE]
labels = list(WINDOWS)

ax = axes[0]
colours = [fs.GREY, fs.BLUE, fs.RED]
for (name, (y0, y1)), c in zip(WINDOWS.items(), colours):
    sev = big[(big.start.dt.year >= y0) & (big.start.dt.year <= y1)].severity
    ax.hist(sev, bins=np.linspace(0, max(big.severity.max(), bench.severity) * 1.05, 30),
            histtype="step", color=c, lw=1.3, label=name.replace("\n", " "))
ax.axvline(bench.severity, color="black", lw=1.2, ls="--")
ax.set_yscale("log")
ax.set_ylim(0.7, ax.get_ylim()[1] * 15)          # free space on top for labels
ax.text(bench.severity, ax.get_ylim()[1] * 0.5, " 2018–20\n ERA5-Land", fontsize=6.5, va="top")
ax.set_xlabel("Event severity (sum of z)")
ax.set_ylabel("Number of events (all runs)")
ax.set_title(f"(a) All events, {LARGE}", loc="left")
ax.legend(fontsize=6, loc="upper right", bbox_to_anchor=(1.02, 0.78), handlelength=1.2)

ax = axes[1]
s_big = summary[summary.model == LARGE]
x = np.arange(len(labels))
rp = s_big.return_period_yr.replace(np.inf, np.nan).values
lo = s_big.rp_5pct.replace(np.inf, np.nan).values
hi = s_big.rp_95pct.replace(np.inf, np.nan).values
ax.bar(x, rp, color=colours, alpha=0.8)
ax.errorbar(x, rp, yerr=[rp - lo, np.where(np.isnan(hi), 0, hi - rp)], fmt="none", ecolor="black", lw=1, capsize=3)
top_y = np.nanmax(np.where(np.isnan(hi), rp, hi))
for i, v in enumerate(rp):
    y = (hi[i] if not np.isnan(hi[i]) else (v if not np.isnan(v) else 0)) + top_y * 0.03
    ax.text(i, y, "none" if np.isnan(v) else f"{v:.0f} yr", ha="center", va="bottom", fontsize=7, fontweight="bold")
ax.set_ylim(0, top_y * 1.15)
ax.set_xticks(x, labels, fontsize=6.5)
ax.set_ylabel("Years between 2018–20-like events")
ax.set_title("(b) Return period", loc="left")

ax = axes[2]
names = summary.model.unique()
for i, m in enumerate(names):
    v = summary[summary.model == m].drought_share.values * 100
    ax.plot(x, v, marker="o", ms=3, lw=1.8 if m == LARGE else 0.9,
            color="black" if m == LARGE else [fs.BLUE, fs.ORANGE, fs.GREEN, fs.RED, fs.PURPLE, "#56B4E9"][i % 6], label=m)
ax.axhline(20, color=fs.GREY, lw=0.5, ls=":")
ax.set_xticks(x, labels, fontsize=6.5)
ax.set_ylabel("Months in drought (%)")
ax.set_title("(c) Months in drought", loc="left")
ax.legend(fontsize=6, ncol=1, loc="upper left")

fig.text(0.01, -0.12, "Data: CMIP6 historical + SSP3-7.0 total-column soil moisture, German land mean; benchmark from ERA5-Land. "
         "Drought: below the 1950–2014 20th percentile per calendar month;\nevents pooled as in Module A. "
         "Return period = simulated years / events at least as severe as 2018–20; error bars: 5–95% bootstrap over runs. "
         "Exploratory, not peer-reviewed.", fontsize=6.5, color=fs.GREY, va="top")
fig.savefig(OUT_FIG)
print(f"\nSaved {OUT_TABLE.name}, {OUT_EVENTS.name}, {OUT_FIG.name}")
