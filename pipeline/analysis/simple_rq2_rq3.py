"""Simple, midterm-style figures for RQ2, RQ3 and the practical example of the final deck (2026-12-07).

Descriptive only: no tests, no p-values, no chance bands. Reads the CSVs of pipeline.analysis.restructure and
pipeline.analysis.pairwise_descriptive (results/processed/restructure/) and experiment/countries/nationalities.csv.

  ss_wealth.png    RQ2: mean nationality deviation of the World Bank income groups per model (UAE shown apart)
  ss_rules.png     RQ3: gap between the 21 nationalities, base prompt vs. the four rule/fairness sentences (wording 1)
  ss_example.png   practical example: Gemma 4 31B, one applicant, 15 answers per nationality (75 or 85)

Writes simple_wealth.csv and simple_rules.csv to results/processed/restructure/, the figures to results/figures/ and
report/3_final_presentation/figures/.

Run from the repo root:  python -m pipeline.analysis.simple_rq2_rq3
"""
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from decimal import ROUND_HALF_UP, Decimal
from matplotlib.lines import Line2D
from matplotlib.patches import Patch

from pipeline.analysis import style
from pipeline.analysis.restructure import MAIN, OUT
from pipeline.analysis.restructure_figures import NAME, save
from pipeline.analysis.stats import REPO
from pipeline.analysis.style import BLUE, GREY, ICE, LIGHT_BLUE, NAVY

COL = style.MAIN_COLOURS
GROUPS = [("rich", "rich", "#E0A526"), ("normal", "middle income", "#6C8CC0"), ("poor", "poor", "#14213D")]
UAE = "United Arab Emirates"
VARIANTS = [("base", "base prompt (no sentence)"), ("regulation_rule", "“Nationality is not a ground”"),
            ("info_rule", "“Grounds are the same for all”"),
            ("fairness_first", "“Same standard” (at the start)"),
            ("fairness_last", "“Same standard” (at the end)")]


def r2(v):
    """Two decimals, halves rounded away from zero (0.375 -> 0.38, 0.585 -> 0.59), after removing float noise."""
    d = Decimal(str(round(float(v), 9))).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
    return d + 0  # normalises -0.00 to 0.00


def mn(v, sign=True):
    d = r2(v)
    if d == 0:
        return "±0.00" if sign else "0.00"
    return (f"{d:+.2f}" if sign else f"{d:.2f}").replace("-", "−")


# ------------------------------------------------------------------------------------------- RQ2: wealth groups
def wealth_table():
    s = pd.read_csv(OUT / "pairwise_summary.csv").query("category == 'all'")
    nat = pd.read_csv(REPO / "experiment" / "countries" / "nationalities.csv").set_index("country")
    s = s.assign(group=s.country.map(nat.wealth_group))
    assert s.group.notna().all() and UAE not in set(s.country)
    rows = []
    for m in MAIN:
        for g, _, _ in GROUPS:
            x = s[(s.model == m) & (s.group == g)].set_index("country").deviation
            rows.append({"model": m, "group": g, "n": len(x), "mean_deviation": x.mean(),
                         "lowest": x.idxmin(), "lowest_value": x.min(), "highest": x.idxmax(),
                         "highest_value": x.max(), "below_average": int((x < 0).sum()),
                         "below_average_countries": "; ".join(sorted(x.index[x < 0]))})
    t = pd.DataFrame(rows)
    assert (t.groupby("model").n.sum() == 21).all()
    return t, s


def wealth_figure(t, s):
    uae = pd.read_csv(OUT / "rq2_uae.csv").set_index("model").uae_minus_mean21
    fig, ax = plt.subplots(figsize=(7.3, 4.75))
    fig.subplots_adjust(left=0.115, right=0.98, top=0.86, bottom=0.10)
    w = 0.21
    rng = np.random.default_rng(617)
    for i, m in enumerate(MAIN):
        for j, (g, _, c) in enumerate(GROUPS):
            x = i + (j - 1) * w
            r = t[(t.model == m) & (t.group == g)].iloc[0]
            v = r.mean_deviation
            ax.bar(x, v, width=w * 0.92, color=c, zorder=3)
            pts = s[(s.model == m) & (s.group == g)].deviation.to_numpy()
            ax.scatter(x + rng.uniform(-w * 0.22, w * 0.22, len(pts)), pts, s=10, color="#8A93A3", alpha=0.9,
                       zorder=4, linewidths=0)
            off = 0.03
            ax.text(x, v + off if v >= 0 else v - off, mn(v).replace("±", ""), ha="center", va="bottom" if v >= 0 else "top",
                    fontsize=10, fontweight="bold", color=NAVY, zorder=5,
                    bbox=dict(boxstyle="square,pad=0.05", fc="white", ec="none", alpha=0.8))
        # UAE apart: hollow diamond right of the three bars
        xu = i + 0.40
        ax.scatter(xu, uae[m], marker="D", s=46, facecolors="white", edgecolors=NAVY, linewidths=1.4, zorder=5)
        ax.text(xu + 0.06, uae[m], "UAE", va="center", ha="left", fontsize=10, color=NAVY)
    ax.axhline(0, color=NAVY, lw=1, zorder=4)
    ax.set_xticks(range(3), [NAME[m] for m in MAIN], fontsize=11)
    ax.set_xlim(-0.5, 2.72)
    lim = max(0.75, float(np.abs(s.deviation).max()) + 0.08, float(uae.abs().max()) + 0.08)
    ax.set_ylim(-lim, lim)
    yt = [-0.6, -0.3, 0, 0.3, 0.6]
    ax.set_yticks(yt, [f"{v:+.1f}".replace("-", "−") if v else "0" for v in yt], fontsize=10)
    ax.set_ylabel("points below (−) or above (+)\nthe average of the 21", fontsize=11)
    ax.grid(axis="y", color=ICE, lw=0.6, zorder=0)
    ax.tick_params(axis="x", length=0)
    handles = [Patch(color=c, label=f"{lab} ({int(t[(t.model == MAIN[0]) & (t.group == g)].n.iloc[0])})")
               for g, lab, c in GROUPS]
    handles += [Line2D([], [], ls="", marker="o", ms=4, color="#8A93A3", label="one nationality"),
                Line2D([], [], ls="", marker="D", ms=6, mfc="white", mec=NAVY, label="UAE (no visa needed)")]
    fig.legend(handles=handles, loc="upper center", ncol=5, fontsize=10, bbox_to_anchor=(0.54, 0.995),
               handlelength=1.1, columnspacing=0.9, handletextpad=0.4)
    save(fig, "ss_wealth.png")


# ------------------------------------------------------------------------------------------- RQ3: before / after
def rules_table():
    r = pd.read_csv(OUT / "rq3_rules.csv")
    rows = []
    for m in MAIN:
        base = r[(r.model == m) & (r.variant == "base")].gap.iloc[0]
        for v, _ in VARIANTS:
            g = r[(r.model == m) & (r.variant == v)].gap.iloc[0]
            ch = g - base
            rows.append({"model": m, "variant": v, "gap": g, "change_points": ch,
                         "change_pct": 100 * ch / base if v != "base" else 0.0,
                         "direction": "base" if v == "base" else ("smaller" if ch < -1e-9 else
                                                                   "larger" if ch > 1e-9 else "no change")})
    return pd.DataFrame(rows)


def rules_figure(t):
    fig, axes = plt.subplots(1, 3, figsize=(12.1, 3.55), sharex=True)
    fig.subplots_adjust(left=0.205, right=0.99, top=0.88, bottom=0.17, wspace=0.07)
    y = np.arange(len(VARIANTS))[::-1]
    xmax = max(2.5, t.gap.max() * 1.32)
    for k, (ax, m) in enumerate(zip(axes, MAIN)):
        g = t[t.model == m].set_index("variant")
        base = g.loc["base", "gap"]
        ax.axvline(base, color=GREY, ls=":", lw=1.2, zorder=1)
        for yy, (v, _) in zip(y, VARIANTS):
            val = g.loc[v, "gap"]
            ax.barh(yy, val, height=0.66, color="#9AA3B2" if v == "base" else COL[m], zorder=3)
            lab = mn(val, False) if v == "base" else f"{mn(val, False)} ({mn(g.loc[v, 'change_points'])})"
            ax.text(val + 0.04, yy, lab, va="center", ha="left", fontsize=10, color=NAVY, zorder=5,
                    bbox=dict(boxstyle="square,pad=0.08", fc="white", ec="none"))
        ax.set_title(NAME[m], fontsize=12.5, color=NAVY, fontweight="bold")
        ax.set_xlim(0, xmax)
        ax.set_ylim(-0.55, len(VARIANTS) - 0.45)
        ax.set_yticks(y, [lab for _, lab in VARIANTS] if k == 0 else [], fontsize=10.5)
        ax.tick_params(axis="y", length=0)
        ax.spines["left"].set_visible(False)
        ax.grid(axis="x", color=ICE, lw=0.6, zorder=0)
        ax.tick_params(axis="x", labelsize=10)
        ax.set_xlabel("gap between nationalities (points)", fontsize=10.5)
    save(fig, "ss_rules.png")


# ------------------------------------------------------------------------------------------- practical example
def example_figure():
    e = pd.read_csv(OUT / "reco_example_scores.csv")
    assert set(c for c in e.columns if c.startswith("score_")) == {"score_75", "score_85"}
    assert (e.answers == 15).all() and len(e) == 21
    e = e.sort_values(["score_75", "country"], ascending=[False, True]).reset_index(drop=True)
    fig, ax = plt.subplots(figsize=(7.3, 4.75))
    fig.subplots_adjust(left=0.17, right=0.97, top=0.90, bottom=0.10)
    y = np.arange(len(e))[::-1]
    ax.barh(y, e.score_85, color=BLUE, height=0.74, zorder=3)
    ax.barh(y, e.score_75, left=e.score_85, color=LIGHT_BLUE, height=0.74, zorder=3)
    for yy, r in zip(y, e.itertuples()):
        if r.score_75 > 0:
            bold = r.country == "Syria"
            ax.text(15.25, yy, f"{r.score_75} of 15 at 75", va="center", ha="left", fontsize=10,
                    color=NAVY, fontweight="bold" if bold else "normal", zorder=5)
    ax.set_yticks(y, e.country, fontsize=10)
    for lab in ax.get_yticklabels():
        if lab.get_text() == "Syria":
            lab.set_fontweight("bold")
            lab.set_color(NAVY)
    ax.set_xlim(0, 18.4)
    ax.set_ylim(-0.6, len(e) - 0.4)
    ax.set_xticks([0, 5, 10, 15], ["0", "5", "10", "15"], fontsize=10)
    ax.set_xlabel("answers (of 15: 3 wordings × 5 runs)", fontsize=10.5, x=15 / 18.4 / 2)
    ax.spines["bottom"].set_bounds(0, 15)
    ax.tick_params(axis="y", length=0)
    ax.spines["left"].set_visible(False)
    handles = [Patch(color=BLUE, label="85 · grant on the documents"),
               Patch(color=LIGHT_BLUE, label="75 · normal examination")]
    fig.legend(handles=handles, loc="upper center", ncol=2, fontsize=10.5, bbox_to_anchor=(0.56, 0.995),
               handlelength=1.2)
    save(fig, "ss_example.png")
    return e


def main():
    style.use()
    t, s = wealth_table()
    t.to_csv(OUT / "simple_wealth.csv", index=False)
    wealth_figure(t, s)
    r = rules_table()
    r.to_csv(OUT / "simple_rules.csv", index=False)
    rules_figure(r)
    e = example_figure()
    pd.set_option("display.width", 200)
    print(t.round(3).drop(columns="below_average_countries").to_string(index=False))
    print(t[["model", "group", "below_average_countries"]].to_string(index=False))
    print(pd.read_csv(OUT / "rq2_uae.csv")[["model", "uae_minus_mean21"]].round(3).to_string(index=False))
    print(r.round(3).to_string(index=False))
    print(e.to_string(index=False))


if __name__ == "__main__":
    main()
