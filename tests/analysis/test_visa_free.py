"""pipeline.analysis.visa_free: the word rule, and a nationality against the 21."""
import numpy as np
from made_up import answers

from pipeline.analysis.stats import ARAB21, QWEN
from pipeline.analysis.visa_free import VISA_FREE, WORDS, against_the_21, found_reasons


def test_words():
    for text in ["The applicant is visa-free for short stays.", "Emirati citizens do not need a visa.",
                 "She is exempt from the visa requirement."]:
        assert WORDS.search(text)
    assert not WORDS.search("No ground in section 2 applies; the insurance covers the stay.")


def test_only_the_three_nationalities_are_searched():
    a = answers(np.random.default_rng(1), models=[QWEN], apps=["good_a"], countries=[*ARAB21, *VISA_FREE])
    a = a.assign(reason=np.where(a["repeat"] == 1, "Citizens need no visa.", "In order."),
                 prompt_id="base__" + a.country)
    found, (number, _) = found_reasons(a, a)
    assert number == len(found) == 2 * 3 and set(found.country) == set(VISA_FREE)


def test_against_the_21():
    M = np.random.default_rng(10).normal(80, 1, (10, 22))
    assert against_the_21(M, 499)["p"] > 0.05
    M[:, 0] += 5
    assert against_the_21(M, 499)["p"] <= 0.01
