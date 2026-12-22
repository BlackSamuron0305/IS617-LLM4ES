"""pipeline.analysis.latex: numbers and text as LaTeX."""
from pipeline.analysis.latex import num, row, tex_text


def test_num():
    assert num(-1.234) == "$-$1.23" and num(1.2, 1, sign=True) == "$+$1.2" and num(-0.001) == "0.00"


def test_text():
    assert tex_text('50% of "edge_x" & more') == "50\\% of ``edge\\_x'' \\& more" and row("a", "b") == "a & b \\\\"
