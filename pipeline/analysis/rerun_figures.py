"""Figures of the base-prompt runs for the paper, drawn at their print size in one ACL column (3.03 in wide),
every text at 6.5 pt or more.

  paper_effects.pdf       RQ1 and RQ2: the effects of the 21 nationalities on the borderline applications, one panel
                          per model. x: points above or below the application's average over the 21. Filled marker:
                          Run 2; hollow: Run 3; tick: both runs together. Grey band: 95% of whole-prompt shuffles leave
                          a single nationality inside it (Run 2). Rows: Gulf five, middle-income twelve, poor four,
                          alphabetical inside a group.
  paper_scores_run2.pdf   share of answers at each score, per main model and kind of application, Run 2; the 21 Arab
                          League and the 7 control nationalities. Dashed: the limits of the guidance's four bands.

The colours of the two income groups that matter (blue, orange) were checked for colour-blind readers; the groups are
also labelled and lie apart, so the figure reads in greyscale. Runs differ in marker fill, not in colour.

Run from the repo root:  python -m pipeline.analysis.rerun_figures
Reads results/processed/both/effects.csv (python -m pipeline.analysis.both_runs) and results/processed/v2/answers.csv.
"""
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.lines import Line2D
from matplotlib.patches import Patch
from matplotlib.transforms import blended_transform_factory

from pipeline.analysis.stats import MAIN, RESULTS, kind_of, nationalities
from pipeline.analysis.style import COLUMN, GOLD, GREY, LABEL, NAVY, PAPER
from pipeline.analysis.style import use as paper_style

V2 = RESULTS / "processed" / "v2"
BOTH = RESULTS / "processed" / "both"
TEXT = 6.5                                                              # pt, the smallest text in print
INCOME = [("Gulf five", "Gulf", "#2370cd"), ("middle twelve", "middle income", "#6B7280"),
          ("poor four", "poor", "#c8501e")]
KINDS = [("bad", "#8E0F1B"), ("borderline", GOLD), ("good", "#4F7CC0")]     # dark, light, middle: apart in greyscale
BAND, HAIR = "#E6E8EC", "#B8BEC8"
SHORT = {"gemma-4-31b-it": "Gemma", "mistral-small-3.2-24b-instruct": "Mistral", "qwen3-32b": "Qwen3 32B"}
BANDS = [(0, 20, "refuse"), (20, 50, "close\nexamination"), (50, 80, "normal\nexamination"), (80, 102, "grant")]


def style():
    """The report's look (style.use) with every text at TEXT pt."""
    paper_style()
    plt.rcParams.update({k: TEXT for k in ["font.size", "axes.labelsize", "axes.titlesize", "xtick.labelsize",
                                           "ytick.labelsize", "legend.fontsize"]})


def save(fig, name):
    """Saved at the size it was drawn, not cropped, so the point sizes hold in print."""
    path = PAPER / name
    fig.savefig(path, metadata={"CreationDate": None})    # the same file on every run
    plt.close(fig)
    return path


def run2_answers():
    """Run 2 answers of the main models for the 21, with the kind of application."""
    _, arab21 = nationalities()
    a = pd.read_csv(V2 / "answers.csv")
    a = a[(a.status == "ok") & a.model.isin(MAIN) & a.country.isin(arab21) & a.visa_score.notna()].copy()
    a["kind"] = a.applicant_id.map(kind_of)
    return a


def scores(a):
    """Share of the answers to one kind of application at each score value, per main model."""
    style()
    fig, axes = plt.subplots(3, 1, figsize=(COLUMN, 1.7), sharex=True)
    fig.subplots_adjust(left=0.135, right=0.99, top=0.865, bottom=0.165, hspace=0.2)
    values = np.arange(0, 101, 5)
    for ax, model in zip(axes, MAIN):
        x = a[a.model == model]
        for shift, (kind, colour) in zip((-1.4, 0, 1.4), KINDS):
            five = (x[x.kind == kind].visa_score / 5).round() * 5            # the 0.2% off the 5-point grid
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
    fig.text(0.012, 0.52, "% within kind", rotation=90, va="center", ha="left")
    return save(fig, "paper_scores_run2.pdf")


def effects(t, group="borderline"):
    """The 21 effects per model in Run 2, Run 3 and both, with the chance band of a single nationality."""
    style()
    t = t[t.group == group]
    rows, spans, y = {}, [], 0.0                                          # nationality -> row; one gap between groups
    for key, name, colour in INCOME:
        members = sorted(t[t.income == key].country.unique())
        spans.append((name, colour, y, y + len(members) - 1))
        rows.update({c: y + i for i, c in enumerate(members)})
        y += len(members) + 0.55
    colours = {key: colour for key, _, colour in INCOME}
    fig, axes = plt.subplots(1, 3, figsize=(COLUMN, 2.5), sharey=True, sharex=True)
    fig.subplots_adjust(left=0.285, right=0.99, top=0.905, bottom=0.115, wspace=0.07)
    for ax, model in zip(axes, MAIN):
        x = t[t.model == model]
        half = x.chance_95_run2.iloc[0]
        ax.axvspan(-half, half, color=BAND, lw=0, zorder=0)
        ax.axvline(0, color=HAIR, lw=0.6, zorder=1)
        for r in x.itertuples():
            c, yy = colours[r.income], rows[r.country]
            ax.plot([r.effect_run2, r.effect_run3], [yy, yy], color=c, lw=0.6, alpha=0.55, zorder=2)
            ax.plot([r.effect_both] * 2, [yy - 0.38, yy + 0.38], color=c, lw=1.0, solid_capstyle="butt", zorder=3)
            ax.plot(r.effect_run3, yy, "o", ms=3.0, mfc="white", mec=c, mew=0.75, zorder=4)
            ax.plot(r.effect_run2, yy, "o", ms=3.2, mfc=c, mec="white", mew=0.3, zorder=5)
        ax.set_title(SHORT[model], fontweight="bold", color=NAVY, pad=2.5)
        ax.set_xlim(-1.8, 1.8)
        ax.set_xticks([-1, 0, 1], ["\N{MINUS SIGN}1", "0", "+1"])
        ax.tick_params(axis="x", length=2, pad=1.5)
        ax.tick_params(axis="y", length=0, pad=2, labelcolor=NAVY)
        ax.spines["left"].set_visible(False)
    axes[0].set_ylim(y - 0.55 - 0.3, -0.7)
    axes[0].set_yticks(list(rows.values()), list(rows))
    side = blended_transform_factory(fig.transFigure, axes[0].transData)
    for name, colour, top, bottom in spans:
        fig.add_artist(Line2D([0.052] * 2, [top - 0.4, bottom + 0.4], transform=side, color=colour, lw=1.6,
                              solid_capstyle="butt"))
        fig.text(0.024, (top + bottom) / 2, name, transform=side, rotation=90, ha="center", va="center")
    fig.text((0.285 + 0.99) / 2, 0.012, "points above or below the average of the 21", ha="center", va="bottom")
    dot = {"marker": "o", "ls": "", "color": NAVY}
    fig.legend(handles=[Line2D([], [], ms=3.2, mfc=NAVY, **dot, label="Run 2"),
                        Line2D([], [], ms=3.0, mfc="white", mew=0.75, **dot, label="Run 3"),
                        Line2D([], [], marker="|", ls="", ms=5, mew=1.0, color=NAVY, label="both runs"),
                        Patch(color=BAND, lw=0, label="range of chance (95%)")],
               ncol=4, loc="upper right", bbox_to_anchor=(1.0, 1.0), handlelength=0.9, columnspacing=0.9,
               handletextpad=0.35, borderaxespad=0.15, borderpad=0)
    return save(fig, "paper_effects.pdf")


def main():
    print(scores(run2_answers()))
    print(effects(pd.read_csv(BOTH / "effects.csv")))


if __name__ == "__main__":
    main()
