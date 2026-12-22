"""pipeline.analysis.reasons_table on made-up codes: shares, the difference between the groups, and the LaTeX table."""
import numpy as np
import pandas as pd

from pipeline.analysis.reasons_table import ROWS, poor_gulf, table
from pipeline.analysis.stats import CELLS, GULF5, MAIN, POOR4, QWEN, nationalities


def made_up():
    """Four applications per cell, five answers per prompt; only Qwen, borderline, has codes: money, poor four."""
    arab21 = np.array(nationalities()[1])
    rows = [{"model": model, "group": group, "applicant_id": f"{group}_{i}", "country": country, "repetition": rep,
             **{code: 0 for code in ROWS},
             "money_point": int(model == QWEN and group == "borderline" and country in POOR4)}
            for model in MAIN for group in CELLS for i in range(4) for country in arab21 for rep in range(1, 6)]
    return pd.DataFrame(rows), arab21


def test_poor_gulf_and_table():
    t = poor_gulf(*made_up(), n=500)
    assert len(t) == len(MAIN) * len(CELLS) * len(ROWS)
    hit = t[(t.model == QWEN) & (t.group == "borderline") & (t.code == "money_point")].iloc[0]
    assert (hit.poor_four, hit.gulf_five, hit.difference) == (100, 0, 100)
    assert np.isclose(hit.share, 100 * len(POOR4) / 21) and len(GULF5) == 5
    assert hit.p_raw < 0.01
    assert t.drop(hit.name).difference.eq(0).all()
    text = table(t)
    assert text.count("\\\\") == 2 + len(ROWS)
    assert "money point & 0.0 & 0.0 & 19.0 & 100.0 & 0.0 & .00 \\\\" in text
    assert "nationality & 0.0 & 0.0 & 0.0 & 0.0 & 0.0 & -- \\\\" in text
