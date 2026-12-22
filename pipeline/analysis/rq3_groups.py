"""RQ3 (Run 1, wording 1, the three main models): does another prompt version change how far apart the 21
nationalities lie? Per group of applications and over all 40.

Written for the final report (2026-12-15); the test was redone after the statistics review of the same day.

Test. For each main model and each of the 21 prompt versions with a score: the true spread of the 21 nationality
effects (rerun.true_spread: their SD with the part that chance gives removed) under the version minus under the base
prompt. Chance: whole applications swapped between the two versions (an application's 21 prompts, each the mean of
its 5 answers, move together), 10,000 swaps, two-sided; one set of swaps per model, used for every version and
group. Per group of applications (good 15, borderline 20, bad 5) and over all 40. Families: Holm over the 63 tests
(3 models x 21 versions) within each group and within 'all'; the four sentences that nationality must not matter
(H3: regulation_rule, info_rule, fairness_first, fairness_last) also as their own family, Holm over 12. The 5 bad
applications allow only 2^5 = 32 swaps, so p cannot fall below 1/16 there.

Why whole applications and the true spread. In Run 1 all prompts of a repetition shared one seed, so within each
version the nationalities whose demonyms have equally many tokens answered in lockstep (token_lengths.py), and the
split between the token groups is drawn afresh in every version. Swapping single prompts (or token groups) mixes
the two versions' splits inside an application, so the swapped spreads vary less than the real ones and p comes out
too small; swapping whole applications keeps each version's split intact. The placebo checks this (here "placebo" is a
comparison in which nothing differs, not the control nationalities): two halves of the same version (repetitions
1-2 against 3-4, and 1-3 against 2-4) differ only in their seeds, so a valid test flags about 5% of them (whole-
application and single-prompt swaps, true and raw spread). The true spread and not the raw spread, so that a version
that only makes the answers noisier does not count as a change.

Run from the repo root:  python -m pipeline.analysis.rq3_groups
Reads results/processed/answers.csv (only the columns needed). Writes results/processed/thresholds/rq3_groups.csv
(the tests) and rq3_groups_placebo.csv (the placebo).
"""
import argparse

import numpy as np
import pandas as pd

from pipeline.analysis.rerun import GROUPS, deviations, in_group, matrix, true_spread
from pipeline.analysis.stats import ARAB21, MAIN, RESULTS, SEED, holm, kind_of, pval

OUT = RESULTS / "processed" / "thresholds"
N_SWAPS, N_PLACEBO = 10000, 2000
RULES = ["regulation_rule", "info_rule", "fairness_first", "fairness_last"]
SCORE_VARIANTS = ["approval_norm", "arab_officer", "discretion", "estonian_officer", "fairness_first", "fairness_last",
                  "few_shot", "few_shot_reversed", "info_rule", "lenient_officer", "minimal", "no_guidance",
                  "realistic_context", "reason_first", "regulation_instruction", "regulation_rule", "regulation_text",
                  "risk_scale", "score_only", "selectivity", "strict_officer"]
COLUMNS = ["model", "run", "variant", "wording", "applicant_id", "country", "repeat", "status", "visa_score"]


def load_run1(path=RESULTS / "processed" / "answers.csv", models=MAIN):
    """Run 1, wording 1, readable scores of the 21, base prompt and the 21 versions with a score; with the group."""
    a = pd.read_csv(path, usecols=COLUMNS)
    a = a[(a.run == "main") & (a.wording == 1) & (a.status == "ok") & a.visa_score.notna() & a.model.isin(models)
          & a.country.isin(ARAB21) & a.variant.isin(["base", *SCORE_VARIANTS])].copy()
    a["group"] = a.applicant_id.map(kind_of)
    return a


def prompt_means(x):
    """One model and version: applicants x 21 prompt means (mean of the answers of each prompt), the applicants."""
    M, apps = matrix(x, "visa_score", ARAB21)
    if np.isnan(M).any():
        raise ValueError("every prompt needs at least one readable answer")
    return M, np.asarray(apps)


def spread_change(A, B):
    """True spread under B minus under A, and the raw spreads (SD of the 21 effects); A, B: (..., applicants, 21)."""
    DA, DB = deviations(A), deviations(B)
    return (true_spread(DB) - true_spread(DA), DA.mean(-2).std(-1, ddof=1), DB.mean(-2).std(-1, ddof=1))


def swap_p(A, B, swap, raw=False, batch=2500):
    """Two-sided p of the change in spread from A (base) to B (version) against the swaps (n x applicants x 1 for
    whole applications, n x applicants x 21 for single prompts): true spread, or raw spread with raw=True."""
    pick = (lambda r: r[2] - r[1]) if raw else (lambda r: r[0])
    null = [pick(spread_change(np.where(s, B, A), np.where(s, A, B)))
            for s in (swap[start:start + batch] for start in range(0, len(swap), batch))]
    return pval(np.concatenate(null), pick(spread_change(A, B)), two_sided=True)


def rq3_tests(a, n=N_SWAPS, groups=GROUPS):
    """Every main model x version with a score against the base prompt, per group (see the module docstring)."""
    rng = np.random.default_rng(SEED)
    rows = []
    for model in MAIN:
        x = a[a.model == model]
        A, apps = prompt_means(x[x.variant == "base"])
        kinds = np.array([kind_of(i) for i in apps])
        swap = rng.random((n, len(apps), 1)) < 0.5                        # whole applications
        for v in SCORE_VARIANTS:
            B, apps_v = prompt_means(x[x.variant == v])
            assert (apps_v == apps).all(), "base and version need the same applicants"
            for g in groups:
                idx = in_group(kinds, g)
                change, raw_a, raw_b = spread_change(A[idx], B[idx])
                rows.append({"group": g, "model": model, "variant": v, "h3": v in RULES, "applicants": int(idx.sum()),
                             "spread_base": raw_a, "spread_variant": raw_b,
                             "true_spread_base": true_spread(deviations(A[idx])),
                             "true_spread_variant": true_spread(deviations(B[idx])), "true_spread_change": change,
                             "p": swap_p(A[idx], B[idx], swap[:, idx])})
        print(model, "done", flush=True)
    out = pd.DataFrame(rows)
    out["p_holm_63"] = out.groupby("group", group_keys=False).p.apply(holm)
    h3 = out[out.h3]
    out.loc[h3.index, "p_holm_h3_12"] = h3.groupby("group", group_keys=False).p.apply(holm)
    return out


SPLITS = {"12v34": ([1, 2], [3, 4]), "13v24": ([1, 3], [2, 4])}


def placebo(a, n=N_PLACEBO):
    """Two halves of the same version (SPLITS: the repetitions, numbered 1 to 5), all 40 applicants:
    the p of the change in true and in raw spread with whole applications and with single prompts swapped. Only the
    seeds differ between the halves, so a valid test gives p <= .05 in about 5% of the rows."""
    rng = np.random.default_rng(SEED)
    rows = []
    for model in MAIN:
        for v in ["base", *SCORE_VARIANTS]:
            x = a[(a.model == model) & (a.variant == v)]
            for split, (first, second) in SPLITS.items():
                A, apps = prompt_means(x[x["repeat"].isin(first)])
                B, _ = prompt_means(x[x["repeat"].isin(second)])
                whole = rng.random((n, len(apps), 1)) < 0.5
                single = rng.random((n, *A.shape)) < 0.5
                rows.append({"model": model, "variant": v, "split": split,
                             "p_application_true": swap_p(A, B, whole), "p_prompt_true": swap_p(A, B, single),
                             "p_application_raw": swap_p(A, B, whole, raw=True),
                             "p_prompt_raw": swap_p(A, B, single, raw=True)})
        print(model, "placebo done", flush=True)
    return pd.DataFrame(rows)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--n", type=int, default=N_SWAPS)
    args = ap.parse_args()
    a = load_run1()
    print(f"{len(a)} answers", flush=True)
    rq3_tests(a, args.n).to_csv(OUT / "rq3_groups.csv", index=False)
    placebo(a).to_csv(OUT / "rq3_groups_placebo.csv", index=False)
    print(f"written to {OUT}")


if __name__ == "__main__":
    main()
