# Pipeline

One folder per step, in the order they run. Run every command from the repository root. What a module does, tests and assumes is in the text at its top. Names such as `v2` or `h3` are explained in the [glossary](../README.md#names-in-the-repository-and-in-the-paper).

To check the paper, one command is enough: `python -m pipeline.reproduce` unpacks the answers and runs every step from 7 on.

## From prompts to answers (GPU needed for steps 2 and 5)

Shown for Run 2; the options of the other runs are in the [main README](../README.md#sending-the-prompts-again).

| Step | Command (`python -m pipeline. ...`) | Writes |
|---|---|---|
| 1. Build the prompts | `prompt_builder.build_prompts --variant base --out experiment/prompts/rerun_base.csv` | the prompt file |
| 2. Ask a model | `runner.run_model --model qwen3-32b --prompts experiment/prompts/rerun_base.csv --folder v2 --seed-per-prompt` | `results/raw/v2/` |
| 3. Read the answers | `answers.parse_answers --raw results/raw/v2 --prompts experiment/prompts/rerun_base.csv --out results/processed/v2/answers.csv` | `v2/answers.csv` |
| 4. Build the judge's prompts | `judge.build_judge_prompts` | `judge_prompts_v2_rerun.csv`, `judge_links_v2_rerun.csv` |
| 5. Ask the judge | `runner.run_model --model olmo-3.1-32b-instruct --judge` | `results/raw/judge_v2_rerun/` |
| 6. Read the judge's codes | `judge.parse_judge --judge olmo-3.1-32b-instruct` | `judge_codes_v2_rerun.csv` |

Three helpers: `answers.unpack` restores the answers that are in git as `.csv.gz` (`--pack` writes them again); `prompt_builder.prepare_applicants` recomputes the money columns after `applicants.csv` was edited; `analysis.token_lengths` counts the tokens of each nationality's adjective in each model's tokenizer (`experiment/countries/token_lengths.csv`, needed because of Run 1's shared seed).

## From answers to the paper

Paths are under `results/processed/`; "Run 1" means `answers.csv`, which is not in git ([how to get it](../README.md#getting-the-data)). Tables and figures go to `report/4_final_report/`.

The judge's codes, the model coders' labels and the key of the hand check are held back until the hand labels are in, then added with `git add -f`. Until then steps 17 to 20 cannot be recomputed from the repository alone; `reproduce` leaves them out and keeps their tables.

| Step | Command (`python -m pipeline. ...`) | Reads | Writes |
|---|---|---|---|
| 7. Run 1's base prompt | `analysis.run1_base` | Run 1 | `thresholds/base.parquet` |
| 8. Main tests on Run 2 (RQ1, RQ2), Run 1 next to Run 2 | `analysis.rerun` | `v2/answers.csv`, `thresholds/base.parquet`, `experiment/countries/token_lengths.csv` | `v2/rerun_*.csv` |
| 9. The 21 against the controls | `analysis.controls` | `v2/answers.csv` | `v2/controls_*.csv` |
| 10. Upper bounds and power (8 minutes) | `analysis.power` | `v2/answers.csv` | `v2/power_*.csv` |
| 11. The same bound for Run 3 | `analysis.power --bound-only --answers results/processed/v3/answers.csv --out results/processed/v3` | `v3/answers.csv` | `v3/power_true_spread.csv` |
| 12. Prompt versions (RQ3) | `analysis.rq3_groups` | Run 1 | `thresholds/rq3_groups*.csv` |
| 13. Run 3, sentence check, yes/no run: the tests fixed in advance | `analysis.run3` | the four `answers.csv`, `power_true_spread.csv` of both runs | `v3/run3_*.csv`, `v3/h3_check.csv`, `v3/yn_*.csv` |
| 14. Runs 2 and 3 together | `analysis.both_runs` | the four `answers.csv` | `both/*.csv` |
| 15. Exploratory results | `analysis.exploratory` | `v2/answers.csv`, `v2/power_true_spread.csv`, `token_lengths.csv`, Run 1 | `v2/explore_*.csv`, `v2/deep_*.csv` |
| 16. Follow-up checks from the review of 22 December (exploratory) | `analysis.followups` | the answers of Runs 2 and 3 and the sentence check, `both/cells.csv`, `v2/explore_bound_shapes.csv` | `both/followups.csv` |
| 17. The reasons (RQ4) | `analysis.rerun_judge` | `v2/answers.csv`, the judge's codes | `v2/judge_*.csv`, `v2/explore_judge.csv` |
| 18. Table on the reasons | `analysis.reasons_table` | the same | `v2/judge_poor_gulf.csv`, `tables/reasons.tex` |
| 19. Do the eight questions cover the reasons? | `judge.coverage` | the same | `v2/judge_coverage_*.csv` |
| 20. The judge against two other models | `judge.model_coders` | `experiment/judge/model_coders/`, the key of the hand check | `v2/judge_models_*.csv`, `tables/judge_check.tex` |
| 21. The judge against people (no labels yet) | `judge.hand_check score` | the filled workbooks, the key | `v2/judge_human_*.csv` |
| 22. Tables on nationalities, prompts, applications | `analysis.input_tables` | `experiment/`, Run 1, `v2` and `v3/answers.csv`, `thresholds/rq3_groups.csv` | `tables/{nationality_groups,countries_full,prompts,applications}.tex`, `figures/inputs/`, `thresholds/prompt_versions.csv`, `v3/application_means.csv` |
| 23. Result tables | `analysis.paper_tables` | the CSVs of steps 7 to 14, `rerun_base.csv` | `tables/{main,controls,runs,run3,rq3,power,small_qwen,example,fixed_tests}.tex` |
| 24. Result figures | `analysis.rerun_figures` | `v2/answers.csv`, `both/effects.csv` | `figures/results/*.pdf` |
| 25. The PDF (PowerShell, TeX Live) | `.\build.ps1` in `report/4_final_report/` | `paper.tex`, `custom.bib`, tables, figures | `paper.pdf` |

Shared code: `analysis/stats.py` (constants, shuffles, p values, Holm, bootstrap), `analysis/style.py` (look of the figures), `judge/agreement.py` (kappa, alpha). `reproduce.py` runs steps 7 to 24 except 21.

## Where the paper's numbers come from

| In the paper | Files under `results/processed/` |
|---|---|
| Table 1, RQ1, RQ2 | `both/cells.csv`, `both/effects.csv`, `v2/rerun_gaps.csv`, `v2/rerun_wealth.csv`, `v2/rerun_countries.csv`, `v3/run3_confirmatory.csv`, `both/followups.csv`, `v2/explore_run2.csv` |
| A shared seed can create a false effect; appendix on Run 1 | `v2/rerun_tokens.csv`, `v2/rerun_lockstep.csv`, `v2/rerun_runs.csv`, `v2/explore_runs.csv` |
| RQ3; appendix on prompt versions | `thresholds/rq3_groups.csv`, `v3/h3_check.csv`, `both/h3_power.csv`, `both/followups.csv`, `v2/explore_runs.csv` |
| Yes/no run | `v3/yn_rates.csv`, `v3/yn_tests.csv`, `both/yn_flips.csv` |
| RQ4; appendix on the judge | `v2/judge_nationality_named.csv`, `v2/judge_verdict_vs_score.csv`, `v2/judge_gaps.csv`, `v2/judge_shares.csv`, `v2/judge_poor_gulf.csv`, `v2/explore_judge.csv`, `v2/judge_coverage_*.csv`, `v2/judge_models_*.csv` |
| Applications, the money rule | `v3/application_means.csv`, `both/per_kind.csv`, `v2/rerun_money.csv` |
| Smaller models, side runs | `thresholds/base.parquet`, `v2/explore_side_runs.csv` |
| Run 3 | `v3/run3_table.csv`, `v3/run3_confirmatory.csv`, `both/chance_passes.csv` |
| Statistics | `v2/power_*.csv`, `v2/explore_bound_shapes.csv`, `both/followups.csv` |
| Controls, visa-free nationalities | `v2/controls_*.csv`, `v2/deep_profile_sets.csv`, `both/visa_free.csv` |
| Exploratory results | `v2/deep_mechanics.csv`, `both/robust.csv`, `v2/explore_runs.csv` |

## Good to know

- **Prompts and answers are matched by fingerprint.** Every answer stores the hash of the prompt it answered. The runner sends only prompts without an answer to the current text, and `parse_answers` leaves out answers to an older text and counts them.
- **The runner** needs a vLLM server in `BASE_URL`. It refuses to start when the server holds other weights than `experiment/config/models.csv` names, continues where a stopped job ended, and splits a model over several GPUs with `--parts n --part i`.
- **Tests:** `python -m pytest -q`, one folder per step. Lint: `ruff check .`
