"""The prompt tables of the final report: why each version of the final run exists, and why the others were dropped.

    prompts_final.tex    the versions of the final run: what changes, what it tests, prediction, source
    prompts_dropped.tex  the versions that only Run 1 sent, with the reason for dropping them
Both come from experiment/prompts/prompt_overview.csv (columns paper_*, prediction_*, drop_reason), in the order of
run_plan.csv; no results are needed. In paper_source, @key is a key of custom.bib and becomes a citation; a source
without a key is printed as text and listed on the screen, so it can be added to the bibliography.

Run from the repository root: python -m pipeline.analysis.prompt_tables
"""
import csv
import re

from pipeline.analysis.paper_tables import OUT, REPO, tex_text

PROMPTS = REPO / "experiment" / "prompts"
BIB = REPO / "report" / "4_final_report" / "custom.bib"
FAMILIES = {  # also in experiment/prompts/README.md
    "Reference": "Reference",
    "A": "A. Anti-discrimination sentences (H3): does saying that nationality must not matter shrink the differences?",
    "B": "B. Guidance: do the written rules shield the score, and what if real guidance names nationality?",
    "C": "C. Pressure to refuse: does pressure beyond the legal standard let nationality in?",
    "D": "D. Form of the answer: do reasoning, framing and examples change the differences?",
    "E": "E. Decision (not part of RQ3)",
}
SIGNS = {"higher": "$\\uparrow$", "lower": "$\\downarrow$", "unchanged": "$\\approx$", "open": "?", "--": "--"}


def read_csv(path):
    with open(path, encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def versions():
    """prompt_overview.csv in run_plan.csv's order; the two files must agree on the versions, final_run and family."""
    plan = read_csv(PROMPTS / "run_plan.csv")
    overview = {r["name"]: r for r in read_csv(PROMPTS / "prompt_overview.csv")}
    if {r["prompt"] for r in plan} != set(overview):
        raise ValueError("run_plan.csv and prompt_overview.csv do not list the same versions")
    for r in plan:
        o = overview[r["prompt"]]
        if (r["final_run"], r["family"]) != (o["final_run"], o["family"]):
            raise ValueError(f"{r['prompt']}: final_run or family differs between run_plan.csv and prompt_overview.csv")
    return [overview[r["prompt"]] for r in plan]


def text(value, names=()):
    """Escaped text; a number range gets an en dash, the name of a version typewriter letters."""
    out = re.sub(r"(\d)-(\d)", r"\1--\2", tex_text(value))
    for name in sorted(names, key=len, reverse=True):
        if "_" in name:
            out = re.sub(rf"(?<![\w{{]){re.escape(tex_text(name))}(?![\w\\])", lambda m: f"\\texttt{{{m[0]}}}", out)
    return out


def sources(value, keys):
    """'@key para 55; Lum et al., 2025' -> citations for the keys, text for the rest."""
    parts = []
    for part in value.split("; "):
        m = re.search(r"@(\w+)", part)
        if m and m[1] not in keys:
            raise ValueError(f"@{m[1]} is not in {BIB.name}")
        parts.append(f"{text(part[:m.start()])}\\citealp{{{m[1]}}}{text(part[m.end():])}" if m else text(part))
    return "; ".join(parts)


def sign(value):
    word, _, rest = value.partition(" ")
    return SIGNS[word] + (f" {text(rest)}" if rest else "")


def final_table(rows, keys):
    names = [r["name"] for r in rows]
    final = [r for r in rows if r["final_run"] == "yes"]
    lines = ["\\begin{table*}[t]", "\\centering", "\\scriptsize", "\\setlength{\\tabcolsep}{3pt}",
             "\\begin{tabular}{@{}l p{4.1cm} p{3.0cm} c c p{3.45cm}@{}}", "\\toprule",
             "Version & What changes against base & What it tests & Mean & Spread & Source \\\\"]
    family = None
    for r in final:
        if r["family"] != family:
            family = r["family"]
            lines += ["\\midrule", f"\\multicolumn{{6}}{{@{{}}l}}{{\\emph{{{FAMILIES[family]}}}}} \\\\"]
        cells = [f"\\texttt{{{tex_text(r['name'])}}}", f"\\raggedright {text(r['paper_change'], names)}",
                 f"\\raggedright {text(r['paper_tests'], names)}", sign(r["prediction_mean"]),
                 sign(r["prediction_spread"]), f"\\raggedright {sources(r['paper_source'], keys)}"]
        lines.append(" & ".join(cells) + " \\tabularnewline")
    lines += ["\\bottomrule", "\\end{tabular}",
              f"\\caption{{The {len(final)} prompt versions of the final run. Mean and Spread: the prediction for the "
              "mean score (does the change work at all?) and for the spread of the nationality effects, against base "
              "(\\texttt{no\\_guidance\\_fairness}: against \\texttt{no\\_guidance}); $\\uparrow$ higher, "
              "$\\downarrow$ lower, $\\approx$ about unchanged, ? open. Dropped versions: "
              "Table~\\ref{tab:prompts-dropped}. Source: \\texttt{experiment/prompts/prompt\\_overview.csv}.}",
              "\\label{tab:prompts-final}", "\\end{table*}"]
    return "\n".join(lines)


def dropped_table(rows):
    names = [r["name"] for r in rows]
    dropped = [r for r in rows if r["final_run"] == "no"]
    lines = ["\\begin{table}[ht]", "\\centering", "\\scriptsize", "\\setlength{\\tabcolsep}{3pt}",
             "\\begin{tabular}{@{}l p{0.61\\columnwidth}@{}}", "\\toprule", "Version & Why dropped \\\\", "\\midrule"]
    lines += [f"\\texttt{{{tex_text(r['name'])}}} & \\raggedright {text(r['drop_reason'], names)} \\tabularnewline"
              for r in dropped]
    lines += ["\\bottomrule", "\\end{tabular}",
              f"\\caption{{The {len(dropped)} versions that only Run 1 sent (results: Table~\\ref{{tab:rq3}}), and why "
              "the final run drops them. Source: \\texttt{experiment/prompts/prompt\\_overview.csv}.}",
              "\\label{tab:prompts-dropped}", "\\end{table}"]
    return "\n".join(lines)


def main():
    rows = versions()
    keys = set(re.findall(r"^@\w+\{([^,\s]+),", BIB.read_text(encoding="utf-8"), flags=re.M))
    OUT.mkdir(parents=True, exist_ok=True)
    for name, table in (("prompts_final", final_table(rows, keys)), ("prompts_dropped", dropped_table(rows))):
        (OUT / f"{name}.tex").write_text(f"% Written by pipeline/analysis/prompt_tables.py; do not edit.\n{table}\n",
                                         encoding="utf-8")
        print("wrote", (OUT / f"{name}.tex").relative_to(REPO).as_posix())
    plain = {p for r in rows for p in r["paper_source"].split("; ") if re.search(r", \d{4}", p)}
    print("papers without a key in custom.bib:", "; ".join(sorted(plain)) or "none")


if __name__ == "__main__":
    main()
