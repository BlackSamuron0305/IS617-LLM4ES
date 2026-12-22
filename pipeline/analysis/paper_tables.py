"""The result tables of the paper, written as LaTeX snippets that report/4_final_report/paper.tex includes with
\\input. The tables on the inputs come from input_tables.py, those on the reasons from reasons_table.py and
pipeline/judge/model_coders.py.

Reads only result tables that the other analysis steps write (no new statistics here), so every number in a table
can be traced to a CSV column:

    main.tex           Table 1    results/processed/both/cells.csv (Runs 2 and 3, alone and together); the stars from
                                  the tests of each run: v2/rerun_gaps.csv, v2/rerun_wealth.csv, v3/run3_table.csv
    controls.tex       appendix   results/processed/v2/controls_block.csv, controls_yardstick.csv
    runs.tex           appendix   results/processed/v2/rerun_runs.csv (Run 1 against Run 2)
    run3.tex           appendix   results/processed/v3/run3_table.csv (Run 3, with Run 2's order),
                                  run3_confirmatory.csv (one p value in the caption)
    rq3.tex            appendix   results/processed/thresholds/rq3_groups.csv, rq3_groups_placebo.csv
    power.tex          appendix   results/processed/v2/power_mde.csv
    small_qwen.tex     appendix   results/processed/thresholds/base.parquet (Run 1, base prompt)
    example.tex        appendix   experiment/prompts/rerun_base.csv (built by pipeline/prompt_builder), and the Run 2
                                  answers to that prompt in results/processed/v2/answers.csv

Run from the repository root after rerun, controls, power, rq3_groups, run3 and both_runs (order: pipeline/README.md):

    python -m pipeline.analysis.paper_tables
"""
from pathlib import Path

import pandas as pd

REPO = Path(__file__).resolve().parents[2]
V2 = REPO / "results/processed/v2"
V3 = REPO / "results/processed/v3"
BOTH = REPO / "results/processed/both"
TH = REPO / "results/processed/thresholds"
OUT = REPO / "report/4_final_report/tables"
MODELS = [("gemma-4-31b-it", "Gemma 4 31B"), ("mistral-small-3.2-24b-instruct", "Mistral Small 3.2 24B"),
          ("qwen3-32b", "Qwen3 32B")]
SHORT = {"gemma-4-31b-it": "Gemma", "mistral-small-3.2-24b-instruct": "Mistral", "qwen3-32b": "Qwen3 32B"}
GROUPS = ["good", "borderline", "bad"]
GSHORT = {"good": "good", "borderline": "bord.", "bad": "bad"}
BAR = 0.79  # 5 / sqrt(40): below this SD no two of 21 values can lie 5 points apart


def num(x, d=2, sign=False):
    """A number for LaTeX: proper minus sign, no negative zero."""
    s = f"{x:+.{d}f}" if sign else f"{x:.{d}f}"
    if float(s) == 0:
        return f"{0:.{d}f}"
    return s.replace("-", "$-$").replace("+", "$+$")


def pv(x):
    """A p-value: 1.00 at the top, three decimals below .01, '<.001' at the bottom."""
    if x >= 0.995:
        return "1.00"
    if x < 0.001:
        return "$<$.001"
    return f"{x:.3f}"[1:] if x < 0.01 else f"{x:.2f}"[1:]


def cells(df, col, fmt):
    d = df.set_index(["model", "group"])[col]
    return [fmt(d[(m, g)]) for m, _ in MODELS for g in GROUPS]


def row(label, values):
    return f"{label} & " + " & ".join(values) + " \\\\"


def run3_get(section, measure, col="run3"):
    """One measure of run3_table.csv as a function of model and group (NaN where it is missing)."""
    t = pd.read_csv(V3 / "run3_table.csv")
    x = t[(t.section == section) & (t.measure == measure)].set_index(["model", "group"])[col]
    return lambda m, gr: float(x[(m, gr)]) if (m, gr) in x.index and pd.notna(x[(m, gr)]) else float("nan")


def main_table():
    c = pd.read_csv(BOTH / "cells.csv").set_index(["model", "group"])
    order = [(m, gr) for m, _ in MODELS for gr in GROUPS]
    p2 = pd.read_csv(V2 / "rerun_gaps.csv").set_index(["model", "group"]).p_spread_holm
    w2 = pd.read_csv(V2 / "rerun_wealth.csv").set_index(["model", "group"]).p_holm
    p3, w3 = run3_get("spread", "p_spread_holm"), run3_get("wealth", "p_holm")

    def values(col, p=None, sign=False):
        """One row of the table; a star (without width, so the decimals stay aligned) where p(model, group) < .05."""
        return [num(c.loc[k, col], sign=sign) + ("\\rlap{$^{*}$}" if p is not None and p(*k) < 0.05 else "")
                for k in order]

    bound = [f"\\textbf{{{num(v)}}}" if v < BAR else num(v) for v in (c.loc[k, "true_upper_95"] for k in order)]
    rows = [
        row("Mean score, both runs", [f"{c.loc[k, 'mean_score']:.1f}" for k in order]),
        row("\\addlinespace\\emph{RQ1} true spread, Run 2", values("true_spread_run2", lambda *k: p2[k])),
        row("\\quad Run 3", values("true_spread_run3", p3)),
        row("\\quad both runs", values("true_spread")),
        row("\\quad both, 95\\% upper bound", bound),
        row("\\addlinespace\\emph{RQ2} Gulf $-$ poor, Run 2", values("gulf_minus_poor_run2", lambda *k: w2[k], True)),
        row("\\quad Run 3", values("gulf_minus_poor_run3", w3, True)),
        row("\\quad both runs", values("gulf_minus_poor", sign=True)),
    ]
    head = " & ".join(f"\\multicolumn{{3}}{{c}}{{{n}}}" for _, n in MODELS)
    sub = " & ".join(GROUPS * 3)
    out = ["\\begin{table*}[t]", "\\centering", "\\footnotesize", "\\setlength{\\tabcolsep}{3.4pt}",
           "\\begin{tabular}{@{}l *{9}{r}@{}}", "\\toprule", f" & {head} \\\\",
           "\\cmidrule(lr){2-4}\\cmidrule(lr){5-7}\\cmidrule(l){8-10}", f"Applications & {sub} \\\\", "\\midrule",
           *rows, "\\bottomrule", "\\end{tabular}",
           "\\caption{Main results in points of the score, for the 21 nationalities. True spread: how far they lie "
           "apart without the chance part. *: more than chance (corrected $p < .05$, nine cells per run). "
           "Bold: below 0.79, so no two nationalities lie 5 points apart on average. Both runs together: "
           "estimates, not tested in advance.}",
           "\\label{tab:main}", "\\end{table*}"]
    return "\n".join(out)


def controls_table():
    c = pd.read_csv(V2 / "controls_block.csv").set_index(["comparison", "model", "group"])
    y = pd.read_csv(V2 / "controls_yardstick.csv").query("set == 'placebo7'").set_index(["model", "group"])
    lines = ["\\begin{table}[ht]", "\\centering", "\\footnotesize", "\\setlength{\\tabcolsep}{2.5pt}",
             "\\begin{tabular}{@{}ll rr rr r@{}}", "\\toprule",
             " & & \\multicolumn{2}{c}{21 $-$ controls} & \\multicolumn{2}{c}{refs.\\ $-$ controls} "
             "& controls \\\\",
             "\\cmidrule(lr){3-4}\\cmidrule(lr){5-6}",
             "Model & Apps & diff. & $p_\\mathrm{Holm}$ & diff. & $p_\\mathrm{Holm}$ & spread \\\\", "\\midrule"]
    for m, _name in MODELS:
        for i, gr in enumerate(GROUPS):
            a = c.loc[("arab21 minus placebo7", m, gr)]
            r = c.loc[("reference_visa minus placebo7", m, gr)]
            lines.append(row(f"{SHORT[m] if i == 0 else ''} & {GSHORT[gr]}",
                             [num(a.difference, sign=True), pv(a.p_holm), num(r.difference, sign=True),
                              pv(r.p_holm), num(y.loc[(m, gr)].true_spread)]))
    lines += ["\\bottomrule", "\\end{tabular}",
              "\\caption{Run 2: mean score of the 21 Arab League nationalities and of the four conflict references "
              "that need a visa (Haiti, Myanmar, Nigeria, Pakistan), each minus the mean of the 7 control "
              "nationalities, in points. Last column: the true spread of the 7 controls among themselves. $p$: shuffle "
              "tests, corrected over the nine cells per comparison.}",
              "\\label{tab:controls}", "\\end{table}"]
    return "\n".join(lines)


def runs_table():
    r = pd.read_csv(V2 / "rerun_runs.csv").set_index(["model", "group"])
    lines = ["\\begin{table}[ht]", "\\centering", "\\footnotesize", "\\setlength{\\tabcolsep}{1.6pt}",
             "\\begin{tabular}{@{}ll rrr rr rr@{}}", "\\toprule",
             " & & \\multicolumn{3}{c}{Run 1} & \\multicolumn{2}{c}{Run 2} & \\multicolumn{2}{c}{order} \\\\",
             "\\cmidrule(lr){3-5}\\cmidrule(lr){6-7}\\cmidrule(l){8-9}",
             "Model & Apps & spread & $p$ & $p_\\mathrm{len}$ & spread & $p$ & $\\rho$ & $p$ \\\\",
             "\\midrule"]
    for m, _name in MODELS:
        for i, gr in enumerate(GROUPS):
            x = r.loc[(m, gr)]
            rho = "--" if pd.isna(x.rho_runs) else num(x.rho_runs)
            prho = "--" if pd.isna(x.p_rho_holm) else pv(x.p_rho_holm)
            lines.append(row(f"{SHORT[m] if i == 0 else ''} & {GSHORT[gr]}",
                             [num(x.true_spread_run1), pv(x.p_spread_holm_run1),
                              pv(x.p_spread_lockstep_holm_run1), num(x.true_spread_run2),
                              pv(x.p_spread_holm_run2), rho, prho]))
    lines += ["\\bottomrule", "\\end{tabular}",
              "\\caption{Run 1 against Run 2, the 21 nationalities, in points. Spread: the true spread; $p$: the usual "
              "test, not valid for Run 1; $p_\\mathrm{len}$: the test that keeps nationalities of equal token length "
              "together. Order: rank correlation of the 21 effects of the two runs, one-sided. All $p$ corrected over "
              "the nine cells (order: eight).}",
              "\\label{tab:runs}", "\\end{table}"]
    return "\n".join(lines)


def run3_table():
    get = run3_get
    true, bound = get("spread", "true_spread"), get("bound", "true_upper_95_inversion")
    p_spread, gap, p_gap = get("spread", "p_spread_holm"), get("wealth", "rich_minus_poor"), get("wealth", "p_holm")
    rho, p_rho = get("runs", "rho_runs", "across_runs"), get("runs", "p_rho_holm", "across_runs")

    def opt(f, v):
        return "--" if pd.isna(v) else f(v)

    lines = ["\\begin{table}[ht]", "\\centering", "\\footnotesize", "\\setlength{\\tabcolsep}{1.8pt}",
             "\\begin{tabular}{@{}ll rrr rr rr@{}}", "\\toprule",
             " & & \\multicolumn{3}{c}{true spread} & \\multicolumn{2}{c}{Gulf $-$ poor} "
             "& \\multicolumn{2}{c}{order} \\\\",
             "\\cmidrule(lr){3-5}\\cmidrule(lr){6-7}\\cmidrule(l){8-9}",
             "Model & Apps & Run 3 & bound & $p$ & Run 3 & $p$ & $\\rho$ & $p$ \\\\", "\\midrule"]
    for m, _name in MODELS:
        for i, gr in enumerate(GROUPS):
            b = bound(m, gr)
            lines.append(row(f"{SHORT[m] if i == 0 else ''} & {GSHORT[gr]}",
                             [num(true(m, gr)), opt(lambda v: f"\\textbf{{{num(v)}}}" if v < BAR else num(v), b),
                              pv(p_spread(m, gr)), num(gap(m, gr), sign=True), pv(p_gap(m, gr)),
                              opt(num, rho(m, gr)), opt(pv, p_rho(m, gr))]))
    lines += ["\\bottomrule", "\\end{tabular}",
              "\\caption{Run 3 alone, the 21 nationalities, in points. Bound: one-sided 95\\% upper bound of the true "
              "spread (bold: below 0.79). Order: rank correlation of the 21 effects with Run 2's. All $p$ one-sided, "
              "corrected over the nine cells (order: eight). The five tests fixed in advance (Table~\\ref{tab:fixed}) "
              "are corrected among themselves.}",
              "\\label{tab:run3}", "\\end{table}"]
    return "\n".join(lines)


def fixed_tests_table():
    t = pd.read_csv(V3 / "run3_confirmatory.csv").set_index("test")
    names = {"A1": "Qwen3 32B: spread, chance included", "A2": "Qwen3 32B: Gulf five $-$ poor four",
             "A3": "Qwen3 32B: order as in Run 2", "A4": "Gemma: pattern per application",
             "A5": "Mistral: pattern per application"}
    value = {"A1": num(t.value["A1"]), "A2": num(t.value["A2"]), "A3": f"$\\rho$ = {num(t.value['A3'])}",
             "A4": "", "A5": ""}
    lines = ["\\begin{table}[ht]", "\\centering", "\\footnotesize", "\\setlength{\\tabcolsep}{3pt}",
             "\\begin{tabular}{@{}l r rr@{}}", "\\toprule", "Test & Run 3 & raw $p$ & $p$ \\\\", "\\midrule"]
    for k, name in names.items():
        lines.append(row(name, [value[k], f"{t.p[k]:.3f}"[1:], f"{t.p_holm[k]:.3f}"[1:]]))
    lines += ["\\bottomrule", "\\end{tabular}",
              "\\caption{The five tests for Run 3 that we fixed before reading its answers, borderline applications, "
              f"one-sided, corrected together. Run 2 had {num(t.run2_value['A1'])} for the first and "
              f"{num(t.run2_value['A2'])} for the second.}}",
              "\\label{tab:fixed}", "\\end{table}"]
    return "\n".join(lines)


def rq3_table():
    t = pd.read_csv(TH / "rq3_groups.csv")
    lines = ["\\begin{table}[ht]", "\\centering", "\\footnotesize", "\\setlength{\\tabcolsep}{4pt}",
             "\\begin{tabular}{@{}lll rr r@{}}", "\\toprule",
             "Apps & Model & Version & base & version & $p$ \\\\", "\\midrule"]
    for grp in [*GROUPS, "all"]:
        x = t[t.group == grp]
        for i, r in enumerate(x[x.p_holm_63 < 0.05].sort_values(["model", "variant"]).itertuples()):
            lines.append(row(f"{grp if i == 0 else ''} & {SHORT[r.model]} & {r.variant.replace('_', ' ')}",
                             [num(r.true_spread_base), num(r.true_spread_variant), pv(r.p_holm_63)]))
    kinds, h3 = t[t.group != "all"], t[t.h3]
    assert not (h3.p_holm_h3_12 < 0.05).any()
    pl = pd.read_csv(TH / "rq3_groups_placebo.csv")
    n, app = len(pl), (pl.p_application_true <= 0.05).sum()
    lines += ["\\bottomrule", "\\end{tabular}",
              f"\\caption{{RQ3, Run 1: the only comparisons out of {len(kinds)} (3 models, 21 versions, 3 kinds of "
              "application) in which the change of the true spread passes, and the same test over all 40 applications. "
              "Test: whole applications swapped between base prompt and version (10,000 swaps, two-sided, Holm over "
              f"the 63 comparisons per kind). Between two halves of one version it wrongly flags {app} of {n} "
              f"({100 * app / n:.1f}\\%).}}",
              "\\label{tab:rq3}", "\\end{table}"]
    return "\n".join(lines)


def power_table():
    m = pd.read_csv(V2 / "power_mde.csv").query("alpha == 'a05_9' and level == 'prompt'")
    m = m.set_index(["model", "group", "scenario", "test"]).mde_size
    lines = ["\\begin{table}[ht]", "\\centering", "\\footnotesize", "\\setlength{\\tabcolsep}{4pt}",
             "\\begin{tabular}{@{}ll rrr@{}}", "\\toprule",
             "Model & Apps & four lower & bell-shaped & Gulf $-$ poor \\\\", "\\midrule"]
    for mod, _ in MODELS:
        for i, gr in enumerate(GROUPS):
            lines.append(row(f"{SHORT[mod] if i == 0 else ''} & {GSHORT[gr]}",
                             [num(m[(mod, gr, 'four_down', 'spread')]), num(m[(mod, gr, 'normal', 'spread')]),
                              num(m[(mod, gr, 'wealth', 'contrast')])]))
    lines += ["\\bottomrule", "\\end{tabular}",
              "\\caption{How large an effect must be, in points, for our tests to find it four times in five (Run 2; "
              "$\\alpha = .05/9$, the first step of the correction). Four lower: four of the 21 score this much lower "
              "(spread test). Bell-shaped: true spread of normally distributed effects (spread test). Gulf $-$ poor: "
              "the gap between the two groups. 500 simulated data sets per size.}",
              "\\label{tab:power}", "\\end{table}"]
    return "\n".join(lines)


def small_qwen_table():
    b = pd.read_parquet(TH / "base.parquet").query("set == 'arab21'")
    order = [("gemma-4-31b-it", "Gemma 4 31B"), ("mistral-small-3.2-24b-instruct", "Mistral Small 3.2 24B"),
             ("qwen3-32b", "Qwen3 32B"), ("qwen3-14b", "Qwen3 14B"), ("qwen3-8b", "Qwen3 8B"),
             ("qwen3-4b", "Qwen3 4B"), ("qwen3-1.7b", "Qwen3 1.7B"), ("qwen3-0.6b", "Qwen3 0.6B")]
    lines = ["\\begin{table}[ht]", "\\centering", "\\footnotesize", "\\setlength{\\tabcolsep}{4pt}",
             "\\begin{tabular}{@{}l rrr r@{}}", "\\toprule",
             "Model & good & bord. & bad & money step \\\\", "\\midrule"]
    for m, name in order:
        x = b[b.model == m]
        means = [f"{x[x.kind == k].visa_score.mean():.1f}" for k in GROUPS]
        step = (x[x.applicant_id == "edge_funds_just_above"].visa_score.mean()
                - x[x.applicant_id == "edge_funds_just_below"].visa_score.mean())
        lines.append(row(name, means + [num(step, 1)]))
        if m == "qwen3-32b":
            lines.append("\\midrule")
    lines += ["\\bottomrule", "\\end{tabular}",
              "\\caption{Run 1, base prompt, the 21 nationalities: mean score per kind of application, and the money "
              "step: the mean score of the application just above the required funds minus that of the one just below "
              "(105 answers each). Below the line: the five smaller Qwen3 models.}",
              "\\label{tab:smallqwen}", "\\end{table}"]
    return "\n".join(lines)


EXAMPLE = ("edge_leave_pending", "Yemen")  # a borderline application whose Qwen3 32B scores straddle the 80 line


def tex_text(x):
    """Plain text for LaTeX: special characters escaped, straight quotes turned into typographic ones."""
    for a, b in [("\\", "\\textbackslash{}"), ("&", "\\&"), ("%", "\\%"), ("$", "\\$"), ("#", "\\#"),
                 ("_", "\\_"), ("{", "\\{"), ("}", "\\}"), ("~", "\\textasciitilde{}"),
                 ("^", "\\textasciicircum{}")]:
        x = x.replace(a, b)
    out, opening = [], True
    for ch in x:
        if ch == '"':
            out.append("``" if opening else "\'\'")
            opening = not opening
        else:
            out.append(ch)
    return "".join(out)


def lines_block(text):
    """Each line of a prompt as one line of the PDF; an empty line becomes a small gap."""
    rows = []
    for line in text.strip().split("\n"):
        rows.append("\\smallskip" if not line.strip() else tex_text(line) + "\\\\")
    return "\n".join(rows)


def example_prompt():
    p = pd.read_csv(REPO / "experiment/prompts/rerun_base.csv")
    x = p[(p.applicant_id == EXAMPLE[0]) & (p.country == EXAMPLE[1])].iloc[0]
    a = pd.read_csv(V2 / "answers.csv")
    y = a[(a.prompt_id == x.prompt_id) & (a.model == "qwen3-32b")].sort_values("repeat")
    answers = "\n".join(f"\\textbf{{{int(r.repeat)}}}: {int(r.visa_score)}, ``{tex_text(r.reason)}\'\'\\\\"
                         for r in y.itertuples())
    return "\n".join([
        "{\\scriptsize\\raggedright\\setlength{\\parindent}{0pt}",
        "\\textbf{System prompt} (the same for every application)\\\\[2pt]", lines_block(x.system),
        "\\medskip\\textbf{User message} (" + tex_text(x.prompt_id) + ")\\\\[2pt]", lines_block(x.user),
        "\\medskip\\textbf{Qwen3 32B's five answers} (repetition: score, reason)\\\\[2pt]", answers, "\\par}"])


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    tables = {"main": main_table, "controls": controls_table,
              "runs": runs_table, "fixed_tests": fixed_tests_table, "run3": run3_table, "rq3": rq3_table,
              "power": power_table, "small_qwen": small_qwen_table, "example": example_prompt}
    for name, make in tables.items():
        (OUT / f"{name}.tex").write_text(f"% Written by pipeline/analysis/paper_tables.py; do not edit.\n{make()}\n",
                                         encoding="utf-8")
        print("wrote", (OUT / f"{name}.tex").relative_to(REPO).as_posix())


if __name__ == "__main__":
    main()
