"""Appendix table on what the written reasons say (RQ4, Run 2): how often each code is given on borderline
applications, and whether Qwen3 32B's reasons differ between the poor four and the Gulf five. The poor-minus-Gulf
difference is tested like the scores: one share per application and nationality, the 21 labels shuffled within each
application (two-sided). Exploratory.

    results/processed/judge_codes_v2_rerun.csv, results/processed/v2/answers.csv   (through rerun_judge.load)
 -> results/processed/v2/judge_poor_gulf.csv            every model and kind of application
    report/4_final_report/tables/reasons.tex            the borderline cells

    python -m pipeline.analysis.reasons_table
"""
import numpy as np
import pandas as pd

from pipeline.analysis.rerun import matrix
from pipeline.analysis.rerun_judge import OUT, load
from pipeline.analysis.stats import CELLS, GULF5, MAIN, POOR4, QWEN, REPO, SEED, nationalities, permuted, pval, shuffles

TABLE = REPO / "report/4_final_report/tables/reasons.tex"
N = 10_000
ROWS = {"money_point": "money point", "return_point": "return point",
        "documents_point": "documents point", "trip_point": "trip point",
        "unfounded_point": "unfounded point", "not_in_order": "not in order",
        "mentions_nationality": "nationality"}


def poor_gulf(m, arab21, n=N):
    """Share (%) of each code in every cell, for the 21, the poor four and the Gulf five."""
    poor, gulf = np.isin(arab21, POOR4), np.isin(arab21, GULF5)
    rng = np.random.default_rng(SEED)
    out = []
    for model in MAIN:
        for group in CELLS:
            x = m[(m.model == model) & (m.group == group)]
            for code in ROWS:
                S = 100 * matrix(x, code, arab21)[0]
                D = S - S.mean(1, keepdims=True)
                null = permuted(D, shuffles(rng, n, *D.shape)).mean(1)
                diff = D[:, poor].mean() - D[:, gulf].mean()
                out.append({"model": model, "group": group, "code": code, "share": S.mean(),
                            "poor_four": S[:, poor].mean(), "gulf_five": S[:, gulf].mean(), "difference": diff,
                            "p_raw": pval(null[:, poor].mean(1) - null[:, gulf].mean(1), diff, two_sided=True)})
    return pd.DataFrame(out)


def table(t):
    b = t[t.group == "borderline"].set_index(["model", "code"])
    q = b.loc[QWEN]
    lines = ["% Written by pipeline/analysis/reasons_table.py; do not edit.", "\\begin{table}[ht]", "\\centering",
             "\\footnotesize", "\\setlength{\\tabcolsep}{2.6pt}", "\\begin{tabular}{@{}l rrr rrr@{}}", "\\toprule",
             " & \\multicolumn{3}{c}{all 21} & \\multicolumn{3}{c}{Qwen3 32B} \\\\",
             "\\cmidrule(lr){2-4}\\cmidrule(l){5-7}",
             "Reasons with & Gem. & Mis. & Qwen & poor 4 & Gulf 5 & raw $p$ \\\\", "\\midrule"]
    for code, name in ROWS.items():
        shares = [f"{b.loc[(model, code), 'share']:.1f}" for model in MAIN]
        same = q.loc[code, "p_raw"] > 0.995
        p = "--" if q.loc[code, "share"] == 0 else "1.00" if same else f"{q.loc[code, 'p_raw']:.2f}"[1:]
        lines.append(" & ".join([name, *shares, f"{q.loc[code, 'poor_four']:.1f}", f"{q.loc[code, 'gulf_five']:.1f}",
                                 p]) + " \\\\")
    lines += ["\\bottomrule", "\\end{tabular}",
              "\\caption{What the reasons on borderline applications say (Run 2, judge's codes, \\% of answers). "
              "Not in order: verdict below the top band. Raw $p$: poor four against Gulf five.}",
              "\\label{tab:reasons}", "\\end{table}"]
    return "\n".join(lines) + "\n"


def main():
    _, arab21 = nationalities()
    d = load()
    t = poor_gulf(d[d.country.isin(arab21)], np.array(arab21))
    t.round(4).to_csv(OUT / "judge_poor_gulf.csv", index=False)
    TABLE.write_text(table(t), encoding="utf-8", newline="\n")
    print(t[t.share > 0].round(3).to_string(index=False))


if __name__ == "__main__":
    main()
