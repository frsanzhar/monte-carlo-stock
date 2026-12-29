"""Plots for the 2026 study."""
import calendar

from comparison import NAMES, price_panels
from figures import INK, TEAL, RUST, save
from holdout import TICKERS, paired, period, read, score_rows, select

import matplotlib.pyplot as plt
import numpy as np


def monthly_differences(rows, selected):
    changes = paired(rows, selected)["by_month"]
    y = -100*np.array(list(changes.values()))
    x = np.arange(len(y))
    fig, ax = plt.subplots(figsize=(8, 2.55))
    fig.subplots_adjust(left=.07, right=.99, top=.91, bottom=.16)
    ax.axhline(0, color=INK, lw=.9)
    bars = ax.bar(x, y, width=.65, color=[TEAL if v > 0 else RUST for v in y])
    ax.bar_label(bars, labels=[f"{v:+.2f}" for v in y], padding=3, fontsize=9)
    ax.set_xticks(x, [calendar.month_abbr[int(k[5:7])] for k in changes])
    ax.set_yticks([-.4, -.2, 0, .2, .4, .6])
    ax.set_ylim(-.52, .72)
    ax.grid(axis="y", color="#DBE5E7", lw=.65)
    ax.set_axisbelow(True)
    ax.margins(x=.015)
    save(fig, "monthly-gains.png")


def stock_effect(rows, selected):
    scores = {(s["ticker"], s["model"]): s["mape"] for s in score_rows(rows)
              if s["period"] == "monthly"}
    fig, ax = plt.subplots(figsize=(8, 3))
    fig.subplots_adjust(left=.15, right=.975, top=.82, bottom=.13)
    for j, t in enumerate(TICKERS):
        x, y = [100*scores[t, m] for m in ("gaussian", selected)]
        ax.plot([x, y], [j, j], lw=2.5, color="#A4B4BC", zorder=1)
        ax.scatter(x, j, color=INK, s=52, label=None if j else "Gaussian", zorder=2)
        ax.scatter(y, j, color=TEAL, s=32, marker="D", label=None if j else "Pooled GARCH", zorder=3)
        ax.text(11, j, f"{x-y:+.3f}", color=TEAL if x>y else RUST, ha="left", va="center", weight="bold")
    ax.set_yticks(range(6), NAMES)
    ax.set_xticks(range(4,11), [str(i)+"%" for i in range(4,11)])
    ax.set_ylim(5.5,-.5)
    ax.set_xlim(3.7,11.9)
    ax.grid(axis="x", color="#DBE5E7", lw=.65)
    ax.set_axisbelow(True)
    ax.text(11.35, -.92, "Gain (pp)", fontsize=9.5, ha="center", weight="bold")
    ax.legend(loc="lower center", bbox_to_anchor=(.4,.99), frameon=False, ncol=2)
    save(fig, "by-stock.png")


if __name__ == "__main__":
    sample = read("holdout.csv")
    selected, _ = select(read("development.csv"))
    price_panels([r for r in sample if r["model"] == selected and period(r) == "monthly"],
                 "prices-2026.png")
    stock_effect(sample, selected)
    monthly_differences(sample, selected)
