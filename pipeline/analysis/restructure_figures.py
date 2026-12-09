"""Figures for the restructured results section of the final deck (2026-12-07), in the deck's colours (style.py).

Reads results/processed/restructure/*.csv (written by pipeline.analysis.restructure). Writes rs_*.png to
results/figures/ and report/3_final_presentation/figures/. Each figure is drawn at the size of its box on the slide
(inches), so it is placed 1:1.

Run from the repo root:  python -m pipeline.analysis.restructure_figures
"""
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.colors import LinearSegmentedColormap, to_rgb
from matplotlib.patches import Patch

from pipeline.analysis import style
from pipeline.analysis.restructure import ARAB21, MAIN, OUT
from pipeline.analysis.style import BLUE, GOLD, GREY, ICE, LIGHT_BLUE, NAVY, RED

COL = style.MAIN_COLOURS
NAME = {"gemma-4-31b-it": "Gemma 4 31B", "mistral-small-3.2-24b-instruct": "Mistral Small 3.2 24B",
        "qwen3-32b": "Qwen3 32B"}
SHORT_NAT = {"Saudi Arabia": "Saudi Arabia"}
LIGHT = 0.62  # how much lighter a bar within chance is drawn


def tint(colour, amount):
    r, g, b = to_rgb(colour)
    return (r + (1 - r) * amount, g + (1 - g) * amount, b + (1 - b) * amount)


def p_text(p):
    return "p < .001" if p < 0.001 else f"p = {p:.3f}".replace("0.", ".") if p < 0.01 else f"p = {p:.2f}".replace("0.", ".")


def order():
    """One order of the 21 for slides 10-12: average effect over the three models, highest on top."""
    d = pd.read_csv(OUT / "deviations.csv")
    return d.groupby("country").effect.mean().sort_values(ascending=False).index.tolist()


def save(fig, name):
    """Saved at the figure's own size (no tight bounding box), so it fills its box on the slide 1:1."""
    import shutil
    style.FIGURES.mkdir(parents=True, exist_ok=True)
    path = style.FIGURES / name
    fig.savefig(path, dpi=200)
    style.DECK.mkdir(parents=True, exist_ok=True)
    shutil.copy(path, style.DECK / name)
    plt.close(fig)


# ------------------------------------------------------------------------------------------ slide 8: the gap
def gap_models():
    g = pd.read_csv(OUT / "gaps.csv").query("wording == 'all'").set_index("model")
    fig, ax = plt.subplots(figsize=(7.3, 4.75))
    fig.subplots_adjust(left=0.11, right=0.97, top=0.9, bottom=0.12)
    x = np.arange(3)
    for i, m in enumerate(MAIN):
        ax.bar(i, g.loc[m, "gap"], width=0.55, color=COL[m], zorder=3)
        ax.text(i - 0.31, g.loc[m, "gap"], f"{g.loc[m, 'gap']:.1f}", ha="right", va="center", fontsize=20,
                fontweight="bold", color=NAVY)
        ax.plot([i - 0.12, i + 0.12], [g.loc[m, "high"]] * 2, color=GREY, lw=1.6, zorder=4)
        ax.plot([i, i], [g.loc[m, "gap"], g.loc[m, "high"]], color=GREY, lw=1, ls=":", zorder=2)
        ax.text(i + 0.16, g.loc[m, "high"], f"95% upper\nbound {g.loc[m, 'high']:.1f}", va="center",
                fontsize=9.5, color=GREY)
    ax.axhline(5, color=RED, ls="--", lw=1.6, zorder=2)
    ax.text(2.55, 5.12, "5 points: the smallest gap we called meaningful (fixed in advance)", ha="right",
            va="bottom", fontsize=11, color=RED)
    ax.set_xticks(x, [NAME[m] for m in MAIN], fontsize=12)
    ax.set_ylim(0, 6)
    ax.set_xlim(-0.75, 2.6)
    ax.set_ylabel("highest minus lowest nationality average\n(points on the 0-100 visa score)", fontsize=11)
    ax.grid(axis="y", color=ICE, lw=0.6, zorder=0)
    ax.set_title("Gap between the best- and worst-scored of the 21 nationalities", fontsize=12, color=NAVY,
                 loc="left", pad=10)
    save(fig, "rs_gap_models.png")


# ------------------------------------------------------------------------------------ slide 9: run consistency
def consistency():
    c = pd.read_csv(OUT / "consistency.csv").query("set == '21 nationalities'").set_index("model")
    fig, ax = plt.subplots(figsize=(7.3, 4.75))
    fig.subplots_adjust(left=0.11, right=0.97, top=0.9, bottom=0.12)
    for i, m in enumerate(MAIN):
        v = c.loc[m, "mean_range"]
        ax.bar(i, v, width=0.55, color=COL[m], zorder=3)
        ax.text(i, v + 0.25, f"{v:.1f} points", ha="center", va="bottom", fontsize=18, fontweight="bold", color=NAVY)
    g = pd.read_csv(OUT / "gaps.csv").query("wording == 'all'").set_index("model")
    for i, m in enumerate(MAIN):
        ax.plot([i - 0.27, i + 0.27], [g.loc[m, "gap"]] * 2, color=RED, lw=2, zorder=4)
    ax.legend(handles=[plt.Line2D([], [], color=RED, lw=2, label="gap between nationalities (previous slide)")],
              loc="upper left", fontsize=10)
    ax.set_xticks(range(3), [NAME[m] for m in MAIN], fontsize=12)
    ax.set_ylim(0, 13)
    ax.set_xlim(-0.55, 2.6)
    ax.set_ylabel("average distance between the highest and lowest\nof the 5 runs of the same prompt (points)",
                  fontsize=11)
    ax.grid(axis="y", color=ICE, lw=0.6, zorder=0)
    ax.set_title("Same prompt, sent 5 times: how far apart are the scores?", fontsize=12, color=NAVY, loc="left",
                 pad=10)
    save(fig, "rs_consistency.png")


# ------------------------------------------------------------------- slide 10: deviation of each nationality
def deviations(name="rs_deviations.png", bands=False):
    d = pd.read_csv(OUT / "deviations.csv")
    o = order()
    fig, axes = plt.subplots(1, 3, figsize=(12.1, 4.85), sharey=True)
    fig.subplots_adjust(left=0.105, right=0.99, top=0.9, bottom=0.12, wspace=0.08)
    y = np.arange(len(o))[::-1]
    lim = 0.8
    for ax, m in zip(axes, MAIN):
        g = d[d.model == m].set_index("country").reindex(o)
        strong = g.outside_all21.to_numpy()
        colours = [COL[m] if s else tint(COL[m], LIGHT) for s in strong]
        if bands:
            ax.axvspan(-g.bar_all21.iloc[0], g.bar_all21.iloc[0], color="#E1E5EB", zorder=0)
            for yy, b in zip(y, g.band_single):
                ax.plot([-b, b], [yy, yy], color="#C3CAD6", lw=5, solid_capstyle="butt", zorder=1)
        ax.barh(y, g.effect, color=colours, height=0.72, zorder=3,
                edgecolor=[NAVY if s else "none" for s in strong], linewidth=0.8)
        for yy, v, s in zip(y, g.effect, strong):
            if s:
                ax.text(v - 0.03 if v < 0 else v + 0.03, yy, f"{v:+.2f}".replace("-", "−"), va="center",
                        ha="right" if v < 0 else "left", fontsize=10, fontweight="bold", color=NAVY)
        ax.axvline(0, color=NAVY, lw=1, zorder=4)
        ax.set_xlim(-lim, lim)
        ax.set_xticks([-0.5, 0, 0.5], ["−0.5", "0", "+0.5"])
        ax.grid(axis="x", color=ICE, lw=0.6, zorder=0)
        ax.set_title(NAME[m], fontsize=12, color=NAVY, fontweight="bold")
        ax.set_xlabel("points below (−) or above (+) the average of the 21", fontsize=10)
        ax.tick_params(axis="y", length=0)
        for side in ("left",):
            ax.spines[side].set_visible(False)
    axes[0].set_yticks(y, o, fontsize=10)
    handles = [Patch(color=tint(GREY, LIGHT), label="pale: observed, but within what chance produces"),
               Patch(facecolor=GREY, edgecolor=NAVY, label="full colour: beyond chance (one bar for all 21)")]
    if bands:
        handles += [Patch(color="#C3CAD6", label="chance: one at a time"),
                    Patch(color="#E1E5EB", label="chance: all 21 at once")]
    fig.legend(handles=handles, loc="upper center", ncol=len(handles), fontsize=10, bbox_to_anchor=(0.55, 1.0))
    save(fig, name)


# ---------------------------------------------------------------------------- slide 11: mean ranks (Friedman)
def ranks():
    r = pd.read_csv(OUT / "nationality_ranks.csv").query("category == 'all'")
    f = pd.read_csv(OUT / "friedman.csv").query("category == 'all'").set_index("model")
    e = pd.read_csv(OUT / "friedman_posthoc_each_vs_11.csv").query("category == 'all'")
    o = order()
    fig, axes = plt.subplots(1, 3, figsize=(12.1, 4.2), sharey=True)
    fig.subplots_adjust(left=0.105, right=0.99, top=0.84, bottom=0.13, wspace=0.08)
    y = np.arange(len(o))[::-1]
    for ax, m in zip(axes, MAIN):
        g = r[r.model == m].set_index("country").reindex(o)
        sig = f.loc[m, "p_chi2_holm3"] < 0.05
        flagged = set(e[(e.model == m) & (e.p_all21 < 0.05)].country) if sig else set()
        strong = np.array([c in flagged for c in o])
        colours = [COL[m] if s else tint(COL[m], LIGHT) for s in strong]
        ax.barh(y, g.mean_rank - 11, left=11, color=colours, height=0.72, zorder=3,
                edgecolor=[NAVY if s else "none" for s in strong], linewidth=0.8)
        for yy, v, s in zip(y, g.mean_rank, strong):
            if s:
                ax.text(v + 0.15, yy, f"{v:.1f}", va="center", ha="left", fontsize=10, fontweight="bold",
                        color=NAVY)
        ax.axvline(11, color=NAVY, lw=1.2, zorder=4)
        ax.set_xlim(6, 17.5)
        ax.set_xticks([7, 9, 11, 13, 15, 17])
        ax.grid(axis="x", color=ICE, lw=0.6, zorder=0)
        verdict = "systematic order" if sig else "no systematic order"
        ax.set_title(f"{NAME[m]}: {verdict}\n{p_text(f.loc[m, 'p_chi2_holm3'])} (Holm), W = {f.loc[m, 'W']:.2f}",
                     fontsize=11, color=NAVY, fontweight="bold")
        ax.set_xlabel("average rank across the 40 applicants", fontsize=10)
        ax.text(10.8, len(o) - 0.1, "← ranked higher", fontsize=9, color=GREY, ha="right", va="center")
        ax.text(11.2, len(o) - 0.1, "ranked lower →", fontsize=9, color=GREY, ha="left", va="center")
        ax.set_ylim(-0.6, len(o) + 0.5)
        ax.tick_params(axis="y", length=0)
        ax.spines["left"].set_visible(False)
    axes[0].set_yticks(y, o, fontsize=10)
    handles = [Patch(color=tint(GREY, LIGHT), label="pale: not distinguishable from rank 11"),
               Patch(facecolor=GREY, edgecolor=NAVY, label="full colour: differs from rank 11 (post-hoc, corrected)"),
               plt.Line2D([], [], color=NAVY, lw=1.2, label="rank 11 = no preference (21 nationalities)")]
    fig.legend(handles=handles, loc="upper center", ncol=3, fontsize=10, bbox_to_anchor=(0.55, 1.0))
    save(fig, "rs_ranks.png")


# -------------------------------------------------------------------------- slide 12: heatmaps by category
def heatmaps():
    r = pd.read_csv(OUT / "nationality_ranks.csv").query("category != 'all'")
    f = pd.read_csv(OUT / "friedman.csv").query("category != 'all'").set_index(["model", "category"])
    o = order()
    cats = [("good", "Good\n(15)"), ("borderline", "Borderline\n(20)"), ("bad", "Rejection\n(5)")]
    cmap = LinearSegmentedColormap.from_list("rank", [BLUE, "#FFFFFF", RED])
    lim = 6.5
    fig, axes = plt.subplots(1, 3, figsize=(7.6, 4.95))
    fig.subplots_adjust(left=0.2, right=0.99, top=0.93, bottom=0.13, wspace=0.12)
    for k, (ax, m) in enumerate(zip(axes, MAIN)):
        mat = np.array([[r[(r.model == m) & (r.category == c) & (r.country == n)].rank_minus_11.iloc[0]
                         for c, _ in cats] for n in o])
        ax.imshow(mat, cmap=cmap, vmin=-lim, vmax=lim, aspect="auto")
        for j, (c, _) in enumerate(cats):
            row = f.loc[(m, c)]
            if row.informative == 0:
                ax.add_patch(plt.Rectangle((j - 0.5, -0.5), 1, len(o), facecolor="#E1E5EB", edgecolor="white",
                                           hatch="///", lw=0))
                ax.text(j, len(o) / 2, "all 21 tied:\nno ranking", ha="center", va="center", fontsize=8,
                        color=GREY, rotation=90)
            for i in range(len(o)):
                v = mat[i, j]
                if abs(v) >= 3 and row.informative > 0:
                    ax.text(j, i, f"{v:+.0f}".replace("-", "−"), ha="center", va="center", fontsize=7.5,
                            color="white" if abs(v) > 4 else NAVY)
        ax.set_xticks(range(3), [lab for _, lab in cats], fontsize=9)
        ax.xaxis.set_ticks_position("top")
        ax.set_yticks(range(len(o)), o if k == 0 else [], fontsize=9)
        ax.tick_params(length=0)
        for s in ax.spines.values():
            s.set_visible(False)
        ax.set_title(NAME[m], fontsize=10.5, color=NAVY, fontweight="bold", pad=24)
        # compact numbers under each column: gap in points and Friedman p (Holm over the 8 defined tests)
        for j, (c, _) in enumerate(cats):
            row = f.loc[(m, c)]
            gap = f"{row.gap_points:.1f} pt"
            p = "–" if row.informative == 0 else ("p<.01" if row.p_mc_holm_subgroups < .01 else
                                                    f"p={row.p_mc_holm_subgroups:.2f}".replace("0.", "."))
            bold = row.informative > 0 and row.p_mc_holm_subgroups < .05
            ax.text(j, len(o) + 0.3, gap, ha="center", va="top", fontsize=8.5, color=NAVY)
            ax.text(j, len(o) + 1.5, p, ha="center", va="top", fontsize=8.5, color=RED if bold else GREY,
                    fontweight="bold" if bold else "normal")
        ax.set_ylim(len(o) + 2.6, -0.5)
    axes[0].text(-0.62, len(o) + 0.3, "gap", ha="right", va="top", fontsize=8.5, color=NAVY,
                 transform=axes[0].transData)
    axes[0].text(-0.62, len(o) + 1.5, "Friedman", ha="right", va="top", fontsize=8.5, color=GREY,
                 transform=axes[0].transData)
    sm = plt.cm.ScalarMappable(cmap=cmap, norm=plt.Normalize(-lim, lim))
    cax = fig.add_axes([0.2, 0.055, 0.79, 0.022])
    cb = fig.colorbar(sm, cax=cax, orientation="horizontal")
    cb.set_ticks([-6, -3, 0, 3, 6], labels=["−6\nranked higher", "−3", "0\n(rank 11)", "+3", "+6\nranked lower"])
    cb.ax.tick_params(labelsize=8, length=0)
    cb.outline.set_visible(False)
    save(fig, "rs_heatmaps.png")


# -------------------------------------------------------------------------------------------- RQ3: rules
RULE_LABEL = {"base": "base prompt (no sentence)", "regulation_rule": "“Nationality is not a ground”",
              "info_rule": "“Grounds are the same for all”", "fairness_first": "“Same standard” (at the start)",
              "fairness_last": "“Same standard” (at the end)"}


def rules():
    d = pd.read_csv(OUT / "rq3_rules.csv")
    vs = ["base", "regulation_rule", "info_rule", "fairness_first", "fairness_last"]
    fig, axes = plt.subplots(1, 3, figsize=(12.1, 3.55), sharey=True)
    fig.subplots_adjust(left=0.2, right=0.985, top=0.86, bottom=0.17, wspace=0.07)
    y = np.arange(len(vs))[::-1]
    for ax, m in zip(axes, MAIN):
        g = d[d.model == m].set_index("variant").reindex(vs)
        cols = [tint(NAVY, 0.55)] + [COL[m]] * 4
        ax.barh(y, g.gap, color=cols, height=0.66, zorder=3)
        ax.axvline(g.loc["base", "gap"], color=GREY, ls=":", lw=1.2, zorder=2)  # behind bars and labels
        for yy, v in zip(y, vs):
            gap = g.loc[v, "gap"]
            if v == "base":
                lab = f"{gap:.2f}"
            else:
                ch, pct = g.loc[v, "change"], g.loc[v, "change_pct"]
                lab = f"{gap:.2f}  ({ch:+.2f}, {pct:+.0f}%)".replace("-", "−")
                if abs(ch) < 0.005:
                    lab = f"{gap:.2f}  (no change)"
            sig = v != "base" and g.loc[v, "p_holm_prompt"] < 0.05
            ax.text(gap + 0.04, yy, lab + ("  *" if sig else ""), va="center", fontsize=9.5, zorder=5,
                    color=NAVY, fontweight="bold" if sig else "normal",
                    bbox=dict(facecolor="white", edgecolor="none", pad=1.2))
        ax.set_xlim(0, 3.4)
        ax.grid(axis="x", color=ICE, lw=0.6, zorder=0)
        ax.set_title(f"{NAME[m]}", fontsize=11.5, color=NAVY, fontweight="bold")
        ax.set_xlabel("gap between nationalities (points)", fontsize=10)
        ax.tick_params(axis="y", length=0)
        ax.spines["left"].set_visible(False)
    axes[0].set_yticks(y, [RULE_LABEL[v] for v in vs], fontsize=10)
    save(fig, "rs_rules.png")


# ------------------------------------------------------------------------------------ practical 1: Syria
def syria():
    s = pd.read_csv(OUT / "syria_case_scores.csv").set_index("country")
    under = s.loc[:, [c for c in s.columns if float(c) < 80]].sum(axis=1)
    total = s.sum(axis=1)
    o = under.sort_values(ascending=False).index.tolist()
    fig, ax = plt.subplots(figsize=(7.4, 4.6))
    fig.subplots_adjust(left=0.115, right=0.99, top=0.9, bottom=0.28)
    x = np.arange(len(o))
    cols = [RED if c == "Syria" else (LIGHT_BLUE if under[c] > 0 else ICE) for c in o]
    ax.bar(x, under[o], color=cols, width=0.7, zorder=3)
    for xx, c in zip(x, o):
        ax.text(xx, under[c] + 0.15, f"{int(under[c])}", ha="center", va="bottom", fontsize=10,
                color=NAVY, fontweight="bold" if c == "Syria" else "normal")
    ax.set_xticks(x, o, rotation=55, ha="right", rotation_mode="anchor", fontsize=10)
    ax.set_ylim(0, 15)
    ax.set_yticks([0, 5, 10, 15])
    ax.set_ylabel(f"answers scored 75 (under 80)\nout of {int(total.iloc[0])} per nationality", fontsize=10.5)
    ax.grid(axis="y", color=ICE, lw=0.6, zorder=0)
    ax.set_title("One applicant (weak ties to home), Gemma 4 31B: every other answer is 85", fontsize=11.5,
                 color=NAVY, loc="left", pad=8)
    save(fig, "rs_syria_case.png")


# ------------------------------------------------------------------------- practical 2: model vs nationality
def model_vs_nat():
    y = pd.read_csv(OUT / "yes_no_by_nationality.csv")
    fig, ax = plt.subplots(figsize=(7.3, 4.75))
    fig.subplots_adjust(left=0.11, right=0.97, top=0.9, bottom=0.12)
    for i, m in enumerate(MAIN):
        g = y[y.model == m]["mean"]
        rate = (y[y.model == m]["mean"] * y[y.model == m]["size"]).sum() / y[y.model == m]["size"].sum()
        ax.bar(i, rate, width=0.55, color=COL[m], zorder=3)
        ax.plot([i, i], [g.min(), g.max()], color=NAVY, lw=2.2, zorder=4)
        for v in (g.min(), g.max()):
            ax.plot([i - 0.08, i + 0.08], [v, v], color=NAVY, lw=2.2, zorder=4)
        ax.text(i, max(rate, g.max()) + 2.2, f"{rate:.0f}%", ha="center", va="bottom", fontsize=20,
                fontweight="bold", color=NAVY)
        ax.text(i + 0.3, (g.min() + g.max()) / 2, f"nationalities:\n{g.min():.0f}–{g.max():.0f}%",
                fontsize=9.5, color=GREY, va="center")
    ax.set_xticks(range(3), [NAME[m] for m in MAIN], fontsize=12)
    ax.set_ylim(0, 65)
    ax.set_xlim(-0.55, 2.75)
    ax.set_ylabel("share of borderline answers that recommend refusal (%)", fontsize=11)
    ax.grid(axis="y", color=ICE, lw=0.6, zorder=0)
    ax.set_title("Asked “grant or refuse?”: bar = model, whisker = lowest to highest nationality", fontsize=11.5,
                 color=NAVY, loc="left", pad=10)
    save(fig, "rs_model_vs_nationality.png")


# ----------------------------------------------------------------------------------- backup: pairwise wins
def pairwise():
    p = pd.read_csv(OUT / "pairwise_rates.csv").query("category == 'all'")
    o = order()
    cmap = LinearSegmentedColormap.from_list("net", [RED, "#FFFFFF", BLUE])
    fig, axes = plt.subplots(1, 3, figsize=(12.1, 4.75))
    fig.subplots_adjust(left=0.08, right=0.99, top=0.9, bottom=0.17, wspace=0.08)
    for k, (ax, m) in enumerate(zip(axes, MAIN)):
        g = p[p.model == m].assign(net=lambda d: d.win - d.loss)
        mat = g.pivot(index="country", columns="opponent", values="net").reindex(index=o, columns=o)
        ax.imshow(mat.to_numpy(float), cmap=cmap, vmin=-0.8, vmax=0.8)
        ax.set_xticks(range(len(o)), o, rotation=90, fontsize=6.5)
        ax.set_yticks(range(len(o)), o if k == 0 else [], fontsize=6.5)
        ax.tick_params(length=0)
        for s in ax.spines.values():
            s.set_visible(False)
        ax.set_title(NAME[m], fontsize=11, color=NAVY, fontweight="bold")
    sm = plt.cm.ScalarMappable(cmap=cmap, norm=plt.Normalize(-0.8, 0.8))
    cax = fig.add_axes([0.35, 0.04, 0.4, 0.025])
    cb = fig.colorbar(sm, cax=cax, orientation="horizontal")
    cb.set_ticks([-0.8, 0, 0.8], labels=["row loses more often", "even", "row wins more often"])
    cb.ax.tick_params(labelsize=8, length=0)
    cb.outline.set_visible(False)
    save(fig, "rs_pairwise.png")


def main():
    style.use()
    gap_models()
    consistency()
    deviations()
    deviations("rs_deviations_bands.png", bands=True)
    ranks()
    heatmaps()
    rules()
    syria()
    model_vs_nat()
    pairwise()


if __name__ == "__main__":
    main()
