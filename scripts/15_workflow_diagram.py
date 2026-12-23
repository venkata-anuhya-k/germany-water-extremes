"""
15 - Workflow of the analysis: from the data sources to the results (Figure 3-1 in the report).

What it does
Draws one diagram with three rows, one per module: A (2018-2020 drought), B1 (climate models),
B2 (flash floods). Each row reads left to right: data -> processing steps -> results sections of
the report. No data are read; the boxes describe what scripts 01-13 do.

Run from the project folder:  python scripts/15_workflow_diagram.py
"""
from pathlib import Path
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch
import figstyle as fs

ROOT = Path(__file__).resolve().parents[1]
OUT_FIG = ROOT / "figures" / "A00_workflow.png"

# One row per module: title, colour, data, processing steps, results, scripts
ROWS = [
    dict(title="Module A: the 2018–2020 drought", colour=fs.ORANGE,
         data="ERA5-Land monthly\n1950–2024, 0.1°\n\nGRACE / GRACE-FO\n2002–2024",
         steps=["Anomalies and\ndrought months\n(< 20th\npercentile)",
                "Storage\nbelow 1 m\n(GRACE minus\nroot zone)",
                "Rain vs\nevaporation\n(regression)"],
         results="4.1  Drought in\n       space, time\n       and storage\n4.2  Drivers",
         scripts="scripts 01–05"),
    dict(title="Module B1: climate models", colour=fs.GREEN,
         data="CMIP6: 6 models,\n44 runs, 1950–2100\n(historical +\nSSP3-7.0)\nERA5-Land as\nreference",
         steps=["Evaluation\n1950–2014\n(z-scores)",
                "Return period\nof a 2018–19-\nlike drought",
                "Rain vs\nwarming\n(refill,\nregression)"],
         results="4.3  Model\n       evaluation\n       and rarity\n4.4  Rain versus\n       warming",
         scripts="scripts 06–10"),
    dict(title="Module B2: flash floods", colour=fs.BLUE,
         data="ERA5-Land daily\n1991–2024\n\nDWD rain\ngauges (37)",
         steps=["Soil moisture\nand rain\nbefore each\nflood",
                "Event rain:\nreanalysis\nvs gauges",
                "Curve-number\nstoryline\n(dry / normal\n/ wet)"],
         results="4.5  Before the\n       floods\n4.6  Runoff\n       storyline",
         scripts="scripts 11–13"),
]

fs.apply()
fig, ax = plt.subplots(figsize=(6.3, 4.0))
ax.set_xlim(-0.15, 10.05)
ax.set_ylim(0.55, 9.9)
ax.axis("off")

X_DATA, W_DATA = 0.0, 2.0
X_STEP, W_STEP, GAP = 2.35, 1.65, 0.22
X_RES, W_RES = 8.0, 1.9
ROW_H, ROW_GAP, TOP = 2.6, 0.35, 9.2


def box(x, y, w, h, text, fc, ec, fontsize=7.2, ha="center", lw=1.2):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.02,rounding_size=0.1",
                                fc=fc, ec=ec, lw=lw))
    tx = x + w / 2 if ha == "center" else x + 0.12
    ax.text(tx, y + h / 2, text, ha=ha, va="center", fontsize=fontsize)


def arrow(x0, x1, y, colour):
    ax.annotate("", xy=(x1, y), xytext=(x0, y),
                arrowprops=dict(arrowstyle="-|>", lw=1.2, color=colour, shrinkA=0, shrinkB=0))


# Column headings
for x, w, t in [(X_DATA, W_DATA, "Data"), (X_STEP, 3 * W_STEP + 2 * GAP, "Processing"), (X_RES, W_RES, "Results")]:
    ax.text(x + w / 2, TOP + 0.45, t, ha="center", fontsize=9, fontweight="bold")

for i, r in enumerate(ROWS):
    y_top = TOP - i * (ROW_H + ROW_GAP)
    y0 = y_top - ROW_H
    c = r["colour"]
    # light band behind the row
    ax.add_patch(FancyBboxPatch((-0.1, y0 - 0.05), 10.1, ROW_H + 0.1, boxstyle="round,pad=0,rounding_size=0.15",
                                fc=c, ec="none", alpha=0.07))
    ax.text(X_STEP, y_top - 0.32, r["title"], fontsize=8, fontweight="bold", color=c)
    ax.text(X_RES + W_RES, y_top - 0.32, r["scripts"], fontsize=7, color=fs.GREY, ha="right")
    by, bh = y0 + 0.2, ROW_H - 0.75                       # box area below the row title
    mid = by + bh / 2
    box(X_DATA, by, W_DATA, bh, r["data"], "#F2F2F2", fs.GREY)
    for j, s in enumerate(r["steps"]):
        xs = X_STEP + j * (W_STEP + GAP)
        box(xs, by, W_STEP, bh, s, "white", c, fontsize=7)
    box(X_RES, by, W_RES, bh, r["results"], "white", c, fontsize=7.2, ha="left", lw=1.8)
    arrow(X_DATA + W_DATA + 0.04, X_STEP - 0.04, mid, c)
    for j in range(2):
        xe = X_STEP + (j + 1) * W_STEP + j * GAP
        arrow(xe + 0.0, xe + GAP, mid, c)
    arrow(X_STEP + 3 * W_STEP + 2 * GAP + 0.04, X_RES - 0.04, mid, c)

fig.tight_layout(pad=0.2)
OUT_FIG.parent.mkdir(parents=True, exist_ok=True)
fig.savefig(OUT_FIG)
print(f"Saved {OUT_FIG}")
