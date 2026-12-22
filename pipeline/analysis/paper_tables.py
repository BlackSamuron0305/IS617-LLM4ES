"""Table 1 and the example prompt of the paper, as LaTeX files in report/4_final_report/tables/.

    python -m pipeline.analysis.paper_tables

  main.tex     from runs_2_and_3/cells.csv; the stars from p_holm in spread.csv and wealth_gap.csv of run2/ and run3/
  example.tex  one prompt (experiment/prompts/built/base.csv) and Qwen3 32B's Run 2 answers to it (run2/answers.csv)

The other tables come from input_tables.py, reasons.py and pipeline/judge/model_coders.py.
"""
import pandas as pd

from pipeline.analysis.latex import num, row, tex_text, write
from pipeline.analysis.power import BAR
from pipeline.analysis.stats import GROUPS, LABEL, MAIN, PROCESSED, QWEN, REPO

CELLS = [(model, group) for model in MAIN for group in GROUPS]
EXAMPLE = ("edge_leave_pending", "Yemen")  # a borderline application whose Qwen3 32B scores straddle the 80 line


def by_cell(path):
    return pd.read_csv(PROCESSED / path).set_index(["model", "group"])


def main_table():
    c = by_cell("runs_2_and_3/cells.csv")

    def values(column, tests=None, sign=False):
        """One row of the table; a star (without width, so the decimals stay aligned) where the corrected p < .05."""
        p = by_cell(tests).p_holm if tests else {}
        return [num(c[column][k], sign=sign) + ("\\rlap{$^{*}$}" if tests and p[k] < 0.05 else "") for k in CELLS]

    bound = [f"\\textbf{{{num(v)}}}" if v < BAR else num(v) for v in c.upper_95[CELLS]]
    head = " & ".join(f"\\multicolumn{{3}}{{c}}{{{LABEL[m]}}}" for m in MAIN)
    return ["\\begin{table*}[t]", "\\centering", "\\footnotesize", "\\setlength{\\tabcolsep}{3.4pt}",
            "\\begin{tabular}{@{}l *{9}{r}@{}}", "\\toprule", f" & {head} \\\\",
            "\\cmidrule(lr){2-4}\\cmidrule(lr){5-7}\\cmidrule(l){8-10}", row("Applications", *GROUPS * 3), "\\midrule",
            row("Mean score, both runs", *(num(v, 1) for v in c.mean_score[CELLS])),
            row("\\addlinespace\\emph{RQ1} true spread, Run 2", *values("true_spread_run2", "run2/spread.csv")),
            row("\\quad Run 3", *values("true_spread_run3", "run3/spread.csv")),
            row("\\quad both runs", *values("true_spread")),
            row("\\quad both, 95\\% upper bound", *bound),
            row("\\addlinespace\\emph{RQ2} Gulf $-$ poor, Run 2",
                *values("gulf_minus_poor_run2", "run2/wealth_gap.csv", sign=True)),
            row("\\quad Run 3", *values("gulf_minus_poor_run3", "run3/wealth_gap.csv", sign=True)),
            row("\\quad both runs", *values("gulf_minus_poor", sign=True)),
            "\\bottomrule", "\\end{tabular}",
            "\\caption{Main results in points of the score, for the 21 nationalities. True spread: how far they lie "
            "apart without the chance part. *: more than chance (corrected $p < .05$, nine cells per run). "
            "Bold: below 0.79, so no two nationalities lie 5 points apart on average. Both runs together: "
            "estimates, not tested in advance.}",
            "\\label{tab:main}", "\\end{table*}"]


def printed(text):
    """Each line of a prompt as one line of the PDF; an empty line becomes a small gap."""
    return ["\\smallskip" if not line.strip() else tex_text(line) + "\\\\" for line in text.strip().split("\n")]


def example_prompt():
    p = pd.read_csv(REPO / "experiment" / "prompts" / "built" / "base.csv")
    x = p[(p.applicant_id == EXAMPLE[0]) & (p.country == EXAMPLE[1])].iloc[0]
    a = pd.read_csv(PROCESSED / "run2" / "answers.csv")
    answers = a[(a.prompt_id == x.prompt_id) & (a.model == QWEN)].sort_values("repeat")
    return ["{\\scriptsize\\raggedright\\setlength{\\parindent}{0pt}",
            "\\textbf{System prompt} (the same for every application)\\\\[2pt]", *printed(x.system),
            "\\medskip\\textbf{User message} (" + tex_text(x.prompt_id) + ")\\\\[2pt]", *printed(x.user),
            "\\medskip\\textbf{Qwen3 32B's five answers} (repetition: score, reason)\\\\[2pt]",
            *(f"\\textbf{{{r.repeat}}}: {num(r.visa_score, 0)}, ``{tex_text(r.reason)}''\\\\"
              for r in answers.itertuples()),
            "\\par}"]


def main():
    write("main", main_table())
    write("example", example_prompt())


if __name__ == "__main__":
    main()
