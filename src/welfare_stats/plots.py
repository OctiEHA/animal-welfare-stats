"""Figures that show every subject. Colours are the colour-blind safe Okabe-Ito palette."""

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

COLOURS = ["#0072B2", "#D55E00"]


def save_figure(fig: plt.Figure, folder: Path, name: str) -> None:
    """Save a figure as PNG and PDF."""
    for extension in ("png", "pdf"):
        fig.savefig(folder / f"{name}.{extension}", dpi=300, bbox_inches="tight")
    plt.close(fig)


def draw_box(ax: plt.Axes, values: pd.Series, position: float, colour: str, width: float) -> None:
    """Draw one boxplot without outlier markers, because all points are drawn separately."""
    box = ax.boxplot(
        values, positions=[position], widths=width, showfliers=False, patch_artist=True
    )
    box["boxes"][0].set(facecolor=colour, alpha=0.25, edgecolor=colour)
    for part in ("whiskers", "caps", "medians"):
        for line in box[part]:
            line.set_color(colour)


def plot_repeated(
    table: pd.DataFrame, groups: list[str], timepoints: list[str], label: str
) -> plt.Figure:
    """One panel per group: a line per subject and a boxplot per timepoint."""
    fig, axes = plt.subplots(
        1, len(groups), figsize=(4.2 * len(groups), 3.8), sharey=True, squeeze=False
    )
    for ax, group, colour in zip(axes[0], groups, COLOURS, strict=False):
        wide = table[table["group"] == group].pivot(
            index="subject_id", columns="timepoint", values="value"
        )[timepoints]
        ax.plot(range(len(timepoints)), wide.T, color=colour, alpha=0.35, lw=0.8, marker="o", ms=3)
        for i, timepoint in enumerate(timepoints):
            draw_box(ax, wide[timepoint].dropna(), i, colour, 0.45)
        ax.set_xticks(range(len(timepoints)), timepoints)
        ax.set_title(f"{group} (n = {len(wide)})")
        ax.spines[["top", "right"]].set_visible(False)
    axes[0][0].set_ylabel(label)
    fig.tight_layout()
    return fig


def plot_behaviour(table: pd.DataFrame, groups: list[str]) -> plt.Figure:
    """One small panel per behaviour with boxplots and individual points."""
    behaviours = list(table["behaviour"].unique())
    n_cols = 4
    n_rows = int(np.ceil(len(behaviours) / n_cols))
    fig, axes = plt.subplots(n_rows, n_cols, figsize=(11, 2.7 * n_rows), squeeze=False)
    rng = np.random.default_rng(0)  # horizontal jitter only
    for ax, behaviour in zip(axes.flat, behaviours, strict=False):
        part = table[table["behaviour"] == behaviour]
        for i, (group, colour) in enumerate(zip(groups, COLOURS, strict=False)):
            values = part.loc[part["group"] == group, "value"].dropna()
            draw_box(ax, values, i, colour, 0.5)
            jitter = rng.uniform(-0.12, 0.12, len(values))
            ax.scatter(i + jitter, values, s=10, color=colour, alpha=0.6)
        ax.set_xticks(range(len(groups)), groups)
        ax.set_title(behaviour.replace("_", " "), fontsize=10)
        ax.set_ylabel("% of time" if part["kind"].iloc[0] == "state" else "per min", fontsize=8)
        ax.spines[["top", "right"]].set_visible(False)
    for ax in axes.flat[len(behaviours) :]:
        ax.remove()
    fig.tight_layout()
    return fig
