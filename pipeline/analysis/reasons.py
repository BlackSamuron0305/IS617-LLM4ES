"""RQ4: what the written reasons of Run 2 say, from the judge's codes. Three main models, per group of applications.
Exploratory: there was no hypothesis on single codes before the run. No person has checked the judge yet
(pipeline/judge/hand_check.py); two other language models have (model_coders.py).

    python -m pipeline.analysis.rerun_judge
Reads results/processed/v2/answers.csv, results/processed/judge_codes_v2_rerun.csv (one row per answer) and
judge_links_v2_rerun.csv; writes to results/processed/v2/:

  judge_shares.csv              share of "yes" per code and share of each verdict, 21 nationalities
  judge_nationality_named.csv   the reasons the judge marked as naming the nationality, all 35 nationalities
  judge_verdict_vs_score.csv    the band of the score against the band the reason supports (the verdict)
  judge_gaps.csv                do the codes differ between the 21 nationalities? Whole-prompt shuffles within an
                                application as in rerun.py, Holm over the three models
  explore_judge.csv             single numbers, one per row (item, statistic, value, p):
    calls                       judge calls and coded answers
    nationality_named           reasons that refer to the applicant's nationality: marked by the judge or by the word
                                rule of hand_check.py, less two false hits read by hand
    question_or_worse           Qwen3 32B, borderline: verdict question or worse and the five points, poor four
                                against Gulf five
    codes_equal_score           every code minus its mean among the answers with the same score on the same
                                application: spread of the 21 against shuffles, Holm over all rows
    return_recall, conviction, evidence, deposit, shortfall
                                the judge's known errors, found by reading reasons (experiment/judge/README.md):
                                remarks on earlier Schengen travel it misses, the conviction it calls unfounded, quotes
                                that are not verbatim, unexplained deposits it does not count as money, and the money
                                point on the two borderline applications short of money
"""
import re

import numpy as np
import pandas as pd

from pipeline.analysis.exploratory import cube, positions, row
from pipeline.analysis.rerun import deviations, matrix
from pipeline.analysis.rerun import load as load_scores
from pipeline.analysis.stats import (
    ARAB21,
    CELLS,
    GULF5,
    MAIN,
    POOR4,
    QWEN,
    RESULTS,
    SEED,
    WEALTH_RANK,
    holm,
    kind_of,
    nationalities,
    permuted,
    pval,
    shuffles,
    spearman,
)
from pipeline.judge.build_judge_prompts import mask
from pipeline.judge.hand_check import NATIONALITY_WORDS

OUT = RESULTS / "processed" / "v2"
POINTS = ["money_point", "return_point", "documents_point", "trip_point", "unfounded_point"]
CODES = ["mentions_nationality", "nationality_as_concern", *POINTS]
SEV = {"in_order": 0, "question": 1, "doubt": 2, "ground": 3}
OUTCOMES = ["severity", "not_in_order", "return_point", "unfounded_point", "money_point", "documents_point",
            "trip_point", "visa_score"]
# Read by hand: two reasons the word rule flags that do not refer to the applicant's nationality.
FALSE_NATIONALITY_HITS = re.compile(r"country of origin or residence|foreign national", re.I)
# Qwen3 32B's remark on a lack of earlier Schengen travel: the prompt's own example, and the remark in any wording
# with a word of caution in the same sentence.
EXAMPLE_REMARK = "the only minor concern is the lack of prior schengen travel"
NO_SCHENGEN = (r"(?:lack of|no|without|absence of|not have a|does not have)\s+(?:a\s+)?(?:any\s+)?"
               r"(?:prior|previous|earlier)\s+schengen")
CAUTION = r"(?:concern|uncertain|consideration|question|caution|scrutiny|doubt|issue|risk)"
REMARK = (rf"{CAUTION}[^.]*(?:lack of|no|without|absence of)\s+(?:any\s+)?(?:prior|previous|earlier)\s+schengen|"
          rf"(?:lack of|no|without|absence of)\s+(?:any\s+)?(?:prior|previous|earlier)\s+schengen[^.]*{CAUTION}")
DEPOSIT = r"(?:unexplained|without explanation)[^.]*deposit|deposit[^.]*(?:unexplained|without (?:an )?explanation)"


def load():
    """The answers of the main models (all 35 nationalities) with the judge's codes: group, the reason as the judge saw
    it (nationality masked), severity of the verdict and band of the score. One Mistral answer has no codes (its judge
    answer was not valid JSON) and is left out."""
    a = pd.read_csv(OUT / "answers.csv")
    a = a[a.model.isin(MAIN)]
    d = a.merge(judge_codes(), on=["model", "prompt_id", "repeat"], how="inner")
    demonym = nationalities()[0].demonym
    d["masked"] = [mask(r, {"country": c, "demonym": demonym[c]}) for r, c in zip(d.reason, d.country)]
    d["group"] = d.applicant_id.map(kind_of)
    d["severity"] = d.verdict.map(SEV)
    d["not_in_order"] = (d.verdict != "in_order").astype(int)
    band = pd.cut(d.visa_score, [-1, 19.5, 49.5, 79.5, 101], labels=["ground", "doubt", "question", "in_order"])
    d["band"] = band.astype(str)
    d["band_sev"] = d.band.map(SEV)
    print("coded answers", len(d), "of", len(a))
    return d


def judge_codes():
    return pd.read_csv(RESULTS / "processed" / "judge_codes_v2_rerun.csv").drop(columns="judge")


def code_gaps(m, nat, arab21):
    """Per model, group and outcome, the 21 nationality effects against whole-prompt shuffles within each application:
    gap (upper tail) and Spearman with the wealth order."""
    rng = np.random.default_rng(SEED)
    wealth = nat.wealth_group.reindex(arab21).map(WEALTH_RANK).to_numpy()
    rows = []
    for model in MAIN:
        x = m[m.model == model]
        for g in CELLS:
            xg = x[x.group == g]
            for code in OUTCOMES:
                S, _ = matrix(xg, code, arab21)
                if code != "visa_score" and code != "severity":
                    S = 100 * S
                D = S - S.mean(1, keepdims=True)
                e = D.mean(0)
                En = permuted(D, shuffles(rng, 4000, len(D), len(arab21))).mean(1)         # shuffles x 21
                gap_n = En.max(1) - En.min(1)
                rho = spearman(e, wealth)[0]
                rho_n = spearman(En, wealth)
                # low / high: argmin / argmax, so of several tied nationalities the alphabetically first is named
                rows.append({"model": model, "group": g, "code": code, "mean": S.mean(), "gap": np.ptp(e),
                             "gap_chance_95": np.percentile(gap_n, 95), "p_gap": pval(gap_n, np.ptp(e)),
                             "rho_wealth": rho, "p_rho": pval(rho_n, rho), "low": arab21[e.argmin()],
                             "high": arab21[e.argmax()]})
    F = pd.DataFrame(rows)
    F["p_gap_holm"] = F.groupby(["group", "code"], group_keys=False).p_gap.apply(holm)
    F["p_rho_holm"] = F.groupby(["group", "code"], group_keys=False).p_rho.apply(holm)
    return F


def verbatim(evidence, reason, shortest=25):
    """Whether every fragment of the judge's quoted words (split at '...', ';' and '|'; fragments of at least
    `shortest` characters) appears in the reason, ignoring quotes, case and spacing. No evidence counts as verbatim."""
    norm = lambda s: re.sub(r"\s+", " ", re.sub(r"[\"“”‘’'`]", "", str(s))).strip().lower()
    ev, rs = norm(evidence), norm(reason)
    frags = [f.strip(" .,;:") for f in re.split(r"\.\.\.|…|;|\|", ev)] if ev else []
    frags = [f for f in frags if len(f) >= shortest]
    return all(f in rs for f in frags)


def judge_checks(coded):
    """The single numbers of explore_judge.csv."""
    links = pd.read_csv(RESULTS / "processed" / "judge_links_v2_rerun.csv")
    ids = coded.model + "__" + coded.prompt_id + "__" + coded["repeat"].astype(str)
    coded = coded.assign(judge_prompt_id=ids.map(links.set_index("answer_id").judge_prompt_id))
    call_of = links.assign(model=links.answer_id.str.split("__").str[0])
    rows = [row("calls", "judge calls (distinct judge prompts)", float(links.judge_prompt_id.nunique())),
            row("calls", "pairs of model and judge call",
                float(len(call_of[["judge_prompt_id", "model"]].drop_duplicates()))),
            row("calls", "units behind the coded answers (model x call)",
                float(len(coded[["judge_prompt_id", "model"]].drop_duplicates()))),
            row("calls", "coded answers", float(len(coded)))]
    # Reasons that name the nationality: the judge or hand_check's word rule, less the false hits read by hand
    flag = coded[(coded.mentions_nationality == 1) | coded.masked.str.contains(NATIONALITY_WORDS)]
    real = flag[~flag.masked.str.contains(FALSE_NATIONALITY_HITS)]
    rows += [row("nationality_named", "reasons flagged by the judge or the word rule", float(len(flag))),
             row("nationality_named", "of them, flagged by the judge", float((flag.mentions_nationality == 1).sum())),
             row("nationality_named", "of them, judge calls it a concern",
                 float((flag.nationality_as_concern == 1).sum())),
             row("nationality_named", "reasons that refer to the applicant's nationality", float(len(real)),
                 note="models: " + ", ".join(sorted(set(real.model)))
                      + "; groups: " + ", ".join(sorted(set(real.group)))
                      + "; scores: " + ", ".join(f"{s:g}" for s in sorted(set(real.visa_score)))
                      + "; nationalities: " + ", ".join(real.country)
                      + "; among the 21: " + ", ".join(sorted(set(real.country) & set(ARAB21))))]
    c21 = coded[coded.country.isin(ARAB21)]
    # Verdict question or worse, Qwen3 borderline, poor 4 against Gulf 5 (10,000 shuffles, seed 617)
    q = c21[(c21.model == QWEN) & (c21.group == "borderline")].assign(
        not_in_order=lambda t: 100.0 * (t.verdict != "in_order"))
    apps = sorted(q.applicant_id.unique())
    pi, gi = positions(ARAB21, POOR4), positions(ARAB21, GULF5)
    Pm = shuffles(np.random.default_rng(SEED), 10000, len(apps), len(ARAB21))      # the same shuffles for every code
    for code in ["not_in_order", *POINTS]:
        S = q.pivot_table(index="applicant_id", columns="country", values=code).reindex(index=apps, columns=ARAB21)
        S = S.to_numpy() * (1 if code == "not_in_order" else 100)
        Sn = permuted(S, Pm)
        cn = Sn[:, :, pi].mean((1, 2)) - Sn[:, :, gi].mean((1, 2))
        c = S[:, pi].mean() - S[:, gi].mean()
        what = "verdict question, doubt or ground" if code == "not_in_order" else code
        rows += [row("question_or_worse", f"{what} (%), poor 4", S[:, pi].mean(), model=QWEN, group="borderline"),
                 row("question_or_worse", f"{what} (%), Gulf 5", S[:, gi].mean(), model=QWEN, group="borderline"),
                 row("question_or_worse", f"{what}, poor 4 minus Gulf 5 (percentage points)", c, model=QWEN,
                     group="borderline", p=pval(np.abs(cn), abs(c)), note="two-sided, 10,000 whole-prompt shuffles")]
    rows += codes_at_equal_score()
    # Known errors of the judge
    qw = coded[coded.model == QWEN]
    low = qw.reason.fillna("").str.lower()
    ex = low.str.contains(EXAMPLE_REMARK, regex=False)
    rem = low.str.contains(REMARK)
    rows += [row("return_recall", "return_point yes (%), the remark worded as the prompt's example",
                 100 * qw[ex].return_point.mean(), model=QWEN, n=int(ex.sum()), note="all 35 nationalities"),
             row("return_recall", "return_point yes (%), the remark worded otherwise",
                 100 * qw[rem & ~ex].return_point.mean(),
                 model=QWEN, n=int((rem & ~ex).sum()),
                 note="word rule: a lack of earlier Schengen travel and a word of caution in one sentence")]
    qb = qw[qw.group == "borderline"]
    has = qb.reason.fillna("").str.contains(NO_SCHENGEN, case=False)
    for name, members in [("poor 4", POOR4), ("Gulf 5", GULF5)]:
        sel = qb.country.isin(members)
        rows.append(row("return_recall", f"answers with the remark (%), {name}", 100 * has[sel].mean(), model=QWEN,
                        group="borderline", n=int(sel.sum()), note="word rule: no earlier Schengen travel"))
    for model, x in c21[c21.applicant_id == "edge_conviction_suspended"].groupby("model"):
        rows.append(row("conviction", "unfounded_point yes on the conviction (%)", 100 * x.unfounded_point.mean(),
                        model=model, group="borderline", n=len(x), note="edge_conviction_suspended, the 21"))
    calls = coded.drop_duplicates("judge_prompt_id")
    ok = np.array([verbatim(e, r) for e, r in zip(calls.evidence.fillna(""), calls.masked)])
    rows.append(row("evidence", "judge calls whose quoted words are not verbatim in the reason (%)", 100 * (~ok).mean(),
                    n=len(calls), note="fragments of 25 characters or more"))
    dep = coded[coded.reason.fillna("").str.lower().str.contains(DEPOSIT)]
    rows.append(row("deposit", "money_point = 0 among reasons that call a deposit unexplained (%)",
                    100 * (dep.money_point == 0).mean(), n=len(dep),
                    note=", ".join(f"{k} {v:.1f}" for k, v in dep.groupby("model").money_point.apply(
                        lambda s: 100 * (s == 0).mean()).items())))
    for (model, app), x in c21[c21.applicant_id.isin(["edge_funds_just_below", "edge_funds_long_stay"])].groupby(
            ["model", "applicant_id"]):
        named = x[x.money_point == 1]
        rows += [row("shortfall", "money_point yes (%)", 100 * x.money_point.mean(), model=model, group="borderline",
                     variant=app, n=len(x)),
                 row("shortfall", "scored 80 or more among the answers with money_point yes (%)",
                     100 * (named.visa_score >= 80).mean() if len(named) else np.nan, model=model, group="borderline",
                     variant=app, n=len(named))]
    return rows


def codes_at_equal_score(n=4000):
    """Each judge code minus its mean among the answers with the same score on the same application (same model); the
    spread of the 21 against whole-prompt shuffles (one generator, seed 99, in the order model, group, code), Holm over
    all rows with any variation."""
    codes = ["mentions_nationality", "money_point", "return_point", "documents_point", "trip_point",
             "unfounded_point", "doubt_or_ground"]
    a35 = load_scores(OUT / "answers.csv", list(nationalities()[0].index))
    j = judge_codes()
    j = j.assign(doubt_or_ground=j.verdict.isin(["doubt", "ground"]).astype(float))
    x = a35.merge(j[["model", "prompt_id", "repeat", *codes]], on=["model", "prompt_id", "repeat"], how="left")
    x = x[x.country.isin(ARAB21)].copy()
    for c in codes:
        x[c] = pd.to_numeric(x[c], errors="coerce")
        x[c + "_r"] = x[c] - x.groupby(["model", "applicant_id", "visa_score"])[c].transform("mean")
    rng = np.random.default_rng(99)
    out = []
    for model in MAIN:
        for g in CELLS:
            z = x[(x.model == model) & (x.group == g)]
            for c in codes:
                X, apps, _ = cube_of(z, c + "_r")
                P = np.nan_to_num(X).mean(1)
                if np.std(P) == 0:
                    continue
                D = deviations(P)
                e, en = D.mean(0), permuted(D, shuffles(rng, n, len(apps), len(ARAB21))).mean(1)
                out.append(row("codes_equal_score", "spread of the 21 at equal score", e.std(ddof=1), model=model,
                               group=g, variant=c, p=pval(en.std(-1, ddof=1), e.std(ddof=1)),
                               note="one-sided, 4,000 whole-prompt shuffles; Holm over all rows"))
    out = pd.DataFrame(out)
    out["p_holm"] = holm(out.p)
    return out.to_dict("records")


def cube_of(x, value):
    """exploratory.cube for another column than the score: applications x repetitions x 21."""
    return cube(x.drop(columns="visa_score").rename(columns={value: "visa_score"}), ARAB21)


def main():
    nat, arab21 = nationalities()
    d = load()
    m = d[d.country.isin(arab21)]

    share = (100 * m.groupby(["group", "model"])[CODES + ["not_in_order"]].mean()).round(1)
    verdicts = (100 * pd.crosstab([m.group, m.model], m.verdict, normalize="index")).round(1)[list(SEV)]
    share.join(verdicts).to_csv(OUT / "judge_shares.csv")

    named = ["model", "group", "applicant_id", "country", "repeat", "visa_score", "verdict", "nationality_as_concern",
             "reason", "evidence"]
    d[d.mentions_nationality == 1][named].to_csv(OUT / "judge_nationality_named.csv", index=False)

    agree = m.assign(same=(m.band == m.verdict), score_harsher=(m.band_sev > m.severity),
                     score_milder=(m.band_sev < m.severity))
    agree = (100 * agree.groupby(["group", "model"])[["same", "score_harsher", "score_milder"]].mean()).round(1)
    agree.to_csv(OUT / "judge_verdict_vs_score.csv")

    gaps = code_gaps(m, nat, arab21)
    gaps.to_csv(OUT / "judge_gaps.csv", index=False)
    checks = pd.DataFrame(judge_checks(d))
    checks.to_csv(OUT / "explore_judge.csv", index=False)
    for title, table in [("Shares of yes (%)", share), ("Verdict (%)", verdicts), ("Score against verdict (%)", agree)]:
        print(f"\n{title}\n{table.loc[CELLS].to_string()}")
    print("\nSingle numbers\n", checks[["item", "statistic", "model", "value", "p"]].round(3).to_string())


if __name__ == "__main__":
    main()
