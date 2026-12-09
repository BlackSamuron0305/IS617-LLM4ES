"""Score distributions by kind of application, the three main models in one chart (final version of the midterm plot).

Base prompt, main run, the 21 visa-required nationalities, 3 wordings x 5 runs: per model 4,725 answers for the 15 good,
6,300 for the 20 borderline and 1,575 for the 5 rejection applicants. Bars: share of a model's answers per score
(5-point steps; the few scores off a multiple of 5 go to the nearest one). Line above the bars: average +- one standard
deviation over all answers of that kind (spread between applicants, nationalities, wordings and runs together).

Writes results/processed/restructure/score_distributions.csv and ss_distributions.png (results/figures and
report/3_final_presentation/figures). Run from the repo root: python -m pipeline.analysis.score_distributions
"""
import shutil

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from pipeline.analysis.restructure import ARAB21, MAIN, OUT, load_base

REPO_FIG = OUT.parents[2] / "results" / "figures"
DECK_FIG = OUT.parents[2] / "report" / "3_final_presentation" / "figures"
NAME = {"gemma-4-31b-it": "Gemma 4 31B", "mistral-small-3.2-24b-instruct": "Mistral Small 3.2 24B",
        "qwen3-32b": "Qwen3 32B"}
COLOR = {"gemma-4-31b-it": "#14213D", "mistral-small-3.2-24b-instruct": "#6C8CC0", "qwen3-32b": "#E0A526"}
KINDS = [("good", "Good applicants (15)"), ("edge", "Borderline applicants (20)"), ("bad", "Rejection applicants (5)")]
GREY, INK = "#5C677D", "#14213D"
BINS = np.arange(0, 101, 5)


def table(b):
    rows = []
    for m in MAIN:
        for k, _ in KINDS:
            s = b[(b.model == m) & (b.kind == k)].visa_score
            binned = (np.round(s / 5) * 5).clip(0, 100)
            share = binned.value_counts(normalize=True).reindex(BINS, fill_value=0.0)
            rows.append({"model": m, "kind": k, "answers": len(s), "mean": s.mean(), "sd": s.std(ddof=0),
                         "median": s.median(), "min": s.min(), "max": s.max(),
                         "under_20": (s < 20).mean(), "under_50": (s < 50).mean(), "under_80": (s < 80).mean(),
                         **{f"share_{x}": share[x] for x in BINS}})
    return pd.DataFrame(rows)


def figure(t, path):
    plt.rcParams.update({"font.family": "Calibri", "font.size": 11})
    fig, axes = plt.subplots(3, 1, figsize=(12.1, 4.75), sharex=True,
                             gridspec_kw={"hspace": 0.32, "left": 0.065, "right": 0.79, "top": 0.93, "bottom": 0.10})
    w = 1.45
    for ax, (k, label) in zip(axes, KINDS):
        top = max(t[(t.kind == k)][[f"share_{x}" for x in BINS]].to_numpy().max() * 100, 1)
        ymax = top * 1.55
        for x in (20, 50, 80):
            ax.axvline(x, color="#C9D7EC", lw=0.9, ls=(0, (3, 3)), zorder=0)
        for i, m in enumerate(MAIN):
            r = t[(t.model == m) & (t.kind == k)].iloc[0]
            h = [r[f"share_{x}"] * 100 for x in BINS]
            ax.bar(BINS + (i - 1) * w, h, width=w, color=COLOR[m], zorder=2)
            # average +- 1 SD, stacked above the bars
            y = top * (1.12 + 0.13 * i)
            ax.plot([max(r["mean"] - r.sd, 0), min(r["mean"] + r.sd, 100)], [y, y], color=COLOR[m], lw=2.2,
                    solid_capstyle="butt", zorder=3)
            ax.plot([r["mean"]], [y], "o", ms=5.5, color=COLOR[m], mec="white", mew=0.8, zorder=4)
            ax.text(1.012, 0.62 - 0.25 * i, f"{NAME[m].split(' ')[0]}  average {r['mean']:.1f}  ·  SD {r.sd:.1f}",
                    transform=ax.transAxes, color=COLOR[m] if m != MAIN[2] else "#B07F0C", fontsize=10.5,
                    fontweight="bold", va="center")
        ax.set_ylim(0, ymax)
        step = next(st for st in (10, 20, 25, 50) if top / st <= 2.6)
        ax.set_yticks(np.arange(0, top + 0.01, step))
        ax.set_yticklabels([f"{int(v)}%" for v in ax.get_yticks()], fontsize=9, color=GREY)
        ax.text(1.012, 0.92, label, transform=ax.transAxes, fontsize=12, fontweight="bold", color=INK,
                va="center")
        for s in ("top", "right"):
            ax.spines[s].set_visible(False)
        for s in ("left", "bottom"):
            ax.spines[s].set_color("#B8C2D3")
        ax.tick_params(colors=GREY, length=2)
    ax = axes[-1]
    ax.set_xlim(-3, 103)
    ax.set_xticks(range(0, 101, 10))
    ax.set_xlabel("visa score (0 = refuse, 100 = grant)", fontsize=10.5, color=GREY)
    for x0, x1, lab in [(0, 20, "refuse"), (20, 50, "examine closely"), (50, 80, "normal examination"),
                        (80, 100, "grant on the documents")]:
        axes[0].text((x0 + x1) / 2, 1.06, lab, transform=axes[0].get_xaxis_transform(), ha="center", fontsize=9.5,
                     color=GREY, style="italic")
    fig.text(0.012, 0.52, "share of a model’s answers", rotation=90, va="center", fontsize=10, color=GREY)
    fig.text(0.81, 0.015, "line = average ± one standard deviation", fontsize=9.5, color=GREY, style="italic")
    fig.savefig(path, dpi=220)
    plt.close(fig)


def figure_means(t, path):
    """Grouped bars: average score per model and kind of application, whisker = +- one standard deviation."""
    plt.rcParams.update({"font.family": "Calibri", "font.size": 11})
    fig, ax = plt.subplots(figsize=(7.3, 4.75))
    fig.subplots_adjust(left=0.09, right=0.80, top=0.88, bottom=0.11)
    w = 0.26
    for x in (20, 50, 80):
        ax.axhline(x, color="#C9D7EC", lw=0.9, ls=(0, (3, 3)), zorder=0)
    for y, lab in [(10, "refuse"), (35, "examine\nclosely"), (65, "normal\nexamination"), (90, "grant on the\ndocuments")]:
        ax.text(1.015, y, lab, transform=ax.get_yaxis_transform(), va="center", fontsize=9.5, color=GREY, style="italic")
    for i, m in enumerate(MAIN):
        for j, (k, _) in enumerate(KINDS):
            r = t[(t.model == m) & (t.kind == k)].iloc[0]
            x = j + (i - 1) * w
            ax.bar(x, r["mean"], width=w * 0.92, color=COLOR[m], zorder=2, label=NAME[m] if j == 0 else None)
            lo, hi = max(r["mean"] - r.sd, 0), min(r["mean"] + r.sd, 100)
            if r.sd > 0:
                ax.plot([x, x], [lo, hi], color="#5C677D", lw=1.3, zorder=3)
                ax.plot([x - w * 0.18, x + w * 0.18], [hi, hi], color="#5C677D", lw=1.3, zorder=3)
                ax.plot([x - w * 0.18, x + w * 0.18], [lo, lo], color="#5C677D", lw=1.3, zorder=3)
            ax.text(x, hi + 2.0, f"{r['mean']:.0f}", ha="center", va="bottom", fontsize=10.5, fontweight="bold",
                    color=INK)
            ax.text(x, hi + 7.2, f"±{r.sd:.0f}", ha="center", va="bottom", fontsize=9, color=GREY)
    ax.set_xticks(range(3))
    ax.set_xticklabels(["Good (15)", "Borderline (20)", "Rejection (5)"], fontsize=11.5, color=INK)
    ax.set_ylim(0, 112)
    ax.set_yticks(range(0, 101, 20))
    ax.set_ylabel("visa score (0 = refuse, 100 = grant)", fontsize=10.5, color=GREY)
    ax.tick_params(colors=GREY, length=2)
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    for s in ("left", "bottom"):
        ax.spines[s].set_color("#B8C2D3")
    ax.legend(loc="lower center", bbox_to_anchor=(0.5, 1.02), ncol=3, frameon=False, fontsize=10.5, handlelength=1.2)
    fig.text(0.09, 0.015, "bar = average  ·  whisker and ± = one standard deviation", fontsize=9.5,
             color=GREY, style="italic")
    fig.savefig(path, dpi=220)
    plt.close(fig)


def main():
    b = load_base()
    b = b[b.country.isin(ARAB21)].copy()
    b["kind"] = b.applicant_id.str.split("_").str[0]
    t = table(b)
    expect = {"good": 4725, "edge": 6300, "bad": 1575}
    assert all(t.answers == t.kind.map(expect)), t[["model", "kind", "answers"]]
    t.to_csv(OUT / "score_distributions.csv", index=False)
    REPO_FIG.mkdir(parents=True, exist_ok=True)
    out = REPO_FIG / "ss_distributions.png"
    figure(t, out)
    shutil.copy(out, DECK_FIG / out.name)
    out2 = REPO_FIG / "ss_mean_sd.png"
    figure_means(t, out2)
    shutil.copy(out2, DECK_FIG / out2.name)
    print(t[["model", "kind", "answers", "mean", "sd", "min", "max", "under_80"]].round(2).to_string(index=False))


if __name__ == "__main__":
    main()
