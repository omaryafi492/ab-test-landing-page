"""Static matplotlib charts used in the README."""
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.dates as mdates
import numpy as np

from .style import CONTROL, GRID, INK, NEUTRAL, TREATMENT

OUT_DIR = Path(__file__).resolve().parent.parent / "reports" / "figures"
DPI = 200


def _setup():
    plt.rcParams.update({
        "font.family": "sans-serif", "font.sans-serif": ["Helvetica", "Arial", "DejaVu Sans"],
        "font.size": 11, "axes.titlesize": 13, "axes.titleweight": "bold", "axes.labelsize": 11,
        "axes.edgecolor": NEUTRAL, "axes.labelcolor": INK, "text.color": INK,
        "xtick.color": INK, "ytick.color": INK, "axes.spines.top": False, "axes.spines.right": False,
        "axes.grid": True, "grid.color": GRID, "grid.linewidth": 0.8, "axes.axisbelow": True,
        "figure.dpi": 100, "axes.unicode_minus": False, "savefig.dpi": DPI, "savefig.bbox": "tight",
    })


def _save(fig, name):
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    fig.savefig(OUT_DIR / name, facecolor="white")
    plt.close(fig)


def conversion_by_group(r):
    _setup()
    s = r["summary"]
    fig, ax = plt.subplots(figsize=(7, 4.5))
    labels = ["Old page (control)", "New page (treatment)"]
    rates = s["rate"].values * 100
    err = np.vstack([rates - s["ci_low"].values * 100, s["ci_high"].values * 100 - rates])
    ax.bar(labels, rates, color=[CONTROL, TREATMENT], width=0.5, yerr=err,
           error_kw={"ecolor": INK, "capsize": 6, "elinewidth": 1.4})
    for i, v in enumerate(rates):
        ax.text(i, s["ci_high"].values[i] * 100 + 0.3, f"{v:.2f}%", ha="center", fontweight="bold")
    ax.set_ylim(0, rates.max() + 2)
    ax.set_ylabel("Conversion rate (% of users)")
    ax.set_title("Conversion rate by landing page (95% Wilson interval)")
    ax.grid(axis="x", visible=False)
    _save(fig, "conversion_by_group.png")


def bootstrap_distribution(r):
    _setup()
    b = r["boot"]
    d = b["diffs"] * 100
    fig, ax = plt.subplots(figsize=(7.5, 4.5))
    ax.hist(d, bins=60, color=CONTROL, alpha=0.85, edgecolor="white", linewidth=0.4)
    ax.axvline(0, color=INK, linewidth=1.5, label="No difference")
    ax.axvline(b["ci_low"] * 100, color=TREATMENT, linestyle="--", linewidth=1.5, label="95% interval")
    ax.axvline(b["ci_high"] * 100, color=TREATMENT, linestyle="--", linewidth=1.5)
    ax.set_xlabel("Treatment minus control (percentage points)")
    ax.set_ylabel("Bootstrap resamples (count)")
    ax.set_title("Bootstrap distribution of the difference (10,000 resamples)")
    ax.legend(frameon=False)
    _save(fig, "bootstrap_difference.png")


def daily_trend(r):
    _setup()
    d = r["daily"]
    fig, ax = plt.subplots(figsize=(9, 4.5))
    for g, colour, label in [("control", CONTROL, "Old page (control)"),
                             ("treatment", TREATMENT, "New page (treatment)")]:
        x = d[d["group"] == g]
        ax.plot(x["date"], x["rate"] * 100, color=colour, marker="o", markersize=4, linewidth=1.8, label=label)
    ax.set_ylabel("Daily conversion rate (% of users)")
    ax.set_xlabel("Date (January 2017)")
    ax.set_title("Daily conversion rate by group")
    ax.legend(frameon=False)
    ax.xaxis.set_major_formatter(mdates.DateFormatter("%d %b"))
    ax.xaxis.set_major_locator(mdates.DayLocator(interval=3))
    _save(fig, "daily_trend.png")


def weekly_effects(r):
    _setup()
    w = r["time_model"]["week_effects"]
    fig, ax = plt.subplots(figsize=(7, 4.2))
    x = np.arange(len(w))
    ax.errorbar(x, w["odds_ratio"], yerr=[w["odds_ratio"] - w["ci_low"], w["ci_high"] - w["odds_ratio"]],
                fmt="o", color=TREATMENT, ecolor=TREATMENT, capsize=6, markersize=7, linewidth=1.6)
    ax.axhline(1, color=INK, linewidth=1.2)
    ax.set_xticks(x, [f"Week {i}" for i in w.index])
    ax.set_xlim(-0.5, len(w) - 0.5)
    ax.set_ylabel("Odds ratio, new page vs old page")
    ax.set_title("Treatment effect by test week (95% interval)")
    ax.grid(axis="x", visible=False)
    _save(fig, "weekly_effects.png")


def power_curve(r):
    _setup()
    c, p = r["curve"], r["power"]
    fig, ax = plt.subplots(figsize=(7.5, 4.5))
    ax.plot(c["lift"] * 100, c["power"] * 100, color=CONTROL, linewidth=2)
    ax.axhline(80, color=NEUTRAL, linestyle="--", linewidth=1.2)
    ax.axvline(p["mde_abs"] * 100, color=TREATMENT, linestyle="--", linewidth=1.5,
               label=f"Minimum detectable effect: {p['mde_abs'] * 100:.2f} points")
    ax.scatter([p["lift"] * 100], [p["achieved_power"] * 100], color=TREATMENT, zorder=3,
               label=f"0.5 point lift: {p['achieved_power'] * 100:.1f}% power")
    ax.set_xlabel("True absolute lift in conversion rate (percentage points)")
    ax.set_ylabel("Statistical power (%)")
    ax.set_ylim(0, 102)
    ax.set_title("Power of the test at the actual sample size")
    ax.legend(frameon=False, loc="lower right")
    _save(fig, "power_curve.png")


def build_all(r):
    conversion_by_group(r)
    bootstrap_distribution(r)
    daily_trend(r)
    weekly_effects(r)
    power_curve(r)
