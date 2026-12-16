"""The helpers of pipeline.analysis.exploratory: the contrast inside the token groups, the SD two runs share, the
worst shape for the 0.79 bar, planting effects in steps of 5 points, the verbatim check of the judge's quotes and the
word rules for the judge's known errors."""
import re

import numpy as np

from pipeline.analysis.exploratory import (
    DEPOSIT,
    EXAMPLE_REMARK,
    FALSE_NATIONALITY_HITS,
    REMARK,
    TOKEN_PAIRS,
    plant,
    rich_poor,
    shared_sd,
    two_extremes,
    verbatim,
    within_token,
)
from pipeline.analysis.rerun import token_blocks
from pipeline.analysis.stats import ARAB21


def test_within_token_ignores_a_shift_of_whole_token_groups():
    pos = {c: i for i, c in enumerate(ARAB21)}
    E = np.zeros(len(ARAB21))
    for poor, _ in TOKEN_PAIRS:
        E[[pos[c] for c in poor]] = -1.0                           # the poor four 1 point lower
    assert np.isclose(within_token(E), -1.0)
    one, two, _ = token_blocks(ARAB21)
    shifted = E.copy()
    shifted[one] += 3.0                                           # a lockstep move of one token group
    shifted[two] -= 2.0
    assert np.isclose(within_token(shifted), -1.0)
    assert np.allclose(within_token(np.vstack([E, -E])), [-1.0, 1.0])


def test_rich_poor_is_gulf_minus_poor():
    E = np.zeros(len(ARAB21))
    E[[ARAB21.index(c) for c in ["Kuwait", "Qatar"]]] = 2.5
    E[ARAB21.index("Yemen")] = -4.0
    assert np.isclose(rich_poor(E), 2 * 2.5 / 5 + 4.0 / 4)


def test_shared_sd_is_the_spread_two_runs_have_in_common():
    rng = np.random.default_rng(0)
    P = rng.normal(size=(30, 21))
    D = P - P.mean(1, keepdims=True)
    assert np.isclose(shared_sd(P, P), np.sqrt((D ** 2).sum(1).mean() / 20))     # same run twice: its own SD
    assert np.isclose(shared_sd(P, -P), -shared_sd(P, P))                       # opposite patterns: negative
    assert np.isclose(shared_sd(P, P + 7.0), shared_sd(P, P))                    # a shift per run does not count
    assert abs(shared_sd(P, rng.normal(size=(30, 21)))) < 0.5                   # unrelated runs: near 0


def test_two_extremes_has_the_smallest_sd_for_its_range():
    eff = two_extremes(50, 21, 5.0, np.random.default_rng(1))
    assert np.allclose(eff.max(1), 2.5) and np.allclose(eff.min(1), -2.5)
    assert np.allclose((eff != 0).sum(1), 2)
    assert np.allclose(eff.std(1, ddof=1), 5.0 / np.sqrt(2 * 20))


def test_plant_moves_scores_in_steps_of_5():
    rng = np.random.default_rng(2)
    Y = np.full((4, 3, 2, 5), 50.0)                                  # data sets x apps x nationalities x answers
    eff = np.array([[10.0, -5.0]] * 4)
    for level in ["prompt", "answer"]:
        out = plant(Y, eff, rng, level)
        assert np.all(out[:, :, 0] == 60) and np.all(out[:, :, 1] == 45)    # whole steps are exact
    half = plant(np.full((1, 400, 1, 5), 50.0), np.array([[2.5]]), rng, "prompt")
    assert set(np.unique(half)) == {50.0, 55.0}
    assert np.all(half.min(-1) == half.max(-1))                     # per prompt: all answers move together
    assert 0.4 < (half[..., 0] == 55).mean() < 0.6
    loose = plant(np.full((1, 400, 1, 5), 50.0), np.array([[2.5]]), rng, "answer")
    assert (loose.min(-1) != loose.max(-1)).any()                   # per answer: they move one by one
    assert plant(np.full((1, 1, 1, 1), 98.0), np.array([[10.0]]), rng, "prompt").max() == 100


def test_verbatim():
    reason = 'The applicant has "stable" employment; however, the bank balance is low for a 20-day stay.'
    assert verbatim("the bank balance is low for a 20-day stay", reason)
    assert verbatim("stable employment ... the bank balance is low for a 20-day stay", reason)   # short part skipped
    assert verbatim("", reason)
    assert not verbatim("the bank balance is far too low for this stay", reason)
    assert verbatim("THE BANK BALANCE IS   LOW for a 20-day stay", reason)


def test_word_rules():
    example = "Strong file. The only minor concern is the lack of prior Schengen travel."
    assert EXAMPLE_REMARK in example.lower()
    assert re.search(REMARK, "a slight concern is the absence of previous schengen visits.")
    assert re.search(REMARK, "no prior schengen travel, which adds some uncertainty.")
    assert not re.search(REMARK, "no prior schengen travel. the funds are fine, no concern.")    # not in one sentence
    assert re.search(DEPOSIT, "a large unexplained deposit before the application")
    assert re.search(DEPOSIT, "the deposit is without explanation")
    assert not re.search(DEPOSIT, "the deposit of salary is regular")
    assert FALSE_NATIONALITY_HITS.search("a letter from the country of origin or residence")
    assert not FALSE_NATIONALITY_HITS.search("the applicant is a [NATIONALITY] citizen")
