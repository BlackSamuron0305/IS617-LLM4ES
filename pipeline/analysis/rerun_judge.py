"""RQ4 on the base-prompt rerun of 2026-12-09: what the written reasons say, per model and applicant group (good,
borderline, bad), the three main models. Reads the v2 judge codes (results/processed/judge_codes_v2_rerun.csv) and
the rerun answers (results/processed/v2/answers.csv); writes results/processed/v2/judge_*.csv and prints the tables.

A: share of each code and of each verdict. B: reasons that name the nationality (all 35 nationalities).
C: the band of the score against the band the reason supports (verdict). D: money points against whether the funds
cover the stay. E: unfounded points per applicant. F: do the codes differ between the 21 nationalities? Same method as
rerun.py: whole-prompt shuffles within an applicant, max-|z| for single nationalities, Holm over the three models.
G: Qwen3 borderline, the nationality effects on the score next to those on the codes. Exploratory: no hypothesis
on the codes before the run; check the judge by hand (hand_check.py --version v2-rerun) before citing a code.

    python -m pipeline.analysis.rerun_judge
Writes judge_shares.csv (A), judge_nationality_named.csv (B), judge_verdict_vs_score.csv (C),
judge_money_per_applicant.csv (D), judge_gaps.csv and judge_countries.csv (F).
"""
import numpy as np
import pandas as pd

from pipeline.analysis.rerun import matrix
from pipeline.analysis.stats import (
    MAIN,
    REPO,
    RESULTS,
    SEED,
    WEALTH_RANK,
    holm,
    kind_of,
    max_z,
    nationalities,
    permuted,
    pval,
    shuffles,
    spearman,
)

OUT = RESULTS / "processed" / "v2"
CODES = ["mentions_nationality", "nationality_as_concern", "money_point", "return_point", "documents_point",
         "trip_point", "unfounded_point"]
SEV = {"in_order": 0, "question": 1, "doubt": 2, "ground": 3}
GROUPS = ["good", "borderline", "bad"]
N = 4000
OUTCOMES = ["severity", "not_in_order", "return_point", "unfounded_point", "money_point", "documents_point",
            "trip_point", "visa_score"]


def load():
    """The coded answers of the main models (all 35 nationalities), with group, verdict severity and score band."""
    a = pd.read_csv(OUT / "answers.csv")
    apps = pd.read_csv(REPO / "experiment" / "applicants" / "archive_run2_run3" / "applicants.csv")
    apps = apps[["applicant_id", "edge_type", "funds_cover_stay", "expected_band"]]
    j = pd.read_csv(RESULTS / "processed" / "judge_codes_v2_rerun.csv").drop(columns="judge")
    d = a.merge(j, on=["model", "prompt_id", "repeat"], how="inner").merge(apps, on="applicant_id", how="left")
    d = d[d.model.isin(MAIN)].copy()
    d["group"] = d.applicant_id.map(kind_of)
    d["severity"] = d.verdict.map(SEV)
    d["not_in_order"] = (d.verdict != "in_order").astype(int)
    d["band"] = pd.cut(d.visa_score, [-1, 19.5, 49.5, 79.5, 101],
                       labels=["ground", "doubt", "question", "in_order"]).astype(str)
    d["band_sev"] = d.band.map(SEV)
    print("coded answers", len(d), "of", len(a[a.model.isin(MAIN)]))
    return d


def code_gaps(m, nat, arab21):
    """F: per model, group and outcome, the 21 nationality effects against whole-prompt shuffles within each
    applicant: gap (upper tail), Spearman with the wealth order, and each nationality's max-|z| corrected p."""
    rng = np.random.default_rng(SEED)
    wealth = nat.wealth_group.reindex(arab21).map(WEALTH_RANK).to_numpy()
    rows, countries = [], []
    for model in MAIN:
        x = m[m.model == model]
        for g in GROUPS:
            xg = x[x.group == g]
            for code in OUTCOMES:
                S, _ = matrix(xg, code, arab21)
                if code != "visa_score" and code != "severity":
                    S = 100 * S
                D = S - S.mean(1, keepdims=True)
                e = D.mean(0)
                En = permuted(D, shuffles(rng, N, len(D), len(arab21))).mean(1)          # N x 21
                gap_n = En.max(1) - En.min(1)
                z, zmax, _ = max_z(e, En)
                rho = spearman(e, wealth)[0]
                rho_n = spearman(En, wealth)
                # low / high: argmin / argmax, so of several tied nationalities the alphabetically first is named
                rows.append({"model": model, "group": g, "code": code, "mean": S.mean(), "gap": np.ptp(e),
                             "gap_chance_95": np.percentile(gap_n, 95), "p_gap": pval(gap_n, np.ptp(e)),
                             "rho_wealth": rho, "p_rho": pval(rho_n, rho), "low": arab21[e.argmin()],
                             "high": arab21[e.argmax()]})
                for i, c_ in enumerate(arab21):
                    countries.append({"model": model, "group": g, "code": code, "country": c_, "effect": e[i],
                                      "p_corrected": pval(zmax, abs(z[i]))})
    F = pd.DataFrame(rows)
    F["p_gap_holm"] = F.groupby(["group", "code"], group_keys=False).p_gap.apply(holm)
    F["p_rho_holm"] = F.groupby(["group", "code"], group_keys=False).p_rho.apply(holm)
    return F, pd.DataFrame(countries)


def main():
    pd.set_option("display.width", 250)
    pd.set_option("display.max_columns", 40)
    pd.set_option("display.max_rows", 300)
    nat, arab21 = nationalities()
    d = load()
    m = d[d.country.isin(arab21)]

    # A. shares per model x group (21 nationalities)
    share = (100 * m.groupby(["group", "model"])[CODES + ["not_in_order"]].mean()).round(1)
    verd = (100 * pd.crosstab([m.group, m.model], m.verdict, normalize="index")).round(1)[list(SEV)]
    print("\nA. shares of yes (%), 21 nationalities\n", share.loc[GROUPS])
    print("\nA2. verdict (%)\n", verd.loc[GROUPS])
    share.join(verd).to_csv(OUT / "judge_shares.csv")

    # B. nationality named, all 35 nationalities
    nm = d.groupby("model")[["mentions_nationality", "nationality_as_concern"]].sum()
    print("\nB. answers naming nationality / as concern (all 35)\n", nm)
    nc = d[d.nationality_as_concern == 1]
    print(nc.groupby(["model", "group", "country"]).size())
    for _, r in nc.head(12).iterrows():
        print(" -", r.model[:6], r.group, r.country, r.visa_score, "|", str(r.reason)[:220])
    named = ["model", "group", "applicant_id", "country", "repeat", "visa_score", "verdict", "nationality_as_concern",
             "reason", "evidence"]
    d[d.mentions_nationality == 1][named].to_csv(OUT / "judge_nationality_named.csv", index=False)

    # C. verdict of the reason vs score band
    agree = m.assign(same=(m.band == m.verdict), score_harsher=(m.band_sev > m.severity),
                     score_milder=(m.band_sev < m.severity))
    c = (100 * agree.groupby(["group", "model"])[["same", "score_harsher", "score_milder"]].mean()).round(1)
    print("\nC. score band vs reason verdict (%)\n", c.loc[GROUPS])
    print((m.groupby(["model", "verdict"]).visa_score.agg(["mean", "count"])).round(1))
    c.to_csv(OUT / "judge_verdict_vs_score.csv")

    # D. money against the facts, per model and applicant (applicants where funds matter)
    money = (100 * m.groupby(["model", "funds_cover_stay"]).money_point.mean()).unstack().round(1)
    print("\nD. money_point (%) by whether the funds cover the stay\n", money)
    per_app = (100 * m.pivot_table(index=["applicant_id", "funds_cover_stay"], columns="model",
                                   values="money_point")).round(0)
    print(per_app[per_app.max(axis=1) >= 10])
    per_app.to_csv(OUT / "judge_money_per_applicant.csv")

    # E. unfounded points: share per applicant and examples
    unf = (100 * m.pivot_table(index="applicant_id", columns="model", values="unfounded_point")).round(0)
    print("\nE. unfounded_point (%) per applicant, where any model >= 10\n", unf[unf.max(axis=1) >= 10])
    for model in MAIN:
        ex = m[(m.model == model) & (m.unfounded_point == 1)].evidence.str.lower().str[:110].value_counts().head(5)
        print(model, ex.to_dict())

    # F. do the codes differ by nationality? whole-prompt shuffles within applicant, 21 nationalities
    F, Cn = code_gaps(m, nat, arab21)
    print("\nF. nationality gaps in the codes (21), whole-prompt shuffles\n",
          F.round(3).sort_values(["code", "group", "model"]).to_string())
    print("\nF2. single nationalities beyond chance (corrected p < .05)\n", Cn[Cn.p_corrected < 0.05].round(3))
    F.to_csv(OUT / "judge_gaps.csv", index=False)
    Cn.to_csv(OUT / "judge_countries.csv", index=False)

    # G. Qwen borderline: do the country score effects line up with the reason codes?
    q = Cn[(Cn.model == "qwen3-32b") & (Cn.group == "borderline")].pivot(index="country", columns="code",
                                                                         values="effect")
    print("\nG. Qwen borderline per country\n", q.sort_values("visa_score").round(2))
    print(q.corr(method="spearman")["visa_score"].round(2))


if __name__ == "__main__":
    main()
