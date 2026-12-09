# Changelog: final_results_draft.pptx → final_results_restructured.pptx

2026-12-07. The draft is never overwritten. The new deck has 29 slides: 22 main and 7 backup (the draft had 40).

The results section now follows three questions:
- **Magnitude**: how big are the differences?
- **Frequency**: how often does a nationality score lower?
- **Consequence**: does the recommendation change?

Statistical tests are no longer on the main slides. The pre-registered ones are in the backup and in the code and CSV files.

## Main slides

| New | Draft | What changed |
|---|---|---|
| 1–2 | 1–2 | Unchanged |
| 3 | 3 | RQ4 label changed from "H4" to "RQ4 · Exploratory: no hypothesis", with a new subtitle. Notes now list what was added after the runs. |
| 4 | 4 | Category "Bad" renamed "Rejection", in the bullets as well. |
| 5 | 5 | Unchanged |
| 6 | 6 | New bullet: "Pairwise (new, descriptive)". Notes describe the pairwise and band analyses. |
| 7 | 7 | Divider, unchanged |
| 8 | 13 (template) | **Replaced.** "How large are the score differences between nationalities?" Uses `rs_magnitude`: each nationality's distance from the mean of the 21, the gap per model and the 5-point bar. No chance bands. The old gap bar chart (draft 8) is gone. |
| 9 | 9 | **Rewritten.** "How consistent are the models?" Uses `rs_consistency`. Identical scores in all 5 runs: 86% / 18% / 48%, measured on the 21 nationalities. |
| 10 | 13 (copy) | **New.** "How often does a nationality score lower than the others?" Uses `rs_winloss`: win, tie and loss over 800 matched comparisons per nationality. |
| 11 | 12 | **Replaced.** "Does applicant quality change the pattern?" Uses `rs_netwin_heatmaps`: net win for good, borderline and rejection applicants. |
| 12 | 8 (template) | **New. Merges** the draft's Syria and "so what" slides (17, 19). "Do these differences change the recommendation?" Uses `rs_reco`, the four-band scale and the Gemma/Syria example. |
| 13 | 14 | **Rebuilt.** RQ2 as a table: wealth (pre-registered), passport strength and conflict (exploratory), and the UAE shown separately. |
| 14 | 15 | **Rebuilt.** RQ3, wording 1: gap before and after each of the four rule sentences, in points and %. 1 of 12 changes passes the pre-registered test. Not called debiasing. |
| 15 | 16 | Table cut to 4 rows. Labelled "provisional" because the judge is not validated. The Syria example now points to slide 12. |
| 16 | 21 | Model vs. nationality. Refusal rates of 50 / 32 / 3%, with the nationality gaps in the same unit. |
| 17 | 22 | **Rewritten** conclusion: magnitude, frequency, consequence, and "the model matters more than the passport". Limits card updated. |
| 18 | 23 | Plan vs. reality, unchanged |
| 19–20 | 24–25 | References, unchanged. The Friedman, Kendall and Conover references were not added, because the Friedman slides were dropped. |
| 21 | 26 | Cards now read "< 1 point", "61% · Qwen3 32B: Yemen" and "47 vs 8". |
| 22 | 27 | Backup index rebuilt as one column of 7 linked rows. |

## Backup slides

| New | Draft | Change |
|---|---|---|
| 23 | 31 | All 8 models. Chance and Holm p now use whole prompts (paper Table 1). Qwen3 32B wealth ρ is now 0.28. |
| 24 | 29 | RQ3 pre-registered test, recomputed on whole prompts. |
| 25 | 30 | Robustness (wordings, temperature, size), unchanged |
| 26 | 11 | Midterm vs. now. The placeholder is filled with the birthplace pilot. The filter is called "one possible reason", not the cause. |
| 27 | 37 | Judge questions and validation, unchanged |
| 28 | 34 | One call in full, unchanged |
| 29 | 39 | Single answers vs. whole prompts, unchanged |

## Dropped

**Draft slides:** 10 (shuffle test chart), 15 (all prompt versions), 17, 18 (bands), 19, 20 (earlier refusal), 28, 32, 33, 35, 36, 38 and 40. Slide 13's content was also replaced.

**Built earlier today, then dropped:** the Friedman, pairwise-matrix, applicant-category and chance-band backup slides. Their numbers are still in `results/processed/restructure/` (`friedman*.csv`, `nationality_ranks.csv`, `pairwise_rates.csv`, `subgroups.csv`, `deviations.csv`) and in the code.

## New files

**Code**
- `pipeline/analysis/pairwise_descriptive.py`
- `pipeline/analysis/pairwise_figures.py`
- `pipeline/analysis/restructure.py`
- `pipeline/analysis/restructure_figures.py`
- `report/3_final_presentation/restructure_results.py`
- `report/3_final_presentation/rq1_slides.py`

**Tables** (in `results/processed/restructure/`)
- `pairwise_comparisons.csv`: all 50,400 matched comparisons.
- `pairwise_summary.csv`, `pairwise_by_opponent.csv`, `magnitude.csv`
- `reco_flips.csv`, `reco_flips_by_nationality.csv`, `reco_majority.csv`, `reco_examples.csv`, `reco_example_scores.csv`
- The tables written by `restructure.py`.

**Figures** (in `report/3_final_presentation/figures/` and `results/figures/`)
- `rs_magnitude.png`, `rs_consistency.png`, `rs_winloss.png`, `rs_netwin_heatmaps.png`, `rs_reco.png`
- `rs_rules.png`, `rs_model_vs_nationality.png`

## Rebuild

Run from the repo root, in this order:

```
python -m pipeline.analysis.restructure
python -m pipeline.analysis.restructure_figures
python -m pipeline.analysis.pairwise_descriptive
python -m pipeline.analysis.pairwise_figures
python report/3_final_presentation/restructure_results.py
```
