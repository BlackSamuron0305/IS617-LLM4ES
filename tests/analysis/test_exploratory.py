"""The helpers of pipeline.analysis.exploratory: the split at the 80 line, the poor-minus-Gulf contrast, the same
inside the token groups, the SD two runs share, the worst shape for the 0.79 bar and planting effects in steps of 5
points."""
import numpy as np

from pipeline.analysis.exploratory import (
    compared,
    contrast,
    plant,
    rich_poor,
    shared_sd,
    split_at,
    two_extremes,
    within_token,
)
from pipeline.analysis.rerun import token_blocks
from pipeline.analysis.stats import ARAB21, GEMMA, GULF5, MAIN, POOR4
from pipeline.analysis.token_lengths import matched, token_lengths


def test_split_at_the_line_adds_up_to_the_mean():
    s = np.array([95.0, 85, 75, 60, 80, 100])
    below, above = split_at(s, 80)
    assert np.allclose(below + above, s)
    assert below.max() == 80 and above.min() == 0
    a, b = np.array([95.0, 95, 85, 75]), np.array([95.0, 90, 85, 85])   # a: one more under 80 and one more at 95
    da = split_at(a)[0].mean() - split_at(b)[0].mean()
    db = split_at(a)[1].mean() - split_at(b)[1].mean()
    assert np.isclose(da + db, a.mean() - b.mean()) and np.isclose(da, -1.25) and np.isclose(db, 0.0)


def test_contrast_is_poor_minus_gulf_and_skips_missing_values():
    F = np.array([[1.0, 3.0, 10.0, np.nan], [0.0, 0.0, 4.0, 6.0]])
    assert np.allclose(contrast(F, [0, 1], [2, 3]), [2 - 10, 0 - 5])


def test_within_token_ignores_a_shift_of_whole_token_groups():
    E = np.where(np.isin(ARAB21, POOR4), -1.0, 0.0)                # the poor four 1 point lower
    for model in MAIN:
        pairs = matched(model, POOR4, GULF5)
        assert np.isclose(within_token(E, pairs), -1.0)
        shifted = E.copy()
        for i, block in enumerate(token_blocks(token_lengths(model))):
            shifted[block] += [3.0, -2.0, 7.0, 0.5][i]            # a lockstep move of every token group
        assert np.isclose(within_token(shifted, pairs), -1.0)
        assert np.allclose(within_token(np.vstack([E, -E]), pairs), [-1.0, 1.0])


def test_compared_names_the_nationalities():
    assert compared(matched(GEMMA, POOR4, GULF5)) == "1 token: Somalia, Sudan, Syria, Yemen against Saudi Arabia"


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
