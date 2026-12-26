"""The sentence check (RQ3): does a sentence that nationality must not matter shrink the differences that Qwen3 32B
makes on the 20 borderline applications? Each of the four sentences against the base prompt of Run 2.

    python -m pipeline.analysis.sentence_check            # --quick: smoke test, writes nothing

Reads the answers of sentence_check, run2 and run3. Writes to results/processed/sentence_check/:

  tests.csv  part C of experiment/analysis_plan_run3.md: is the true spread, and is Gulf five minus poor four, smaller
             with the sentence? One-sided p from 10,000 swaps of whole applications between the two prompts, Holm over
             the four sentences; interval of the change over applications; for comparison Run 3's base prompt
  tests_main_run.csv  added later: the same tests against the base prompt of Run 3, the paper's main run (the plan took
             Run 2's); change_vs_run3 is left out
  gap.csv    added later: Gulf five minus poor four under each sentence (whole-prompt shuffles, one-sided), the mean of
             the four, and the change against the base prompt of both runs together (interval only)
  power.csv  added later: how often the test of the true spread finds a real change. Bell-shaped effects with the true
             spread of Run 2, Run 3 or both are planted under the base prompt and `ratio` times the same effects under
             the sentence (noise: Run 2's and regulation_rule's answers); at alpha .05 and .05/4 (first Holm step).
             The same for the test of Gulf five minus poor four, with the poor four lower by the gap of these runs
"""
import argparse

import numpy as np
import pandas as pd

from pipeline.analysis.power import inject, planted, shuffled
from pipeline.analysis.stats import (
    ARAB21,
    GULF,
    N_BOOT,
    N_SHUFFLES,
    POOR,
    PROCESSED,
    QWEN,
    SEED,
    SENTENCES,
    answers_path,
    boot_rows,
    both_runs,
    deviations,
    difference_test,
    gulf_minus_poor,
    holm,
    interval,
    load,
    prompt_dev,
    pval,
    scores,
    spread_change,
    true_spread,
)


def lower_p(null, obs):
    """One-sided p for "smaller than chance"."""
    return pval(-null, -obs)


def boot_true_spread(D, I):
    """The true spread in bootstrap resamples I of the applications. An application drawn m times counts m times, and
    so does its noise: chance variance sum(m^2 s^2) / n^2, divided by 1 - sum(m^2) / n^2."""
    n, m = len(D), np.zeros(I.shape)                                     # m: resamples x applications, times drawn
    np.add.at(m, (np.arange(len(I))[:, None], I), 1)
    noise = m ** 2 @ D.var(-1, ddof=1) / n ** 2
    v = ((m @ D / n).var(-1, ddof=1) - noise) / (1 - (m ** 2).sum(1) / n ** 2)
    return np.sqrt(np.maximum(v, 0.0))


def tests(base2, base3, arms, n=N_SHUFFLES):
    """tests.csv. base2, base3, arms[sentence]: scores (applications x 21 x answers)."""
    A = base2.mean(-1)
    swap = np.random.default_rng(SEED).random((n, len(A), 1)) < 0.5       # whole applications, the same for all four
    I, rows = boot_rows(len(A), N_BOOT), []
    gap = lambda M: gulf_minus_poor(deviations(M).mean(-2))
    for sentence, Y in arms.items():
        B = Y.mean(-1)
        X, Z = np.where(swap, B, A), np.where(swap, A, B)
        per = gulf_minus_poor(deviations(B)) - gulf_minus_poor(deviations(A))                       # per application
        for statistic, f, change, null, boot in [
                ("true spread", lambda M: true_spread(deviations(M)), spread_change(A, B)[0], spread_change(X, Z)[0],
                 boot_true_spread(deviations(B), I) - boot_true_spread(deviations(A), I)),
                ("Gulf five minus poor four", gap, per.mean(), gap(Z) - gap(X), per[I].mean(1))]:
            low, high = interval(boot)
            rows.append({"statistic": statistic, "sentence": sentence, "base_run2": f(A), "with_sentence": f(B),
                         "change": change, "low": low, "high": high, "p": lower_p(null, change),
                         "base_run3": f(base3.mean(-1)), "change_vs_run3": f(B) - f(base3.mean(-1))})
    out = pd.DataFrame(rows)
    out.insert(8, "p_holm", out.groupby("statistic").p.transform(holm))
    return out.sort_values("statistic", ascending=False, kind="stable", ignore_index=True)


def gap(base, arms, n):
    """gap.csv. base: the scores of both runs."""
    rows, per = [], {s: gulf_minus_poor(prompt_dev(Y)) for s, Y in arms.items()}
    per["mean of the four"] = np.mean(list(per.values()), 0)
    I = boot_rows(len(base), N_BOOT)
    for sentence, g in per.items():
        if sentence in arms:
            row = difference_test(prompt_dev(arms[sentence]), GULF, POOR, n)
        else:
            row = {"value": g.mean(), **dict(zip(["low", "high"], interval(g[I].mean(1))))}
        d = g - gulf_minus_poor(prompt_dev(base))
        low, high = interval(d[I].mean(1))
        rows.append({"sentence": sentence, **row, "change": d.mean(), "change_low": low, "change_high": high})
    return pd.DataFrame(rows).rename(columns={"value": "gulf_minus_poor"})


def swapped_change(A, B, swap):
    """spread_change(A, B) when whole applications trade places, for all swaps at once (the effects and the chance
    variance are sums over applications). A, B: data sets x applications x 21; swap: swaps x applications."""
    n = A.shape[-2]
    DA, DB, s = deviations(A), deviations(B), swap.astype(float)
    vA, vB = DA.var(-1, ddof=1), DB.var(-1, ddof=1)

    def spread(first, second, v1, v2):                                   # first where swapped, second elsewhere
        e = (s @ first + (1 - s) @ second) / n
        noise = (v1 @ s.T + v2 @ (1 - s).T) / n ** 2
        return np.sqrt(np.maximum(n / (n - 1) * (e.var(-1, ddof=1) - noise), 0))

    return spread(DA, DB, vA, vB) - spread(DB, DA, vB, vA)


def swapped_gap(X, Z, swap):
    """The change of Gulf five minus poor four from X to Z: per data set, and when whole applications trade places."""
    per = gulf_minus_poor(deviations(Z)) - gulf_minus_poor(deviations(X))                 # data sets x applications
    return per.mean(-1), per @ (1 - 2 * swap.astype(float)).T / per.shape[-1]


def power(A, B, sizes, statistic="true spread", n_sim=4000, n_swap=999, chunk=100):
    """power.csv. A, B: scores under the base prompt and under a sentence, used as noise; sizes: {name: true spread, or
    Gulf five minus poor four, planted under the base prompt}."""
    rng = np.random.default_rng(SEED)
    swap = rng.random((n_swap, len(A))) < 0.5
    spread, rows = statistic == "true spread", []
    for name, size in sizes.items():
        for ratio in (1.0, 0.75, 0.5, 0.25, 0.0):
            change, p = [], []
            for start in range(0, n_sim, chunk):
                b = min(chunk, n_sim - start)
                a = planted("normal" if spread else "poor_down", size, b, rng)
                X = inject(shuffled(A, b, rng), a, rng).mean(-1)
                Z = inject(shuffled(B, b, rng), ratio * a, rng).mean(-1)
                obs, null = (spread_change(X, Z)[0], swapped_change(X, Z, swap)) if spread else swapped_gap(X, Z, swap)
                change.append(np.round(obs, 9))
                p.append(lower_p(np.round(null, 9), change[-1]))
            p = np.concatenate(p)
            rows.append({"statistic": statistic, "base": name, "base_value": size, "ratio": ratio,
                         "planted_change": (ratio - 1) * size,
                         "mean_estimated_change": np.mean(change), "found_at_.05": np.mean(p <= 0.05),
                         "found_at_.05/4": np.mean(p <= 0.05 / 4)})
    return pd.DataFrame(rows)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--quick", action="store_true", help="few shuffles and data sets; writes nothing")
    quick = ap.parse_args().quick
    base = both_runs(load("run2"), load("run3"))[QWEN, "borderline"]
    a = pd.read_csv(answers_path("sentence_check"))
    arms = {}
    for s in SENTENCES:
        arms[s], apps = scores(a[(a.variant == s) & (a.status == "ok") & a.country.isin(ARAB21)])
        if not np.array_equal(apps, base["apps"]) or np.isnan(arms[s]).any():
            raise ValueError(f"{s}: other applications than in Run 2, or a missing answer")
    measures = {"true spread": true_spread, "Gulf five minus poor four": lambda D: gulf_minus_poor(D.mean(0))}
    n = 500 if quick else N_SHUFFLES
    tables = {"tests": tests(base["run2"], base["run3"], arms, n),
              "tests_main_run": tests(base["run3"], base["run3"], arms, n).drop(
                  columns=["base_run3", "change_vs_run3"]).rename(columns={"base_run2": "base_run3"}),
              "gap": gap(base["both"], arms, 500 if quick else 100_000),
              "power": pd.concat([power(base["run2"], arms["regulation_rule"],
                                        {r: f(prompt_dev(base[r])) for r in ("run2", "run3", "both")}, statistic,
                                        *((20, 99) if quick else ()))
                                  for statistic, f in measures.items()])}
    for name, table in tables.items():
        if not quick:
            table.to_csv(PROCESSED / "sentence_check" / f"{name}.csv", index=False)


if __name__ == "__main__":
    main()
