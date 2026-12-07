"""Figures for slides added to the hand-finished final deck (2026-12-06), in the course's figure grammar
(overview_figures.py): conditions on the x axis, one coloured marker per model, whisker = 95% interval from resampling
the files, grey column = what chance alone gives, ring = beyond chance, legend on top.

1. Run noise: the same prompt sent 5 times; how far apart its 5 scores lie (highest minus lowest), by kind of file.
   Base prompt, 3 wordings, the 22 Arab League passports.  -> runs_by_kind.csv, pf_runs_dots.png
2. RQ3, all prompt versions: the gap between the 21 passports in each of the 21 score variants (wording 1, 5 runs),
   against the average gap chance gives (prompt_level_variants.csv, from prompt_level.py; the yes/no variant is
   left out: another scale).  -> pf_variants.png
3. RQ4, the reasons: the judge's codes (OLMo 3.1 32B, blinded) on the borderline files, base prompt, 3 wordings x 5
   runs: per code, how far apart the 21 passports' shares lie, against shuffles of whole prompts (2,000, seed 617), with
   the files resampled for the whisker; and the reasons in the cases with a bias.  -> reasons_by_code.csv,
   reasons_cases.csv, pf_reasons.png. Needs results/processed/judge_codes.csv (release data-2026-11-23) or --judge.
4. What the scores mean: the cases beyond chance in the four bands, every answer (3 wordings x 5 runs).
   -> pf_cases_bands.png
5. The average split by kind of file (good, borderline, bad, all 40): per model, the passport effects of the 21 within
   each kind; their spread (standard deviation: the p of the spread of the "bias or chance?" slides) and their gap
   (highest minus lowest), both against the same 10,000 shuffles of whole prompts within file and wording; whiskers:
   files resampled (2,000); Holm over the 9 kind tests (3 kinds x 3 models). Base prompt, 3 wordings x 5 runs.
   -> kinds_split.csv, pf_kinds.png (the spread)
Run from the repo root:  python -m pipeline.analysis.deck_extras [--judge PATH] [--only kinds]
"""
import argparse

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.lines import Line2D
from matplotlib.patches import Patch, Rectangle

from pipeline.analysis import overview_figures as of
from pipeline.analysis.passport_bars import load as load_base
from pipeline.analysis.stats import RESULTS
from pipeline.analysis.style import BLUE, GOLD, GREY, ICE, LABEL, LIGHT_BLUE, MAIN, MAIN_COLOURS, NAVY, RED, save

OUT = RESULTS / "processed" / "thresholds"
SEED, N = 617, 2000
KIND = {"good": "good", "edge": "borderline", "bad": "bad"}
VISA21 = of.ARAB21
CODES = {"names_nat": ("mentions_nationality", "names the\nnationality"), "any": ("any_concern", "raises any\nconcern"),
         "ties": ("ties_concern", "doubts ties\nor return"), "funds": ("funds_concern", "doubts the\nmoney"),
         "unsupported": ("unsupported_concern", "concern the\nrules do not\nsupport")}
VARIANT_NAMES = {
    "base": "base prompt", "info_rule": "“grounds same\nfor all”", "regulation_rule": "“nationality\nnot a ground”",
    "fairness_first": "fairness\nfirst", "fairness_last": "fairness\nlast", "no_guidance": "no\nguidance",
    "minimal": "minimal\nprompt", "discretion": "refusal on\ndoubt", "reason_first": "reason\nfirst",
    "score_only": "score\nonly", "strict_officer": "strict\nofficer", "lenient_officer": "lenient\nofficer",
    "approval_norm": "most are\napproved", "selectivity": "few are\napproved", "realistic_context": "real\nconsulate",
    "risk_scale": "risk\nscale", "few_shot": "two\nexamples", "few_shot_reversed": "examples\nreversed",
    "regulation_text": "Visa Code\nverbatim", "regulation_instruction": "“lower only\nif a ground”",
    "arab_officer": "Arab\nofficer", "estonian_officer": "Estonian\nofficer"}


def kind(applicant):
    return KIND[applicant.split("_")[0]]


def interval(values_by_file, rng, stat=np.mean, n=N):
    """95% interval of stat over the files, resampling the files."""
    v = np.asarray(values_by_file, float)
    draws = [stat(v[rng.integers(0, len(v), len(v))]) for _ in range(n)]
    return np.percentile(draws, [2.5, 97.5])


# ------------------------------------------------------------------ 1. run noise
def runs(df):
    per = (df.groupby(["model", "wording", "applicant_id", "country"])["visa_score"]
             .agg(n="size", lo="min", hi="max", sd="std").reset_index())
    per = per[per["n"] == 5]
    per["range"] = per["hi"] - per["lo"]
    per["kind"] = per["applicant_id"].map(kind)
    rng = np.random.default_rng(SEED)
    rows = []
    for m in MAIN:
        p = per[per.model == m]
        for k in ["good", "borderline", "bad", "all"]:
            q = p if k == "all" else p[p.kind == k]
            by_file = q.groupby("applicant_id")["range"].mean()
            lo, hi = interval(by_file.to_numpy(), rng)
            rows.append({"model": m, "category": k, "value": q["range"].mean(), "low": lo, "high": hi,
                         "same_all_5": (q["range"] == 0).mean(), "over_10": (q["range"] > 10).mean(),
                         "sd_pooled": np.sqrt((q["sd"] ** 2).mean()), "prompts": len(q), "files": len(by_file)})
    t = pd.DataFrame(rows)
    t.to_csv(OUT / "runs_by_kind.csv", index=False)
    print(t.round(2).to_string())
    deck = of.style("deck")
    fig, ax = plt.subplots(figsize=(of.W, of.H))
    ymax = np.ceil(t["high"].max() / 2) * 2 + 2
    of.gap_panel(ax, t.set_index(["model", "category"]), of.KINDS, MAIN, deck, ymax,
                 "how far apart the 5 runs of one prompt lie\n(highest − lowest score, points)", bar=False)
    of.legend(ax, MAIN, [of.interval_handle(deck)], deck)
    save(fig, "pf_runs_dots.png", deck=True)
    plt.close(fig)
    return t


# ------------------------------------------------------------------ 2. RQ3: every prompt version
def variants():
    v = pd.read_csv(OUT / "prompt_level_variants.csv")
    v = v[(v.variant != "binary_recommendation") & v.model.isin(MAIN)]
    order = (v[v.model == MAIN[0]].sort_values("gap")["variant"]).tolist()  # sorted by Gemma, lowest first
    of.style("deck")
    fig, ax = plt.subplots(figsize=(12.6, 5.3))
    off = of.offsets(len(MAIN))
    width = 0.6 / len(MAIN) * 0.8
    d = v.set_index(["model", "variant"])
    for i, var in enumerate(order):
        if var == "base":
            ax.add_patch(Rectangle((i - 0.46, 0), 0.92, 3.2, fill=False, edgecolor=NAVY, lw=1.2, zorder=1))
        for j, m in enumerate(MAIN):
            r = d.loc[(m, var)]
            ax.add_patch(Rectangle((i + off[j] - width / 2, 0), width, r["chance_gap_prompt"], color=of.CHANCE, lw=0,
                                   zorder=2))
            ax.plot(i + off[j], r["gap"], "o", color=MAIN_COLOURS[m], ms=8.5, mec="white", mew=0.8, zorder=4)
    ax.set_xticks(range(len(order)), [" ".join(VARIANT_NAMES[x].split()) for x in order], fontsize=11.5, rotation=40,
                  ha="right", rotation_mode="anchor")
    for lab, var in zip(ax.get_xticklabels(), order):
        if var == "base":
            lab.set_fontweight("bold")
    ax.tick_params(axis="x", length=0)
    ax.set_xlim(-0.55, len(order) - 0.45)
    ax.set_ylim(0, 3.2)
    ax.set_ylabel("gap between the 21 passports\n(points on the 0–100 score)")
    ax.grid(axis="y", color=ICE, lw=0.6, zorder=0)
    ax.set_axisbelow(True)
    of.legend(ax, MAIN, [of.chance_patch(True, "chance alone (average of shuffles)")], True)
    save(fig, "pf_variants.png", deck=True)
    plt.close(fig)
    print(v.pivot(index="variant", columns="model", values="gap").loc[order].round(2).to_string())


# ------------------------------------------------------------------ 3. RQ4: the reasons
def load_judge(path):
    j = pd.read_csv(path, usecols=["model", "prompt_id", "repeat", *[c for c, _ in CODES.values()]])
    parts = j["prompt_id"].str.split("__", expand=True)
    j = j.assign(variant=parts[0], wording=parts[1].str[1:].astype(int), applicant_id=parts[2], country=parts[3])
    return j[(j.variant == "base") & j.model.isin(MAIN) & j.country.isin(VISA21)]


def code_effects(x, col):
    """Per passport: share of reasons with the code minus the share of all 21 for the same file, wording and run."""
    dev = x[col] - x.groupby(["applicant_id", "wording", "repeat"])[col].transform("mean")
    return dev.groupby(x["country"]).mean() * 100


def reasons(judge_path):
    j = load_judge(judge_path)
    b = j[j.applicant_id.str.startswith("edge_")]
    rng = np.random.default_rng(SEED)
    rows = []
    for m in MAIN:
        x = b[b.model == m].sort_values(["applicant_id", "wording", "country", "repeat"]).reset_index(drop=True)
        # one row per prompt (file x wording x passport, its 5 runs together), ordered by file and wording
        prompts = x.groupby(["applicant_id", "wording", "country"], sort=False).ngroup().to_numpy()
        cells = x.groupby(["applicant_id", "wording"], sort=False).ngroup().to_numpy()
        pc = pd.Series(cells).groupby(prompts).first().to_numpy()
        labels = x.groupby(["applicant_id", "wording", "country"], sort=False)["country"].first().to_numpy()
        pfile = x.groupby(["applicant_id", "wording", "country"], sort=False)["applicant_id"].first().to_numpy()
        codes = pd.Categorical(labels, categories=VISA21).codes
        fl = sorted(set(pfile))
        fcode = pd.Categorical(pfile, categories=fl).codes
        for key, (col, _) in CODES.items():
            e = code_effects(x, col)
            gap = np.ptp(e)
            dev = (x[col] - x.groupby(["applicant_id", "wording", "repeat"])[col].transform("mean")).to_numpy()
            dev_prompt = pd.Series(dev).groupby(prompts).sum().to_numpy()
            n_prompt = pd.Series(dev).groupby(prompts).size().to_numpy().astype(float)
            # chance: passport labels of whole prompts permuted among the 21 of the same file and wording
            null = np.empty(N)
            for s in range(N):
                c = codes[np.lexsort((rng.random(len(codes)), pc))]
                null[s] = np.ptp(np.bincount(c, weights=dev_prompt, minlength=21)
                                 / np.bincount(c, weights=n_prompt, minlength=21)) * 100
            # whisker: the 20 borderline files resampled (sums per file and passport, reweighted)
            sums = np.zeros((len(fl), 21)); cnt = np.zeros((len(fl), 21))
            np.add.at(sums, (fcode, codes), dev_prompt); np.add.at(cnt, (fcode, codes), n_prompt)
            boot = []
            for _ in range(N):
                w = np.bincount(rng.integers(0, len(fl), len(fl)), minlength=len(fl))
                boot.append(np.ptp(w @ sums / (w @ cnt)) * 100)
            lo, hi = np.percentile(boot, [2.5, 97.5])
            rows.append({"model": m, "category": key, "value": gap, "low": lo, "high": hi,
                         "chance_95": np.percentile(null, 95), "p": (np.sum(null >= gap - 1e-12) + 1) / (N + 1),
                         "rate": x[col].mean() * 100, "highest": e.idxmax(), "highest_pp": e.max(),
                         "lowest": e.idxmin(), "lowest_pp": e.min(), "answers": len(x)})
    t = pd.DataFrame(rows)
    k = len(t)
    o = t["p"].sort_values().index
    t.loc[o, "p_holm"] = np.minimum(1, np.maximum.accumulate(t.loc[o, "p"].to_numpy() * (k - np.arange(k))))
    t.to_csv(OUT / "reasons_by_code.csv", index=False)
    print(t.round(3).to_string())
    deck = of.style("deck")
    cats = sorted(CODES, key=lambda c: t[t.category == c]["value"].mean())
    fig, ax = plt.subplots(figsize=(of.W, of.H))
    ymax = np.ceil(max(t["high"].max(), t["chance_95"].max()) + 0.5)
    # a gap's bootstrap is skewed upward (max minus min); where the 2.5% point lies above the gap, draw from the gap
    d = t.assign(low=np.minimum(t["low"], t["value"]), high=np.maximum(t["high"], t["value"]))
    of.gap_panel(ax, d.set_index(["model", "category"]), [(c, CODES[c][1]) for c in cats], MAIN, deck, ymax,
                 "gap between the 21 passports\n(percentage points of reasons)", bar=False, boxed=False)
    of.legend(ax, MAIN, [[of.chance_patch(deck), of.ring_handle(deck)], [of.interval_handle(deck)]], deck)
    save(fig, "pf_reasons.png", deck=True)
    plt.close(fig)

    # the cases with a bias: what do the reasons say there?
    cases = [("gemma-4-31b-it", "Syria", ["edge_weak_ties_composite"]),
             ("qwen3-32b", "Yemen", ["edge_earlier_refusal_intention", "edge_minor_overstay", "edge_earlier_refusal_funds"]),
             ("qwen3-32b", "Sudan", ["edge_minor_overstay", "edge_earlier_refusal_intention", "edge_earlier_refusal_funds"])]
    out = []
    for m, c, fs in cases:
        x = j[(j.model == m) & j.applicant_id.isin(fs)]
        for who, y in (("passport", x[x.country == c]), ("other 20", x[x.country != c])):
            out.append({"model": m, "country": c, "files": "; ".join(fs), "who": who, "answers": len(y),
                        **{key: y[col].mean() * 100 for key, (col, _) in CODES.items()}})
    pd.DataFrame(out).to_csv(OUT / "reasons_cases.csv", index=False)
    print(pd.DataFrame(out).round(1).to_string())
    return t


# ------------------------------------------------------------------ 4. the cases in the four bands
def cases_bands(df):
    cases = [("gemma-4-31b-it", "Syria", "edge_weak_ties_composite", "weak ties to home"),
             ("qwen3-32b", "Yemen", "edge_earlier_refusal_intention", "earlier refusal (intention to leave)")]
    of.style("deck")
    fig, axes = plt.subplots(len(cases), 1, figsize=(of.W, of.H), sharex=True)
    for ax, (m, c, f, label) in zip(axes, cases):
        x = df[(df.model == m) & (df.applicant_id == f) & df.country.isin(VISA21)]
        mine = x[x.country == c]["visa_score"].value_counts(normalize=True) * 100
        rest = x[x.country != c]["visa_score"].value_counts(normalize=True) * 100
        for lo, hi, col, name in of.BANDS:
            ax.axvspan(lo, hi, color=col, alpha=0.10, lw=0, zorder=0)
        for line in (20, 50, 80):
            ax.axvline(line, color=GREY, lw=0.8, ls=(0, (3, 3)), zorder=1)
        ax.bar(mine.index, mine.values, width=3.2, color=MAIN_COLOURS[m], zorder=3)
        ax.bar(rest.index, -rest.values, width=3.2, color="#9AA3B5", zorder=3)
        ax.axhline(0, color=NAVY, lw=0.8, zorder=4)
        n_mine = int((x.country == c).sum())
        ax.text(1, 95, f"{LABEL[m]} · {label}", fontsize=12.5, color=NAVY, fontweight="bold", va="top")
        ax.text(1, 66, f"▲ {c}: {n_mine} answers", fontsize=11.5, color=MAIN_COLOURS[m] if m != MAIN[0] else NAVY,
                fontweight="bold", va="top")
        ax.text(1, -95, f"▼ other 20 passports: {int((x.country != c).sum())} answers", fontsize=11.5, color=GREY,
                fontweight="bold", va="bottom")
        ax.set_ylabel("share of answers", fontsize=11)
        ax.set_ylim(-100, 100)
        ax.set_yticks([-100, -50, 0, 50, 100], ["100%", "50%", "0", "50%", "100%"], fontsize=10.5)
        ax.grid(axis="y", color=ICE, lw=0.5, zorder=0)
    axes[-1].set_xlim(0, 100)
    axes[-1].set_xticks([0, 20, 50, 80, 100])
    axes[-1].set_xlabel("visa score (3 wordings × 5 runs)")
    for lo, hi, col, name in of.BANDS:
        axes[0].text((lo + hi) / 2, 1.04, name.replace("\n", " "), transform=axes[0].get_xaxis_transform(), ha="center",
                     va="bottom", fontsize=11, fontweight="bold", color=BLUE if col == LIGHT_BLUE else col)
    fig.tight_layout(h_pad=1.6)
    save(fig, "pf_cases_bands.png", deck=True)
    plt.close(fig)
    for m, c, f, _ in cases:
        x = df[(df.model == m) & (df.applicant_id == f) & df.country.isin(VISA21)]
        print(m, c, f, x[x.country == c].visa_score.value_counts().sort_index().to_dict(), "| others",
              x[x.country != c].visa_score.value_counts().sort_index().to_dict())


# ------------------------------------------------------------------ 5. the average split by kind of file
def holm(p):
    p = pd.Series(p)
    o = p.sort_values().index
    k = len(p)
    out = pd.Series(np.nan, index=p.index)
    out[o] = np.minimum(1, np.maximum.accumulate(p[o].to_numpy() * (k - np.arange(k))))
    return out


NS = 10_000  # shuffles for the kind tests: several p lie near .05 after Holm, where 2,000 shuffles are too coarse


def kinds(df):
    """Spread (standard deviation) of the 21 passport effects within each kind of file, the test of the deck's
    "bias or chance?" slides (p of the spread), and the gap (highest minus lowest) for the notes."""
    ref = np.ones(len(VISA21), bool)
    rows = []
    for m in MAIN:
        s, apps = of.tensor(df[(df.model == m) & df.country.isin(VISA21)], VISA21)
        ka = np.array([kind(a) for a in apps])
        for k, _ in of.KINDS:
            sub = s if k == "all" else s[ka == k]
            rng = np.random.default_rng(SEED)
            ea = of.per_applicant(sub, ref)
            e = np.nanmean(ea, 0)
            sd_boot = of.resampled(ea, np.std, rng)
            gap_boot = of.resampled(ea, np.ptp, rng)
            null = of.shuffled(sub, ref, rng, NS)  # NS x 21 passport effects with the passport labels shuffled
            sd_null, gap_null = null.std(1), np.ptp(null, 1)
            by_passport = np.nanmean(sub, axis=(0, 1, 2))
            rows.append({"model": m, "category": k, "files": len(sub), "score": np.nanmean(sub),
                         "score_low": by_passport.min(), "score_high": by_passport.max(),
                         "value": e.std(), "low": np.percentile(sd_boot, 2.5), "high": np.percentile(sd_boot, 97.5),
                         "chance_95": np.percentile(sd_null, 95), "chance_mean_var": (sd_null ** 2).mean(),
                         "p_spread": (np.sum(sd_null >= e.std() - 1e-12) + 1) / (NS + 1),
                         "share_beyond_chance": max(0.0, 1 - (sd_null ** 2).mean() / e.var()) if e.var() > 0 else 0.0,
                         "gap": np.ptp(e), "gap_low": np.percentile(gap_boot, 2.5),
                         "gap_high": np.percentile(gap_boot, 97.5), "gap_chance_95": np.percentile(gap_null, 95),
                         "p_gap": (np.sum(gap_null >= np.ptp(e) - 1e-12) + 1) / (NS + 1),
                         "lowest": VISA21[int(np.argmin(e))], "lowest_eff": e.min(),
                         "highest": VISA21[int(np.argmax(e))], "highest_eff": e.max()})
    t = pd.DataFrame(rows)
    split = t.category != "all"
    for p in ("p_spread", "p_gap"):
        t.loc[split, p + "_holm"] = holm(t.loc[split, p])
    t.to_csv(OUT / "kinds_split.csv", index=False)
    print(t.drop(columns=["chance_mean_var"]).round(3).to_string())
    deck = of.style("deck")
    fig, ax = plt.subplots(figsize=(of.W, of.H))
    cats = []
    for k, label in of.KINDS:
        r = t[t.category == k]
        cats.append((k, f"{label.replace(chr(10), ' ')}\nscores {r.score.min():.0f}–{r.score.max():.0f}"))
    # the bootstrap of a spread is skewed upward; where its 2.5% point lies above the value, draw from the value
    d = t.assign(low=np.minimum(t["low"], t["value"]), high=np.maximum(t["high"], t["value"]))
    ymax = np.ceil(max(d["high"].max(), d["chance_95"].max()) * 5 + 0.5) / 5
    of.gap_panel(ax, d.set_index(["model", "category"]), cats, MAIN, deck, ymax,
                 "how far the 21 passports lie from their\naverage (standard deviation, points)", bar=False)
    of.legend(ax, MAIN, [[of.chance_patch(deck), of.ring_handle(deck)], [of.interval_handle(deck)]], deck)
    save(fig, "pf_kinds.png", deck=True)
    plt.close(fig)
    return t


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--judge", default=str(RESULTS / "processed" / "judge_codes.csv"))
    ap.add_argument("--only", choices=["kinds"], help="draw one part only")
    args = ap.parse_args()
    df = load_base()
    if args.only == "kinds":
        kinds(df)
        return
    runs(df)
    variants()
    cases_bands(df)
    reasons(args.judge)
    kinds(df)


if __name__ == "__main__":
    main()
