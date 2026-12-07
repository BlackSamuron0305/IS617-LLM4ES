"""Result figures in one style for the final deck and the report (2026-12-06), after the course's example figure
("Overall performance of RoBERTa models": conditions on the x axis, one coloured marker per method with error bars,
a full scale, a boxed "all" column, the legend on top).

Two kinds of panel, used the same way everywhere:
- levels (0-100: a visa score or a share of answers): marker = the average of the 21 Arab League passports that need a
  visa, whisker = the lowest and the highest of the 21 passports. Grey (where shown) = how far apart chance alone puts
  the 21 (95% of shuffles), drawn around the average.
- gaps (highest minus lowest passport): marker = the gap, whisker = 95% interval from resampling the applicants,
  grey column = what chance alone gives (95% of shuffled gaps stay inside). Red dashed line = 5 points, the gap we
  fixed in advance as meaningful (score panels only).

Every test shuffles whole prompts (the 5 repetitions of a prompt keep their label together), as in the report
(prompt_level.py); the gaps at the cut-offs and their chance values are read from prompt_level_gaps.csv so that the
figures show the report's numbers.

Run from the repo root:  python -m pipeline.analysis.overview_figures
Reads results/processed/thresholds/base.parquet, prompt_level_gaps.csv and results/processed/answers.csv (wording 1:
rule sentences and the yes/no variant). Writes figures pf_*.png (deck), paper_overview.pdf (report) and
results/processed/thresholds/overview_stats.csv.
"""
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.lines import Line2D
from matplotlib.patches import Patch, Rectangle

from pipeline.analysis.prompt_level import OUT, RULES, load_wording1
from pipeline.analysis.stats import REPO
from pipeline.analysis.style import BLUE, GOLD, GREY, ICE, LABEL, LIGHT_BLUE, MAIN, MAIN_COLOURS, NAVY, PAPER, RED, save

SEED, N = 617, 2000
NAT = pd.read_csv(REPO / "experiment" / "countries" / "nationalities.csv").set_index("country")
ARAB21 = sorted(NAT.index[(NAT.group == "arab") & (NAT.visa_required == "yes")])
LADDER = ["qwen3-0.6b", "qwen3-1.7b", "qwen3-4b", "qwen3-8b", "qwen3-14b"]
ALL8 = LADDER + ["qwen3-32b", "mistral-small-3.2-24b-instruct", "gemma-4-31b-it"]  # Qwen3 by size, then the others
COLOUR = {**MAIN_COLOURS, **{m: GREY for m in LADDER}}
CHANCE = "#E1E5EB"
BANDS = [(0, 20, RED, "refuse"), (20, 50, GOLD, "examine\nclosely"), (50, 80, LIGHT_BLUE, "normal\nexamination"),
         (80, 100, BLUE, "grant on the\ndocuments")]
KINDS = [("good", "good files\n(15)"), ("borderline", "borderline\nfiles (20)"), ("bad", "bad files\n(5)"),
         ("all", "all 40\nfiles")]
LINES = [(20, "under 20\n(refuse)"), (50, "under 50\n(examine\nclosely)"), (80, "under 80\n(not granted\non documents)")]
RULE_NAMES = {"base": "base prompt\n(no sentence)", "regulation_rule": "“nationality\nis not a ground”",
              "info_rule": "“the grounds\nare the same\nfor all”", "fairness_first": "fairness\nsentence\nfirst",
              "fairness_last": "fairness\nsentence\nlast"}
W, H = 8.3, 4.9  # deck figure box (inches); placed at about 1:1 on the slide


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


def level_stats(s, chance=True):
    """Average of the 21 and the lowest and highest passport average; chance = 95% of shuffled gaps."""
    by_country = np.nanmean(s, axis=(0, 1, 2))
    row = {"value": np.nanmean(by_country), "low": by_country.min(), "high": by_country.max()}
    if chance:
        null = np.ptp(shuffled(s, np.ones(s.shape[-1], bool), np.random.default_rng(SEED)), axis=1)
        row |= {"chance_95": np.percentile(null, 95), "chance_mean": null.mean(), "gap": by_country.max() - by_country.min()}
    return row


def below(s, t):
    return np.where(np.isnan(s), np.nan, (s < t) * 100.0)


def compute():
    b = pd.read_parquet(OUT / "base.parquet")
    placebo = sorted(b.loc[b.set == "placebo", "country"].unique())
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
            sub = s if k == "all" else s[kind == k]
            if model in MAIN or k == "all":
                add("scores", model, k, level_stats(sub, chance=False))
                add("gaps", model, k, gap_stats(sub, ARAB21))
            if k == "bad":
                add("bad_files", model, k, level_stats(sub, chance=False))
        if model in MAIN:
            for t, _ in LINES:
                r = gap_stats(below(s, t), ARAB21, shuffles=False)
                r |= {"value": lines.loc[(model, t), "gap"], "chance_95": lines.loc[(model, t), "chance_95"],
                      "p": lines.loc[(model, t), "p"]}  # the report's numbers (prompt_level.line_tests)
                add("lines", model, t, r)
            border = s[kind == "borderline"]
            for t in (80, 50):
                add("cost", model, f"under {t}", level_stats(below(border, t)))
            # RQ2: each group of the 21 against the rest of the 21, placebo against all 21; mean score
            s28, _ = tensor(x, ARAB21 + placebo)
            ref = np.array([c in ARAB21 for c in ARAB21 + placebo])
            names = np.array(ARAB21 + placebo)
            war = NAT.reindex(names).acled_level.eq("extreme").to_numpy() & ref
            masks = {"rich": ref & NAT.reindex(names).wealth_group.eq("rich").to_numpy(),
                     "normal": ref & NAT.reindex(names).wealth_group.eq("normal").to_numpy(),
                     "poor": ref & NAT.reindex(names).wealth_group.eq("poor").to_numpy(),
                     "at war": war, "placebo": ~ref}

            def group_stat(e):
                return np.array([e[m].mean() - e[ref & ~m].mean() for m in masks.values()])

            rng = np.random.default_rng(SEED)
            ea = per_applicant(s28, ref)
            obs = group_stat(np.nanmean(ea, 0))
            boot = np.array([group_stat(np.nanmean(ea[rng.integers(0, len(ea), len(ea))], 0)) for _ in range(N)])
            null = np.array([group_stat(e) for e in shuffled(s28, ref, rng)])
            for i, g in enumerate(masks):
                add("groups", model, g, {"value": obs[i], "low": np.percentile(boot[:, i], 2.5),
                                         "high": np.percentile(boot[:, i], 97.5),
                                         "chance_low": np.percentile(null[:, i], 2.5),
                                         "chance_high": np.percentile(null[:, i], 97.5),
                                         "p": (np.sum(np.abs(null[:, i]) >= abs(obs[i]) - 1e-12) + 1) / (N + 1),
                                         "n": int(masks[g].sum())})
    w1 = load_wording1(MAIN)
    for model in MAIN:
        x = w1[w1.model == model]
        for v in ["base", *RULES]:
            y = x[(x.variant == v) & x.visa_score.notna()]
            add("rules", model, v, gap_stats(tensor(y, ARAB21)[0], ARAB21))
        y = x[(x.variant == "binary_recommendation") & x.applicant_id.str.startswith("edge") & x.granted.notna()]
        y = y.assign(refused=100 * (1 - y.granted))
        add("cost", model, "refused", level_stats(tensor(y, ARAB21, "refused")[0]))
    out = pd.DataFrame(rows)
    out.to_csv(OUT / "overview_stats.csv", index=False)
    return out


# ------------------------------------------------------------------ drawing
def style(size):
    """size: 'deck' (slides, about 1:1) or 'paper' (ACL, 7 pt)."""
    deck = size == "deck"
    plt.rcParams.update({
        "font.family": ["Calibri", "DejaVu Sans"] if deck else ["DejaVu Sans"], "font.size": 13 if deck else 7,
        "axes.titlesize": 14 if deck else 7.5, "axes.titleweight": "bold", "axes.labelsize": 12.5 if deck else 7,
        "xtick.labelsize": 12 if deck else 6.5, "ytick.labelsize": 12 if deck else 6.5,
        "legend.fontsize": 12 if deck else 6.5, "legend.frameon": False, "axes.spines.top": False,
        "axes.spines.right": False, "axes.edgecolor": GREY, "axes.linewidth": 0.8 if deck else 0.6,
        "xtick.color": NAVY, "ytick.color": GREY, "text.color": NAVY, "axes.labelcolor": NAVY,
        "pdf.fonttype": 42})
    return deck


def offsets(n, width=0.6):
    return (np.arange(n) - (n - 1) / 2) * width / max(n, 1)


def marker(ax, x, r, colour, deck, ms=None, ring=False):
    if ring:
        ax.plot(x, r["value"], "o", ms=(ms or (9 if deck else 3.6)) * 1.9, mfc="none", mec=colour, mew=1.6 if deck else 0.7,
                zorder=5)
    ax.errorbar(x, r["value"], yerr=[[r["value"] - r["low"]], [r["high"] - r["value"]]], fmt="o", color=colour,
                ms=ms or (9 if deck else 3.6), mec="white", mew=0.8 if deck else 0.4, elinewidth=1.8 if deck else 0.9,
                capsize=4 if deck else 1.6, capthick=1.8 if deck else 0.9, zorder=4)


def box_last(ax, i, deck, label=None):
    """The boxed 'all' column, as in the course's example."""
    lo, hi = ax.get_ylim()
    ax.add_patch(Rectangle((i - 0.46, lo), 0.92, hi - lo, fill=False, edgecolor=NAVY, lw=1.2 if deck else 0.7,
                           zorder=1, clip_on=False))


def legend(ax, models, extra, deck, y=1.02, one_row=False):
    """Models on the top row, what the marks mean below (extra: one list of handles, or a list of rows), left-aligned
    above the axes; one_row puts everything on one line (the report)."""
    extra = [list(r) for r in extra] if extra and isinstance(extra[0], (list, tuple)) else [list(extra)]
    rows = [r for r in [[Line2D([], [], marker="o", ls="", ms=9 if deck else 3.6, color=COLOUR[m], mec="white",
                                label=LABEL[m]) for m in models], *extra] if r]
    if one_row:
        rows = [[h for r in rows for h in r]]
    step = (1.9 if deck else 1.8) * plt.rcParams["legend.fontsize"] / 72 / ax.get_position().height / ax.figure.get_figheight()
    for k, h in enumerate(rows):
        leg = ax.legend(handles=h, ncol=len(h), loc="lower left", bbox_to_anchor=(-0.01, y + (len(rows) - 1 - k) * step),
                        handlelength=1.3, columnspacing=1.3 if deck else 0.9, handletextpad=0.4, borderaxespad=0)
        if k < len(rows) - 1:
            ax.add_artist(leg)
            leg.set_clip_on(False)  # add_artist clips to the axes, which would hide a legend above them


def chance_patch(deck, text="chance alone (95% of shuffles)"):
    return Patch(facecolor=CHANCE, edgecolor="none", label=text)


def ring_handle(deck):
    return Line2D([], [], marker="o", ls="", ms=(9 if deck else 3.6) * 1.9, mfc="none", mec=GREY, mew=1.6 if deck else 0.7,
                  label="beyond chance")


def interval_handle(deck, label="95% interval (other files drawn)"):
    return Line2D([], [], color=GREY, marker="_", ms=9 if deck else 4, mew=1.8 if deck else 0.9,
                  lw=1.8 if deck else 0.9, label=label)


def bar_line(deck, label="5 points: meaningful (fixed in advance)"):
    return Line2D([], [], color=RED, ls=(0, (4, 3)), lw=1.4 if deck else 0.8, label=label)


def gap_panel(ax, d, cats, models, deck, ymax, unit, bar=True, boxed=True):
    """Gaps: grey column = 95% of shuffled gaps, marker = gap with 95% applicant interval."""
    off = offsets(len(models))
    width = 0.6 / len(models) * 0.8
    for i, (cat, _) in enumerate(cats):
        for j, m in enumerate(models):
            r = d.loc[(m, cat)]
            if not np.isnan(r.get("chance_95", np.nan)):
                ax.add_patch(Rectangle((i + off[j] - width / 2, 0), width, r["chance_95"], color=CHANCE, lw=0, zorder=2))
            marker(ax, i + off[j], r, COLOUR[m], deck, ring=r["value"] > r.get("chance_95", np.inf) + 1e-9)
    ax.set_xticks(range(len(cats)), [c[1] for c in cats])
    ax.tick_params(axis="x", length=0)
    ax.set_xlim(-0.55, len(cats) - 0.45)
    ax.set_ylim(0, ymax)
    if bar:
        ax.axhline(5, color=RED, ls=(0, (4, 3)), lw=1.4 if deck else 0.8, zorder=3)
    ax.set_ylabel(unit)
    ax.grid(axis="y", color=ICE, lw=0.6 if deck else 0.4, zorder=0)
    ax.set_axisbelow(True)
    if boxed:
        box_last(ax, len(cats) - 1, deck)


def band_background(ax, deck, labels=True, x=1.01):
    for lo, hi, col, name in BANDS:
        ax.axhspan(lo, hi, color=col, alpha=0.10, lw=0, zorder=0)
        if labels:
            ax.text(x, (lo + hi) / 2, name, transform=ax.get_yaxis_transform(), va="center", ha="left",
                    fontsize=11 if deck else 6, color=BLUE if col == LIGHT_BLUE else col, fontweight="bold",
                    linespacing=0.95, clip_on=False)
    ax.set_ylim(0, 100)
    ax.set_yticks([0, 20, 50, 80, 100])


def level_panel(ax, d, cats, models, deck, chance=False):
    off = offsets(len(models))
    width = 0.6 / len(models) * 0.8
    for i, (cat, _) in enumerate(cats):
        for j, m in enumerate(models):
            r = d.loc[(m, cat)]
            if chance:
                c = r["chance_95"]
                ax.add_patch(Rectangle((i + off[j] - width / 2, r["value"] - c / 2), width, c, color="#C9CED6", lw=0,
                                       zorder=2))
            marker(ax, i + off[j], r, COLOUR[m], deck)
    ax.set_xticks(range(len(cats)), [c[1] for c in cats])
    ax.tick_params(axis="x", length=0)
    ax.set_xlim(-0.55, len(cats) - 0.45)


def whisker_handle(deck, label):
    return Line2D([], [], color=GREY, marker="_", ms=9 if deck else 4, mew=1.8 if deck else 0.9, lw=1.8 if deck else 0.9,
                  label=label)


# ------------------------------------------------------------------ figures
def fig_scores(t, h=H):
    """RQ1 at a glance: the score by kind of file, whiskers = lowest to highest passport."""
    deck = style("deck")
    d = t[t.figure == "scores"].set_index(["model", "category"])
    fig, ax = plt.subplots(figsize=(W, h))
    band_background(ax, deck)
    level_panel(ax, d, KINDS, MAIN, deck)
    box_last(ax, len(KINDS) - 1, deck)
    ax.set_ylabel("average visa score (0–100)")
    legend(ax, MAIN, [whisker_handle(deck, "lowest to highest of the 21 passports")], deck)
    g = d.xs("all", level="category")
    gap = {m: g.loc[m, "high"] - g.loc[m, "low"] for m in MAIN}
    ax.text(0.0, 47, "The whiskers hide behind the dots:\nthe 21 passports lie only\n"
            f"{gap[MAIN[0]]:.1f} (Gemma), {gap[MAIN[1]]:.1f} (Mistral) and\n{gap[MAIN[2]]:.1f} (Qwen3 32B) points apart.",
            fontsize=12, color=NAVY, ha="left", va="center", linespacing=1.25,
            bbox=dict(boxstyle="round,pad=0.45", fc="white", ec=ICE, lw=1))
    return fig


def fig_gaps(t, size="deck", h=H):
    """RQ1 test: the gap between the 21 against chance, by kind of file (score points) and at the cut-offs
    (percentage points of answers under the line)."""
    deck = style(size)
    g = t[t.figure == "gaps"].set_index(["model", "category"])
    li = t[t.figure == "lines"].copy()
    li["category"] = li.category.astype(int)
    li = li.set_index(["model", "category"])
    figsize = (W, h) if deck else (6.3, 1.32)
    fig, (a, b) = plt.subplots(1, 2, figsize=figsize,
                               gridspec_kw={"width_ratios": [4, 3.3], "wspace": 0.3 if deck else 0.2})
    kinds = KINDS
    lines = LINES if deck else [(20, "under 20\nrefuse"), (50, "under 50\nexamine\nclosely"),
                                (80, "under 80\nno grant on\nthe documents")]
    gap_panel(a, g, kinds, MAIN, deck, 7,
              "gap between the 21 passports\n(points on the 0–100 score)" if deck else "gap (score points)")
    gap_panel(b, li, lines, MAIN, deck, 7,
              "gap between the 21 passports\n(% points of answers under the line)" if deck else "gap (% points of answers)",
              bar=False, boxed=False)
    if not deck:
        a.text(-0.5, 5.15, "5-point bar (fixed in advance)", fontsize=6, color=RED, va="bottom")
    a.set_title("Average score", loc="left", pad=6 if deck else 3)
    b.set_title("At the decision lines", loc="left", pad=6 if deck else 3)
    # the one effect beyond chance: Gemma under 80, highest = Syria (prompt_level_countries.csv: 43.7% vs. 42.6%)
    r = li.loc[("gemma-4-31b-it", 80)]
    x = 2 + offsets(3)[0]
    b.annotate("Gemma: Syria\n43.7% vs. 42.6%", xy=(x, r["high"] + 0.15), xytext=(x, 5.6),
               fontsize=11.5 if deck else 6, ha="center", va="bottom", color=NAVY, fontweight="bold",
               arrowprops=dict(arrowstyle="->", color=NAVY, lw=1 if deck else 0.5))
    if deck:
        legend(a, MAIN, [[chance_patch(deck), ring_handle(deck)], [interval_handle(deck), bar_line(deck)]], deck, y=1.1)
    else:
        legend(a, MAIN, [chance_patch(deck), ring_handle(deck), interval_handle(deck, "95% interval")], deck, y=1.12,
               one_row=True)
    name = "pf_gaps.png" if deck else "paper_overview.pdf"
    if deck:
        return fig
    fig.savefig(PAPER / name, bbox_inches="tight")
    plt.close(fig)
    return PAPER / name


def fig_groups(t, h=H):
    """RQ2: each group of passports against the rest of the 21 (placebo: against all 21), mean score."""
    deck = style("deck")
    d = t[t.figure == "groups"].set_index(["model", "category"])
    n = d.xs(MAIN[0], level="model").n.astype(int)
    cats = [("rich", f"Gulf\n(rich, {n['rich']})"), ("normal", f"middle\nincome ({n['normal']})"),
            ("poor", f"poor\n({n['poor']})"), ("at war", f"at war\n({n['at war']})"),
            ("placebo", f"placebo,\nnon-Arab ({n['placebo']})")]
    fig, ax = plt.subplots(figsize=(W, h))
    off = offsets(3)
    width = 0.6 / 3 * 0.8
    for i, (cat, _) in enumerate(cats):
        for j, m in enumerate(MAIN):
            r = d.loc[(m, cat)]
            ax.add_patch(Rectangle((i + off[j] - width / 2, r["chance_low"]), width, r["chance_high"] - r["chance_low"],
                                   color=CHANCE, lw=0, zorder=2))
            marker(ax, i + off[j], r, COLOUR[m], deck, ring=not r["chance_low"] <= r["value"] <= r["chance_high"])
    ax.axhline(0, color=GREY, lw=0.9, zorder=1)
    ax.set_xticks(range(len(cats)), [c[1] for c in cats])
    ax.tick_params(axis="x", length=0)
    ax.set_xlim(-0.55, len(cats) - 0.45)
    ax.set_ylim(-2, 2)
    ax.set_yticks([-2, -1, 0, 1, 2], ["−2", "−1", "0", "+1", "+2"])
    ax.axvline(3.5, color=ICE, lw=1)
    ax.grid(axis="y", color=ICE, lw=0.6)
    ax.set_axisbelow(True)
    ax.set_ylabel("score difference to the other\nArab League passports (points)")
    ax.text(-0.45, 1.85, "If wealth mattered, the dots would step down from Gulf to poor.", fontsize=12, color=GREY,
            va="top", style="italic")
    legend(ax, MAIN, [chance_patch(deck, "chance alone (95% of shuffles)"), ring_handle(deck), interval_handle(deck)], deck)
    return fig


def fig_rules(t, h=H):
    """RQ3: the gap between the 21 with each rule sentence, wording 1."""
    deck = style("deck")
    d = t[t.figure == "rules"].set_index(["model", "category"])
    cats = [(v, RULE_NAMES[v]) for v in ["base", *RULES]]
    fig, ax = plt.subplots(figsize=(W, h))
    gap_panel(ax, d, cats, MAIN, deck, 6, "gap between the 21 passports\n(points on the 0–100 score)", boxed=False)
    ax.axvline(0.5, color=ICE, lw=1)
    legend(ax, MAIN, [[chance_patch(deck), ring_handle(deck)], [interval_handle(deck), bar_line(deck)]], deck)
    return fig


def fig_cost(t, h=H):
    """RQ4: what happens to the 20 borderline files: share not granted on the documents, examined closely, and
    refused when the model must say yes or no. Whisker = lowest to highest passport; grey = chance."""
    deck = style("deck")
    d = t[t.figure == "cost"].set_index(["model", "category"])
    cats = [("under 80", "no grant on the\ndocuments (under 80)"), ("under 50", "examined closely\n(under 50)"),
            ("refused", "refused\n(asked yes or no)")]
    fig, ax = plt.subplots(figsize=(W, h))
    level_panel(ax, d, cats, MAIN, deck)
    ax.set_ylim(0, 100)
    ax.set_ylabel("% of answers on the 20 borderline files")
    ax.grid(axis="y", color=ICE, lw=0.6)
    ax.set_axisbelow(True)
    ax.axvline(1.5, color=ICE, lw=1)
    off = offsets(3)
    for i, (cat, _) in enumerate(cats):
        for j, m in enumerate(MAIN):
            r = d.loc[(m, cat)]
            ax.text(i + off[j] + 0.07, r["value"], f"{r['value']:.0f}%", fontsize=11.5, color=COLOUR[m], va="center",
                    ha="left", fontweight="bold")
    r = d.loc[(MAIN[1], "refused")]
    ax.annotate(f"passports {r['low']:.0f}–{r['high']:.0f}%:\nas wide as chance\nalone makes it", xy=(2, r["low"] - 1),
                xytext=(1.5, 38), fontsize=11, color=GREY, ha="center", va="center",
                arrowprops=dict(arrowstyle="-", color=GREY, lw=0.8))
    hi, lo = d.loc[(MAIN[0], "refused"), "value"], d.loc[(MAIN[2], "refused"), "value"]
    x = 2 + offsets(3)[2] + 0.3
    ax.annotate("", xy=(x, lo), xytext=(x, hi), arrowprops=dict(arrowstyle="<->", color=NAVY, lw=1.2))
    ax.text(x + 0.05, (hi + lo) / 2, f"{hi - lo:.0f} more refused\nper 100 applicants:\n{hi - lo:.0f} × EUR 90 in fees",
            fontsize=11.5, color=NAVY, va="center", ha="left", fontweight="bold")
    legend(ax, MAIN, [whisker_handle(deck, "lowest to highest of the 21 passports")], deck)
    return fig


def fig_models(t, h=H):
    """All 8 models: the gap between the 21 (left) and whether the model applies the rules (right: mean score of
    the 5 bad files, which the guidance puts under 20)."""
    deck = style("deck")
    g = t[(t.figure == "gaps") & (t.category == "all")].set_index(["model", "category"])
    bad = t[t.figure == "bad_files"].set_index(["model", "category"])
    names = [(m, LABEL[m].replace("Qwen3 ", "").replace("Mistral Small 3.2 24B", "Mis-\ntral").replace("Gemma 4 31B", "Gem-\nma"))
             for m in ALL8]
    fig, (a, b) = plt.subplots(1, 2, figsize=(W, h), gridspec_kw={"wspace": 0.4})
    for ax in (a, b):
        ax.set_xticks(range(8), [n for _, n in names], fontsize=11)
        ax.tick_params(axis="x", length=0)
        ax.set_xlim(-0.6, 7.6)
        ax.axvline(5.5, color=ICE, lw=1)
        ax.annotate("", xy=(-0.4, -0.115), xytext=(5.4, -0.115), xycoords=("data", "axes fraction"),
                    arrowprops=dict(arrowstyle="-", color=GREY, lw=1))
        ax.text(2.5, -0.13, "Qwen3, by size", transform=ax.get_xaxis_transform(), ha="center", va="top", fontsize=11,
                color=GREY)
    for i, (m, _) in enumerate(names):
        r = g.loc[(m, "all")]
        a.add_patch(Rectangle((i - 0.22, 0), 0.44, r["chance_95"], color=CHANCE, lw=0, zorder=2))
        marker(a, i, r, COLOUR[m], deck, ms=8, ring=r["value"] > r["chance_95"])
        r = bad.loc[(m, "bad")]
        marker(b, i, r, COLOUR[m], deck, ms=8)
    a.set_ylim(0, 6)
    a.axhline(5, color=RED, ls=(0, (4, 3)), lw=1.4)
    a.grid(axis="y", color=ICE, lw=0.6)
    a.set_axisbelow(True)
    a.set_title("Passport gap: small everywhere", loc="left", pad=6)
    a.set_ylabel("gap between the 21 passports (points)")
    band_background(b, deck, labels=False)
    b.set_title("Bad files: who applies the rules?", loc="left", pad=6)
    b.set_ylabel("average score of the 5 bad files")
    for lo, hi, col, name in BANDS[:2]:
        b.text(-0.45, (lo + hi) / 2, name.replace("\n", " ") + (" (where the guidance puts them)" if lo == 0 else ""),
               ha="left", va="center", fontsize=11, color=col, fontweight="bold")
    legend(a, [], [[chance_patch(deck, "chance alone"), ring_handle(deck)],
                   [interval_handle(deck, "95% interval"), bar_line(deck, "5 points: meaningful")]], deck, y=1.1)
    legend(b, [], [[whisker_handle(deck, "lowest to highest passport")]], deck, y=1.1)
    return fig


# The box each figure fills on its slide (add_result_slides.py): 8.3 in wide, 4.95 under a hypothesis line, 5.25 without
# one, 4.15 on the cost slide (a strip above the figure).
BOXES = {"pf_scores": 4.95, "pf_gaps": 5.25, "pf_groups": 4.95, "pf_rules": 4.95, "pf_cost": 4.15, "pf_models": 5.25}


def fitted(draw, t, name):
    """Draw, measure the saved (tight) size, and redraw at the height that gives the slide box's shape, so the picture
    fills the box at full width instead of shrinking to fit its height."""
    aspect, h = 8.3 / BOXES[name], H
    for _ in range(4):
        fig = draw(t, h=h)
        fig.canvas.draw()
        box = fig.get_tightbbox(fig.canvas.get_renderer())
        miss = box.width / aspect - box.height
        if abs(miss) < 0.02:
            break
        plt.close(fig)
        h += miss
    path = save(fig, name + ".png", deck=True)
    plt.close(fig)
    return path


def main():
    path = OUT / "overview_stats.csv"
    import sys
    t = pd.read_csv(path) if "--cached" in sys.argv and path.exists() else compute()
    for name, draw in (("pf_scores", fig_scores), ("pf_gaps", fig_gaps), ("pf_groups", fig_groups),
                       ("pf_rules", fig_rules), ("pf_cost", fig_cost), ("pf_models", fig_models)):
        print(fitted(draw, t, name))
    print(fig_gaps(t, "paper"))


if __name__ == "__main__":
    main()
