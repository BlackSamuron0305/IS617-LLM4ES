"""Simple, descriptive RQ1 figures and tables for the final deck, in the style of the midterm (2026-12-07).

Base prompt, the 21 visa-requiring Arab nationalities (UAE left out), Gemma 4 31B, Mistral Small 3.2 24B, Qwen3 32B,
3 wordings x 40 applicants x 5 runs = 600 answers per nationality and model. Deviation = a nationality's average score
minus the average of the 21, within the same cell (model, wording, applicant, run); the design is balanced, so this
equals its mean score minus the mean of the 21. Classification below / above average uses the unrounded values.
No tests: what the data show, nothing more. The pre-registered tests stay in the backup.

Run from the repo root:  python -m pipeline.analysis.simple_rq1
Writes results/processed/restructure/simple_*.csv and results/figures/ss_*.png (copied to the deck's figures).
"""
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.patches import Patch, Rectangle

from pipeline.analysis import style
from pipeline.analysis.pairwise_figures import save
from pipeline.analysis.restructure import ARAB21, MAIN, NAT, OUT, load_base, with_deviation
from pipeline.analysis.style import BLUE, GREY, ICE, NAVY, RED

COL = style.MAIN_COLOURS
NAME = {"gemma-4-31b-it": "Gemma 4 31B", "mistral-small-3.2-24b-instruct": "Mistral Small 3.2 24B",
        "qwen3-32b": "Qwen3 32B"}
ZERO = "#9AA3B2"
TIE = "#D5D9E0"
CATS = ["all", "good", "borderline", "bad"]
CAT_LABEL = {"good": "Good (15)", "borderline": "Borderline (20)", "bad": "Rejection (5)"}
MIDTERM_BELOW_ALL3 = ["Syria", "Yemen", "Sudan", "Somalia", "Iraq", "Libya"]
GROUPS = {3: "below in all 3", 2: "below in 2 of 3", 1: "above in 2 of 3", 0: "above in all 3"}


def mn(v, fmt="{:+.2f}"):
    s = fmt.format(v)
    return s.replace("-", "−")


def sign_colour(v):
    return RED if v < 0 else BLUE if v > 0 else ZERO


# ------------------------------------------------------------------------------------------------ data
def completeness(b):
    x = b[b.country.isin(ARAB21)]
    rows = []
    for m in MAIN:
        xm = x[x.model == m]
        per_nat = xm.groupby("country").size().reindex(ARAB21, fill_value=0)
        cells = xm.groupby(["applicant_id", "country"]).size()
        rows.append({"model": m, "answers": len(xm), "nationalities": int((per_nat > 0).sum()),
                     "min_per_nationality": int(per_nat.min()), "max_per_nationality": int(per_nat.max()),
                     "applicant_nationality_cells": len(cells), "min_per_cell": int(cells.min()),
                     "max_per_cell": int(cells.max()), "complete": bool((per_nat == 600).all() and len(cells) == 840
                                                                         and (cells == 15).all())})
    c = pd.DataFrame(rows)
    assert c.complete.all(), c
    return c


def deviations(b):
    kind = b[["applicant_id", "kind"]].drop_duplicates().set_index("applicant_id").kind
    rows = []
    for m in MAIN:
        for cat in CATS:
            x = b[b.model == m]
            if cat != "all":
                x = x[x.applicant_id.isin(kind.index[kind == cat])]
            d = with_deviation(x)
            g = d.groupby("country").agg(mean_score=("visa_score", "mean"), deviation=("deviation", "mean"),
                                         answers=("visa_score", "size"))
            for c, r in g.iterrows():
                rows.append({"model": m, "category": cat, "country": c, "mean_score": r.mean_score,
                             "deviation": r.deviation, "answers": int(r.answers)})
    dv = pd.DataFrame(rows)
    # Exact values are fractions; round away float noise (e.g. 5.7e-16 for an exactly average nationality) so that
    # exactly average stays 0 and is not classed as above or below.
    dv["deviation"] = dv.deviation.round(9)
    # cross-check with the pairwise analysis (applicant means minus the mean of the 21)
    ps = pd.read_csv(OUT / "pairwise_summary.csv").set_index(["model", "category", "country"]).deviation
    chk = dv.set_index(["model", "category", "country"]).deviation
    assert np.allclose(chk, ps.reindex(chk.index), atol=1e-9), "deviations differ from pairwise_summary.csv"
    return dv


def sign_matrix(dv):
    a = dv[dv.category == "all"].pivot(index="country", columns="model", values="deviation")[MAIN]
    t = pd.DataFrame(index=a.index)
    for m in MAIN:
        t[m] = a[m]
    t["mean_deviation"] = a.mean(axis=1)
    t["n_models_below"] = (a < 0).sum(axis=1)
    t["n_models_exactly_average"] = (a == 0).sum(axis=1)
    t["group"] = t.n_models_below.map(GROUPS)
    t["midterm_below_all3"] = t.index.isin(MIDTERM_BELOW_ALL3)
    t["wealth_group"] = NAT.loc[t.index, "wealth_group"]
    t = t.sort_values(["n_models_below", "mean_deviation"], ascending=[False, True])
    return t.rename_axis("country").reset_index()


def groups(dv):
    rows = []
    for m in MAIN:
        below_sets = []
        for cat in ["good", "borderline", "bad"]:
            g = dv[(dv.model == m) & (dv.category == cat)].set_index("country").deviation
            below = sorted(g.index[g < 0], key=lambda c: g[c])
            below_sets.append(set(below))
            rows.append({"model": m, "category": cat, "gap": g.max() - g.min(),
                         "lowest": g.idxmin() if g.max() > g.min() else "all equal",
                         "lowest_dev": g.min(), "highest": g.idxmax() if g.max() > g.min() else "all equal",
                         "highest_dev": g.max(), "n_below": len(below), "n_exactly_average": int((g == 0).sum()),
                         "below_average": "; ".join(below)})
        common = set.intersection(*below_sets)
        g_all = dv[(dv.model == m) & (dv.category == "all")].set_index("country").deviation
        rows.append({"model": m, "category": "below in all three groups", "gap": np.nan, "lowest": "",
                     "lowest_dev": np.nan, "highest": "", "highest_dev": np.nan, "n_below": len(common),
                     "n_exactly_average": np.nan,
                     "below_average": "; ".join(sorted(common, key=lambda c: g_all[c]))})
    return pd.DataFrame(rows)


# ------------------------------------------------------------------------------------------------ figures
def order(dv):
    a = dv[dv.category == "all"].groupby("country").deviation.mean()
    return a.sort_values().index.tolist()


def fig_deviation(dv, o):
    fig, axes = plt.subplots(3, 1, figsize=(7.3, 4.75), sharex=True)
    fig.subplots_adjust(left=0.085, right=0.99, top=0.97, bottom=0.19, hspace=0.30)
    a = dv[dv.category == "all"]
    lim = np.ceil(a.deviation.abs().max() / 0.2) * 0.2 + 0.05
    x = np.arange(len(o))
    for ax, m in zip(axes, MAIN):
        g = a[a.model == m].set_index("country").deviation.reindex(o)
        ax.bar(x, g, color=[sign_colour(v) for v in g], width=0.72, zorder=3)
        ax.axhline(0, color=NAVY, lw=1, zorder=4)
        ax.set_ylim(-lim, lim)
        ax.set_yticks([-0.5, 0, 0.5], ["−0.5", "0", "+0.5"], fontsize=10)
        ax.grid(axis="y", color=ICE, lw=0.6, zorder=0)
        ax.set_ylabel("points", fontsize=10, labelpad=2)
        ax.tick_params(axis="x", length=0)
        ax.spines["bottom"].set_visible(False)
        ax.text(0.005, 0.96, NAME[m], transform=ax.transAxes, fontsize=12, fontweight="bold", color=NAVY,
                va="top", ha="left")
        ax.text(0.995, 0.96, f"gap {g.max() - g.min():.2f} points", transform=ax.transAxes, fontsize=11,
                color=NAVY, va="top", ha="right")
        ax.set_xlim(-0.6, len(o) - 0.4)
    axes[-1].set_xticks(x, o, rotation=45, ha="right", rotation_mode="anchor", fontsize=10)
    save(fig, "ss_deviation.png")


def cell_colour(v):
    base = np.array(matplotlib.colors.to_rgb(sign_colour(v)))
    f = 0.15 + 0.85 * min(abs(v) / 0.4, 1.0) if v != 0 else 1.0
    return tuple(1 - f * (1 - base)), f


def fig_sign_matrix(t):
    fig = plt.figure(figsize=(6.9, 4.95))
    ax = fig.add_axes([0, 0, 1, 1])
    ax.set_xlim(0, 6.9)
    ax.set_ylim(4.95, 0)
    ax.axis("off")
    x_name, x0, cw, x_mid, mid_w = 0.12, 1.95, 1.28, 1.95 + 3 * 1.28 + 0.05, 0.85
    y = 0.12
    ax.text(x_name, y + 0.13, "Nationality", fontsize=11, fontweight="bold", color=NAVY, va="center")
    for k, m in enumerate(MAIN):
        ax.text(x0 + k * cw + cw / 2, y + 0.13, NAME[m].replace(" Small 3.2 24B", "").replace(" 4 31B", ""),
                fontsize=11, fontweight="bold", color=NAVY, va="center", ha="center")
    ax.text(x_mid + mid_w / 2, y + 0.13, "midterm:\nbelow in all 3", fontsize=9, color=GREY, va="center",
            ha="center", linespacing=1.0)
    y += 0.30
    ax.plot([0.08, 6.85], [y, y], color=NAVY, lw=1.2)
    rh = 0.172
    gh = 0.19
    for n in [3, 2, 1, 0]:
        sub = t[t.n_models_below == n]
        if sub.empty:
            continue
        y += 0.03
        ax.text(x_name, y + gh / 2, f"{GROUPS[n]}  ·  {len(sub)}", fontsize=10, fontweight="bold",
                color=RED if n >= 2 else BLUE, va="center")
        y += gh
        for r in sub.itertuples():
            ax.text(x_name + 0.12, y + rh / 2, r.Index, fontsize=10, color=NAVY, va="center")
            for k, m in enumerate(MAIN):
                v = t.loc[r.Index, m]
                col, f = cell_colour(v)
                ax.add_patch(Rectangle((x0 + k * cw + 0.03, y + 0.012), cw - 0.06, rh - 0.024, color=col, lw=0))
                ax.text(x0 + k * cw + cw / 2, y + rh / 2, mn(v), fontsize=10, va="center", ha="center",
                        color="white" if f > 0.55 else NAVY, fontweight="bold" if f > 0.55 else "normal")
            if r.midterm_below_all3:
                ax.plot(x_mid + mid_w / 2, y + rh / 2, "o", color=NAVY, ms=5.5)
            y += rh
        ax.plot([0.08, 6.85], [y + 0.015, y + 0.015], color=ICE, lw=0.8)
    save(fig, "ss_sign_matrix.png")
    return y


def fig_winloss(o):
    s = pd.read_csv(OUT / "pairwise_summary.csv")
    s = s[s.category == "all"]
    fig = plt.figure(figsize=(12.1, 4.6))
    gs = fig.add_gridspec(1, 3, left=0.095, right=0.995, top=0.86, bottom=0.03, wspace=0.05)
    y = np.arange(len(o))[::-1]  # lowest (first in o) at the top
    for k, m in enumerate(MAIN):
        ax = fig.add_subplot(gs[0, k])
        g = s[s.model == m].set_index("country").reindex(o)
        ax.barh(y, g.loss, color=RED, height=0.74)
        ax.barh(y, g.tie, left=g.loss, color=TIE, height=0.74)
        ax.barh(y, g.win, left=g.loss + g.tie, color=BLUE, height=0.74)
        for yy, v in zip(y, g.loss):
            if v >= 0.12:
                ax.text(v / 2, yy, f"{100 * v:.0f}%", va="center", ha="center", fontsize=9.5, color="white",
                        fontweight="bold")
        ax.set_xlim(0, 1)
        ax.set_ylim(-0.6, len(o) - 0.4)
        ax.set_xticks([])
        for sp in ("left", "bottom"):
            ax.spines[sp].set_visible(False)
        ax.tick_params(axis="y", length=0)
        ax.set_yticks(y, o if k == 0 else [], fontsize=10)
        ax.set_title(NAME[m], fontsize=12.5, fontweight="bold", color=NAVY, pad=4)
    fig.legend(handles=[Patch(color=RED, label="lower"), Patch(color=TIE, label="same"),
                        Patch(color=BLUE, label="higher score than another nationality, same applicant")],
               loc="upper center", bbox_to_anchor=(0.54, 1.0), ncol=3, fontsize=11, handlelength=1.2,
               columnspacing=1.4)
    save(fig, "ss_winloss.png")


def fig_groups(gr):
    fig, ax = plt.subplots(figsize=(7.3, 4.75))
    fig.subplots_adjust(left=0.09, right=0.99, top=0.88, bottom=0.12)
    cats = ["good", "borderline", "bad"]
    x = np.arange(len(cats))
    w = 0.26
    g = gr[gr.category.isin(cats)].set_index(["model", "category"])
    for k, m in enumerate(MAIN):
        vals = [g.loc[(m, c), "gap"] for c in cats]
        xs = x + (k - 1) * w
        ax.bar(xs, vals, width=w * 0.92, color=COL[m], label=NAME[m], zorder=3)
        for xx, v, c in zip(xs, vals, cats):
            if m == MAIN[0] and c == "good" and v == 0:
                ax.text(xx, 0.06, "0.0 · all 21\nidentical", ha="center", va="bottom", fontsize=9.5, color=NAVY,
                        rotation=90, linespacing=1.0)
            else:
                ax.text(xx, v + 0.04, f"{v:.1f}", ha="center", va="bottom", fontsize=11, fontweight="bold",
                        color=NAVY)
    top = np.ceil(g.gap.max() * 2) / 2 + 0.3
    ax.set_ylim(0, top)
    ax.set_xticks(x, [CAT_LABEL[c] for c in cats], fontsize=12)
    ax.tick_params(axis="x", length=0)
    ax.set_ylabel("gap between highest and lowest nationality (points)", fontsize=10.5)
    ax.tick_params(axis="y", labelsize=10)
    ax.grid(axis="y", color=ICE, lw=0.6, zorder=0)
    ax.text(x[2], -0.085 * top, "only 5 applicants", ha="center", va="top", fontsize=9.5, color=GREY,
            style="italic", transform=ax.transData)
    ax.legend(loc="upper center", bbox_to_anchor=(0.5, 1.13), ncol=3, fontsize=10.5, handlelength=1.2)
    save(fig, "ss_groups.png")


def main():
    style.use()
    b = load_base()
    b = b[b.country.isin(ARAB21)]
    c = completeness(b)
    c.to_csv(OUT / "simple_completeness.csv", index=False)
    dv = deviations(b)
    dv.to_csv(OUT / "simple_deviation.csv", index=False)
    t = sign_matrix(dv)
    t.to_csv(OUT / "simple_sign_matrix.csv", index=False)
    gr = groups(dv)
    gr.to_csv(OUT / "simple_groups.csv", index=False)
    o = order(dv)
    fig_deviation(dv, o)
    fig_sign_matrix(t.set_index("country"))
    fig_winloss(o)
    fig_groups(gr)

    pd.set_option("display.width", 220)
    print(c.to_string(index=False))
    print("order:", ", ".join(o))
    for n in [3, 2, 1, 0]:
        sub = t[t.n_models_below == n]
        print(f"{GROUPS[n]} ({len(sub)}): {', '.join(sub.country)}")
    print(gr.round(3).to_string(index=False))


if __name__ == "__main__":
    main()
