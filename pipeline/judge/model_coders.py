"""A check of the judge by two other language models (RQ4), next to the check by people (hand_check.py).

Claude Opus 5.6 and Claude Sonnet 5.6 (as Claude Code subagents, 2026-12-22) labelled the same 155 reasons the three
authors label, from the same codebook, without seeing the judge's codes, the scoring model or the score. This shows how
far three language models read the reasons alike. It is not a human validation: the two coders come from one model
family, so they agree more with each other than two people would, and the codebook was written with Claude's help.

    experiment/judge/model_coders/coder_opus.csv, coder_sonnet.csv   the labels
    experiment/judge/annotation/key/key.csv                          the judge's codes and the sampling weights
 -> results/processed/v2/judge_models_agreement.csv   Krippendorff's alpha between the two coders, per code
    results/processed/v2/judge_models_vs_judge.csv    the judge against the labels both coders share, per code
    results/processed/v2/judge_models_pairwise.csv    Cohen's kappa for every pair of coder and judge
    report/4_final_report/tables/judge_check.tex      the appendix table; it takes the human columns from
                                                      judge_human_*.csv once hand_check.py score has written them

    python -m pipeline.judge.model_coders
"""
from pathlib import Path

import pandas as pd

from pipeline.judge.hand_check import KIT, OUT, judge_vs_humans, load_filled, rater_agreement

REPO = Path(__file__).resolve().parents[2]
CODERS = REPO / "experiment/judge/model_coders"
TABLE = REPO / "report/4_final_report/tables/judge_check.tex"
SHOWN = ["money_point", "return_point", "documents_point", "trip_point", "unfounded_point", "verdict"]


def cell(x):
    if x is None or pd.isna(x):
        return "--"
    s = f"{x:.2f}"
    return s[1:] if s.startswith("0") else s.replace("-0", "$-$")


def columns(agreement, against):
    """Per code: alpha between the coders, the judge's F1 (verdict: macro F1) and kappa on the sample."""
    a = agreement.set_index("code")
    v = against[(against.model == "all") & (against.scope == "sample")].set_index("code")
    return {c: [a.loc[c, "alpha_nominal"], v.loc[c, "macro_f1" if c == "verdict" else "f1"], v.loc[c, "kappa"]]
            for c in SHOWN}


def table(models, humans=None):
    sides = [("two models", models)] + ([("three authors", humans)] if humans else [])
    n = len(sides)
    lines = ["% Written by pipeline/judge/model_coders.py; do not edit.", "\\begin{table}[ht]", "\\centering",
             "\\footnotesize", "\\setlength{\\tabcolsep}{4pt}", "\\begin{tabular}{@{}l" + " rrr" * n + "@{}}",
             "\\toprule",
             " & " + " & ".join(f"\\multicolumn{{3}}{{c}}{{{name}}}" for name, _ in sides) + " \\\\",
             " ".join(f"\\cmidrule(lr){{{2 + 3 * i}-{4 + 3 * i}}}" for i in range(n)),
             "Code" + " & $\\alpha$ & judge F1 & judge $\\kappa$" * n + " \\\\", "\\midrule"]
    for code in SHOWN:
        values = [cell(x) for _, side in sides for x in side[code]]
        lines.append(f"{code.replace('_', chr(92) + '_')} & " + " & ".join(values) + " \\\\")
    who = "two other language models (Claude Opus 5.6 and Claude Sonnet 5.6)"
    lines += ["\\bottomrule", "\\end{tabular}",
              f"\\caption{{The judge against {who}" + (" and against the three authors" if humans else "")
              + ", who labelled the same 155 reasons without seeing its codes. $\\alpha$: agreement among the "
              "labellers \\citep{krippendorff2011computing}; the two models come from one family. F1 and $\\kappa$ "
              "\\citep{cohen1960coefficient}: the judge against the "
              "label "
              + ("most of them" if humans else "both") + " gave; verdict: F1 averaged over the bands. "
              "The two nationality codes have too few cases (see text).}",
              "\\label{tab:judge-check}", "\\end{table}"]
    return "\n".join(lines) + "\n"


def main():
    key = pd.read_csv(KIT / "key" / "key.csv")
    labels, _ = load_filled(sorted(CODERS.glob("coder_*.csv")))
    agreement, pairs = rater_agreement(labels, key)
    against, _, _ = judge_vs_humans(labels, key)
    # hand_check calls the reference "human"; here it is the label both models gave
    agreement = agreement.rename(columns={"human_yes": "coder_yes"})
    against = against.rename(columns={"human_positives": "coder_positives", "no_majority": "coders_differ"})
    agreement.round(6).to_csv(OUT / "judge_models_agreement.csv", index=False)
    pairs.round(6).to_csv(OUT / "judge_models_pairwise.csv", index=False)
    against.round(6).to_csv(OUT / "judge_models_vs_judge.csv", index=False)
    humans = None
    if (OUT / "judge_human_agreement.csv").exists():
        humans = columns(pd.read_csv(OUT / "judge_human_agreement.csv"), pd.read_csv(OUT / "judge_human_vs_judge.csv"))
    TABLE.write_text(table(columns(agreement, against), humans), encoding="utf-8", newline="\n")
    pd.set_option("display.width", 250, "display.max_columns", 40)
    print(agreement.round(2).to_string(index=False))
    show = ["code", "model", "scope", "items", "coders_differ", "coder_positives", "judge_positives", "accuracy",
            "precision", "recall", "f1", "macro_f1", "kappa", "kappa_low", "kappa_high"]
    print(against.reindex(columns=show).round(2).to_string(index=False))
    print(pairs.round(2).to_string(index=False))


if __name__ == "__main__":
    main()
