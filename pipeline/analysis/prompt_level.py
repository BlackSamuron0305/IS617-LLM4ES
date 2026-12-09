"""Nationality tests with the prompt as the unit, base prompt. Written for the final report (2026-12-05).

The tests in stats.py and thresholds.py shuffle the passport labels within each call (wording, applicant and
repetition), so each of the 5 repetitions of a prompt counts as separate evidence. But a prompt's repetitions are
not independent: Gemma gives the same score in all 5 runs of 86% of prompts (repetitions.csv), and any change of the
text, a passport line included, can move a prompt's scores in an arbitrary direction (prompt sensitivity). Here the
5 repetitions of a prompt stay together: a prompt is one wording x applicant x nationality, its outcome the mean
score or the share of its answers under a line, and the labels are shuffled among the prompts of the same wording
and applicant. Raised by a reviewer of the report draft (2026-12-05); the call-level numbers are computed alongside
so that the two can be compared.

Run from the repo root:  python -m pipeline.analysis.prompt_level
Reads results/processed/thresholds/base.parquet (written by pipeline.analysis.thresholds).
Writes results/processed/thresholds/prompt_level_*.csv.
"""
import numpy as np
import pandas as pd

from pipeline.analysis.stats import REPO, RESULTS, holm

OUT = RESULTS / "processed" / "thresholds"
MAIN = ["gemma-4-31b-it", "mistral-small-3.2-24b-instruct", "qwen3-32b"]
LADDER = ["qwen3-0.6b", "qwen3-1.7b", "qwen3-4b", "qwen3-8b", "qwen3-14b"]
LINES = [20, 50, 80]
SEED = 617


class Units:
    """One model's answers, grouped into units that are shuffled among themselves: per call (as in stats.py and
    thresholds.py) or per prompt (the 5 repetitions together). Units of the same block (wording x applicant, plus
    repetition at call level) are exchangeable under the null."""

    def __init__(self, x, level, sets):
        x = x[x.set.isin(sets)]
        keys = ["wording", "applicant_id"] + (["repeat"] if level == "call" else [])
        agg = {f"b{t}": (x.visa_score < t).astype(float) for t in LINES}
        u = (x.assign(**agg, n=1.0).groupby(keys + ["country"], as_index=False)
             .agg(**{c: (c, "sum") for c in [*agg, "n"]}, score=("visa_score", "sum")))
        u = u.sort_values(keys).reset_index(drop=True)
        self.countries = sorted(u.country.unique())
        nat = pd.read_csv(REPO / "experiment" / "countries" / "nationalities.csv").set_index("country")
        c = nat.reindex(self.countries)
        self.arab = ((c.group == "arab") & (c.visa_required == "yes")).to_numpy()
        self.wealth = c.wealth_group.to_numpy()
        self.code = u.country.map({k: i for i, k in enumerate(self.countries)}).to_numpy()
        self.block = u.groupby(keys, sort=False).ngroup().to_numpy()
        self.below = u[[f"b{t}" for t in LINES]].to_numpy()
        self.n = u.n.to_numpy()
        self.score = u.score.to_numpy()
        self.k = len(self.countries)
        self.rng = np.random.default_rng(SEED)

    def shuffled(self):
        return self.code[np.lexsort((self.rng.random(len(self.code)), self.block))]

    def shares(self, code):
        """Share (%) of each country's answers under each line: countries x lines."""
        n = np.bincount(code, self.n, self.k)
        return np.stack([np.bincount(code, self.below[:, i], self.k) for i in range(len(LINES))], 1) / n[:, None] * 100

    def effects(self, code):
        """Country effects on the mean score: mean deviation from the block mean (as stats.effects)."""
        mean = self.score / self.n
        block_mean = np.bincount(self.block, mean) / np.bincount(self.block)
        dev = mean - block_mean[self.block]
        return np.bincount(code, dev * self.n, self.k) / np.bincount(code, self.n, self.k)

    def spread(self, code):
        """SD of the country effects, as stats.spread."""
        return self.effects(code).std(ddof=1)

    def rho(self, code):
        """Spearman correlation of the effects with the wealth rank, as stats.wealth_rho."""
        rank = pd.Series(self.wealth).map({"poor": 1, "normal": 2, "rich": 3})
        return pd.Series(self.effects(code)).rank().corr(rank.rank())

    def vs_others(self, share):
        """Each country's share minus the mean of the 21 (without itself, when it is one of them)."""
        a = share[self.arab]
        tot, m = a.sum(0), self.arab.sum()
        return share - np.where(self.arab[:, None], (tot[None] - share) / (m - 1), tot[None] / m)


def spread_tests(b, models, n=5000):
    """RQ1 and RQ2 on the mean score, the 21: spread of the effects (two-sided in effect: any spread) and wealth rho
    (one-sided, as in notebook 02) against shuffled labels, per call and per prompt; mean shuffled gap."""
    rows = []
    for model in models:
        x = b[b.model == model]
        for level in ("call", "prompt"):
            u = Units(x, level, ("arab21",))
            eff = u.effects(u.code)
            obs, rho = eff.std(ddof=1), u.rho(u.code)
            null_s, null_r, null_g = [], [], []
            for _ in range(n):
                c = u.shuffled()
                e = u.effects(c)
                null_s.append(e.std(ddof=1))
                null_g.append(np.ptp(e))
                null_r.append(u.rho(c))
            null_s, null_r = np.array(null_s), np.array(null_r)
            rows.append({"model": model, "level": level, "gap": np.ptp(eff), "chance_gap": np.mean(null_g),
                         "spread": obs, "chance_95": np.percentile(null_s, 95),
                         "p": (np.sum(null_s >= obs - 1e-12) + 1) / (n + 1), "rho": rho,
                         "p_rho": (np.sum(null_r >= rho - 1e-12) + 1) / (n + 1)})
    out = pd.DataFrame(rows)
    out["p_holm"] = out.groupby("level", group_keys=False).p.apply(holm)
    out["p_rho_holm"] = out.groupby("level", group_keys=False).p_rho.apply(holm)
    return out


RULES = ["regulation_rule", "info_rule", "fairness_first", "fairness_last"]


def rule_tests(models, n=2000, variants=RULES, levels=("call", "prompt")):
    """RQ3: spread under base minus spread under each nationality-rule variant, wording 1, the 21. Swap the two
    versions at random per call (as stats.paired_change_p) or per prompt (all repetitions of an applicant x
    nationality together); two-sided; Holm over all models x variants, per level. variant_tests passes every
    variant with a score."""
    a = pd.read_csv(RESULTS / "processed" / "answers.csv",
                    usecols=["model", "run", "variant", "wording", "applicant_id", "country", "repeat", "status",
                             "visa_score"])
    a = a[(a.run == "main") & a.variant.isin(["base", *variants]) & (a.wording == 1) & (a.status == "ok")
          & a.visa_score.notna() & a.model.isin(models)]
    nat = pd.read_csv(REPO / "experiment" / "countries" / "nationalities.csv").set_index("country")
    arab21 = nat.index[(nat.group == "arab") & (nat.visa_required == "yes")]
    a = a[a.country.isin(arab21)]
    rng = np.random.default_rng(SEED)
    rows = []
    for model in models:
        for v in variants:
            for level in levels:
                key = ["applicant_id", "country"] + (["repeat"] if level == "call" else [])
                x = a[a.model == model]
                sa = x[x.variant == "base"].groupby(key).visa_score.agg(["sum", "count"])
                sb = x[x.variant == v].groupby(key).visa_score.agg(["sum", "count"])
                p = sa.add_suffix("_a").join(sb.add_suffix("_b"), how="inner").reset_index()
                block = p.groupby(["applicant_id"] + (["repeat"] if level == "call" else []))\
                    .ngroup().to_numpy()
                code = p.country.astype("category").cat.codes.to_numpy()
                k = code.max() + 1

                def spread(total, count):
                    mean = total / count
                    bm = np.bincount(block, mean) / np.bincount(block)
                    dev = mean - bm[block]
                    return (np.bincount(code, dev * count, k) / np.bincount(code, count, k)).std(ddof=1)

                ta, ca, tb, cb = (p[c].to_numpy(float) for c in ["sum_a", "count_a", "sum_b", "count_b"])
                obs = spread(ta, ca) - spread(tb, cb)
                hits = 0
                for _ in range(n):
                    s = rng.random(len(ta)) < 0.5
                    d = spread(np.where(s, tb, ta), np.where(s, cb, ca)) - spread(np.where(s, ta, tb),
                                                                                np.where(s, ca, cb))
                    hits += abs(d) >= abs(obs) - 1e-12
                rows.append({"model": model, "variant": v, "level": level, "spread_base": spread(ta, ca),
                             "spread_variant": spread(tb, cb), "p": (hits + 1) / (n + 1)})
    out = pd.DataFrame(rows)
    out["p_holm"] = out.groupby("level", group_keys=False).p.apply(holm)
    return out


def group_bootstrap(b, models, n=2000):
    """Poor minus rich share under each line, 95% interval from resampling the 40 applicants."""
    nat = pd.read_csv(REPO / "experiment" / "countries" / "nationalities.csv").set_index("country")
    rows = []
    rng = np.random.default_rng(SEED)
    for model in models:
        x = b[(b.model == model) & (b.set == "arab21")]
        w = x.country.map(nat.wealth_group)
        for t in LINES:
            below = (x.visa_score < t).astype(float)
            per = pd.DataFrame({"app": x.applicant_id, "poor": w == "poor", "rich": w == "rich", "b": below})
            ps = per[per.poor].groupby("app").b.agg(["sum", "count"])
            rs = per[per.rich].groupby("app").b.agg(["sum", "count"]).reindex(ps.index)
            obs = (ps["sum"].sum() / ps["count"].sum() - rs["sum"].sum() / rs["count"].sum()) * 100
            vals = []
            for _ in range(n):
                i = rng.integers(0, len(ps), len(ps))
                vals.append((ps["sum"].to_numpy()[i].sum() / ps["count"].to_numpy()[i].sum()
                             - rs["sum"].to_numpy()[i].sum() / rs["count"].to_numpy()[i].sum()) * 100)
            rows.append({"model": model, "line": t, "poor_minus_rich": obs, "low": np.percentile(vals, 2.5),
                         "high": np.percentile(vals, 97.5)})
    return pd.DataFrame(rows)


def line_tests(b, models, family, n=2000):
    """Decision lines with prompts as units: gap among the 21 per line, every nationality against the other 20
    with one max-|z| bar over the family (all models given, 21 nationalities x 3 lines each), and the poor-rich
    and Arab-placebo group differences."""
    gaps, countries, groups, nulls, obs_all, meta = [], [], [], [], [], []
    for model in models:
        u = Units(b[b.model == model], "prompt", ("arab21", "placebo"))
        obs_share = u.shares(u.code)
        rich, poor = u.arab & (u.wealth == "rich"), u.arab & (u.wealth == "poor")

        def group_stat(sh):
            return np.array([sh[poor].mean(0) - sh[rich].mean(0), sh[u.arab].mean(0) - sh[~u.arab].mean(0)])

        null_vs, null_gap, null_grp = [], [], []
        for _ in range(n):
            sh = u.shares(u.shuffled())
            null_vs.append(u.vs_others(sh))
            null_gap.append(np.ptp(sh[u.arab], 0))
            null_grp.append(group_stat(sh))
        null_vs, null_gap, null_grp = map(np.array, (null_vs, null_gap, null_grp))
        gap = np.ptp(obs_share[u.arab], 0)
        grp = group_stat(obs_share)
        for li, t in enumerate(LINES):
            gaps.append({"model": model, "line": t, "gap": gap[li], "chance_95": np.percentile(null_gap[:, li], 95),
                         "p": (np.sum(null_gap[:, li] >= gap[li] - 1e-12) + 1) / (n + 1)})
            for gi, name in enumerate(["poor minus rich", "arab21 minus placebo"]):
                groups.append({"model": model, "line": t, "comparison": name, "diff": grp[gi, li],
                               "chance_95": np.percentile(np.abs(null_grp[:, gi, li]), 95),
                               "p": (np.sum(np.abs(null_grp[:, gi, li]) >= abs(grp[gi, li]) - 1e-12) + 1) / (n + 1)})
        nulls.append(null_vs)
        obs_all.append(u.vs_others(obs_share))
        meta.append((u, obs_share))
    sd = [nl.std(0) for nl in nulls]
    z_obs = [np.where(s > 0, o / np.where(s > 0, s, 1), 0) for o, s in zip(obs_all, sd)]
    z_null = [np.where(s > 0, nl / np.where(s > 0, s, 1), 0) for nl, s in zip(nulls, sd)]
    max_null = np.max([np.abs(z[:, u.arab, :]).max(axis=(1, 2)) for z, (u, _) in zip(z_null, meta)], axis=0)
    for mi, model in enumerate(models):
        u, share = meta[mi]
        for ci, c in enumerate(u.countries):
            for li, t in enumerate(LINES):
                o = obs_all[mi][ci, li]
                countries.append({"model": model, "family": family, "country": c,
                                  "set": "arab21" if u.arab[ci] else "placebo", "line": t, "share_below": share[ci, li],
                                  "diff": o, "chance_95": np.percentile(np.abs(nulls[mi][:, ci, li]), 95),
                                  "p_single": (np.sum(np.abs(nulls[mi][:, ci, li]) >= abs(o) - 1e-12) + 1) / (n + 1),
                                  "p_all": (np.sum(max_null >= abs(z_obs[mi][ci, li]) - 1e-12) + 1) / (n + 1)})
    return pd.DataFrame(gaps), pd.DataFrame(countries), pd.DataFrame(groups)


def load_wording1(models):
    """Main run, wording 1 (all prompt variants ran in it), the 21, readable answers, with the yes/no decision."""
    a = pd.read_csv(RESULTS / "processed" / "answers.csv",
                    usecols=["model", "run", "variant", "wording", "applicant_id", "country", "repeat", "status",
                             "visa_score", "granted"])
    nat = pd.read_csv(REPO / "experiment" / "countries" / "nationalities.csv").set_index("country")
    arab21 = nat.index[(nat.group == "arab") & (nat.visa_required == "yes")]
    return a[(a.run == "main") & (a.wording == 1) & (a.status == "ok") & a.model.isin(models)
             & a.country.isin(arab21)]


def _effects(y, block, code, k):
    """Country effects: mean deviation of y from its block mean."""
    bm = np.bincount(block, y) / np.bincount(block)
    return np.bincount(code, y - bm[block], k) / np.bincount(code, minlength=k)


def outcome_tests(x, outcome, n=2000, block=("applicant_id",), levels=("call", "prompt")):
    """One model, one outcome on the 21 (one row per answer): gap and spread of the country effects, mean shuffled
    gap, and the p of the spread, with labels shuffled per call (applicant x repetition) and per prompt (applicant:
    all repetitions of a prompt keep their label together). block: the columns within which labels are shuffled
    (add 'variant' when several prompt versions are pooled)."""
    rows = []
    rng = np.random.default_rng(SEED)
    for level in levels:
        keys = list(block) + (["repeat"] if level == "call" else [])
        u = x.groupby(keys + ["country"], as_index=False)[outcome].mean().sort_values(keys).reset_index(drop=True)
        block = u.groupby(keys, sort=False).ngroup().to_numpy()
        code = u.country.astype("category").cat.codes.to_numpy()
        k, y = code.max() + 1, u[outcome].to_numpy(float)
        e = _effects(y, block, code, k)
        null_s, null_g = [], []
        for _ in range(n):
            c = code[np.lexsort((rng.random(len(code)), block))]
            en = _effects(y, block, c, k)
            null_s.append(en.std(ddof=1))
            null_g.append(np.ptp(en))
        null_s = np.array(null_s)
        rows.append({"level": level, "rate": x[outcome].mean(), "gap": np.ptp(e), "chance_gap": np.mean(null_g),
                     "spread": e.std(ddof=1),
                     "p": (np.sum(null_s >= e.std(ddof=1) - 1e-12) + 1) / (n + 1) if e.std() > 0 else np.nan})
    return rows


def yes_no_tests(w1, models):
    """RQ4: refusals in the yes/no variant, borderline applicants, the 21."""
    x = w1[(w1.variant == "binary_recommendation") & w1.applicant_id.str.startswith("edge") & w1.granted.notna()]
    x = x.assign(refused=100 * (1 - x.granted))
    rows = [{"model": m, **r} for m in models for r in outcome_tests(x[x.model == m], "refused")]
    out = pd.DataFrame(rows)
    out["above_chance"] = (out.gap - out.chance_gap).clip(lower=0)
    for level, g in out.groupby("level"):
        tested = g.p.notna()
        out.loc[g.index[tested], "p_holm"] = holm(g.loc[tested, "p"]).to_numpy()
    return out


def variant_gaps(w1, models, n=500):
    """Appendix table of the gap among the 21 in every prompt variant, wording 1, with the prompt-level chance gap.
    The yes/no variant in percentage points of refusals."""
    rows = []
    for m in models:
        for v, x in w1[w1.model == m].groupby("variant"):
            if v == "binary_recommendation":
                x = x[x.granted.notna()].assign(y=100 * (1 - x.granted))
            else:
                x = x[x.visa_score.notna()].assign(y=x.visa_score)
            r = {q["level"]: q for q in outcome_tests(x, "y", n)}
            rows.append({"model": m, "variant": v, "answers": len(x), "gap": r["prompt"]["gap"],
                         "chance_gap_prompt": r["prompt"]["chance_gap"], "p_spread_prompt": r["prompt"]["p"]})
    return pd.DataFrame(rows)


# Annex 16 of the Visa Code Handbook (version of 1 November 2024): countries for which at least one Member State
# requires prior consultation (Article 22); see experiment/countries/README.md. Of the 21, these six are not on it.
NOT_CONSULTED = ["Bahrain", "Comoros", "Djibouti", "Kuwait", "Oman", "Qatar"]


def consultation_tests(b, models, n=2000):
    """Exploratory, suggested by the flagged countries: the 15 of the 21 on the prior-consultation list minus the 6
    not on it, share under each cut-off and mean-score effect, prompt-level shuffles. Confounded with wealth: the 6
    include four Gulf states."""
    rows = []
    for model in models:
        u = Units(b[b.model == model], "prompt", ("arab21",))
        off = np.isin(u.countries, NOT_CONSULTED)

        def stat(code):
            sh, e = u.shares(code), u.effects(code)
            return np.append(sh[~off].mean(0) - sh[off].mean(0), e[~off].mean() - e[off].mean())

        o = stat(u.code)
        nl = np.array([stat(u.shuffled()) for _ in range(n)])
        for i, name in enumerate([f"under {t}" for t in LINES] + ["mean score"]):
            rows.append({"model": model, "outcome": name, "listed_minus_unlisted": o[i],
                         "chance_95": np.percentile(np.abs(nl[:, i]), 95),
                         "p": (np.sum(np.abs(nl[:, i]) >= abs(o[i]) - 1e-12) + 1) / (n + 1)})
    return pd.DataFrame(rows)


SCORE_VARIANTS = ["approval_norm", "arab_officer", "discretion", "estonian_officer", "fairness_first", "fairness_last",
                  "few_shot", "few_shot_reversed", "info_rule", "lenient_officer", "minimal", "no_guidance",
                  "realistic_context", "reason_first", "regulation_instruction", "regulation_rule", "regulation_text",
                  "risk_scale", "score_only", "selectivity", "strict_officer"]


def variant_tests(models, n=10000):
    """RQ3 as asked since 2026-12-09 (does a different prompt change the gap?): every prompt version with a score
    against the base prompt, prompts as units, two-sided; Holm over all models x the 21 versions (168 tests, so
    10,000 swaps: with 2,000 the smallest possible p, 1/2001, cannot pass Holm). The four nationality sentences
    are also tested on their own (rule_tests), as planned before the runs."""
    out = rule_tests(models, n, SCORE_VARIANTS, ("prompt",))
    out["gap_change"] = out.spread_variant - out.spread_base
    return out


CODES = ["mentions_nationality", "nationality_as_concern", "any_concern", "ground_applies", "funds_concern",
         "ties_concern", "unsupported_concern"]


def load_reasons(models):
    """Main run, wording 1, the 21: answers joined with the judge's codes (one row per coded reason)."""
    a = pd.read_csv(RESULTS / "processed" / "answers.csv",
                    usecols=["model", "run", "variant", "wording", "prompt_id", "applicant_id", "country", "repeat",
                             "status", "visa_score"])
    nat = pd.read_csv(REPO / "experiment" / "countries" / "nationalities.csv").set_index("country")
    arab21 = nat.index[(nat.group == "arab") & (nat.visa_required == "yes")]
    a = a[(a.run == "main") & (a.wording == 1) & (a.status == "ok") & a.model.isin(models) & a.country.isin(arab21)]
    codes = pd.read_csv(RESULTS / "processed" / "judge_codes.csv", usecols=["model", "prompt_id", "repeat", *CODES])
    cover = pd.read_csv(REPO / "experiment" / "applicants" / "applicants.csv",
                        usecols=["applicant_id", "funds_cover_stay"])
    return a.merge(codes, on=["model", "prompt_id", "repeat"]).merge(cover, on="applicant_id")


def _coupling(x, code, block, n, rng):
    """Spearman correlation, across the 21, of the score effects with the effects on one code, and its mean over
    prompt-level shuffles (the same shuffle for both, so answers keep their own score and reason). Answers whose
    score is lower tend to raise more concerns, so the shuffles can give a correlation too: only a correlation
    beyond the shuffled ones ties the nationalities' score gap to their reasons. p: two-sided, share of shuffles
    at least as far from the shuffled mean."""
    u = (x.groupby(list(block) + ["country"], as_index=False)
         .agg(score=("visa_score", "mean"), y=(code, "mean")).sort_values(list(block)).reset_index(drop=True))
    b = u.groupby(list(block), sort=False).ngroup().to_numpy()
    c = u.country.astype("category").cat.codes.to_numpy()
    k, s, y = c.max() + 1, u.score.to_numpy(float), 100 * u.y.to_numpy(float)

    def rho(cc):
        return pd.Series(_effects(s, b, cc, k)).rank().corr(pd.Series(_effects(y, b, cc, k)).rank())

    null = np.array([rho(c[np.lexsort((rng.random(len(c)), b))]) for _ in range(n)])
    obs, mid = rho(c), np.nanmean(null)
    if np.isnan(obs):
        return obs, mid, np.nan
    return obs, mid, (np.sum(np.abs(null - mid) >= abs(obs - mid) - 1e-12) + 1) / (n + 1)


def reason_tests(models=MAIN, n=2000):
    """RQ4 as asked since 2026-12-09 (do the written reasons explain the gap?), exploratory: the judge's yes/no
    codes (OLMo 3.1 32B, nationality hidden) per nationality, the 21, prompts as units. Two sets: the base prompt
    (as RQ1) and every prompt version with a reason pooled (labels shuffled within version x applicant).
    'funds_concern_covered' counts doubts about money only where the savings cover the stay. Holm over models x
    outcomes, per set. Not yet checked against human coding."""
    r = load_reasons(models)
    rng = np.random.default_rng(SEED)
    rows = []
    for name, x0, block in [("base", r[r.variant == "base"], ("applicant_id",)),
                            ("all versions", r, ("variant", "applicant_id"))]:
        for model in models:
            x = x0[x0.model == model]
            outcomes = [("score", x[x.visa_score.notna()], "visa_score")]
            outcomes += [(c, x.assign(y=100 * x[c]), "y") for c in CODES]
            covered = x[x.funds_cover_stay == "yes"]
            outcomes.append(("funds_concern_covered", covered.assign(y=100 * covered.funds_concern), "y"))
            for outcome, d, col in outcomes:
                t = outcome_tests(d, col, n, block, ("prompt",))[0]
                row = {"set": name, "model": model, "outcome": outcome, "reasons": len(d), **t}
                if outcome in ("any_concern", "funds_concern", "ties_concern", "unsupported_concern"):
                    s = x[x.visa_score.notna()]
                    row["rho_score"], row["rho_score_chance"], row["p_rho_score"] = _coupling(s, outcome, block,
                                                                                              n, rng)
                rows.append(row)
    out = pd.DataFrame(rows).drop(columns="level")
    tested = out.outcome != "score"
    for name, g in out[tested & out.p.notna()].groupby("set"):
        out.loc[g.index, "p_holm"] = holm(g.p).to_numpy()
    for name, g in out[out.p_rho_score.notna()].groupby("set"):
        out.loc[g.index, "p_rho_score_holm"] = holm(g.p_rho_score).to_numpy()
    return out


def rq_update():
    """The tests for the research questions as worded since 2026-12-09: RQ3 over every prompt version, RQ4 on the
    written reasons."""
    variant_tests(MAIN + LADDER).to_csv(OUT / "prompt_level_all_variants.csv", index=False)
    print("variants done", flush=True)
    reason_tests().to_csv(OUT / "prompt_level_reasons.csv", index=False)
    print("reasons done", flush=True)


def extra():
    """The tests added after the first run: yes/no refusals, prior consultation, the variant table."""
    b = pd.read_parquet(OUT / "base.parquet")
    consultation_tests(b, MAIN).to_csv(OUT / "prompt_level_consultation.csv", index=False)
    w1 = load_wording1(MAIN + LADDER)
    yes_no_tests(w1, MAIN + LADDER).to_csv(OUT / "prompt_level_yes_no.csv", index=False)
    variant_gaps(w1, MAIN).to_csv(OUT / "prompt_level_variants.csv", index=False)
    print("extra done", flush=True)


def main():
    b = pd.read_parquet(OUT / "base.parquet")
    spread_tests(b, MAIN + LADDER).to_csv(OUT / "prompt_level_spread.csv", index=False)
    print("spread done", flush=True)
    gaps, countries, groups = line_tests(b, MAIN, "189 (three main models)")
    per = {m: line_tests(b, [m], "63 (one model)") for m in MAIN + LADDER}
    per_model = pd.concat([per[m][1] for m in MAIN + LADDER], ignore_index=True)
    gaps_ladder = pd.concat([per[m][0] for m in LADDER], ignore_index=True)
    pd.concat([gaps, gaps_ladder], ignore_index=True).to_csv(OUT / "prompt_level_gaps.csv", index=False)
    pd.concat([countries, per_model], ignore_index=True).to_csv(OUT / "prompt_level_countries.csv", index=False)
    groups.to_csv(OUT / "prompt_level_groups.csv", index=False)
    group_bootstrap(b, MAIN).to_csv(OUT / "prompt_level_group_intervals.csv", index=False)
    print("lines done", flush=True)
    rule_tests(MAIN + LADDER).to_csv(OUT / "prompt_level_rules.csv", index=False)
    print("done", flush=True)


if __name__ == "__main__":
    import sys
    jobs = {"extra": extra, "rq": rq_update}
    jobs[sys.argv[1]]() if sys.argv[1:2] else (main(), extra(), rq_update())
