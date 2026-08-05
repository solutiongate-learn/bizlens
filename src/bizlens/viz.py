"""
BizLens visualization helpers — consistent, classroom-friendly charts.

Version: 2.3.5

Best practices encoded here
---------------------------
* Colorblind-friendly default palette (Okabe–Ito inspired).
* Explicit titles that state the analytic claim, not just the chart type.
* Reproducible matplotlib rcParams for notebooks and Colab.
* Prefer annotation of sample size (n) on figures used in teaching materials.
"""

from __future__ import annotations

from typing import Optional, Sequence

import matplotlib.pyplot as plt

# Okabe–Ito-ish palette (colorblind-safe for common classroom projectors)
OKABE_ITO = [
    "#0072B2",  # blue
    "#D55E00",  # vermillion
    "#009E73",  # bluish green
    "#CC79A7",  # reddish purple
    "#F0E442",  # yellow
    "#56B4E9",  # sky blue
    "#E69F00",  # orange
    "#000000",  # black
]


def apply_theme(
    style: str = "seaborn-v0_8-whitegrid",
    figsize: Sequence[float] = (10, 6),
    dpi: int = 130,
    font_family: str = "DejaVu Sans",
) -> None:
    """
    Apply a global matplotlib theme suitable for teaching notebooks.

    Safe to call once at the top of a Colab notebook after importing matplotlib.
    Falls back silently if the named style is unavailable.
    """
    try:
        plt.style.use(style)
    except Exception:
        try:
            plt.style.use("seaborn-whitegrid")
        except Exception:
            pass

    plt.rcParams.update(
        {
            "figure.figsize": list(figsize),
            "figure.dpi": dpi,
            "figure.facecolor": "white",
            "axes.facecolor": "#FAFAFA",
            "axes.titlesize": 14,
            "axes.titleweight": "bold",
            "axes.labelsize": 12,
            "axes.labelweight": "bold",
            "axes.prop_cycle": plt.cycler(color=OKABE_ITO),
            "font.family": font_family,
            "font.size": 11,
            "legend.fontsize": 10,
            "axes.spines.top": False,
            "axes.spines.right": False,
            "axes.grid": True,
            "grid.alpha": 0.35,
        }
    )


def annotate_n(ax, n: int, loc: str = "upper right") -> None:
    """Write sample size on an axes (teaching / reproducibility habit)."""
    ha = "right" if "right" in loc else "left"
    x = 0.98 if "right" in loc else 0.02
    y = 0.98 if "upper" in loc else 0.02
    va = "top" if "upper" in loc else "bottom"
    ax.text(
        x,
        y,
        f"n = {n}",
        transform=ax.transAxes,
        ha=ha,
        va=va,
        fontsize=10,
        color="#333333",
        bbox=dict(boxstyle="round,pad=0.25", facecolor="white", alpha=0.8, edgecolor="#CCCCCC"),
    )


def title_claim(ax, claim: str, subtitle: Optional[str] = None) -> None:
    """
    Set a claim-style title (what the chart shows), optional subtitle for method/units.
    """
    ax.set_title(claim, loc="left", pad=10)
    if subtitle:
        ax.text(
            0.0,
            1.02,
            subtitle,
            transform=ax.transAxes,
            fontsize=9,
            color="#555555",
            ha="left",
            va="bottom",
        )
