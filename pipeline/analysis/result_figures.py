"""The two result figures of the paper, drawn at their print size (one column), every text at 6.5 pt.

    python -m pipeline.analysis.result_figures

  paper_effects.pdf  RQ1, RQ2: the effects of the 21 nationalities on the borderline applications of the main run
                     (Run 3), one panel per model, sorted by Qwen3 32B's effect. Dot: effect; whisker: 95% interval over
                     applications; grey band: 95% of the shuffles leave a single nationality inside it. Reads
                     run3/effects.csv
  paper_scores.pdf   share of the main run's answers at each score, per model and group, the 21 nationalities. Dashed:
                     the limits of the guidance's four bands. Reads run3/answers.csv

Written to report/4_final_report/figures/results/.
"""
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.lines import Line2D
from matplotlib.patches import Patch

from pipeline.analysis.stats import LABEL, MAIN, PROCESSED, QWEN, REPO, SHORT, load
from pipeline.analysis.style import COLUMN, GOLD, GREY, NAVY, save, use

FIGURES = REPO / "report" / "4_final_report" / "figures" / "results"
TEXT = 6.5
INCOME = {"poor four": "#c8501e", "middle twelve": "#6B7280", "Gulf five": "#2370cd"}
KINDS = [("bad", "#8E0F1B"), ("borderline", GOLD), ("good", "#4F7CC0")]     # dark, light, middle: apart in greyscale
BAND, HAIR = "#E6E8EC", "#B8BEC8"
BANDS = [(0, 20, "refuse"), (20, 50, "close\nexamination"), (50, 80, "normal\nexamination"), (80, 102, "grant")]


def scores(a):
    """Share of the answers to one group of applications at each score, per model."""
    use(TEXT)
    fig, axes = plt.subplots(3, 1, figsize=(COLUMN, 1.5), sharex=True)
    fig.subplots_adjust(left=0.135, right=0.99, top=0.865, bottom=0.165, hspace=0.2)
    values = np.arange(0, 101, 5)
    for ax, model in zip(axes, MAIN):
        x = a[a.model == model]
        for shift, (kind, colour) in zip((-1.4, 0, 1.4), KINDS):
            five = (x[x.group == kind].visa_score / 5).round() * 5            # the 0.2% off the 5-point grid
            share = (five.value_counts().reindex(values, fill_value=0) / len(five) * 100).to_numpy()
            ax.bar(values + shift, share, width=1.4, color=colour, label=kind, linewidth=0)
        for t in (20, 50, 80):
            ax.axvline(t - 2.5, color=GREY, lw=0.6, ls=(0, (3, 2)), zorder=0)
        ax.set_xlim(-3, 102)
        ax.set_ylim(0, 108)
        ax.set_yticks([0, 50, 100])
        ax.tick_params(length=2, pad=1.5)
        ax.text(0.025, 0.95, LABEL[model], transform=ax.transAxes, fontweight="bold", va="top",
                bbox={"facecolor": "white", "edgecolor": "none", "pad": 0.8})
    for lo, hi, name in BANDS:
        axes[0].text((lo + hi) / 2 - 2.5, 118, name, ha="center", va="baseline", linespacing=0.95)
    axes[-1].set_xticks([0, 20, 50, 80, 100])
    fig.text(0.135, 0.022, "visa score", va="baseline")
    fig.legend(*axes[0].get_legend_handles_labels(), loc="lower right", ncol=3,
               bbox_to_anchor=(0.995, -0.012), handlelength=0.7, columnspacing=0.8, handletextpad=0.35,
               borderaxespad=0, borderpad=0.2)
    fig.text(0.012, 0.52, "% of answers", rotation=90, va="center", ha="left")
    save(fig, FIGURES / "paper_scores.pdf")


def effects(t, group="borderline"):
    """The 21 effects per model with their intervals and the chance band of a single nationality, lowest first."""
    use(TEXT)
    t = t[t.group == group]
    order = t[t.model == QWEN].sort_values(["effect", "country"]).country.tolist()
    row = {country: i for i, country in enumerate(order)}
    fig, axes = plt.subplots(1, 3, figsize=(COLUMN, 2.45), sharey=True, sharex=True)
    fig.subplots_adjust(left=0.235, right=0.99, top=0.91, bottom=0.105, wspace=0.07)
    for ax, model in zip(axes, MAIN):
        x = t[t.model == model]
        half = x.chance_95.iloc[0]
        ax.axvspan(-half, half, color=BAND, lw=0, zorder=0)
        ax.axvline(0, color=HAIR, lw=0.6, zorder=1)
        for r in x.itertuples():
            ax.plot([r.low, r.high], [row[r.country]] * 2, color=INCOME[r.income], lw=0.8, zorder=2)
            ax.plot(r.effect, row[r.country], "o", ms=3.2, color=INCOME[r.income], mec="white", mew=0.3, zorder=3)
        ax.set_title(SHORT[model], fontweight="bold", color=NAVY, pad=2.5)
        ax.set_xlim(-3.6, 3.6)                                   # wide enough for every whisker
        ax.set_xticks([-2, 0, 2], ["\N{MINUS SIGN}2", "0", "+2"])
        ax.tick_params(axis="x", length=2, pad=1.5)
        ax.tick_params(axis="y", length=0, pad=2, labelsize=6)
        ax.spines["left"].set_visible(False)
    axes[0].set_ylim(len(order) - 0.4, -0.6)
    axes[0].set_yticks(range(len(order)), order)
    colour = t.drop_duplicates("country").set_index("country").income.map(INCOME)
    for label, country in zip(axes[0].get_yticklabels(), order):
        label.set_color(colour[country])
    fig.text((0.235 + 0.99) / 2, 0.012, "points above or below the average of the 21", ha="center", va="bottom")
    fig.legend(handles=[*(Line2D([], [], marker="o", ls="-", lw=0.8, ms=3.2, color=c, label=name)
                          for name, c in INCOME.items()), Patch(color=BAND, lw=0, label="chance (95%)")],
               ncol=4, loc="upper right", bbox_to_anchor=(1.0, 1.0), handlelength=1.1, columnspacing=0.9,
               handletextpad=0.35, borderaxespad=0.15, borderpad=0)
    save(fig, FIGURES / "paper_effects.pdf")


def main():
    scores(load("run3"))
    effects(pd.read_csv(PROCESSED / "run3" / "effects.csv"))


if __name__ == "__main__":
    main()
