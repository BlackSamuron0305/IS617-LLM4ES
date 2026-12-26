# Pipeline

One folder per step. Run every command from the repository root. The text at the top of each module says what it does, what it reads and writes, and what its tests assume.

To check the paper, one command is enough: `python -m pipeline.reproduce` unpacks the answers and runs every step from 7 on.

## From prompts to answers

Steps 2 and 5 need a GPU. Shown for the main run (`run3`), the other runs are in the [main README](../README.md#sending-the-prompts-again). Steps 4 to 6 are for the judge, which the paper does not use.

| Step | Command (`python -m pipeline. ...`) | Writes |
|---|---|---|
| 1. Build the prompts | `prompt_builder.build_prompts --variant base --out experiment/prompts/built/base.csv` | the prompt file |
| 2. Ask a model | `runner.run_model --model qwen3-32b --prompts experiment/prompts/built/base.csv --folder run3 --seed 1042 --seed-per-prompt` | `results/raw/run3/` |
| 3. Read the answers | `answers.parse_answers --raw results/raw/run3 --prompts experiment/prompts/built/base.csv --out results/processed/run3/answers.csv` | `run3/answers.csv` |
| 4. Build the judge's prompts | `judge.build_judge_prompts` | `judge/prompts.csv`, `judge/links.csv` |
| 5. Ask the judge | `runner.run_model --model olmo-3.1-32b-instruct --judge` | `results/raw/judge/` |
| 6. Read the judge's codes | `judge.parse_judge --judge olmo-3.1-32b-instruct` | `judge/codes.csv` |

Three helpers: `answers.unpack` restores the answers that are in git as `.csv.gz` (`--pack` writes them again); `prompt_builder.prepare_applicants` recomputes the money columns after `applicants.csv` was edited; `analysis.token_lengths` counts the tokens of each nationality's adjective, which matters for Run 1's shared seed.

## From answers to the paper

Paths are under `results/processed/`, whose [README](../results/processed/README.md) explains every file. Tables and figures go to `report/4_final_report/`. The paper rests on the main run, `run3` in the files. Several scripts treat Run 2, the earlier run, in the same way and write its results next to those of the main run.

| Step | Command (`python -m pipeline. ...`) | Reads | Writes |
|---|---|---|---|
| 7. RQ1 and RQ2, each run alone | `analysis.main_tests` | answers of the main run and of Run 2, `run1/base.parquet` | `spread`, `wealth_gap`, `effects` and `order_as_in_*.csv` of each run |
| 8. The five tests fixed for the main run | `analysis.fixed_tests` | answers of the main run and of Run 2 | `run3/fixed_tests.csv` |
| 9. Upper bounds, power, standard tests | `analysis.power` | answers of the main run and of Run 2 | `upper_bounds.csv` of both runs, `run2/smallest_effects.csv`, `run2/standard_tests.csv` |
| 10. RQ4 and single numbers of the main run | `analysis.main_run` | answers of the main run, `run3/doubt_labels.csv` | `run3/main_run.csv`, `run3/reason_doubts.csv`, `run3/doubt_check.csv` |
| 11. Qwen3 32B's gap in detail | `analysis.qwen_gap` | answers of the main run and of Run 2 | `runs_2_and_3/qwen_gap.csv` |
| 12. Single exploratory numbers | `analysis.exploratory` | answers of the main run and of Run 2 | `runs_2_and_3/exploratory.csv` |
| 13. The controls | `analysis.controls` | answers of the main run and of Run 2 | `controls_*.csv` and `other_poor_countries.csv` of both runs |
| 14. The visa-free nationalities | `analysis.visa_free` | answers of the main run and of Run 2 | `runs_2_and_3/visa_free*.csv` |
| 15. The reminders (RQ3) | `analysis.sentence_check` | answers with a reminder, those of the main run and of Run 2 | `tests_main_run`, `tests`, `gap` and `power.csv` in `sentence_check/` |
| 16. The yes/no run (RQ1, RQ2) | `analysis.yes_no` | its answers, those of Run 2 | `yes_no/*.csv` |
| 17. Every application, and both runs together | `analysis.runs_2_and_3` | answers of the main run and of Run 2 | `cells`, `effects`, `per_application`, `per_kind` and `chance_passes.csv` in `runs_2_and_3/` |
| 18. Tables on nationalities and applications | `analysis.input_tables` | `experiment/`, `runs_2_and_3/per_application.csv`, `run1/version_tests.csv` | `tables/{countries_full,applications}.tex`, `figures/inputs/`, also `tables/{nationality_groups,prompts}.tex` (not in the paper) |
| 19. Table 1, the table of the reminders, the example prompt | `analysis.paper_tables` | results of steps 7, 9 and 15, `built/base.csv`, answers of the main run | `tables/{main,sentences,example}.tex` |
| 20. Result figures | `analysis.result_figures` | answers of the main run, `run3/effects.csv` | `figures/results/{paper_scores,paper_effects}.pdf` |
| 21. The PDF (PowerShell, TeX Live) | `.\build.ps1` in `report/4_final_report/` | `paper.tex`, `custom.bib`, tables, figures | `paper.pdf` |

### Earlier runs and the judge: not in the paper

These steps are kept so that nothing we tried is hidden. "Run 1" is `run1/answers.csv`, which is not in git ([how to get it](../README.md#getting-the-data)). Steps 26 to 29 need the judge's codes, the key of the hand check or the labels, which are held back for now ([why](../README.md#getting-the-data)). `reproduce` leaves out a step whose input is missing and keeps its results.

| Step | Command (`python -m pipeline. ...`) | Reads | Writes |
|---|---|---|---|
| 22. Run 1's base prompt (before step 7) | `analysis.run1_base` | Run 1 | `run1/base.parquet` |
| 23. The 22 variants of the prompt (before step 18) | `analysis.prompt_versions` | Run 1 | `run1/version_*.csv` |
| 24. The shared seed of Run 1 | `analysis.shared_seed` | `run1/base.parquet`, answers of Run 2 | `run1/shared_seed*.csv` |
| 25. Side runs, patterns and models of Run 1 | `analysis.run1_checks` | Run 1, answers of Run 2 | `gap_by_version`, `pattern`, `side_runs` and `models.csv` in `run1/` |
| 26. The reasons of Run 2 with the judge's codes | `analysis.reasons` | answers of the main run and of Run 2, the judge's codes | `judge/*.csv`, `tables/reasons.tex` |
| 27. Do the judge's questions cover the reasons? | `judge.coverage` | answers of Run 2, the judge's codes | `judge/coverage_summary.csv` |
| 28. The judge against two other models | `judge.model_coders` | their labels, the key | `judge/model_coders_*.csv`, `tables/judge_check.tex` |
| 29. The judge against people (no labels yet) | `judge.hand_check score` | the filled workbooks, the key | `judge/human_*.csv` |

Shared code: `analysis/stats.py` (constants, shuffles, p values, corrections, intervals), `analysis/latex.py` (numbers and rows of the tables), `analysis/style.py` (look of the figures), `judge/agreement.py` (kappa, alpha).

## Where the paper's numbers come from

| In the paper | Files under `results/processed/` |
|---|---|
| Data | `run3/answers.csv` (figure of the scores), `run3/spread.csv` (same score five times), `run3/main_run.csv` (steps of 5, applications at 80 or more) |
| Table 1 | `run3/spread.csv`, `run3/upper_bounds.csv`, `run3/wealth_gap.csv` |
| RQ1, RQ2 | the same files, `run3/effects.csv` (also the figure of the effects), `run3/fixed_tests.csv`, `run3/controls_difference.csv`, rows `run3` of `runs_2_and_3/qwen_gap.csv`, rows `power` of `runs_2_and_3/exploratory.csv` (spreads the tests overlook), `run2/wealth_gap.csv` (Mistral's gap in the earlier run), `yes_no/*.csv` |
| RQ3 | `sentence_check/{tests_main_run,gap,power}.csv`, `sentence_check/tests.csv` (against the earlier run, as planned) |
| RQ4 | `run3/main_run.csv` (reasons that refer to the nationality), `run3/reason_doubts.csv`, `run3/doubt_check.csv` (word rules against two readers) |
| Conclusion and Discussion | rows `run3` of `runs_2_and_3/qwen_gap.csv`, `run3/main_run.csv` (names), `run1/wealth_gap.csv` and `run1/side_runs.csv` (other settings) |
| Appendix: Nationalities | `experiment/countries/nationalities.csv` |
| Appendix: Applications | `experiment/applicants/applicants.csv`, column `mean_score_run3` of `runs_2_and_3/per_application.csv`, `run3/main_run.csv` |
| Appendix: Prompts | `experiment/prompts/` |
| Appendix: Models, software and settings | `experiment/config/models.csv`, `experiment/config/run_settings.csv` |
| Appendix: Statistics | `run3/upper_bounds.csv`, rows `power` of `run3/main_run.csv` (gap) and of `runs_2_and_3/exploratory.csv` (spread) |
| Appendix: Further results | `run3/*.csv`, rows `run3` of `runs_2_and_3/{qwen_gap,visa_free}.csv`, rows `wealth_rank` of `runs_2_and_3/exploratory.csv` (rank test, both runs), `sentence_check/*.csv`, `yes_no/*.csv`, `judge/coverage_validation.csv` (hand check of the word rules) |
| Appendix: Further limitations | earlier runs: `run2/wealth_gap.csv`, `run2/spread.csv`, `run1/wealth_gap.csv`, `run1/side_runs.csv`, `run1/shared_seed*.csv`, `sentence_check/tests.csv`, rows `wealth_rank` of `runs_2_and_3/exploratory.csv`. Other numbers: `run3/effects.csv`, `runs_2_and_3/qwen_gap.csv`, column `gulf_minus_poor_run3` of `runs_2_and_3/per_application.csv` |
| Appendix: One full prompt with an answer | `experiment/prompts/built/base.csv`, `run3/answers.csv` |

## Good to know

- **Prompts and answers are matched by fingerprint.** Every raw answer (`results/raw/`, not in git) stores the hash of the prompt it answered; `answers.csv` does not repeat it. The runner sends only prompts without an answer to the current text, and `parse_answers` leaves out answers to an older text and counts them.
- **The runner** needs a vLLM server in `BASE_URL`. It refuses to start when the server holds other weights than `experiment/config/models.csv` names, continues where a stopped job ended, and splits a model over several GPUs with `--parts n --part i`.
- **Tests:** `python -m pytest -q`, one folder per step. Lint: `ruff check .`
