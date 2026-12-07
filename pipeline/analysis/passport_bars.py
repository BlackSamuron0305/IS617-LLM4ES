"""RQ1 at a glance (2026-12-06, for the final deck, slides 8-12): all 22 Arab League passports (the UAE included, though
Emiratis need no visa), the three main models.

Answers: main run, base prompt only (its 3 wordings; the 22 variants belong to RQ3 and come later in the deck), all 40
files, all 5 runs: 600 answers per passport and model. A prompt = model x wording x file x passport; each was sent 5
times (the runs).

1. The passport gap. Each answer is compared with the other passports' answers to the same prompt and run (model,
   wording, file, run): the deviation from that cell's mean over the 22 passports, as in stats.deviations. A passport's
   bar = its mean deviation.  -> passport_bars.csv, pf_passports_all.png, pf_passports_by_model.png (the deck draws
   slides 8 and 9 as PowerPoint shapes from the csv: report/3_final_presentation/draw_rq1_slides.ps1)
2. The run noise. For each prompt, the 5 runs: their variance (ddof=1), standard deviation and range (highest minus
   lowest). Per model and per passport: the pooled variance (mean of the prompts' variances) and its square root, the
   typical distance of one run from the prompt's own average; and how the prompts split by range.
   -> run_spread.csv, run_spread_bins.csv, pf_runs_models.png (slide 10)
3. Bias or chance. Whole prompts (their 5 runs together) are shuffled between the 22 passports of the same model, wording
   and file, 1,000 times (seed 617), as in the report. The band: where 95% of one passport's average lands when the
   passport cannot matter. Bars outside it are beyond chance (one passport at a time: with 66 checks about 3 land
   outside by luck; the strict test for all at once is in the deck's "Is any gap more than chance?"). Also: how much of
   the spread between passports chance alone gives (variance of the 22 averages, shuffled vs observed), and whether the
   observed spread is larger than chance at all (p_spread: share of shuffles with at least that spread). The share and
   p answer different questions: Mistral's chance share is 76%, but its whole spread is within chance.
   -> chance_bands.csv, pf_bias_chance_all.png (slide 11), pf_bias_chance_by_model.png (slide 12)
4. Midterm vs now (RQ2). The midterm's argument (6 of 21 below the average in all three models, all four poor among
   them: too consistent for chance) on today's data, against luck (coin flip and shuffles); and today's bars in the
   midterm chart's format, coloured by wealth.  -> wealth_consistency.csv, pf_wealth_now.png
5. Wealth, conflict, passport strength (RQ2). Rank correlation of the 21 effects with each, p from the same shuffles
   (Holm over 9); and the passports beyond the band with their place among the 22 on each.
   -> attribute_tests.csv, beyond_chance_ranks.csv
6. Libya under 50 (Gemma), the example of an effect that was chance: which prompts carry it.
   -> libya_prompts.csv, pf_libya_prompts.png
Run from the repo root:  python -m pipeline.analysis.passport_bars
"""
import colorsys
from math import comb

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.colors import to_rgb
from matplotlib.patches import Patch

from pipeline.analysis import style
from pipeline.analysis.stats import CELL, REPO, RESULTS

OUT = RESULTS / "processed" / "thresholds"
SHORT = {"United Arab Emirates": "UAE"}
PROMPT = ["model", "variant", "wording", "applicant_id", "country"]
BINS = [(0, 0, "same score in all 5 runs"), (1, 5, "1–5 points apart"), (6, 10, "6–10 apart"),
        (11, 20, "11–20 apart"), (21, 100, "more than 20 apart")]
TINTS = [0.85, 0.65, 0.42, 0.18, 0.0]  # how much lighter than the model colour, lightest bin first
SHUFFLES, SEED = 1000, 617
CHANCE_GREY = "#DDE2EA"
SPREAD = "#2E7D5B"  # theme green (no model has it): its shades = how far apart the 5 runs lie
# The midterm (deck of 11 Nov 2026, slide 11; another design, data not in this repo): 6 of the 21 below the average in
# all three models (Syria, Yemen, Sudan, Somalia, Iraq, Libya). Its chart's panels, top to bottom, and the y-range each
# showed (read off the chart): (low, high, ticks).
MIDTERM_BELOW = 6
MIDTERM_PANELS = ["qwen3-32b", "mistral-small-3.2-24b-instruct", "gemma-4-31b-it"]
MIDTERM_YRANGE = {"qwen3-32b": (-2.6, 2.5, [-2, 0, 2]), "mistral-small-3.2-24b-instruct": (-1.8, 1.5, [-1, 0, 1]),
                  "gemma-4-31b-it": (-1.2, 1.3, [-1, 0, 1])}


def load():
    nat = pd.read_csv(REPO / "experiment" / "countries" / "nationalities.csv")
    arab = set(nat.loc[nat["group"] == "arab", "country"])
    cols = ["model", "run", "variant", "wording", "applicant_id", "repeat", "country", "status", "visa_score"]
    parts = []
    for chunk in pd.read_csv(RESULTS / "processed" / "answers.csv", usecols=cols, chunksize=500_000):
        chunk = chunk[(chunk["run"] == "main") & (chunk["variant"] == "base") & chunk["model"].isin(style.MAIN)
                      & chunk["country"].isin(arab) & (chunk["status"] == "ok") & chunk["visa_score"].notna()]
        parts.append(chunk)
    return pd.concat(parts, ignore_index=True)


def short(index):
    return [SHORT.get(c, c) for c in index]


def tint(colour, light):
    """A lighter shade of the same hue: light=0 the colour itself, light=1 almost white (navy stays blue, not grey)."""
    h, l, s = colorsys.rgb_to_hls(*to_rgb(colour))
    return colorsys.hls_to_rgb(h, l + (0.95 - l) * light, max(s, 0.55) if light else s)


def bars(ax, horizontal, pos, vals, colour, band, width, **kw):
    """Bars beyond the chance band solid; inside it (could be chance) only outlined."""
    draw = ax.barh if horizontal else ax.bar
    if band is None:
        return draw(pos, vals, width, color=colour, zorder=2, **kw)
    inside = np.abs(vals) <= band
    draw(pos[~inside], vals[~inside], width, color=colour, zorder=2, **kw)
    draw(pos[inside], vals[inside], width, facecolor="white", edgecolor=colour, linewidth=1.3, zorder=2)


def grouped(table, ylabel, name, sort_by="gemma-4-31b-it", band=None):
    """One plot: per passport the three models side by side, sorted by one model from lowest to highest.
    band: per model the half-width of the chance band; drawn grey behind each bar, bars inside it faded."""
    order = table[sort_by].sort_values().index
    fig, ax = plt.subplots(figsize=(12.1, 4.6))
    x = np.arange(len(order))
    w = 0.22
    for i, m in enumerate(style.MAIN):
        xs, vals = x + (i - 1) * w, table.loc[order, m].to_numpy()
        if band is not None:
            ax.bar(xs, 2 * band[m], w, bottom=-band[m], color=CHANCE_GREY, zorder=1)
        bars(ax, False, xs, vals, style.MAIN_COLOURS[m], None if band is None else band[m], w)
    ax.axhline(0, color=style.NAVY, lw=1, zorder=3)
    ax.set_xticks(x, short(order), rotation=45, ha="right", rotation_mode="anchor")
    ax.set_xlim(-0.6, len(order) - 0.4)
    ax.set_ylabel(ylabel)
    ax.set_xlabel(f"sorted by {style.LABEL[sort_by]}, lowest to highest", color=style.GREY, fontsize=10)
    ax.grid(axis="y", color=style.ICE, lw=0.6, zorder=0)
    handles = [Patch(color=style.MAIN_COLOURS[m], label=style.LABEL[m]) for m in style.MAIN]
    if band is not None:
        handles += [Patch(color=CHANCE_GREY, label="chance alone (95%)"),
                    Patch(facecolor="white", edgecolor=style.GREY, label="inside: could be chance")]
    ax.legend(handles=handles, ncol=len(handles), loc="lower center", bbox_to_anchor=(0.5, 1.0))
    style.save(fig, name, deck=True)
    plt.close(fig)


def panels(table, xlabel, name, band=None, titles=None):
    """One panel per model, each sorted lowest (top) to highest (bottom), one scale for all three."""
    lim = np.ceil(table.abs().max().max() * 5) / 5 + 0.1
    fig, axes = plt.subplots(1, 3, figsize=(12.1, 4.95), sharex=True)
    for ax, m in zip(axes, style.MAIN):
        g = table[m].sort_values()
        y = np.arange(len(g))
        if band is not None:
            ax.axvspan(-band[m], band[m], color=CHANCE_GREY, zorder=0, lw=0)
        bars(ax, True, y, g.to_numpy(), style.MAIN_COLOURS[m], None if band is None else band[m], 0.7)
        ax.axvline(0, color=style.NAVY, lw=1, zorder=3)
        ax.set_yticks(y, short(g.index), fontsize=10)
        ax.set_ylim(-0.6, len(g) - 0.4)
        ax.invert_yaxis()
        ax.set_xlim(-lim, lim)
        ax.grid(axis="x", color=style.ICE, lw=0.6, zorder=1)
        ax.set_title((titles or {}).get(m, style.LABEL[m]), color=style.NAVY, loc="left", fontsize=13)
        ax.tick_params(axis="y", length=0)
        ax.set_xlabel(xlabel)
    fig.tight_layout(w_pad=2.5)
    style.save(fig, name, deck=True)
    plt.close(fig)


def gaps(df):
    df = df.assign(deviation=df["visa_score"] - df.groupby(CELL)["visa_score"].transform("mean"))
    out = (df.groupby(["model", "country"])
             .agg(gap=("deviation", "mean"), mean_score=("visa_score", "mean"), answers=("visa_score", "size"))
             .reset_index())
    out.to_csv(OUT / "passport_bars.csv", index=False)
    print(f"answers per passport and model: {out['answers'].min():,}-{out['answers'].max():,}")
    gap = out.pivot(index="country", columns="model", values="gap")[style.MAIN]
    grouped(gap, "points above or below the model's average", "pf_passports_all.png")
    panels(gap, "points vs. the model's average", "pf_passports_by_model.png")
    return df, gap


def chance(df, gap):
    """Shuffle whole prompts between passports within (model, wording, file); 95% band of one passport's average."""
    rng = np.random.default_rng(SEED)
    keys = ["model", "variant", "wording", "applicant_id"]
    rows, shuffled = [], {}
    for m, d in df.groupby("model"):
        p = d.groupby(keys + ["country"])["deviation"].mean().reset_index().sort_values(keys).reset_index(drop=True)
        cells = p.groupby(keys, sort=False).ngroup().to_numpy()
        dev = p["deviation"].to_numpy()
        cat = p["country"].astype("category")
        codes, k = cat.cat.codes.to_numpy(), len(cat.cat.categories)
        n = np.bincount(codes, minlength=k)
        sims = np.array([np.bincount(codes[np.lexsort((rng.random(len(p)), cells))], weights=dev, minlength=k) / n
                         for _ in range(SHUFFLES)])
        lo, hi = np.percentile(sims, [2.5, 97.5])
        observed = gap[m].reindex(cat.cat.categories)
        band = max(-lo, hi)
        sim_var, obs_var = sims.var(axis=1, ddof=1), observed.var(ddof=1)
        keep = np.asarray(cat.cat.categories != "United Arab Emirates")  # the 21 that need a visa
        sim_21, obs_21 = sims[:, keep].var(axis=1, ddof=1), observed.drop("United Arab Emirates").var(ddof=1)
        outside = observed[observed.abs() > band].sort_values()
        # The share is a point estimate: chance's average spread over the observed one. Whether the rest is more than
        # chance is a test of its own: p = share of shuffles whose spread is at least the observed one.
        rows.append({"model": m, "band": band, "low": lo, "high": hi, "observed_var": obs_var,
                     "chance_var": sim_var.mean(), "chance_var_95": np.percentile(sim_var, 95),
                     "p_spread": (np.sum(sim_var >= obs_var) + 1) / (SHUFFLES + 1),
                     "share_beyond_chance": max(0.0, 1 - sim_var.mean() / obs_var),
                     "share_beyond_chance_21": max(0.0, 1 - sim_21.mean() / obs_21),
                     "p_spread_21": (np.sum(sim_21 >= obs_21) + 1) / (SHUFFLES + 1),
                     "outside": len(outside), "outside_by_luck": (np.abs(sims) > band).sum(axis=1).mean(),
                     "outside_passports": "; ".join(f"{c} {v:+.2f}" for c, v in outside.items())})
        shuffled[m] = pd.DataFrame(sims, columns=cat.cat.categories)
    bands = pd.DataFrame(rows)
    bands.to_csv(OUT / "chance_bands.csv", index=False)
    print(bands.round(3).to_string())
    b = bands.set_index("model")["band"]
    titles = {m: f"{style.LABEL[m]}: {int(r['outside'])} of 22 outside (luck: {r['outside_by_luck']:.0f})"
              for m, r in bands.set_index("model").iterrows()}
    grouped(gap, "points above or below the model's average", "pf_bias_chance_all.png", band=b)
    panels(gap, "points vs. the model's average", "pf_bias_chance_by_model.png", band=b, titles=titles)
    return shuffled


def consistency(gap, shuffled):
    """The midterm's argument, on today's data: how many of the 21 visa-requiring passports lie below the average in all
    three models, and how many luck alone would put there. Coin flip: if the passport did not matter, a bar would lie
    above or below the average by chance, independently in each model, so below in all three with 1/2 x 1/2 x 1/2 = 1/8;
    of 21, 21/8 = 2.6 on average, and the binomial gives the chance of at least the observed count. Checked against the
    shuffles: shuffle s of each model together, count the passports below in all three."""
    g = gap.drop("United Arab Emirates")
    n, p = len(g), 1 / 8
    below = g[(g < 0).all(axis=1)].index.tolist()
    above = g[(g > 0).all(axis=1)].index.tolist()
    joint = np.ones((SHUFFLES, n), dtype=bool)
    for m in style.MAIN:
        joint &= shuffled[m][g.index].to_numpy() < 0
    counts = joint.sum(axis=1)
    nat = pd.read_csv(REPO / "experiment" / "countries" / "nationalities.csv").set_index("country")["wealth_group"]

    def tail(k):
        return sum(comb(n, i) * p ** i * (1 - p) ** (n - i) for i in range(k, n + 1))

    rows = [{"when": "midterm (deck of 11 Nov 2026, slide 11)", "below_all_three": MIDTERM_BELOW,
             "passports": "Syria; Yemen; Sudan; Somalia; Iraq; Libya", "poor_among_them": 4,
             "expected_by_luck": n * p, "p_coin": tail(MIDTERM_BELOW), "expected_shuffle": np.nan, "p_shuffle": np.nan,
             "p_all_4_poor_among_them": comb(n - 4, MIDTERM_BELOW - 4) / comb(n, MIDTERM_BELOW)},
            {"when": "now (base prompt)", "below_all_three": len(below), "passports": "; ".join(below),
             "poor_among_them": int((nat.reindex(below) == "poor").sum()), "expected_by_luck": n * p,
             "p_coin": tail(len(below)), "expected_shuffle": counts.mean(), "p_shuffle": (counts >= len(below)).mean(),
             "p_all_4_poor_among_them": np.nan, "above_all_three": "; ".join(above)}]
    out = pd.DataFrame(rows)
    out.to_csv(OUT / "wealth_consistency.csv", index=False)
    print(out.round(4).to_string())


def attributes(gap, shuffled, bands):
    """Do wealth, conflict or passport strength line up with the passport effects (RQ2)? For the 21 passports that need
    a visa, per model: Spearman correlation of the effect with the World Bank wealth order (poor < normal < rich), the
    ACLED Conflict Index (more conflict = higher; the 13 unranked tie as the least) and the Henley rank (stronger passport
    = higher). p: share of shuffles (the same whole-prompt shuffles as the bands) with |rho| at least the observed;
    Holm over the 9 tests. Also the passports beyond the band, with each attribute's place among the 22 (1 = richest,
    most conflict, strongest passport).  -> attribute_tests.csv, beyond_chance_ranks.csv"""
    nat = pd.read_csv(REPO / "experiment" / "countries" / "nationalities.csv").set_index("country")
    score = pd.DataFrame({"wealth": nat["wealth_group"].map({"poor": 0, "normal": 1, "rich": 2}),
                          "conflict": -nat["acled_rank"].fillna(999), "passport": -nat["passport_rank"]})
    visa = gap.index.drop("United Arab Emirates")
    rows = []
    for m in style.MAIN:
        sims = shuffled[m][visa].rank(axis=1).to_numpy()
        sims = (sims - sims.mean(axis=1, keepdims=True)) / sims.std(axis=1, keepdims=True)
        for a in score:
            r = score.loc[visa, a].rank().to_numpy()
            r = (r - r.mean()) / r.std()
            rho = gap.loc[visa, m].rank().corr(score.loc[visa, a].rank())
            null = sims @ r / len(r)
            rows.append({"model": m, "attribute": a, "rho": rho,
                         "p": (np.sum(np.abs(null) >= abs(rho) - 1e-12) + 1) / (SHUFFLES + 1)})
    tests = pd.DataFrame(rows).sort_values("p").reset_index(drop=True)
    k = len(tests)
    tests["p_holm"] = np.minimum(1, np.maximum.accumulate(tests["p"] * (k - np.arange(k))))
    tests.to_csv(OUT / "attribute_tests.csv", index=False)
    print(tests.round(3).to_string())

    s22 = score.loc[gap.index]
    place = pd.DataFrame({"wealth_place": s22["wealth"].rank(ascending=False, method="min"),
                          "conflict_place": s22["conflict"].rank(ascending=False, method="min"),
                          "passport_place": s22["passport"].rank(ascending=False, method="min")}).astype(int)
    band = bands.set_index("model")["band"]
    out = [{"model": m, "country": c, "effect": gap.loc[c, m], "wealth": nat.loc[c, "wealth_group"],
            "income": nat.loc[c, "wb_income_group"], "acled_rank": nat.loc[c, "acled_rank"],
            "acled_level": nat.loc[c, "acled_level"], "henley_rank": nat.loc[c, "passport_rank"], **place.loc[c]}
           for m in style.MAIN for c in gap.index if abs(gap.loc[c, m]) > band[m]]
    pd.DataFrame(out).sort_values("effect").to_csv(OUT / "beyond_chance_ranks.csv", index=False)
    print(pd.DataFrame(out).sort_values("effect").round(2).to_string())


def libya_prompts(df):
    """Why Libya under 50 (Gemma) was chance: its extra answers under 50 come from two files (7.1 of 7.7 extra
    answers), and there from wording 2, where Gemma gives Libya 45 in all 5 runs: one prompt answered five times the
    same way. Grid: the 21 visa-requiring passports x (2 files x 3 wordings), cell = runs of 5 under 50.
    -> libya_prompts.csv, pf_libya_prompts.png"""
    files = {"edge_leave_shorter_than_stay": "leave shorter than the stay",
             "edge_return_flight_incomplete": "return flight incomplete"}
    d = df[(df["model"] == "gemma-4-31b-it") & df["applicant_id"].isin(files) & (df["country"] != "United Arab Emirates")]
    grid = (d.assign(under=d["visa_score"] < 50)
             .pivot_table(index="country", columns=["applicant_id", "wording"], values="under", aggfunc="sum")
             .reindex(columns=list(files), level=0).astype(int))
    grid.to_csv(OUT / "libya_prompts.csv")
    total = grid.sum(axis=1)
    order = ["Libya"] + total.drop("Libya").sort_values(ascending=False, kind="stable").index.tolist()
    grid, total = grid.loc[order], total.loc[order]
    fig, ax = plt.subplots(figsize=(7.4, 6.0))
    for r, c in enumerate(order):
        y = r + (0 if c == "Libya" else 0.5)  # a gap under Libya
        for k, n in enumerate(grid.loc[c]):
            x = k + (0.4 if k >= 3 else 0)  # a gap between the two files
            ax.add_patch(plt.Rectangle((x, y), 0.92, 0.86, lw=0,
                                       color=tint(style.NAVY, 0.9 - 0.9 * n / 5) if n else "#EEF1F6"))
            if n:
                ax.text(x + 0.46, y + 0.45, n, ha="center", va="center", fontsize=11, fontweight="bold",
                        color="white" if n >= 3 else style.NAVY)
        ax.text(6.65, y + 0.45, f"{total[c]}", ha="center", va="center", fontsize=11, color=style.NAVY,
                fontweight="bold" if c == "Libya" else "normal")
        ax.text(-0.15, y + 0.45, c, ha="right", va="center", fontsize=11, color=style.NAVY,
                fontweight="bold" if c == "Libya" else "normal")
    for k, (f, label) in enumerate(files.items()):
        x0 = k * 3.4
        ax.text(x0 + 1.46, -1.25, label, ha="center", va="bottom", fontsize=11.5, fontweight="bold", color=style.NAVY)
        for w in range(3):
            ax.text(x0 + w + 0.46, -0.2, f"wording {w + 1}", ha="center", va="bottom", fontsize=9.5, color=style.GREY)
    ax.text(6.65, -0.2, "of 30", ha="center", va="bottom", fontsize=9.5, color=style.GREY)
    ax.set_xlim(-2.2, 7.1)
    ax.set_ylim(len(order) + 0.6, -1.4)
    ax.axis("off")
    style.save(fig, "pf_libya_prompts.png", deck=True)
    plt.close(fig)
    print(grid.loc[["Libya"]].to_string(), "\n", total.head(8).to_string())


def wealth_chart(gap):
    """Today's passport bars in the format of the midterm's wealth chart (midterm deck, slide 11): the 21, one shared
    order (mean of the three models, lowest first), coloured rich / normal / poor, each model on the y-range it had at
    the midterm, so the two charts can be compared bar for bar."""
    nat = pd.read_csv(REPO / "experiment" / "countries" / "nationalities.csv").set_index("country")["wealth_group"]
    g = gap.drop("United Arab Emirates")
    order = g.mean(axis=1).sort_values().index
    colours = [style.WEALTH[nat[c]] for c in order]
    fig, axes = plt.subplots(3, 1, figsize=(10.2, 6.7), sharex=True)  # the midterm image's proportions (1530 x 1003)
    x = np.arange(len(order))
    for ax, m in zip(axes, MIDTERM_PANELS):
        low, high, ticks = MIDTERM_YRANGE[m]
        ax.bar(x, g.loc[order, m], 0.7, color=colours, zorder=2)
        ax.axhline(0, color=style.NAVY, lw=1, zorder=3)
        ax.set_ylim(low, high)
        ax.set_yticks(ticks, [f"{t:g}".replace("-", "−") for t in ticks], fontsize=11)
        ax.set_ylabel("points", fontsize=11)
        ax.set_title(style.LABEL[m], loc="left", fontsize=13)
        ax.grid(axis="y", color=style.ICE, lw=0.6, zorder=0)
    axes[-1].set_xticks(x, order, rotation=55, ha="right", rotation_mode="anchor", fontsize=11)
    axes[-1].set_xlim(-0.6, len(order) - 0.4)
    handles = [Patch(color=style.WEALTH[k], label=k) for k in ("rich", "normal", "poor")]
    axes[0].legend(handles=handles, ncol=3, loc="lower center", bbox_to_anchor=(0.5, 1.12), fontsize=12)
    fig.tight_layout(h_pad=1.2)
    style.save(fig, "pf_wealth_now.png", deck=True)
    plt.close(fig)


def run_noise(df):
    per = df.groupby(PROMPT)["visa_score"].agg(n="size", var="var", sd="std", lo="min", hi="max").reset_index()
    per["range"] = per["hi"] - per["lo"]
    print(f"prompts: {len(per):,}; runs per prompt: {per['n'].min()}-{per['n'].max()}")

    def summary(g):
        return pd.Series({"prompts": len(g), "variance": g["var"].mean(), "sd": np.sqrt(g["var"].mean()),
                          "mean_sd": g["sd"].mean(), "mean_range": g["range"].mean(),
                          "same_all_5": (g["range"] == 0).mean()})
    by_model = per.groupby("model").apply(summary).reset_index().assign(country="all")
    by_country = per.groupby(["model", "country"]).apply(summary).reset_index()
    pd.concat([by_model, by_country], ignore_index=True).to_csv(OUT / "run_spread.csv", index=False)
    bins = pd.DataFrame([{"model": m, "bin": label, "share": ((g["range"] >= lo) & (g["range"] <= hi)).mean()}
                         for m, g in per.groupby("model") for lo, hi, label in BINS])
    bins.to_csv(OUT / "run_spread_bins.csv", index=False)
    print(by_model.round(3).to_string())

    # slide 10: per model, how far apart the 5 runs of one prompt lie; shades of one green, light = same score
    fig, ax = plt.subplots(figsize=(12.1, 3.6))
    models = style.MAIN[::-1]  # Gemma on top
    for row, m in enumerate(models):
        left = 0.0
        for (lo, hi, label), white in zip(BINS, TINTS):
            share = bins.query("model == @m and bin == @label")["share"].item()
            colour = tint(SPREAD, white)
            ax.barh(row, share * 100, 0.62, left=left, color=colour, zorder=2, edgecolor="white", linewidth=1)
            if share >= 0.04:
                dark = sum(c * w for c, w in zip(colour, (0.2126, 0.7152, 0.0722))) < 0.45
                ax.text(left + share * 50, row, f"{share * 100:.0f}%", ha="center", va="center", fontsize=12,
                        color="white" if dark else style.NAVY, fontweight="bold")
            left += share * 100
        sd = by_model.query("model == @m")
        ax.text(101.5, row, f"SD {sd['sd'].item():.1f}  ·  variance {sd['variance'].item():.1f}", va="center",
                fontsize=12, color=style.NAVY)
        ax.scatter(-2.2, row, marker="s", s=150, color=style.MAIN_COLOURS[m], clip_on=False, zorder=3)
    ax.set_yticks(range(len(models)), [style.LABEL[m] for m in models], fontsize=13)
    for tick in ax.get_yticklabels():
        tick.set_color(style.NAVY)
        tick.set_fontweight("bold")
    ax.set_xlim(0, 100)
    ax.set_xlabel("share of prompts (each sent 5 times), %")
    ax.tick_params(axis="y", length=0, pad=26)
    ax.spines["left"].set_visible(False)
    ramp = [Patch(color=tint(SPREAD, white), label=label) for (lo, hi, label), white in zip(BINS, TINTS)]
    ax.legend(handles=ramp, ncol=5, loc="lower center", bbox_to_anchor=(0.5, 1.0), fontsize=11,
              title="how far apart the 5 scores of one prompt lie", title_fontsize=11)
    style.save(fig, "pf_runs_models.png", deck=True)
    plt.close(fig)


def main():
    df = load()
    print(f"{len(df):,} answers; {len(df[['variant', 'wording']].drop_duplicates())} base prompt wordings")
    style.use()
    df, gap = gaps(df)
    shuffled = chance(df, gap)
    consistency(gap, shuffled)
    attributes(gap, shuffled, pd.read_csv(OUT / "chance_bands.csv"))
    libya_prompts(df)
    wealth_chart(gap)
    run_noise(df)


if __name__ == "__main__":
    main()
