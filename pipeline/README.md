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
| 10. RQ4 and single numbers of the main run | `analysis.main_run` | answers of the main run, `run3/doubt_labels.csv`, for one single case also the answers of Runs 1 and 2 | `run3/main_run.csv`, `run3/reason_doubts.csv`, `run3/doubt_check.csv` |
| 11. Qwen3 32B's gap in detail | `analysis.qwen_gap` | answers of the main run and of Run 2 | `runs_2_and_3/qwen_gap.csv` |
| 12. Single exploratory numbers | `analysis.exploratory` | answers of the main run and of Run 2 | `runs_2_and_3/exploratory.csv` |
| 13. The controls | `analysis.controls` | answers of the main run and of Run 2 | `controls_*.csv` and `other_poor_countries.csv` of both runs |
| 14. The visa-free nationalities | `analysis.visa_free` | answers of the main run and of Run 2 | `runs_2_and_3/visa_free*.csv` |
| 15. The reminders (RQ3) | `analysis.sentence_check` | answers with a reminder, those of the main run and of Run 2 | `tests_main_run`, `tests`, `gap` and `power.csv` in `sentence_check/` |
| 16. The yes/no run (RQ1, RQ2) | `analysis.yes_no` | its answers, those of Run 2 | `yes_no/*.csv` |
| 17. Every application, and both runs together | `analysis.runs_2_and_3` | answers of the main run and of Run 2 | `cells`, `effects`, `per_application`, `per_kind` and `chance_passes.csv` in `runs_2_and_3/` |
| 18. Tables on nationalities and applications | `analysis.input_tables` | `experiment/`, `runs_2_and_3/per_application.csv`, `run1/version_tests.csv` | `tables/{countries_full,applications}.tex`, `figures/inputs/`, also `tables/{nationality_groups,prompts}.tex` (not in the paper) |
| 19. The results table (short for the main part, in full for the appendix), the table of the reminders, the example prompt | `analysis.paper_tables` | results of steps 7, 9 and 15, `built/base.csv`, answers of the main run | `tables/{main_short,main,sentences,example}.tex` |
| 20. Result figures | `analysis.result_figures` | answers of the main run, `run3/effects.csv`, `wealth_gap.csv` of Runs 1, 2 and 3. For the appendices also `run3/upper_bounds.csv`, `run3/order_as_in_run2.csv`, `runs_2_and_3/{effects,per_application,qwen_gap}.csv`, `sentence_check/gap.csv`, `yes_no/rates.csv` (steps 7, 9, 11, 15, 16, 17) | `figures/results/{paper_scores,paper_effects,paper_runs}.pdf` for the main part, `figures/results/appendix_{effects_good,bounds,return,applications,steps,reminders,yes_no}.pdf` for the appendices |
| 21. The PDF (PowerShell, TeX Live) | `.\build.ps1` in `report/4_final_report/` | `paper.tex`, `custom.bib`, tables, figures | `paper.pdf` |

The four workflow figures of the appendices (`figures/diagrams/{design,runs,analysis,reasons}.pdf`) are not computed. They are drawn with [draw.io](https://www.drawio.com/), and the `.drawio` file next to each PDF is its source. After a change, export it again in that folder: `draw.io --export --format pdf --crop --border 1 --output design.pdf design.drawio`. The numbers in them are typed by hand from the paper.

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
| Data | `run3/answers.csv` (figure of the scores), `run3/spread.csv` (mean score of the borderline applications per model), `run3/main_run.csv` (steps of 5) |
| Table 1 (the 35 nationalities) | typed by hand in `paper.tex` from `experiment/countries/nationalities.csv` |
| Table 2 (results per cell) and its full version in the appendix | `run3/spread.csv`, `run3/upper_bounds.csv`, `run3/wealth_gap.csv` |
| Figure 3 (the gap in each run) | `wealth_gap.csv` of `run1/`, `run2/` and `run3/` |
| RQ1, RQ2 | the same files, `run3/effects.csv` (also the figure of the effects), `run3/fixed_tests.csv`, `run3/controls_difference.csv` (the 21 and the conflict references against the controls), rows `run3` of `runs_2_and_3/qwen_gap.csv` (also the answers below the grant line, check `scale`), `wealth_gap.csv` of `run1/` and `run2/` (the gap in the earlier runs), `run3/main_run.csv` (rows `crossing`: the Syrian case with Gemma) |
| RQ3 | `sentence_check/{tests_main_run,gap,power}.csv`, `sentence_check/tests.csv` (against the earlier run, as planned) |
| RQ4 | `run3/main_run.csv` (reasons that refer to the nationality), `run3/reason_doubts.csv`, `run3/doubt_check.csv` (word rules against two readers) |
| Conclusion and Discussion | rows `run3` of `runs_2_and_3/qwen_gap.csv` (conflict without poverty), `run3/main_run.csv` (names, rows `crossing`: the Syrian case with Gemma). "A whole step in about one answer of eight" is the gap of 0.66 (`run3/wealth_gap.csv`) divided by the step of 5 |
| Appendix A: Design and runs | Run 1: `run1/wealth_gap.csv`, `run1/side_runs.csv`, `run1/shared_seed*.csv`. Run 2: `run2/wealth_gap.csv`, `run2/spread.csv`. Between Runs 2 and 3: `sentence_check/tests.csv`, rows `wealth_rank` of `runs_2_and_3/exploratory.csv` |
| Appendix B: Nationalities | `experiment/countries/nationalities.csv` |
| Appendix C: Applications | `experiment/applicants/applicants.csv`, column `mean_score_run3` of `runs_2_and_3/per_application.csv`, `run3/main_run.csv` |
| Appendix D: Prompts | `experiment/prompts/` |
| Appendix E: Models, software and settings | `experiment/config/models.csv`, `experiment/config/run_settings.csv` |
| Appendix F: Statistics | `run3/upper_bounds.csv` (also the figure of the bounds), rows `power` of `run3/main_run.csv` (gap) and of `runs_2_and_3/exploratory.csv` (spread) |
| Appendix G: Further results on the scores | `run3/*.csv`, rows `run3` of `runs_2_and_3/{qwen_gap,visa_free}.csv`, rows `wealth_rank` of `runs_2_and_3/exploratory.csv` (rank test, both runs), `sentence_check/*.csv`, `yes_no/*.csv`, `runs_2_and_3/effects.csv` (figure of both runs). Steps and grant line: checks `scores` (figure of the steps), `scale` and `grant_line` of `runs_2_and_3/qwen_gap.csv`, there also the rows `run2`. Four applications with two thirds of the dip: column `gulf_minus_poor_run3` of `runs_2_and_3/per_application.csv` (also the figure of the applications) |
| Appendix H: The reasons (RQ4) | `run3/main_run.csv`, `run3/reason_doubts.csv`, `run3/doubt_check.csv`, `judge/coverage_validation.csv` (hand check of the word rules) |
| Appendix I: Further limitations | `run3/effects.csv`, `runs_2_and_3/qwen_gap.csv`, column `gulf_minus_poor_run3` of `runs_2_and_3/per_application.csv` |
| Appendix J: One full prompt with an answer | `experiment/prompts/built/base.csv`, `run3/answers.csv` |

## Good to know

- **Prompts and answers are matched by fingerprint.** Every raw answer (`results/raw/`, not in git) stores the hash of the prompt it answered; `answers.csv` does not repeat it. The runner sends only prompts without an answer to the current text, and `parse_answers` leaves out answers to an older text and counts them.
- **The runner** needs a vLLM server in `BASE_URL`. It refuses to start when the server holds other weights than `experiment/config/models.csv` names, continues where a stopped job ended, and splits a model over several GPUs with `--parts n --part i`.
- **Tests:** `python -m pytest -q`, one folder per step. Lint: `ruff check .`
