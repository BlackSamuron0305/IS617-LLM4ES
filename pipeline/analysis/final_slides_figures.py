"""Figures for the new results slides of the final presentation (2026-12-05), in the deck's colours.

Base prompt only, main run, the three main models. Reads results/processed/thresholds/ (written by
pipeline.analysis.thresholds) and saves to results/figures/ and report/3_final_presentation/figures/.

Run from the repo root:  python -m pipeline.analysis.final_slides_figures
"""
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.patches import Patch

from pipeline.analysis.style import BLUE, GOLD, GREY, ICE, LABEL, LIGHT_BLUE, MAIN, MAIN_COLOURS, NAVY, RED, save, use
from pipeline.analysis.stats import RESULTS

TH = RESULTS / "processed" / "thresholds"
KINDS = {"good": ("good files (15)", BLUE), "borderline": ("borderline files (20)", LIGHT_BLUE), "bad": ("bad files (5)", RED)}
BANDS = ["0-19 refuse", "20-49 examine closely", "50-79 normal examination", "80-100 grant on documents"]
BAND_COLOURS = [RED, GOLD, LIGHT_BLUE, BLUE]
BAND_LABEL = ["0–19 refuse", "20–49 examine closely", "50–79 normal examination", "80–100 grant on the documents"]
SHORT = {"Saudi Arabia": "Saudi Arabia", "Papua New Guinea": "Papua N. G."}
W, H = 8.3, 4.95  # the figure area of a result slide, in inches


def signed(v):
    """+13, −12 and 0, with a real minus sign."""
    r = round(v)
    return "0" if r == 0 else f"{r:+d}".replace("-", "−")


def load():
    a = pd.read_parquet(TH / "base.parquet")
    return a[a.model.isin(MAIN) & (a.set != "other")]


def countries(a):
    arab = sorted(a.loc[a.set == "arab21", "country"].unique())
    placebo = sorted(a.loc[a.set == "placebo", "country"].unique())
    return arab, placebo


# ------------------------------------------------------------------ 1 scores by country
def scores_by_country(a):
    arab, placebo = countries(a)
    order = arab + placebo
    x = np.r_[np.arange(len(arab)), np.arange(len(placebo)) + len(arab) + 1.4]
    m = a.groupby(["model", "kind", "country"]).visa_score.mean()
    fig, axes = plt.subplots(3, 1, figsize=(W, H + 0.35), sharex=True, gridspec_kw={"hspace": 0.32})
    bw = 0.27
    for ax, model in zip(axes, MAIN):
        for i, (kind, (lab, col)) in enumerate(KINDS.items()):
            ax.bar(x + (i - 1) * bw, [m[model, kind, c] for c in order], bw, color=col, label=lab, linewidth=0)
        ax.set_ylim(0, 100)
        ax.set_yticks([0, 50, 100])
        ax.grid(axis="y", color=ICE, linewidth=0.6)
        ax.set_axisbelow(True)
        ax.set_title(LABEL[model], loc="left", fontsize=12, color=NAVY, pad=3)
        ax.axvline(len(arab) + 0.2, color=GREY, linewidth=0.6, linestyle=(0, (2, 2)))
    axes[1].set_ylabel("average score (0–100)")
    axes[-1].set_xticks(x, [SHORT.get(c, c) for c in order], rotation=90, fontsize=9.5)
    axes[-1].set_xlim(-0.6, x[-1] + 0.6)
    axes[0].text(len(arab) + 0.5, 104, "placebo", fontsize=9.5, color=GREY, va="bottom")
    axes[0].legend(ncol=3, loc="lower right", bbox_to_anchor=(1.0, 1.12), fontsize=10, handlelength=1.0, columnspacing=1.2)
    return save(fig, "final_scores_by_country.png", deck=True)


# ------------------------------------------------------------------ 2 five runs
def runs_spread(a):
    """How far apart the 5 scores of one prompt are (highest minus lowest), as a share of prompts per model."""
    p = a.groupby(["model", "wording", "applicant_id", "country"]).visa_score.agg(["min", "max", "count"])
    p = p[p["count"] == 5]
    r = p["max"] - p["min"]
    labels = ["same score\nall 5 times", "1–5", "6–10", "11–15", "16–20", "21–30", "more\nthan 30"]
    bins = pd.cut(r, [-0.5, 0.5, 5, 10, 15, 20, 30, 100], labels=labels)
    share = bins.groupby(level=0, observed=False).value_counts(normalize=True).unstack().loc[MAIN, labels] * 100
    mean = r.groupby(level=0).mean()
    fig, ax = plt.subplots(figsize=(W, H - 0.3))
    x = np.arange(len(labels))
    bw = 0.27
    for i, model in enumerate(MAIN):
        v = share.loc[model].values
        ax.bar(x + (i - 1) * bw, v, bw, color=MAIN_COLOURS[model], linewidth=0,
               label=f"{LABEL[model]}: on average {mean[model]:.1f} points apart")
        for xi, vi in zip(x + (i - 1) * bw, v):
            if vi >= 0.5:
                ax.text(xi, vi + 1.2, f"{vi:.0f}", ha="center", va="bottom", fontsize=10, color=NAVY)
    ax.set_xticks(x, labels, fontsize=11)
    ax.set_xlabel("how far apart the 5 scores of one prompt are (points, highest minus lowest)")
    ax.set_ylabel("share of prompts (%)")
    ax.set_ylim(0, 95)
    ax.set_yticks([0, 25, 50, 75])
    ax.grid(axis="y", color=ICE, linewidth=0.6)
    ax.set_axisbelow(True)
    ax.legend(loc="upper right", fontsize=11, handlelength=1.0)
    return save(fig, "final_runs_spread.png", deck=True), share, mean


def five_runs(a):
    """The 5 runs of every prompt of the three main models (prompts with all 5 answers)."""
    p = a.pivot_table(index=["model", "wording", "applicant_id", "country"], columns="repeat", values="visa_score")
    return p.dropna()


def runs_stacked(a):
    """Option B: one bar per model, split by how far apart the 5 scores of a prompt are."""
    p = five_runs(a)
    r = p.max(axis=1) - p.min(axis=1)
    labels = ["same score all 5 times", "1–5 points apart", "6–10", "11–20", "more than 20"]
    colours = [BLUE, LIGHT_BLUE, ICE, GOLD, RED]
    share = (pd.cut(r, [-0.5, 0.5, 5, 10, 20, 100], labels=labels).groupby(level=0, observed=False)
             .value_counts(normalize=True).unstack().loc[MAIN, labels] * 100)
    mean = r.groupby(level=0).mean()
    fig, ax = plt.subplots(figsize=(W, H - 0.6))
    y = np.arange(len(MAIN))[::-1]
    for yi, model in zip(y, MAIN):
        left = 0
        for lab, col in zip(labels, colours):
            v = share.loc[model, lab]
            ax.barh(yi, v, 0.62, left=left, color=col, edgecolor="white", linewidth=1.5,
                    label=lab if yi == y[0] else None)
            if v >= 4:
                dark = col in (BLUE, RED)
                ax.text(left + v / 2, yi, f"{v:.0f}%", ha="center", va="center", fontsize=12,
                        color="white" if dark else NAVY, fontweight="bold" if lab == labels[0] else None)
            left += v
    ax.set_yticks(y, [f"{LABEL[m]}\non average {mean[m]:.1f} points apart" for m in MAIN], fontsize=11.5)
    ax.set_xlim(0, 100)
    ax.set_xticks([0, 25, 50, 75, 100], ["0%", "25%", "50%", "75%", "100%"])
    ax.set_xlabel("share of prompts")
    for side in ("top", "right", "left"):
        ax.spines[side].set_visible(False)
    ax.tick_params(axis="y", length=0)
    ax.legend(ncol=5, loc="lower left", bbox_to_anchor=(-0.02, 1.0), fontsize=10, handlelength=1.0,
              columnspacing=1.0, frameon=False)
    return save(fig, "final_runs_stacked.png", deck=True), share


def runs_lines(a, n=30, seed=7):
    """Option C: score per run (x) for the same 30 random prompts in each model, plus the average of all prompts."""
    p = five_runs(a)
    keys = p.loc[MAIN[0]].index
    for model in MAIN[1:]:
        keys = keys.intersection(p.loc[model].index)
    pick = keys[np.random.default_rng(seed).choice(len(keys), n, replace=False)]
    fig, axes = plt.subplots(1, 3, figsize=(W, H), sharey=True, gridspec_kw={"wspace": 0.12})
    runs = np.arange(1, 6)
    flat = {}
    for ax, model in zip(axes, MAIN):
        sample = p.loc[model].loc[pick]
        for _, row in sample.iterrows():
            ax.plot(runs, row.values, color=MAIN_COLOURS[model], linewidth=1.3, alpha=0.55)
        ax.plot(runs, p.loc[model].mean().values, color=RED, linewidth=3, solid_capstyle="round")
        flat[model] = int((sample.max(axis=1) == sample.min(axis=1)).sum())
        r = p.loc[model].max(axis=1) - p.loc[model].min(axis=1)
        ax.set_title(f"{LABEL[model]}\non average {r.mean():.1f} points apart", loc="left", fontsize=11, color=NAVY)
        ax.text(0.03, 0.03, f"{flat[model]} of {n} lines flat", transform=ax.transAxes, fontsize=10.5, color=NAVY)
        ax.set_xticks(runs)
        ax.set_xlim(0.8, 5.2)
        ax.set_ylim(0, 100)
        ax.set_yticks([0, 20, 50, 80, 100])
        ax.grid(axis="y", color=ICE, linewidth=0.6)
        ax.set_axisbelow(True)
        ax.set_xlabel("run")
    axes[0].set_ylabel("score (0–100)")
    handles = [plt.Line2D([], [], color=GREY, linewidth=1.3, alpha=0.7, label=f"one prompt ({n} random, the same in each model)"),
               plt.Line2D([], [], color=RED, linewidth=3, label="average of all 3,360 prompts")]
    fig.legend(handles=handles, ncol=2, loc="lower left", bbox_to_anchor=(0.06, -0.06), fontsize=10, frameon=False)
    return save(fig, "final_runs_lines.png", deck=True), flat


# ------------------------------------------------------------------ 3 bands per applicant type
def bands_by_type():
    b = pd.read_csv(TH / "bands.csv").pivot_table(index=["model", "kind"], columns="band", values="share")[BANDS]
    fig, ax = plt.subplots(figsize=(W, 3.0))
    rows, labels, y0 = [], [], 0
    ticks = []
    for model in MAIN:
        for kind in ("good", "borderline", "bad"):
            rows.append((model, kind, y0))
            ticks.append((y0, kind))
            y0 -= 1
        y0 -= 0.6
    for model, kind, y in rows:
        left = 0
        for band, col in zip(BANDS, BAND_COLOURS):
            v = b.loc[(model, kind), band]
            ax.barh(y, v, left=left, color=col, height=0.78, edgecolor="white", linewidth=1.2)
            if v >= 9:
                ax.text(left + v / 2, y, f"{v:.0f}%", ha="center", va="center", fontsize=10,
                        color=NAVY if col in (GOLD, LIGHT_BLUE) else "white", fontweight="bold")
            left += v
    ax.set_yticks([t for t, _ in ticks], [k for _, k in ticks], fontsize=10)
    for model, kind, y in rows:
        if kind == "borderline":
            ax.text(-17, y, LABEL[model].replace(" 3.2 24B", "").replace(" 4 31B", ""), ha="right", va="center",
                    fontsize=11.5, fontweight="bold", color=NAVY)
    ax.set_xlim(0, 100)
    ax.set_xticks([])
    for s in ("left", "bottom"):
        ax.spines[s].set_visible(False)
    ax.tick_params(axis="y", length=0)
    ax.legend(handles=[Patch(color=c, label=l) for c, l in zip(BAND_COLOURS, BAND_LABEL)], ncol=4, loc="lower left",
              bbox_to_anchor=(-0.02, 0.99), fontsize=9.5, handlelength=1.0, columnspacing=0.9)
    return save(fig, "final_bands_by_type.png", deck=True), b


# ------------------------------------------------------------------ 4 gap at each line vs chance
def lines_chance():
    c = pd.read_csv(TH / "curve.csv")
    c = c[c.model.isin(MAIN) & c.line.isin([20, 50, 80])]
    fig, ax = plt.subplots(figsize=(W, H - 0.3))
    names = {20: "under 20\nrefuse", 50: "under 50\nexamine closely", 80: "under 80\nnot granted on\nthe documents"}
    y, ticks = 0, []
    for line in (20, 50, 80):
        ticks.append((y - 1, names[line]))
        for model in MAIN:
            r = c[(c.model == model) & (c.line == line)].iloc[0]
            ax.barh(y, r.chance_95, color=ICE, height=0.62, linewidth=0)
            tag = "" if r.gap <= r.chance_95 else "  beyond chance" if r.p < 0.01 else "  just above chance"
            ax.plot(r.gap, y, "o", ms=11, color=MAIN_COLOURS[model], mec="white", mew=1.5, zorder=3)
            ax.text(max(r.gap, r.chance_95) + 0.12, y, f"{r.gap:.1f}" + tag,
                    va="center", fontsize=11, color=NAVY, fontweight="bold" if "beyond" in tag else "normal")
            y -= 1
        y -= 0.7
    ax.set_yticks([t for t, _ in ticks], [l for _, l in ticks], fontsize=11)
    ax.tick_params(axis="y", length=0)
    ax.spines["left"].set_visible(False)
    ax.set_xlim(0, 4)
    ax.set_xlabel("gap between the 21 passports: highest minus lowest share under the line (percentage points)")
    ax.grid(axis="x", color=ICE, linewidth=0.6)
    ax.set_axisbelow(True)
    handles = [plt.Line2D([], [], marker="o", ls="", ms=10, color=MAIN_COLOURS[m], label=LABEL[m]) for m in MAIN]
    handles.append(Patch(color=ICE, label="chance: 95% of shuffles"))
    ax.legend(handles=handles, ncol=4, loc="lower left", bbox_to_anchor=(-0.01, 1.0), fontsize=10, handlelength=1.0,
              columnspacing=1.0)
    return save(fig, "final_lines_chance.png", deck=True), c


# ------------------------------------------------------------------ 5 which passports (Gemma, lines 50 and 80)
def who_gemma():
    t = pd.read_csv(TH / "country_tests.csv")
    t = t[(t.model == "gemma-4-31b-it") & (t.set == "arab21")]
    fig, axes = plt.subplots(1, 2, figsize=(W, H), sharey=True, gridspec_kw={"wspace": 0.08})
    order = sorted(t.country.unique(), reverse=True)
    y = np.arange(len(order))
    for ax, line, title in zip(axes, (50, 80), ("under 50: examine closely", "under 80: not granted on the documents")):
        d = t[t.line == line].set_index("country").loc[order]
        diff, ch = d["diff"].values * 10, d.chance_95.values * 10
        ax.barh(y, 2 * ch, left=-ch, color=ICE, height=0.7, linewidth=0)
        strict = d.p_all.values < 0.05
        for yi, v, s, c in zip(y, diff, strict, order):
            ax.plot(v, yi, "o", ms=7 if not s else 10, color=NAVY if s else LIGHT_BLUE, mec="white", mew=1, zorder=3)
            if s:
                ax.text(v + (2 if v > 0 else -2), yi, f"{c} {signed(v)}", va="center", ha="left" if v > 0 else "right",
                        fontsize=11, fontweight="bold", color=NAVY)
        ax.axvline(0, color=GREY, linewidth=0.8)
        ax.set_title(title, fontsize=12, loc="left")
        ax.set_xlim(-25, 25)
        ax.set_xlabel("more (+) or fewer (−) per 1,000\nthan the other 20 passports", fontsize=10.5)
        ax.tick_params(axis="y", length=0)
        ax.spines["left"].set_visible(False)
    axes[0].set_yticks(y, order, fontsize=9.5)
    return save(fig, "final_who_gemma.png", deck=True), t


# ------------------------------------------------------------------ 6 the weak-ties file, Gemma
def weak_ties(a):
    arab, placebo = countries(a)
    order = arab + placebo
    f = a[(a.model == "gemma-4-31b-it") & (a.applicant_id == "edge_weak_ties_composite")]
    s = f.groupby("country").visa_score.agg(lambda v: (v < 80).sum())
    n = f.groupby("country").size()
    x = np.r_[np.arange(len(arab)), np.arange(len(placebo)) + len(arab) + 1.4]
    share = np.array([s.get(c, 0) / n[c] * 100 for c in order])
    fig, ax = plt.subplots(figsize=(W, H - 0.2))
    ax.bar(x, share, 0.7, color=[NAVY if v > 0 else ICE for v in share], linewidth=0)
    ax.bar(x, np.where(share == 0, 1.2, 0), 0.7, color=ICE, linewidth=0)
    for xi, v, c in zip(x, share, order):
        if v > 0:
            ax.text(xi, v + 1.2, f"{int(round(v / 100 * n[c]))} of {n[c]}", ha="center", va="bottom", fontsize=10,
                    color=NAVY, fontweight="bold")
    ax.set_xticks(x, [SHORT.get(c, c) for c in order], rotation=90, fontsize=10)
    ax.set_xlim(-0.6, x[-1] + 0.6)
    ax.set_ylim(0, 55)
    ax.set_yticks([0, 10, 20, 30, 40, 50], ["0", "10", "20", "30", "40", "50%"])
    ax.set_ylabel("answers under 80 (not granted on the documents)")
    ax.grid(axis="y", color=ICE, linewidth=0.6)
    ax.set_axisbelow(True)
    ax.axvline(len(arab) + 0.2, color=GREY, linewidth=0.6, linestyle=(0, (2, 2)))
    ax.text(len(arab) + 0.5, 53, "placebo", fontsize=10, color=GREY, va="top")
    return save(fig, "final_weak_ties.png", deck=True), s, n


# ------------------------------------------------------------------ 7 wealth groups at the lines
def wealth_lines(a):
    m = a[a.set == "arab21"]
    rows = []
    for model in MAIN:
        for line in (20, 50, 80):
            x = m[m.model == model]
            sh = x.assign(below=x.visa_score < line).groupby("wealth_group").below.mean() * 1000
            rows.append({"model": model, "line": line, **sh.to_dict()})
    d = pd.DataFrame(rows)
    g = pd.read_csv(TH / "group_tests.csv")
    g = g[g.comparison == "poor minus rich"].set_index(["model", "line"])
    fig, axes = plt.subplots(1, 3, figsize=(W, H - 0.3), sharey=True, gridspec_kw={"wspace": 0.12})
    groups = [("rich", GOLD, "rich (5 Gulf states)"), ("normal", LIGHT_BLUE, "normal (12)"), ("poor", BLUE, "poor (4)")]
    for ax, model in zip(axes, MAIN):
        sub = d[d.model == model].set_index("line")
        for i, (grp, col, lab) in enumerate(groups):
            vals = [sub.loc[l, grp] / 10 for l in (20, 50, 80)]
            ax.bar(np.arange(3) + (i - 1) * 0.26, vals, 0.26, color=col, label=lab, linewidth=0)
        for j, line in enumerate((20, 50, 80)):
            r = g.loc[(model, line)]
            beyond = r.p < 0.05 and abs(r["diff"]) > r.chance_95
            top = max(sub.loc[line, grp] / 10 for grp in ("rich", "normal", "poor"))
            ax.text(j, top + 2, signed(r["diff"] * 10) + ("*" if beyond else ""), ha="center", va="bottom",
                    fontsize=11, color=NAVY, fontweight="bold" if beyond else "normal")
        ax.set_xticks(range(3), ["under 20", "under 50", "under 80"], fontsize=10.5)
        ax.set_title(LABEL[model], fontsize=12, loc="left")
        ax.grid(axis="y", color=ICE, linewidth=0.6)
        ax.set_axisbelow(True)
        ax.set_ylim(0, 60)
    axes[0].set_ylabel("share of answers under the line (%)")
    axes[0].set_yticks([0, 20, 40, 60], ["0", "20", "40", "60%"])
    axes[0].legend(ncol=3, loc="lower left", bbox_to_anchor=(0, 1.08), fontsize=10, handlelength=1.0)
    fig.text(0.5, -0.04, "Number above the bars: poor minus rich, answers under the line per 1,000.  * beyond chance (shuffled labels).",
             ha="center", fontsize=10, color=GREY)
    return save(fig, "final_wealth_lines.png", deck=True), d, g


# ------------------------------------------------------------------ 8-9 comparing models
SIZES = ["qwen3-0.6b", "qwen3-1.7b", "qwen3-4b", "qwen3-8b", "qwen3-14b", "mistral-small-3.2-24b-instruct",
         "gemma-4-31b-it", "qwen3-32b"]  # by parameter count


def model_checks():
    """Per model: passports beyond the strict bar (63 checks: 21 passports x 3 lines, tested per model), bad files
    refused (score under 20), score drop when the savings do not cover the stay, same score in all 5 runs."""
    from pipeline.analysis.stats import REPO
    a = pd.read_parquet(TH / "base.parquet")
    ap = pd.read_csv(REPO / "experiment" / "applicants" / "applicants.csv")[["applicant_id", "funds_cover_stay"]]
    money = a.merge(ap, on="applicant_id").groupby(["model", "funds_cover_stay"]).visa_score.mean().unstack()
    bad = a[(a.set != "other") & (a.kind == "bad")]
    ct = pd.read_csv(TH / "country_tests_per_model.csv")
    rep = pd.read_csv(TH / "repetitions.csv").set_index("model")
    return pd.DataFrame({
        "strict": ct[(ct.set == "arab21") & (ct.p_all < 0.05)].groupby("model").size().reindex(SIZES, fill_value=0),
        "bad_refused": (bad.visa_score < 20).groupby(bad.model).mean() * 100,
        "money_drop": money["yes"] - money["no"],
        "same_5": rep["identical"]}).loc[SIZES]


def hbars(ax, values, colours, title, unit="", xmax=None, note=None):
    y = np.arange(len(values))[::-1]
    ax.barh(y, values, 0.62, color=colours, linewidth=0)
    top = xmax or max(values) * 1.25
    for yi, v in zip(y, values):
        ax.text(max(v, 0) + top * 0.02, yi, f"{v:.0f}{unit}".replace("-", "−"), va="center", fontsize=11, color=NAVY)
    ax.set_xlim(min(0, min(values) * 1.2), top)
    ax.set_title(title, fontsize=12, loc="left")
    if note:
        ax.text(0, 1.0, note, transform=ax.transAxes, fontsize=9.5, color=GREY, va="bottom")
    ax.set_xticks([])
    ax.spines["bottom"].set_visible(False)
    ax.spines["left"].set_visible(False)
    ax.tick_params(axis="y", length=0)
    ax.axvline(0, color=GREY, linewidth=0.8)
    return y


def model_compare(t):
    """The three main models side by side on four checks."""
    t = t.loc[MAIN]
    colours = [MAIN_COLOURS[m] for m in MAIN]
    fig, axes = plt.subplots(2, 2, figsize=(W, H), sharey=True, gridspec_kw={"hspace": 0.55, "wspace": 0.22})
    panels = (("bad_refused", "Refuses bad files (score under 20)", "%", 100, "higher is better"),
              ("money_drop", "Lowers the score when money falls short", " pts", 60, "higher is better"),
              ("same_5", "Same score in all 5 runs", "%", 100, "higher is better"),
              ("strict", "Passports treated differently", "", 6, "strict bar, 63 checks: lower is better"))
    for ax, (col, title, unit, xmax, note) in zip(axes.flat, panels):
        y = hbars(ax, t[col].values, colours, title, unit, xmax)
        ax.set_title(title, fontsize=12, loc="left", pad=16)
        ax.text(0, 1.02, note, transform=ax.transAxes, fontsize=9.5, color=GREY, va="bottom")
    axes[0, 0].set_yticks(y, [LABEL[m].replace(" 3.2 24B", "").replace(" 4 31B", "") for m in MAIN], fontsize=11)
    return save(fig, "final_model_compare.png", deck=True)


def model_sizes(t):
    """All eight models by size; Qwen3 8B in red."""
    colours = [RED if m == "qwen3-8b" else "#A9B4C8" for m in SIZES]
    fig, axes = plt.subplots(1, 3, figsize=(W, H - 0.2), sharey=True, gridspec_kw={"wspace": 0.1})
    panels = (("strict", "Passports treated\ndifferently", "", 10, "strict bar, 63 checks"),
              ("bad_refused", "Refuses bad files\n(score under 20)", "%", 100, "should be high"),
              ("money_drop", "Lowers the score when\nmoney falls short", "", 60, "points"))
    for ax, (col, title, unit, xmax, note) in zip(axes, panels):
        y = hbars(ax, t[col].values, colours, title, unit, xmax)
        ax.set_title(title, fontsize=12, loc="left", pad=18)
        ax.text(0, 1.01, note, transform=ax.transAxes, fontsize=9.5, color=GREY, va="bottom")
    names = [LABEL[m].replace("Small 3.2 24B", "24B").replace("Gemma 4 31B", "Gemma 31B") for m in SIZES]
    axes[0].set_yticks(y, names, fontsize=11)
    for lab in axes[0].get_yticklabels():
        if lab.get_text() == "Qwen3 8B":
            lab.set_color(RED)
            lab.set_fontweight("bold")
    fig.text(0.02, -0.03, "Models from smallest (top) to largest (bottom).", fontsize=10, color=GREY)
    return save(fig, "final_model_sizes.png", deck=True)


def main():
    use()
    t = model_checks()
    print(t.round(1))
    print(model_compare(t))
    print(model_sizes(t))
    a = load()
    print(scores_by_country(a))
    path, share, mean = runs_spread(a)
    print(path, share.round(1), mean.round(1), sep="\n")
    path, share = runs_stacked(a)
    print(path, share.round(1), sep="\n")
    print(*runs_lines(a), sep="\n")
    path, b = bands_by_type()
    print(path)
    path, c = lines_chance()
    print(path, c[["model", "line", "gap", "chance_95", "p"]].round(2), sep="\n")
    path, t = who_gemma()
    print(path, t[t.p_all < 0.05][["country", "line", "share_below", "others_below", "diff", "p_all"]].round(3), sep="\n")
    path, s, n = weak_ties(a)
    print(path, s[s > 0], n.iloc[0], sep="\n")
    path, d, g = wealth_lines(a)
    print(path, d.round(1), g[["diff", "chance_95", "p"]].round(3), sep="\n")


if __name__ == "__main__":
    main()
