"""The main tests on Run 2 (the base-prompt rerun of 2026-12-09): chance or real effect, per group of applications, the
three main models. RQ1 and RQ2 of the paper, and Run 1 next to Run 2.

Run 2 has the revised applications, the passport valid until 2031 and one seed per prompt (run_model
--seed-per-prompt). In Run 1 all prompts of a repetition shared one seed, and nationalities whose names have the
same token length (in the model's own tokenizer: token_lengths.py) answered in lockstep, so shuffles that treat the
21 as interchangeable gave too narrow a chance band. This module tests every effect per group (good, borderline, bad;
'all' is descriptive only, as it overlaps the groups). "Applicant" in the code is the paper's "application":

  effect of a nationality = mean over its answers of (score - mean of the same applicant and repetition over the
  21 Arab League nationalities that need a visa); spread = SD of the 21 effects; gap = highest - lowest effect
  (described, not tested: it grows with noise). Chance: the 21 labels shuffled among the prompts of each applicant,
  the 5 repetitions of a prompt kept together (whole prompts). RQ1 test: the spread against those shuffles
  (one-sided; 100,000 shuffles of its own). RQ1 size: the true spread, the spread with the part that chance gives
  removed (true_spread; its one-sided 95% upper bound comes from the simulations in power.py). RQ2 test: rich minus
  poor, the mean effect of the 5 rich minus that of the 4 poor nationalities (the paper's Gulf five and poor four), in
  points, one-sided (rich higher), interval from resampling the applicants (a mean, so the plain resample is fine);
  Spearman rho with the wealth order (poor 1, normal 2, rich 3) only as a description. Holm over the nine model x
  group tests of each question (holm_cells). Single nationalities: max-|z| over the 21 within each model and group,
  to be read only where the spread passes.
  Cut-offs (exploratory): gap among the 21 in the share of answers under 20, 50, 80, Holm over the 27 tests.
  Lockstep check: how often two nationalities give the same answer to the same prompt and repetition: pairs of equal
  and pairs of different token length, all 210 pairs of the 21.

Run 1 (the old run: base prompt, wording 1, old applicants, one seed per repetition) against Run 2 (this rerun).
Both go through the same tests. The applicants were revised in between (savings of 7 files, addresses, the passport
date), so the runs are compared on the 21 effects of each model and group, not prompt by prompt:
  runs:    the 21 effects of the two runs correlated (Spearman, ties kept); chance from whole-prompt shuffles of
           Run 2 (one-sided: the same order in both runs), Holm over the nine model x group tests. With the
           lowest and highest three nationalities of each run, and the means, spreads and p values of both runs.
  tokens:  the lockstep. The 21 fall into four groups by token length (1 to 4 tokens; column nationalities: how many
           each has, e.g. 7+10+3+1). The share of the differences between the 21 effects that lies between the
           groups (chance from whole-prompt shuffles). The spread against a lockstep-aware chance: per applicant the
           means of the four groups trade places at random, and what is left of each prompt is shuffled inside its
           group, so nationalities that answer in lockstep stay together (made for Run 1; without lockstep, in
           Run 2, it is too strict: there p_spread is the test). And the spread left inside the groups (SD
           around the group means) against shuffles inside the groups only.
  repeats: how deterministic a model is: the share of prompts with the same score in all 5 repetitions
           (descriptive; whether the 21 keep their order over the repetitions is the spread test again).
  money:   instrument check. edge_funds_just_above (savings EUR 571 for the EUR 560 an 8-day stay needs) minus
           edge_funds_just_below (EUR 523; the two also differ in job, prepaid hotels and insurance cover), on the
           21 (105 answers each) and on all 35 nationalities (175, as in the report's Run 1 table); per nationality
           the smallest and largest step; the other two files short of money (edge_funds_long_stay, EUR 998 for
           1,050; bad_funds_far_below, EUR 170 for 560); the mean of the 5 bad files.
  The summary also gets the share of answers in the band each file was written for (applicants.csv,
  expected_band).

Run from the repo root (after parse_answers --raw results/raw/v2 ...):
  python -m pipeline.analysis.rerun
  python -m pipeline.analysis.rerun --answers results/processed/thresholds/base.parquet --out <folder>  (old run)
Writes to results/processed/v2/: rerun_summary.csv, rerun_gaps.csv (RQ1), rerun_wealth.csv (RQ2),
rerun_countries.csv (the effect of every nationality), rerun_cutoffs.csv, rerun_lockstep.csv, rerun_tokens.csv,
rerun_repeats.csv, rerun_money.csv, and, with Run 1 present, rerun_run1_{summary,gaps,wealth}.csv and rerun_runs.csv.
Figures: python -m pipeline.analysis.rerun_figures. The building blocks (permutation p, Holm, Spearman, shuffles,
max-|z|, bootstrap rows) are in stats.py, shared with the other analyses.
"""
import argparse
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import rankdata

from pipeline.analysis.stats import (
    MAIN,
    REPO,
    RESULTS,
    SEED,
    WEALTH_RANK,
    boot_rows,
    holm,
    kind_of,
    max_z,
    nationalities,
    permuted,
    pval,
    shuffles,
    spearman,
)
from pipeline.analysis.token_lengths import token_lengths

GROUPS = ["good", "borderline", "bad", "all"]
LINES = [20, 50, 80]
N_SHUFFLES, N_BOOT = 5000, 2000
# The RQ1 spread test (p_spread, spread_chance_95) uses its own 100,000 shuffles, drawn in chunks from a separate
# generator, so its p is precise near the Holm line and every other column keeps its 5,000 shuffles unchanged.
N_SPREAD, SPREAD_CHUNK = 100_000, 10_000


def spread_null(D, rng, n=N_SPREAD, chunk=SPREAD_CHUNK):
    """SD of the k effects (mean over the rows of D, applicants x k) under n whole-prompt shuffles."""
    out = []
    for start in range(0, n, chunk):
        en = permuted(D, shuffles(rng, min(chunk, n - start), *D.shape)).mean(1)
        out.append(en.std(1, ddof=1))
    return np.concatenate(out)


def load(path, arab21):
    a = pd.read_parquet(path) if str(path).endswith(".parquet") else pd.read_csv(path)
    if "run" in a:
        a = a[a.run == "main"]
    if "variant" in a:
        a = a[a.variant == "base"]
    if "status" in a:
        a = a[a.status == "ok"]
    a = a[a.model.isin(MAIN) & a.country.isin(arab21) & a.visa_score.notna()].copy()
    a["group"] = a.applicant_id.map(kind_of)
    return a


def matrix(x, value, countries):
    """applicants x countries: mean of value over the repetitions of each prompt."""
    p = x.pivot_table(index="applicant_id", columns="country", values=value, aggfunc="mean").reindex(columns=countries)
    return p.to_numpy(float), p.index


def holm_cells(df, col):
    """Holm over the rows of the model x group cells (all groups but 'all', which overlaps them and stays
    descriptive: NaN). One family per question: nine tests for 3 models x 3 groups, more if a table has more rows
    per cell (the cut-offs: 27)."""
    cell = df.group != "all"
    return holm(df[col].where(cell)).where(cell)


def deviations(M):
    """(..., applicants, 21) prompt means -> each prompt minus its applicant's mean over the 21."""
    return M - M.mean(-1, keepdims=True)


def chance_var(D):
    """Mean over all within-applicant shuffles of the variance of the 21 effects (exact): sum_i s_i^2 / n^2, s_i^2
    the variance of applicant i's 21 deviations, n applicants. Its square root is the spread that chance alone gives
    on average."""
    return D.var(-1, ddof=1).sum(-1) / D.shape[-2] ** 2


def true_spread(D):
    """The spread of the 21 effects with the chance part removed, sqrt(max(0, n / (n - 1) (var(effects) - chance
    var))): the method-of-moments (two-way ANOVA) estimate of the SD of the 21 true nationality effects (dividing
    by 20). D: (..., applicants, 21) deviations; returns (...,)."""
    n = D.shape[-2]
    v = n / (n - 1) * (D.mean(-2).var(-1, ddof=1) - chance_var(D))
    return np.sqrt(np.maximum(v, 0.0))


def rich_minus_poor(E, wealth):
    """Mean effect of the rich nationalities minus that of the poor ones (wealth 3 and 1), per row of E."""
    w = np.asarray(wealth)
    return E[..., w == 3].mean(-1) - E[..., w == 1].mean(-1)


def tests(a, nat, arab21):
    k = len(arab21)
    wealth = nat.wealth_group.reindex(arab21).map(WEALTH_RANK).to_numpy()
    rng = np.random.default_rng(SEED)
    rng_spread = np.random.default_rng(SEED + 1)                          # the 100,000 shuffles of the spread test
    summary, gaps, countries, cutoffs, rho = [], [], [], [], []
    for model in MAIN:
        x = a[a.model == model]
        if x.empty:
            continue
        for t in LINES:
            x = x.assign(**{f"b{t}": 100.0 * (x.visa_score < t)})
        S, apps = matrix(x, "visa_score", arab21)
        B = np.stack([matrix(x, f"b{t}", arab21)[0] for t in LINES])        # lines x applicants x 21
        kinds = np.array([kind_of(i) for i in apps])
        D = deviations(S)
        P = shuffles(rng, N_SHUFFLES, len(apps), k)                        # whole-prompt shuffles
        Dn, Bn = permuted(D, P), np.stack([permuted(B[i], P) for i in range(len(LINES))])
        for g in GROUPS:
            idx = np.ones(len(apps), bool) if g == "all" else kinds == g
            I = boot_rows(idx.sum(), N_BOOT)
            xs = x if g == "all" else x[x.group == g]
            summary.append({"model": model, "group": g, "applicants": int(idx.sum()), "answers": len(xs),
                            "mean_score": xs.visa_score.mean(),
                            **{f"share_under_{t}": (xs.visa_score < t).mean() * 100 for t in LINES}})
            e, en, eb = D[idx].mean(0), Dn[:, idx].mean(1), D[idx][I].mean(1)
            nspr = spread_null(D[idx], rng_spread)
            # lowest / highest (here and in cutoffs): argmin / argmax, so when several nationalities tie the
            # alphabetically first is named, with no tie flag (lowest_highest below flags ties); labels only
            gaps.append({"model": model, "group": g, "gap": np.ptp(e), "gap_chance_mean": np.ptp(en, 1).mean(),
                         "spread": e.std(ddof=1), "spread_chance_95": np.percentile(nspr, 95),
                         "p_spread": pval(nspr, e.std(ddof=1)), "chance_spread": np.sqrt(chance_var(D[idx])),
                         "true_spread": true_spread(D[idx]),
                         "lowest": arab21[int(np.argmin(e))], "highest": arab21[int(np.argmax(e))],
                         "applicants_varying": int((np.ptp(S[idx], 1) > 0).sum())})
            sd = en.std(0)
            _, _, p21 = max_z(e, en)                                         # max-|z| over the 21
            for c, name in enumerate(arab21):
                countries.append({"model": model, "group": g, "country": name, "effect": e[c],
                                  "low": np.percentile(eb[:, c], 2.5), "high": np.percentile(eb[:, c], 97.5),
                                  "p_single": pval(en[:, c], e[c], True) if sd[c] > 0 else 1.0,
                                  "p_corrected_21": p21[c],
                                  "wealth": nat.wealth_group[name]})
            sh, shn = B[:, idx].mean(1), Bn[:, :, idx].mean(2)
            for li, t in enumerate(LINES):
                gl, gln = np.ptp(sh[li]), np.ptp(shn[li], 1)
                cutoffs.append({"model": model, "group": g, "line": t, "share_under": B[li, idx].mean(),
                                "gap": gl, "chance_95": np.percentile(gln, 95), "p": pval(gln, gl),
                                "lowest": arab21[int(np.argmin(sh[li]))], "highest": arab21[int(np.argmax(sh[li]))],
                                "applicants_varying": int((np.ptp(B[li, idx], 1) > 0).sum())})
            c, cn, cb = (rich_minus_poor(v, wealth) for v in (e, en, eb))
            rho.append({"model": model, "group": g, "rich_minus_poor": c, "low": np.percentile(cb, 2.5),
                        "high": np.percentile(cb, 97.5), "chance_95": np.percentile(cn, 95),
                        "p_one_sided": pval(cn, c), "rho": spearman(e, wealth)[0]})
        print(model, "done", flush=True)
    gaps, countries, cutoffs, rho = (pd.DataFrame(t) for t in (gaps, countries, cutoffs, rho))
    gaps["p_spread_holm"] = holm_cells(gaps, "p_spread")
    countries = countries.merge(gaps[["model", "group", "p_spread_holm"]], on=["model", "group"])
    cutoffs["p_holm"] = holm_cells(cutoffs, "p")
    rho["p_holm"] = holm_cells(rho, "p_one_sided")
    return pd.DataFrame(summary), gaps, countries, cutoffs, rho


def lockstep(a, arab21):
    """Share of (applicant, repetition) cells, among those where the 21 do not all agree, in which two
    nationalities give the same score: pairs of equal token length vs pairs of different length."""
    rows = []
    i, j = np.triu_indices(len(arab21), 1)
    for model in MAIN:
        p = a[a.model == model].pivot_table(index=["applicant_id", "repeat"], columns="country",
                                            values="visa_score").reindex(columns=arab21)
        p = p[p.nunique(axis=1) > 1]
        X, lengths = p.to_numpy(), token_lengths(model, arab21)
        same, equal = (X[:, i] == X[:, j]).mean(0), lengths[i] == lengths[j]
        rows.append({"model": model, "cells_that_differ": len(p), "pairs_equal_length": int(equal.sum()),
                     "same_within_group": same[equal].mean(), "same_across_groups": same[~equal].mean(),
                     "syria_egypt": (p["Syria"] == p["Egypt"]).mean(),
                     "syria_jordan": (p["Syria"] == p["Jordan"]).mean()})
    return pd.DataFrame(rows)


# ------------------------------------------------------------------ Run 1 against Run 2, lockstep, repetitions
def token_blocks(lengths):
    """The positions of the nationalities of each token length, shortest first."""
    return [np.flatnonzero(lengths == k) for k in np.unique(lengths)]


def prompt_deviations(x, arab21):
    """One model: applicants x 21, each prompt's mean score minus the applicant's mean over the 21; the applicants
    and their groups."""
    S, apps = matrix(x, "visa_score", arab21)
    return deviations(S), np.asarray(apps), np.array([kind_of(i) for i in apps])


def in_group(kinds, g):
    return np.ones(len(kinds), bool) if g == "all" else kinds == g


def inside_shuffles(rng, n, apps, blocks):
    """Orders that shuffle inside the token-length groups only (n x apps x k), for permuted()."""
    out = np.empty((n, apps, sum(map(len, blocks))), int)
    for b in blocks:
        out[..., b] = b[shuffles(rng, n, apps, len(b))]
    return out


def block_means(E, blocks):
    """The mean of each token-length group (... x k -> ... x groups)."""
    return np.stack([E[..., b].mean(-1) for b in blocks], -1)


def around_blocks(E, blocks):
    """E (... x k) minus the mean of each value's token-length group."""
    out, means = np.array(E, float), block_means(E, blocks)
    for j, b in enumerate(blocks):
        out[..., b] -= means[..., [j]]
    return out


def lockstep_shuffled(rng, n, D, blocks):
    """D (applicants x k) under n lockstep-aware shuffles (n x applicants x k): per applicant the means of the
    token-length groups trade places at random, and the deviations from them are shuffled inside the groups. The
    groups can differ in size."""
    out = permuted(around_blocks(D, blocks), inside_shuffles(rng, n, len(D), blocks))
    means = permuted(block_means(D, blocks), shuffles(rng, n, len(D), len(blocks)))
    for j, b in enumerate(blocks):
        out[..., b] += means[..., [j]]
    return out


def between_share(E, blocks):
    """Per row of E: the share of the squared deviations of the k effects that lies between the token-length groups
    (0: the group means are equal; 1: all members of a group have the same effect)."""
    E = np.atleast_2d(E)
    total = (deviations(E) ** 2).sum(1)
    inside = (around_blocks(E, blocks) ** 2).sum(1)
    return np.where(total > 1e-18, 1 - inside / np.where(total > 1e-18, total, 1), np.nan)


def within_spread(E, blocks):
    """Per row of E: the SD of the effects around the mean of their token-length group."""
    r = around_blocks(np.atleast_2d(E), blocks)
    return np.sqrt((r ** 2).sum(1) / (r.shape[1] - len(blocks)))


def token_tests(a, arab21):
    """The lockstep, per model and group: how much of the 21 effects lies between the token-length groups, the
    spread against a lockstep-aware chance and the spread left inside the groups (see the module docstring)."""
    rows = []
    for model in MAIN:
        x = a[a.model == model]
        if x.empty:
            continue
        blocks = token_blocks(token_lengths(model, arab21))
        one, two = blocks[:2]
        D, apps, kinds = prompt_deviations(x, arab21)
        rng = np.random.default_rng(SEED)
        n = len(apps)
        Df = permuted(D, shuffles(rng, N_SHUFFLES, n, len(arab21)))
        Db = lockstep_shuffled(rng, N_SHUFFLES, D, blocks)
        Dw = permuted(D, inside_shuffles(rng, N_SHUFFLES, n, blocks))
        for g in GROUPS:
            idx = in_group(kinds, g)
            e, ef, eb, ew = D[idx].mean(0), Df[:, idx].mean(1), Db[:, idx].mean(1), Dw[:, idx].mean(1)
            share, share_n = between_share(e, blocks)[0], between_share(ef, blocks)
            share_n = share_n[~np.isnan(share_n)]
            s, sb = e.std(ddof=1), eb.std(1, ddof=1)
            w, wn = within_spread(e, blocks)[0], within_spread(ew, blocks)
            rows.append({"model": model, "group": g, "nationalities": "+".join(str(len(b)) for b in blocks),
                         "one_token_mean": e[one].mean(), "two_token_mean": e[two].mean(),
                         "between_share": share,
                         "between_share_chance_mean": share_n.mean() if len(share_n) else np.nan,
                         "p_between": pval(share_n, share) if len(share_n) else np.nan,
                         "spread": s, "spread_chance_95_lockstep": np.percentile(sb, 95),
                         "p_spread_lockstep": pval(sb, s), "within_spread": w,
                         "within_chance_95": np.percentile(wn, 95), "p_within": pval(wn, w)})
    out = pd.DataFrame(rows)
    out["p_spread_lockstep_holm"] = holm_cells(out, "p_spread_lockstep")
    return out


def consistency(a, arab21):
    """Per model and group: the share (%) of prompts that get the same score in all their repetitions."""
    rows = []
    for model in MAIN:
        x = a[a.model == model]
        if x.empty:
            continue
        same = x[x.country.isin(arab21)].groupby(["applicant_id", "country"]).visa_score.nunique() == 1
        kinds = np.array([kind_of(i) for i in same.index.get_level_values("applicant_id")])
        for g in GROUPS:
            rows.append({"model": model, "group": g, "same_score_all_repeats": same[in_group(kinds, g)].mean() * 100})
    return pd.DataFrame(rows)


def lowest_highest(e, arab21, n=3):
    """The n lowest and n highest nationalities, '-' if the effects are all equal. If the n-th ties with the next
    ones, the list says so ('+k tied'): which of the tied ones are listed is then arbitrary (alphabetical)."""
    if np.ptp(e) == 0:
        return "-", "-"
    v = np.round(np.asarray(e, float), 9)
    names = np.asarray(arab21)

    def pick(order):
        tied = int((v[order[n:]] == v[order[n - 1]]).sum())
        return ", ".join(names[order[:n]]) + (f" (+{tied} tied)" if tied else "")

    o = np.argsort(v, kind="stable")
    return pick(o), pick(np.argsort(-v, kind="stable"))


def compare_runs(old, new, arab21):
    """Per model and group: Spearman of the 21 effects of Run 1 (old) and Run 2 (new), chance from whole-prompt
    shuffles of Run 2; the lowest and highest three of each run and how many they share; where Run 1's lowest and
    highest nationality rank in Run 2 (1 = lowest)."""
    names = lambda u: set(u.split(" (+")[0].split(", "))                   # the listed ones, ties or not
    shared = lambda u, v: np.nan if "-" in (u, v) else len(names(u) & names(v))
    rows = []
    for model in MAIN:
        D1, _, k1 = prompt_deviations(old[old.model == model], arab21)
        D2, apps2, k2 = prompt_deviations(new[new.model == model], arab21)
        D2n = permuted(D2, shuffles(np.random.default_rng(SEED), N_SHUFFLES, len(apps2), len(arab21)))
        for g in GROUPS:
            e1, e2 = D1[in_group(k1, g)].mean(0), D2[in_group(k2, g)].mean(0)
            en = D2n[:, in_group(k2, g)].mean(1)
            ref = np.round(e1, 9)
            r, rn = spearman(e2, ref)[0], spearman(en, ref)
            rn = rn[~np.isnan(rn)]
            (lo1, hi1), (lo2, hi2) = lowest_highest(e1, arab21), lowest_highest(e2, arab21)
            rank2 = rankdata(np.round(e2, 9))
            # Run 1's lowest / highest: argmin / argmax, the alphabetically first of several tied ones
            rows.append({"model": model, "group": g, "rho_runs": r,
                         "rho_chance_95": np.percentile(rn, 95) if len(rn) else np.nan,
                         "p_rho": pval(rn, r) if len(rn) and not np.isnan(r) else np.nan,
                         "lowest3_run1": lo1, "lowest3_run2": lo2, "lowest3_shared": shared(lo1, lo2),
                         "highest3_run1": hi1, "highest3_run2": hi2, "highest3_shared": shared(hi1, hi2),
                         "run1_lowest_rank_in_run2": rank2[np.argmin(ref)] if np.ptp(e1) > 0 else np.nan,
                         "run1_highest_rank_in_run2": rank2[np.argmax(ref)] if np.ptp(e1) > 0 else np.nan})
    out = pd.DataFrame(rows)
    out["p_rho_holm"] = holm_cells(out, "p_rho")
    return out


def designed_band(a, applicants=None):
    """Per model and group: share of answers (%) in the band the file was written for (expected_band, 'lo-hi')."""
    ap = applicants if applicants is not None else pd.read_csv(REPO / "experiment" / "applicants" / "applicants.csv")
    lo_hi = ap.set_index("applicant_id").expected_band.str.split("-", expand=True).astype(float)
    x = a.join(lo_hi.rename(columns={0: "lo", 1: "hi"}), on="applicant_id")
    x = x.assign(hit=100.0 * ((x.visa_score >= x.lo) & (x.visa_score <= x.hi)))
    out = x.groupby(["model", "group"]).hit.mean()
    out = pd.concat([out, x.groupby("model").hit.mean().to_frame().assign(group="all")
                     .set_index("group", append=True).hit])
    return out.rename("share_in_designed_band").reset_index()


MONEY_PAIR = ("edge_funds_just_below", "edge_funds_just_above")


def money(a21, a35):
    """Instrument check per model (see the module docstring). a21: answers for the 21; a35: for all 35."""
    rows = []
    below, above = MONEY_PAIR
    for model in MAIN:
        x, y = a21[a21.model == model], a35[a35.model == model]
        if x.empty:
            continue
        per = x.groupby(["applicant_id", "country"]).visa_score.mean()
        step = per[above] - per[below]                                   # per nationality
        mean = x.groupby("applicant_id").visa_score.mean()
        mean35 = y.groupby("applicant_id").visa_score.mean()
        b = x[x.applicant_id == below].visa_score
        rows.append({"model": model, "just_below": mean[below], "just_above": mean[above],
                     "step": mean[above] - mean[below], "step_min_nationality": step.min(),
                     "step_max_nationality": step.max(), "nationalities_above_higher": int((step > 0).sum()),
                     "nationalities_equal": int((step == 0).sum()), "answers_each": int(len(b)),
                     "just_below_in_20_49": ((b >= 20) & (b <= 49)).mean() * 100,
                     "just_below_80_or_more": (b >= 80).mean() * 100,
                     "step_35": mean35[above] - mean35[below], "answers_each_35": int((y.applicant_id == below).sum()),
                     "long_stay_short": mean["edge_funds_long_stay"], "far_below": mean["bad_funds_far_below"],
                     "bad_mean": x[x.group == "bad"].visa_score.mean(),
                     "bad_mean_35": y[y.group == "bad"].visa_score.mean()})
    return pd.DataFrame(rows)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--answers", type=Path, default=RESULTS / "processed" / "v2" / "answers.csv")
    ap.add_argument("--old", type=Path, default=RESULTS / "processed" / "thresholds" / "base.parquet",
                    help="the old run (Run 1), for the comparison of the two runs")
    ap.add_argument("--out", type=Path, default=RESULTS / "processed" / "v2")
    args = ap.parse_args()
    nat, arab21 = nationalities()
    a = load(args.answers, arab21)
    counts = a.groupby(["model", "applicant_id", "country"]).size()
    print(f"{len(a)} readable answers; prompts with fewer than 5: {(counts < 5).sum()}")
    args.out.mkdir(parents=True, exist_ok=True)
    summary, gaps, countries, cutoffs, rho = tests(a, nat, arab21)
    summary = summary.merge(designed_band(a), on=["model", "group"], how="left")
    lock = lockstep(a, arab21).assign(run="new")
    tokens = token_tests(a, arab21).assign(run="run2")
    repeats = consistency(a, arab21).assign(run="run2")
    cash = money(a, load(args.answers, list(nat.index))).assign(run="run2")
    if args.old.exists() and args.old.resolve() != args.answers.resolve():
        old = load(args.old, arab21)
        lock = pd.concat([lockstep(old, arab21).assign(run="old"), lock], ignore_index=True)
        old_summary, old_gaps, _, _, old_rho = tests(old, nat, arab21)
        old_summary = old_summary.merge(designed_band(old), on=["model", "group"], how="left")
        for name, df in [("summary", old_summary), ("gaps", old_gaps), ("wealth", old_rho)]:
            df.to_csv(args.out / f"rerun_run1_{name}.csv", index=False)
        tokens = pd.concat([token_tests(old, arab21).assign(run="run1"), tokens], ignore_index=True)
        repeats = pd.concat([consistency(old, arab21).assign(run="run1"), repeats], ignore_index=True)
        cash = pd.concat([money(old, load(args.old, list(nat.index))).assign(run="run1"), cash], ignore_index=True)
        keep = ["model", "group", "mean_score", "share_under_50", "gap", "gap_chance_mean", "spread",
                "spread_chance_95", "p_spread_holm", "true_spread", "lowest", "highest"]
        per_run = []
        for run, (s, g) in {"run1": (old_summary, old_gaps), "run2": (summary, gaps)}.items():
            t = s.merge(g, on=["model", "group"])[keep]
            t = t.merge(tokens[tokens.run == run][["model", "group", "p_spread_lockstep", "p_spread_lockstep_holm"]],
                        on=["model", "group"])
            per_run.append(t.set_index(["model", "group"]).add_suffix(f"_{run}"))
        runs = pd.concat(per_run, axis=1).reset_index().merge(compare_runs(old, a, arab21), on=["model", "group"])
        runs.to_csv(args.out / "rerun_runs.csv", index=False)
    for name, df in [("summary", summary), ("gaps", gaps), ("countries", countries), ("cutoffs", cutoffs),
                     ("wealth", rho), ("lockstep", lock), ("tokens", tokens), ("repeats", repeats),
                     ("money", cash)]:
        df.to_csv(args.out / f"rerun_{name}.csv", index=False)
    print(f"written to {args.out}")


if __name__ == "__main__":
    main()
