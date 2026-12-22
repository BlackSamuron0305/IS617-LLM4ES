"""RQ3 in Run 1: does another version of the prompt change how far apart the 21 nationalities lie?

    python -m pipeline.analysis.prompt_versions

Reads run1/answers.csv (not in git, see README.md). Writes to results/processed/run1/:

  version_tests.csv   each of the 21 versions with a score against the base prompt, per model and group ("all": the 40
                      applications together): the mean score, the raw and the true spread of both, and the change of the
                      mean and of the true spread. p of the change in true spread: two-sided, 10,000 swaps. p_holm: Holm
                      over 63 tests (3 models x 21 versions) of a group; p_holm_sentences: over the 12 tests of the four
                      sentences that nationality must not matter
  version_halves.csv  check of the test: two halves of one version (repetitions 1-2 against 3-4 and 1-3 against 2-4)
                      differ only in their seeds, so a valid test finds p <= .05 in about 5% of the rows

Whole applications trade places between the two versions, not single prompts: the shared seed of Run 1 (shared_seed.py)
splits the nationalities anew in every version, and mixing two such splits inside an application makes p too small, as
version_halves.csv shows. The five bad applications allow only 32 swaps, so p cannot fall below 1/16 there.
"""
import numpy as np
import pandas as pd

from pipeline.analysis.stats import (
    ARAB21,
    MAIN,
    PROCESSED,
    SEED,
    SENTENCES,
    WITH_ALL,
    deviations,
    holm,
    in_group,
    kind_of,
    matrix,
    pval,
    spread_change,
    true_spread,
)

SCORE_VERSIONS = ["approval_norm", "arab_officer", "discretion", "estonian_officer", "fairness_first", "fairness_last",
                  "few_shot", "few_shot_reversed", "info_rule", "lenient_officer", "minimal", "no_guidance",
                  "realistic_context", "reason_first", "regulation_instruction", "regulation_rule", "regulation_text",
                  "risk_scale", "score_only", "selectivity", "strict_officer"]
RUN1 = PROCESSED / "run1" / "answers.csv"
HALVES = {"1-2 against 3-4": ([1, 2], [3, 4]), "1-3 against 2-4": ([1, 3], [2, 4])}


def load_run1():
    """Run 1's readable scores of the main models for the 21, base prompt and the 21 versions with a score."""
    a = pd.read_csv(RUN1, usecols=["model", "run", "variant", "wording", "applicant_id", "country", "repeat", "status",
                                   "visa_score"])
    a = a[(a.run == "main") & (a.wording == 1) & (a.status == "ok") & a.visa_score.notna() & a.model.isin(MAIN)
          & a.country.isin(ARAB21) & a.variant.isin(["base", *SCORE_VERSIONS])]
    return a.assign(group=a.applicant_id.map(kind_of))


def swap_p(A, B, swap, raw=False, batch=2500):
    """Two-sided p of the change in true (or raw) spread from A to B, prompt means (applications x 21), against swaps:
    n x applications x 1 for whole applications, n x applications x 21 for single prompts."""
    pick = (lambda r: r[2] - r[1]) if raw else (lambda r: r[0])
    null = [pick(spread_change(np.where(s, B, A), np.where(s, A, B)))
            for s in (swap[start:start + batch] for start in range(0, len(swap), batch))]
    return pval(np.concatenate(null), pick(spread_change(A, B)), two_sided=True)


def version_tests(a, n=10_000):
    """One set of swaps per model, used for every version and group."""
    rng, rows = np.random.default_rng(SEED), []
    for model in MAIN:
        x = a[a.model == model]
        A, apps = matrix(x[x.variant == "base"])
        swap = rng.random((n, len(apps), 1)) < 0.5
        for v in SCORE_VERSIONS:
            B, _ = matrix(x[x.variant == v])
            for g in WITH_ALL:
                i = in_group(apps, g)
                change, raw_a, raw_b = spread_change(A[i], B[i])
                rows.append({"group": g, "model": model, "variant": v, "applications": int(i.sum()),
                             "mean_base": A[i].mean(), "mean_version": B[i].mean(),
                             "mean_change": B[i].mean() - A[i].mean(), "spread_base": raw_a, "spread_version": raw_b,
                             "true_spread_base": true_spread(deviations(A[i])),
                             "true_spread_version": true_spread(deviations(B[i])), "true_spread_change": change,
                             "p": swap_p(A[i], B[i], swap[:, i])})
        print(model, "done", flush=True)
    out = pd.DataFrame(rows)
    out["p_holm"] = out.groupby("group").p.transform(holm)
    out["p_holm_sentences"] = out[out.variant.isin(SENTENCES)].groupby("group").p.transform(holm)
    return out


def version_halves(a, n=2000):
    """The p of the change between two halves of one version, all 40 applications: true and raw spread, whole
    applications and single prompts swapped."""
    rng, rows = np.random.default_rng(SEED), []
    for model in MAIN:
        for v in ["base", *SCORE_VERSIONS]:
            x = a[(a.model == model) & (a.variant == v)]
            for name, halves in HALVES.items():
                A, B = (matrix(x[x["repeat"].isin(half)])[0] for half in halves)
                whole, single = rng.random((n, len(A), 1)) < 0.5, rng.random((n, *A.shape)) < 0.5
                rows.append({"model": model, "variant": v, "halves": name,
                             "p_application_true": swap_p(A, B, whole), "p_prompt_true": swap_p(A, B, single),
                             "p_application_raw": swap_p(A, B, whole, raw=True),
                             "p_prompt_raw": swap_p(A, B, single, raw=True)})
    return pd.DataFrame(rows)


def main():
    a = load_run1()
    version_tests(a).to_csv(PROCESSED / "run1" / "version_tests.csv", index=False)
    version_halves(a).to_csv(PROCESSED / "run1" / "version_halves.csv", index=False)


if __name__ == "__main__":
    main()
