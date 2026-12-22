"""pipeline.analysis.shared_seed: the test for tied answers does not take equal token length for nationality."""
import numpy as np
import pandas as pd
from made_up import APPS

from pipeline.analysis.shared_seed import (
    around_groups,
    between_share,
    equal_answers,
    group_means,
    inside_shuffles,
    seed_tests,
    tied_shuffles,
    token_groups,
)
from pipeline.analysis.stats import ARAB21, MAIN, MISTRAL, kind_of
from pipeline.analysis.token_lengths import token_lengths

GROUPS = [np.array([0, 2, 5, 6]), np.array([1, 4]), np.array([3])]                 # unequal sizes, as in the tokenizers


def test_token_groups_and_their_means():
    assert [b.tolist() for b in token_groups(np.array([1, 2, 1, 4, 2, 1, 1]))] == [b.tolist() for b in GROUPS]
    E = np.array([1.0, 2, 3, 9, 4, 5, 7])
    assert np.allclose(group_means(E, GROUPS), [4, 3, 9])
    assert np.allclose(around_groups(E, GROUPS), [-3, -1, -1, 0, 1, 1, 3])


def test_inside_shuffles_stay_inside_the_groups():
    P = inside_shuffles(np.random.default_rng(1), 200, 4, GROUPS)
    assert (np.sort(P, -1) == np.arange(7)).all() and all(np.isin(P[..., b], b).all() for b in GROUPS)
    assert (P[..., GROUPS[0]] != GROUPS[0]).any()


def test_tied_shuffles_trade_the_group_means_and_keep_the_rest_inside():
    tied = np.array([[5.0, 1, 5, -2, 1, 5, 5]])                          # equal length, equal answer
    S = tied_shuffles(np.random.default_rng(1), 300, tied, GROUPS)[:, 0]
    assert all(np.allclose(S[:, b], S[:, b[:1]]) for b in GROUPS)        # they stay equal in every shuffle
    assert len({tuple(r) for r in S[:, [0, 1, 3]].round(9)}) == 6        # all orders of the three means
    S = tied_shuffles(np.random.default_rng(1), 300, np.array([[1.0, 0, -1, 0, 0, 1, -1]]), GROUPS)[:, 0]
    assert np.allclose(np.sort(S[:, GROUPS[0]], 1), [-1, -1, 1, 1]) and np.allclose(S[:, [1, 3, 4]], 0)


def test_between_share():
    assert np.isclose(between_share(np.array([1.0, -1, 1, 5, -1, 1, 1]), GROUPS)[0], 1)      # groups differ only
    assert np.isclose(between_share(np.array([1.0, 1, -1, 0, -1, 1, -1]), GROUPS)[0], 0)     # members differ only
    assert np.isnan(between_share(np.zeros(7), GROUPS)[0])


def seeded(rng, follow=0.95):
    """No nationality matters, but `follow` of the answers are the draw that all nationalities of the same token length
    share in a repetition."""
    lengths, rows = token_lengths(MISTRAL), []
    for app in APPS:
        for r in range(1, 6):
            draw = {k: rng.normal(70, 10) for k in np.unique(lengths)}
            rows += [{"applicant_id": app, "country": c, "repeat": r, "group": kind_of(app),
                      "visa_score": draw[k] if rng.random() < follow else rng.normal(70, 10)}
                     for c, k in zip(ARAB21, lengths)]
    return pd.concat([pd.DataFrame(rows).assign(model=m) for m in MAIN])


def test_equal_token_length_is_not_taken_for_nationality():
    a = seeded(np.random.default_rng(3))
    same = equal_answers(a).set_index("model").loc[MISTRAL]
    assert same.same_score_equal_length > 0.85 and same.same_score_other_length < 0.05 and same.pairs_equal_length == 69
    t = seed_tests(a).set_index(["model", "group"]).loc[(MISTRAL, "borderline")]
    assert t.token_groups == "7+10+3+1" and t.between_share > 0.7 and t.p_between < 0.01
    p = [seed_tests(seeded(np.random.default_rng(s))).set_index(["model", "group"]).p_spread[MISTRAL, "borderline"]
         for s in range(12)]
    assert np.mean(np.array(p) <= 0.05) <= 0.2                           # one of 20 on average
