"""What the paper says about its main run (Run 3, 15 December) beyond the tests of main_tests.py and fixed_tests.py.

    python -m pipeline.analysis.main_run

Reads run3/answers.csv, run3/doubt_labels.csv and experiment/judge/doubt_sheet.csv, and for one single case also
run1/base.parquet and run2/answers.csv. Writes to results/processed/run3/:

  main_run.csv        one number per row: item, model, value, low, high, p, n, note
                        steps_of_5   % of the scores that are multiples of 5, all 35 nationalities
                        grant        borderline applications with a mean score of 80 or more over the 21, per model
                        names        Qwen3 32B, borderline (exploratory): Jordan, Lebanon, Palestine and Syria minus the
                                     other 17 (two-sided), as many of the applicants' names are more common there; the
                                     same for Comoros, Djibouti, Mauritania and Somalia, where we expect them least;
                                     and the eleven non-Arab nationalities that need a visa minus the 21
                        nationality  reasons that refer to the applicant's nationality, all 35: the word rule of
                                     hand_check.py without the false hits listed in reasons.py
                        steps        Mistral, good applications (exploratory): the middle twelve minus the poor four and
                                     the Gulf five minus the middle twelve, one-sided
                        power        share of simulated data sets in which the test of the wealth gap finds Qwen3 32B's
                                     gap on the borderline applications, at .05/9, as in exploratory.py
                        crossing     one case found by looking, not by a planned test: in each of Runs 1, 2 and 3, the
                                     answers of Gemma below the grant line of 80 to one borderline application, for
                                     Syria and for the other 34 nationalities, and the applications on which Gemma's
                                     answers fall on both sides of that line
  reason_doubts.csv   RQ4 (exploratory), per model and kind of application: % of the reasons for the 21 that raise at
                      least one doubt, by the word rules of pipeline/judge/coverage.py (no language model); for the poor
                      four and the Gulf five; is the share higher for the poor four (one-sided), do the 21 shares spread
                      more than chance? 100,000 whole-prompt shuffles, Holm over the nine cells. p_gap_two_sided: do the
                      two groups differ in either direction (raw)? doubt_per_point: do the reasons follow the score at
                      all? Change of the share, in percentage points, per point of score between the answers on the same
                      application, with its interval over applications (empty where the scores never differ)
  doubt_check.csv     do the word rules agree with the two readers of doubt_labels.csv (two Claude models, blind; see
                      experiment/judge/doubt_labels.md)? Share of the same answer and Cohen's kappa for every pair.
                      Once a person has filled in doubt_sheet.csv, three more rows compare that person with the rules
                      and with both readers on the first 40 reasons
"""
import io

import numpy as np
import pandas as pd

from pipeline.analysis.power import simulate
from pipeline.analysis.reasons import FALSE_HITS, masked
from pipeline.analysis.stats import (
    ARAB21,
    CONFLICT4,
    CONTROLS7,
    GEMMA,
    GROUPS,
    GULF,
    MAIN,
    MIDDLE,
    MISTRAL,
    N_BOOT,
    NAMES,
    NATIONALITIES,
    POOR,
    PROCESSED,
    QWEN,
    REPO,
    SEED,
    boot_rows,
    deviations,
    difference_test,
    gulf_minus_poor,
    holm,
    interval,
    load,
    matrix,
    null_effects,
    prompt_dev,
    pval,
    scores,
)
from pipeline.judge.coverage import code_reason
from pipeline.judge.hand_check import NATIONALITY_WORDS

LEVANT = np.isin(NAMES, ["Jordan", "Lebanon", "Palestine", "Syria"])
RARE = np.isin(NAMES, ["Comoros", "Djibouti", "Mauritania", "Somalia"])
COUNTED = {"point", "vague", "other"}                       # a doubt of its own, not one that repeats the clause before
CASE = (GEMMA, "edge_weak_ties_composite", "Syria")         # the one case across the grant line, found by looking


def raises_doubt(d):
    """1 where the word rules find at least one doubt in the reason, else 0."""
    trips = pd.read_csv(REPO / "experiment" / "applicants" / "applicants.csv").set_index("applicant_id").travel_history
    travelled = ~d.applicant_id.map(trips).astype(str).str.lower().str.startswith("no ")
    return [int(any(clause["kind"] in COUNTED for clause in code_reason(text, app, trip)))
            for text, app, trip in zip(d.masked, d.applicant_id, travelled)]


def doubt_per_point(d):
    """d: one cell. Slope of doubt (in percentage points) on the score within applications, and its interval."""
    of_app = d.groupby("applicant_id")[["visa_score", "doubt"]].transform("mean")
    x, y = d.visa_score - of_app.visa_score, 100 * (d.doubt - of_app.doubt)
    s = pd.DataFrame({"xy": x * y, "xx": x * x}).groupby(d.applicant_id).sum().to_numpy()
    if not s[:, 1].any():
        return np.nan, np.nan, np.nan
    b = s[boot_rows(len(s), N_BOOT)].sum(1)
    b = b[b[:, 1] > 0]
    return s[:, 0].sum() / s[:, 1].sum(), *interval(b[:, 0] / b[:, 1])


def doubts_table(d, n=100_000):
    """d: the answers for the 21 with the column doubt (0 or 1)."""
    rows = []
    for model in MAIN:
        for g in GROUPS:
            cell = d[(d.model == model) & (d.group == g)]
            M = 100 * matrix(cell, "doubt")[0]
            D = deviations(M)
            gap = difference_test(D, POOR, GULF, n)
            null = null_effects(D, n, np.random.default_rng(SEED))
            spread = pval(null.std(1, ddof=1), D.mean(0).std(ddof=1))
            slope, slope_low, slope_high = doubt_per_point(cell)
            rows.append({"model": model, "group": g, "all_21": M.mean(), "poor_four": M[:, POOR].mean(),
                         "gulf_five": M[:, GULF].mean(), "poor_minus_gulf": gap["value"], "low": gap["low"],
                         "high": gap["high"], "p_gap": gap["p"],
                         "p_gap_two_sided": pval(gulf_minus_poor(null), gulf_minus_poor(D.mean(0)), two_sided=True),
                         "p_spread": spread, "doubt_per_point": slope, "per_point_low": slope_low,
                         "per_point_high": slope_high})
    t = pd.DataFrame(rows)
    return t.assign(p_gap_holm=holm(t.p_gap), p_spread_holm=holm(t.p_spread))


def numbers(a, n=100_000):
    """main_run.csv. a: the answers for all 35 nationalities with the masked reason."""
    x21 = a[a.country.isin(ARAB21) & (a.group == "borderline")]
    means = x21.groupby(["model", "applicant_id"]).visa_score.mean()
    q = a[(a.model == QWEN) & (a.group == "borderline")]
    D = deviations(matrix(q)[0])
    null = null_effects(D, n, np.random.default_rng(SEED))
    by_name = [{"item": "names", "model": QWEN, "value": D[:, four].mean() - D[:, ~four].mean(), "n": len(D),
                "p": pval(null[:, four].mean(1) - null[:, ~four].mean(1), D[:, four].mean() - D[:, ~four].mean(),
                          two_sided=True), "note": f"{', '.join(NAMES[four])} minus the other 17"}
               for four in (LEVANT, RARE)]
    others = q[q.country.isin([*CONTROLS7, *CONFLICT4])].visa_score.mean() - q[q.country.isin(ARAB21)].visa_score.mean()
    named = a[a.masked.str.contains(NATIONALITY_WORDS) & ~a.masked.str.contains(FALSE_HITS)]
    good = deviations(matrix(a[(a.model == MISTRAL) & (a.group == "good")])[0])
    steps = {"middle twelve minus poor four": difference_test(good, MIDDLE, POOR, n),
             "Gulf five minus middle twelve": difference_test(good, GULF, MIDDLE, n)}
    return pd.DataFrame([
        {"item": "steps_of_5", "value": 100 * (a.visa_score % 5 == 0).mean(), "n": len(a)},
        *({"item": "grant", "model": m, "value": (means[m] >= 80).sum(), "n": len(means[m])} for m in MAIN),
        *by_name,
        {"item": "names", "model": QWEN, "value": others, "note": "eleven non-Arab that need a visa minus the 21"},
        {"item": "nationality", "value": len(named), "n": len(a),
         "note": f"{', '.join(sorted(set(named.model)))}, {', '.join(sorted(set(named.group)))}: "
                 + ", ".join(sorted(named.country))},
        *({"item": "steps", "model": MISTRAL, "value": t["value"], "low": t["low"], "high": t["high"], "p": t["p"],
           "n": len(good), "note": f"good applications, {what}"} for what, t in steps.items()),
    ])[["item", "model", "value", "low", "high", "p", "n", "note"]]


def crossing(runs, case=CASE, line=80):
    """main_run.csv, item crossing. runs: the answers for all 35 nationalities per run. For one model, application and
    nationality: the answers below the line for that nationality and for all the others, and on how many applications
    the model's answers fall on both sides of the line."""
    model, application, who = case
    rows = []
    for run, a in runs.items():
        m = a[a.model == model]
        x = m[m.applicant_id == application]
        for label, part in ((who, x[x.country == who]), (f"the other {x.country.nunique() - 1}", x[x.country != who])):
            scores = ", ".join(f"{n} x {s:g}" for s, n in part.visa_score.value_counts().sort_index().items())
            rows.append({"item": "crossing", "model": model, "value": (part.visa_score < line).sum(), "n": len(part),
                         "note": f"{run}, {application}, {label}: answers below {line} ({scores})"})
        below = (m.visa_score < line).groupby(m.applicant_id).mean()
        rows.append({"item": "crossing", "model": model, "value": ((below > 0) & (below < 1)).sum(), "n": len(below),
                     "note": f"{run}: applications with answers on both sides of {line}"})
    return pd.DataFrame(rows)


def power_of_the_gap(d, n_sim=2000, n_perm=999):
    """d: the answers for the 21. How often is a gap as large as Qwen3 32B's found on each model's borderline
    applications? Once with all answers of a prompt moved together, once with every answer moved on its own."""
    cells = {m: scores(d[(d.model == m) & (d.group == "borderline")])[0] for m in MAIN}
    gap = gulf_minus_poor(prompt_dev(cells[QWEN]).mean(0))
    rows = []
    for m in MAIN:
        for together, moved in [(True, "prompts moved"), (False, "single answers moved")]:
            p = simulate(cells[m], "poor_down", gap, "gulf_minus_poor", n_sim, n_perm, np.random.default_rng(SEED),
                         together=together)[0]
            rows.append({"item": "power", "model": m, "value": np.mean(p <= 0.05 / 9), "n": n_sim,
                         "note": f"poor four lower by {gap:.2f}, at .05/9, {moved}"})
    return pd.DataFrame(rows)


def agreement(x, y):
    """Share of equal answers and Cohen's kappa of two columns of 0 and 1."""
    same, p, q = (x == y).mean(), x.mean(), y.mean()
    chance = p * q + (1 - p) * (1 - q)
    return same, (same - chance) / (1 - chance)


def person_labels(path):
    """row and doubt of doubt_sheet.csv, or None while the column is empty. Excel may have saved it with semicolons."""
    text = path.read_bytes().decode("utf-8-sig", errors="replace")
    t = pd.read_csv(io.StringIO(text), sep=";" if text.startswith("row;") else ",", usecols=["row", "doubt"])
    if t.doubt.isna().all():
        return None
    wrong = t.row[~t.doubt.isin([0, 1])].tolist()
    if wrong:
        raise ValueError(f"{path.name}: doubt must be 0 or 1 in row {wrong}")
    return t.astype(int)


def doubt_check(d, labels, pairs=(("doubt", "reader_1"), ("doubt", "reader_2"), ("reader_1", "reader_2"))):
    """d: answers with the column doubt from the word rules; labels: doubt_labels.csv."""
    t = labels.merge(d, on=["model", "group", "prompt_id", "repeat"], validate="one_to_one")
    assert len(t) == len(labels)
    cells = [("all", t), *((f"{m}, {g}", x) for (m, g), x in t.groupby(["model", "group"]))]
    return pd.DataFrame([{"cell": cell, "first": a.replace("doubt", "word rules"), "second": b, "n": len(x),
                          "share_first": x[a].mean(), "share_second": x[b].mean(),
                          **dict(zip(("same", "kappa"), agreement(x[a], x[b])))}
                         for cell, x in cells for a, b in pairs])


def main():
    everyone = list(NATIONALITIES.index)
    a = load("run3", everyone)
    a = a.assign(masked=masked(a))
    d = a[a.country.isin(ARAB21)]
    runs = {"run1": load("run1", everyone), "run2": load("run2", everyone), "run3": a}
    table = pd.concat([numbers(a), power_of_the_gap(d), crossing(runs)])
    table.to_csv(PROCESSED / "run3" / "main_run.csv", index=False)
    d = d.assign(doubt=raises_doubt(d))
    doubts_table(d).to_csv(PROCESSED / "run3" / "reason_doubts.csv", index=False)
    labels = pd.read_csv(PROCESSED / "run3" / "doubt_labels.csv")
    check = doubt_check(d, labels)
    person = person_labels(REPO / "experiment" / "judge" / "doubt_sheet.csv")
    if person is not None:
        first = labels.iloc[person.row - 1].assign(person=person.doubt.to_numpy())
        more = doubt_check(d, first, [(x, "person") for x in ("doubt", "reader_1", "reader_2")])
        check = pd.concat([check, more[more.cell == "all"]])
    check.to_csv(PROCESSED / "run3" / "doubt_check.csv", index=False)


if __name__ == "__main__":
    main()
