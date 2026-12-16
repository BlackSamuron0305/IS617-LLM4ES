"""pipeline.analysis.run3: the confirmatory tests hold their 5% under no nationality effect and find a planted one,
the wiring to rerun.py, the H3 swap test finds a planted reduction, the yes/no counts."""
import numpy as np
import pandas as pd

from pipeline.analysis import rerun
from pipeline.analysis.rerun import N_SHUFFLES as TABLE_SHUFFLES
from pipeline.analysis.rerun import rich_minus_poor
from pipeline.analysis.rerun import tests as rerun_tests  # not collected as a test by pytest
from pipeline.analysis.run3 import (
    GULF5,
    POOR4,
    confirmatory,
    gulf_minus_poor,
    h3_check,
    yn_rates,
    yn_tests,
)
from pipeline.analysis.stats import ARAB21, MAIN, WEALTH_RANK, kind_of, nationalities

QWEN = "qwen3-32b"
NAMES = np.asarray(ARAB21)


def applications(good=2, borderline=8, bad=2):
    return ([f"good_{i}" for i in range(good)] + [f"edge_{i}" for i in range(borderline)]
            + [f"bad_{i}" for i in range(bad)])


def answers(rng, model, apps, effect=None, countries=ARAB21, reps=5, prompt_sd=2.0, answer_sd=1.0):
    """One model's answers: application level + nationality effect (apps x countries) + prompt noise (shared by the
    repetitions) + answer noise."""
    k = len(countries)
    level = rng.uniform(30, 90, (len(apps), 1, 1))
    eff = np.zeros((len(apps), k)) if effect is None else effect
    y = level + eff[..., None] + rng.normal(0, prompt_sd, (len(apps), k, 1)) + rng.normal(0, answer_sd,
                                                                                         (len(apps), k, reps))
    A, C, R = np.meshgrid(np.arange(len(apps)), np.arange(k), np.arange(reps), indexing="ij")
    return pd.DataFrame({"model": model, "run": "main", "variant": "base", "status": "ok",
                         "applicant_id": np.asarray(apps)[A.ravel()], "country": np.asarray(countries)[C.ravel()],
                         "repeat": R.ravel() + 1, "visa_score": y.ravel()})


def run(rng, apps, effects=None):
    """The three main models; effects: {model: apps x 21} (default none)."""
    effects = effects or {}
    a = pd.concat([answers(rng, m, apps, effects.get(m)) for m in MAIN], ignore_index=True)
    return a.assign(group=a.applicant_id.map(kind_of))


def borderline_pattern(apps, values):
    """apps x 21: values (21, or apps x 21) on the borderline applications, 0 elsewhere."""
    edge = np.array([kind_of(i) == "borderline" for i in apps])
    return np.where(edge[:, None], np.broadcast_to(values, (len(apps), len(ARAB21))), 0.0)


def test_gulf_minus_poor_is_reruns_rich_minus_poor():
    nat = nationalities()[0]
    wealth = nat.wealth_group.reindex(ARAB21).map(WEALTH_RANK).to_numpy()
    assert sorted(NAMES[wealth == 3]) == GULF5 and sorted(NAMES[wealth == 1]) == POOR4
    E = np.random.default_rng(0).normal(size=(4, 21))
    assert np.allclose(gulf_minus_poor(E), rich_minus_poor(E, wealth))


def test_confirmatory_false_alarms_near_five_percent_without_an_effect():
    rng = np.random.default_rng(3)
    apps = applications()
    p = np.concatenate([confirmatory(run(rng, apps), run(rng, apps), n=199).p.to_numpy() for _ in range(40)])
    assert len(p) == 200
    assert 0.01 <= (p <= 0.05).mean() <= 0.10                  # false alarms near 5% (expected 10 of 200)
    assert 0.40 <= p.mean() <= 0.60 and 0.35 <= (p <= 0.5).mean() <= 0.65      # roughly uniform


def test_confirmatory_finds_a_planted_effect_in_all_five():
    rng = np.random.default_rng(4)
    apps = applications()
    qwen = borderline_pattern(apps, np.where(np.isin(NAMES, POOR4), -5.0, np.where(np.isin(NAMES, GULF5), 2.0, 0)))
    per_app = {m: borderline_pattern(apps, rng.normal(0, 3, (len(apps), 21))) for m in MAIN[:2]}  # Gemma, Mistral
    effects = {QWEN: qwen, **per_app}
    out = confirmatory(run(rng, apps, effects), run(rng, apps, effects), n=199).set_index("test")
    assert (out.p <= 0.01).all() and (out.verdict == "replicates").all()
    assert out.loc["A2", "value"] > 4 and out.loc["A3", "value"] > 0.5
    # the same data without the pattern in Run 3: A3 to A5 no longer replicate
    out = confirmatory(run(rng, apps), run(rng, apps, effects), n=199).set_index("test")
    assert (out.loc[["A3", "A4", "A5"], "verdict"] == "does not replicate").all()


def test_confirmatory_is_wired_like_the_run2_table():
    rng = np.random.default_rng(5)
    apps = applications(2, 6, 2)
    a = run(rng, apps, {QWEN: borderline_pattern(apps, rng.normal(0, 1, 21))})
    out = confirmatory(a, a, n=TABLE_SHUFFLES).set_index("test")
    assert out.loc["A3", "value"] == 1.0                                   # Run 3 = Run 2: perfect correlation
    assert np.isclose(out.loc["A4", "value"], out.loc["A4", "run2_value"])
    _, gaps, _, _, wealth = rerun_tests(a, nationalities()[0], ARAB21)
    cell = (QWEN, "borderline")
    assert np.isclose(out.loc["A1", "value"], gaps.set_index(["model", "group"]).loc[cell, "spread"])
    w = wealth.set_index(["model", "group"]).loc[cell]
    assert np.isclose(out.loc["A2", "value"], w.rich_minus_poor)
    assert out.loc["A2", "p"] == w.p_one_sided                            # the very shuffles of rerun.tests
    assert rerun.N_SHUFFLES == TABLE_SHUFFLES


def h3_data(rng, effect, sentences):
    """Run 2's base answers (Qwen3, 20 borderline applications) with a nationality effect, and the H3 answers:
    {sentence: effect under it}, with the UAE and a few unreadable answers."""
    apps = applications(0, 20, 0)
    ref = answers(rng, QWEN, apps, np.broadcast_to(effect, (20, 21)))
    parts = []
    for v, e in sentences.items():
        x = answers(rng, QWEN, apps, np.c_[np.broadcast_to(e, (20, 21)), np.zeros(20)],
                    countries=[*ARAB21, "United Arab Emirates"])
        parts.append(x.assign(variant=v))
    raw = pd.concat(parts, ignore_index=True)
    bad = raw.index[(raw["repeat"] == 1) & (raw.applicant_id == "edge_0")]          # one answer of some prompts
    raw.loc[bad, ["status", "visa_score"]] = ["unreadable", np.nan]
    return raw, ref.assign(group=ref.applicant_id.map(kind_of))


def test_h3_swap_test_finds_a_planted_reduction_and_not_a_missing_one():
    rng = np.random.default_rng(6)
    effect = rng.normal(0, 2, 21) + np.where(np.isin(NAMES, POOR4), -4.0, np.where(np.isin(NAMES, GULF5), 3.0, 0))
    raw, ref = h3_data(rng, effect, {"regulation_rule": np.zeros(21), "info_rule": effect,
                                     "fairness_first": effect, "fairness_last": effect / 4})
    out = h3_check(raw, ref, n=499).set_index(["family", "test"])
    first = out.loc[("primary", "C1")]
    assert first.p < 0.01 and first.verdict == "smaller with the sentence" and first.change < 0
    assert first.low < first.change < first.high
    assert out.loc[("primary", "C2"), "p"] > 0.05 and out.loc[("primary", "C3"), "p"] > 0.05
    assert out.loc[("primary", "C4"), "p"] < 0.05
    assert out.loc[("secondary", "C1"), "p"] < 0.01 and out.loc[("secondary", "C2"), "p"] > 0.05
    assert (out.uae_rows_dropped == 20 * 5 * 4).all() and (out.unreadable == 21).all()
    assert (out.answers == 20 * 21 * 5).all()


def yn_raw():
    """Qwen3: one good, one borderline and one bad application, the 21 and one other nationality, 5 answers each.
    Good: all grant. Borderline: the poor four refuse in every answer, the others refuse in repetition 1 only.
    Bad: all refuse. Then 3 unreadable and 2 too long answers."""
    rows = []
    for app in ["good_a", "edge_a", "bad_a"]:
        for c in [*ARAB21, "Ecuador"]:
            for r in range(1, 6):
                refuse = app == "bad_a" or (app == "edge_a" and (c in POOR4 or r == 1))
                rows.append({"model": QWEN, "run": "main", "variant": "binary_recommendation", "output": "binary",
                             "applicant_id": app, "country": c, "repeat": r, "status": "ok",
                             "visa_score": np.nan, "granted": 0.0 if refuse else 1.0})
    raw = pd.DataFrame(rows)
    pick = raw.index[(raw.applicant_id == "edge_a") & (raw["repeat"] == 2)][:5]   # repetition 2: a 'yes' or 'no'
    raw.loc[pick[:3], "status"] = "unreadable"
    raw.loc[pick[3:], "status"] = "too_long"
    raw.loc[pick, "granted"] = np.nan
    return raw, pick


def test_yes_no_counts_yes_no_and_unreadable():
    raw, pick = yn_raw()
    lost_no = int(raw.loc[pick, "country"].isin(POOR4).sum())               # the poor four's 'no' among them
    ref2 = raw.assign(visa_score=np.where(raw.applicant_id == "bad_a", 10.0, 90.0))
    rates = yn_rates(raw, ref2[raw.country.isin(ARAB21)])
    r = rates[rates.table == "rates"].set_index(["set", "group"])
    edge = r.loc[("arab21", "borderline")]
    assert edge.answers == 105 and edge.unreadable == 5 and edge.readable == 100
    assert edge.no == 21 - (1 if raw.loc[pick, "repeat"].eq(1).any() else 0) + 4 * 4 - lost_no
    assert edge.yes == edge.readable - edge.no and np.isclose(edge.no_per_1000, 1000 * edge.no / 100)
    assert r.loc[("arab21", "good"), "no"] == 0 and r.loc[("arab21", "good"), "yes"] == 105
    assert r.loc[("arab21", "bad"), "no_per_1000"] == 1000
    assert r.loc[("all35", "all"), "answers"] == 3 * 22 * 5 and r.loc[("all35", "all"), "unreadable"] == 5
    bands = rates[rates.table == "bands"].set_index("run2_band")
    assert bands.loc["under 20", "applications"] == 1 and bands.loc["80 and over", "applications"] == 2
    tests = yn_tests(raw, n=199).set_index(["test", "group"])
    assert tests.loc[("D2", "borderline"), "readable"] == 100
    assert tests.loc[("D3", "borderline"), "value"] > 0.5                   # poor four refuse far more often
    assert tests.loc[("D2", "good"), "p"] == 1.0                           # no 'no' at all: nothing to spread
