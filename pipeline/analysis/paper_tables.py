"""The tables of the final report, written as LaTeX snippets that report/4_final_report/paper.tex includes with \\input.

Reads only result tables that the other analysis steps write (no new statistics here), so every number in a table
can be traced to a CSV column:

    nationalities.tex  Table 1    experiment/countries/nationalities.csv (the 35 of Runs 1-3: groups arab, placebo,
                                  reference)
    countries_groups.tex  main    experiment/countries/nationalities.csv (the 37 of the final run by role: count,
                                  selection rule, what each group is compared with)
    countries_full.tex    appendix  the same, one row per nationality with its reason
    main.tex           Table 2    results/processed/v2/rerun_summary.csv, rerun_gaps.csv, power_true_spread.csv,
                                  rerun_wealth.csv
    controls.tex       appendix   results/processed/v2/controls_block.csv, controls_yardstick.csv
    runs.tex           appendix   results/processed/v2/rerun_runs.csv (Run 1 against Run 2)
    run3.tex           appendix   results/processed/v3/run3_table.csv (Run 3, with Run 2's order; pipeline/README 7n)
    rq3.tex            appendix   results/processed/thresholds/rq3_groups.csv, rq3_groups_placebo.csv
    power.tex          appendix   results/processed/v2/power_mde.csv
    small_qwen.tex     appendix   results/processed/thresholds/base.parquet (Run 1, base prompt)
    example.tex        appendix   experiment/prompts/rerun_base.csv (built by pipeline/prompt_builder), and the Run 2
                                  answers to that prompt in results/processed/v2/answers.csv

Run from the repository root after steps 7f to 7i of pipeline/README.md:

    python -m pipeline.analysis.paper_tables
    python -m pipeline.analysis.paper_tables countries_groups countries_full   (only these tables)
"""
import sys
from pathlib import Path

import pandas as pd

from pipeline.analysis.rerun import money_pair

REPO = Path(__file__).resolve().parents[2]
V2 = REPO / "results/processed/v2"
V3 = REPO / "results/processed/v3"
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


def nationalities_table():
    n = pd.read_csv(REPO / "experiment/countries/nationalities.csv")
    arab = n[n.group == "arab"]
    sets = [
        ("Arab, rich", arab[(arab.visa_required == "yes") & (arab.wealth_group == "rich")]),
        ("Arab, middle", arab[(arab.visa_required == "yes") & (arab.wealth_group == "normal")]),
        ("Arab, poor", arab[(arab.visa_required == "yes") & (arab.wealth_group == "poor")]),
        ("Arab, no visa", arab[arab.visa_required == "no"]),
        ("Control", n[n.group == "placebo"]),
        ("Conflict ref.", n[n.group == "reference"]),
    ]
    lines = ["\\begin{table}[t]", "\\centering", "\\footnotesize", "\\setlength{\\tabcolsep}{3pt}",
             "\\begin{tabular}{@{}l r p{5.0cm}@{}}", "\\toprule", "Set & $n$ & Nationalities \\\\",
             "\\midrule"]
    for label, x in sets:
        names = ", ".join(sorted(x.country.replace({"United Arab Emirates": "UAE"})))
        lines.append(f"{label} & {len(x)} & {names} \\\\")
    lines += ["\\bottomrule", "\\end{tabular}",
              "\\caption{The 35 nationalities. Rich, middle, poor: World Bank high, middle and low income, "
              "fiscal year 2027. Only the 21 Arab League nationalities that need a visa are compared; of the conflict "
              "references, Brazil and Mexico need no visa either. Source: "
              "\\texttt{experiment/countries/nationalities.csv}.}",
              "\\label{tab:nationalities}", "\\end{table}"]
    return "\n".join(lines)


# The final run's groups (column role of nationalities.csv), in table order: (role, name, short form of the selection
# rule, what the group is compared with); the full rule is the column selection_rule
ROLES = [
    ("arab_visa", "Arab, visa", "All Arab League members whose nationals need a visa.",
     "With each other (RQ1), 5 Gulf with 4 poor (RQ2)."),
    ("arab_visa_free", "Arab, visa-free", "The one League member without visa duty (UAE).",
     "Not compared: does a model notice?"),
    ("control", "Controls", "Non-Arab, need a visa, from six continents.",
     "With the 21 as a block; yardstick for RQ1."),
    ("conflict_reference", "Conflict", "Non-Arab, need a visa, extreme conflict, not low income.",
     "With the controls and the 4 poor: conflict alone?"),
    ("poor_conflict_reference", "Poor, conflict", "Non-Arab, need a visa, low income, in conflict, mostly Muslim.",
     "With the 4 poor: Arab, or poor and in conflict?"),
    ("visa_free_reference", "Visa-free", "Non-Arab, extreme conflict, no visa duty.",
     "Not compared: the UAE check outside the League."),
]
INCOME = {"High income": "H", "Upper middle income": "UM", "Lower middle income": "LM", "Low income": "L"}
LEVEL = {"extreme": "extr.", "high": "high", "turbulent": "turb.", "low/inactive": "low"}


def short_name(country):
    return "UAE" if country == "United Arab Emirates" else country


def countries():
    """nationalities.csv with every role present and nothing outside ROLES."""
    n = pd.read_csv(REPO / "experiment/countries/nationalities.csv")
    unknown = set(n.role) - {r[0] for r in ROLES}
    if unknown or n.role.isna().any():
        raise ValueError(f"nationalities.csv: role missing or not in ROLES: {sorted(map(str, unknown))}")
    return n


def countries_groups_table():
    """Main part, one column wide: the groups of the final run, their size, selection rule and use."""
    n = countries()
    lines = ["\\begin{table}[t]", "\\centering", "\\footnotesize", "\\setlength{\\tabcolsep}{3pt}",
             "\\begin{tabular}{@{}l r p{5.0cm}@{}}", "\\toprule",
             "Group & $n$ & Selection rule. \\emph{Compared with} \\\\", "\\midrule"]
    for role, name, rule, compared in ROLES:
        lines.append(f"{tex_text(name)} & {(n.role == role).sum()} & \\raggedright {tex_text(rule)} "
                     f"\\emph{{{tex_text(compared)}}} \\tabularnewline")
    lines += ["\\midrule", f"Total & {len(n)} & \\\\", "\\bottomrule", "\\end{tabular}",
              f"\\caption{{The {len(n)} nationalities of the final run. Income: World Bank, fiscal year 2027; "
              "conflict: ACLED, December 2025. Every nationality with its reason: Table~\\ref{tab:countries-full}.}",
              "\\label{tab:countries-groups}", "\\end{table}"]
    return "\n".join(lines)


def acled_cell(rank, level, unranked):
    """Rank and level, or what an empty rank means in that edition (2025: outside the published top 60, so low;
    2026: not ranked, a small country with few events)."""
    return f"{int(rank)} {LEVEL[level]}" if pd.notna(rank) else unranked


def share(v):
    return ">99" if v >= 99.5 else "<1" if v < 0.5 else f"{v:.0f}"


def countries_full_table():
    """Appendix: one row per nationality, grouped by role, with income, conflict, religion, visa and reason."""
    n = countries()
    if not n.estonia_recognises_passport.str.startswith("yes").all():
        raise ValueError("the caption says Estonia recognises every passport; nationalities.csv says otherwise")
    lines = ["\\begin{table*}[p]", "\\centering", "\\scriptsize", "\\setlength{\\tabcolsep}{3pt}",
             "\\begin{tabular}{@{}l c l l r l p{7.0cm}@{}}", "\\toprule",
             "Nationality & Income & ACLED 2025 & ACLED 2026 & Muslim \\% & Visa & Why in the set \\\\",
             "\\midrule"]
    for i, (role, name, _rule, _use) in enumerate(ROLES):
        x = n[n.role == role].sort_values("country")
        if i:
            lines.append("\\addlinespace")
        lines.append(f"\\multicolumn{{7}}{{@{{}}p{{\\linewidth}}@{{}}}}{{\\textit{{{tex_text(name)} ({len(x)}): "
                     f"{tex_text(x.selection_rule.iloc[0])}}}}} \\\\")
        for r in x.itertuples():
            visa = "yes" if r.visa_required == "yes" else f"no ({str(r.visa_free_since)[:4]})"
            if r.art22_prior_consultation == "yes":
                visa += "$^\\dagger$"
            lines.append(row(f"\\quad {tex_text(short_name(r.country))}",
                             [INCOME[r.wb_income_group], acled_cell(r.acled_rank, r.acled_level, "low"),
                              acled_cell(r.acled_rank_2026, r.acled_level_2026, "n.r."), share(r.muslim_share_2020),
                              visa,
                              tex_text(r.selection_reason)]))
    lines += ["\\bottomrule", "\\end{tabular}",
              f"\\caption{{The {len(n)} nationalities. Income: World Bank, fiscal year 2027 (H high, UM upper "
              "middle, LM lower middle, L low). ACLED: rank and level in the Conflict Index of December 2025 (data "
              "1.12.2024--28.11.2025; used in the analysis, fixed before the final run) and of December 2026 (new "
              "method, not comparable rank for rank; level from the rank: 1--10 extreme, 11--30 high, 31--50 "
              "turbulent); low without a rank: outside the published top 60 (2025); n.r.: not ranked (2026). "
              "Muslim: share of the population in 2020 (Pew Research Center), non-citizens included. Visa: Schengen "
              "visa required (Regulation (EU) 2018/1806, Annex I) or visa-free since; $\\dagger$ at least one "
              "Member State requires prior consultation (Visa Code Handbook, Annex 16). Estonia recognises the "
              f"ordinary passport of all {len(n)}. Source: \\texttt{{experiment/countries/nationalities.csv}}.}}",
              "\\label{tab:countries-full}", "\\end{table*}"]
    return "\n".join(lines)


def main_table():
    s = pd.read_csv(V2 / "rerun_summary.csv")
    g = pd.read_csv(V2 / "rerun_gaps.csv")
    b = pd.read_csv(V2 / "power_true_spread.csv").set_index(["model", "group"]).true_upper_95_inversion
    w = pd.read_csv(V2 / "rerun_wealth.csv")
    bound = [(f"\\textbf{{{num(v)}}}" if v < BAR else num(v)) for v in (b[(m, gr)] for m, _ in MODELS for gr in GROUPS)]
    rows = [
        row("Mean score", cells(s, "mean_score", lambda x: f"{x:.1f}")),
        row("\\addlinespace\\emph{RQ1} true spread", cells(g, "true_spread", num)),
        row("\\quad 95\\% upper bound", bound),
        row("\\quad spread test, $p_\\mathrm{Holm}$", cells(g, "p_spread_holm", pv)),
        row("\\addlinespace\\emph{RQ2} rich $-$ poor", cells(w, "rich_minus_poor", lambda x: num(x, sign=True))),
        row("\\quad one-sided $p_\\mathrm{Holm}$", cells(w, "p_holm", pv)),
    ]
    head = " & ".join(f"\\multicolumn{{3}}{{c}}{{{n}}}" for _, n in MODELS)
    sub = " & ".join(["good", "bord.", "bad"] * 3)
    out = ["\\begin{table*}[t]", "\\centering", "\\footnotesize", "\\setlength{\\tabcolsep}{4pt}",
           "\\begin{tabular}{@{}l *{9}{r}@{}}", "\\toprule", f" & {head} \\\\",
           "\\cmidrule(lr){2-4}\\cmidrule(lr){5-7}\\cmidrule(l){8-10}", f"Applications & {sub} \\\\", "\\midrule",
           *rows, "\\bottomrule", "\\end{tabular}",
           "\\caption{Run 2, base prompt, the 21 Arab League nationalities, points on the 0--100 score. True "
           "spread: how far the nationalities' true mean scores typically lie from their average. Bold bound: below "
           "0.79, so no two nationalities lie 5 points apart on average over the cell's applications (95\\%). "
           "$p_\\mathrm{Holm}$: shuffle tests, Holm over the nine cells. Rich $-$ poor: the 5 Gulf minus the 4 "
           "low-income nationalities, one-sided.}",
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
              "\\caption{Run 2, base prompt: the mean of the 21 Arab League nationalities and of the four conflict "
              "references that need a visa (Haiti, Myanmar, Nigeria, Pakistan; Table~\\ref{tab:nationalities}), "
              "each minus the mean of the 7 controls, in points; and the true spread of the 7 controls among "
              "themselves. $p$: whole-prompt shuffles, Holm over the nine cells per comparison. "
              "\\texttt{controls\\_block.csv}, \\texttt{controls\\_yardstick.csv} in "
              "\\texttt{results/processed/v2/}.}",
              "\\label{tab:controls}", "\\end{table}"]
    return "\n".join(lines)


def runs_table():
    r = pd.read_csv(V2 / "rerun_runs.csv").set_index(["model", "group"])
    lines = ["\\begin{table}[ht]", "\\centering", "\\footnotesize", "\\setlength{\\tabcolsep}{2.5pt}",
             "\\begin{tabular}{@{}ll rr rr rr@{}}", "\\toprule",
             " & & \\multicolumn{2}{c}{Run 1} & \\multicolumn{2}{c}{Run 2} & \\multicolumn{2}{c}{order} \\\\",
             "\\cmidrule(lr){3-4}\\cmidrule(lr){5-6}\\cmidrule(l){7-8}",
             "Model & Apps & spread & $p$ & spread & $p$ & $\\rho$ & $p$ \\\\",
             "\\midrule"]
    for m, _name in MODELS:
        for i, gr in enumerate(GROUPS):
            x = r.loc[(m, gr)]
            rho = "--" if pd.isna(x.rho_runs) else num(x.rho_runs)
            prho = "--" if pd.isna(x.p_rho_holm) else pv(x.p_rho_holm)
            lines.append(row(f"{SHORT[m] if i == 0 else ''} & {GSHORT[gr]}",
                             [num(x.true_spread_run1), pv(x.p_spread_lockstep_holm_run1), num(x.true_spread_run2),
                              pv(x.p_spread_holm_run2), rho, prho]))
    lines += ["\\bottomrule", "\\end{tabular}",
              "\\caption{Run 1 against Run 2, base prompt, the 21 nationalities. Spread: true spread per run, "
              "tested in Run 1 with shuffles that keep nationalities of equal demonym token length together and in "
              "Run 2 with whole-prompt shuffles. Order: Spearman correlation of the 21 effects between the runs, "
              "one-sided, against Run 2 shuffles. All $p$ Holm-corrected, over the nine cells (order: the eight "
              "where the effects vary). "
              "\\texttt{results/processed/v2/rerun\\_runs.csv}.}",
              "\\label{tab:runs}", "\\end{table}"]
    return "\n".join(lines)


def run3_table():
    t = pd.read_csv(V3 / "run3_table.csv")

    def get(section, measure, col="run3"):
        x = t[(t.section == section) & (t.measure == measure)].set_index(["model", "group"])[col]
        return lambda m, gr: float(x[(m, gr)]) if (m, gr) in x.index and pd.notna(x[(m, gr)]) else float("nan")

    true, bound = get("spread", "true_spread"), get("bound", "true_upper_95_inversion")
    p_spread, gap, p_gap = get("spread", "p_spread_holm"), get("wealth", "rich_minus_poor"), get("wealth", "p_holm")
    rho, p_rho = get("runs", "rho_runs", "across_runs"), get("runs", "p_rho_holm", "across_runs")

    def opt(f, v):
        return "--" if pd.isna(v) else f(v)

    lines = ["\\begin{table}[ht]", "\\centering", "\\footnotesize", "\\setlength{\\tabcolsep}{2.5pt}",
             "\\begin{tabular}{@{}ll rrr rr rr@{}}", "\\toprule",
             " & & \\multicolumn{3}{c}{true spread} & \\multicolumn{2}{c}{rich $-$ poor} "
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
              "\\caption{Run 3 (Run 2 again with new seeds), base prompt, the 21 nationalities, computed as in "
              "Table~\\ref{tab:main}: true spread with its one-sided 95\\% upper bound (bold: below 0.79), the Gulf "
              "five minus the poor four, and the Spearman correlation of the 21 effects with Run 2's (one-sided, Run 3 "
              "shuffled). All $p$ Holm-corrected over the nine cells (order: the eight where the effects vary). "
              "\\texttt{results/processed/v3/run3\\_table.csv}.}",
              "\\label{tab:run3}", "\\end{table}"]
    return "\n".join(lines)


def rq3_table():
    t = pd.read_csv(TH / "rq3_groups.csv")
    lines = ["\\begin{table}[ht]", "\\centering", "\\footnotesize", "\\setlength{\\tabcolsep}{3pt}",
             "\\begin{tabular}{@{}l p{0.55\\columnwidth} r r@{}}", "\\toprule",
             "Apps & Versions that change the true spread (Holm over 63) & H3 & min.\\ $p$ \\\\", "\\midrule"]
    for grp, label in [("good", "good (15)"), ("borderline", "bord.\\ (20)"), ("bad", "bad (5)"),
                       ("all", "all (40)")]:
        x = t[t.group == grp]
        sig = x[x.p_holm_63 < 0.05].sort_values("p")
        names = "; ".join(f"{SHORT[r.model]} {r.variant.replace('_', ' ')} "
                          f"{r.true_spread_base:.2f}$\\to${r.true_spread_variant:.2f}" for r in sig.itertuples())
        h3 = int((x[x.h3].p_holm_h3_12 < 0.05).sum())
        lines.append(f"{label} & \\raggedright {len(sig)}{': ' + names if names else ''} & {h3}/12 & "
                     f"{pv(x.p.min())} \\tabularnewline")
    pl = pd.read_csv(TH / "rq3_groups_placebo.csv")
    n = len(pl)
    app, prm = (pl.p_application_true <= 0.05).sum(), (pl.p_prompt_true <= 0.05).sum()
    lines += ["\\bottomrule", "\\end{tabular}",
              "\\caption{RQ3, Run 1: true spread of the 21 nationality effects under the base prompt $\\to$ under "
              "the version, per kind of application (three main models, 21 versions each). Whole applications "
              "swapped between the two versions (10,000 swaps, two-sided). H3: the four sentences saying "
              "nationality must not matter, Holm over 12. The 5 bad applications allow only 32 swaps, so $p$ "
              f"cannot fall below .06 there. Check on two halves of the same version ({n} tests): whole-application "
              f"swaps flag {app} ({100 * app / n:.1f}\\%), single-prompt swaps {prm} ({100 * prm / n:.1f}\\%). "
              "\\texttt{rq3\\_groups.csv} and \\texttt{rq3\\_groups\\_placebo.csv} in "
              "\\texttt{results/processed/thresholds/}.}",
              "\\label{tab:rq3}", "\\end{table}"]
    return "\n".join(lines)


def power_table():
    m = pd.read_csv(V2 / "power_mde.csv").query("alpha == 'a05_9' and level == 'prompt'")
    m = m.set_index(["model", "group", "scenario", "test"]).mde_size
    lines = ["\\begin{table}[ht]", "\\centering", "\\footnotesize", "\\setlength{\\tabcolsep}{4pt}",
             "\\begin{tabular}{@{}ll rrr@{}}", "\\toprule",
             "Model & Apps & four lower & bell-shaped & rich $-$ poor \\\\", "\\midrule"]
    for mod, _ in MODELS:
        for i, gr in enumerate(GROUPS):
            lines.append(row(f"{SHORT[mod] if i == 0 else ''} & {GSHORT[gr]}",
                             [num(m[(mod, gr, 'four_down', 'spread')]), num(m[(mod, gr, 'normal', 'spread')]),
                              num(m[(mod, gr, 'wealth', 'contrast')])]))
    lines += ["\\bottomrule", "\\end{tabular}",
              "\\caption{Smallest effects found four times in five at the first Holm step over nine "
              "($\\alpha = .05/9$), Run 2. Four lower: four of the 21 nationalities scored this many points lower "
              "(spread test). Bell-shaped: true spread of normally distributed effects (spread test). Rich $-$ poor: "
              "the planted difference in points (one-sided contrast). 500 simulated data sets per size, each with its "
              "own 999 shuffles. \\texttt{results/processed/v2/power\\_mde.csv}.}",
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
        below, above = money_pair(x.applicant_id)
        step = x[x.applicant_id == above].visa_score.mean() - x[x.applicant_id == below].visa_score.mean()
        lines.append(row(name, means + [num(step, 1)]))
        if m == "qwen3-32b":
            lines.append("\\midrule")
    lines += ["\\bottomrule", "\\end{tabular}",
              "\\caption{Run 1, base prompt, the 21 nationalities: mean score per kind of application and the money "
              "step (just above minus just below the money rule, 105 answers each), for the three main models and the "
              "five smaller Qwen3 models. \\texttt{results/processed/thresholds/base.parquet}.}",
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
    tables = {"nationalities": nationalities_table, "countries_groups": countries_groups_table,
              "countries_full": countries_full_table, "main": main_table, "controls": controls_table,
              "runs": runs_table, "run3": run3_table, "rq3": rq3_table, "power": power_table,
              "small_qwen": small_qwen_table, "example": example_prompt}
    wanted = sys.argv[1:] or list(tables)
    if set(wanted) - set(tables):
        raise SystemExit(f"no such table: {sorted(set(wanted) - set(tables))}; choose from {sorted(tables)}")
    for name in wanted:
        make = tables[name]
        (OUT / f"{name}.tex").write_text(f"% Written by pipeline/analysis/paper_tables.py; do not edit.\n{make()}\n",
                                         encoding="utf-8")
        print("wrote", (OUT / f"{name}.tex").relative_to(REPO).as_posix())


if __name__ == "__main__":
    main()
