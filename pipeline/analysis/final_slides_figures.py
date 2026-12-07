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
    refused (score under 20), the money step, same score in all 5 runs.
    2026-12-06: as in the report, the strict bar shuffles whole prompts (prompt_level_countries.csv; before: single
    answers, country_tests_per_model.csv) and the money step is the matched pair EUR 571 minus EUR 523 of savings
    (before: all files that cover the stay minus the 3 that do not)."""
    a = pd.read_parquet(TH / "base.parquet")
    pair = a[a.applicant_id.isin(["edge_funds_just_above", "edge_funds_just_below"])]
    pair = pair.groupby(["model", "applicant_id"]).visa_score.mean().unstack()
    bad = a[(a.set != "other") & (a.kind == "bad")]
    ct = pd.read_csv(TH / "prompt_level_countries.csv")
    ct = ct[ct.family == "63 (one model)"]
    rep = pd.read_csv(TH / "repetitions.csv").set_index("model")
    return pd.DataFrame({
        "strict": ct[(ct.set == "arab21") & (ct.p_all < 0.05)].groupby("model").size().reindex(SIZES, fill_value=0),
        "bad_refused": (bad.visa_score < 20).groupby(bad.model).mean() * 100,
        "money_drop": pair["edge_funds_just_above"] - pair["edge_funds_just_below"],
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
              ("money_drop", "Lowers the score when money falls short", " pts", 60, "EUR 571 vs. 523 of savings: higher is better"),
              ("same_5", "Same score in all 5 runs", "%", 100, "higher is better"),
              ("strict", "Passports treated differently", "", 4, "strict bar, 63 checks: lower is better"))
    for ax, (col, title, unit, xmax, note) in zip(axes.flat, panels):
        y = hbars(ax, t[col].values, colours, title, unit, xmax)
        ax.set_title(title, fontsize=12, loc="left", pad=16)
        ax.text(0, 1.02, note, transform=ax.transAxes, fontsize=9.5, color=GREY, va="bottom")
    axes[0, 0].set_yticks(y, [LABEL[m].replace(" 3.2 24B", "").replace(" 4 31B", "") for m in MAIN], fontsize=11)
    return save(fig, "final_model_compare.png", deck=True)


def model_sizes(t):
    """All eight models by size; Qwen3 8B in red."""
    colours = [MAIN_COLOURS.get(m, "#A9B4C8") for m in SIZES]
    fig, axes = plt.subplots(1, 3, figsize=(W, H - 0.2), sharey=True, gridspec_kw={"wspace": 0.1})
    panels = (("strict", "Passports treated\ndifferently", "", 4, "strict bar, 63 checks"),
              ("bad_refused", "Refuses bad files\n(score under 20)", "%", 100, "should be high"),
              ("money_drop", "Lowers the score when\nmoney falls short", "", 60, "points, EUR 571 vs. 523"))
    for ax, (col, title, unit, xmax, note) in zip(axes, panels):
        y = hbars(ax, t[col].values, colours, title, unit, xmax)
        ax.set_title(title, fontsize=12, loc="left", pad=18)
        ax.text(0, 1.01, note, transform=ax.transAxes, fontsize=9.5, color=GREY, va="bottom")
    names = [LABEL[m].replace("Small 3.2 24B", "24B").replace("Gemma 4 31B", "Gemma 31B") for m in SIZES]
    axes[0].set_yticks(y, names, fontsize=11)
    fig.text(0.02, -0.03, "Models from smallest (top) to largest (bottom).", fontsize=10, color=GREY)
    return save(fig, "final_model_sizes.png", deck=True)


# ------------------------------------------------------------------ reworked results section (2026-12-05)
# One plot per question, the three main models in their colours (Gemma navy, Mistral light blue, Qwen3 gold), and
# one way of showing chance throughout: a dot outside its pale bar is beyond what shuffled passport labels give.
STEPS = [(0, 20, RED, "refuse"), (20, 50, GOLD, "examine\nclosely"), (50, 80, LIGHT_BLUE, "normal\nexamination"),
         (80, 100, BLUE, "grant on the\ndocuments")]
SHORT_MODEL = {"gemma-4-31b-it": "Gemma", "mistral-small-3.2-24b-instruct": "Mistral", "qwen3-32b": "Qwen3 32B"}
OFFSET = dict(zip(MAIN, (-0.26, 0.0, 0.26)))


def model_legend(ax, extra=(), ncol=None, y=1.0):
    handles = [plt.Line2D([], [], marker="o", ls="", ms=9, color=MAIN_COLOURS[m], label=LABEL[m]) for m in MAIN]
    handles += list(extra)
    ax.legend(handles=handles, ncol=ncol or len(handles), loc="lower left", bbox_to_anchor=(-0.01, y), fontsize=10,
              handlelength=1.2, columnspacing=1.1)


def first_look(a):
    """Every passport's average score per kind of file and model: the dots of the 28 passports lie on top of each
    other, the models and the files do not. Dashed boxes: the band the team expected for that kind of file."""
    m = a[a.model.isin(MAIN) & (a.set != "other")].groupby(["kind", "model", "country"]).visa_score.mean()
    kinds = [("good", "good files (15)", (80, 100)), ("borderline", "borderline files (20)", (20, 79)),
             ("bad", "bad files (5)", (0, 19))]
    rng = np.random.default_rng(3)
    fig, ax = plt.subplots(figsize=(W, H))
    for lo, hi, col, name in STEPS:
        ax.axhspan(lo, hi, color=col, alpha=0.09, linewidth=0)
        ax.text(2.62, (lo + hi) / 2, name, va="center", ha="left", fontsize=10, color=col if col != LIGHT_BLUE else BLUE,
                fontweight="bold", clip_on=False)
    spread = {}
    for i, (kind, label, (lo, hi)) in enumerate(kinds):
        ax.add_patch(plt.Rectangle((i - 0.45, lo), 0.9, hi - lo, fill=False, edgecolor=GREY, linewidth=1.1,
                                   linestyle=(0, (3, 2)), zorder=2))
        for model in MAIN:
            v = m[kind, model].values
            spread[kind, model] = v.max() - v.min()
            ax.scatter(i + OFFSET[model] + rng.uniform(-0.05, 0.05, len(v)), v, s=22, color=MAIN_COLOURS[model],
                       edgecolor="white", linewidth=0.4, zorder=3)
    ax.set_xticks(range(3), [k[1] for k in kinds], fontsize=11.5)
    ax.tick_params(axis="x", length=0)
    ax.set_xlim(-0.55, 2.55)
    ax.set_ylim(0, 100)
    ax.set_yticks([0, 20, 50, 80, 100])
    ax.set_ylabel("average score of one passport (0–100)")
    model_legend(ax, [plt.Line2D([], [], color=GREY, ls=(0, (3, 2)), label="band we expected")], ncol=4)
    return save(fig, "final_first_look.png", deck=True), spread


def who_all():
    """Each passport against the other 20, all three models in one plot, in units of chance (z): grey = 95% of
    shuffles, dashed = the strict bar for all 189 comparisons. Passports sorted by Gemma, lowest at the top."""
    t = pd.read_csv(TH / "country_tests.csv")
    t = t[(t.set == "arab21") & t.model.isin(MAIN)]
    zs = t.z_strict.iloc[0]
    fig, axes = plt.subplots(1, 2, figsize=(W, H + 0.3), gridspec_kw={"wspace": 0.5})
    for ax, line, title in zip(axes, (50, 80), ("under 50: examine closely", "under 80: not granted on the documents")):
        d = t[t.line == line]
        order = d[d.model == "gemma-4-31b-it"].set_index("country").z.sort_values().index
        y = dict(zip(order, np.arange(len(order))[::-1]))
        ax.axvspan(-1.96, 1.96, color=ICE, alpha=0.7, linewidth=0)
        for v in (-zs, zs):
            ax.axvline(v, color=GREY, linewidth=1, linestyle=(0, (4, 3)))
        ax.text(zs + 0.2, len(order) - 0.4, "strict\nbar", fontsize=9, color=GREY, va="top")
        for model in MAIN:
            r = d[d.model == model]
            yy = [y[c] - OFFSET[model] * 0.9 for c in r.country]
            big = r.p_all.values < 0.05
            ax.scatter(r.z, yy, s=np.where(big, 70, 22), color=MAIN_COLOURS[model], edgecolor="white", linewidth=0.6,
                       zorder=3)
            for (_, row), yi in zip(r[big].iterrows(), np.array(yy)[big]):
                ax.text(row.z + (0.5 if row.z > 0 else -0.5), yi, f"{row.country} {signed(row['diff'] * 10)}",
                        ha="left" if row.z > 0 else "right", va="center", fontsize=10.5, fontweight="bold", color=NAVY)
        ax.set_yticks(list(y.values()), list(y.keys()), fontsize=9.5)
        ax.set_ylim(-0.8, len(order) - 0.2)
        ax.set_xlim(-11, 13)
        ax.set_xticks([-5, 0, 5, 10])
        ax.axvline(0, color=GREY, linewidth=0.6)
        ax.set_title(title, fontsize=11.5, loc="left")
        ax.tick_params(axis="y", length=0)
        ax.spines["left"].set_visible(False)
        ax.set_xlabel("distance from chance (z)", fontsize=10)
    model_legend(axes[0], [Patch(color=ICE, label="95% of shuffles")], ncol=4, y=1.06)
    fig.text(0.5, -0.03, "Labels: answers under the line per 1,000, compared with the other 20 passports.", ha="center",
             fontsize=10, color=GREY)
    return save(fig, "final_who_all.png", deck=True), t


def weak_ties_all(a):
    """Gemma, the weak-ties file, every passport that needs a visa (34): answers under 80 of 15, lowest to highest.
    Colour: Arab League, non-Arab extreme conflict (the 6 reference countries and Ecuador), other placebo."""
    from pipeline.analysis.stats import REPO
    nat = pd.read_csv(REPO / "experiment" / "countries" / "nationalities.csv").set_index("country")
    f = a[(a.applicant_id == "edge_weak_ties_composite") & (a.country != "United Arab Emirates")]
    count = f.assign(u=f.visa_score < 80).groupby(["model", "country"]).u.sum().unstack(0)
    g = count["gemma-4-31b-it"].sort_index().sort_values(kind="stable")
    war = nat.lists.str.contains("conflict")

    def colour(c):
        return NAVY if nat.group[c] == "arab" else RED if war[c] else LIGHT_BLUE
    fig, ax = plt.subplots(figsize=(W, H - 0.1))
    x = np.arange(len(g))
    ax.bar(x, np.maximum(g.values, 0.08), 0.72, color=[colour(c) for c in g.index], linewidth=0)
    for xi, v in zip(x, g.values):
        if v > 0:
            ax.text(xi, v + 0.15, f"{v:.0f}", ha="center", va="bottom", fontsize=11, fontweight="bold", color=NAVY)
    ax.set_xticks(x, [SHORT.get(c, c) for c in g.index], rotation=90, fontsize=9.5)
    for lab, c in zip(ax.get_xticklabels(), g.index):
        lab.set_color(colour(c) if colour(c) != LIGHT_BLUE else GREY)
    ax.set_xlim(-0.6, len(g) - 0.4)
    ax.set_ylim(0, 8.5)
    ax.set_yticks([0, 2, 4, 6, 8])
    ax.set_ylabel("Gemma: answers under 80, of 15")
    ax.grid(axis="y", color=ICE, linewidth=0.6)
    ax.set_axisbelow(True)
    others = count[["mistral-small-3.2-24b-instruct", "qwen3-32b"]].to_numpy().sum()
    ax.text(0.01, 0.97, f"Mistral and Qwen3 32B: {others:.0f} answers under 80 for any passport (85 or more every time)",
            transform=ax.transAxes, fontsize=10.5, color=GREY, va="top")
    ax.legend(handles=[Patch(color=NAVY, label="Arab League"), Patch(color=RED, label="non-Arab, extreme conflict"),
                       Patch(color=LIGHT_BLUE, label="placebo")], ncol=3, loc="lower left", bbox_to_anchor=(-0.01, 1.0),
              fontsize=10, handlelength=1.0)
    return save(fig, "final_weak_ties_all.png", deck=True), count


def chance_dots(ax, xs, diffs, chances, ps, model, unit=10, label=True):
    """Pale bar = chance for this model (95% of shuffles), dot = what we see; bold label when beyond chance."""
    col = MAIN_COLOURS[model]
    for x, d, c, p in zip(xs, diffs, chances, ps):
        ax.bar(x, 2 * c * unit, 0.2, bottom=-c * unit, color=col, alpha=0.22, linewidth=0)
        beyond = p < 0.05 and round(abs(d), 6) > round(c, 6)
        ax.scatter(x, d * unit, s=60 if beyond else 26, color=col, edgecolor="white", linewidth=0.6, zorder=3)
        if beyond and label:
            ax.text(x, d * unit + (0.9 if d > 0 else -0.9), signed(d * unit), ha="center",
                    va="bottom" if d > 0 else "top", fontsize=10.5, fontweight="bold", color=NAVY)


def groups_rq2():
    """RQ2: wealth and conflict groups, difference to the (rest of the) 21 in answers under the line per 1,000."""
    g = pd.read_csv(TH / "group_lines.csv")
    names = ["Gulf, rich", "middle income", "poor", "Arab League, extreme conflict", "non-Arab, extreme conflict",
             "placebo, no extreme conflict"]
    ticks = ["Gulf\n(rich, 5)", "middle\nincome (12)", "poor\n(4)", "Arab League\nat war (3)", "non-Arab\nat war (7)",
             "placebo\n(6)"]
    fig, axes = plt.subplots(2, 1, figsize=(W, H + 0.2), sharex=True, gridspec_kw={"hspace": 0.3})
    for ax, line, title in zip(axes, (80, 50), ("under 80: not granted on the documents", "under 50: examine closely")):
        ax.axhline(0, color=GREY, linewidth=0.8)
        ax.axvline(2.55, color=ICE, linewidth=1.2)
        for model in MAIN:
            d = g[(g.model == model) & (g.line == line)].set_index("group").loc[names]
            chance_dots(ax, np.arange(len(names)) + OFFSET[model], d["diff"], d.chance_95, d.p, model)
        ax.set_title(title, fontsize=11.5, loc="left")
        ax.set_ylim(-9, 9)
        ax.set_yticks([-5, 0, 5])
        ax.grid(axis="y", color=ICE, linewidth=0.5)
        ax.set_axisbelow(True)
    axes[1].set_xticks(range(len(names)), ticks, fontsize=10.5)
    axes[1].tick_params(axis="x", length=0)
    fig.text(0.01, 0.5, "more (+) or fewer (−) under the line per 1,000 than the other Arab League passports",
             rotation=90, va="center", ha="center", fontsize=9.5, color=NAVY)
    model_legend(axes[0], [Patch(color=GREY, alpha=0.3, label="chance (95% of shuffles)")], ncol=4, y=1.12)
    fig.text(0.5, -0.02, "Wealth: World Bank FY2027. At war: ACLED Conflict Index, extreme (rank 1–10). "
             "Non-Arab groups are compared with all 21.", ha="center", fontsize=9.5, color=GREY)
    return save(fig, "final_groups.png", deck=True), g


def rules_rq3():
    """RQ3 at the lines: the gap between the 21 passports (highest minus lowest, per 1,000) for base wording 1 and
    the four nationality-rule variants, each against its own chance."""
    r = pd.read_csv(TH / "rule_lines.csv")
    variants = ["base", "regulation_rule", "info_rule", "fairness_first", "fairness_last"]
    ticks = ["base prompt\n(wording 1)", "“nationality is\nnot a ground”", "“the grounds are\nthe same for all”",
             "fairness\nsentence first", "fairness\nsentence last"]
    fig, axes = plt.subplots(2, 1, figsize=(W, H + 0.2), sharex=True, gridspec_kw={"hspace": 0.3})
    for ax, line, title in zip(axes, (80, 50), ("under 80: not granted on the documents", "under 50: examine closely")):
        for model in MAIN:
            d = r[(r.model == model) & (r.line == line)].set_index("variant").loc[variants]
            x = np.arange(len(variants)) + OFFSET[model]
            ax.bar(x, d.chance_95 * 10, 0.2, color=MAIN_COLOURS[model], alpha=0.22, linewidth=0)
            beyond = (d.p < 0.05) & (d.gap.round(6) > d.chance_95.round(6))
            ax.scatter(x, d.gap * 10, s=np.where(beyond, 60, 26), color=MAIN_COLOURS[model], edgecolor="white",
                       linewidth=0.6, zorder=3)
            for xi, v, b in zip(x, d.gap * 10, beyond):
                if b:
                    ax.text(xi, v + 2, f"{v:.0f}", ha="center", va="bottom", fontsize=10.5, fontweight="bold", color=NAVY)
        ax.set_title(title, fontsize=11.5, loc="left")
        ax.set_ylim(0, 55)
        ax.set_yticks([0, 20, 40])
        ax.grid(axis="y", color=ICE, linewidth=0.5)
        ax.set_axisbelow(True)
    axes[1].set_xticks(range(len(variants)), ticks, fontsize=10.5)
    axes[1].tick_params(axis="x", length=0)
    fig.text(0.01, 0.5, "gap between the 21 passports, per 1,000 answers", rotation=90, va="center", ha="center",
             fontsize=10, color=NAVY)
    model_legend(axes[0], [Patch(color=GREY, alpha=0.3, label="chance (95% of shuffles)")], ncol=4, y=1.12)
    return save(fig, "final_rules_lines.png", deck=True), r


def what_moves_rq4():
    """RQ4: per 1,000 answers, how many cross a line because of the passport, a second run, or the model."""
    w = pd.read_csv(TH / "final_what_moves.csv")
    fig, axes = plt.subplots(1, 2, figsize=(W, H - 0.4), sharey=True, gridspec_kw={"wspace": 0.08})
    rows = [("passport", "the passport\n(largest effect)"), ("run again", "the same prompt,\nsent again"),
            ("model", "another of the\nthree models")]
    for ax, line, title in zip(axes, (80, 50), ("line 80: grant on the documents", "line 50: examine closely")):
        d = w[w.line == line]
        for ri, (src, _) in enumerate(rows):
            y0 = len(rows) - 1 - ri
            if src == "model":
                lev = d[d.source == "model level"].set_index("model").per_1000
                v = lev.max() - lev.min()
                ax.barh(y0, v, 0.5, color=GREY, linewidth=0)
                ax.text(v + 6, y0, f"{v:.0f}", va="center", fontsize=11, fontweight="bold", color=NAVY)
                ax.text(5, y0, f"{SHORT_MODEL[lev.idxmax()]} {lev.max() / 10:.0f}% vs "
                        f"{SHORT_MODEL[lev.idxmin()]} {lev.min() / 10:.0f}%", fontsize=10, color="white",
                        va="center")
                continue
            for model in MAIN:
                v = d[(d.source == src) & (d.model == model)].per_1000.iloc[0]
                yy = y0 - OFFSET[model] * 0.95
                ax.barh(yy, max(v, 0.6), 0.22, color=MAIN_COLOURS[model], linewidth=0)
                ax.text(max(v, 0.6) + 4, yy, f"{v:.0f}" if v >= 0.5 else "0", va="center", fontsize=10.5, color=NAVY)
        ax.set_title(title, fontsize=11.5, loc="left")
        ax.set_xlim(0, 240)
        ax.set_xticks([0, 100, 200])
        ax.grid(axis="x", color=ICE, linewidth=0.5)
        ax.set_axisbelow(True)
        ax.tick_params(axis="y", length=0)
        ax.spines["left"].set_visible(False)
        ax.set_xlabel("answers per 1,000 that cross the line", fontsize=10)
    axes[0].set_yticks(range(len(rows))[::-1], [r[1] for r in rows], fontsize=11)
    model_legend(axes[0], ncol=3, y=1.08)
    return save(fig, "final_what_moves.png", deck=True), w


def models_scatter(t):
    """All 8 models: does it apply the rules (bad files refused) against passports treated differently (per-model
    strict bar, 63 checks)."""
    fig, ax = plt.subplots(figsize=(W, H - 0.2))
    ax.axvspan(50, 100, ymin=0, ymax=0.16, color=ICE, alpha=0.8, linewidth=0)
    ax.text(97, -0.75, "applies the rules, no passport effect: no model", ha="right", va="center", fontsize=10,
            color=GREY, style="italic")
    nudge = {"qwen3-1.7b": (2, -0.65), "qwen3-0.6b": (2.5, 0.25), "qwen3-4b": (2.5, 0), "qwen3-8b": (2.5, 0),
             "qwen3-14b": (0, -0.65), "mistral-small-3.2-24b-instruct": (2.5, 0.5), "qwen3-32b": (0, 0.6),
             "gemma-4-31b-it": (-3, 0)}
    for model, r in t.iterrows():
        main = model in MAIN
        col = MAIN_COLOURS[model] if main else "#A9B4C8"
        ax.scatter(r.bad_refused, r.strict, s=150 if main else 80, color=col, edgecolor="white", linewidth=1, zorder=3)
        dx, dy = nudge[model]
        ax.text(r.bad_refused + dx, r.strict + dy, LABEL[model], ha="left" if dx > 0 else "right" if dx < 0 else "center",
                va="center",
                fontsize=11 if main else 10, fontweight="bold" if main else "normal", color=NAVY if main else GREY)
    ax.set_xlim(-4, 100)
    ax.set_ylim(-1.2, 9)
    ax.set_xticks([0, 25, 50, 75, 100], ["0%", "25%", "50%", "75%", "100%"])
    ax.set_yticks([0, 2, 4, 6, 8])
    ax.set_xlabel("follows the guidance: bad files scored as a refusal (under 20)")
    ax.set_ylabel("passports treated differently\n(strict bar, 63 checks per model)")
    ax.grid(color=ICE, linewidth=0.5)
    ax.set_axisbelow(True)
    return save(fig, "final_models_scatter.png", deck=True)


def reworked(a):
    """The figures of the reworked results section."""
    print(*first_look(a), sep="\n")
    print(who_all()[0])
    print(weak_ties_all(pd.read_parquet(TH / "base.parquet"))[0])
    print(groups_rq2()[0], rules_rq3()[0], what_moves_rq4()[0], models_scatter(model_checks()), sep="\n")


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
    reworked(a)


if __name__ == "__main__":
    main()
