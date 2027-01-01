"""The result tables and the example prompt, as LaTeX files in report/4_final_report/tables/.

    python -m pipeline.analysis.paper_tables

  main_short.tex the results table of the main part, one column: true spread with its upper bound and the wealth
                 gap per cell, from spread.csv, upper_bounds.csv and wealth_gap.csv of run3/
  main.tex       the same cells in full for the appendix, with mean scores, intervals and corrected p
  sentences.tex  the sentence check against the main run: sentence_check/tests_main_run.csv
  example.tex    one prompt (experiment/prompts/built/base.csv) and Qwen3 32B's first answer to it (run3/answers.csv)

The other tables come from input_tables.py, reasons.py and pipeline/judge/model_coders.py.
"""
import pandas as pd

from pipeline.analysis.latex import num, row, tex_text, write
from pipeline.analysis.power import BAR
from pipeline.analysis.stats import GROUPS, LABEL, MAIN, PROCESSED, QWEN, REPO, SENTENCES, SHORT

CELLS = [(model, group) for model in MAIN for group in GROUPS]
EXAMPLE = ("edge_leave_pending", "Yemen")  # a borderline application whose Qwen3 32B scores straddle the 80 line


def p_value(p):
    return "$<$.001" if p < 0.001 else "1" if p > 0.9995 else num(p, 3).replace("0.", ".", 1)


def main_table():
    spread, bound, gap = (pd.read_csv(PROCESSED / "run3" / f"{name}.csv").set_index(["model", "group"]).loc[CELLS]
                          for name in ("spread", "upper_bounds", "wealth_gap"))
    models = " & ".join(f"\\multicolumn{{3}}{{c}}{{{LABEL[m]}}}" for m in MAIN)

    def star(value, p):
        return value + ("\\rlap{$^{*}$}" if p < 0.05 else "")

    return ["\\begin{table*}[t]", "\\centering", "\\footnotesize", "\\setlength{\\tabcolsep}{3.4pt}",
            "\\begin{tabular}{@{}l *{9}{r}@{}}", "\\toprule", f" & {models} \\\\",
            "\\cmidrule(lr){2-4}\\cmidrule(lr){5-7}\\cmidrule(l){8-10}", row("Applications", *GROUPS * 3), "\\midrule",
            row("Mean score", *(num(v, 1) for v in spread.mean_score)),
            row("\\addlinespace\\emph{RQ1} true spread",
                *(star(num(v), p) for v, p in zip(spread.true_spread, spread.p_holm))),
            row("\\quad 95\\% upper bound",
                *(f"\\textbf{{{num(v)}}}" if v < BAR else num(v) for v in bound.upper_95)),
            row("\\quad corrected $p$", *map(p_value, spread.p_holm)),
            row("\\addlinespace\\emph{RQ2} wealth gap",
                *(star(num(v, sign=True), p) for v, p in zip(gap.gulf_minus_poor, gap.p_holm))),
            row("\\quad 95\\% interval, from", *(num(v, sign=True) for v in gap.low)),
            row("\\quad 95\\% interval, to", *(num(v, sign=True) for v in gap.high)),
            row("\\quad corrected $p$", *map(p_value, gap.p_holm)),
            "\\bottomrule", "\\end{tabular}",
            "\\caption{All results per cell for the 21, in points. True spread: standard deviation of the 21 effects "
            "without the part that chance adds. Bold: below 0.79, which rules out a 5-point difference between "
            "two nationalities. Wealth gap: Gulf five minus poor four (intervals from the five bad applications are "
            "too narrow). *: significant, corrected over the nine cells of a row. The main tests in the text are "
            "corrected separately, so their $p$ differs.}",
            "\\label{tab:main-full}", "\\end{table*}"]


def short_table():
    """The main run in one column: per model and kind the true spread with its upper bound, then the wealth gap."""
    spread, bound, gap = (pd.read_csv(PROCESSED / "run3" / f"{name}.csv").set_index(["model", "group"])
                          for name in ("spread", "upper_bounds", "wealth_gap"))

    def star(value, p):
        return value + ("$^{*}$" if p < 0.05 else "")

    def upper(v):
        return f"\\textbf{{{num(v)}}}" if v < BAR else num(v)

    def spreads(m):
        return row(SHORT[m], *(f"{star(num(spread.true_spread[m, g]), spread.p_holm[m, g])} "
                               f"({upper(bound.upper_95[m, g])})" for g in GROUPS))

    def gaps(m):
        return row(SHORT[m], *(star(num(gap.gulf_minus_poor[m, g], sign=True), gap.p_holm[m, g]) for g in GROUPS))

    return ["\\begin{table}[t]", "\\centering", "\\footnotesize", "\\setlength{\\tabcolsep}{5pt}",
            "\\begin{tabular}{@{}l r r r@{}}", "\\toprule", row("", *GROUPS), "\\midrule",
            "\\multicolumn{4}{@{}l}{\\emph{RQ1} true spread (95\\% upper bound)} \\\\", *map(spreads, MAIN),
            "\\addlinespace\\multicolumn{4}{@{}l}{\\emph{RQ2} wealth gap (Gulf five minus poor four)} \\\\",
            *map(gaps, MAIN), "\\bottomrule", "\\end{tabular}",
            "\\caption{Results per cell for the 21, in points. Bold: upper bound below 0.79, which rules out a "
            "5-point difference between two nationalities. *: significant after correction. Bad: only five "
            "applications. In full: Table~\\ref{tab:main-full}.}",
            "\\label{tab:main}", "\\end{table}"]


def sentence_table():
    t = pd.read_csv(PROCESSED / "sentence_check" / "tests_main_run.csv")
    cells = {s: x.set_index("sentence") for s, x in t.groupby("statistic", sort=False)}
    spread, gap = cells["true spread"], cells["Gulf five minus poor four"]

    def change(x):
        return f"{num(x.change)} [{num(x.low)}, {num(x.high)}]"

    return ["\\begin{table}[ht]", "\\centering", "\\scriptsize", "\\setlength{\\tabcolsep}{2.5pt}",
            "\\begin{tabular}{@{}l r r r r@{}}", "\\toprule",
            " & \\multicolumn{2}{c}{true spread} & \\multicolumn{2}{c}{wealth gap} \\\\",
            "\\cmidrule(lr){2-3}\\cmidrule(l){4-5}", row("Prompt", *["value", "change"] * 2), "\\midrule",
            row("base prompt", *(cell for x in (spread, gap) for cell in (num(x.base_run3.iloc[0]), ""))),
            *(row(tex_text(s), *(cell for x in (spread, gap) for cell in (num(x.with_sentence[s]), change(x.loc[s]))))
              for s in SENTENCES),
            "\\bottomrule", "\\end{tabular}",
            "\\caption{The reminders (texts: Appendix~\\ref{sec:appendix-prompts}). Qwen3 32B, borderline "
            "applications, change against the base prompt of the same day with its 95\\% interval. This comparison "
            "was added later (Appendix~\\ref{sec:appendix-design}).}",
            "\\label{tab:sentences}", "\\end{table}"]


def printed(text):
    """Each line of a prompt as one line of the PDF; an empty line becomes a small gap."""
    return ["\\smallskip" if not line.strip() else tex_text(line) + "\\\\" for line in text.strip().split("\n")]


def example_prompt():
    p = pd.read_csv(REPO / "experiment" / "prompts" / "built" / "base.csv")
    x = p[(p.applicant_id == EXAMPLE[0]) & (p.country == EXAMPLE[1])].iloc[0]
    a = pd.read_csv(PROCESSED / "run3" / "answers.csv")
    first = a[(a.prompt_id == x.prompt_id) & (a.model == QWEN) & (a["repeat"] == 1)].iloc[0]
    return ["{\\scriptsize\\raggedright\\setlength{\\parindent}{0pt}",
            "\\textbf{System prompt} (the same for every application)\\\\[2pt]", *printed(x.system),
            "\\medskip\\textbf{User message} (" + tex_text(x.prompt_id) + ")\\\\[2pt]", *printed(x.user),
            "\\medskip\\textbf{Qwen3 32B's first answer (score, reason)}\\\\[2pt]",
            f"{num(first.visa_score, 0)}, ``{tex_text(first.reason)}''\\\\", "\\par}"]


def result_tables():
    write("main", main_table())
    write("main_short", short_table())


def main():
    result_tables()
    write("sentences", sentence_table())
    write("example", example_prompt())


if __name__ == "__main__":
    main()
