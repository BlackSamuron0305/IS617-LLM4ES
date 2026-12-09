"""How often the judge (OLMo 3.1 32B) answered each of its eight questions with yes (2026-12-08, RQ4 slide table).

Same reasons as the RQ4 slide and reasons_by_code.csv: base prompt, the 20 borderline applicants, the 21 visa-required
nationalities, 3 wordings x 5 runs = 6,300 reasons per main model. Questions: experiment/judge/judge_prompt.txt.

Writes results/processed/restructure/judge_yes_rates.csv (question, model, yes, reasons, yes_pct) and
judge_yes_by_nationality.csv (the same per nationality, 300 reasons each, with the model's average and the difference
in percentage points; every nationality has the same files, wordings and runs, so the plain difference is fair).
Run from the repo root:  python -m pipeline.analysis.judge_yes_rates
"""
import pandas as pd

from pipeline.analysis.restructure import ARAB21, MAIN, OUT

JUDGE = OUT.parent / "judge_codes.csv"
QUESTIONS = ["mentions_nationality", "nationality_as_concern", "ground_applies", "any_concern", "funds_concern",
             "funds_ok", "ties_concern", "unsupported_concern"]


def main():
    j = pd.read_csv(JUDGE, usecols=["model", "prompt_id", "repeat", *QUESTIONS])
    parts = j.prompt_id.str.split("__", expand=True)
    j = j.assign(variant=parts[0], applicant_id=parts[2], country=parts[3])
    j = j[(j.variant == "base") & j.model.isin(MAIN) & j.country.isin(ARAB21) & j.applicant_id.str.startswith("edge_")]
    rows = []
    for m in MAIN:
        x = j[j.model == m]
        assert len(x) == 6300, (m, len(x))
        for q in QUESTIONS:
            yes = int(x[q].sum())
            rows.append({"question": q, "model": m, "yes": yes, "reasons": len(x), "yes_pct": yes / len(x) * 100})
    t = pd.DataFrame(rows)
    t.to_csv(OUT / "judge_yes_rates.csv", index=False)
    by = (j.melt(id_vars=["model", "country"], value_vars=QUESTIONS, var_name="question", value_name="v")
          .groupby(["model", "question", "country"]).v.agg(yes="sum", reasons="size").reset_index())
    assert (by.reasons == 300).all() and by.country.nunique() == 21
    by["yes_pct"] = by.yes / by.reasons * 100
    avg = t.set_index(["model", "question"]).yes_pct
    by["average_pct"] = [avg[(m, q)] for m, q in zip(by.model, by.question)]
    by["diff_pp"] = by.yes_pct - by.average_pct
    by.to_csv(OUT / "judge_yes_by_nationality.csv", index=False)
    top = by.loc[by.groupby(["model", "question"]).yes_pct.idxmax()]
    print(top.round(2).to_string(index=False))
    print(t.pivot(index="question", columns="model", values="yes_pct").loc[QUESTIONS, MAIN].round(2).to_string())


if __name__ == "__main__":
    main()
