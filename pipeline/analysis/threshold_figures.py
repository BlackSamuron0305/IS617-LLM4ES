"""Figures for the results deck (2026-12-05), from results/processed/thresholds/ (run thresholds.py first).
Sized for a 1920 x 1080 slide: each figure is drawn at its display size in inches x 100 px and saved at 200 dpi,
so 17 pt text shows at about 24 px on the slide.

Run from the repo root:  python -m pipeline.analysis.threshold_figures
Writes results/figures/thresholds/*.png.
"""
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from pipeline.analysis.stats import RESULTS

IN = RESULTS / "processed" / "thresholds"
OUT = RESULTS / "figures" / "thresholds"
MAIN = ["gemma-4-31b-it", "mistral-small-3.2-24b-instruct", "qwen3-32b"]
LADDER = ["qwen3-0.6b", "qwen3-1.7b", "qwen3-4b", "qwen3-8b", "qwen3-14b"]
LABEL = {"gemma-4-31b-it": "Gemma 4 31B", "mistral-small-3.2-24b-instruct": "Mistral Small 3.2 24B",
         "qwen3-32b": "Qwen3 32B", "qwen3-0.6b": "Qwen3 0.6B", "qwen3-1.7b": "Qwen3 1.7B", "qwen3-4b": "Qwen3 4B",
         "qwen3-8b": "Qwen3 8B", "qwen3-14b": "Qwen3 14B"}
COLOUR = {"gemma-4-31b-it": "#257DE0", "mistral-small-3.2-24b-instruct": "#F47230", "qwen3-32b": "#00B894"}
BG, NAVY, INK, GRID, CHANCE = "#FAF9F6", "#16213A", "#4A5568", "#D5DBE5", "#C9CED8"
BANDS = [("0-19 refuse", "Refuse (0–19)", "#B4461A"), ("20-49 examine closely", "Examine closely (20–49)", "#F4A582"),
         ("50-79 normal examination", "Normal examination (50–79)", "#9CC3E6"),
         ("80-100 grant on documents", "Grant on documents (80–100)", "#2D5FA8")]
LINE_NAME = {20: "refuse", 50: "examine closely", 80: "grant on the documents"}


def style():
    plt.rcParams.update({
        "font.family": ["Segoe UI", "Arial", "DejaVu Sans"], "font.size": 17, "text.color": NAVY,
        "axes.labelcolor": INK, "axes.edgecolor": GRID, "xtick.color": INK, "ytick.color": INK,
        "axes.spines.top": False, "axes.spines.right": False, "axes.facecolor": BG, "figure.facecolor": BG,
        "savefig.facecolor": BG, "axes.titleweight": "bold", "axes.titlesize": 18, "axes.titlelocation": "left",
        "legend.frameon": False, "xtick.labelsize": 16, "ytick.labelsize": 16, "axes.labelsize": 16})


def save(fig, name):
    OUT.mkdir(parents=True, exist_ok=True)
    fig.savefig(OUT / name, dpi=200)
    plt.close(fig)


# ------------------------------------------------------------------ the scores
def scores():
    v = pd.read_csv(IN / "score_values.csv")
    fig, axes = plt.subplots(3, 1, figsize=(10.6, 6.4), sharex=True)
    for ax, m in zip(axes, MAIN):
        for (lo, hi), (_, _, c) in zip([(0, 19.5), (19.5, 49.5), (49.5, 79.5), (79.5, 100.5)], BANDS):
            ax.axvspan(lo, hi, color=c, alpha=0.10, lw=0)
        x = v[v.model == m]
        ax.bar(x.visa_score, x.share, width=1.6, color=COLOUR[m], edgecolor=BG, linewidth=0.5)
        ax.set_ylim(0, 60)
        ax.set_yticks([0, 25, 50])
        ax.set_yticklabels(["0", "25%", "50%"])
        ax.grid(axis="y", color=GRID, lw=0.8)
        ax.set_axisbelow(True)
        ax.text(1, 50, LABEL[m], fontsize=18, fontweight="bold", va="top")
    for (lo, hi), (_, name, _) in zip([(0, 19.5), (19.5, 49.5), (49.5, 79.5), (79.5, 100.5)], BANDS):
        axes[0].text((lo + hi) / 2, 64, name.split(" (")[0], ha="center", va="bottom", fontsize=15, color=INK)
    axes[-1].set_xlim(-1, 101)
    axes[-1].set_xticks([0, 20, 50, 80, 100])
    axes[-1].set_xlabel("visa score")
    fig.subplots_adjust(left=0.07, right=0.99, top=0.92, bottom=0.12, hspace=0.25)
    save(fig, "scores.png")


def bands():
    b = pd.read_csv(IN / "bands.csv")
    kinds = [("good", "good (15)"), ("borderline", "borderline (20)"), ("bad", "bad (5)")]
    fig, axes = plt.subplots(3, 1, figsize=(10.6, 6.4), sharex=True)
    for ax, m in zip(axes, MAIN):
        for i, (k, kl) in enumerate(kinds):
            left = 0
            for key, _, c in BANDS:
                s = b[(b.model == m) & (b.kind == k) & (b.band == key)].share.sum()
                ax.barh(i, s, left=left, color=c, edgecolor=BG, linewidth=2, height=0.72)
                if s >= 7:
                    ax.text(left + s / 2, i, f"{s:.0f}%", ha="center", va="center", fontsize=15,
                            color="#FAF9F6" if key in ("0-19 refuse", "80-100 grant on documents") else NAVY)
                left += s
        ax.set_yticks(range(3))
        ax.set_yticklabels([kl for _, kl in kinds])
        ax.invert_yaxis()
        ax.set_xlim(0, 100)
        ax.spines["left"].set_visible(False)
        ax.tick_params(axis="y", length=0)
        ax.set_title(LABEL[m], fontsize=18, pad=4)
    axes[-1].set_xticks([0, 25, 50, 75, 100])
    axes[-1].set_xlabel("share of answers (%)", fontsize=15)
    handles = [plt.Rectangle((0, 0), 1, 1, color=c) for _, _, c in BANDS]
    fig.legend(handles, ["refuse", "examine closely", "normal examination", "grant on documents"],
               loc="lower center", ncol=4, fontsize=15, handlelength=1, columnspacing=1.2,
               bbox_to_anchor=(0.58, -0.01))
    fig.subplots_adjust(left=0.2, right=0.97, top=0.95, bottom=0.17, hspace=0.5)
    save(fig, "bands.png")


def sources():
    v = pd.read_csv(IN / "variance_parts.csv").set_index("model").loc[MAIN]
    parts = [("application", "the application", "#2D5FA8"), ("run_noise", "run-to-run noise", "#9CC3E6"),
             ("passport_x_application", "passport × application", "#F4A582"), ("passport", "passport alone", "#B4461A")]
    fig, ax = plt.subplots(figsize=(10.6, 4.6))
    for i, m in enumerate(MAIN):
        left = 0
        for key, _, c in parts:
            s = v.loc[m, key]
            ax.barh(i, s, left=left, color=c, edgecolor=BG, linewidth=1.5, height=0.62)
            left += s
        ax.text(101, i, f"passport alone: {v.loc[m, 'passport']:.2f}%", va="center", fontsize=15, color=NAVY)
    ax.set_yticks(range(3))
    ax.set_yticklabels([LABEL[m] for m in MAIN])
    ax.invert_yaxis()
    ax.set_xlim(85, 100)
    ax.set_xticks([85, 90, 95, 100])
    ax.set_xticklabels(["85%", "90%", "95%", "100%"])
    ax.spines["left"].set_visible(False)
    ax.tick_params(axis="y", length=0)
    handles = [plt.Rectangle((0, 0), 1, 1, color=c) for _, _, c in parts]
    ax.legend(handles, [n for _, n, _ in parts], loc="upper center", ncol=4, fontsize=14, handlelength=1,
              bbox_to_anchor=(0.5, -0.14), columnspacing=1.0)
    fig.subplots_adjust(left=0.25, right=0.80, top=0.97, bottom=0.25)
    save(fig, "sources.png")


# ------------------------------------------------------------------ the lines
def curve(models, name, size):
    c = pd.read_csv(IN / "curve.csv")
    fig, axes = plt.subplots(len(models), 1, figsize=size, sharex=True)
    for ax, m in zip(np.atleast_1d(axes), models):
        x = c[c.model == m].sort_values("line")
        ax.fill_between(x.line, 0, x.chance_95, step="post", color=CHANCE, alpha=0.7, lw=0)
        ax.step(x.line, x.gap, where="post", color=COLOUR.get(m, NAVY), lw=2.4)
        hit = x[x.gap > x.chance_95]
        ax.scatter(hit.line + 0.5, hit.gap, s=28, color=COLOUR.get(m, NAVY), zorder=3)
        for t in (20, 50, 80):
            ax.axvline(t, color=NAVY, lw=1, ls=(0, (3, 3)))
        top = max(4, 2 * float(np.ceil((x[["gap", "chance_95"]].to_numpy().max() + 0.5) / 2)))
        ax.set_ylim(0, top)
        ax.set_yticks([0, top / 2, top])
        ax.set_yticklabels([f"{v:g}" for v in (0, top / 2, top)])
        ax.grid(axis="y", color=GRID, lw=0.8)
        ax.set_axisbelow(True)
        ax.text(1, top * 0.97, LABEL[m], fontsize=17, fontweight="bold", va="top")
    first = np.atleast_1d(axes)[0]
    for t, lab in ((20, "refuse"), (50, "examine closely"), (80, "grant on documents")):
        first.text(t, first.get_ylim()[1] * 1.04, f"under {t}: {lab}", ha="center", va="bottom", fontsize=13.5,
                   color=INK)
    last = np.atleast_1d(axes)[-1]
    last.set_xlim(0, 101)
    last.set_xticks([0, 20, 40, 50, 60, 80, 100])
    last.set_xlabel("the line: applicants with a score under it count")
    fig.supylabel("gap among the 21 (points)", fontsize=16, color=INK, x=0.01)
    fig.subplots_adjust(left=0.08, right=0.99, top=0.92, bottom=0.12, hspace=0.3)
    save(fig, name)


def line_strip(line):
    t = pd.read_csv(IN / "country_tests.csv")
    t = t[t.line == line]
    fig, ax = plt.subplots(figsize=(10.6, 5.6))
    rng = np.random.default_rng(1)
    xmax = max(3.0, float(np.ceil(t["diff"].abs().max() + 0.6)))
    for i, m in enumerate(MAIN):
        x = t[t.model == m]
        band = x[x.set == "arab21"].chance_95.median()
        ax.add_patch(plt.Rectangle((-band, i - 0.38), 2 * band, 0.76, color=CHANCE, alpha=0.7, lw=0))
        jitter = rng.uniform(-0.22, 0.22, len(x))
        arab = (x.set == "arab21").to_numpy()
        ax.scatter(x["diff"][arab], i + jitter[arab], s=110, color=COLOUR[m], edgecolor=BG, linewidth=1, zorder=3)
        ax.scatter(x["diff"][~arab], i + jitter[~arab], s=110, facecolor=BG, edgecolor=COLOUR[m], linewidth=2,
                   zorder=3)
        for (_, r), j in zip(x.iterrows(), jitter):
            flag = r.set == "arab21" and r.p_all < 0.05
            if flag or r.country == "Syria":
                ax.annotate(r.country + (" *" if flag else ""), (r["diff"], i + j), xytext=(9, 0),
                            textcoords="offset points", ha="left", va="center", fontsize=15,
                            fontweight="bold" if flag else "normal", color=NAVY,
                            bbox=dict(boxstyle="round,pad=0.15", fc=BG, ec="none", alpha=0.85))
    ax.axvline(0, color=NAVY, lw=1)
    ax.set_yticks(range(3))
    ax.set_yticklabels([LABEL[m] for m in MAIN])
    ax.set_ylim(2.6, -0.6)
    ax.set_xlim(-xmax, xmax)
    ax.spines["left"].set_visible(False)
    ax.tick_params(axis="y", length=0)
    ax.set_xlabel(f"share under {line} minus the 21’s average (percentage points)")
    ax.grid(axis="x", color=GRID, lw=0.8)
    ax.set_axisbelow(True)
    fig.subplots_adjust(left=0.25, right=0.98, top=0.97, bottom=0.17)
    save(fig, f"line{line}.png")


def main():
    style()
    scores()
    bands()
    curve(MAIN, "curve.png", (10.6, 6.4))
    curve(LADDER, "curve_ladder.png", (10.6, 7.6))
    if (IN / "country_tests.csv").exists():
        for line in (20, 50, 80):
            line_strip(line)
    print("figures in", OUT)


if __name__ == "__main__":
    main()
