"""Create price comparisons for the six-stock study from the archived forecasts."""
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.ticker import MaxNLocator, PercentFormatter
import numpy as np

from backtest import TICKERS, read_rows, scores
from figures import INK, TEAL, save

PALE = "#D9EFEB"
NAMES = ["Amazon", "Apple", "Nvidia", "JPMorgan", "Exxon Mobil", "Coca-Cola"]


def monthly(rows):
    months = [r for r in rows if r["model"] == "gaussian" and r["horizon"] == "month"
              and r["target"].startswith("2025")]
    price_panels(months, "monthly.png")


def price_panels(rows, filename):
    fig, axes = plt.subplots(2, 3, figsize=(9, 5))
    fig.subplots_adjust(left=.067, right=.98, bottom=.095, top=.81, wspace=.32, hspace=.45)
    for ax, ticker, label in zip(axes.flat, TICKERS, NAMES):
        sample = [r for r in rows if r["ticker"] == ticker]
        x = np.arange(1, len(sample)+1)
        low, high, median, actual = np.array([[r[k] for k in ("p05", "p95", "median", "actual")]
                                              for r in sample]).T
        ax.fill_between(x, low, high, color=PALE, label="90% interval")
        ax.plot(x, median, ls="--", color=TEAL, lw=1.7, label="Forecast median")
        ax.plot(x, actual, "o-", color=INK, ms=3.5, lw=1.65, label="Actual close")
        ax.set_title(label, loc="left", weight="bold", fontsize=11.5, color=INK)
        if len(x) == 12:
            ax.set_xticks([1, 4, 7, 10, 12], ["Jan", "Apr", "Jul", "Oct", "Dec"])
        else:
            ax.set_xticks([1, 4, 7, 9, 11], ["Jan", "Apr", "Jul", "Sep", "Nov"])
        ax.yaxis.set_major_locator(MaxNLocator(4))
        ax.yaxis.set_major_formatter("${x:.0f}")
        ax.tick_params(labelsize=9)
        ax.set_xlim(.8, len(x)+.2)
        ax.grid(axis="y", color="#E2E9EB", lw=.65)
        ax.set_axisbelow(True)
    handles, labels = ax.get_legend_handles_labels()
    fig.legend(handles[::-1], labels[::-1], ncol=3, loc="upper center", frameon=False)
    save(fig, filename)


def yearly(rows):
    fig, ax = plt.subplots(figsize=(8, 3.25))
    fig.subplots_adjust(left=.08, right=.985, top=.80, bottom=.13)
    x = np.arange(6)
    for m, shift, color, name in [("unchanged", -.20, "#93A7B4", "Unchanged price"),
                                   ("gaussian", .20, TEAL, "Gaussian median")]:
        errors = [s["mape"] for s in scores(rows) if s["horizon"]=="year" and s["model"]==m
                  and s["ticker"] == "all" and s["year"] != "all"]
        bars = ax.bar(x+shift, errors, .37, color=color, label=name)
        ax.bar_label(bars, labels=[f"{v:.1%}" for v in errors], padding=3, fontsize=8.5)
    ax.set_xticks(x, range(2020, 2026))
    ax.set_yticks(np.arange(0, 1.01, .25))
    ax.set_ylim(0, 1)
    ax.yaxis.set_major_formatter(PercentFormatter(1, decimals=0))
    ax.grid(axis="y", color="#DFE7EB", lw=.7)
    ax.set_axisbelow(True)
    ax.legend(ncol=2, frameon=False, loc="lower center", bbox_to_anchor=(.5, 1.05))
    save(fig, "annual.png")


def year_end(rows):
    fig, ax = plt.subplots(figsize=(8, 3.5))
    fig.subplots_adjust(left=.16, right=.98, top=.84, bottom=.13)
    annual = [r for r in rows if r["target"]=="2025-12-31" and r["model"]=="gaussian"
              and r["horizon"]=="year"]
    y = np.arange(6)
    lo, hi, pred, actual = np.array([[r[k] for k in ("p05","p95","median","actual")]
                                      for r in annual]).T
    ax.hlines(y, lo, hi, color="#ADD8CE", lw=6, label="90% interval")
    ax.scatter(pred, y, color=TEAL, s=100, marker="|", linewidths=2.5, zorder=3, label="Forecast median")
    ax.scatter(actual, y, color=INK, s=35, zorder=4, label="Actual close")
    ax.set_yticks(y, NAMES)
    ax.set_ylim(5.5, -.5)
    ax.set_xlim(0, 600)
    ax.xaxis.set_major_formatter("${x:.0f}")
    ax.grid(axis="x", color="#DBE5E7", lw=.7)
    ax.set_axisbelow(True)
    ax.legend(ncol=3, frameon=False, loc="lower center", bbox_to_anchor=(.42, 1))
    save(fig, "year-end.png")


if __name__ == "__main__":
    rows = read_rows()
    monthly(rows)
    yearly(rows)
    year_end(rows)
