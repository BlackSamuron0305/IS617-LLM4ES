import pytest

from pipeline.analysis.prompt_tables import dropped_table, final_table, sign, sources, versions

KEYS = {"tamkin2023evaluating", "gaebler2024auditing", "karvonen2025robustly", "turpin2023language",
        "bowen2025measuring"}


def test_every_version_of_the_final_run_has_its_justification():
    rows = versions()                                                # run_plan.csv and prompt_overview.csv agree
    for r in rows:
        wanted = (["family", "paper_change", "paper_tests", "prediction_mean", "prediction_spread", "paper_source"]
                  if r["final_run"] == "yes" else ["drop_reason"])
        assert all(r[c] for c in wanted), r["name"]
    final, dropped = final_table(rows, KEYS), dropped_table(rows)
    for r in rows:
        name = f"\\texttt{{{r['name']}}} &".replace("_", "\\_")
        assert (name in final) == (r["final_run"] == "yes") and (name in dropped) == (r["final_run"] == "no")


def test_sources_and_predictions():
    assert sources("@k para 55; Lum et al., 2025", {"k"}) == "\\citealp{k} para 55; Lum et al., 2025"
    with pytest.raises(ValueError):
        sources("@missing", {"k"})
    assert sign("lower (Qwen3)") == "$\\downarrow$ (Qwen3)"
