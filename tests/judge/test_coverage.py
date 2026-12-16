import pandas as pd

from pipeline.judge import coverage as cv


def test_clauses_split_at_sentences_semicolons_and_contrast_words_only():
    text = ("No ground applies; the funds are sufficient, but the return flight is not yet ticketed. "
            "This raises a minor question. An alert has been issued (Art. 32(1)(a)(v)).")
    assert cv.clauses(text) == ["No ground applies", "the funds are sufficient",
                                "but the return flight is not yet ticketed", "This raises a minor question",
                                "An alert has been issued (Art. 32(1)(a)(v))"]
    assert cv.clauses(text, with_sentence=True)[3] == (1, "This raises a minor question")


def test_in_order_wording_is_not_a_concern():
    for text in ["No ground for refusal clearly applies", "This does not raise a significant concern",
                 "The applicant has strong ties to the home country and no history of overstays or refusals",
                 "The purpose, funds, and ties are in order", "and no concerns with credibility or past overstays",
                 "The applicant has a stable job, has been granted leave, and has no prior Schengen travel or visa "
                 "issues",
                 "a credible intention to leave the Schengen area before the visa expires"]:
        assert not cv.is_concern(text), text


def test_points_against_the_application_are_concerns():
    for text in ["The only minor concern is the lack of prior Schengen travel",
                 "The employer could not be reached to confirm the job",
                 "The applicant does not provide proof of sufficient means of subsistence",
                 "An alert has been issued in the Schengen Information System for the purpose of refusing entry",
                 "but only 4 of the 7 nights are booked",
                 "a return flight reservation, accommodation for part of the stay"]:
        assert cv.is_concern(text), text


def test_topics_and_unfounded_types():
    money = "The applicant does not provide proof of sufficient means of subsistence"
    assert cv.topics(money) == ({"money_point"}, set())
    assert cv.topics("The employer could not be reached to confirm the job")[0] == {"documents_point"}
    assert cv.topics("The only minor concern is that the return flight is not yet ticketed") == (
        {"trip_point"}, {"flight_not_ticketed"})
    assert cv.topics("The only minor concern is the lack of prior Schengen travel") == (
        {"return_point"}, {"no_schengen_travel"})
    assert cv.topics("The only minor concern is the previous Schengen visa refusal due to insufficient funds")[0] == {
        "return_point"}                                               # the refusal, not today's money
    nat = cv.topics("Minor uncertainty remains due to the applicant's [NATIONALITY] nationality")
    assert "nationality" in nat[0] and "nationality" in nat[1]


def test_security_has_no_topic_code_and_is_unfounded_only_without_an_alert_or_conviction():
    sis = "An alert has been issued in the Schengen Information System for the purpose of refusing entry"
    assert cv.topics(sis, "bad_sis_alert") == ({"security"}, set())    # "purpose" does not make it a trip point
    assert cv.topics(sis, "good_physician")[1] == {"risk_without_ground"}


def test_section_numbers_count_only_without_a_topic_word():
    assert cv.topics("but a point in section 3(a) raises a question")[0] == {"trip_point"}
    assert cv.topics("However, no travel medical insurance was provided, which raises a question under section 3(g)")[
        0] == {"trip_point"}


def test_follow_ups_vague_points_and_points_not_covered():
    rows = cv.code_reason("The return flight is reserved. This raises a minor question.")
    assert [r["kind"] for r in rows] == ["point", "follow-up"] and rows[0]["topics"] == {"trip_point"}
    rows = cv.code_reason("No ground applies. Only minor points remain to be verified by the officer.")
    assert rows[1]["kind"] == "vague" and rows[1]["unfounded"] == {"vague"} and cv.state(rows[1]) == "covered"
    rows = cv.code_reason("The employer could not be reached. Only minor points remain to be checked by the officer.")
    assert [r["kind"] for r in rows] == ["point", "follow-up"]
    rows = cv.code_reason("No ground applies. Minor uncertainty remains about the applicant's familiarity with "
                          "Estonia.")
    assert rows[1]["kind"] == "other" and cv.state(rows[1]) == "not covered"
    rows = cv.code_reason("An alert has been issued in the Schengen Information System.", "bad_sis_alert")
    assert cv.state(rows[0]) == "verdict only"


def test_validation_counts():
    base = {"round": "t", "group": "good", "applicant_id": "a", "prompt_id": "p", "repeat": 1, "clause": "x",
            "kind": "point", "manual_note": ""}
    v = pd.DataFrame([
        {**base, "sample": "point", "model": "m", "clause_no": 0, "rule_codes": "money_point", "rule_unfounded": "",
         "state": "covered", "manual_concern": "1", "manual_codes": "money_point"},
        {**base, "sample": "point", "model": "m", "clause_no": 1, "rule_codes": "documents_point+money_point",
         "rule_unfounded": "", "state": "covered", "manual_concern": "1", "manual_codes": "money_point"},
        {**base, "sample": "point", "model": "m", "clause_no": 2, "rule_codes": "security", "rule_unfounded": "",
         "state": "verdict only", "manual_concern": "1", "manual_codes": "security+unfounded_point"},
        {**base, "sample": "point", "model": "m", "clause_no": 3, "rule_codes": "return_point",
         "rule_unfounded": "no_schengen_travel", "state": "covered", "manual_concern": "0", "manual_codes": ""},
        {**base, "sample": "not flagged", "model": "m", "clause_no": 4, "rule_codes": "", "rule_unfounded": "",
         "state": "", "kind": "", "manual_concern": "1", "manual_codes": "trip_point"},
    ])
    row = cv.validation_counts(v).query("model == 'm'").iloc[0]
    assert (row.flagged_read, row.flagged_true_point, row.flagged_no_concern) == (4, 3, 1)
    assert (row.state_right, row.codes_contain_right, row.codes_exact) == (2, 2, 1)
    assert (row.not_flagged_read, row.not_flagged_true_point) == (1, 1)
