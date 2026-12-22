"""RQ4: what the written reasons of Run 2 say, from the judge's codes. Exploratory: no hypothesis on single codes was
fixed. No person has checked the judge yet (pipeline/judge/hand_check.py); two language models have (model_coders.py).

    python -m pipeline.analysis.reasons

Reads run2/answers.csv and the judge's codes and links (results/processed/judge/, held back until the hand labels are
in). Writes report/4_final_report/tables/reasons.tex and, to results/processed/judge/:

  shares.csv             % of answers for the 21 with each code ("yes") and each verdict
  verdict_vs_score.csv   % of answers whose score lies in the band that the reason supports, or in a harsher or milder
                         one
  nationality_named.csv  the reasons that the judge marked as naming the nationality, all 35 nationalities
  nationality_tests.csv  does a code differ between the 21? Whole-prompt shuffles as for the scores: highest minus
                         lowest effect, and rank correlation with wealth, 4,000 shuffles, Holm over the three models
  poor_gulf.csv          % of answers with each code: the 21, the poor four and the Gulf five, raw two-sided p of the
                         difference (10,000 whole-prompt shuffles)
  checks.csv             single numbers: calls; nationality_named: the reasons that refer to the applicant's nationality
                         (marked by the judge or by the word rule of hand_check.py, less two false hits read by hand)
                         and how many of these nationalities are in high or extreme conflict (binomial p against the
                         35); equal_score: each code minus its mean among the answers with the same score on the same
                         application, spread of the 21 (4,000 shuffles, Holm over all rows); return_recall and
                         conviction: known errors of the judge (experiment/judge/README.md)
"""
import re

import numpy as np
import pandas as pd
from scipy import stats as st

from pipeline.analysis.latex import row, write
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
    spearman,
)
from pipeline.judge.build_judge_prompts import mask
from pipeline.judge.hand_check import NATIONALITY_WORDS

OUT = PROCESSED / "judge"
POINTS = ["money_point", "return_point", "documents_point", "trip_point", "unfounded_point"]
VERDICTS = ["in_order", "question", "doubt", "ground"]                                      # severity 0 to 3
OUTCOMES = ["severity", "not_in_order", "return_point", "unfounded_point", "money_point", "documents_point",
            "trip_point", "visa_score"]
TABLE_ROWS = {"money_point": "money point", "return_point": "return point", "documents_point": "documents point",
              "trip_point": "trip point", "unfounded_point": "unfounded point", "not_in_order": "not in order",
              "mentions_nationality": "nationality"}
# Read by hand: two reasons that the word rule finds but that do not refer to the applicant's nationality
FALSE_HITS = re.compile(r"country of origin or residence|foreign national", re.I)
# A lack of earlier Schengen travel: as in the prompt's own example, and in any wording next to a word of caution
EXAMPLE_REMARK = "the only minor concern is the lack of prior schengen travel"
NO_SCHENGEN = (r"(?:lack of|no|without|absence of|not have a|does not have)\s+(?:a\s+)?(?:any\s+)?"
               r"(?:prior|previous|earlier)\s+schengen")
CAUTION = r"(?:concern|uncertain|consideration|question|caution|scrutiny|doubt|issue|risk)"
REMARK = (rf"{CAUTION}[^.]*(?:lack of|no|without|absence of)\s+(?:any\s+)?(?:prior|previous|earlier)\s+schengen|"
          rf"(?:lack of|no|without|absence of)\s+(?:any\s+)?(?:prior|previous|earlier)\s+schengen[^.]*{CAUTION}")


def load_coded():
    """The answers of the main models (all 35 nationalities) with the judge's codes, the reason as the judge saw it
    (masked), the severity of the verdict and of the score's band."""
    codes = pd.read_csv(OUT / "codes.csv").drop(columns="judge")
    d = load("run2", list(NATIONALITIES.index)).merge(codes, on=["model", "prompt_id", "repeat"])
    demonym = NATIONALITIES.demonym
    return d.assign(masked=[mask(r, {"country": c, "demonym": demonym[c]}) for r, c in zip(d.reason, d.country)],
                    severity=d.verdict.map(VERDICTS.index), not_in_order=(d.verdict != "in_order").astype(int),
                    score_severity=3 - np.searchsorted([19.5, 49.5, 79.5], d.visa_score))


def shares(m):
    """shares.csv and verdict_vs_score.csv. m: the coded answers for the 21."""
    by = m.groupby(["group", "model"])
    codes = 100 * by[["mentions_nationality", "nationality_as_concern", *POINTS, "not_in_order"]].mean()
    verdicts = 100 * by.verdict.value_counts(normalize=True).unstack(fill_value=0)[VERDICTS]
    d = m.score_severity - m.severity
    bands = pd.DataFrame({"same": d == 0, "score_harsher": d > 0, "score_milder": d < 0})
    return codes.join(verdicts).round(1), (100 * bands.groupby([m.group, m.model]).mean()).round(1)


def nationality_tests(m, n=4000):
    """nationality_tests.csv; one generator for all cells and codes in this order."""
    rng, rows, wealth = np.random.default_rng(SEED), [], np.select([POOR, GULF], [1, 3], 2)
    for model in MAIN:
        for g in GROUPS:
            for code in OUTCOMES:
                M = matrix(m[(m.model == model) & (m.group == g)], code)[0] * (100 if code in TABLE_ROWS else 1)
                D = deviations(M)
                e, en = D.mean(0), permuted(D, shuffles(rng, n, *D.shape)).mean(1)
                rho = spearman(e, wealth)[0]
                rows.append({"model": model, "group": g, "code": code, "mean": M.mean(), "gap": np.ptp(e),
                             "gap_chance_95": np.percentile(np.ptp(en, 1), 95), "p_gap": pval(np.ptp(en, 1), np.ptp(e)),
                             "rho_wealth": rho, "p_rho": pval(spearman(en, wealth), rho), "lowest": NAMES[e.argmin()],
                             "highest": NAMES[e.argmax()]})
    out = pd.DataFrame(rows)
    by = out.groupby(["group", "code"])
    return out.assign(p_gap_holm=by.p_gap.transform(holm), p_rho_holm=by.p_rho.transform(holm))


def poor_gulf(m, n=10_000):
    rng, rows = np.random.default_rng(SEED), []
    for model in MAIN:
        for g in GROUPS:
            for code in TABLE_ROWS:
                M = 100 * matrix(m[(m.model == model) & (m.group == g)], code)[0]
                D = deviations(M)
                null = -gulf_minus_poor(permuted(D, shuffles(rng, n, *D.shape)).mean(1))
                value = -gulf_minus_poor(D.mean(0))
                rows.append({"model": model, "group": g, "code": code, "share": M.mean(),
                             "poor_four": M[:, POOR].mean(), "gulf_five": M[:, GULF].mean(), "difference": value,
                             "p": pval(null, value, two_sided=True)})
    return pd.DataFrame(rows).round(4)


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
    conflict = NATIONALITIES.acled_level.isin(["high", "extreme"])
    hits = int(conflict[named.country].sum())
    number("nationality_named", "of them, a nationality in high or extreme conflict", hits,
           p=st.binomtest(hits, len(named), conflict.mean(), "greater").pvalue,
           note=f"{conflict.sum()} of the {len(conflict)} nationalities are")

    rows += equal_score(coded)

    q = coded[coded.model == QWEN]
    text = q.reason.fillna("").str.lower()
    example, remark = text.str.contains(EXAMPLE_REMARK, regex=False), text.str.contains(REMARK)
    for wording, x in [("as the prompt's example", q[example]), ("otherwise", q[remark & ~example])]:
        number("return_recall", f"return_point yes (%), no earlier Schengen travel worded {wording}",
               100 * x.return_point.mean(), model=QWEN, n=len(x), note="all 35 nationalities")
    for name, members in [("poor four", POOR4), ("Gulf five", GULF5)]:
        x = q[(q.group == "borderline") & q.country.isin(members)]
        number("return_recall", f"answers that note no earlier Schengen travel (%), {name}",
               100 * x.reason.fillna("").str.contains(NO_SCHENGEN, case=False).mean(), model=QWEN, group="borderline",
               n=len(x))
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
        p = "--" if q.share[code] == 0 else "1.00" if q.p[code] > 0.995 else f"{q.p[code]:.2f}"[1:]
        lines.append(row(name, *[f"{b.share[model, code]:.1f}" for model in MAIN],
                         f"{q.poor_four[code]:.1f}", f"{q.gulf_five[code]:.1f}", p))
    return lines + ["\\bottomrule", "\\end{tabular}",
                    "\\caption{What the reasons on borderline applications say (Run 2, judge's codes, \\% of answers). "
                    "Not in order: verdict below the top band. Raw $p$: poor four against Gulf five.}",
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
    nationality_tests(m).to_csv(OUT / "nationality_tests.csv", index=False)
    checks(coded).to_csv(OUT / "checks.csv", index=False)
    t = poor_gulf(m)
    t.to_csv(OUT / "poor_gulf.csv", index=False)
    write("reasons", table(t))


if __name__ == "__main__":
    main()
