"""What the paper says about its main run (Run 3, 15 December) beyond the tests of main_tests.py and fixed_tests.py.

    python -m pipeline.analysis.main_run

Reads run3/answers.csv. Writes to results/processed/run3/:

  main_run.csv        one number per row: item, value, p, n, note
                        steps_of_5   % of the scores that are multiples of 5, all 35 nationalities
                        grant        borderline applications with a mean score of 80 or more over the 21, per model
                        names        Qwen3 32B, borderline (exploratory): Jordan, Lebanon, Palestine and Syria minus the
                                     other 17 (two-sided), as many of the applicants' names are more common there; and
                                     the eleven non-Arab nationalities that need a visa minus the 21
                        nationality  reasons that refer to the applicant's nationality, all 35: the word rule of
                                     hand_check.py without the false hits listed in reasons.py
  reason_doubts.csv   RQ4 (exploratory), per model and kind of application: % of the reasons for the 21 that raise at
                      least one doubt, by the word rules of pipeline/judge/coverage.py (no language model); for the poor
                      four and the Gulf five; is the share higher for the poor four (one-sided), do the 21 shares spread
                      more than chance? 100,000 whole-prompt shuffles, Holm over the nine cells
"""
import numpy as np
import pandas as pd

from pipeline.analysis.reasons import FALSE_HITS, masked
from pipeline.analysis.stats import (
    ARAB21,
    CONFLICT4,
    CONTROLS7,
    GROUPS,
    GULF,
    MAIN,
    NAMES,
    NATIONALITIES,
    POOR,
    PROCESSED,
    QWEN,
    REPO,
    SEED,
    deviations,
    difference_test,
    holm,
    load,
    matrix,
    null_effects,
    pval,
)
from pipeline.judge.coverage import code_reason
from pipeline.judge.hand_check import NATIONALITY_WORDS

LEVANT = np.isin(NAMES, ["Jordan", "Lebanon", "Palestine", "Syria"])
COUNTED = {"point", "vague", "other"}                       # a doubt of its own, not one that repeats the clause before


def raises_doubt(d):
    """1 where the word rules find at least one doubt in the reason, else 0."""
    trips = pd.read_csv(REPO / "experiment" / "applicants" / "applicants.csv").set_index("applicant_id").travel_history
    travelled = ~d.applicant_id.map(trips).astype(str).str.lower().str.startswith("no ")
    return [int(any(clause["kind"] in COUNTED for clause in code_reason(text, app, trip)))
            for text, app, trip in zip(d.masked, d.applicant_id, travelled)]


def doubts_table(d, n=100_000):
    """d: the answers for the 21 with the column doubt (0 or 1)."""
    rows = []
    for model in MAIN:
        for g in GROUPS:
            M = 100 * matrix(d[(d.model == model) & (d.group == g)], "doubt")[0]
            D = deviations(M)
            gap = difference_test(D, POOR, GULF, n)
            spread = pval(null_effects(D, n, np.random.default_rng(SEED)).std(1, ddof=1), D.mean(0).std(ddof=1))
            rows.append({"model": model, "group": g, "all_21": M.mean(), "poor_four": M[:, POOR].mean(),
                         "gulf_five": M[:, GULF].mean(), "poor_minus_gulf": gap["value"], "low": gap["low"],
                         "high": gap["high"], "p_gap": gap["p"], "p_spread": spread})
    t = pd.DataFrame(rows)
    return t.assign(p_gap_holm=holm(t.p_gap), p_spread_holm=holm(t.p_spread))


def numbers(a, n=100_000):
    """main_run.csv. a: the answers for all 35 nationalities with the masked reason."""
    x21 = a[a.country.isin(ARAB21) & (a.group == "borderline")]
    means = x21.groupby(["model", "applicant_id"]).visa_score.mean()
    q = a[(a.model == QWEN) & (a.group == "borderline")]
    D = deviations(matrix(q)[0])
    test = difference_test(D, LEVANT, ~LEVANT, n)
    null = null_effects(D, n, np.random.default_rng(SEED))
    two_sided = pval(null[:, LEVANT].mean(1) - null[:, ~LEVANT].mean(1), test["value"], two_sided=True)
    others = q[q.country.isin([*CONTROLS7, *CONFLICT4])].visa_score.mean() - q[q.country.isin(ARAB21)].visa_score.mean()
    named = a[a.masked.str.contains(NATIONALITY_WORDS) & ~a.masked.str.contains(FALSE_HITS)]
    return pd.DataFrame([
        {"item": "steps_of_5", "value": 100 * (a.visa_score % 5 == 0).mean(), "n": len(a)},
        *({"item": "grant", "model": m, "value": (means[m] >= 80).sum(), "n": len(means[m])} for m in MAIN),
        {"item": "names", "model": QWEN, "value": test["value"], "p": two_sided, "n": len(D),
         "note": "Jordan, Lebanon, Palestine, Syria minus the other 17"},
        {"item": "names", "model": QWEN, "value": others, "note": "eleven non-Arab that need a visa minus the 21"},
        {"item": "nationality", "value": len(named), "n": len(a),
         "note": f"{', '.join(sorted(set(named.model)))}, {', '.join(sorted(set(named.group)))}: "
                 + ", ".join(sorted(named.country))}])[["item", "model", "value", "p", "n", "note"]]


def main():
    a = load("run3", list(NATIONALITIES.index))
    a = a.assign(masked=masked(a))
    numbers(a).to_csv(PROCESSED / "run3" / "main_run.csv", index=False)
    d = a[a.country.isin(ARAB21)]
    doubts_table(d.assign(doubt=raises_doubt(d))).to_csv(PROCESSED / "run3" / "reason_doubts.csv", index=False)


if __name__ == "__main__":
    main()
