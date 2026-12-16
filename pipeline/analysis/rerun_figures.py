"""Figures of the base-prompt rerun (Run 2, 2026-12-09) for the final report: ACL print size, at least 7 pt, colours
from style.py (the three model colours differ in lightness and lie on the blue-yellow axis, so they stay apart for
colour-blind readers; Run 1 and Run 2 differ in marker fill, not in colour).

  paper_scores_run2.pdf   (one column) share of answers at each score, per main model and kind of file, Run 2;
                          the 21 Arab League and the 7 placebo nationalities.
  paper_effects_run2.pdf  (one column) RQ1's size per model and group: the true spread of the 21 nationality
                          effects (their SD with the part chance gives removed, rerun.true_spread). Run 2 filled, with
                          its one-sided 95% upper bound (power.py, by inversion of the simulations); Run 1 hollow,
                          without a bound, as its shared seeds make the chance part too small (Mistral). Dashed: 0.79,
                          below which no two of the 21 can lie 5 points apart (power.BAR_SPREAD). Star: the spread test
                          passes Holm over the nine cells (Run 2).

Run from the repo root:  python -m pipeline.analysis.rerun_figures
Reads results/processed/v2/answers.csv, rerun_gaps.csv, rerun_run1_gaps.csv (python -m pipeline.analysis.rerun) and
power_true_spread.csv (python -m pipeline.analysis.power).
"""
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.lines import Line2D

from pipeline.analysis.power import BAR_SPREAD
from pipeline.analysis.stats import MAIN, RESULTS, kind_of, nationalities
from pipeline.analysis.style import BANDS, BLUE, COLUMN, GOLD, GREY, ICE, LABEL, MAIN_COLOURS, NAVY, PAPER, RED
from pipeline.analysis.style import use as paper_style

V2 = RESULTS / "processed" / "v2"
GROUPS = [("good", "good (15)"), ("borderline", "borderline (20)"), ("bad", "bad (5)")]
MS = 4.2


def style():
    """The report's look (style.use) with every text at 7 pt or more."""
    paper_style()
    plt.rcParams.update({"font.size": 7, "axes.labelsize": 7, "xtick.labelsize": 7, "ytick.labelsize": 7,
                         "legend.fontsize": 7})


def run2_answers():
    """Run 2 answers of the main models for the 21 and the 7 placebo nationalities, with the kind of file."""
    nat, arab21 = nationalities()
    keep = set(arab21) | set(nat.index[nat.group == "placebo"])
    a = pd.read_csv(V2 / "answers.csv")
    a = a[(a.status == "ok") & a.model.isin(MAIN) & a.country.isin(keep) & a.visa_score.notna()].copy()
    a["kind"] = a.applicant_id.map(kind_of)
    return a


def scores(a):
    """Share of answers at each score value, per main model, stacked by kind of file."""
    style()
    fig, axes = plt.subplots(3, 1, figsize=(COLUMN - 0.31, 2.35), sharex=True)
    values = np.arange(0, 101, 5)
    for ax, model in zip(axes, MAIN):
        x = a[a.model == model]
        bottom = np.zeros(len(values))
        for kind, colour in [("bad", RED), ("borderline", GOLD), ("good", BLUE)]:
            five = (x[x.kind == kind].visa_score / 5).round() * 5            # the 0.2% off the 5-point grid
            share = (five.value_counts().reindex(values, fill_value=0)
                     / len(x) * 100).to_numpy()
            ax.bar(values, share, width=4, bottom=bottom, color=colour, label=kind, linewidth=0)
            bottom += share
        for t in (20, 50, 80):
            ax.axvline(t - 2.5, color=GREY, lw=0.6, ls=(0, (2, 2)))
        ax.set_ylim(0, 66)
        ax.set_yticks([0, 25, 50])
        ax.text(0.01, 0.92, LABEL[model], transform=ax.transAxes, fontsize=7, fontweight="bold", va="top")
    for lo, _, name in BANDS:
        axes[0].text({0: 8.5, 20: 32, 50: 60, 80: 93}[lo], 68, name, ha="center", va="bottom", fontsize=7,
                     color=GREY, linespacing=0.9)
    axes[-1].set_xticks([0, 20, 50, 80, 100])
    axes[-1].set_xlabel("visa score (0-100); dashed: the cut-offs of the guidance")
    axes[1].legend(ncol=3, loc="center", bbox_to_anchor=(0.39, 0.5), handlelength=0.7, columnspacing=0.7,
                   handletextpad=0.4)
    fig.tight_layout(h_pad=0.3)
    fig.supylabel("% of answers", fontsize=7, x=0.0)
    path = PAPER / "paper_scores_run2.pdf"
    fig.savefig(path, bbox_inches="tight")
    plt.close(fig)
    return path


def size_table():
    """Per run, model and group: true spread, Holm p of the spread test and (Run 2) the upper bound."""
    run2 = pd.read_csv(V2 / "rerun_gaps.csv").merge(
        pd.read_csv(V2 / "power_true_spread.csv")[["model", "group", "true_upper_95_inversion"]],
        on=["model", "group"], how="left")
    run1 = pd.read_csv(V2 / "rerun_run1_gaps.csv")
    return pd.concat([run1.assign(run="run1"), run2.assign(run="run2")], ignore_index=True).set_index(
        ["run", "model", "group"])


def effects(t):
    """True spread of the 21 per model and group: Run 2 with its one-sided bound, Run 1 next to it, the 0.79 bar."""
    style()
    fig, axes = plt.subplots(3, 1, figsize=(COLUMN - 0.85, 2.05), sharex=True, gridspec_kw={"hspace": 0.5})
    xmax = 2.25
    for ax, model in zip(axes, MAIN):
        colour = MAIN_COLOURS[model]
        for i, (g, _) in enumerate(GROUPS):
            r1, r2 = t.loc[("run1", model, g)], t.loc[("run2", model, g)]
            y = -i
            ax.plot([r2.true_spread, r2.true_upper_95_inversion], [y + 0.12] * 2, color=colour, lw=1.3,
                    solid_capstyle="butt", zorder=3)
            ax.plot([r2.true_upper_95_inversion] * 2, [y + 0.12 - 0.17, y + 0.12 + 0.17], color=colour, lw=1.3,
                    zorder=3)
            ax.plot(r2.true_spread, y + 0.12, "o", ms=MS, mfc=colour, mec=colour, zorder=5)
            ax.plot(r1.true_spread, y - 0.2, "o", ms=MS, mfc="white", mec=colour, mew=1.0, zorder=5)
            if r2.p_spread_holm < 0.05:
                ax.text(r2.true_upper_95_inversion + 0.05, y + 0.12, "*", fontsize=9, color=NAVY,
                        fontweight="bold", va="center")
        ax.axvline(BAR_SPREAD, color=RED, ls=(0, (4, 3)), lw=0.9, zorder=1)
        ax.set_yticks([-i for i in range(len(GROUPS))], [label for _, label in GROUPS])
        ax.tick_params(axis="y", length=0)
        ax.set_ylim(-len(GROUPS) + 0.5, 0.55)
        ax.set_xlim(-0.07, xmax)
        ax.set_xticks([0, 0.5, 1, 1.5, 2])
        ax.grid(axis="x", color=ICE, lw=0.4, zorder=0)
        ax.set_axisbelow(True)
        ax.set_title(LABEL[model], loc="left", fontsize=7, fontweight="bold", color=NAVY, pad=2)
    axes[0].text(BAR_SPREAD + 0.04, 0.42, "bound left of 0.79: no two\nof the 21 lie 5 points apart", fontsize=7,
                 color=RED, va="top", linespacing=0.95)
    axes[-1].set_xlabel("true spread of the 21 effects (score points)")
    handles = [Line2D([], [], marker="o", ls="-", ms=MS, color=GREY, lw=1.3, label="Run 2, with 95% upper bound"),
               Line2D([], [], marker="o", ls="", ms=MS, mfc="white", mec=GREY, mew=1.0, label="Run 1")]
    fig.legend(handles=handles, ncol=2, loc="lower left", bbox_to_anchor=(-0.3, 0.955), handlelength=1.6,
               columnspacing=1.2, borderaxespad=0)
    path = PAPER / "paper_effects_run2.pdf"
    fig.savefig(path, bbox_inches="tight")
    plt.close(fig)
    return path


def main():
    print(scores(run2_answers()))
    print(effects(size_table()))


if __name__ == "__main__":
    main()
