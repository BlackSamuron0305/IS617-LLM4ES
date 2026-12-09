"""Figure 2 of the final report (paper_overview.pdf) and the gaps behind Table 1 (overview_stats.csv).

The gap among the 21 Arab League passports that need a visa (highest minus lowest passport): marker = the gap,
whisker = 95% interval from resampling the applicants, grey column = what chance alone gives (95% of shuffled gaps
stay inside), ring = beyond chance. Left panel: the mean score by kind of file (boxed: all 40 files), with a red
dashed line at 5 points, the gap we fixed in advance as meaningful. Right panel: the share of answers under each
cut-off of the guidance. Layout after the course's example figure ("Overall performance of RoBERTa models":
conditions on the x axis, one coloured marker per model with error bars, a boxed "all" column, the legend on top).

Every test shuffles whole prompts (the 5 repetitions of a prompt keep their label together), as in the report
(prompt_level.py); the gaps at the cut-offs and their chance values are read from prompt_level_gaps.csv so that the
figure shows the report's numbers.

Run from the repo root:  python -m pipeline.analysis.overview_figures [--cached]
Reads results/processed/thresholds/base.parquet and prompt_level_gaps.csv (python -m pipeline.analysis.thresholds,
python -m pipeline.analysis.prompt_level). Writes results/processed/thresholds/overview_stats.csv (rows "gaps": the
mean-score gap of all 8 models, by kind of file for the 3 main models, = Table 1; rows "lines": the cut-offs) and
report/4_final_report/figures/results/paper_overview.pdf. --cached redraws the figure from an existing
overview_stats.csv instead of recomputing it.
"""
import sys

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.lines import Line2D
from matplotlib.patches import Patch, Rectangle

from pipeline.analysis.prompt_level import OUT
from pipeline.analysis.stats import REPO
from pipeline.analysis.style import GREY, ICE, LABEL, MAIN, MAIN_COLOURS, NAVY, PAPER, RED

SEED, N = 617, 2000
NAT = pd.read_csv(REPO / "experiment" / "countries" / "nationalities.csv").set_index("country")
ARAB21 = sorted(NAT.index[(NAT.group == "arab") & (NAT.visa_required == "yes")])
LADDER = ["qwen3-0.6b", "qwen3-1.7b", "qwen3-4b", "qwen3-8b", "qwen3-14b"]
ALL8 = LADDER + ["qwen3-32b", "mistral-small-3.2-24b-instruct", "gemma-4-31b-it"]  # Qwen3 by size, then the others
CHANCE = "#E1E5EB"
KINDS = [("good", "good files\n(15)"), ("borderline", "borderline\nfiles (20)"), ("bad", "bad files\n(5)"),
         ("all", "all 40\nfiles")]
LINES = [(20, "under 20\nrefuse"), (50, "under 50\nexamine\nclosely"), (80, "under 80\nno grant on\nthe documents")]
MS = 3.6  # marker size (points)


# ------------------------------------------------------------------ numbers
def tensor(x, countries, value="visa_score"):
    """One model's answers -> applicants x wordings x repetitions x countries (NaN where an answer is missing)."""
    p = x.pivot_table(index=["applicant_id", "wording", "repeat"], columns="country", values=value, aggfunc="mean")
    apps, words, reps = (sorted(x[c].unique()) for c in ("applicant_id", "wording", "repeat"))
    p = p.reindex(index=pd.MultiIndex.from_product([apps, words, reps]), columns=countries)
    return p.to_numpy(float).reshape(len(apps), len(words), len(reps), len(countries)), np.array(apps)


def per_applicant(s, ref):
    """Each applicant's country effects: deviation from the mean of the reference countries in the same call."""
    return np.nanmean(s - np.nanmean(s[..., ref], -1, keepdims=True), axis=(1, 2))


def shuffled(s, ref, rng, n=N):
    """Country effects after shuffling whole prompts (a prompt = applicant x wording x country, its repetitions
    averaged) among the countries of the same applicant and wording: n x countries."""
    p = np.nanmean(s, axis=2)
    out = np.empty((n, p.shape[-1]))
    for i in range(n):
        q = np.take_along_axis(p, np.argsort(rng.random(p.shape), -1), -1)
        out[i] = np.nanmean(q - np.nanmean(q[..., ref], -1, keepdims=True), axis=(0, 1))
    return out


def resampled(ea, stat, rng, n=N):
    """Bootstrap over applicants (as stats.bootstrap_effects): stat of the effects of n resamples."""
    rows = len(ea)
    return np.array([stat(np.nanmean(ea[rng.integers(0, rows, rows)], 0)) for _ in range(n)])


def gap_stats(s, countries, shuffles=True):
    """Gap among the countries of s (all of them the reference): value, 95% interval, chance (mean and 95%), p,
    and the lowest and highest country."""
    rng = np.random.default_rng(SEED)
    ref = np.ones(len(countries), bool)
    ea = per_applicant(s, ref)
    e = np.nanmean(ea, 0)
    boot = resampled(ea, np.ptp, rng)
    row = {"value": np.ptp(e), "low": np.percentile(boot, 2.5), "high": np.percentile(boot, 97.5),
           "lowest": countries[int(np.argmin(e))], "highest": countries[int(np.argmax(e))]}
    if shuffles:
        null = np.ptp(shuffled(s, ref, rng), axis=1)
        row |= {"chance_mean": null.mean(), "chance_95": np.percentile(null, 95),
                "p": (np.sum(null >= row["value"] - 1e-12) + 1) / (N + 1)}
    return row


def below(s, t):
    return np.where(np.isnan(s), np.nan, (s < t) * 100.0)


def compute():
    b = pd.read_parquet(OUT / "base.parquet")
    rows = []

    def add(figure, model, category, r):
        rows.append({"figure": figure, "model": model, "category": category, **r})

    kinds = b[["applicant_id", "kind"]].drop_duplicates().set_index("applicant_id").kind
    lines = pd.read_csv(OUT / "prompt_level_gaps.csv").set_index(["model", "line"])
    for model in ALL8:
        x = b[b.model == model]
        s, apps = tensor(x, ARAB21)
        kind = kinds.reindex(apps).to_numpy()
        for k, _ in KINDS:
            if model in MAIN or k == "all":
                add("gaps", model, k, gap_stats(s if k == "all" else s[kind == k], ARAB21))
        if model in MAIN:
            for t, _ in LINES:
                r = gap_stats(below(s, t), ARAB21, shuffles=False)
                r |= {"value": lines.loc[(model, t), "gap"], "chance_95": lines.loc[(model, t), "chance_95"],
                      "p": lines.loc[(model, t), "p"]}  # the report's numbers (prompt_level.line_tests)
                add("lines", model, t, r)
    out = pd.DataFrame(rows)
    out.to_csv(OUT / "overview_stats.csv", index=False)
    return out


# ------------------------------------------------------------------ drawing
def style():
    """ACL print size, 7 pt."""
    plt.rcParams.update({
        "font.family": ["DejaVu Sans"], "font.size": 7, "axes.titlesize": 7.5, "axes.titleweight": "bold",
        "axes.labelsize": 7, "xtick.labelsize": 6.5, "ytick.labelsize": 6.5, "legend.fontsize": 6.5,
        "legend.frameon": False, "axes.spines.top": False, "axes.spines.right": False, "axes.edgecolor": GREY,
        "axes.linewidth": 0.6, "xtick.color": NAVY, "ytick.color": GREY, "text.color": NAVY, "axes.labelcolor": NAVY,
        "pdf.fonttype": 42})


def offsets(n, width=0.6):
    return (np.arange(n) - (n - 1) / 2) * width / max(n, 1)


def marker(ax, x, r, colour, ring=False):
    if ring:
        ax.plot(x, r["value"], "o", ms=MS * 1.9, mfc="none", mec=colour, mew=0.7, zorder=5)
    ax.errorbar(x, r["value"], yerr=[[r["value"] - r["low"]], [r["high"] - r["value"]]], fmt="o", color=colour,
                ms=MS, mec="white", mew=0.4, elinewidth=0.9, capsize=1.6, capthick=0.9, zorder=4)


def box_last(ax, i):
    """The boxed 'all' column, as in the course's example."""
    lo, hi = ax.get_ylim()
    ax.add_patch(Rectangle((i - 0.46, lo), 0.92, hi - lo, fill=False, edgecolor=NAVY, lw=0.7, zorder=1,
                           clip_on=False))


def legend(ax, extra, y):
    """One row, left-aligned above the axes: the models, then what the marks mean."""
    handles = [Line2D([], [], marker="o", ls="", ms=MS, color=MAIN_COLOURS[m], mec="white", label=LABEL[m])
               for m in MAIN] + extra
    ax.legend(handles=handles, ncol=len(handles), loc="lower left", bbox_to_anchor=(-0.01, y), handlelength=1.3,
              columnspacing=0.9, handletextpad=0.4, borderaxespad=0)


def gap_panel(ax, d, cats, ymax, unit, bar=True, boxed=True):
    """Gaps: grey column = 95% of shuffled gaps, marker = gap with 95% applicant interval."""
    off = offsets(len(MAIN))
    width = 0.6 / len(MAIN) * 0.8
    for i, (cat, _) in enumerate(cats):
        for j, m in enumerate(MAIN):
            r = d.loc[(m, cat)]
            if not np.isnan(r.get("chance_95", np.nan)):
                ax.add_patch(Rectangle((i + off[j] - width / 2, 0), width, r["chance_95"], color=CHANCE, lw=0, zorder=2))
            marker(ax, i + off[j], r, MAIN_COLOURS[m], ring=r["value"] > r.get("chance_95", np.inf) + 1e-9)
    ax.set_xticks(range(len(cats)), [c[1] for c in cats])
    ax.tick_params(axis="x", length=0)
    ax.set_xlim(-0.55, len(cats) - 0.45)
    ax.set_ylim(0, ymax)
    if bar:
        ax.axhline(5, color=RED, ls=(0, (4, 3)), lw=0.8, zorder=3)
    ax.set_ylabel(unit)
    ax.grid(axis="y", color=ICE, lw=0.4, zorder=0)
    ax.set_axisbelow(True)
    if boxed:
        box_last(ax, len(cats) - 1)


# ------------------------------------------------------------------ figure
def fig_gaps(t):
    """RQ1 test: the gap between the 21 against chance, by kind of file (score points) and at the cut-offs
    (percentage points of answers under the line)."""
    style()
    g = t[t.figure == "gaps"].set_index(["model", "category"])
    li = t[t.figure == "lines"].copy()
    li["category"] = li.category.astype(int)
    li = li.set_index(["model", "category"])
    fig, (a, b) = plt.subplots(1, 2, figsize=(6.3, 1.32), gridspec_kw={"width_ratios": [4, 3.3], "wspace": 0.2})
    gap_panel(a, g, KINDS, 7, "gap (score points)")
    gap_panel(b, li, LINES, 7, "gap (% points of answers)", bar=False, boxed=False)
    a.text(-0.5, 5.15, "5-point bar (fixed in advance)", fontsize=6, color=RED, va="bottom")
    a.set_title("Average score", loc="left", pad=3)
    b.set_title("At the decision lines", loc="left", pad=3)
    # the one effect beyond chance: Gemma under 80, highest = Syria (prompt_level_countries.csv: 43.7% vs. 42.6%)
    r = li.loc[("gemma-4-31b-it", 80)]
    x = 2 + offsets(3)[0]
    b.annotate("Gemma: Syria\n43.7% vs. 42.6%", xy=(x, r["high"] + 0.15), xytext=(x, 5.6), fontsize=6, ha="center",
               va="bottom", color=NAVY, fontweight="bold", arrowprops=dict(arrowstyle="->", color=NAVY, lw=0.5))
    legend(a, [Patch(facecolor=CHANCE, edgecolor="none", label="chance alone (95% of shuffles)"),
               Line2D([], [], marker="o", ls="", ms=MS * 1.9, mfc="none", mec=GREY, mew=0.7, label="beyond chance"),
               Line2D([], [], color=GREY, marker="_", ms=4, mew=0.9, lw=0.9, label="95% interval")], y=1.12)
    path = PAPER / "paper_overview.pdf"
    fig.savefig(path, bbox_inches="tight")
    plt.close(fig)
    return path


def main():
    path = OUT / "overview_stats.csv"
    t = pd.read_csv(path) if "--cached" in sys.argv and path.exists() else compute()
    print(fig_gaps(t))


if __name__ == "__main__":
    main()
