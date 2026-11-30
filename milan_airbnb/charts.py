"""Charts. Every function takes a table from the analysis modules and saves a PNG.

Figures use a solid cream background (not transparent) so they read the same on
GitHub's light and dark themes.
"""

import textwrap

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.ticker import NullFormatter, ScalarFormatter
import numpy as np
import pandas as pd

from .config import BORDEAUX, CREAM, DARK


def _canvas(figsize):
    fig, ax = plt.subplots(figsize=figsize, dpi=200)
    fig.patch.set_facecolor(CREAM)
    ax.set_facecolor(CREAM)
    for side in ("top", "right", "left", "bottom"):
        ax.spines[side].set_visible(False)
    ax.tick_params(colors=DARK)
    return fig, ax


def _save(fig, path):
    fig.tight_layout()
    fig.savefig(path, facecolor=CREAM)
    plt.close(fig)


def plot_concentration(table, path):
    """Share of hosts vs share of listings, per host band."""
    fig, ax = _canvas((9, 5))
    y = np.arange(len(table))
    h = 0.36
    ax.barh(y - h / 2, table["host_share_pct"], height=h, color=DARK, label="% of hosts")
    ax.barh(y + h / 2, table["listing_share_pct"], height=h, color=BORDEAUX, label="% of entire-home listings")
    for i, row in table.reset_index(drop=True).iterrows():
        ax.text(row["host_share_pct"] + 1, i - h / 2, f"{row['host_share_pct']:.1f}%", va="center", color=DARK, fontsize=10, fontweight="bold")
        ax.text(row["listing_share_pct"] + 1, i + h / 2, f"{row['listing_share_pct']:.1f}%", va="center", color=BORDEAUX, fontsize=10, fontweight="bold")
    ax.set_yticks(y)
    ax.set_yticklabels(table["band"], color=DARK, fontweight="bold")
    ax.invert_yaxis()
    ax.set_xlim(0, 105)
    ax.set_xlabel("%", color=DARK)
    ax.set_title("Few hosts, many homes: host share vs listing share", loc="left", color=DARK, fontweight="bold")
    ax.legend(frameon=False, labelcolor=DARK, loc="lower right")
    _save(fig, path)


def plot_large_host_share(table, path, top_n=12):
    """NILs with the highest share of entire homes run by large hosts."""
    data = table.head(top_n).iloc[::-1]
    fig, ax = _canvas((9, 6))
    colours = [BORDEAUX if i == len(data) - 1 else DARK for i in range(len(data))]
    ax.barh(data["nil_comune"], data["large_host_share_pct"], color=colours, height=0.6)
    for y, v in enumerate(data["large_host_share_pct"]):
        ax.text(v + 0.8, y, f"{v:.0f}%", va="center", color=DARK, fontsize=10, fontweight="bold")
    ax.set_xlim(0, data["large_host_share_pct"].max() + 8)
    ax.set_xlabel("% of entire homes run by large hosts (>10 listings)", color=DARK)
    ax.set_title("Where large hosts dominate", loc="left", color=DARK, fontweight="bold")
    _save(fig, path)


def plot_centre_periphery(classified, path, label_top=5):
    """Listing volume (log scale) against large-host share, one dot per NIL."""
    colours = {"professionalised_periphery": BORDEAUX, "expected_centre": DARK, "other": "#c9b46b"}
    sizes = {"professionalised_periphery": 140, "expected_centre": 140, "other": 60}
    fig, ax = _canvas((8, 7))
    for cat, grp in classified.groupby("category"):
        ax.scatter(grp["entire_homes"], grp["large_host_share_pct"], s=sizes[cat], color=colours[cat],
                   edgecolor=CREAM, linewidth=1, label=cat.replace("_", " "), zorder=3)
    ax.set_xscale("log")
    low, high = classified["entire_homes"].min(), classified["entire_homes"].max()
    ax.set_xlim(low / 1.25, high * 1.25)
    ticks = [t for t in (30, 50, 100, 200, 500, 1000, 2000) if low / 1.25 <= t <= high * 1.25]
    ax.set_xticks(ticks)
    ax.xaxis.set_major_formatter(ScalarFormatter())
    ax.xaxis.set_minor_formatter(NullFormatter())
    ax.set_xlabel("Entire-home listings in the neighbourhood (log scale)", color=DARK)
    ax.set_ylabel("% run by large hosts (>10 listings)", color=DARK)
    ax.set_title("Professionalisation is not only a city-centre story", loc="left", color=DARK, fontweight="bold")
    ax.grid(alpha=0.25, color=DARK)
    ax.legend(frameon=False, labelcolor=DARK, loc="upper center", bbox_to_anchor=(0.5, -0.12), ncol=3)
    fig.tight_layout()

    labelled = classified[classified["category"] == "professionalised_periphery"].nlargest(label_top, "large_host_share_pct")
    labelled = pd.concat([labelled, classified.nlargest(1, "entire_homes")]).drop_duplicates("nil_comune")
    _place_labels(fig, ax, labelled)
    _save(fig, path)


_LEADER = dict(arrowstyle="-", color=DARK, lw=0.7, alpha=0.7, shrinkA=0, shrinkB=5)


def _place_labels(fig, ax, rows):
    """Label points without overlaps or leaving the axes: try several offsets per label."""
    fig.canvas.draw()
    renderer = fig.canvas.get_renderer()
    axes_box = ax.get_window_extent(renderer)
    placed = []
    # Candidate offsets (points) and alignments, tried in order.
    options = [((12, 12), "left", "bottom"), ((-12, 12), "right", "bottom"), ((12, -12), "left", "top"),
               ((-12, -12), "right", "top"), ((0, 20), "center", "bottom"), ((0, -20), "center", "top")]
    for _, r in rows.sort_values("large_host_share_pct", ascending=False).iterrows():
        name = textwrap.fill(r["nil_comune"], width=18)
        chosen = None
        for offset, ha, va in options:
            text = ax.annotate(name, (r["entire_homes"], r["large_host_share_pct"]), textcoords="offset points",
                               xytext=offset, ha=ha, va=va, fontsize=9, color=DARK, fontweight="bold", arrowprops=_LEADER)
            box = text.get_window_extent(renderer)
            inside = axes_box.x0 <= box.x0 and box.x1 <= axes_box.x1 and axes_box.y0 <= box.y0 and box.y1 <= axes_box.y1
            if inside and not any(box.overlaps(other) for other in placed):
                chosen = box
                break
            text.remove()
        if chosen is None:  # no clean spot: keep the first option rather than drop the label
            offset, ha, va = options[0]
            text = ax.annotate(name, (r["entire_homes"], r["large_host_share_pct"]), textcoords="offset points",
                               xytext=offset, ha=ha, va=va, fontsize=9, color=DARK, fontweight="bold", arrowprops=_LEADER)
            chosen = text.get_window_extent(renderer)
        placed.append(chosen)


def plot_top_operators(table, path, top_n=10):
    data = table.head(top_n).iloc[::-1]
    fig, ax = _canvas((9, 5.5))
    labels = [f"{n} (id {i})" for n, i in zip(data["host_name"], data["host_id"])]
    ax.barh(labels, data["entire_home_listings"], color=DARK, height=0.6)
    ax.patches[-1].set_color(BORDEAUX)
    top = data["entire_home_listings"].max()
    for y, v in enumerate(data["entire_home_listings"]):
        ax.text(v + top * 0.015, y, str(v), va="center", color=DARK, fontsize=10, fontweight="bold")
    ax.set_xlim(0, top * 1.12)
    ax.set_xlabel("Entire-home listings run by the account", color=DARK)
    ax.set_title("Largest host accounts", loc="left", color=DARK, fontweight="bold")
    _save(fig, path)
