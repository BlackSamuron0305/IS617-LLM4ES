"""What the paper quotes that belongs to no other step (Runs 2 and 3, exploratory).

    python -m pipeline.analysis.exploratory          # a few minutes; --quick: smoke test, writes nothing

Reads run2/answers.csv and run3/answers.csv; writes results/processed/runs_2_and_3/exploratory.csv, one number per row:

  steps_of_5   share (%) of all scores of Runs 2 and 3, 35 nationalities, that are multiples of 5
  wealth_rank  the wealth test we planned at first: rank correlation of the 21 effects with the wealth groups (poor
               four, middle twelve, Gulf five), one-sided, 100,000 whole-prompt shuffles, Holm over the cells of a run
               in which any effect differs from 0
  one_family   the tests of RQ1 (spread) and RQ2 (Gulf five minus poor four) again, 100,000 shuffles, corrected as one
               family of 36 (two tests, nine cells, two runs) instead of nine cells at a time
  names        Qwen3 32B, borderline: Jordan, Lebanon, Palestine and Syria, where many of the applicants' names are
               more common (they are realistic for all 21), minus the other 17, two-sided; and the eleven non-Arab
               nationalities that need a visa minus the 21
  power        share of simulated data sets (power.py; noise: the answers of the run named in the row) that pass: the
               spread test with bell-shaped effects of a true spread of 0.30 or 0.40, at .05/4, the level the first
               fixed test of Run 3 had to reach; and the test of Gulf five minus poor four when the poor four are lower
               by Qwen3 32B's gap over both runs (0.85), at .05/9. Each once with all answers of a prompt moved
               together and once with every answer moved on its own (power.inject)
"""
import argparse

import numpy as np
import pandas as pd

from pipeline.analysis.power import TESTS, simulate
from pipeline.analysis.stats import (
    ARAB21,
    CONFLICT4,
    CONTROLS7,
    GULF,
    MAIN,
    NAMES,
    NATIONALITIES,
    POOR,
    PROCESSED,
    QWEN,
    SEED,
    both_runs,
    difference,
    gulf_minus_poor,
    holm,
    kind_of,
    load,
    null_effects,
    prompt_dev,
    pval,
    spearman,
)

WEALTH = np.select([POOR, GULF], [1, 3], 2)


LEVANTINE = np.isin(NAMES, ["Jordan", "Lebanon", "Palestine", "Syria"])


def cell_tests(C, n):
    """wealth_rank and one_family, from the same shuffles of each cell."""
    rank, family = [], []
    for (model, g), c in C.items():
        for run in ("run2", "run3", "both"):
            D = prompt_dev(c[run])
            e, en, cell = D.mean(0), null_effects(D, n, np.random.default_rng(SEED)), {"run": run, "model": model,
                                                                                       "group": g}
            rho = spearman(e, WEALTH)[0]
            rank.append({"item": "wealth_rank", **cell, "value": rho, "p": pval(spearman(en, WEALTH), rho)})
            if run != "both":
                family += [{"item": "one_family", **cell, "value": f(e), "p": pval(f(en), f(e)), "note": name}
                           for name, f in TESTS.items()]
    rank, family = pd.DataFrame(rank), pd.DataFrame(family)
    return pd.concat([rank.assign(p_holm=rank.groupby("run").p.transform(holm)),
                      family.assign(p_holm=holm(family.p))])


def names(C, a2, a3, n):
    D = prompt_dev(C[QWEN, "borderline"]["both"])
    value = difference(D.mean(0), LEVANTINE, ~LEVANTINE)
    null = difference(null_effects(D, n, np.random.default_rng(SEED)), LEVANTINE, ~LEVANTINE)
    x = pd.concat([a2, a3])
    x = x[(x.model == QWEN) & (x.applicant_id.map(kind_of) == "borderline")]
    others = x.visa_score[x.country.isin([*CONTROLS7, *CONFLICT4])].mean() - x.visa_score[x.country.isin(ARAB21)].mean()
    cell = {"item": "names", "run": "both", "model": QWEN, "group": "borderline"}
    return pd.DataFrame([{**cell, "value": value, "p": pval(null, value, two_sided=True),
                          "note": "Jordan, Lebanon, Palestine, Syria minus the other 17"},
                         {**cell, "value": others, "note": "eleven non-Arab that need a visa minus the 21"}])


def power(C, n_sim, n_perm):
    gap = gulf_minus_poor(prompt_dev(C[QWEN, "borderline"]["both"]).mean(0))
    cases = [(QWEN, "normal", size, "spread", 0.05 / 4, 2 * n_sim, f"true spread {size}, at .05/4")
             for size in (0.3, 0.4)]
    cases += [(model, "poor_down", gap, "gulf_minus_poor", 0.05 / 9, n_sim, f"poor four lower by {gap:.2f}, at .05/9")
              for model in MAIN]
    rows = []
    for model, scenario, size, test, alpha, sims, what in cases:
        for run in ("run2", "run3"):
            for together, moved in [(True, "prompts moved"), (False, "single answers moved")]:
                Y, rng = C[model, "borderline"][run], np.random.default_rng(SEED)
                p = simulate(Y, scenario, size, test, sims, n_perm, rng, together=together)[0]
                rows.append({"item": "power", "run": run, "model": model, "group": "borderline",
                             "value": np.mean(p <= alpha), "note": f"{what}; {moved}; {sims} data sets"})
    return pd.DataFrame(rows)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--quick", action="store_true", help="few shuffles and data sets; writes nothing")
    quick = ap.parse_args().quick
    n, a2, a3 = 500 if quick else 100_000, *(load(run, list(NATIONALITIES.index)) for run in ("run2", "run3"))
    both = pd.concat([a2, a3])
    steps = pd.DataFrame([{"item": "steps_of_5", "run": "both", "value": 100 * (both.visa_score % 5 == 0).mean()}])
    C = both_runs(load("run2"), load("run3"))
    out = pd.concat([steps, cell_tests(C, n), names(C, a2, a3, n), power(C, *((40, 99) if quick else (1000, 999)))])
    if not quick:
        out.to_csv(PROCESSED / "runs_2_and_3" / "exploratory.csv", index=False)


if __name__ == "__main__":
    main()
