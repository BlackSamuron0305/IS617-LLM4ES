"""experiment/countries/nationalities.csv: the 37 nationalities, their roles and the sets the analyses take from it."""
from pipeline.analysis.controls import country_sets
from pipeline.analysis.country_figures import rules
from pipeline.analysis.paper_tables import countries
from pipeline.analysis.stats import nationalities


def test_the_sets_of_runs_1_to_3_are_unchanged():
    nat, arab21 = nationalities()
    sets = country_sets(nat)
    assert len(arab21) == 21 and "United Arab Emirates" not in arab21
    assert len(sets["placebo7"]) == 7
    assert sets["reference_visa"] == ["Haiti", "Myanmar", "Nigeria", "Pakistan"]  # without Mali and Afghanistan


def test_roles_follow_their_rules():
    n = countries().set_index("country")
    assert len(n) == 37 and n.index.is_unique and n.demonym.is_unique
    role = {r: set(x.index) for r, x in n.groupby("role")}
    assert role["arab_visa_free"] == {"United Arab Emirates"}
    assert role["visa_free_reference"] == {"Brazil", "Mexico"}
    assert role["poor_conflict_reference"] == {"Afghanistan", "Mali"}
    free = n.role.isin(["arab_visa_free", "visa_free_reference"])
    assert ((n.visa_required == "no") == free).all() and (n.visa_free_since.notna() == free).all()
    # the conflict and visa-free references are every non-League country ACLED rates extreme, Ecuador excepted
    extreme = set(n.index[(n.acled_level == "extreme") & (n.group != "arab")])
    assert extreme == role["conflict_reference"] | role["visa_free_reference"] | {"Ecuador"}
    assert set(n.continent[n.role == "control"]) == set(n.continent)
    assert (n.selection_reason.str.len() > 20).all() and n.groupby("role").selection_rule.nunique().eq(1).all()


def test_the_timeline_reads_its_dates_from_the_csv():
    dates = [since.isoformat() for _, since in rules(countries())]
    assert dates == ["2001-04-10", "2015-05-06", "2022-01-12", "2023-09-08", "2024-04-22", "2026-06-25", "2026-10-19"]
