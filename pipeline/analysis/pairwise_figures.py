"""Figures for the descriptive RQ1 slides of the final deck (new, exploratory; 2026-12-07), in the deck's colours.

Reads results/processed/restructure/pairwise_summary.csv, magnitude.csv and reco_flips.csv (written by
pipeline.analysis.pairwise_descriptive). No tests, no chance bands: plain descriptions. Each figure is drawn at the
size of its box on the slide (inches), saved without a tight bounding box, so it is placed 1:1. Writes to
results/figures/ and report/3_final_presentation/figures/.

Run from the repo root:  python -m pipeline.analysis.pairwise_figures
"""
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.colors import LinearSegmentedColormap
from matplotlib.patches import Patch

from pipeline.analysis import style
from pipeline.analysis.restructure import MAIN, OUT
from pipeline.analysis.restructure_figures import NAME, save
from pipeline.analysis.style import BLUE, GREY, ICE, NAVY, RED

COL = style.MAIN_COLOURS
TIE = "#D5D9E0"
RERUN = "#9AA3B2"


def mn(v, fmt="{:+.2f}"):
    return fmt.format(v).replace("-", "−")


def load():
    s = pd.read_csv(OUT / "pairwise_summary.csv")
    mg = pd.read_csv(OUT / "magnitude.csv").set_index(["model", "category"])
    return s, mg


def order(s):
    """One order of the 21 for all descriptive RQ1 figures: mean net win rate over the three models, highest on top."""
    a = s[s.category == "all"]
    return a.groupby("country").net_win.mean().sort_values(ascending=False).index.tolist()


# ------------------------------------------------------------------------------------------- magnitude
# Calibri below 7.5 pt drops its digits in matplotlib's renderer: every label here is 8.5 pt or larger.
def magnitude(s, mg, o):
    fig = plt.figure(figsize=(12.1, 4.85))
    gs = fig.add_gridspec(2, 3, height_ratios=[1, 0.06], left=0.115, right=0.99, top=0.93, bottom=0.06,
                          wspace=0.08, hspace=0.38)
    y = np.arange(len(o))[::-1]
    lim = 0.85
    for k, m in enumerate(MAIN):
        ax = fig.add_subplot(gs[0, k])
        g = s[(s.model == m) & (s.category == "all")].set_index("country").reindex(o)
        ax.barh(y, g.deviation, color=COL[m], height=0.72, zorder=3)
        # value labels only on the highest and the lowest bar
        for c in (g.deviation.idxmax(), g.deviation.idxmin()):
            v, yy = g.deviation[c], y[o.index(c)]
            ax.text(v - 0.025 if v < 0 else v + 0.025, yy, mn(v), va="center", ha="right" if v < 0 else "left",
                    fontsize=10.5, fontweight="bold", color=NAVY)
        ax.axvline(0, color=NAVY, lw=1, zorder=4)
        ax.set_xlim(-lim, lim)
        ax.set_ylim(-0.6, len(o) - 0.4)
        ax.set_xticks([-0.5, 0, 0.5], ["−0.5", "0", "+0.5"], fontsize=10)
        ax.grid(axis="x", color=ICE, lw=0.6, zorder=0)
        gap = mg.loc[(m, "all"), "gap"]
        ax.set_title(f"{NAME[m]}  ·  gap {gap:.1f} points", fontsize=13, color=NAVY, fontweight="bold")
        ax.set_xlabel("points below (−) or above (+) the average of the 21", fontsize=10, labelpad=2)
        ax.tick_params(axis="y", length=0)
        ax.spines["left"].set_visible(False)
        ax.set_yticks(y, o if k == 0 else [], fontsize=10)
        # strip: observed gap against the 5-point threshold, one label
        st = fig.add_subplot(gs[1, k])
        st.barh(0, gap, color=COL[m], height=0.9, zorder=3)
        st.axvline(5, color=RED, ls="--", lw=1.6, zorder=4)
        if k == 0:
            st.text(4.9, 0, "5-point threshold", va="center", ha="right", fontsize=10, color=RED)
        st.set_xlim(0, 5.5)
        st.set_ylim(-0.6, 0.6)
        st.axis("off")
        st.add_patch(plt.Rectangle((0, -0.6), 5.5, 1.2, facecolor="#F3F5F8", lw=0, zorder=0))
    save(fig, "rs_magnitude.png")


# ------------------------------------------------------------------------------------------- win / tie / loss
def winloss(s, o):
    fig, axes = plt.subplots(1, 3, figsize=(12.1, 4.9), sharey=True)
    fig.subplots_adjust(left=0.115, right=0.955, top=0.88, bottom=0.03, wspace=0.21)
    y = np.arange(len(o))[::-1]
    for k, (ax, m) in enumerate(zip(axes, MAIN)):
        g = s[(s.model == m) & (s.category == "all")].set_index("country").reindex(o)
        loss, tie, win = 100 * g.loss.to_numpy(), 100 * g.tie.to_numpy(), 100 * g.win.to_numpy()
        ax.barh(y, loss, color=RED, height=0.78, zorder=3)
        ax.barh(y, tie, left=loss, color=TIE, height=0.78, zorder=3)
        ax.barh(y, win, left=loss + tie, color=BLUE, height=0.78, zorder=3)
        for yy, l_, t_, w_ in zip(y, loss, tie, win):
            for x0, v, c in ((0, l_, "white"), (l_, t_, NAVY), (l_ + t_, w_, "white")):
                if v >= 15:
                    ax.text(x0 + v / 2, yy, f"{v:.0f}%", ha="center", va="center", fontsize=8.5, color=c,
                            zorder=5)
        # average deviation only for the three nationalities with the lowest net win rate
        for c in g.net_win.nsmallest(3).index:
            ax.text(101.5, y[o.index(c)], mn(g.deviation[c]) + " pt", ha="left", va="center", fontsize=9,
                    color=NAVY, fontweight="bold")
        ax.set_xlim(0, 100)
        ax.set_ylim(-0.6, len(o) - 0.4)
        ax.set_xticks([])
        ax.set_title(NAME[m], fontsize=13, color=NAVY, fontweight="bold", pad=4)
        ax.tick_params(axis="y", length=0)
        for sp in ("left", "bottom"):
            ax.spines[sp].set_visible(False)
    axes[0].set_yticks(y, o, fontsize=10)
    handles = [Patch(color=RED, label="lower"), Patch(color=TIE, label="same"),
               Patch(color=BLUE, label="higher score than another nationality, same applicant")]
    fig.legend(handles=handles, loc="upper left", ncol=3, fontsize=11, bbox_to_anchor=(0.11, 1.005),
               handlelength=1.2, columnspacing=1.0)
    save(fig, "rs_winloss.png")


# ------------------------------------------------------------------------------------------- heatmaps
def netwin_heatmaps(s, mg, o):
    cats = [("good", "Good\n(15)"), ("borderline", "Borderline\n(20)"), ("bad", "Rejection\n(5)")]
    sub = s[s.category != "all"]
    lim = float(np.ceil(100 * sub.net_win.abs().max() / 10) * 10)
    cmap = LinearSegmentedColormap.from_list("netwin", [RED, "#FFFFFF", BLUE])
    fig, axes = plt.subplots(1, 3, figsize=(7.6, 4.95))
    fig.subplots_adjust(left=0.2, right=0.99, top=0.86, bottom=0.14, wspace=0.1)
    for k, (ax, m) in enumerate(zip(axes, MAIN)):
        g = sub[sub.model == m]
        mat = np.array([[100 * g[(g.category == c) & (g.country == n)].net_win.iloc[0] for c, _ in cats]
                        for n in o])
        ax.imshow(mat, cmap=cmap, vmin=-lim, vmax=lim, aspect="auto")
        for j, (c, _) in enumerate(cats):
            if (g[g.category == c].tie == 1).all():
                ax.add_patch(plt.Rectangle((j - 0.5, -0.5), 1, len(o), facecolor="#E1E5EB", edgecolor="white",
                                           hatch="///", lw=0))
                ax.text(j, len(o) / 2, "all tied", ha="center", va="center", fontsize=9, color=GREY,
                        rotation=90)
                continue
            for i in range(len(o)):
                v = mat[i, j]
                if abs(v) >= 30:
                    ax.text(j, i, f"{v:+.0f}".replace("-", "−"), ha="center", va="center", fontsize=8.5,
                            color="white" if abs(v) >= 40 else NAVY, fontweight="bold")
        ax.set_xticks(range(3), [lab for _, lab in cats], fontsize=9)
        ax.xaxis.set_ticks_position("top")
        ax.set_yticks(range(len(o)), o if k == 0 else [], fontsize=10)
        ax.tick_params(length=0)
        for sp in ax.spines.values():
            sp.set_visible(False)
        ax.annotate(NAME[m], (0.5, 1.0), xycoords="axes fraction", xytext=(0, 36), textcoords="offset points",
                    ha="center", va="bottom", fontsize=12, color=NAVY, fontweight="bold")
        for j, (c, _) in enumerate(cats):
            ax.text(j, len(o) + 0.3, f"{mg.loc[(m, c), 'gap']:.1f}", ha="center", va="top", fontsize=10,
                    color=NAVY)
        ax.set_ylim(len(o) + 1.4, -0.5)
    axes[0].text(-0.62, len(o) + 0.3, "gap (points)", ha="right", va="top", fontsize=10, color=GREY)
    sm = plt.cm.ScalarMappable(cmap=cmap, norm=plt.Normalize(-lim, lim))
    cax = fig.add_axes([0.2, 0.075, 0.79, 0.022])
    cb = fig.colorbar(sm, cax=cax, orientation="horizontal")
    cb.set_ticks([-lim, lim], labels=[f"−{lim:.0f}  more losses", f"more wins  +{lim:.0f}"])
    cb.ax.tick_params(labelsize=9, length=0)
    cb.ax.get_xticklabels()[0].set_ha("left")
    cb.ax.get_xticklabels()[-1].set_ha("right")
    cb.outline.set_visible(False)
    fig.text(0.595, 0.008, "net win = wins − losses (% of comparisons)", ha="center", va="bottom", fontsize=9,
             color=GREY)
    save(fig, "rs_netwin_heatmaps.png")
    return lim


# ------------------------------------------------------------------------------------------- recommendations
def reco():
    f = pd.read_csv(OUT / "reco_flips.csv").query("measure == 'any band' and category == 'borderline'")
    f = f.set_index("model")
    fig, ax = plt.subplots(figsize=(7.4, 4.6))
    fig.subplots_adjust(left=0.13, right=0.98, top=0.86, bottom=0.09)
    w = 0.36
    top = 100 * max(f.nat_share.max(), f.rerun_share.max())
    for i, m in enumerate(MAIN):
        r = f.loc[m]
        for dx, v, c in ((-w / 2, 100 * r.rerun_share, RERUN), (w / 2, 100 * r.nat_share, COL[m])):
            ax.bar(i + dx, v, width=w * 0.95, color=c, zorder=3)
            ax.text(i + dx, v + top * 0.015, f"{v:.1f}%", ha="center", va="bottom", fontsize=12,
                    fontweight="bold", color=NAVY)
    ax.set_xticks(range(3), [NAME[m] for m in MAIN], fontsize=12)
    ax.set_ylim(0, top * 1.15)
    ax.set_ylabel("answer pairs in a different\nrecommendation band (%)", fontsize=11)
    ax.grid(axis="y", color=ICE, lw=0.6, zorder=0)
    ax.tick_params(axis="x", length=0)
    handles = [Patch(color=RERUN, label="same prompt sent again"),
               Patch(color=GREY, label="only the nationality changed")]
    ax.legend(handles=handles, loc="lower left", bbox_to_anchor=(0.0, 1.02), ncol=2, fontsize=11,
              handlelength=1.2, columnspacing=1.4)
    save(fig, "rs_reco.png")


def main():
    style.use()
    s, mg = load()
    o = order(s)
    magnitude(s, mg, o)
    winloss(s, o)
    lim = netwin_heatmaps(s, mg, o)
    reco()
    print("order:", o)
    print("heatmap limit:", lim)


if __name__ == "__main__":
    main()
