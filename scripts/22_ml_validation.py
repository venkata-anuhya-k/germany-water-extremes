"""
22 - Module D: does the soil-moisture model still work when the climate shifts?
     Random split vs time split, linear model vs random forest (German mean).

What it does
1. Reads the input table from script 21.
2. Trains two models on the same inputs:
   - linear regression (inputs standardised)
   - random forest (500 trees, at least 5 months per leaf)
3. Scores each model three ways:
   a. Random 10-fold split: months mixed at random. Common, but misleading for time series,
      because neighbouring months are almost the same and end up in both training and test.
   b. Time split: train on 1951-1999, test on 2000-2024 (the warmer, drier period).
   c. Rolling forward test: train on everything before a decade, test on that decade
      (1980s, 1990s, 2000s, 2010s, 2020-2024).
4. Reports RMSE, R2 and bias for each case, and separately for the 2018-2020 drought.
5. Repeats the time split with last month's soil moisture added ("with persistence"),
   to show how much of the skill then comes from soil moisture simply changing slowly.
6. Saves the skill table, the test-period predictions, and Figures D1 and D2.

Scores: RMSE in m3/m3 (lower is better); R2 (1 = perfect, 0 = no better than the mean of the
test period); bias = mean(predicted - observed), negative = model too dry.

Run from the project folder:  python scripts/22_ml_validation.py
"""
from pathlib import Path
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
import matplotlib.dates as mdates
from sklearn.linear_model import LinearRegression
from sklearn.ensemble import RandomForestRegressor
from sklearn.preprocessing import StandardScaler
from sklearn.pipeline import make_pipeline
from sklearn.model_selection import KFold
from sklearn.metrics import mean_squared_error, r2_score
import figstyle as fs

ROOT = Path(__file__).resolve().parents[1]
IN_TABLE = ROOT / "data" / "processed" / "ml_features_germany_monthly.csv"
OUT_SKILL = ROOT / "data" / "processed" / "ml_skill_germany.csv"
OUT_PRED = ROOT / "data" / "processed" / "ml_predictions_2000_2024.csv"
FIG_D1 = ROOT / "figures" / "D1_ml_skill_random_vs_time_split.png"
FIG_D2 = ROOT / "figures" / "D2_ml_predicted_vs_observed_2000_2024.png"
SEED = 42

df = pd.read_csv(IN_TABLE, parse_dates=["date"]).set_index("date")
TARGET = "target_sm_anom"
FEATURES = [c for c in df.columns if c not in (TARGET, "sm_lag1")]
y = df[TARGET]


def models():
    return {
        "Linear": make_pipeline(StandardScaler(), LinearRegression()),
        "Random forest": RandomForestRegressor(n_estimators=500, min_samples_leaf=5,
                                               n_jobs=-1, random_state=SEED),
    }


def scores(obs, pred):
    return {"rmse": float(np.sqrt(mean_squared_error(obs, pred))),
            "r2": float(r2_score(obs, pred)),
            "bias": float(np.mean(pred - obs)), "n": int(len(obs))}


rows, preds = [], {}

for name in models():
    # a. Random 10-fold split
    pred = pd.Series(index=df.index, dtype=float)
    for tr, te in KFold(10, shuffle=True, random_state=SEED).split(df):
        m = models()[name].fit(df.iloc[tr][FEATURES], y.iloc[tr])
        pred.iloc[te] = m.predict(df.iloc[te][FEATURES])
    rows.append({"model": name, "scheme": "Random 10-fold", "period": "1951-2024", **scores(y, pred)})

    # b. Time split 1951-1999 -> 2000-2024
    tr, te = df.index.year <= 1999, df.index.year >= 2000
    m = models()[name].fit(df.loc[tr, FEATURES], y[tr])
    p = pd.Series(m.predict(df.loc[te, FEATURES]), index=df.index[te])
    preds[name] = p
    rows.append({"model": name, "scheme": "Time split", "period": "2000-2024", **scores(y[te], p)})
    d = (p.index >= "2018-01-01") & (p.index <= "2020-12-31")
    rows.append({"model": name, "scheme": "Time split", "period": "2018-2020", **scores(y[te][d], p[d])})

    # c. Rolling forward test by decade
    for start, end in [(1980, 1989), (1990, 1999), (2000, 2009), (2010, 2019), (2020, 2024)]:
        tr, te = df.index.year < start, (df.index.year >= start) & (df.index.year <= end)
        m = models()[name].fit(df.loc[tr, FEATURES], y[tr])
        rows.append({"model": name, "scheme": "Rolling forward", "period": f"{start}-{end}",
                     **scores(y[te], m.predict(df.loc[te, FEATURES]))})

    # 5. Time split with persistence (last month's soil moisture added)
    tr, te = df.index.year <= 1999, df.index.year >= 2000
    feats = FEATURES + ["sm_lag1"]
    m = models()[name].fit(df.loc[tr, feats], y[tr])
    rows.append({"model": name, "scheme": "Time split + persistence", "period": "2000-2024",
                 **scores(y[te], m.predict(df.loc[te, feats]))})

skill = pd.DataFrame(rows)
OUT_SKILL.parent.mkdir(parents=True, exist_ok=True)
skill.round(5).to_csv(OUT_SKILL, index=False)
pred_out = pd.DataFrame({"observed": y[y.index.year >= 2000], **{f"pred_{k.lower().replace(' ', '_')}": v for k, v in preds.items()}})
pred_out.to_csv(OUT_PRED)

# Console summary
pd.set_option("display.width", 120)
print(skill.pivot_table(index=["scheme", "period"], columns="model", values="rmse").round(4).to_string())
print()
print(skill.pivot_table(index=["scheme", "period"], columns="model", values="r2").round(2).to_string())
train_min = y[y.index.year <= 1999].min()
for k, v in preds.items():
    print(f"{k}: lowest prediction 2000-2024 {v.min():+.4f}; observed lowest {y[y.index.year >= 2000].min():+.4f}; "
          f"driest training month {train_min:+.4f} m3/m3")

# ---------- Figure D1: skill by validation scheme ----------
fs.apply()
fs.report()
fig, axes = plt.subplots(1, 2, figsize=(6.3, 3.0))
cols = {"Linear": fs.BLUE, "Random forest": fs.ORANGE}
sel = [("Random 10-fold", "1951-2024", "Random\nsplit"),
       ("Time split", "2000-2024", "Test\n2000-2024"),
       ("Time split", "2018-2020", "Test\n2018-2020")]
x = np.arange(len(sel))
for i, (metric, lab) in enumerate([("rmse", "RMSE (m³/m³, lower is better)"), ("r2", "R² (higher is better)")]):
    ax = axes[i]
    for j, name in enumerate(cols):
        vals = [skill.query("model == @name and scheme == @s and period == @p")[metric].iloc[0] for s, p, _ in sel]
        ax.bar(x + (j - 0.5) * 0.36, vals, 0.36, color=cols[name], label=name)
    ax.set_xticks(x, [l for _, _, l in sel], fontsize=9)
    ax.set_ylabel(lab)
    ax.axhline(0, color="k", lw=0.6)
    fs.panel_label(ax, "ab"[i])
axes[0].legend(loc="upper left")
fig.tight_layout()
FIG_D1.parent.mkdir(parents=True, exist_ok=True)
fig.savefig(FIG_D1)

# ---------- Figure D2: predicted vs observed 2000-2024 ----------
fig, ax = plt.subplots(figsize=(6.3, 3.2))
obs = y[y.index.year >= 2000]
ax.axvspan(pd.Timestamp("2018-01-01"), pd.Timestamp("2020-12-31"), color=fs.DROUGHT_SHADE, alpha=0.18, lw=0)
ax.plot(obs.index, obs, color="k", lw=1.1, label="Observed (ERA5-Land)")
for name, p in preds.items():
    ax.plot(p.index, p, color=cols[name], lw=0.9, label=f"{name} (trained 1951-1999)")
ax.axhline(train_min, color=fs.GREY, ls="--", lw=0.7)
ax.text(pd.Timestamp("2009-01-01"), train_min, "driest month in training (1951-1999)", color=fs.GREY, fontsize=8.5, va="bottom")
ax.axhline(0, color="k", lw=0.4)
ax.set_ylabel("Root-zone soil moisture\nanomaly (m³/m³)")
ax.xaxis.set_major_locator(mdates.YearLocator(4))
ax.xaxis.set_major_formatter(mdates.DateFormatter("%Y"))
ax.set_ylim(train_min - 0.012, None)
ax.legend(loc="upper left", bbox_to_anchor=(0, -0.12), ncol=2)
fig.tight_layout()
fig.savefig(FIG_D2)
print(f"Saved: {OUT_SKILL.relative_to(ROOT)}, {OUT_PRED.relative_to(ROOT)}, {FIG_D1.name}, {FIG_D2.name}")
