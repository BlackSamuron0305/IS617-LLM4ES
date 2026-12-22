"""Numbers, rows and files of the LaTeX tables that the paper includes with \\input."""
import inspect
from pathlib import Path

from pipeline.analysis.stats import REPO

TABLES = REPO / "report" / "4_final_report" / "tables"


def num(x, d=2, sign=False):
    """A number: proper minus sign, no negative zero."""
    s = f"{x:+.{d}f}" if sign else f"{x:.{d}f}"
    if float(s) == 0:
        return f"{0:.{d}f}"
    return s.replace("-", "$-$").replace("+", "$+$")


def row(*cells):
    return " & ".join(cells) + " \\\\"


def tex_text(x):
    """Plain text: special characters escaped, straight quotes turned into typographic ones."""
    for a, b in [("\\", "\\textbackslash{}"), ("&", "\\&"), ("%", "\\%"), ("$", "\\$"), ("#", "\\#"),
                 ("_", "\\_"), ("{", "\\{"), ("}", "\\}"), ("~", "\\textasciitilde{}"),
                 ("^", "\\textasciicircum{}")]:
        x = x.replace(a, b)
    parts = x.split('"')
    return parts[0] + "".join(("``" if i % 2 == 0 else "''") + part for i, part in enumerate(parts[1:]))


def write(name, lines):
    """tables/<name>.tex, with the script that wrote it in the first line."""
    script = Path(inspect.stack()[1].filename).relative_to(REPO).as_posix()
    text = "\n".join([f"% Written by {script}; do not edit.", *lines]) + "\n"
    (TABLES / f"{name}.tex").write_text(text, encoding="utf-8", newline="\n")
