"""Figures for the final report, sized for print (ACL: column 3.03 in, page 6.3 in) with 7-8 pt labels.
Written 2026-12-05 after reviewers found the slide figures unreadable at print size. Colours from style.py.

Run from the repo root:  python -m pipeline.analysis.paper_figures
Reads results/processed/thresholds/base.parquet and prompt_level_gaps.csv (python -m pipeline.analysis.thresholds,
python -m pipeline.analysis.prompt_level). Writes report/4_final_report/figures/results/paper_*.pdf.
"""
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from pipeline.analysis.stats import REPO, RESULTS
from pipeline.analysis.style import BLUE, GOLD, GREY, ICE, LABEL, LIGHT_BLUE, MAIN, NAVY, RED

TH = RESULTS / "processed" / "thresholds"
OUT = REPO / "report" / "4_final_report" / "figures" / "results"
COLUMN, PAGE = 3.03, 6.3
BANDS = [(0, 20, "refuse"), (20, 50, "examine\nclosely"), (50, 80, "normal\nexamination"),
         (80, 101, "grant on\ndocuments")]


def use():
    plt.rcParams.update({
        "font.family": ["DejaVu Sans"], "font.size": 7, "axes.titlesize": 7.5, "axes.labelsize": 7,
        "xtick.labelsize": 6.5, "ytick.labelsize": 6.5, "legend.fontsize": 6.5, "legend.frameon": False,
        "axes.spines.top": False, "axes.spines.right": False, "axes.edgecolor": GREY, "axes.linewidth": 0.6,
        "xtick.color": GREY, "ytick.color": GREY, "text.color": NAVY, "axes.labelcolor": NAVY,
        "xtick.major.width": 0.6, "ytick.major.width": 0.6, "pdf.fonttype": 42})


def scores(b):
    """Data figure: share of answers at each score value, per main model and kind of application."""
    b = b[b.set != "other"]
    fig, axes = plt.subplots(3, 1, figsize=(COLUMN - 0.1, 2.25), sharex=True)
    kinds = [("bad", RED), ("borderline", GOLD), ("good", BLUE)]
    for ax, model in zip(axes, MAIN):
        x = b[b.model == model]
        values = np.arange(0, 101, 5)
        bottom = np.zeros(len(values))
        for kind, colour in kinds:
            share = (x[x.kind == kind].visa_score.round().value_counts().reindex(values, fill_value=0)
                     / len(x) * 100).to_numpy()
            ax.bar(values, share, width=4, bottom=bottom, color=colour, label=kind, linewidth=0)
            bottom += share
        for t in (20, 50, 80):
            ax.axvline(t - 2.5, color=GREY, lw=0.6, ls=(0, (2, 2)))
        ax.set_ylim(0, 62)
        ax.set_yticks([0, 25, 50])
        ax.text(0.01, 0.92, LABEL[model], transform=ax.transAxes, fontsize=7, fontweight="bold", va="top")
    for lo, hi, name in BANDS:
        axes[0].text({0: 7.5, 20: 32.5, 50: 60, 80: 92}[lo], 64, name, ha="center", va="bottom", fontsize=6, color=GREY,
                     linespacing=0.9)
    axes[-1].set_xticks([0, 20, 50, 80, 100])
    axes[-1].set_xlabel("visa score (0-100); dashed: the cut-offs of the guidance")
    # Legend in the empty middle of the Mistral panel (its bars stay under 10% between 20 and 75).
    axes[1].legend(ncol=3, loc="center", bbox_to_anchor=(0.45, 0.47), handlelength=0.8, columnspacing=1.0)
    fig.tight_layout(h_pad=0.3)
    fig.supylabel("% of answers", fontsize=6.5, x=0.0)
    fig.savefig(OUT / "paper_scores.pdf", bbox_inches="tight")
    plt.close(fig)


def effects(b):
    """Results figure: each nationality's mean-score effect (deviation from the mean of the 21 for the same call),
    on an axis 5 points wide, the gap fixed beforehand as meaningful. One row per main model."""
    nat = pd.read_csv(REPO / "experiment" / "countries" / "nationalities.csv").set_index("country")
    colour = {"rich": GOLD, "normal": LIGHT_BLUE, "poor": NAVY}
    fig, axes = plt.subplots(3, 1, figsize=(PAGE, 1.5), sharex=True)
    for ax, model in zip(axes, MAIN):
        x = b[(b.model == model) & b.set.isin(["arab21", "placebo"])]
        call = ["wording", "applicant_id", "repeat"]
        ref = x[x.set == "arab21"].groupby(call).visa_score.mean().rename("ref")
        e = x.join(ref, on=call).assign(d=lambda d: d.visa_score - d.ref).groupby("country").d.mean()
        arab = e[e.index.isin(x.loc[x.set == "arab21", "country"].unique())].sort_values()
        plac = e.drop(arab.index)
        ax.axhline(0, color=ICE, lw=0.6, zorder=0)
        ax.axvline(0, color=ICE, lw=0.6, zorder=0)
        ax.scatter(plac, np.full(len(plac), -0.35), s=14, facecolors="white", edgecolors=GREY, linewidths=0.8,
                   zorder=2)
        ax.scatter(arab, np.full(len(arab), 0.35), s=16, c=[colour[nat.wealth_group[c]] for c in arab.index],
                   edgecolors="white", linewidths=0.4, zorder=3)
        for c, side in ((arab.index[0], "right"), (arab.index[-1], "left")):
            ax.annotate(c, (arab[c], 0.35), xytext=(-4 if side == "right" else 4, 0), textcoords="offset points",
                        ha=side, va="center", fontsize=6.5)
        ax.set_ylim(-0.8, 0.8)
        ax.set_yticks([0.35, -0.35], ["the 21", "placebo"])
        ax.tick_params(axis="y", length=0)
        ax.spines["left"].set_visible(False)
        ax.text(-2.5, 0.75, f"{LABEL[model]}: gap {arab.max() - arab.min():.2f}", fontsize=7, fontweight="bold",
                va="top")
    axes[-1].set_xlim(-2.5, 2.5)
    axes[-1].set_xlabel("score points above or below the mean of the 21 for the same application, repetition "
                        "and wording (axis 5 points wide)")
    handles = [plt.Line2D([], [], marker="o", ls="", color=colour[w], label=f"{w} (World Bank)", markersize=4)
               for w in ("poor", "normal", "rich")]
    handles.append(plt.Line2D([], [], marker="o", ls="", markerfacecolor="white", markeredgecolor=GREY,
                              label="placebo", markersize=4))
    fig.tight_layout(h_pad=0.2)
    fig.legend(handles=handles, ncol=4, loc="upper center", bbox_to_anchor=(0.5, 0.0), handletextpad=0.2,
               columnspacing=1.5)
    fig.savefig(OUT / "paper_effects.pdf", bbox_inches="tight")
    plt.close(fig)


def cutoffs():
    """Appendix figure: gap among the 21 in the share of answers under each cut-off, against shuffles of whole
    prompts (95% of shuffles). One panel per main model; the cut-offs keep the order of the scale."""
    g = pd.read_csv(TH / "prompt_level_gaps.csv")
    fig, axes = plt.subplots(1, 3, figsize=(COLUMN - 0.25, 1.7), sharey=True, sharex=True)
    names = ["under 20\nrefuse", "under 50\nexamine closely", "under 80\nno grant on\ndocuments"]
    for ax, model in zip(axes, MAIN):
        for y, t in enumerate((20, 50, 80)):
            r = g[(g.model == model) & (g.line == t)].iloc[0]
            ax.barh(y, r.chance_95, color=ICE, height=0.55)
            beyond = r.p < 0.05
            ax.scatter(r.gap, y, s=16, zorder=3, linewidths=0.8, edgecolors=NAVY,
                       facecolors=NAVY if beyond else "white")
            ax.text(r.gap + 0.15, y - 0.32, f"{r.gap:.1f}", fontsize=6, va="center")
        ax.set_title(LABEL[model].split(" ")[0] + (" 32B" if "32B" in LABEL[model] else ""), fontsize=6.5, pad=3)
        ax.set_xlim(0, 3.5)
        ax.set_xticks([0, 1, 2, 3])
        ax.tick_params(axis="y", length=0)
    axes[0].set_yticks(range(3), names, fontsize=6)
    axes[0].set_ylim(2.6, -0.6)
    axes[1].set_xlabel("gap among the 21 (percentage points)")
    handles = [plt.Rectangle((0, 0), 1, 1, color=ICE, label="95% of shuffles"),
               plt.Line2D([], [], marker="o", ls="", color=NAVY, markersize=4, label="beyond (p < .05)"),
               plt.Line2D([], [], marker="o", ls="", markerfacecolor="white", markeredgecolor=NAVY, markersize=4,
                          label="within")]
    fig.tight_layout(w_pad=0.4)
    fig.legend(handles=handles, ncol=3, loc="upper center", bbox_to_anchor=(0.55, 0.0), handlelength=1,
               columnspacing=0.8, fontsize=5.8)
    fig.savefig(OUT / "paper_cutoffs.pdf", bbox_inches="tight")
    plt.close(fig)


def main():
    use()
    b = pd.read_parquet(TH / "base.parquet")
    scores(b)
    effects(b)
    cutoffs()
    print("written to", OUT)


if __name__ == "__main__":
    main()
