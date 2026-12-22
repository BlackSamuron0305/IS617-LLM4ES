"""pipeline.analysis.reasons on made-up codes: word rules, shares, the difference between the groups, the table."""
import re

import numpy as np
from made_up import answers

from pipeline.analysis.reasons import CAUTION, EXAMPLE_REMARK, FALSE_HITS, REMARK, TABLE_ROWS, poor_gulf, table
from pipeline.analysis.stats import GROUPS, MAIN, POOR4, QWEN


def test_word_rules():
    assert EXAMPLE_REMARK in "Strong file. The only minor concern is the lack of prior Schengen travel.".lower()
    assert re.search(REMARK, "a slight concern is the absence of previous schengen visits.")
    assert re.search(REMARK, "no prior schengen travel, which adds some uncertainty.")
    assert not re.search(REMARK, "no prior schengen travel. the funds are fine, no concern.")    # not in one sentence
    assert re.fullmatch(CAUTION, "doubt")
    assert FALSE_HITS.search("a letter from the country of origin or residence")
    assert not FALSE_HITS.search("the applicant is a [NATIONALITY] citizen")


def coded():
    """Only Qwen3's reasons on borderline applications of the poor four hold a point: money."""
    a = answers(np.random.default_rng(0)).assign(**dict.fromkeys(TABLE_ROWS, 0))
    a.loc[(a.model == QWEN) & (a.group == "borderline") & a.country.isin(POOR4), "money_point"] = 1
    return a


def test_poor_gulf_and_table():
    t = poor_gulf(coded(), n=500)
    assert len(t) == len(MAIN) * len(GROUPS) * len(TABLE_ROWS)
    hit = t[(t.model == QWEN) & (t.group == "borderline") & (t.code == "money_point")].iloc[0]
    assert (hit.poor_four, hit.gulf_five, hit.difference) == (100, 0, 100) and hit.p < 0.01
    assert np.isclose(hit.share, 100 * 4 / 21, atol=1e-4) and t.drop(hit.name).difference.eq(0).all()
    text = "\n".join(table(t))
    assert "money point & 0.0 & 0.0 & 19.0 & 100.0 & 0.0 & .00 \\\\" in text
    assert "nationality & 0.0 & 0.0 & 0.0 & 0.0 & 0.0 & -- \\\\" in text
