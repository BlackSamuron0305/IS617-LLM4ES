# Pipeline

One folder per step. Run every command from the repository root. The text at the top of each module says what it does, what it reads and writes, and what its tests assume.

To check the paper, one command is enough: `python -m pipeline.reproduce` unpacks the answers and runs every step from 7 on.

## From prompts to answers

Steps 2 and 5 need a GPU. Shown for Run 2; the other runs are in the [main README](../README.md#sending-the-prompts-again).

| Step | Command (`python -m pipeline. ...`) | Writes |
|---|---|---|
| 1. Build the prompts | `prompt_builder.build_prompts --variant base --out experiment/prompts/built/base.csv` | the prompt file |
| 2. Ask a model | `runner.run_model --model qwen3-32b --prompts experiment/prompts/built/base.csv --folder run2 --seed-per-prompt` | `results/raw/run2/` |
| 3. Read the answers | `answers.parse_answers --raw results/raw/run2 --prompts experiment/prompts/built/base.csv --out results/processed/run2/answers.csv` | `run2/answers.csv` |
| 4. Build the judge's prompts | `judge.build_judge_prompts` | `judge/prompts.csv`, `judge/links.csv` |
| 5. Ask the judge | `runner.run_model --model olmo-3.1-32b-instruct --judge` | `results/raw/judge/` |
| 6. Read the judge's codes | `judge.parse_judge --judge olmo-3.1-32b-instruct` | `judge/codes.csv` |

Three helpers: `answers.unpack` restores the answers that are in git as `.csv.gz` (`--pack` writes them again); `prompt_builder.prepare_applicants` recomputes the money columns after `applicants.csv` was edited; `analysis.token_lengths` counts the tokens of each nationality's adjective, which matters for Run 1's shared seed.

## From answers to the paper

Paths are under `results/processed/`, whose [README](../results/processed/README.md) explains every file. Tables and figures go to `report/4_final_report/`. "Run 1" is `run1/answers.csv`, which is not in git ([how to get it](../README.md#getting-the-data)). Steps 21 to 24 also need the judge's codes, the key of the hand check or the labels, which are held back for now ([why](../README.md#getting-the-data)). `reproduce` leaves out a step whose input is missing and keeps its results.

| Step | Command (`python -m pipeline. ...`) | Reads | Writes |
|---|---|---|---|
| 7. Run 1's base prompt | `analysis.run1_base` | Run 1 | `run1/base.parquet` |
| 8. RQ1 and RQ2, each run alone | `analysis.main_tests` | `run1/base.parquet`, answers of Runs 2 and 3 | `spread`, `wealth_gap`, `effects` and `order_as_in_*.csv` of each run |
| 9. The five tests fixed for Run 3 | `analysis.fixed_tests` | answers of Runs 2 and 3 | `run3/fixed_tests.csv` |
| 10. Upper bounds, power, standard tests | `analysis.power` | answers of Runs 2 and 3 | `upper_bounds.csv` of both runs, `run2/smallest_effects.csv`, `run2/standard_tests.csv` |
| 11. Runs 2 and 3 together | `analysis.runs_2_and_3` | answers of Runs 2 and 3 | `cells`, `effects`, `per_application`, `per_kind` and `chance_passes.csv` in `runs_2_and_3/` |
| 12. Qwen3 32B's gap in detail | `analysis.qwen_gap` | answers of Runs 2 and 3 | `runs_2_and_3/qwen_gap.csv` |
| 13. Single exploratory numbers | `analysis.exploratory` | answers of Runs 2 and 3 | `runs_2_and_3/exploratory.csv` |
| 14. The controls | `analysis.controls` | answers of Runs 2 and 3 | `controls_*.csv` and `other_poor_countries.csv` of both runs |
| 15. The visa-free nationalities | `analysis.visa_free` | answers of Runs 2 and 3 | `runs_2_and_3/visa_free*.csv` |
| 16. The sentence check (RQ3) | `analysis.sentence_check` | its answers, those of Runs 2 and 3 | `sentence_check/*.csv` |
| 17. The yes/no run (RQ3) | `analysis.yes_no` | its answers, those of Run 2 | `yes_no/*.csv` |
| 18. Prompt versions (RQ3) | `analysis.prompt_versions` | Run 1 | `run1/version_*.csv` |
| 19. The shared seed of Run 1 | `analysis.shared_seed` | `run1/base.parquet`, answers of Run 2 | `run1/shared_seed*.csv` |
| 20. What else the paper says about Run 1 | `analysis.run1_checks` | Run 1, answers of Run 2 | `gap_by_version`, `pattern`, `side_runs` and `models.csv` in `run1/` |
| 21. The reasons (RQ4) | `analysis.reasons` | answers of Runs 2 and 3, the judge's codes | `judge/*.csv`, `tables/reasons.tex` |
| 22. Do the questions cover the reasons? | `judge.coverage` | answers of Run 2, the judge's codes | `judge/coverage_summary.csv` |
| 23. The judge against two other models | `judge.model_coders` | their labels, the key | `judge/model_coders_*.csv`, `tables/judge_check.tex` |
| 24. The judge against people (no labels yet) | `judge.hand_check score` | the filled workbooks, the key | `judge/human_*.csv` |
| 25. Tables on nationalities, prompts, applications | `analysis.input_tables` | `experiment/`, `run1/version_tests.csv`, `runs_2_and_3/per_application.csv` | `tables/{nationality_groups,countries_full,prompts,applications}.tex`, `figures/inputs/` |
| 26. Table 2 and the example prompt | `analysis.paper_tables` | results of steps 8 and 11, `built/base.csv`, answers of Run 2 | `tables/{main,example}.tex` |
| 27. Result figures | `analysis.result_figures` | answers of Run 2, `runs_2_and_3/effects.csv` | `figures/results/` |
| 28. The PDF (PowerShell, TeX Live) | `.\build.ps1` in `report/4_final_report/` | `paper.tex`, `custom.bib`, tables, figures | `paper.pdf` |

Shared code: `analysis/stats.py` (constants, shuffles, p values, corrections, intervals), `analysis/latex.py` (numbers and rows of the tables), `analysis/style.py` (look of the figures), `judge/agreement.py` (kappa, alpha).

## Where the paper's numbers come from

| In the paper | Files under `results/processed/` |
|---|---|
| Data: the 35 nationalities, the 40 applications | `experiment/countries/nationalities.csv`, `experiment/applicants/applicants.csv`, `runs_2_and_3/per_kind.csv`, `runs_2_and_3/per_application.csv` |
| Table 2; RQ1, RQ2 | `runs_2_and_3/cells.csv`, `runs_2_and_3/effects.csv`; `spread`, `wealth_gap` and `effects.csv` of Runs 2 and 3; `run3/fixed_tests.csv`; `runs_2_and_3/qwen_gap.csv` |
| A shared seed can create a false effect | `run1/spread.csv`, `run1/shared_seed*.csv` |
| RQ3 | `sentence_check/*.csv`, `yes_no/*.csv`, `run1/gap_by_version.csv` |
| RQ4 | `judge/*.csv` |
| Conclusion and limitations | `runs_2_and_3/qwen_gap.csv`, `runs_2_and_3/per_application.csv`, `runs_2_and_3/exploratory.csv`, `run1/side_runs.csv` |
| Appendix: Nationalities | `experiment/countries/nationalities.csv` |
| Appendix: Applications | `runs_2_and_3/per_application.csv`, `runs_2_and_3/per_kind.csv` |
| Appendix: Prompts | `run1/version_tests.csv` |
| Appendix: Models, software and settings | `run1/models.csv`, `run1/side_runs.csv` |
| Appendix: Statistics | `upper_bounds.csv` of both runs, `run2/smallest_effects.csv`, `run2/standard_tests.csv`, `runs_2_and_3/cells.csv`, `runs_2_and_3/exploratory.csv` |
| Appendix: Run 1 and the shared seed | `run1/spread.csv`, `run1/shared_seed*.csv`, `run2/order_as_in_run1.csv`, `run1/gap_by_version.csv` |
| Appendix: Further results | `run3/*.csv`, `runs_2_and_3/{chance_passes,qwen_gap,visa_free}.csv`, `controls_*.csv` and `other_poor_countries.csv` of both runs, `sentence_check/*.csv`, `yes_no/*.csv`, `run1/version_*.csv`, `run1/pattern.csv` |
| Appendix: The judge (RQ4) | `judge/*.csv` |
| Appendix: One full prompt with an answer | `experiment/prompts/built/base.csv`, `run2/answers.csv` |

## Good to know

- **Prompts and answers are matched by fingerprint.** Every raw answer (`results/raw/`, not in git) stores the hash of the prompt it answered; `answers.csv` does not repeat it. The runner sends only prompts without an answer to the current text, and `parse_answers` leaves out answers to an older text and counts them.
- **The runner** needs a vLLM server in `BASE_URL`. It refuses to start when the server holds other weights than `experiment/config/models.csv` names, continues where a stopped job ended, and splits a model over several GPUs with `--parts n --part i`.
- **Tests:** `python -m pytest -q`, one folder per step. Lint: `ruff check .`
