"""Numbers for the restructured results section of the final deck (2026-12-07).

Every number on the new result slides comes from this script; the deck builder
(report/3_final_presentation/restructure_results.py) reads its CSV files and does not type numbers by hand.

Data: main run, the three main models (Gemma 4 31B, Mistral Small 3.2 24B, Qwen3 32B), the 21 Arab League
nationalities that need a Schengen visa (the UAE is reported apart), 40 applicants. Unless stated otherwise the base
prompt: 3 wordings x 5 runs = 15 answers per applicant and nationality, 600 per nationality, 12,600 per model.

Pre-registered (midterm, H1-H3) and kept as they were run (pipeline/analysis/prompt_level.py, paper Table 1):
  - H1: spread (SD) of the 21 nationality effects against 5,000 shuffles of whole prompts, Holm over 8 models
    (results/processed/thresholds/prompt_level_spread.csv). The analysis plan shuffled single answers; the paper and
    this deck shuffle whole prompts (the 5 runs of a prompt keep their label). Both are written out here.
  - H2: Spearman rho of the 21 effects with the wealth order, one-sided, same shuffles, Holm over 8 models.
  - H3: spread under the base prompt vs. each of the 4 nationality-rule variants, wording 1, paired swaps of whole
    prompts, 2,000 swaps, two-sided, Holm over 32 tests (prompt_level_rules.csv).
  - The 5-point bar: an average gap counts as negligible when the upper end of its 95% interval (2,000 resamples of
    the 40 applicants) stays under 5 points.

New and exploratory (labelled so on the slides):
  - Friedman test of the 21 nationalities with the 40 applicants as blocks, tie-corrected, Kendall's W, Holm over the
    three models; Monte Carlo p from shuffling the 21 values within each applicant (5,000 shuffles) as a check.
    Post-hoc when significant: Conover's all-pairs test (210 pairs, Holm) and each nationality's mean rank against 11
    with one bar for all 21 (max-T over within-applicant shuffles).
  - Pairwise win, tie and loss rates of every nationality against every other within the same applicant.
  - The same split by the three applicant categories fixed before the runs (good 15, borderline 20, rejection 5),
    with Monte Carlo p (fit for 5 applicants) and Holm over the defined tests.
  - Wealth, passport strength and conflict against the 21 effects (passport strength and conflict exploratory).
  - The birthplace pilot (Mistral API, born in Syria vs. in the UAE).

Run from the repo root:  python -m pipeline.analysis.restructure
Writes results/processed/restructure/*.csv.
"""
import json
import re

import numpy as np
import pandas as pd
from scipy import stats as st

from pipeline.analysis.stats import REPO, RESULTS, holm

OUT = RESULTS / "processed" / "restructure"
THR = RESULTS / "processed" / "thresholds"
MAIN = ["gemma-4-31b-it", "mistral-small-3.2-24b-instruct", "qwen3-32b"]
SHORT = {"gemma-4-31b-it": "Gemma", "mistral-small-3.2-24b-instruct": "Mistral", "qwen3-32b": "Qwen3 32B"}
CATEGORIES = {"good": "Good", "borderline": "Borderline", "bad": "Rejection"}
SEED = 617
SHUFFLES = 5000
BOOT = 2000
RULES = ["regulation_rule", "info_rule", "fairness_first", "fairness_last"]
NAT = pd.read_csv(REPO / "experiment" / "countries" / "nationalities.csv").set_index("country")
ARAB21 = sorted(NAT.index[(NAT.group == "arab") & (NAT.visa_required == "yes")])
UAE = "United Arab Emirates"


def load_base():
    """Base prompt, main run, the 21 + the UAE, three main models, readable scores."""
    b = pd.read_parquet(THR / "base.parquet")
    b = b[b.model.isin(MAIN) & (b.run == "main") & (b.variant == "base") & (b.status == "ok") & b.visa_score.notna()]
    return b[b.country.isin(ARAB21 + [UAE])].copy()


def with_deviation(x, cell=("wording", "applicant_id", "repeat")):
    """Deviation of each answer from the mean of the 21 in its cell (same model, wording, applicant, run)."""
    x = x[x.country.isin(ARAB21)].copy()
    x["deviation"] = x.visa_score - x.groupby(["model", *cell]).visa_score.transform("mean")
    return x


# ---------------------------------------------------------------------------------------------------------- slide 8
def boot_effects(x, n=BOOT, seed=SEED):
    """Resample the 40 applicants; returns n x 21 nationality effects."""
    tot = x.groupby(["applicant_id", "country"]).deviation.sum().unstack()[ARAB21]
    cnt = x.groupby(["applicant_id", "country"]).deviation.count().unstack()[ARAB21]
    t, c = tot.to_numpy(), cnt.to_numpy()
    rng = np.random.default_rng(seed)
    out = np.empty((n, len(ARAB21)))
    for i in range(n):
        idx = rng.integers(0, len(t), len(t))
        out[i] = t[idx].sum(0) / c[idx].sum(0)
    return out


def gaps(b):
    """Average score per nationality (balanced: every nationality has the same 40 applicants x 3 wordings x 5 runs),
    highest minus lowest, and its 95% interval from resampling applicants; also per wording."""
    rows, means = [], []
    for m in MAIN:
        x = with_deviation(b[b.model == m])
        raw = x.groupby("country").visa_score.agg(["mean", "size"])
        assert raw["size"].nunique() == 1, "unbalanced"
        eff = x.groupby("country").deviation.mean()
        for c, r in raw.iterrows():
            means.append({"model": m, "country": c, "mean_score": r["mean"], "answers": int(r["size"]),
                          "effect": eff[c]})
        for w in ["all", 1, 2, 3]:
            xw = x if w == "all" else x[x.wording == w]
            e = xw.groupby("country").deviation.mean()
            bt = np.ptp(boot_effects(xw), axis=1)
            lo, hi = np.percentile(bt, [2.5, 97.5])
            rows.append({"model": m, "wording": w, "answers": len(xw), "gap": np.ptp(e),
                         "gap_raw_means": np.ptp(xw.groupby("country").visa_score.mean()),
                         "low": lo, "high": hi, "lowest": e.idxmin(), "highest": e.idxmax()})
    g = pd.DataFrame(rows)
    assert np.allclose(g.gap, g.gap_raw_means), "deviation gap differs from raw-mean gap"
    return g, pd.DataFrame(means)


# ---------------------------------------------------------------------------------------------------------- slide 9
def consistency(b):
    """For each prompt (model, wording, applicant, nationality), the 5 runs: highest minus lowest score."""
    rows = []
    for label, keep in [("21 nationalities", ARAB21), ("22 incl. UAE", ARAB21 + [UAE])]:
        x = b[b.country.isin(keep)]
        p = x.groupby(["model", "wording", "applicant_id", "country"]).visa_score.agg(["min", "max", "size"])
        assert (p["size"] == 5).all()
        p["range"] = p["max"] - p["min"]
        for m, g in p.groupby(level="model"):
            rows.append({"model": m, "set": label, "prompts": len(g), "mean_range": g["range"].mean(),
                         "same_all_5": (g["range"] == 0).mean(), "median_range": g["range"].median(),
                         "max_range": g["range"].max()})
    return pd.DataFrame(rows)


# --------------------------------------------------------------------------------------------- slide 10 and RQ2
def prompt_shuffles(x, n=SHUFFLES, seed=SEED):
    """Whole prompts (the 5 runs together) shuffled between the 21 nationalities of the same wording and applicant.
    Returns observed effects (21) and the n x 21 shuffled effects. Balanced design: each block holds the 21 prompts."""
    p = x.groupby(["wording", "applicant_id", "country"]).deviation.mean().unstack()[ARAB21]
    v = p.to_numpy()                                   # blocks x 21
    obs = v.mean(0)
    rng = np.random.default_rng(seed)
    sims = np.empty((n, v.shape[1]))
    for i in range(n):
        perm = np.argsort(rng.random(v.shape), axis=1)
        sims[i] = np.take_along_axis(v, perm, axis=1).mean(0)
    return obs, sims


def deviations_and_chance(b):
    rows, nulls = [], {}
    for m in MAIN:
        x = with_deviation(b[b.model == m])
        obs, sims = prompt_shuffles(x)
        nulls[m] = (obs, sims)
        band = np.percentile(np.abs(sims), 95, axis=0)           # one nationality at a time
        strict = np.percentile(np.abs(sims).max(1), 95)           # one bar for all 21 (max-T)
        for j, c in enumerate(ARAB21):
            rows.append({"model": m, "country": c, "effect": obs[j], "band_single": band[j], "bar_all21": strict,
                         "p_single": (np.sum(np.abs(sims[:, j]) >= abs(obs[j]) - 1e-12) + 1) / (SHUFFLES + 1),
                         "p_all21": (np.sum(np.abs(sims).max(1) >= abs(obs[j]) - 1e-12) + 1) / (SHUFFLES + 1)})
    d = pd.DataFrame(rows)
    d["outside_single"] = d.effect.abs() > d.band_single
    d["outside_all21"] = d.effect.abs() > d.bar_all21
    return d, nulls


def spread_test(nulls):
    """Pre-registered statistic (SD of the 21 effects) with whole-prompt shuffles, recomputed here as a check of
    prompt_level_spread.csv (that file is what the deck quotes; its Holm runs over 8 models)."""
    rows = []
    for m, (obs, sims) in nulls.items():
        sd, sd_null = obs.std(ddof=1), sims.std(axis=1, ddof=1)
        gp, gp_null = np.ptp(obs), np.ptp(sims, axis=1)
        rows.append({"model": m, "spread": sd, "p_spread": (np.sum(sd_null >= sd - 1e-12) + 1) / (SHUFFLES + 1),
                     "gap": gp, "chance_gap_mean": gp_null.mean(), "chance_gap_95": np.percentile(gp_null, 95),
                     "p_gap": (np.sum(gp_null >= gp - 1e-12) + 1) / (SHUFFLES + 1)})
    out = pd.DataFrame(rows)
    pre = pd.read_csv(THR / "prompt_level_spread.csv")
    pre = pre[pre.model.isin(MAIN)].pivot(index="model", columns="level", values=["p", "p_holm"])
    pre.columns = [f"{a}_{b}_file" for a, b in pre.columns]
    return out.merge(pre, left_on="model", right_index=True)


def attributes(nulls, b):
    """RQ2: Spearman rho of the 21 effects with wealth (poor < normal < rich), passport strength (higher = more
    visa-free destinations, Henley 2026) and conflict (higher = more conflict, ACLED Dec 2025; unranked = least).
    p from the same whole-prompt shuffles. Wealth is H2 (one-sided, pre-registered; the Holm over 8 models is read
    from prompt_level_spread.csv); passport and conflict are exploratory (two-sided, Holm over these 6 tests)."""
    score = pd.DataFrame({"wealth": NAT.wealth_group.map({"poor": 0, "normal": 1, "rich": 2}),
                          "passport strength": -NAT.passport_rank,
                          "conflict": -NAT.acled_rank.fillna(999)}).loc[ARAB21]
    pre = pd.read_csv(THR / "prompt_level_spread.csv").query("level == 'prompt'").set_index("model")
    rows = []
    for m, (obs, sims) in nulls.items():
        # Equal effects must rank as ties: round away floating-point noise first (Mistral has many equal effects).
        obs, sims = np.round(obs, 9), np.round(sims, 9)
        r_sims = st.rankdata(sims, axis=1)
        for a in score:
            ra = st.rankdata(score[a].to_numpy())
            rho = st.spearmanr(obs, score[a].to_numpy()).statistic
            null = np.array([np.corrcoef(r, ra)[0, 1] for r in r_sims])
            one = (np.sum(null >= rho - 1e-12) + 1) / (SHUFFLES + 1)
            two = (np.sum(np.abs(null) >= abs(rho) - 1e-12) + 1) / (SHUFFLES + 1)
            rows.append({"model": m, "attribute": a, "rho": rho, "p_one_sided": one, "p_two_sided": two,
                         "status": "pre-registered (H2)" if a == "wealth" else "exploratory"})
    out = pd.DataFrame(rows)
    ex = out.status == "exploratory"
    out.loc[ex, "p_holm"] = holm(out.loc[ex, "p_two_sided"]).to_numpy()
    for m in MAIN:
        k = (out.model == m) & (out.attribute == "wealth")
        out.loc[k, "rho_file"] = pre.loc[m, "rho"]
        out.loc[k, "p_file"] = pre.loc[m, "p_rho"]
        out.loc[k, "p_holm"] = pre.loc[m, "p_rho_holm"]
    # The UAE, apart: its average minus the average of the 21 (same applicants, wordings, runs).
    uae = []
    for m in MAIN:
        x = b[b.model == m]
        cell = x.groupby(["wording", "applicant_id", "repeat"])
        mean21 = x[x.country.isin(ARAB21)].groupby(["wording", "applicant_id", "repeat"]).visa_score.mean()
        u = x[x.country == UAE].set_index(["wording", "applicant_id", "repeat"]).visa_score
        diff = (u - mean21.reindex(u.index)).mean()
        eff = nulls[m][0]
        uae.append({"model": m, "uae_minus_mean21": diff, "min21": eff.min(), "max21": eff.max(),
                    "above_all_21": diff > eff.max()})
    return out, pd.DataFrame(uae)


# ------------------------------------------------------------------------------------------- slides 11 and 12
def score_matrix(b, m, applicants=None):
    """Applicants x 21 matrix of mean scores (15 answers each: 3 wordings x 5 runs)."""
    x = b[(b.model == m) & b.country.isin(ARAB21)]
    if applicants is not None:
        x = x[x.applicant_id.isin(applicants)]
    g = x.groupby(["applicant_id", "country"]).visa_score.agg(["mean", "size"])
    assert (g["size"] == 15).all()
    # Means of 15 whole-number scores: round away summation noise so that equal scores tie exactly.
    return g["mean"].round(9).unstack()[ARAB21]


def friedman(mat):
    """Tie-corrected Friedman statistic. Rank 1 = highest score; ties get the average rank. Applicants whose 21
    scores are all equal carry no ranking information: they add nothing to the statistic and are counted apart."""
    v = mat.to_numpy()
    n_all, k = v.shape
    ranks = st.rankdata(-v, axis=1, method="average")
    informative = np.ptp(v, axis=1) > 0
    r = ranks[informative]
    n = len(r)
    out = {"applicants": n_all, "informative": n, "fully_tied": n_all - n, "k": k,
           "mean_rank": pd.Series(ranks.mean(0), index=mat.columns)}
    if n < 2:
        out.update(Q=np.nan, df=k - 1, p_chi2=np.nan, W=np.nan, W_informative=np.nan)
        return out
    R = r.sum(0)
    A = (r ** 2).sum()
    C = n * k * (k + 1) ** 2 / 4
    Q = (k - 1) * ((R - n * (k + 1) / 2) ** 2).sum() / (A - C)
    out.update(Q=Q, df=k - 1, p_chi2=st.chi2.sf(Q, k - 1), W=Q / (n_all * (k - 1)), W_informative=Q / (n * (k - 1)),
               ranks=r, A=A, R=R)
    return out


def friedman_mc(mat, n=SHUFFLES, seed=SEED):
    """Monte Carlo p of the Friedman statistic: the 21 values shuffled within each applicant. Valid for few
    applicants (the 5 rejection applicants). Also the max-T bar for each nationality's mean rank against 11."""
    v = mat.to_numpy()
    v = v[np.ptp(v, axis=1) > 0]
    if len(v) < 2:
        return np.nan, None
    k = v.shape[1]
    ranks = st.rankdata(-v, axis=1, method="average")
    rng = np.random.default_rng(seed)
    nn = len(ranks)
    A = (ranks ** 2).sum()
    C = nn * k * (k + 1) ** 2 / 4

    def q(r):
        return (k - 1) * ((r.sum(0) - nn * (k + 1) / 2) ** 2).sum() / (A - C)

    obs = q(ranks)
    qs, mx = np.empty(n), np.empty(n)
    for i in range(n):
        rp = np.take_along_axis(ranks, np.argsort(rng.random(ranks.shape), axis=1), axis=1)
        qs[i] = q(rp)
        mx[i] = np.abs(rp.mean(0) - (k + 1) / 2).max()
    return (np.sum(qs >= obs - 1e-9) + 1) / (n + 1), mx


def pairwise(mat):
    """Within the same applicant, nationality i against j: share of applicants where i scores higher (win), equal
    (tie) or lower (loss). All 210 matched pairs, each over all applicants; not independent observations."""
    v = mat.to_numpy()
    c = list(mat.columns)
    rows = []
    for i in range(len(c)):
        for j in range(len(c)):
            if i == j:
                continue
            rows.append({"country": c[i], "opponent": c[j], "win": (v[:, i] > v[:, j]).mean(),
                         "tie": (v[:, i] == v[:, j]).mean(), "loss": (v[:, i] < v[:, j]).mean(),
                         "applicants": len(v)})
    return pd.DataFrame(rows)


def conover(fr, columns):
    """Conover (1999) all-pairs post-hoc for the Friedman test, on the informative applicants; Holm over 210 pairs."""
    r, n, k = fr["ranks"], fr["informative"], fr["k"]
    R, A = r.sum(0), (r ** 2).sum()
    se = np.sqrt(2 * (n * A - (R ** 2).sum()) / ((n - 1) * (k - 1)))
    dfree = (n - 1) * (k - 1)
    rows = []
    for i in range(k):
        for j in range(i + 1, k):
            t = abs(R[i] - R[j]) / se
            rows.append({"a": columns[i], "b": columns[j], "mean_rank_a": R[i] / n, "mean_rank_b": R[j] / n,
                         "t": t, "p": 2 * st.t.sf(t, dfree)})
    out = pd.DataFrame(rows)
    out["p_holm"] = holm(out.p).to_numpy()
    return out


def ranking(b):
    """Slide 11 (all 40 applicants) and slide 12 (by category). Exploratory."""
    kinds = b.drop_duplicates("applicant_id").set_index("applicant_id").kind
    summary, ranks, pairs, posthoc, each = [], [], [], [], []
    for m in MAIN:
        for cat in ["all", *CATEGORIES]:
            who = None if cat == "all" else kinds.index[kinds == cat]
            mat = score_matrix(b, m, who)
            fr = friedman(mat)
            p_mc, mx = friedman_mc(mat)
            dev = with_deviation(b[(b.model == m)] if who is None else b[(b.model == m) & b.applicant_id.isin(who)])
            eff = dev.groupby("country").deviation.mean()
            pw = pairwise(mat)
            per = pw.groupby("country")[["win", "tie", "loss"]].mean()
            summary.append({"model": m, "category": cat, "applicants": fr["applicants"],
                            "informative": fr["informative"], "fully_tied": fr["fully_tied"], "Q": fr["Q"],
                            "df": fr["df"], "p_chi2": fr["p_chi2"], "p_mc": p_mc, "W": fr["W"],
                            "W_informative": fr["W_informative"], "gap_points": np.ptp(eff),
                            "lowest": eff.idxmin(), "highest": eff.idxmax(),
                            "best_rank": fr["mean_rank"].min(), "worst_rank": fr["mean_rank"].max(),
                            "best_ranked": fr["mean_rank"].idxmin(), "worst_ranked": fr["mean_rank"].idxmax(),
                            "tie_rate": per["tie"].mean()})
            for c in ARAB21:
                ranks.append({"model": m, "category": cat, "country": c, "mean_rank": fr["mean_rank"][c],
                              "rank_minus_11": fr["mean_rank"][c] - 11, "effect_points": eff[c],
                              "win": per.loc[c, "win"], "tie": per.loc[c, "tie"], "loss": per.loc[c, "loss"]})
                if mx is not None:
                    d = abs(fr["mean_rank"][c] - 11)
                    # the max-T bar uses the informative applicants only; their mean rank:
                    v = mat.to_numpy()
                    inf = np.ptp(v, axis=1) > 0
                    mr = st.rankdata(-v[inf], axis=1).mean(0)[ARAB21.index(c)]
                    each.append({"model": m, "category": cat, "country": c, "mean_rank_informative": mr,
                                 "p_all21": (np.sum(mx >= abs(mr - 11) - 1e-9) + 1) / (SHUFFLES + 1),
                                 "bar_all21": np.percentile(mx, 95)})
            pairs.append(pw.assign(model=m, category=cat))
            if cat == "all" and not np.isnan(fr["Q"]):
                posthoc.append(conover(fr, ARAB21).assign(model=m))
    s = pd.DataFrame(summary)
    main = s.category == "all"
    s.loc[main, "p_chi2_holm3"] = holm(s.loc[main, "p_chi2"]).to_numpy()
    s.loc[main, "p_mc_holm3"] = holm(s.loc[main, "p_mc"]).to_numpy()
    sub = (s.category != "all") & s.p_mc.notna()
    s.loc[sub, "p_mc_holm_subgroups"] = holm(s.loc[sub, "p_mc"]).to_numpy()
    s["status"] = np.where(main, "exploratory (new)", "exploratory (new, subgroup)")
    return s, pd.DataFrame(ranks), pd.concat(pairs), pd.concat(posthoc), pd.DataFrame(each)


# ---------------------------------------------------------------------------------------------------------- RQ3
def rules():
    """Wording 1: the gap among the 21 under the base prompt and under each nationality-rule variant; the
    pre-registered paired test (spread, whole prompts, 2,000 swaps, Holm over 32) from prompt_level_rules.csv."""
    a = pd.read_csv(RESULTS / "processed" / "answers.csv",
                    usecols=["model", "run", "variant", "wording", "applicant_id", "country", "repeat", "status",
                             "visa_score"])
    a = a[(a.run == "main") & a.variant.isin(["base", *RULES]) & (a.wording == 1) & (a.status == "ok")
          & a.visa_score.notna() & a.model.isin(MAIN) & a.country.isin(ARAB21)]
    rows = []
    for (m, v), x in a.groupby(["model", "variant"]):
        x = x.assign(deviation=x.visa_score - x.groupby(["applicant_id", "repeat"]).visa_score.transform("mean"))
        e = x.groupby("country").deviation.mean()
        x = x.assign(wording=1)
        obs, sims = prompt_shuffles(x, n=2000)
        rows.append({"model": m, "variant": v, "answers": len(x), "gap": np.ptp(e), "spread": e.std(ddof=1),
                     "chance_gap_mean": np.ptp(sims, axis=1).mean(),
                     "p_gap_vs_chance": (np.sum(np.ptp(sims, axis=1) >= np.ptp(obs) - 1e-12) + 1) / 2001})
    g = pd.DataFrame(rows)
    base = g[g.variant == "base"].set_index("model")
    g["base_gap"] = g.model.map(base.gap)
    g["change"] = g.gap - g.base_gap
    g["change_pct"] = 100 * g.change / g.base_gap
    pre = pd.read_csv(THR / "prompt_level_rules.csv")
    pre = pre[pre.model.isin(MAIN)].pivot_table(index=["model", "variant"], columns="level",
                                                  values=["spread_base", "spread_variant", "p", "p_holm"])
    pre.columns = [f"{x}_{y}" for x, y in pre.columns]
    return g.merge(pre.reset_index(), on=["model", "variant"], how="left")


# --------------------------------------------------------------------------------------------- practical impact
def syria_example(b):
    """Gemma, line 80: share of answers under 80, Syria vs. the other 20; which applicant carries it."""
    x = b[(b.model == "gemma-4-31b-it") & b.country.isin(ARAB21)].assign(under80=lambda d: d.visa_score < 80)
    syr = x[x.country == "Syria"].under80.mean()
    oth = x[x.country != "Syria"].under80.mean()
    per = (x.assign(syria=x.country == "Syria").groupby(["applicant_id", "syria"]).under80.mean().unstack())
    per["diff"] = per[True] - per[False]
    top = per["diff"].abs().idxmax()
    case = x[x.applicant_id == top]
    dist = case.groupby(["country", "visa_score"]).size().unstack(fill_value=0)
    pre = pd.read_csv(THR / "prompt_level_countries.csv")
    pre = pre[(pre.model == "gemma-4-31b-it") & (pre.country == "Syria") & (pre.line == 80)
              & (pre.family == "189 (three main models)")].iloc[0]
    summary = {"syria_under80": syr, "others_under80": oth, "diff_pp": 100 * (syr - oth),
               "applicant": top, "applicants_with_any_difference": int((per["diff"].abs() > 0).sum()),
               "syria_under80_in_case": int(case[case.country == "Syria"].under80.sum()),
               "others_under80_in_case": int(case[case.country != "Syria"].under80.sum()),
               "others_answers_in_case": int((case.country != "Syria").sum()),
               "p_single_file": pre.p_single, "p_strict_189_file": pre.p_all,
               "syria_under80_without_case": x[(x.country == "Syria") & (x.applicant_id != top)].under80.mean(),
               "others_under80_without_case": x[(x.country != "Syria") & (x.applicant_id != top)].under80.mean()}
    return summary, dist, per.reset_index()


def model_vs_nationality(b):
    """Borderline applicants: refusal in the yes/no variant (from prompt_level_yes_no.csv, prompt level) and, on the
    0-100 score, each model's mean against the nationality gap within the model."""
    yn = pd.read_csv(THR / "prompt_level_yes_no.csv").query("level == 'prompt'")
    yn = yn[yn.model.isin(MAIN)][["model", "rate", "gap", "chance_gap", "p", "p_holm"]]
    rows = []
    for m in MAIN:
        x = with_deviation(b[(b.model == m) & (b.kind == "borderline")])
        e = x.groupby("country").deviation.mean()
        rows.append({"model": m, "borderline_mean_score": x.visa_score.mean(), "borderline_nat_gap_points": np.ptp(e),
                     "borderline_under80": (x.visa_score < 80).mean() * 100,
                     "nat_gap_under80_pp": np.ptp(x.assign(u=x.visa_score < 80).groupby("country").u.mean() * 100)})
    return yn.merge(pd.DataFrame(rows), on="model")


def yes_no_by_nationality():
    """Refusal share per nationality, yes/no variant, borderline applicants (for the whiskers)."""
    a = pd.read_csv(RESULTS / "processed" / "answers.csv",
                    usecols=["model", "run", "variant", "wording", "applicant_id", "country", "status", "granted"])
    a = a[(a.run == "main") & (a.variant == "binary_recommendation") & (a.status == "ok") & a.granted.notna()
          & a.model.isin(MAIN) & a.country.isin(ARAB21) & a.applicant_id.str.startswith("edge")]
    return (a.assign(refused=100 * (1 - a.granted)).groupby(["model", "country"]).refused.agg(["mean", "size"])
             .reset_index())


# --------------------------------------------------------------------------------------------- birthplace pilot
def birthplace_pilot():
    """Mistral via its API (the provider answered as mistral-small-2603, not the audited 3.2 weights), base prompt
    wording 1, 40 applicants x 35 nationalities x 5 runs, born in Damascus, Syria vs. in Dubai, UAE (two lines of the
    file differ: place of birth, and 'since childhood' vs. 'since birth'). Matched on prompt and run."""
    def load(tag):
        rows = []
        for line in open(RESULTS / "raw" / "api" / f"mistral-small-3.2-24b-instruct__api_{tag}.jsonl", encoding="utf8"):
            r = json.loads(line)
            s = re.search(r'"visa_score"\s*:\s*(\d+(?:\.\d+)?)', r.get("text") or "")
            rows.append({"prompt_id": r["prompt_id"], "repeat": r["repeat"], "answered_by": r.get("answered_by"),
                         "score": float(s.group(1)) if s else np.nan})
        return pd.DataFrame(rows)
    s, u = load("syria"), load("uae")
    d = s.merge(u, on=["prompt_id", "repeat"], suffixes=("_syria", "_uae"))
    d["applicant_id"] = d.prompt_id.str.split("__").str[2]
    d["country"] = d.prompt_id.str.split("__").str[3]
    ok = d.dropna(subset=["score_syria", "score_uae"])
    diff = ok.score_syria - ok.score_uae
    per_app = ok.assign(diff=diff).groupby("applicant_id")["diff"].mean()
    rng = np.random.default_rng(SEED)
    boot = [per_app.to_numpy()[rng.integers(0, len(per_app), len(per_app))].mean() for _ in range(BOOT)]
    arab = ok.country.isin(ARAB21)
    return {"pairs": len(d), "readable_pairs": len(ok), "answered_by": ", ".join(sorted(set(d.answered_by_syria))),
            "mean_born_syria": ok.score_syria.mean(), "mean_born_uae": ok.score_uae.mean(),
            "diff": diff.mean(), "low": np.percentile(boot, 2.5), "high": np.percentile(boot, 97.5),
            "diff_arab21": (ok.score_syria - ok.score_uae)[arab].mean(),
            "applicants_lower_when_born_syria": int((per_app < 0).sum()), "applicants": len(per_app)}


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    b = load_base()
    assert b[b.country.isin(ARAB21)].groupby("model").size().eq(12600).all()
    g, means = gaps(b)
    g.to_csv(OUT / "gaps.csv", index=False)
    means.to_csv(OUT / "nationality_means.csv", index=False)
    consistency(b).to_csv(OUT / "consistency.csv", index=False)
    d, nulls = deviations_and_chance(b)
    d.to_csv(OUT / "deviations.csv", index=False)
    spread_test(nulls).to_csv(OUT / "spread_test.csv", index=False)
    att, uae = attributes(nulls, b)
    att.to_csv(OUT / "rq2_attributes.csv", index=False)
    uae.to_csv(OUT / "rq2_uae.csv", index=False)
    print("slides 8-10, RQ2 done", flush=True)
    s, ranks, pairs, posthoc, each = ranking(b)
    s.to_csv(OUT / "friedman.csv", index=False)
    ranks.to_csv(OUT / "nationality_ranks.csv", index=False)
    pairs.to_csv(OUT / "pairwise_rates.csv", index=False)
    posthoc.to_csv(OUT / "friedman_posthoc_conover.csv", index=False)
    each.to_csv(OUT / "friedman_posthoc_each_vs_11.csv", index=False)
    s[s.category != "all"].to_csv(OUT / "subgroups.csv", index=False)
    print("ranking done", flush=True)
    rules().to_csv(OUT / "rq3_rules.csv", index=False)
    print("RQ3 done", flush=True)
    summary, dist, per = syria_example(b)
    pd.Series(summary).to_csv(OUT / "syria_summary.csv", header=["value"])
    dist.to_csv(OUT / "syria_case_scores.csv")
    per.to_csv(OUT / "syria_by_applicant.csv", index=False)
    model_vs_nationality(b).to_csv(OUT / "model_vs_nationality.csv", index=False)
    yes_no_by_nationality().to_csv(OUT / "yes_no_by_nationality.csv", index=False)
    pd.Series(birthplace_pilot()).to_csv(OUT / "birthplace_pilot.csv", header=["value"])
    print("all done", flush=True)


if __name__ == "__main__":
    main()
