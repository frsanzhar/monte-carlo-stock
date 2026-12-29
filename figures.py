"""Redraw the figures from the saved tables without simulating any paths."""
import csv

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap
from matplotlib.ticker import PercentFormatter
import numpy as np

from study import OUT, HORIZONS, LEVELS

INK, TEAL, RUST, GREY = "#162D48", "#00786F", "#BA4B26", "#45596A"
plt.rcParams.update({
    "font.size": 10, "text.color": INK, "axes.labelcolor": GREY,
    "xtick.color": GREY, "ytick.color": GREY, "axes.spines.top": False,
    "axes.spines.right": False, "axes.spines.bottom": False, "axes.spines.left": False,
    "xtick.major.size": 0, "ytick.major.size": 0,
})


def chart(height, right):
    fig, ax = plt.subplots(figsize=(7.6, height))
    fig.subplots_adjust(left=.08, right=right, bottom=.53/height, top=1-.17/height)
    ax.grid(axis="y", color="#D8E1E5", linewidth=.6)
    ax.set_axisbelow(True)
    ax.set(xlim=(0, 250), xticks=range(0, 251, 50), xlabel="Trading sessions from 29 December 2017")
    ax.xaxis.labelpad = 7
    ax.yaxis.set_major_formatter(PercentFormatter(1, decimals=0))
    return fig, ax


def save(fig, name):
    fig.savefig(OUT / name, dpi=260, facecolor="white")
    plt.close(fig)


def fan():
    p = np.genfromtxt(OUT / "paths.csv", delimiter=",", names=True)
    x = np.arange(251)
    fig, ax = chart(3.6, .97)
    ax.set(ylim=(-.27, 1.20), yticks=np.arange(-1, 6)*.2)
    ax.fill_between(x, np.r_[0, p["gaussian_p05"]], np.r_[0, p["gaussian_p95"]],
                    facecolor="#D9EFEB", label="Gaussian 5th to 95th percentiles")
    ax.axhline(0, color=GREY, lw=.8)
    ax.plot(x, np.r_[0, p["gaussian_p50"]], color=TEAL, lw=1.6, ls="--", label="Gaussian median")
    y = np.r_[0, p["actual_return"]]
    ax.plot(x, y, color=INK, lw=1.65, label="AMZN return")
    trough = np.argmax(1 - (1+y)/np.maximum.accumulate(1+y))
    peak = y[:trough].argmax()
    for i, xy, align in [(peak, (147, .93), "center"), (trough, (235, -.095), "right")]:
        ax.scatter(i, y[i], color=RUST, s=27, zorder=4)
        ax.annotate(f"{y[i]:+.1%}", (i, y[i]), xytext=xy, ha=align,
                    color=RUST, weight="bold", arrowprops=dict(arrowstyle="-", color=RUST))
    ax.legend(loc="upper left", frameon=True, edgecolor="none", framealpha=1, borderaxespad=.1, labelspacing=.6)
    save(fig, "returns.png")


def risk(grid):
    fig, ax = chart(3.05, .73)
    ax.set(ylim=(-.025, 1.035), yticks=np.arange(6)*.2)
    for i, name, color in [(2, "Drawdown", RUST), (1, "Entry breach", TEAL),
                           (0, "Terminal loss", INK)]:
        y = grid[:, i, 49]
        ax.plot(HORIZONS, y, color=color, lw=2.2)
        ax.text(256, y[-1], f"{name}  {y[-1]:.1%}", color=color, va="center", weight="bold", fontsize=9.6)
    save(fig, "risk.png")


def atlas(grid):
    fig, axes = plt.subplots(2, 2, figsize=(9, 6.3), layout="constrained")
    colors = LinearSegmentedColormap.from_list("frequency", ["#F6F3E7", "#94D9C4", TEAL, INK])
    names = ("Terminal loss", "Loss from entry at any close", "Maximum drawdown", "Terminal gain")
    for i, ax in enumerate(axes.flat):
        im = ax.pcolormesh(list(HORIZONS), LEVELS, grid[:, i, :].T, cmap=colors,
                           vmin=0, vmax=1, shading="nearest")
        ax.set_title(names[i], loc="left", color=INK, weight="bold", pad=9, fontsize=11)
        ax.set(xticks=[2, 50, 100, 150, 200, 250], yticks=[.1, .2, .3, .4])
        ax.yaxis.set_major_formatter(PercentFormatter(1, decimals=0))
        if i % 2 == 0:
            ax.set_ylabel("Threshold")
        if i >= 2:
            ax.set_xlabel("Trading sessions")
    bar = fig.colorbar(im, ax=axes, location="bottom", shrink=.65, aspect=45, pad=.05,
                       format=PercentFormatter(1, decimals=0))
    bar.set_label("Estimated probability under the Gaussian model")
    bar.outline.set_visible(False)
    save(fig, "atlas.png")


if __name__ == "__main__":
    with (OUT / "features.csv").open() as f:
        grid = np.array([float(r["gaussian"]) for r in csv.DictReader(f)]).reshape(125, 4, 200)
    fan()
    risk(grid)
    atlas(grid)
