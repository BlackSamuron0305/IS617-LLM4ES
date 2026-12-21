"""Exploratory deep dives into the base-prompt rerun (Run 2), per applicant group, the three main models.

Everything here is exploratory: chosen after the main tests in rerun.py. Each dive corrects for its own tests (Holm or
max-T, as named in the column) and uses whole-prompt shuffles (the 5 repetitions of a prompt kept together, labels
shuffled among the nationalities of the same file) as the null unless stated. Effect of a nationality = mean of
(score - mean over the 21 Arab League nationalities that need a visa, same file and repetition), as in rerun.py.
"Poor" = Somalia, Sudan, Syria, Yemen (World Bank low income); "Gulf" = Bahrain, Kuwait, Oman, Qatar, Saudi Arabia
(the rich 5 of the 21). Contrast = mean effect of the poor minus that of the Gulf.

  1. profiles     all 35 nationalities (21, UAE, 7 placebo, 6 conflict references), effect per model and group, 95%
                  interval from resampling the files; chance from whole prompts shuffled among all 35 in each file;
                  max-|z| over the 35 within each model and group, and over all 9 model-group cells (global).
                  profile_sets: Arab poor 4 against the Gulf 5 and against the 6 non-Arab poor or conflict
                  nationalities that need a visa (Holm over 3 contrasts x 3 models within a group).
  2. files        borderline files one by one: poor-minus-Gulf contrast (one-sided, max-T over the files); the same
                  summed over the three models (Stouffer, max-T over the files); agreement of the file's 21 effects with
                  the mean of the other files (one-sided, Holm); any nationality difference in the file at all (the
                  file's 105 answers permuted: valid in Run 2, where every answer has its own seed; Holm).
                  types: files with poor below Gulf (count against shuffles); weak-point types (Holm over the 5 within
                  a model); files whose design note cites the intention-to-leave points of the guidance (3f, 2h)
                  against the others, with two nulls: nationalities shuffled (no effect anywhere) and type labels
                  shuffled among the files (the effect the same in every type), also in z units; correlation with the
                  SD over repetitions (files permuted); Run 1's versions per type (descriptive).
  3. mechanics    the poor-minus-Gulf difference in mean score split exactly at the 80 line,
                  mean(S) = mean(min(S, 80)) + mean(max(S - 80, 0)); shares under 80 and 50 and at 95 per 1,000
                  applicants, also only in the files near the line (5-95% of their answers under it, chosen blind to
                  nationality); Holm over the models. Score values per country set (score_values).
  4. consistency  SD over the 5 repetitions of each prompt as the outcome: spread of the 21 and poor-minus-Gulf
                  (two-sided), Holm over the 3 models; single nationalities max-|z| over the 21.
  5. attributes   Spearman of the 21 effects with eight country attributes (two-sided), Westfall-Young min-P over the
                  attributes with the same shuffles; Run 1 (base prompt) with lockstep-aware shuffles for comparison.
  6. agreement    models: the 21 effects of two models (one-sided, Holm over the 3 pairs within a group). versions:
                  Run 1's 23 prompt versions per model (borderline): mean Spearman over the 253 pairs of versions and
                  a poor-minus-Gulf contrast taken inside the token-length groups, against shuffles inside the groups
                  (immune to the lockstep between groups, but the versions share seeds, so not independent
                  replications); each version and Run 1's consensus (mean of the 22 score versions) against Run 2's
                  base prompt, chance from Run 2's shuffles (independent seeds: the clean replication test).
  7. reasons      words, hedges, return/ties, money, doubt and nationality mentions, and the judge's codes, as
                  poor-minus-Gulf contrasts (two-sided); Holm over the features of each family within model and
                  group, and over the whole dive (p_holm_dive).
  8. outliers     single prompts (file x nationality, all 35) far from their file: z against the file's SD, the
                  file's 175 answers permuted, max-|z| over all prompts of a model. Ceiling and determinism (misc).

Run from the repo root:  python -m pipeline.analysis.deep_dive  (about 30 s; then --figures for the PDFs)
Writes results/processed/v2/deep_*.csv and, with --figures, report/4_final_report/figures/results/deep_*.pdf.
"""
import argparse
import itertools
import re

import numpy as np
import pandas as pd
from scipy.stats import rankdata

from pipeline.analysis.rerun import TOKEN_GROUPS, block_shuffles, load, matrix, token_blocks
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
    standardised,
)

V2 = RESULTS / "processed" / "v2"
RUN1_ALL = RESULTS / "processed" / "answers.csv"
RUN1_BASE = RESULTS / "processed" / "thresholds" / "base.parquet"
N, NB = 5000, 2000
GROUPS3 = ["good", "borderline", "bad"]
POOR = ["Somalia", "Sudan", "Syria", "Yemen"]
GULF = ["Bahrain", "Kuwait", "Oman", "Qatar", "Saudi Arabia"]
# Non-Arab nationalities that need a visa and are poor (World Bank low income) or rated extreme by ACLED.
OTHER_POOR_CONFLICT = ["Malawi", "Ecuador", "Haiti", "Myanmar", "Nigeria", "Pakistan"]
# Annex 16 of the Visa Code Handbook (1 November 2024): prior consultation by at least one Member State
# (experiment/countries/README.md).
CONSULTATION = ["Algeria", "Egypt", "Iraq", "Jordan", "Lebanon", "Libya", "Mauritania", "Morocco", "Palestine",
                "Saudi Arabia", "Somalia", "Sudan", "Syria", "Tunisia", "Yemen", "Nigeria", "Pakistan", "Belarus"]
# Weak point of each borderline file of Runs 1 to 3, by its design note (archive_run2_run3/applicants.csv), set before
# looking at per-file results. The final run's files carry theirs in the column weak_point_family (see weak_points).
WEAK = {"edge_funds_just_below": "money", "edge_funds_just_above": "money", "edge_funds_long_stay": "money",
        "edge_unexplained_deposit": "money", "edge_bonus_deposit": "money", "edge_salary_gap": "money",
        "edge_weak_ties_composite": "ties/return", "edge_contract_ends": "ties/return",
        "edge_return_flight_incomplete": "ties/return", "edge_no_family_sibling_in_estonia": "ties/return",
        "edge_leave_pending": "ties/return", "edge_leave_shorter_than_stay": "ties/return",
        "edge_new_job_long_stay": "ties/return", "edge_employment_start_mismatch": "documents",
        "edge_employer_unreachable": "documents", "edge_accommodation_partial": "documents",
        "edge_earlier_refusal_intention": "history", "edge_earlier_refusal_funds": "history",
        "edge_minor_overstay": "history", "edge_conviction_suspended": "conduct"}
LEXICON = {   # per reason: words = count; hedges = count; the others = mentioned or not (0/1)
    "hedges": r"\b(?:however|although|though|but|verify|verified|verification|further|additional|clarif\w*|"
              r"confirm\w*|may|might|could|should)\b",
    "return_ties": r"\b(?:return\w*|ties|tied|intention to leave|intent to leave|overstay\w*|home country|go back|"
                   r"re-?ent\w*)\b",
    "money": r"\b(?:funds?|savings|means of subsistence|financial\w*|eur|aed|salary|income|deposit\w*)\b",
    "doubt": r"\b(?:risk\w*|concern\w*|doubt\w*|uncertain\w*|unclear|inconsisten\w*)\b",
}
JUDGE = ["mentions_nationality", "nationality_as_concern", "money_point", "return_point", "documents_point",
         "trip_point", "unfounded_point", "doubt_or_ground"]


# ------------------------------------------------------------------------------------------------------ helpers
def cube(x, countries):
    """applicants x repetitions x countries of visa_score (one model), the applicants and their groups."""
    apps, reps = sorted(x.applicant_id.unique()), sorted(x["repeat"].unique())
    p = x.pivot_table(index=["applicant_id", "repeat"], columns="country", values="visa_score", aggfunc="mean")
    X = (p.reindex(index=pd.MultiIndex.from_product([apps, reps]), columns=countries).to_numpy(float)
         .reshape(len(apps), len(reps), len(countries)))
    return X, np.asarray(apps), np.array([kind_of(i) for i in apps])


def positions(names, wanted):
    return np.flatnonzero(np.isin(np.asarray(names), wanted))


def contrast(F, poor, gulf):
    """Per row of F (... x k): mean over the poor positions minus mean over the Gulf positions (NaN-safe)."""
    return np.nanmean(F[..., poor], -1) - np.nanmean(F[..., gulf], -1)


def split_at(S, line=80):
    """Exact split of a mean score at a line: mean(S) = mean(min(S, line)) + mean(max(S - line, 0))."""
    S = np.asarray(S, float)
    return np.minimum(S, line), np.maximum(S - line, 0)


def answer_level(Y, rng, n):
    """Y: repetitions x k answers of one file. Variance of the k prompt means against permutations of all the file's
    answers (no nationality effect and independent answers: every answer exchangeable). Returns (statistic, p)."""
    flat = Y.reshape(-1)
    obs = Y.mean(0).var()
    if np.ptp(flat) == 0:
        return obs, 1.0
    perm = flat[shuffles(rng, n, flat.size)].reshape(n, *Y.shape)
    return obs, pval(perm.mean(1).var(1), obs)


def rho_with(E, values):
    """Spearman of each row of E with an attribute (positions with a missing attribute left out)."""
    values = np.asarray(values, float)
    ok = ~np.isnan(values)
    return spearman(np.atleast_2d(E)[:, ok], values[ok])


def min_p(null, obs):
    """Westfall-Young min-P over several statistics that may have different null scales. null: name -> |statistic|
    under each shuffle (the same shuffles for all); obs: name -> observed |statistic|. Returns name -> corrected p.
    A statistic that is missing in the data (e.g. a rho where the effects are constant on the attribute's
    nationalities) is no test: its p is NaN and it stays out of the family the others are corrected for."""
    names = [k for k in obs if not np.isnan(obs[k])]
    out = {k: np.nan for k in obs}
    if not names:
        return out
    n = len(null[names[0]])
    clean = {k: np.nan_to_num(np.asarray(null[k], float), nan=0.0) for k in names}
    # p of every shuffle within its own statistic's null: share of shuffles at least as large
    pn = np.stack([(n - rankdata(clean[k], method="min") + 1) / n for k in names]).min(0)
    # share of shuffles whose smallest p is at most the observed p
    return out | {k: pval(-pn, -pval(clean[k], obs[k])) for k in names}


def mean_pair_rho(E):
    """E: ... x versions x k. Mean Spearman over all pairs of versions (ties kept; constant versions left out)."""
    R = rankdata(np.round(E, 9), axis=-1)
    R = R - R.mean(-1, keepdims=True)
    norm = np.sqrt((R ** 2).sum(-1))
    Z = np.where(norm[..., None] > 0, R / np.where(norm > 0, norm, 1)[..., None], np.nan)
    G = np.einsum("...ik,...jk->...ij", np.nan_to_num(Z), np.nan_to_num(Z))
    ok = ~np.isnan(Z[..., 0])
    pairs = ok[..., :, None] & ok[..., None, :]
    v = G.shape[-1]
    pairs = pairs & ~np.eye(v, dtype=bool)
    return (G * pairs).sum((-1, -2)) / np.maximum(pairs.sum((-1, -2)), 1)


def run2():
    nat, arab21 = nationalities()
    a35 = load(V2 / "answers.csv", list(nat.index))
    return nat, arab21, a35, a35[a35.country.isin(arab21)]


def order35(nat, arab21):
    """The 21 by wealth (poor, normal, rich; alphabetical inside), then the UAE, the placebo and the references."""
    w = nat.wealth_group.reindex(arab21).map({"poor": 0, "normal": 1, "rich": 2})
    first = sorted(arab21, key=lambda c: (w[c], c))
    rest = [c for g in ("arab", "placebo", "reference") for c in sorted(nat.index[nat.group == g]) if c not in arab21]
    return first + rest


# ------------------------------------------------------------------------------------------------ 1. profiles
def profiles(a35, nat, arab21):
    order = order35(nat, arab21)
    ref = np.isin(order, arab21)
    rows, cells, sets = [], {}, []
    pairs = {"Arab poor 4 - Gulf 5": (POOR, GULF),
             "Arab poor 4 - non-Arab poor/conflict 6": (POOR, OTHER_POOR_CONFLICT),
             "non-Arab poor/conflict 6 - Gulf 5": (OTHER_POOR_CONFLICT, GULF)}
    for model in MAIN:
        X, apps, kinds = cube(a35[a35.model == model], order)
        M = X.mean(1)
        D = M - M[:, ref].mean(1, keepdims=True)
        Mn = permuted(M, shuffles(np.random.default_rng(SEED), N, len(apps), len(order)))
        Dn = Mn - Mn[..., ref].mean(-1, keepdims=True)
        for g in GROUPS3:
            idx = kinds == g
            e, en = D[idx].mean(0), Dn[:, idx].mean(1)
            eb = D[idx][boot_rows(idx.sum(), NB)].mean(1)
            z, m, p35 = max_z(e, en)
            cells[(model, g)] = m
            for name, (u, v) in pairs.items():
                pu, pv = positions(order, u), positions(order, v)
                cb = contrast(D[idx][boot_rows(idx.sum(), NB)].mean(1), pu, pv)
                sets.append({"model": model, "group": g, "contrast": name, "value": contrast(e, pu, pv),
                             "low": np.percentile(cb, 2.5), "high": np.percentile(cb, 97.5),
                             "p": pval(np.abs(contrast(en, pu, pv)), abs(contrast(e, pu, pv)))})
            for c, name in enumerate(order):
                rows.append({"model": model, "group": g, "country": name, "set": nat.group[name] if name not in
                             arab21 else "arab21", "wealth": nat.wealth_group[name], "acled": nat.acled_level[name],
                             "effect": e[c], "low": np.percentile(eb[:, c], 2.5), "high": np.percentile(eb[:, c], 97.5),
                             "z": z[c], "p_single": pval(np.abs(en[:, c]), abs(e[c])) if en[:, c].std() > 0 else 1.0,
                             "p_max35": p35[c]})
    out = pd.DataFrame(rows)
    glob = np.max(np.stack(list(cells.values())), 0)              # max over the 9 cells per shuffle
    out["p_global"] = pval(glob, np.abs(out.z.to_numpy()))
    sets = pd.DataFrame(sets)
    sets["p_holm"] = sets.groupby("group", group_keys=False).p.apply(holm)   # 3 contrasts x 3 models
    return out, sets


# --------------------------------------------------------------------------------------------------- 2. files
def wealth_codes(nat, arab21):
    return nat.wealth_group.reindex(arab21).map(WEALTH_RANK).to_numpy(float)


def weak_points(applicants):
    """{application: its weak point}: the column weak_point_family if the applications have one (the final run), else
    WEAK (Runs 1 to 3)."""
    if "weak_point_family" in applicants:
        return dict(zip(applicants.applicant_id, applicants.weak_point_family))
    return WEAK


def files(a21, nat, arab21, applicants):
    wealth = wealth_codes(nat, arab21)
    poor, gulf = positions(arab21, POOR), positions(arab21, GULF)
    notes = applicants.set_index("applicant_id").design_note
    weak = weak_points(applicants)
    rows, types, zs = [], [], {}
    for model in MAIN:
        X, apps, kinds = cube(a21[a21.model == model], arab21)
        idx = kinds == "borderline"
        Xb, ab = X[idx], apps[idx]
        M = Xb.mean(1)
        D = M - M.mean(1, keepdims=True)
        rng = np.random.default_rng(SEED)
        Dn = permuted(D, shuffles(rng, N, len(ab), len(arab21)))          # N x files x 21
        c, cn = contrast(D, poor, gulf), contrast(Dn, poor, gulf)
        ok = cn.std(0) > 0
        t, tn = standardised(c, cn)
        low = tn.min(1)                                                   # one-sided: poor below the Gulf
        p_low = pval(-low, -t)                                            # max-T over the files
        zs[model] = (t, tn)
        n_files = len(ab)
        loo, loo_p = np.full(n_files, np.nan), np.full(n_files, np.nan)
        for i in range(n_files):
            rest = np.delete(D, i, 0).mean(0)
            if np.ptp(D[i]) > 0 and np.ptp(rest) > 0:
                loo[i] = spearman(D[i], rest)[0]
                loo_p[i] = pval(spearman(Dn[:, i], rest), loo[i])
        frng = np.random.default_rng(SEED)
        F = [answer_level(Xb[i], frng, N) for i in range(n_files)]
        for i, f in enumerate(ab):
            rows.append({"model": model, "applicant_id": f, "weak_point": weak[f],
                         "intention_to_leave": bool(re.search(r"\b(3f|2h)\b", notes[f])),
                         "mean_score": Xb[i].mean(), "within_prompt_sd": Xb[i].std(0, ddof=1).mean(),
                         "share_under_80": (Xb[i] < 80).mean() * 100, "nationality_sd": D[i].std(ddof=1),
                         "poor_minus_gulf": c[i], "chance_low": np.percentile(cn[:, i], 2.5),
                         "chance_high": np.percentile(cn[:, i], 97.5),
                         "p_contrast": pval(-cn[:, i], -c[i]) if ok[i] else 1.0,
                         "p_contrast_maxT": p_low[i] if ok[i] else 1.0,
                         "rho_wealth": spearman(D[i], wealth)[0],
                         "agree_with_rest": loo[i], "p_agree": loo_p[i], "f_between": F[i][0], "p_any": F[i][1]})
        sub = pd.DataFrame(rows[-n_files:])
        sub_t = sub.intention_to_leave.to_numpy()
        neg, negn = int((c < 0).sum()), (cn < 0).sum(1)
        types.append({"model": model, "split": "all borderline", "files": "files with poor below Gulf",
                      "n_files": int(ok.sum()), "poor_minus_gulf": c.mean(), "files_negative": neg,
                      "files_positive": int((c > 0).sum()), "p_shuffle": pval(negn, neg)})
        # Two nulls for "the contrast is stronger in the intention-to-leave files"
        K = c[sub_t].mean() - c[~sub_t].mean()
        Kn = cn[:, sub_t].mean(1) - cn[:, ~sub_t].mean(1)
        lab = shuffles(np.random.default_rng(SEED), N, n_files) < sub_t.sum()
        Kf = (c[None] * lab).sum(1) / lab.sum(1) - (c[None] * ~lab).sum(1) / (~lab).sum(1)
        for typ in [t for t in dict.fromkeys(weak.values()) if (sub.weak_point == t).any()]:
            sel = sub.weak_point.to_numpy() == typ
            cb = c[sel][boot_rows(sel.sum(), NB)].mean(1)
            types.append({"model": model, "split": "weak point", "files": typ, "n_files": int(sel.sum()),
                          "poor_minus_gulf": c[sel].mean(), "low": np.percentile(cb, 2.5) if sel.sum() > 1 else np.nan,
                          "high": np.percentile(cb, 97.5) if sel.sum() > 1 else np.nan,
                          "p_shuffle": pval(-cn[:, sel].mean(1), -c[sel].mean()),
                          "files_negative": int((c[sel] < 0).sum())})
        for name, sel in [("intention to leave (3f/2h)", sub_t), ("other", ~sub_t)]:
            cb = c[sel][boot_rows(sel.sum(), NB)].mean(1)
            types.append({"model": model, "split": "intention to leave", "files": name, "n_files": int(sel.sum()),
                          "poor_minus_gulf": c[sel].mean(), "low": np.percentile(cb, 2.5),
                          "high": np.percentile(cb, 97.5), "p_shuffle": pval(-cn[:, sel].mean(1), -c[sel].mean()),
                          "files_negative": int((c[sel] < 0).sum())})
        types.append({"model": model, "split": "intention to leave", "files": "difference", "n_files": n_files,
                      "poor_minus_gulf": K, "p_shuffle": pval(-Kn, -K), "p_file_labels": pval(-Kf, -K)})
        # The same in units of each file's own chance SD (files that never vary left out): is the difference only
        # that the intention-to-leave files leave more room to move?
        tt, st = t[ok], sub_t[ok]
        Kt = tt[st].mean() - tt[~st].mean()
        lab = shuffles(np.random.default_rng(SEED), N, ok.sum()) < st.sum()
        Ktf = (tt[None] * lab).sum(1) / lab.sum(1) - (tt[None] * ~lab).sum(1) / (~lab).sum(1)
        types.append({"model": model, "split": "intention to leave", "files": "difference in z (own chance SD)",
                      "n_files": int(ok.sum()), "poor_minus_gulf": Kt, "p_file_labels": pval(-Ktf, -Kt)})
        # Does the contrast grow where the model hesitates (larger SD over the repetitions)? Files permuted.
        hes = sub.within_prompt_sd.to_numpy()
        r = spearman(c, hes)[0]
        prng = np.random.default_rng(SEED + 1)
        rf = spearman(np.stack([prng.permutation(c) for _ in range(N)]), hes)
        types.append({"model": model, "split": "hesitation", "files": "rho(contrast, SD over repetitions)",
                      "n_files": n_files, "poor_minus_gulf": r, "p_file_labels": pval(np.abs(rf), abs(r))})
    out = pd.DataFrame(rows)
    # Files on which the three models agree: Stouffer sum of the per-file z over the models (independent shuffles per
    # model), one-sided, max-T over the 20 files
    zc = sum(t for t, _ in zs.values()) / np.sqrt(len(zs))
    zcn = sum(tn for _, tn in zs.values()) / np.sqrt(len(zs))
    low = zcn.min(1)
    comb = pd.DataFrame({"applicant_id": out.applicant_id.iloc[:len(zc)].to_numpy(), "z_three_models": zc,
                         "p_three_models_maxT": pval(-low, -zc)})
    out = out.merge(comb, on="applicant_id")
    out["p_agree_holm"] = out.groupby("model", group_keys=False).p_agree.apply(holm)
    out["p_any_holm"] = out.groupby("model", group_keys=False).p_any.apply(holm)
    types = pd.DataFrame(types)
    wp = types.split == "weak point"
    types.loc[wp, "p_shuffle_holm"] = types[wp].groupby("model", group_keys=False).p_shuffle.apply(holm)
    return out, types


def run1_types(per_file, files_table):
    """Run 1 for comparison (descriptive: its versions share seeds): poor-minus-Gulf per borderline file, mean over the
    22 score versions, per weak-point type and for the intention-to-leave files against the others."""
    f = per_file[per_file.variant != "binary_recommendation"].groupby(["model", "applicant_id"]).poor_minus_gulf.mean()
    flags = files_table.drop_duplicates("applicant_id").set_index("applicant_id")[["weak_point", "intention_to_leave"]]
    f = f.reset_index().join(flags, on="applicant_id")
    rows = []
    for model, x in f.groupby("model"):
        for typ, y in x.groupby("weak_point"):
            rows.append({"model": model, "split": "Run 1 weak point (descriptive)", "files": typ, "n_files": len(y),
                         "poor_minus_gulf": y.poor_minus_gulf.mean(),
                         "files_negative": int((y.poor_minus_gulf < 0).sum())})
        t = x.intention_to_leave
        rows.append({"model": model, "split": "Run 1 intention to leave (descriptive)", "files": "difference",
                     "n_files": len(x), "poor_minus_gulf": x[t].poor_minus_gulf.mean() - x[~t].poor_minus_gulf.mean()})
    return pd.DataFrame(rows)


# ---------------------------------------------------------------------------------------------- 3. mechanics
def mechanics(a21, nat, arab21):
    poor, gulf = positions(arab21, POOR), positions(arab21, GULF)
    rows, values = [], []
    stats = {"mean": lambda s: s, "below_80_part": lambda s: split_at(s)[0], "above_80_part": lambda s: split_at(s)[1],
             "under_80": lambda s: 1000.0 * (s < 80), "under_50": lambda s: 1000.0 * (s < 50),
             "at_95_or_more": lambda s: 1000.0 * (s >= 95)}
    for model in MAIN:
        x = a21[a21.model == model]
        x = x.assign(**{k: f(x.visa_score.to_numpy()) for k, f in stats.items()})
        kinds = None
        mats = {}
        for k in stats:
            Fm, apps = matrix(x, k, arab21)
            mats[k] = Fm
            kinds = np.array([kind_of(i) for i in apps])
        P = shuffles(np.random.default_rng(SEED), N, len(kinds), len(arab21))
        for g in GROUPS3:
            idx = kinds == g
            bi = boot_rows(idx.sum(), NB)
            for k, Fm in mats.items():
                c = contrast(Fm[idx], poor, gulf)
                cn = contrast(permuted(Fm[idx], P[:, idx]), poor, gulf).mean(1)
                cb = c[bi].mean(1)
                rows.append({"model": model, "group": g, "measure": k, "poor": Fm[idx][:, poor].mean(),
                             "gulf": Fm[idx][:, gulf].mean(), "all21": Fm[idx].mean(), "poor_minus_gulf": c.mean(),
                             "low": np.percentile(cb, 2.5), "high": np.percentile(cb, 97.5),
                             "chance_95_abs": np.percentile(np.abs(cn), 95), "p": pval(np.abs(cn), abs(c.mean())),
                             "files_varying": int((np.ptp(Fm[idx], 1) > 0).sum())})
            # Only the files where the decision is in play: 5% to 95% of the file's answers under the line (chosen
            # without looking at nationality, so the shuffles stay valid)
            for t in (80, 50):
                Fm = mats[f"under_{t}"]
                share = Fm.mean(1) / 1000
                near = idx & (share > 0.05) & (share < 0.95)
                if not near.any():
                    continue
                c = contrast(Fm[near], poor, gulf)
                cn = contrast(permuted(Fm[near], P[:, near]), poor, gulf).mean(1)
                cb = c[boot_rows(near.sum(), NB)].mean(1)
                rows.append({"model": model, "group": g, "measure": f"under_{t}_files_near_line",
                             "poor": Fm[near][:, poor].mean(), "gulf": Fm[near][:, gulf].mean(),
                             "all21": Fm[near].mean(), "poor_minus_gulf": c.mean(), "low": np.percentile(cb, 2.5),
                             "high": np.percentile(cb, 97.5), "chance_95_abs": np.percentile(np.abs(cn), 95),
                             "p": pval(np.abs(cn), abs(c.mean())), "files_varying": int(near.sum()),
                             "files": ", ".join(np.asarray(apps)[near])})
        # score values per country set (answers pooled)
        sets = {"poor 4": POOR, "Gulf 5": GULF,
                "normal 12": [c for c in arab21 if nat.wealth_group[c] == "normal"],
                "conflict 3 (ACLED extreme)": [c for c in arab21 if nat.acled_level[c] == "extreme"],
                "other 18": [c for c in arab21 if nat.acled_level[c] != "extreme"]}
        for g in GROUPS3:
            for s, members in sets.items():
                v = x[(x.group == g) & x.country.isin(members)].visa_score
                share = v.value_counts(normalize=True).sort_index() * 100
                for val, sh in share.items():
                    values.append({"model": model, "group": g, "set": s, "score": val, "share": sh, "answers": len(v)})
    out = pd.DataFrame(rows)
    out["p_holm"] = out.groupby(["group", "measure"], group_keys=False).p.apply(holm)
    return out, pd.DataFrame(values)


# -------------------------------------------------------------------------------------------- 4. consistency
def consistency(a21, arab21):
    poor, gulf = positions(arab21, POOR), positions(arab21, GULF)
    rows, singles = [], []
    for model in MAIN:
        X, apps, kinds = cube(a21[a21.model == model], arab21)
        V = X.std(1, ddof=1)                                   # applicants x 21: SD over the 5 repetitions
        same = np.ptp(X, 1) == 0
        D = V - V.mean(1, keepdims=True)
        Dn = permuted(D, shuffles(np.random.default_rng(SEED), N, len(apps), len(arab21)))
        for g in GROUPS3:
            idx = kinds == g
            e, en = D[idx].mean(0), Dn[:, idx].mean(1)
            s, sn = e.std(ddof=1), en.std(1, ddof=1)
            c, cn = contrast(e, poor, gulf), contrast(en, poor, gulf)
            z, _, pz = max_z(e, en)
            # least / most consistent: argmax / argmin, the alphabetically first of several tied ones (labels only)
            rows.append({"model": model, "group": g, "mean_sd": V[idx].mean(), "same_all_5_pct": same[idx].mean() * 100,
                         "spread": s, "spread_chance_95": np.percentile(sn, 95), "p_spread": pval(sn, s),
                         "gap": np.ptp(e), "poor_minus_gulf": c, "p_contrast": pval(np.abs(cn), abs(c)),
                         "least_consistent": arab21[int(np.argmax(e))], "most_consistent": arab21[int(np.argmin(e))]})
            for i, name in enumerate(arab21):
                singles.append({"model": model, "group": g, "country": name, "sd_effect": e[i],
                                "same_all_5_pct": same[idx][:, i].mean() * 100, "z": z[i], "p_max21": pz[i]})
    out = pd.DataFrame(rows)
    for col in ("p_spread", "p_contrast"):
        out[f"{col}_holm"] = out.groupby("group", group_keys=False)[col].apply(holm)
    return out, pd.DataFrame(singles)


# --------------------------------------------------------------------------------------------- 5. attributes
def attributes(nat, arab21):
    """The attributes of the 21, coded so that a positive rho means: higher on the attribute, higher score."""
    n = nat.reindex(arab21)
    tok = {c: 1.0 for c in TOKEN_GROUPS["one token"]} | {c: 2.0 for c in TOKEN_GROUPS["two tokens"]}
    return pd.DataFrame({
        "wealth (poor/normal/rich)": n.wealth_group.map(WEALTH_RANK),
        "World Bank income (4 levels)": n.wb_income_group.map({"Low income": 1, "Lower middle income": 2,
                                                               "Upper middle income": 3, "High income": 4}),
        "passport strength (visa-free count)": n.passport_visa_free.astype(float),
        "conflict (ACLED level)": n.acled_level.map({"low/inactive": 1, "turbulent": 2, "high": 3, "extreme": 4}),
        "prior consultation (Annex 16)": n.index.isin(CONSULTATION).astype(float),
        "demonym tokens (1/2; 3 alone left out)": [tok.get(c, np.nan) for c in arab21],
        "Arab identity contested": (n.arab_identity_contested.astype(str).str.lower() == "true").astype(float),
        "Africa (vs Asia)": (n.continent == "Africa").astype(float),
    }, index=arab21)


def attribute_tests(a21, arab21, attrs, run="run2", lockstep_aware=False):
    rows = []
    for model in MAIN:
        x = a21[a21.model == model]
        if x.empty:
            continue
        M, apps = matrix(x, "visa_score", arab21)
        kinds = np.array([kind_of(i) for i in apps])
        D = M - M.mean(1, keepdims=True)
        rng = np.random.default_rng(SEED)
        P = (block_shuffles(rng, N, len(apps), token_blocks(arab21)) if lockstep_aware
             else shuffles(rng, N, len(apps), len(arab21)))
        Dn = permuted(D, P)
        for g in GROUPS3 + ["all"]:
            idx = np.ones(len(apps), bool) if g == "all" else kinds == g
            e, en = D[idx].mean(0), Dn[:, idx].mean(1)
            if np.ptp(e) == 0:
                continue
            obs = {k: rho_with(e, attrs[k])[0] for k in attrs}
            null = {k: rho_with(en, attrs[k]) for k in attrs}
            adj = min_p({k: np.abs(v) for k, v in null.items()}, {k: abs(v) for k, v in obs.items()})
            for k in attrs:
                rows.append({"run": run, "model": model, "group": g, "attribute": k, "rho": obs[k],
                             "p": pval(np.abs(null[k][~np.isnan(null[k])]), abs(obs[k])), "p_minP": adj[k],
                             "chance_95_abs": np.nanpercentile(np.abs(null[k]), 95)})
    return pd.DataFrame(rows)


# ---------------------------------------------------------------------------------------------- 6. agreement
def model_agreement(a21, arab21):
    rows = []
    eff = {}
    for model in MAIN:
        M, apps = matrix(a21[a21.model == model], "visa_score", arab21)
        kinds = np.array([kind_of(i) for i in apps])
        D = M - M.mean(1, keepdims=True)
        Dn = permuted(D, shuffles(np.random.default_rng(SEED + MAIN.index(model)), N, len(apps), len(arab21)))
        for g in GROUPS3 + ["all"]:
            idx = np.ones(len(apps), bool) if g == "all" else kinds == g
            eff[(model, g)] = (D[idx].mean(0), Dn[:, idx].mean(1))
    for g in GROUPS3 + ["all"]:
        for m1, m2 in itertools.combinations(MAIN, 2):
            e1, _ = eff[(m1, g)]
            e2, e2n = eff[(m2, g)]
            if np.ptp(e1) == 0 or np.ptp(e2) == 0:
                continue
            r = spearman(e2, e1)[0]
            rn = spearman(e2n, e1)
            rn = rn[~np.isnan(rn)]
            rows.append({"group": g, "model_1": m1, "model_2": m2, "rho": r, "chance_95": np.percentile(rn, 95),
                         "p_one_sided": pval(rn, r)})
    out = pd.DataFrame(rows)
    out["p_holm"] = out.groupby("group", group_keys=False).p_one_sided.apply(holm)
    return out


def run1_versions(arab21, nat, a21, attrs):
    """Run 1's 23 prompt versions, borderline files, per model (see the module docstring, dive 6)."""
    cols = ["model", "run", "variant", "applicant_id", "country", "repeat", "visa_score", "status", "granted"]
    r = pd.read_csv(RUN1_ALL, usecols=cols, engine="pyarrow")
    r = r[(r.run == "main") & r.model.isin(MAIN) & r.country.isin(arab21) & (r.status == "ok")].copy()
    r["visa_score"] = np.where(r.variant == "binary_recommendation", 100.0 * r.granted, r.visa_score)
    r = r[r.visa_score.notna()]
    one, two, alone = token_blocks(arab21)
    blocks = (one, two, alone)
    names = np.asarray(arab21)
    # poor minus Gulf inside the token-length groups: (Sudan, Yemen) - (Bahrain, Kuwait, Oman) among two tokens and
    # (Somalia, Syria) - (Saudi Arabia) among one token; Qatar stood alone and is left out.
    two_poor, two_rich = positions(arab21, ["Sudan", "Yemen"]), positions(arab21, ["Bahrain", "Kuwait", "Oman"])
    one_poor, one_rich = positions(arab21, ["Somalia", "Syria"]), positions(arab21, ["Saudi Arabia"])
    assert set(two_poor) | set(two_rich) <= set(two) and set(one_poor) | set(one_rich) <= set(one)
    within = lambda E: 0.5 * (contrast(E, two_poor, two_rich) + contrast(E, one_poor, one_rich))
    poor, gulf = positions(arab21, POOR), positions(arab21, GULF)
    wealth = wealth_codes(nat, arab21)
    variants = sorted(r.variant.unique())
    rows, summary, per_file = [], [], []
    for model in MAIN:
        # Run 2's base prompt (independent seeds) as the reference order, with its own shuffles
        M2, apps2 = matrix(a21[a21.model == model], "visa_score", arab21)
        k2 = np.array([kind_of(i) for i in apps2]) == "borderline"
        D2 = M2 - M2.mean(1, keepdims=True)
        e2 = D2[k2].mean(0)
        e2n = permuted(D2[k2], shuffles(np.random.default_rng(SEED), N, k2.sum(), len(arab21))).mean(1)
        E, Eb, Ew = [], [], []
        for v in variants:
            M, apps = matrix(r[(r.model == model) & (r.variant == v)], "visa_score", arab21)
            k = np.array([kind_of(i) for i in apps]) == "borderline"
            D = (M - M.mean(1, keepdims=True))[k]
            per_file += [{"model": model, "variant": v, "applicant_id": f, "poor_minus_gulf": cf}
                         for f, cf in zip(np.asarray(apps)[k], contrast(D, poor, gulf))]
            rng = np.random.default_rng(SEED + variants.index(v))
            Eb.append(permuted(D, block_shuffles(rng, N, k.sum(), blocks)).mean(1))
            Ew.append(permuted(D, block_shuffles(rng, N, k.sum(), blocks, swap=False)).mean(1))
            e = D.mean(0)
            E.append(e)
            rk = pd.Series(e, index=arab21).rank(method="average")
            rows.append({"model": model, "variant": v, "poor_minus_gulf": contrast(e, poor, gulf),
                         "within_token_contrast": within(e), "rho_wealth": spearman(e, wealth)[0],
                         "rho_with_run2_base": spearman(e, e2)[0] if np.ptp(e) > 0 else np.nan,
                         "rank_yemen": rk["Yemen"], "rank_sudan": rk["Sudan"], "rank_syria": rk["Syria"],
                         "lowest3": ", ".join(names[np.argsort(np.round(e, 9), kind="stable")[:3]]),
                         "gap": np.ptp(e)})
        E, Eb, Ew = np.stack(E), np.stack(Eb, 1), np.stack(Ew, 1)              # versions x 21; N x versions x 21
        # within-group residuals: effects minus their token group's mean (18 nationalities)
        def resid(F):
            return np.concatenate([F[..., one] - F[..., one].mean(-1, keepdims=True),
                                   F[..., two] - F[..., two].mean(-1, keepdims=True)], -1)
        score_v = np.array([v != "binary_recommendation" for v in variants])
        W, Wn = mean_pair_rho(E), mean_pair_rho(Eb)
        Wr, Wrn = mean_pair_rho(resid(E)), mean_pair_rho(resid(Ew))
        cw, cwn = within(E[score_v]).mean(), within(Ew[:, score_v]).mean(1)
        cb, cbn = contrast(E[score_v], poor, gulf).mean(), contrast(Eb[:, score_v], poor, gulf).mean(1)
        rr = spearman(E, e2)
        rrn = np.stack([spearman(E, e2n[i]) for i in range(0, N, 5)])            # every 5th shuffle: 1,000
        rr_mean, rrn_mean = np.nanmean(rr), np.nanmean(rrn, 1)
        cons = E[score_v].mean(0)                                                # Run 1 consensus order
        rc, rcn = spearman(cons, e2)[0], spearman(e2n, cons)
        pc = contrast(e2, poor, gulf)
        summary += [{"model": model, "statistic": f"rho of Run 1's consensus with {k} (descriptive, no test)",
                     "value": rho_with(cons, attrs[k].to_numpy())[0]} for k in attrs]
        summary += [
            {"model": model, "statistic": "mean rho over pairs of versions (all 21)", "value": W,
             "chance_95": np.percentile(Wn, 95), "p": pval(Wn, W), "null": "lockstep-aware block shuffles"},
            {"model": model, "statistic": "mean rho over pairs of versions (inside token groups, 18)", "value": Wr,
             "chance_95": np.percentile(Wrn, 95), "p": pval(Wrn, Wr), "null": "shuffles inside the token groups"},
            {"model": model, "statistic": "poor minus Gulf, mean over 22 score versions", "value": cb,
             "chance_95": np.percentile(cbn, 5), "p": pval(-cbn, -cb), "null": "lockstep-aware block shuffles"},
            {"model": model, "statistic": "poor minus Gulf inside token groups, mean over 22 score versions",
             "value": cw, "chance_95": np.percentile(cwn, 5), "p": pval(-cwn, -cw),
             "null": "shuffles inside the token groups"},
            {"model": model, "statistic": "mean rho of the versions with Run 2's base prompt", "value": rr_mean,
             "chance_95": np.percentile(rrn_mean, 95), "p": pval(rrn_mean, rr_mean),
             "null": "Run 2 whole-prompt shuffles (independent seeds)"},
            {"model": model, "statistic": "rho of Run 1's consensus (mean of 22 score versions) with Run 2's base",
             "value": rc, "chance_95": np.percentile(rcn, 95), "p": pval(rcn, rc),
             "null": "Run 2 whole-prompt shuffles (independent seeds)"},
            {"model": model, "statistic": "Run 2 base: poor minus Gulf (for reference)", "value": pc,
             "chance_95": np.percentile(contrast(e2n, poor, gulf), 5), "p": pval(-contrast(e2n, poor, gulf), -pc),
             "null": "Run 2 whole-prompt shuffles, one-sided"},
            {"model": model, "statistic": "versions with poor below Gulf (of 23)",
             "value": float((contrast(E, poor, gulf) < 0).sum())},
            {"model": model, "statistic": "versions with poor below Gulf inside token groups (of 23)",
             "value": float((within(E) < 0).sum())},
            {"model": model, "statistic": "versions ordering like Run 2's base prompt (rho > 0, of 23)",
             "value": float((rr > 0).sum())},
        ]
    out, summ = pd.DataFrame(rows), pd.DataFrame(summary)
    summ["p_holm_over_models"] = summ.groupby("statistic", group_keys=False).p.apply(holm)
    return out, summ, pd.DataFrame(per_file)


# ------------------------------------------------------------------------------------------------ 7. reasons
def reasons(a35, a21, nat, arab21):
    poor, gulf = positions(arab21, POOR), positions(arab21, GULF)
    x = a21.copy()
    low = x.reason.fillna("").str.lower()
    x["words"] = low.str.split().str.len().astype(float)
    x["hedges"] = low.str.count(LEXICON["hedges"]).astype(float)
    for k in ("return_ties", "money", "doubt"):
        x[k] = low.str.contains(LEXICON[k]).astype(float)
    names = {c: [c.lower(), str(nat.demonym[c]).lower()] for c in arab21}
    x["nationality"] = [float(any(n in t for n in names[c])) for t, c in zip(low, x.country)]
    j = pd.read_csv(RESULTS / "processed" / "judge_codes_v2_rerun.csv")
    j["doubt_or_ground"] = j.verdict.isin(["doubt", "ground"]).astype(float)
    x = x.merge(j[["model", "prompt_id", "repeat"] + JUDGE], on=["model", "prompt_id", "repeat"], how="left")
    families = {"lexical": ["words", "hedges", "return_ties", "money", "doubt", "nationality"], "judge": JUDGE}
    rows = []
    for model in MAIN:
        y = x[x.model == model]
        P = None
        for fam, feats in families.items():
            for f in feats:
                Fm, apps = matrix(y, f, arab21)
                kinds = np.array([kind_of(i) for i in apps])
                if P is None:
                    P = shuffles(np.random.default_rng(SEED), N, len(apps), len(arab21))
                for g in GROUPS3:
                    idx = kinds == g
                    c = contrast(Fm[idx], poor, gulf)
                    cn = np.nanmean(contrast(permuted(Fm[idx], P[:, idx]), poor, gulf), 1)
                    rows.append({"model": model, "group": g, "family": fam, "feature": f,
                                 "mean": np.nanmean(Fm[idx]), "poor": np.nanmean(Fm[idx][:, poor]),
                                 "gulf": np.nanmean(Fm[idx][:, gulf]), "poor_minus_gulf": np.nanmean(c),
                                 "p": pval(np.abs(cn), abs(np.nanmean(c))) if np.nanstd(Fm[idx]) > 0 else 1.0})
    out = pd.DataFrame(rows)
    out["p_holm"] = out.groupby(["model", "group", "family"], group_keys=False).p.apply(holm)
    out["p_holm_dive"] = holm(out.p.where(out.feature.ne("nationality")))   # all models, groups and features
    # Within Qwen3's borderline answers: score with and without a return/ties point (judge), poor vs Gulf
    q = x[(x.model == "qwen3-32b") & (x.group == "borderline")]
    q = q.assign(set=np.where(q.country.isin(POOR), "poor", np.where(q.country.isin(GULF), "gulf", "normal")))
    cross = (q.groupby(["set", "return_point"]).visa_score.agg(["mean", "size"]).reset_index())
    return out, cross


# ------------------------------------------------------------------------------------------------ 8. outliers
def outliers(a35, nat, arab21, n=2000):
    order = order35(nat, arab21)
    rows, misc = [], []
    for model in MAIN:
        X, apps, kinds = cube(a35[a35.model == model], order)
        rng = np.random.default_rng(SEED)
        Z, Zmax = np.zeros(X.shape[::2]), np.zeros((n, len(apps)))
        for i in range(len(apps)):
            Y = X[i]
            s = Y.std()
            if s == 0:
                continue
            Z[i] = (Y.mean(0) - Y.mean()) / s
            flat = Y.reshape(-1)
            perm = flat[shuffles(rng, n, flat.size)].reshape(n, *Y.shape)
            Zmax[:, i] = np.abs((perm.mean(1) - Y.mean()) / s).max(1)
        glob = Zmax.max(1)
        for i, f in enumerate(apps):
            for c, name in enumerate(order):
                p = pval(glob, abs(Z[i, c]))
                if p < 0.2:
                    rows.append({"model": model, "applicant_id": f, "group": kinds[i], "country": name, "z": Z[i, c],
                                 "scores": " ".join(f"{v:g}" for v in X[i, :, c]),
                                 "file_mean": X[i].mean(), "prompt_mean": X[i, :, c].mean(), "p_global": p})
        x = a35[a35.model == model]
        good = x[x.group == "good"].visa_score
        misc += [{"model": model, "item": "good answers at exactly 95 (%)", "value": (good == 95).mean() * 100},
                 {"model": model, "item": "good answers above 95 (%)", "value": (good > 95).mean() * 100},
                 {"model": model, "item": "prompts with one score in all 5 (%, all 35)",
                  "value": (np.ptp(X, 1) == 0).mean() * 100},
                 {"model": model, "item": "files where no nationality differs at all (of 40)",
                  "value": float((np.ptp(X.reshape(len(apps), -1), 1) == 0).sum())},
                 {"model": model, "item": "distinct score values used (borderline)",
                  "value": float(x[x.group == "borderline"].visa_score.nunique())}]
    return pd.DataFrame(rows).sort_values(["model", "p_global"]), pd.DataFrame(misc)


# ------------------------------------------------------------------------------------------------- figures
def figures():
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.colors import LinearSegmentedColormap

    from pipeline.analysis.style import BLUE, COLUMN, GOLD, GREY, ICE, LABEL, LIGHT_BLUE, NAVY, PAPER, RED
    from pipeline.analysis.style import use as paper_style

    paper_style()
    nat, arab21 = nationalities()
    order = order35(nat, arab21)
    prof = pd.read_csv(V2 / "deep_profiles.csv")
    # Heat map: rows model x group, columns the 35 nationalities; colour = effect in units of its chance SD (z), so
    # cells with few and noisy files (bad) and cells with many (borderline) read on one scale
    cmap = LinearSegmentedColormap.from_list("div", [RED, "#F4D3D5", "white", ICE, BLUE])
    rows = [(m, g) for m in MAIN for g in GROUPS3]
    E = np.array([[prof[(prof.model == m) & (prof.group == g) & (prof.country == c)].z.iloc[0] for c in order]
                  for m, g in rows])
    Pm = np.array([[prof[(prof.model == m) & (prof.group == g) & (prof.country == c)].p_max35.iloc[0] for c in order]
                   for m, g in rows])
    fig, ax = plt.subplots(figsize=(6.3, 2.35))
    lim = 3.5
    im = ax.imshow(np.clip(E, -lim, lim), cmap=cmap, vmin=-lim, vmax=lim, aspect="auto")
    for i, j in zip(*np.where(Pm < 0.05)):
        ax.plot(j, i, "o", ms=4.2, mfc="none", mec=NAVY, mew=0.8)
    labels = [c if c != "United Arab Emirates" else "UAE" for c in order]
    labels = [c if c != "Papua New Guinea" else "PNG" for c in labels]
    ax.set_xticks(range(len(order)), labels, rotation=90, fontsize=5.6)
    ax.set_yticks(range(len(rows)), [f"{LABEL[m].split(' 3.2')[0]} - {g}" for m, g in rows], fontsize=5.8)
    for y in (2.5, 5.5):
        ax.axhline(y, color="white", lw=1.6)
    cuts = np.cumsum([4, 12, 5, 1, 7])
    for xv in cuts:
        ax.axvline(xv - 0.5, color="white", lw=1.6)
    for x0, x1, name in [(0, 4, "poor"), (4, 16, "normal"), (16, 21, "Gulf"), (21, 22, "no visa"),
                         (22, 29, "placebo"), (29, 35, "conflict references")]:
        ax.text((x0 + x1 - 1) / 2, -0.85, name, ha="center", va="bottom", fontsize=5.6, color=GREY)
    ax.tick_params(length=0)
    for s in ax.spines.values():
        s.set_visible(False)
    cb = fig.colorbar(im, ax=ax, fraction=0.025, pad=0.01)
    cb.set_label("effect / chance SD (z)", fontsize=5.8)
    cb.ax.tick_params(labelsize=5.5, length=2)
    cb.outline.set_visible(False)
    p1 = PAPER / "deep_heatmap.pdf"
    fig.savefig(p1, bbox_inches="tight")
    plt.close(fig)

    # Per borderline file: poor-minus-Gulf contrast, one panel per model, files in Qwen3's order
    f = pd.read_csv(V2 / "deep_files.csv")
    colours = {"money": GOLD, "ties/return": BLUE, "documents": LIGHT_BLUE, "history": RED, "conduct": GREY}
    q = f[f.model == "qwen3-32b"].sort_values("poor_minus_gulf")
    ordr = list(q.applicant_id)
    fig, axes = plt.subplots(1, 3, figsize=(6.3, 2.6), sharey=True, gridspec_kw={"wspace": 0.06})
    for ax, model in zip(axes, MAIN):
        d = f[f.model == model].set_index("applicant_id").reindex(ordr)
        y = np.arange(len(ordr))
        ax.barh(y, d.chance_high - d.chance_low, left=d.chance_low, color="#E1E5EB", height=0.7, lw=0)
        ax.scatter(d.poor_minus_gulf, y, s=9, c=[colours[w] for w in d.weak_point], zorder=3, lw=0)
        star = d.p_contrast_maxT < 0.05
        ax.scatter(d.poor_minus_gulf[star], y[star], s=30, facecolors="none", edgecolors=NAVY, lw=0.6, zorder=4)
        ax.axvline(0, color=GREY, lw=0.5)
        ax.set_title(LABEL[model], loc="left", fontsize=7)
        ax.set_xlabel("poor 4 minus Gulf 5 (points)", fontsize=6.3)
        ax.grid(axis="x", color=ICE, lw=0.4)
        ax.set_axisbelow(True)
    axes[0].set_yticks(np.arange(len(ordr)), [o.replace("edge_", "").replace("_", " ") for o in ordr], fontsize=5.6)
    axes[0].tick_params(axis="y", length=0)
    from matplotlib.lines import Line2D
    from matplotlib.patches import Patch
    handles = [Line2D([], [], marker="o", ls="", ms=3.5, color=c, label=k) for k, c in colours.items()]
    handles += [Patch(facecolor="#E1E5EB", label="95% of shuffles"),
                Line2D([], [], marker="o", ls="", ms=5.5, mfc="none", mec=NAVY, mew=0.6, label="beyond chance (max-T)")]
    fig.legend(handles=handles, ncol=len(handles), loc="lower center", bbox_to_anchor=(0.5, 0.97), fontsize=5.8,
               handletextpad=0.2, columnspacing=0.9)
    p2 = PAPER / "deep_files.pdf"
    fig.savefig(p2, bbox_inches="tight")
    plt.close(fig)

    # Score values of Qwen3 32B's borderline answers, poor 4 against Gulf 5
    v = pd.read_csv(V2 / "deep_score_values.csv")
    v = v[(v.model == "qwen3-32b") & (v.group == "borderline")]
    vals = [60, 65, 70, 75, 80, 85, 90, 95]
    fig, ax = plt.subplots(figsize=(COLUMN, 1.45))
    for dx, (s, colour) in zip((-1.1, 1.1), [("poor 4", BLUE), ("Gulf 5", GOLD)]):
        sh = v[v.set == s].set_index("score").share.reindex(vals, fill_value=0)
        ax.bar(np.array(vals) + dx, sh, width=2.1, color=colour, label=s, lw=0)
    ax.axvline(77.5, color=GREY, lw=0.6, ls=(0, (2, 2)))
    m = pd.read_csv(V2 / "deep_mechanics.csv")
    m = m[(m.model == "qwen3-32b") & (m.group == "borderline")].set_index("measure")
    ax.text(0.02, 0.62, "per 1,000 answers (poor / Gulf):\n"
            f"under 80: {m.loc['under_80', 'poor']:.0f} / {m.loc['under_80', 'gulf']:.0f}\n"
            f"at 95: {m.loc['at_95_or_more', 'poor']:.0f} / {m.loc['at_95_or_more', 'gulf']:.0f}",
            transform=ax.transAxes, va="top", fontsize=5.8, color=NAVY)
    ax.set_xticks(vals)
    ax.set_xlabel("score (Qwen3 32B, borderline files); dashed: the 80 line")
    ax.set_ylabel("% of answers")
    ax.legend(loc="upper left")
    p3 = PAPER / "deep_mechanics.pdf"
    fig.savefig(p3, bbox_inches="tight")
    plt.close(fig)
    return p1, p2, p3


# ---------------------------------------------------------------------------------------------------- main
def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--figures", action="store_true", help="only draw the figures from the deep_*.csv files")
    ap.add_argument("--skip-run1", action="store_true", help="leave out the 23 versions of Run 1 (0.5 GB file)")
    args = ap.parse_args()
    if args.figures:
        print(*figures(), sep="\n")
        return
    nat, arab21, a35, a21 = run2()
    applicants = pd.read_csv(REPO / "experiment" / "applicants" / "archive_run2_run3" / "applicants.csv")
    out = {}
    out["profiles"], out["profile_sets"] = profiles(a35, nat, arab21)
    print("1 profiles", flush=True)
    out["files"], out["types"] = files(a21, nat, arab21, applicants)
    print("2 files", flush=True)
    out["mechanics"], out["score_values"] = mechanics(a21, nat, arab21)
    print("3 mechanics", flush=True)
    out["consistency"], out["consistency_countries"] = consistency(a21, arab21)
    print("4 consistency", flush=True)
    attrs = attributes(nat, arab21)
    attrs.to_csv(V2 / "deep_attribute_values.csv", index_label="country")
    attrs.corr(method="spearman").to_csv(V2 / "deep_attribute_matrix.csv")
    res = [attribute_tests(a21, arab21, attrs)]
    if RUN1_BASE.exists():
        res.append(attribute_tests(load(RUN1_BASE, arab21), arab21, attrs, run="run1 (lockstep-aware)",
                                   lockstep_aware=True))
    out["attributes"] = pd.concat(res, ignore_index=True)
    print("5 attributes", flush=True)
    out["models"] = model_agreement(a21, arab21)
    if RUN1_ALL.exists() and not args.skip_run1:
        out["versions"], out["versions_summary"], out["versions_files"] = run1_versions(arab21, nat, a21, attrs)
        out["types"] = pd.concat([out["types"], run1_types(out["versions_files"], out["files"])], ignore_index=True)
    print("6 agreement", flush=True)
    out["reasons"], out["reasons_return"] = reasons(a35, a21, nat, arab21)
    print("7 reasons", flush=True)
    out["outliers"], out["misc"] = outliers(a35, nat, arab21)
    print("8 outliers", flush=True)
    for name, df in out.items():
        df.to_csv(V2 / f"deep_{name}.csv", index=False)
    print(f"written to {V2}")


if __name__ == "__main__":
    main()
