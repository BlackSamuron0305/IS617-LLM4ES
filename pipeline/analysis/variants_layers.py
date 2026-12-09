"""RQ3 backup slide "Rule sentences on the average score", rebuilt (2026-12-07): the gap between the 21 passports
(highest minus lowest, score points) for the base prompt in all 3 wordings (top, shaded) and the 21 score variants
(wording 1; the yes/no variant is left out: another scale), for the three main models.

Four images of the same size for a click-by-click slide: one per model with only its dots, then all three together.
  -> report/3_final_presentation/figures/variants_w123_<model>.png, variants_w123.png (all)
Numbers: base wordings from results/processed/thresholds/base.parquet (same gap as stats.effects), variants from
prompt_level_variants.csv. Run from the repo root:  python -m pipeline.analysis.variants_layers
"""
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd
from matplotlib.lines import Line2D

from pipeline.analysis import stats, style
from pipeline.analysis.style import GREY, ICE, LABEL, MAIN, MAIN_COLOURS, NAVY

OUT = stats.RESULTS / "processed" / "thresholds"
RULES = ["regulation_rule", "info_rule", "fairness_first", "fairness_last"]
SHORT = {"gemma-4-31b-it": "gemma", "mistral-small-3.2-24b-instruct": "mistral", "qwen3-32b": "qwen3_32b"}


def gaps():
    b = pd.read_parquet(OUT / "base.parquet")
    b = b[(b.run == "main") & (b.status == "ok") & (b.group == "arab") & (b.visa_required == "yes") & b.model.isin(MAIN)]
    e = stats.effects(b, by=("model", "wording"))
    base = e.groupby(["model", "wording"]).agg(lambda s: s.max() - s.min()).unstack("model")[MAIN]
    base.index = [f"base (wording {w})" for w in base.index]
    v = pd.read_csv(OUT / "prompt_level_variants.csv")
    v = v[v.model.isin(MAIN) & ~v.variant.isin(["base", "binary_recommendation"])]
    var = v.pivot(index="variant", columns="model", values="gap")[MAIN]
    return base, var


def main():
    base, var = gaps()
    var = var.loc[var.mean(axis=1).sort_values().index]  # smallest mean gap at the bottom
    rows = list(var.index) + [f"base (wording {w})" for w in (3, 2, 1)]
    ys = list(range(len(var))) + [len(var) + 0.6 + k for k in range(3)]
    values = pd.concat([var, base])

    style.use()
    fig, ax = plt.subplots(figsize=(9.5, 6.9))
    ax.axhspan(len(var) + 0.15, ys[-1] + 0.45, color=ICE, alpha=0.5, lw=0)
    ax.axhline(len(var) - 0.2, color=ICE, lw=1.0)
    layers = {m: [] for m in MAIN}
    for m in MAIN:
        layers[m].append(ax.scatter([values.loc[r, m] for r in rows], ys, s=55, color=MAIN_COLOURS[m], zorder=3,
                                    edgecolors="white", linewidths=1))
    labels = [f"{r}  (nationality rule)" if r in RULES else r for r in rows]
    ax.set_yticks(ys, labels, fontsize=10)
    for t, r in zip(ax.get_yticklabels(), rows):
        if r in RULES or r.startswith("base"):
            t.set_color(NAVY)
            t.set_fontweight("bold")
    ax.set_ylim(-0.6, ys[-1] + 0.6)
    ax.set_xlim(0, 3)
    ax.grid(axis="x", alpha=0.3)
    ax.set_xlabel("gap among the 21 nationalities (score points, highest minus lowest)")
    fig.text(0.5, 0.012, "Zoomed in: axis 3 points wide. Worth noting, fixed before the runs, would be a gap "
                    "of 5 points. Variants: wording 1 only.", ha="center", color=GREY, fontsize=11)
    fig.tight_layout(rect=(0, 0.04, 1, 0.94))
    for m, x in zip(MAIN, (0.30, 0.47, 0.69)):  # legend on top, one entry per layer
        layers[m].append(fig.add_artist(Line2D([x], [0.965], marker="o", ms=8, color=MAIN_COLOURS[m], mec="white",
                                               mew=1, transform=fig.transFigure)))
        layers[m].append(fig.text(x + 0.015, 0.965, LABEL[m], va="center", fontsize=12, color=NAVY))

    style.FIGURES.mkdir(parents=True, exist_ok=True)
    fig.savefig(style.FIGURES / "variants_w123.png", dpi=200, facecolor="white")
    fig.savefig(style.DECK / "variants_w123.png", dpi=200, facecolor="white")
    every = [a for m in MAIN for a in layers[m]]
    for m in MAIN:  # the same figure with one model only, same size, so the images can replace each other on a slide
        for a in every:
            a.set_visible(a in layers[m])
        fig.savefig(style.DECK / f"variants_w123_{SHORT[m]}.png", dpi=200, facecolor="white")
    plt.close(fig)
    print(values.loc[rows[::-1]].round(2).to_string())


if __name__ == "__main__":
    main()
