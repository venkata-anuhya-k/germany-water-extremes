"""Shared figure style for all project figures (one look across the report)."""
import matplotlib as mpl

# Colour-blind-safe colours (Okabe-Ito) and fixed colour scales
BLUE, ORANGE, GREEN, RED, PURPLE, GREY = "#0072B2", "#E69F00", "#009E73", "#D55E00", "#CC79A7", "#7F7F7F"
DROUGHT_SHADE = "#E69F00"          # drought months
ANOMALY_CMAP = "BrBG"              # diverging, centred on zero (brown = dry, green = wet)
PERCENTILE_CMAP = "YlOrBr_r"       # sequential for percentiles (dark = driest)


def apply():
    mpl.rcParams.update({
        "figure.dpi": 150, "savefig.dpi": 300, "savefig.bbox": "tight",
        "font.family": "DejaVu Sans", "font.size": 8.5,
        "axes.titlesize": 9, "axes.titleweight": "bold", "axes.labelsize": 8.5,
        "axes.spines.top": False, "axes.spines.right": False,
        "axes.grid": True, "grid.alpha": 0.25, "grid.linewidth": 0.5,
        "legend.frameon": False, "legend.fontsize": 7.5,
        "xtick.labelsize": 8, "ytick.labelsize": 8,
    })


def panel_label(ax, letter):
    """Journal-style (a), (b), (c) label in the top-left corner."""
    ax.text(-0.06, 1.04, f"({letter})", transform=ax.transAxes, fontweight="bold", fontsize=9, va="bottom")
