"""pipeline.analysis.fixed_tests: 5% false alarms without an effect, all five tests find a planted one."""
import numpy as np
from made_up import APPS, answers

from pipeline.analysis.fixed_tests import fixed_tests
from pipeline.analysis.main_tests import effect_tables, spread_table
from pipeline.analysis.stats import GEMMA, GULF, MISTRAL, POOR, QWEN


def test_false_alarms_near_five_percent():
    rng = np.random.default_rng(3)
    p = np.concatenate([fixed_tests(answers(rng), answers(rng), 199).p for _ in range(40)])
    assert len(p) == 200 and 0.01 <= (p <= 0.05).mean() <= 0.10 and 0.40 <= p.mean() <= 0.60


def test_a_planted_effect_comes_back_and_a_missing_one_does_not():
    rng = np.random.default_rng(4)
    effect = {QWEN: np.where(POOR, -5.0, np.where(GULF, 2.0, 0.0)),
              **{m: rng.normal(0, 3, (len(APPS), 21)) for m in (GEMMA, MISTRAL)}}
    first, again, none = answers(rng, effect), answers(rng, effect), answers(rng)
    t = fixed_tests(first, again, 499).set_index("test")
    assert list(t.index) == ["A1", "A2", "A3", "A4", "A5"] and t.passes.all()
    assert t.value["A2"] > 4 and t.value["A3"] > 0.5
    assert not fixed_tests(first, none, 499).passes.any()


def test_same_numbers_as_the_tables_of_a_run():
    a = answers(np.random.default_rng(5), {QWEN: np.linspace(-1, 1, 21)})
    t, cell = fixed_tests(a, a, 199).set_index("test"), ["model", "group"]
    assert t.value["A3"] == 1                                              # a run against itself
    assert np.isclose(t.value["A1"], spread_table(a).set_index(cell).spread[QWEN, "borderline"])
    assert np.isclose(t.value["A2"], effect_tables(a)[1].set_index(cell).gulf_minus_poor[QWEN, "borderline"])
