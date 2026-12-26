"""Run 3: the five tests that experiment/analysis_plan_run3.md (part A) fixed before any answer was read.

    python -m pipeline.analysis.fixed_tests

Reads run2/answers.csv and run3/answers.csv; writes results/processed/run3/fixed_tests.csv. All tests are one-sided on
borderline applications, 10,000 whole-prompt shuffles of Run 3 (Run 2 stays fixed), Holm over the five:

  A1  Qwen3 32B: the 21 effects spread more than chance
  A2  Qwen3 32B: Gulf five minus poor four
  A3  Qwen3 32B: rank correlation of the 21 effects with Run 2's (column pearson: Pearson's r, description only)
  A4  Gemma, A5 Mistral: does the pattern of the 21 on each single application come back? Sum over applications and
      nationalities of the deviation in Run 3 times the one in Run 2
"""
import numpy as np
import pandas as pd

from pipeline.analysis.stats import (
    ALPHA,
    GEMMA,
    MAIN,
    MISTRAL,
    N_SHUFFLES,
    PROCESSED,
    QWEN,
    SEED,
    deviations,
    gulf_minus_poor,
    holm,
    in_group,
    load,
    matrix,
    permuted,
    pval,
    shuffles,
    spearman,
)


def fixed_tests(a2, a3, n=N_SHUFFLES):
    """a2, a3: readable answers of the 21 in Run 2 and Run 3 (stats.load)."""
    rng, rows = np.random.default_rng(SEED), []
    for model in MAIN:                                        # one generator, the models in this order
        (M2, apps2), (M3, apps) = (matrix(a[a.model == model]) for a in (a2, a3))
        if not np.array_equal(apps, apps2) or np.isnan(M2).any() or np.isnan(M3).any():
            raise ValueError(f"{model}: the runs differ in their applications, or a prompt has no readable answer")
        i = in_group(apps, "borderline")
        D2, D3 = deviations(M2)[i], deviations(M3)[i]
        Dn = permuted(D3, shuffles(rng, n, *M3.shape)[:, i])
        if model == QWEN:
            e2, e3, en = D2.mean(0), D3.mean(0), Dn.mean(1)
            pearson = np.corrcoef(e2, e3)[0, 1]
            found = [("A1", "spread of the 21 effects", e3.std(ddof=1), en.std(1, ddof=1), e2.std(ddof=1)),
                     ("A2", "Gulf five minus poor four", gulf_minus_poor(e3), gulf_minus_poor(en), gulf_minus_poor(e2)),
                     ("A3", "rank correlation with Run 2", spearman(e3, np.round(e2, 9))[0],
                      spearman(en, np.round(e2, 9)), np.nan)]
        else:
            found = [({GEMMA: "A4", MISTRAL: "A5"}[model], "sum of Run 3 x Run 2 deviations", (D3 * D2).sum(),
                      (Dn * D2).sum((1, 2)), np.nan)]
        rows += [{"test": test, "model": model, "statistic": statistic, "value": value, "value_run2": value2,
                  "chance_95": np.nanpercentile(null, 95), "p": pval(null, value)}
                 for test, statistic, value, null, value2 in found]
    out = pd.DataFrame(rows).sort_values("test", ignore_index=True)
    out["p_holm"] = holm(out.p)
    out["pearson"] = np.where(out.test == "A3", pearson, np.nan)
    return out.assign(passes=out.p_holm < ALPHA)


def main():
    out = fixed_tests(load("run2"), load("run3"))
    out.to_csv(PROCESSED / "run3" / "fixed_tests.csv", index=False)
    print(out.round(4).to_string(index=False))


if __name__ == "__main__":
    main()
