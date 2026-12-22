"""pipeline.analysis.reasons on made-up codes: word rules, the tests on the 21 and their corrections, the table."""
import re

import numpy as np
from made_up import answers

from pipeline.analysis.reasons import CAUTION, EXAMPLE_REMARK, FALSE_HITS, REMARK, TESTED, nationality_tests, table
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
    """Only Qwen3's reasons on borderline applications hold a point: money, in every answer for the poor four, and
    documents, in the first answer to a random half of the prompts."""
    rng = np.random.default_rng(0)
    a = answers(rng).assign(**dict.fromkeys([*TESTED, "not_in_order", "mentions_nationality"], 0))
    here = (a.model == QWEN) & (a.group == "borderline")
    a.loc[here & a.country.isin(POOR4), "money_point"] = 1
    a.loc[here & (a["repeat"] == 1) & (rng.random(len(a)) < 0.5), "documents_point"] = 1
    return a


def test_nationality_tests():
    t = nationality_tests(coded(), n=2000)
    assert len(t) == len(MAIN) * len(GROUPS) * (len(TESTED) + 2)
    hit, noise = (t[t.varies & (t.code == code)].iloc[0] for code in ("money_point", "documents_point"))
    # the planted effect: found by both tests, multiplied by 3 (two models without a single point count with p = 1)
    # and by 2 (two tests vary)
    assert (hit.poor_four, hit.gulf_five, hit.gulf_minus_poor) == (100, 0, -100)
    assert np.isclose(hit.all_21, 100 * 4 / 21) and np.isclose(hit.spread, 100 * np.std([1] * 4 + [0] * 17, ddof=1))
    for p in ("p_spread", "p_gulf"):
        assert np.isclose(hit[p], 1 / 2001)
        assert np.isclose(hit[f"{p}_holm_models"], 3 / 2001) and np.isclose(hit[f"{p}_holm_all"], 2 / 2001)
        assert noise[p] > 0.05 and np.isclose(noise[f"{p}_holm_models"], min(1, 3 * noise[p]))
    # a code that never varies: no spread, p = 1, not among all tests
    constant = t[~t.varies]
    assert t.varies.sum() == 2 and constant.spread.eq(0).all() and constant.highest.eq("").all()
    assert constant[["p_spread", "p_gulf"]].eq(1).all().all() and constant.p_spread_holm_all.isna().all()
    assert constant[constant.code.isin(TESTED)].p_gulf_holm_models.eq(1).all()
    # the two rows for the table only are not corrected
    assert t[~t.code.isin(TESTED)].filter(like="holm").isna().all().all()


def test_table():
    text = "\n".join(table(nationality_tests(coded(), n=200)))
    assert "money point & 0.0 & 0.0 & 19.0 & 100.0 & 0.0 & .00 \\\\" in text
    assert "nationality & 0.0 & 0.0 & 0.0 & 0.0 & 0.0 & -- \\\\" in text
