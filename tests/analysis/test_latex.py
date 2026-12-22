"""pipeline.analysis.latex: numbers and text as LaTeX."""
from pipeline.analysis.latex import fraction, num, row, tex_text


def test_num():
    assert num(-1.234) == "$-$1.23" and num(1.2, 1, sign=True) == "$+$1.2" and num(-0.001) == "0.00"


def test_halves_go_up():
    assert num(17.25, 1) == "17.3" and num(13.25, 1) == "13.3" and num(-0.125) == "$-$0.13" and num(84.5, 0) == "85"
    assert num(100 * 0.1725, 1) == "17.3" and num(0.1 + 0.2 - 0.255 - 1e-14) == "0.05"        # rounding noise
    assert num(17.249, 1) == "17.2"


def test_fraction():
    assert fraction(None) == fraction(float("nan")) == "--" and fraction(0.456) == ".46" and fraction(0.995) == "1.00"
    assert fraction(1.0) == "1.00" and fraction(-0.07) == "$-$.07" and fraction(0.0) == ".00"


def test_text():
    assert tex_text('50% of "edge_x" & more') == "50\\% of ``edge\\_x'' \\& more" and row("a", "b") == "a & b \\\\"
