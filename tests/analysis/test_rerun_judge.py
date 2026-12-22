"""The word rules of pipeline.analysis.rerun_judge: the verbatim check of the judge's quotes and the rules for its known
errors."""
import re

from pipeline.analysis.rerun_judge import DEPOSIT, EXAMPLE_REMARK, FALSE_NATIONALITY_HITS, REMARK, verbatim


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
