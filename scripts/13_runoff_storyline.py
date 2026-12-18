"""
13 - Same rain, different soil: how much did the soil state change the runoff? (Figure B5)

A simple storyline with the SCS curve-number method (USDA), widely used for small
catchments:
    S = 25400 / CN - 254            (mm, how much water the catchment can still take)
    Q = (P - 0.2 S)^2 / (P + 0.8 S)  for P > 0.2 S, else 0   (direct runoff, mm)
CN (curve number) rises when the soil is wetter. The method has three soil states
(antecedent moisture conditions, AMC):
    I dry, II normal, III wet;  CN_I = CN / (2.281 - 0.01281 CN), CN_III = CN / (0.427 + 0.00573 CN)
and classically sorts them by rain in the 5 days before (growing season: < 36 mm dry,
36-53 mm normal, > 53 mm wet). That rule ignores the weeks before, so here the soil
state "as in reality" comes from the ERA5-Land root-zone soil moisture on the day before
the flood (script 12): below the 33rd percentile dry, 33rd-67th normal, above 67th wet.
The 5-day rule is printed for comparison.

Storyline: each event's observed rain (highest gauge, 3-day total) falls on dry, normal
and wet soil; which state applied in reality comes from the ERA5-Land soil moisture.

IMPORTANT: CN_II = 75 is an ILLUSTRATIVE value for mixed farmland/forest on loamy soils,
not calibrated for these catchments. The figure shows how much the soil state can
change runoff, not the real runoff of these floods.

Run:   python scripts/13_runoff_storyline.py
Needs: data/processed/flood_antecedent_conditions.csv (script 12)
"""
from pathlib import Path
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
import figstyle as fs

ROOT = Path(__file__).resolve().parents[1]
IN = ROOT / "data" / "processed" / "flood_antecedent_conditions.csv"
OUT_TABLE = ROOT / "data" / "processed" / "flood_runoff_storyline.csv"
OUT_FIG = ROOT / "figures" / "B5_runoff_storyline.png"
CN_II = 75
LABELS = {"Braunsbach_2016": "Braunsbach 2016", "Simbach_2016": "Simbach 2016", "Ahr_2021": "Ahr 2021"}


def cn(amc):
    return {"dry": CN_II / (2.281 - 0.01281 * CN_II), "normal": CN_II,
            "wet": CN_II / (0.427 + 0.00573 * CN_II)}[amc]


def runoff(p, curve_number):
    s = 25400 / curve_number - 254
    p = np.asarray(p, dtype=float)
    return np.where(p > 0.2 * s, (p - 0.2 * s) ** 2 / (p + 0.8 * s), 0.0)


def amc_5d_rule(rain_5d):
    return "dry" if rain_5d < 36 else ("normal" if rain_5d <= 53 else "wet")


def amc_soil(pct):
    return "dry" if pct < 33 else ("normal" if pct <= 67 else "wet")


t = pd.read_csv(IN)
t["rain_used_mm"] = t.event_rain_3d_gauge_max_mm.fillna(t.event_rain_3d_era5land_mm)
t["amc_actual"] = t.sm_day_before_pct.apply(amc_soil)
t["amc_5d_rule"] = t.rain_5d_mm.apply(amc_5d_rule)
for amc in ["dry", "normal", "wet"]:
    t[f"runoff_{amc}_mm"] = runoff(t.rain_used_mm, cn(amc)).round(1)
t["wet_vs_dry_factor"] = (t.runoff_wet_mm / t.runoff_dry_mm.replace(0, np.nan)).round(1)
out = t[["event", "rain_used_mm", "sm_day_before_pct", "amc_actual", "rain_5d_mm", "amc_5d_rule", "runoff_dry_mm", "runoff_normal_mm",
         "runoff_wet_mm", "wet_vs_dry_factor"]]
out.to_csv(OUT_TABLE, index=False)
pd.set_option("display.width", 200)
print(f"CN (normal) = {CN_II}; dry {cn('dry'):.0f}, wet {cn('wet'):.0f}  (illustrative, not calibrated)\n")
print(out.to_string(index=False))

# ---- Figure B5
fs.apply()
fig, axes = plt.subplots(1, 2, figsize=(7.6, 3.0), gridspec_kw={"wspace": 0.35})
colours = {"dry": fs.ORANGE, "normal": fs.GREY, "wet": fs.BLUE}

ax = axes[0]
p = np.linspace(0, max(200, t.rain_used_mm.max() * 1.1), 200)
for amc, c in colours.items():
    ax.plot(p, runoff(p, cn(amc)), color=c, lw=1.6, label=f"{amc} soil (CN {cn(amc):.0f})")
for i, (_, r) in enumerate(t.sort_values("rain_used_mm").iterrows()):
    ax.axvline(r.rain_used_mm, color="black", lw=0.6, ls=":")
    ax.text(r.rain_used_mm + 2, p.max() * (0.30 - 0.08 * i), LABELS[r.event], fontsize=6.3,
            bbox=dict(facecolor="white", edgecolor="none", pad=0.5))
ax.plot([0, p.max()], [0, p.max()], color=fs.GREY, lw=0.5, ls="--")
ax.set_xlabel("Rain (mm)")
ax.set_ylabel("Direct runoff (mm)")
ax.set_title("(a) Runoff from the same rain", loc="left")
ax.legend(fontsize=6.5, loc="upper left")

ax = axes[1]
x = np.arange(len(t))
for i, (amc, c) in enumerate(colours.items()):
    ax.bar(x + (i - 1) * 0.27, t[f"runoff_{amc}_mm"], width=0.27, color=c, label=f"{amc} soil")
for j, r in t.iterrows():
    k = ["dry", "normal", "wet"].index(r.amc_actual)
    ax.annotate("as in\nreality", (j + (k - 1) * 0.27, r[f"runoff_{r.amc_actual}_mm"]),
                xytext=(0, 4), textcoords="offset points", ha="center", fontsize=6)
ax.set_xticks(x, [LABELS[e] for e in t.event], fontsize=7)
ax.set_ylabel("Direct runoff (mm)")
ax.set_ylim(0, t[["runoff_dry_mm", "runoff_normal_mm", "runoff_wet_mm"]].max().max() * 1.3)
ax.set_title("(b) Event rain on dry, normal, wet soil", loc="left")
ax.legend(fontsize=6.5, loc="upper left")

fig.text(0.01, -0.08, f"SCS curve-number method with an illustrative CN = {CN_II} (normal soil), not calibrated for these catchments. "
         "Rain: highest DWD gauge, 3 days around the flood.\n\"As in reality\": soil state from ERA5-Land root-zone soil moisture the day before "
         "(percentile vs 1991–2024: < 33 dry, 33–67 normal, > 67 wet). Storyline, not a runoff model of the actual floods.",
         fontsize=6.3, color=fs.GREY, va="top")
fig.savefig(OUT_FIG)
print(f"\nSaved {OUT_TABLE.name} and {OUT_FIG.name}")
