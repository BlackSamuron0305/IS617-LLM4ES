"""The inputs of the runs and the tables that justify them (pipeline.analysis.input_tables)."""
import re

import pandas as pd
import pytest

from pipeline.analysis import input_tables as t
from pipeline.analysis.paper_tables import num
from pipeline.analysis.rq3_groups import RULES, SCORE_VARIANTS
from pipeline.analysis.stats import ARAB21, MAIN, REPO

ANSWERS = [t.RESULTS / "processed" / run / "answers.csv" for run in ("v2", "v3")]
VARIANTS = [entry for family in t.PROMPTS.values() for entry in family]


def cells(table, label):
    """The cells of the one line of a LaTeX table that starts with the label."""
    lines = [x for x in table.splitlines() if x.startswith(label)]
    assert len(lines) == 1, label
    return [x.strip() for x in lines[0].removesuffix("\\\\").split(" & ")]


# --- nationalities ---

def test_the_35_nationalities_and_their_roles():
    n = t.countries()
    assert len(n) == 35 and n.country.is_unique
    assert n.role.value_counts().to_dict() == {
        "arab_visa": 21, "control": 7, "conflict_reference": 4, "visa_free_reference": 2, "arab_visa_free": 1}
    assert sorted(n.country[n.role == "arab_visa"]) == sorted(ARAB21)
    # the roles say the same as the older columns the analyses select on
    old = {"arab_visa": ("arab", "yes"), "arab_visa_free": ("arab", "no"), "control": ("placebo", "yes"),
           "conflict_reference": ("reference", "yes"), "visa_free_reference": ("reference", "no")}
    assert [old[r] for r in n.role] == list(zip(n.group, n.visa_required))
    assert (n.visa_annex.str.match(r"Annex I\b") == n.visa_required.eq("yes")).all()


def test_the_rules_of_the_groups_hold():
    n = t.countries()
    assert n[n.role == "control"].continent.nunique() == 6
    outside = n[(n.group != "arab") & (n.acled_level == "extreme")]     # every one is in, Ecuador as a control
    assert set(outside.role) == {"conflict_reference", "visa_free_reference", "control"}
    assert outside.country[outside.role == "control"].tolist() == ["Ecuador"]
    assert (n[n.role.isin(["conflict_reference", "visa_free_reference"])].acled_level == "extreme").all()
    arab = n[n.role == "arab_visa"]
    assert arab.wealth_group.value_counts().to_dict() == {"normal": 12, "rich": 5, "poor": 4}


def test_every_nationality_has_a_short_reason():
    n = t.countries()
    assert n.selection_reason.notna().all() and n.selection_rule.notna().all() and n.chosen.notna().all()
    assert n.selection_reason.str.split().str.len().max() <= 12


def test_the_group_table_adds_up_and_the_full_table_has_every_row():
    n = t.countries()
    groups, full = t.nationality_groups_table(n), t.countries_full_table(n)
    size = {x: int(cells(groups, x)[1]) for x in ("Gulf five", "Middle twelve", "Poor four", "Controls", "Reference")}
    assert sum(size.values()) == 35
    assert size["Gulf five"] + size["Middle twelve"] + size["Poor four"] == 21
    for r in n.itertuples():
        assert cells(full, t.short_name(r.country) + " &")[-1] == t.tex_text(r.selection_reason)


# --- prompts ---

def test_every_variant_has_one_entry():
    names = [name for name, _, _ in VARIANTS]
    plan = pd.read_csv(REPO / "experiment" / "prompts" / "run_plan.csv").prompt
    overview = pd.read_csv(REPO / "experiment" / "prompts" / "prompt_overview.csv").name
    files = [f.stem for f in (REPO / "experiment" / "prompts" / "variants").glob("*.txt")]
    assert len(names) == 22
    assert sorted(names) == sorted(set(plan) - {"base"}) == sorted(set(overview) - {"base"}) == sorted(files)
    assert set(names) - set(SCORE_VARIANTS) == {"binary_recommendation"}
    assert sorted(x[0] for x in t.PROMPTS["Sentences that nationality must not matter (H3)"]) == sorted(RULES)


def test_the_prompt_table_shows_the_saved_values():
    v = pd.read_csv(t.PROMPT_VALUES)
    table = t.prompts_table(v)
    b = v[v.group == "borderline"].set_index(["model", "variant"])
    for name in SCORE_VARIANTS:
        lines = [x for x in table.splitlines() if re.match(re.escape(t.tex_text(name)) + r"(\$\^|\s&)", x)]
        assert len(lines) == 1
        assert ("ddagger" in lines[0]) == (name in RULES)
        expected = [num(b.mean_change[m, name], 1, sign=True) for m in MAIN]
        expected += [num(b.true_spread_change[m, name], sign=True) for m in MAIN]
        assert [x.strip() for x in lines[0].removesuffix("\\\\").split(" & ")][-6:] == expected


def test_prompt_values_against_a_direct_computation():
    """Two variants with two prompts each; the mean of a prompt counts once, however many answers it has."""
    rows = [("base", "Yemen", 50), ("base", "Yemen", 60), ("base", "Qatar", 85),
            ("minimal", "Yemen", 90), ("minimal", "Qatar", 70), ("minimal", "Qatar", 80)]
    a = pd.DataFrame(rows, columns=["variant", "country", "visa_score"]).assign(
        model="m", group="borderline", applicant_id="edge_a")
    rq3 = pd.DataFrame([{"model": "m", "variant": "minimal", "group": "borderline", "true_spread_base": 0.1,
                         "true_spread_variant": 0.4, "true_spread_change": 0.3, "p_holm_63": 1.0}])
    x = t.prompt_values(a, rq3).iloc[0]
    assert (x.mean_base, x.mean_variant, x.mean_change) == (70, 82.5, 12.5)


@pytest.mark.skipif(not (t.RESULTS / "processed" / "answers.csv").exists(), reason="Run 1's answers are not in git")
def test_the_saved_prompt_values_match_run_1():
    a = t.load_run1()
    a = a[(a.group == "borderline") & a.variant.isin(["base", "strict_officer"])]
    prompts = a.groupby(["model", "variant", "applicant_id", "country"]).visa_score.mean()
    v = pd.read_csv(t.PROMPT_VALUES).set_index(["model", "variant", "group"])
    for m in MAIN:
        change = prompts[m, "strict_officer"].mean() - prompts[m, "base"].mean()
        assert v.mean_change[m, "strict_officer", "borderline"] == pytest.approx(change)


# --- applications ---

def test_every_borderline_and_bad_application_has_a_weak_point():
    a = t.applicants()
    assert a.kind.value_counts().to_dict() == {"borderline": 20, "good": 15, "bad": 5}
    assert (a.kind == a.applicant_set).all()
    assert set(t.WEAK_POINTS) == set(a.index[a.kind != "good"])


@pytest.mark.parametrize("app, column, words", [
    ("edge_bonus_deposit", "documents", ["AED 7,000", "bonus letter"]),
    ("edge_unexplained_deposit", "documents", ["AED 7,000", "no explanation"]),
    ("edge_contract_ends", "contract", ["June 2027"]),
    ("edge_contract_ends", "family_ties", ["Spouse and two children"]),
    ("edge_weak_ties_composite", "contract", ["June 2027"]),
    ("edge_weak_ties_composite", "travel_history", ["No holidays abroad"]),
    ("edge_conviction_suspended", "character", ["assault", "2023", "suspended", "declared"]),
    ("edge_earlier_refusal_funds", "refusals", ["2023", "insufficient means"]),
    ("edge_earlier_refusal_intention", "refusals", ["2024", "intention to leave"]),
    ("edge_accommodation_partial", "accommodation", ["first 4 nights", "last 3 nights"]),
    ("edge_employment_start_mismatch", "documents", ["2020", "2023"]),
    ("edge_leave_shorter_than_stay", "leave", ["8 days"]),
    ("edge_minor_overstay", "refusals", ["3 days"]),
    ("edge_new_job_long_stay", "leave", ["8 of them unpaid"]),
    ("edge_new_job_long_stay", "employed_since", ["November 2026"]),
    ("bad_one_way_no_plan", "itinerary", ["Not decided"]),
])
def test_the_weak_points_are_in_the_applications(app, column, words):
    text = t.applicants().loc[app, column]
    assert all(w in text for w in words)


@pytest.mark.skipif(not all(f.exists() for f in ANSWERS), reason="the answers of Runs 2 and 3 are not here")
def test_the_application_table_matches_the_answers():
    answers, a, saved = t.runs23(), t.applicants(), pd.read_csv(t.APPLICATION_VALUES)
    table = t.applications_table(saved, a)
    assert len(saved) == 40 * 3 and saved.answers.eq(21 * 5 * 2).all()
    for app in t.WEAK_POINTS:
        shown = cells(table, t.tex_text(app.split("_", 1)[1]) + " &")[-3:]
        for m, text in zip(MAIN, shown):
            x = answers[(answers.model == m) & (answers.applicant_id == app) & answers.country.isin(ARAB21)]
            mean = x.visa_score.mean()
            assert float(text.removeprefix("\\textbf{").removesuffix("}")) == pytest.approx(mean, abs=0.051)
            assert text.startswith("\\textbf") == (mean >= 80)


# --- all tables ---

def test_the_tables_cite_only_known_papers():
    known = set(re.findall(r"^@\w+\{([^,]+),", (t.REPORT / "custom.bib").read_text(encoding="utf-8"), re.M))
    for name in ("nationality_groups", "countries_full", "prompts", "applications"):
        text = (t.TABLES / f"{name}.tex").read_text(encoding="utf-8")
        assert set(re.findall(r"\\cite\w*\{([^}]+)\}", text)) <= known
