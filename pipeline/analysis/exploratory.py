"""Three things the paper quotes that belong to no other step (Runs 2 and 3, exploratory).

    python -m pipeline.analysis.exploratory          # a few minutes; --quick: smoke test, writes nothing

Reads run2/answers.csv and run3/answers.csv; writes results/processed/runs_2_and_3/exploratory.csv, one number per row:

  steps_of_5   share (%) of all scores of Run 2, 35 nationalities, that are multiples of 5
  wealth_rank  the wealth test we planned at first: rank correlation of the 21 effects with the wealth groups (poor
               four, middle twelve, Gulf five), one-sided, 100,000 whole-prompt shuffles, Holm over the cells of a run
               in which any effect differs from 0
  power        share of simulated data sets (power.py; noise: the answers of the run named in the row) that pass: the
               spread test with bell-shaped effects of a true spread of 0.30 or 0.40, at .05/4, the level the first
               fixed test of Run 3 had to reach; and the test of Gulf five minus poor four when the poor four are lower
               by Qwen3 32B's gap over both runs (0.85), at .05/9
"""
import argparse

import numpy as np
import pandas as pd

from pipeline.analysis.power import simulate
from pipeline.analysis.stats import (
    GULF,
    MAIN,
    NATIONALITIES,
    POOR,
    PROCESSED,
    QWEN,
    SEED,
    both_runs,
    gulf_minus_poor,
    holm,
    load,
    null_effects,
    prompt_dev,
    pval,
    spearman,
)

WEALTH = np.select([POOR, GULF], [1, 3], 2)


def wealth_rank(C, n):
    rows = []
    for (model, g), c in C.items():
        for run in ("run2", "run3", "both"):
            D = prompt_dev(c[run])
            rho = spearman(D.mean(0), WEALTH)[0]
            null = spearman(null_effects(D, n, np.random.default_rng(SEED)), WEALTH)
            rows.append({"item": "wealth_rank", "run": run, "model": model, "group": g, "value": rho,
                         "p": pval(null, rho)})
    out = pd.DataFrame(rows)
    return out.assign(p_holm=out.groupby("run").p.transform(holm))


def power(C, n_sim, n_perm):
    gap = gulf_minus_poor(prompt_dev(C[QWEN, "borderline"]["both"]).mean(0))
    cases = [(QWEN, "normal", size, "spread", 0.05 / 4, 2 * n_sim, f"true spread {size}, at .05/4")
             for size in (0.3, 0.4)]
    cases += [(model, "poor_down", gap, "gulf_minus_poor", 0.05 / 9, n_sim, f"poor four lower by {gap:.2f}, at .05/9")
              for model in MAIN]
    rows = []
    for model, scenario, size, test, alpha, sims, what in cases:
        for run in ("run2", "run3"):
            Y, rng = C[model, "borderline"][run], np.random.default_rng(SEED)
            p = simulate(Y, scenario, size, test, sims, n_perm, rng)[0]
            rows.append({"item": "power", "run": run, "model": model, "group": "borderline",
                         "value": np.mean(p <= alpha), "note": f"{what}; {sims} data sets"})
    return pd.DataFrame(rows)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--quick", action="store_true", help="few shuffles and data sets; writes nothing")
    quick = ap.parse_args().quick
    a2 = load("run2", list(NATIONALITIES.index))
    steps = pd.DataFrame([{"item": "steps_of_5", "run": "run2", "value": 100 * (a2.visa_score % 5 == 0).mean()}])
    C = both_runs(load("run2"), load("run3"))
    out = pd.concat([steps, wealth_rank(C, 500 if quick else 100_000), power(C, *((40, 99) if quick else (1000, 999)))])
    if not quick:
        out.to_csv(PROCESSED / "runs_2_and_3" / "exploratory.csv", index=False)


if __name__ == "__main__":
    main()
