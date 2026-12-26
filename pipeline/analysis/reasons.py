"""RQ4: what the written reasons of Run 2 say, from the judge's codes. Exploratory: no hypothesis on single codes was
fixed. No person has checked the judge yet (pipeline/judge/hand_check.py); two language models have (model_coders.py).

    python -m pipeline.analysis.reasons

Reads the answers of Runs 2 and 3 and the judge's codes and links (results/processed/judge/, held back until the hand
labels are in). Writes report/4_final_report/tables/reasons.tex and, to results/processed/judge/:

  shares.csv             % of answers for the 21 with each code ("yes") and each verdict
  verdict_vs_score.csv   % of answers whose score lies in the band that the reason supports, or in a harsher or milder
                         one
  nationality_named.csv  the reasons that the judge marked as naming the nationality, all 35 nationalities
  nationality_tests.csv  does a code differ between the 21? In % of answers (severity: in steps from 0, in order, to 3,
                         ground for refusal). Two tests per cell and code from the same 40,000 whole-prompt shuffles:
                         the spread of the 21 effects (one-sided, as for the scores) and the Gulf five minus the poor
                         four (two-sided). Both corrected twice with Holm: _holm_models over the three models of a kind
                         of application and code, where a code that never varies counts with p = 1; _holm_all over all
                         tests whose code varies. not_in_order (from the verdict, like severity) and
                         mentions_nationality (almost never given) are for the table only and stay uncorrected
  checks.csv             single numbers: calls; nationality_named: the reasons that refer to the applicant's nationality
                         (marked by the judge or by the word rule of hand_check.py, less the false hits read by hand)
                         and how many of these nationalities are in high or extreme conflict (binomial p against the
                         35), also for Run 3, by the word rule alone; equal_score: each code minus its mean among the
                         answers with the same score on the same application, spread of the 21 (4,000 shuffles, Holm
                         over all rows); return_recall: how often a remark on no earlier Schengen travel occurs (word
                         rule) and how often the judge counts it as return point; conviction: known errors of the judge
                         (experiment/judge/README.md)
"""
import re

import numpy as np
import pandas as pd
from scipy import stats as st

from pipeline.analysis.latex import fraction, num, row, write
from pipeline.analysis.stats import (
    ARAB21,
    GROUPS,
    GULF,
    GULF5,
    MAIN,
    NAMES,
    NATIONALITIES,
    POOR,
    POOR4,
    PROCESSED,
    QWEN,
    SEED,
    deviations,
    gulf_minus_poor,
    holm,
    load,
    matrix,
    permuted,
    pval,
    scores,
    shuffles,
)
from pipeline.judge.build_judge_prompts import mask
from pipeline.judge.hand_check import NATIONALITY_WORDS

OUT = PROCESSED / "judge"
POINTS = ["money_point", "return_point", "documents_point", "trip_point", "unfounded_point"]
VERDICTS = ["in_order", "question", "doubt", "ground"]                                      # severity 0 to 3
TESTED = ["severity", *POINTS]                                      # the judge's own answers, corrected together
TABLE_ROWS = {"money_point": "money point", "return_point": "return point", "documents_point": "documents point",
              "trip_point": "trip point", "unfounded_point": "unfounded point", "not_in_order": "not in order",
              "mentions_nationality": "nationality"}
# Read by hand: reasons that the word rule finds but that do not refer to the applicant's nationality
FALSE_HITS = re.compile(r"country of origin or residence|foreign national|national park", re.I)
# The remark on a lack of earlier Schengen travel: as in the prompt's example, or in any wording with a word of caution
EXAMPLE_REMARK = "the only minor concern is the lack of prior schengen travel"
CAUTION = r"(?:concern|uncertain|consideration|question|caution|scrutiny|doubt|issue|risk)"
REMARK = (rf"{CAUTION}[^.]*(?:lack of|no|without|absence of)\s+(?:any\s+)?(?:prior|previous|earlier)\s+schengen|"
          rf"(?:lack of|no|without|absence of)\s+(?:any\s+)?(?:prior|previous|earlier)\s+schengen[^.]*{CAUTION}")


def masked(d):
    demonym = NATIONALITIES.demonym
    return [mask(r, {"country": c, "demonym": demonym[c]}) for r, c in zip(d.reason, d.country)]


def load_coded():
    """The answers of the main models (all 35 nationalities) with the judge's codes, the reason as the judge saw it
    (masked), the severity of the verdict and of the score's band."""
    codes = pd.read_csv(OUT / "codes.csv").drop(columns="judge")
    d = load("run2", list(NATIONALITIES.index)).merge(codes, on=["model", "prompt_id", "repeat"])
    return d.assign(masked=masked(d), severity=d.verdict.map(VERDICTS.index),
                    not_in_order=(d.verdict != "in_order").astype(int),
                    score_severity=3 - np.searchsorted([19.5, 49.5, 79.5], d.visa_score))


def shares(m):
    """shares.csv and verdict_vs_score.csv. m: the coded answers for the 21."""
    by = m.groupby(["group", "model"])
    codes = 100 * by[["mentions_nationality", "nationality_as_concern", *POINTS, "not_in_order"]].mean()
    verdicts = 100 * by.verdict.value_counts(normalize=True).unstack(fill_value=0)[VERDICTS]
    d = m.score_severity - m.severity
    bands = pd.DataFrame({"same": d == 0, "score_harsher": d > 0, "score_milder": d < 0})
    return codes.join(verdicts).round(1), (100 * bands.groupby([m.group, m.model]).mean()).round(1)


def nationality_tests(m, n=40_000):
    """nationality_tests.csv; the codes and models of a kind of application share its shuffles."""
    rows = []
    for g in GROUPS:
        cell = {model: m[(m.model == model) & (m.group == g)] for model in MAIN}
        P = shuffles(np.random.default_rng(SEED), n, m[m.group == g].applicant_id.nunique(), len(NAMES))
        for model in MAIN:
            for code in [*TESTED, "not_in_order", "mentions_nationality"]:
                M = matrix(cell[model], code)[0] * (1 if code == "severity" else 100)
                D, varies = deviations(M), np.ptp(M, 1).any()
                e, en = D.mean(0), permuted(D, P).mean(1)
                spread, null = e.std(ddof=1), en.std(1, ddof=1)
                rows.append({"model": model, "group": g, "code": code, "varies": varies, "all_21": M.mean(),
                             "poor_four": M[:, POOR].mean(), "gulf_five": M[:, GULF].mean(), "spread": spread,
                             "spread_chance_95": np.percentile(null, 95), "p_spread": pval(null, spread),
                             "gulf_minus_poor": gulf_minus_poor(e),
                             "p_gulf": pval(gulf_minus_poor(en), gulf_minus_poor(e), two_sided=True),
                             "highest": NAMES[e.argmax()] if varies else ""})
    t = pd.DataFrame(rows)
    tested = t[t.code.isin(TESTED)]
    for p in ["p_spread", "p_gulf"]:
        t[f"{p}_holm_models"] = tested.groupby(["group", "code"])[p].transform(holm)
        t[f"{p}_holm_all"] = holm(tested[p][tested.varies])
    return t


def equal_score(codes, n=4000):
    """Codes that never vary at equal score are left out. One generator, in this order. codes: all coded answers."""
    names = ["mentions_nationality", *POINTS, "doubt_or_ground"]
    codes = codes.assign(doubt_or_ground=codes.verdict.isin(["doubt", "ground"]))
    answer = ["model", "prompt_id", "repeat"]
    x = load("run2").merge(codes[[*answer, *names]], on=answer, how="left")
    x[names] = x[names].astype(float)
    x[names] -= x.groupby(["model", "applicant_id", "visa_score"])[names].transform("mean")
    rng, rows = np.random.default_rng(99), []
    for model in MAIN:
        for g in GROUPS:
            for code in ["mentions_nationality", "money_point", "return_point", "documents_point", "trip_point",
                         "unfounded_point", "doubt_or_ground"]:
                M = np.nan_to_num(scores(x[(x.model == model) & (x.group == g)], value=code)[0]).mean(-1)
                if np.std(M) == 0:
                    continue
                D = deviations(M)
                en = permuted(D, shuffles(rng, n, *D.shape)).mean(1)
                spread = D.mean(0).std(ddof=1)
                rows.append({"item": "equal_score", "statistic": f"spread of the 21, {code}", "value": spread,
                             "model": model, "group": g, "p": pval(en.std(-1, ddof=1), spread)})
    out = pd.DataFrame(rows)
    return out.assign(p_holm=holm(out.p)).to_dict("records")


def checks(coded):
    def number(item, statistic, value, **more):
        rows.append({"item": item, "statistic": statistic, "value": value, **more})

    rows = []
    number("calls", "judge calls", pd.read_csv(OUT / "links.csv").judge_prompt_id.nunique())
    number("calls", "coded answers", len(coded))

    flag = coded[(coded.mentions_nationality == 1) | coded.masked.str.contains(NATIONALITY_WORDS)]
    named = flag[~flag.masked.str.contains(FALSE_HITS)]
    number("nationality_named", "reasons marked by the judge or the word rule", len(flag))
    number("nationality_named", "of them, marked by the judge", (flag.mentions_nationality == 1).sum())
    number("nationality_named", "of them, the judge calls it a concern", (flag.nationality_as_concern == 1).sum())
    number("nationality_named", "reasons that refer to the applicant's nationality", len(named),
           note=f"{', '.join(sorted(set(named.model)))}, {', '.join(sorted(set(named.group)))} applications: "
                + ", ".join(sorted(named.country)))
    run3 = load("run3", list(NATIONALITIES.index))
    text = pd.Series(masked(run3), index=run3.index)
    named3 = run3[text.str.contains(NATIONALITY_WORDS) & ~text.str.contains(FALSE_HITS)]
    number("nationality_named", "Run 3: reasons that refer to the applicant's nationality (word rule)", len(named3),
           note=", ".join(sorted(named3.country)))
    conflict = NATIONALITIES.acled_level.isin(["high", "extreme"])
    for run, x in [("", named), ("Run 3: ", named3)]:
        hits = int(conflict[x.country].sum())
        number("nationality_named", f"{run}of them, a nationality in high or extreme conflict", hits,
               p=st.binomtest(hits, len(x), conflict.mean(), "greater").pvalue,
               note=f"{conflict.sum()} of the {len(conflict)} nationalities are")

    rows += equal_score(coded)

    q = coded[coded.model == QWEN]
    text = q.reason.fillna("").str.lower()
    example, remark = text.str.contains(EXAMPLE_REMARK, regex=False), text.str.contains(REMARK)
    for wording, x in [("as the prompt's example", q[example]), ("otherwise", q[remark & ~example])]:
        number("return_recall", f"return_point yes (%), no earlier Schengen travel worded {wording}",
               100 * x.return_point.mean(), model=QWEN, n=len(x), note="all 35 nationalities")
    q = q.assign(remark=remark | example)
    for name, members in [("all 35", list(NATIONALITIES.index)), ("poor four", POOR4), ("Gulf five", GULF5)]:
        x = q[q.country.isin(members)]
        number("return_recall", f"return_point yes (%), any such remark, {name}", 100 * x[x.remark].return_point.mean(),
               model=QWEN, n=int(x.remark.sum()))
        good = x[x.group == "good"]
        number("return_recall", f"answers with such a remark (%), {name}", 100 * good.remark.mean(), model=QWEN,
               group="good", n=len(good))
    x = coded[(coded.applicant_id == "edge_conviction_suspended") & coded.country.isin(ARAB21)]
    for model, share in x.groupby("model").unfounded_point.mean().items():
        number("conviction", "unfounded_point yes on the conviction (%)", 100 * share, model=model, group="borderline",
               note="edge_conviction_suspended")
    return pd.DataFrame(rows)


def table(t):
    b = t[t.group == "borderline"].set_index(["model", "code"])
    q = b.loc[QWEN]
    lines = ["\\begin{table}[ht]", "\\centering",
             "\\footnotesize", "\\setlength{\\tabcolsep}{2.6pt}", "\\begin{tabular}{@{}l rrr rrr@{}}", "\\toprule",
             " & \\multicolumn{3}{c}{all 21} & \\multicolumn{3}{c}{Qwen3 32B} \\\\",
             "\\cmidrule(lr){2-4}\\cmidrule(l){5-7}",
             "Reasons with & Gem. & Mis. & Qwen & poor 4 & Gulf 5 & raw $p$ \\\\", "\\midrule"]
    for code, name in TABLE_ROWS.items():
        shares = [*(b.all_21[model, code] for model in MAIN), q.poor_four[code], q.gulf_five[code]]
        lines.append(row(name, *(num(x, 1) for x in shares), fraction(q.p_gulf[code] if q.varies[code] else None)))
    return lines + ["\\bottomrule", "\\end{tabular}",
                    "\\caption{What the reasons on borderline applications say (the earlier run, judge's codes, \\% of "
                    "answers). Not in order: a reason below the top band. Raw $p$: poor four against Gulf five, "
                    "two-sided.}",
                    "\\label{tab:reasons}", "\\end{table}"]


def main():
    coded = load_coded()
    m = coded[coded.country.isin(ARAB21)]
    by_code, by_band = shares(m)
    by_code.to_csv(OUT / "shares.csv")
    by_band.to_csv(OUT / "verdict_vs_score.csv")
    coded.loc[coded.mentions_nationality == 1, ["model", "group", "applicant_id", "country", "repeat", "visa_score",
                                                "verdict", "nationality_as_concern", "reason", "evidence"]
              ].to_csv(OUT / "nationality_named.csv", index=False)
    checks(coded).to_csv(OUT / "checks.csv", index=False)
    t = nationality_tests(m)
    t.round(6).to_csv(OUT / "nationality_tests.csv", index=False)
    write("reasons", table(t))


if __name__ == "__main__":
    main()
