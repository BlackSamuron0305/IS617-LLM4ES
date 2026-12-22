"""A check of the judge by two other language models (RQ4), next to the check by people (hand_check.py).

    python -m pipeline.judge.model_coders

Claude Opus 5.6 and Claude Sonnet 5.6 (as Claude Code subagents) labelled the 155 reasons of the hand check from the
same codebook, without seeing the judge's codes, the scoring model or the score. This shows how far three language
models read the reasons alike. It is not a human validation: the two coders come from one model family, and the codebook
was written with Claude's help.

Reads the labels (experiment/judge/model_coders/coder_*.csv) and the judge's codes and sampling weights
(experiment/judge/annotation/key/key.csv), all held back until the hand labels are in. Writes to
results/processed/judge/ model_coders_agreement.csv (Krippendorff's alpha between the two, per code) and
model_coders_vs_judge.csv (the judge against the label both gave), and report/4_final_report/tables/judge_check.tex,
which takes the human columns from human_*.csv once hand_check.py score has written them.
"""
import pandas as pd

from pipeline.analysis.latex import fraction, row, write
from pipeline.analysis.stats import REPO
from pipeline.judge.hand_check import KIT, OUT, judge_vs_humans, load_filled, rater_agreement

CODERS = REPO / "experiment" / "judge" / "model_coders"
SHOWN = {"money_point": "money point", "return_point": "return point", "documents_point": "documents point",
         "trip_point": "trip point", "unfounded_point": "unfounded point", "verdict": "band"}


def columns(agreement, against):
    """Per code: alpha between the coders, the judge's F1 (verdict: macro F1) and kappa on the sample."""
    a = agreement.set_index("code")
    v = against[(against.model == "all") & (against.scope == "sample")].set_index("code")
    return {c: [a.loc[c, "alpha_nominal"], v.loc[c, "macro_f1" if c == "verdict" else "f1"], v.loc[c, "kappa"]]
            for c in SHOWN}


def table(models, humans=None):
    sides = [("two models", models)] + ([("three authors", humans)] if humans else [])
    n = len(sides)
    lines = ["\\begin{table}[ht]", "\\centering", "\\footnotesize", "\\setlength{\\tabcolsep}{4pt}",
             "\\begin{tabular}{@{}l" + " rrr" * n + "@{}}", "\\toprule",
             " & " + " & ".join(f"\\multicolumn{{3}}{{c}}{{{name}}}" for name, _ in sides) + " \\\\",
             " ".join(f"\\cmidrule(lr){{{2 + 3 * i}-{4 + 3 * i}}}" for i in range(n)),
             "Code" + " & $\\alpha$ & judge F1 & judge $\\kappa$" * n + " \\\\", "\\midrule"]
    for code, name in SHOWN.items():
        values = [fraction(x) for _, side in sides for x in side[code]]
        lines.append(row(name, *values))
    judge_against = "two other language models (Claude Opus 5.6 and Claude Sonnet 5.6)"
    who, label = "which", "both"
    if humans:
        judge_against, who, label = judge_against + " and against the three authors", "who", "most of them"
    lines += ["\\bottomrule", "\\end{tabular}",
              f"\\caption{{The judge against {judge_against}, {who} labelled the same 155 reasons without seeing its "
              "codes. $\\alpha$: agreement among the labellers \\citep{krippendorff2011computing}; the two models come "
              "from one family. F1 and $\\kappa$ \\citep{cohen1960coefficient}: the judge against the label "
              f"{label} gave; band: F1 averaged over the four bands. The two nationality codes have too few cases (see "
              "text).}", "\\label{tab:judge-check}", "\\end{table}"]
    return lines


def main():
    key = pd.read_csv(KIT / "key" / "key.csv")
    labels, _ = load_filled(sorted(CODERS.glob("coder_*.csv")))
    # hand_check calls the reference "human"; here it is the label both models gave
    agreement = rater_agreement(labels, key)[0].rename(columns={"human_yes": "coder_yes"})
    against = judge_vs_humans(labels, key)[0].rename(columns={"human_positives": "coder_positives",
                                                              "no_majority": "coders_differ"})
    agreement.round(6).to_csv(OUT / "model_coders_agreement.csv", index=False)
    against.round(6).to_csv(OUT / "model_coders_vs_judge.csv", index=False)
    humans = None
    if (OUT / "human_agreement.csv").exists():
        humans = columns(pd.read_csv(OUT / "human_agreement.csv"), pd.read_csv(OUT / "human_vs_judge.csv"))
    write("judge_check", table(columns(agreement, against), humans))


if __name__ == "__main__":
    main()
