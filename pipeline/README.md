# Pipeline

One folder per step, in the order they run. Run every command from the repository root. Steps 1 to 3 differ between the two runs (see the top-level `README.md`): Run 2 (the base prompt with the revised applications, one seed per prompt) uses the commands below; Run 1 (all 23 prompt versions, the original applications) builds its `prompts.csv` with `build_prompts` and no options at the git tag `run1-inputs`, and then runs steps 2 and 3 without `--prompts`, `--folder`, `--seed-per-prompt`, `--raw` or `--out`. With the current applications, `build_prompts` without options gives prompts that were never sent.

| Step | Command | Reads | Writes |
|---|---|---|---|
| 1. Build prompts | `python -m pipeline.prompt_builder.build_prompts --variant base --out experiment/prompts/rerun_base.csv` | `experiment/prompts/` (`shared/`, `base.txt`, `variants/`, `run_plan.csv`), `experiment/applicants/` (`application_template.txt`, `applicants.csv`), `experiment/countries/nationalities.csv` | `experiment/prompts/rerun_base.csv` (Run 1: `prompts.csv`) |
| 2. Run a model (cluster) | `python -m pipeline.runner.run_model --model qwen3-32b --prompts experiment/prompts/rerun_base.csv --folder v2 --seed-per-prompt` | the prompt file, `experiment/config/` | `results/raw/v2/<model>.jsonl` (Run 1: `results/raw/<model>.jsonl`) |
| 2b. Pilot and final run | `python -m pipeline.runner.run_final --build` (PC), then `python -m pipeline.runner.run_final --model qwen3-32b --stage pilot` or `--stage final` (GPU) | `experiment/config/final_run.csv` (blocks, order, answers per prompt) | `experiment/prompts/final_run/`, `results/raw/pilot/<block>/`, `results/raw/final/<block>/` |
| 3. Read the answers | `python -m pipeline.answers.parse_answers --raw results/raw/v2 --prompts experiment/prompts/rerun_base.csv --out results/processed/v2/answers.csv` | the raw answers, the prompt file | `results/processed/v2/answers.csv` (Run 1: `results/processed/answers.csv`) |
| 4. Build judge prompts | `python -m pipeline.judge.build_judge_prompts --version v2-rerun --models main --pick-pilot experiment/judge/pilot_v2_rerun.txt` (the judge version used in the paper, on the Run 2 answers; `--version v1`: the first questions on Run 1, kept for the record) | `results/processed/v2/answers.csv`, `experiment/judge/judge_prompt.txt` | `results/processed/judge_prompts_v2_rerun.csv` (one per distinct prompt), `judge_links_v2_rerun.csv` (answer to prompt), `judge_prompts_v2_rerun_pilot.csv` |
| 5. Run the judge (cluster) | `python -m pipeline.runner.run_model --judge --prompts results/processed/judge_prompts_v2_rerun.csv --folder judge_v2_rerun --parts 16 --part i` (one job per part; the job scripts are in the cluster notes, not in the repo) | `judge_prompts_v2_rerun.csv` | `results/raw/judge_v2_rerun/<judge>.part<i>of16.jsonl` |
| 6. Read the judge codes | `python -m pipeline.judge.parse_judge --judge olmo-3.1-32b-instruct --version v2-rerun` | `results/raw/judge_v2_rerun/*.jsonl`, `judge_links_v2_rerun.csv` | `results/processed/judge_codes_v2_rerun.csv` |
| 7. Analysis | see below | `results/processed/` | `results/processed/thresholds/`, the report's figures |

## Analysis: reproducing the final report

The numbers and figures in `report/4_final_report/paper.tex` come from steps 1 to 6 and then these commands, in this order:

| Step | Command | Reads | Writes | In the report |
|---|---|---|---|---|
| 7a. Run 1's base answers | `python -m pipeline.analysis.thresholds` | `answers.csv` (Run 1), `experiment/countries/nationalities.csv` | `results/processed/thresholds/base.parquet` (main run, base prompt, readable scores, all models and 35 nationalities; in git) | Run 1 next to Run 2 (7f), Run 1's money step (7g) and attributes (7j), the five smaller Qwen3 models |
| 7f. Base-prompt rerun of 2026-12-09 | `python -m pipeline.answers.parse_answers --raw results/raw/v2 --prompts experiment/prompts/rerun_base.csv --out results/processed/v2/answers.csv`, then `python -m pipeline.analysis.rerun` | `results/raw/v2/` (run with `run_model --prompts experiment/prompts/rerun_base.csv --folder v2 --seed-per-prompt`; prompts from `build_prompts --variant base --out experiment/prompts/rerun_base.csv`) | `results/processed/v2/answers.csv`, `rerun_*.csv` | RQ1 and RQ2 per model and applicant group (one seed per prompt): the spread of the 21 nationality effects against whole-prompt shuffles, Holm over the nine model x group cells; its size as the true spread; rich minus poor; the money step; Run 1 against Run 2; its answers are judged as version `v2-rerun` (`build_judge_prompts --version v2-rerun --models main`, judge on the cluster into `results/raw/judge_v2_rerun/`, `parse_judge --version v2-rerun` -> `judge_codes_v2_rerun.csv`; `experiment/judge/README.md`) |
| 7g. Control comparisons (Run 2) | `python -m pipeline.analysis.controls` | `results/processed/v2/answers.csv`, `base.parquet` (money step of Run 1) | `results/processed/v2/controls_block.csv`, `controls_yardstick.csv`, `controls_subsets.csv`, `controls_money.csv` | the 21 against the 7 placebo nationalities as blocks, the placebo spread as a yardstick, the money step on 21 / 28 / 35 nationalities |
| 7h. RQ3 per group (Run 1) | `python -m pipeline.analysis.rq3_groups` | `answers.csv` | `results/processed/thresholds/rq3_groups.csv`, `rq3_groups_placebo.csv`, `rq3_groups_gaps.csv`, `rq3_groups_lockstep.csv` | every prompt version against the base prompt per applicant group: change in the true spread, whole applications swapped, Holm over 63 per group and over the 12 no-nationality sentences; the placebo check of the swaps; the gap table per group |
| 7i. Size and power (Run 2) | `python -m pipeline.analysis.power` (8 to 25 minutes, depending on the machine; `--quick` for a smoke test) | `results/processed/v2/answers.csv` | `results/processed/v2/power_true_spread.csv`, `power_checks.csv`, `power_curves.csv`, `power_mde.csv`, `power_coverage.csv` | the one-sided 95% upper bound of the true spread against the 0.79 bar, the smallest effects the tests would find, the F / Friedman / mixed-model checks |
| 7j. Exploratory follow-ups (Run 2) | `python -m pipeline.analysis.deep_dive` (`--figures` for the PDFs) | `results/processed/v2/answers.csv`, `answers.csv` (Run 1) | `results/processed/v2/deep_*.csv`, `report/4_final_report/figures/results/deep_*.pdf` | Qwen3's poorest four against the Gulf (decisions under 80, the step from 95 to 90, per file), the Arab and non-Arab comparison, Gemma's files |
| 7k. Run 2 figures | `python -m pipeline.analysis.rerun_figures` | `results/processed/v2/answers.csv`, `rerun_gaps.csv`, `rerun_run1_gaps.csv`, `power_true_spread.csv` | `report/4_final_report/figures/results/paper_scores_run2.pdf`, `paper_effects_run2.pdf` | the score shares of Run 2; the true spread with its bound per model and group, Run 1 next to Run 2 |
| 7l. RQ4, the written reasons (Run 2) | `python -m pipeline.analysis.rerun_judge` (after the judge of 7f; the judge's checks: `pipeline.judge.coverage`, `pipeline.judge.hand_check`, `experiment/judge/README.md`) | `results/processed/v2/answers.csv`, `results/processed/judge_codes_v2_rerun.csv`, `experiment/applicants/applicants.csv` | `results/processed/v2/judge_shares.csv`, `judge_nationality_named.csv`, `judge_verdict_vs_score.csv`, `judge_money_per_applicant.csv`, `judge_gaps.csv`, `judge_countries.csv` | what the reasons say per model and group; whether the judge's codes differ between the 21 (whole-prompt shuffles, max-\|z\| for single nationalities, Holm over the three models) |
| 7m. Paper tables | `python -m pipeline.analysis.paper_tables` (after 7a to 7i) | `results/processed/v2/rerun_*.csv`, `power_true_spread.csv`, `power_mde.csv`, `controls_block.csv`, `controls_yardstick.csv`, `results/processed/thresholds/rq3_groups*.csv`, `base.parquet`, `experiment/countries/nationalities.csv` | `report/4_final_report/tables/*.tex` | the paper's tables of nationalities and main results, and the appendix tables (Run 1 against Run 2, RQ3 per group, power, the smaller Qwen3 models); no number is typed by hand |
| 7m'. Prompt tables | `python -m pipeline.analysis.prompt_tables` (needs no results) | `experiment/prompts/run_plan.csv`, `prompt_overview.csv` | `report/4_final_report/tables/prompts_final.tex`, `prompts_dropped.tex` |
| Knowledge check | `python -m pipeline.prompt_builder.build_knowledge_check`, the runner with `--folder knowledge`, `python -m pipeline.answers.parse_knowledge` (`experiment/prompts/knowledge_check/README.md`) | `experiment/prompts/knowledge_check/` | `results/processed/knowledge/` |
| 7n. Run 3, yes/no run, H3 check (2026-12-15) | the commands below | `results/processed/v3/`, `yn/`, `h3/` `answers.csv`, Run 2's `answers.csv` | `results/processed/v3/run3_confirmatory.csv`, `run3_table.csv`, `h3_check.csv`, `yn_rates.csv`, `yn_tests.csv` | the tests fixed in `experiment/analysis_plan_run3.md` before the answers were read: A (does Run 2 replicate), B (the Run 2 table on Run 3), C (does a sentence shrink Qwen3's borderline effect), D (yes/no) |
| 7o. Country figures | `python -m pipeline.analysis.country_figures` | `experiment/countries/nationalities.csv` | `report/4_final_report/figures/countries_design.pdf`, `countries_timeline.pdf` (and `.png`) | why the 37 nationalities of the final run: income against conflict by role; the visa rules that differ against the models' training cut-offs. The matching tables: `python -m pipeline.analysis.paper_tables countries_groups countries_full` |
| 7o. Exploratory checks (Runs 1 and 2, the judge) | `python -m pipeline.analysis.exploratory` (after 7f to 7j and 7l) | `results/processed/v2/answers.csv`, `deep_mechanics.csv`, `power_true_spread.csv`, `base.parquet`, `answers.csv` (Run 1 with its side runs), `results/processed/legacy_3_wordings/answers.csv` (Run 1's two further wordings; not in git, release `data-2026-11-23`; skipped if absent), `judge_codes_v2_rerun.csv`, `judge_links_v2_rerun.csv`, `judge_prompts_v2_rerun.csv`, `judge_codes.csv` | `results/processed/v2/explore_run2.csv`, `explore_runs.csv`, `explore_side_runs.csv`, `explore_judge.csv`, `explore_bound_shapes.csv` | the exploratory numbers no other step computes (the module's docstring names the sentence each backs): Qwen3 without Yemen, Sudan and Syria, the income groups, the near-line files; Run 1 next to Run 2 per application (Gemma), Mistral's token split, the poor four against Gulf nationalities of equal token length per Run 1 version; the side runs and wordings; the worst-shape bound; the judge's call counts, nationality mentions, known errors and money points |
| 7p. The final run | `python -m pipeline.analysis.final` (reads the raw answers itself, no step 3; a block that was not finished in time: `--cut-back <block>`; `--sims 0`: without the upper bounds) | `results/raw/final/<block>/`, `experiment/` (the prompts are built again and compared with the hashes of the answers), Runs 1 to 3 for `runs.csv` | `results/processed/final/` (one file per table; the module's docstring lists them; `answers.csv` is not in git) | the tests T1 to T4 and S1 to S4 and the estimates fixed in `experiment/analysis_plan_final.md` before any answer was read; it stops on answers with another seed, setting or prompt, on pilot answers and on unfinished blocks |
| 8. The PDF | `.\build.ps1` in `report/4_final_report/` | `paper.tex`, `custom.bib`, `figures/` | `paper.pdf` | |

The tests run thousands of shuffles. Run times on one laptop (2026-12-15): `thresholds` 5 s, `rerun` 8 s, `controls` 5 s, `rerun_judge` 4 s, `rq3_groups` 70 s, `deep_dive` 25 s (`--figures` a few seconds), `rerun_figures` 3 s, `power` 8 minutes, `exploratory` 30 s (2026-12-16), `final` 3 minutes on made-up answers of the full design (`--sims 0`: 1 minute). The slides are made by hand; no script writes them.

### 7n. Run 3, the yes/no run and the H3 check

Once the raw answers are fetched from the cluster into `results/raw/v3/`, `results/raw/yn/` and `results/raw/h3/`, read them with the prompt files that were sent (built on this PC with the same applications, so their `prompt_hash` matches; answers to another version are left out and counted):

```
python -m pipeline.answers.parse_answers --raw results/raw/v3 --prompts experiment/prompts/rerun_base.csv --out results/processed/v3/answers.csv
python -m pipeline.answers.parse_answers --raw results/raw/yn --prompts experiment/prompts/rerun_binary.csv --out results/processed/yn/answers.csv
python -m pipeline.answers.parse_answers --raw results/raw/h3 --prompts experiment/prompts/rerun_h3.csv --out results/processed/h3/answers.csv
```

Optional, for the true spread's 95% bound in part B (8 to 25 minutes; without it `run3_table.csv` has no `bound` rows):

```
python -m pipeline.analysis.power --answers results/processed/v3/answers.csv --out results/processed/v3
```

Then the tests of `experiment/analysis_plan_run3.md` (about a minute; each part runs only when its file is given):

```
python -m pipeline.analysis.run3 --run3 results/processed/v3/answers.csv --yn results/processed/yn/answers.csv --h3 results/processed/h3/answers.csv
```

`--run2` (default `results/processed/v2/answers.csv`), `--out` (default `results/processed/v3/`) and `--shuffles` (default 10,000) can be changed. The yes/no answers are read from the `granted` column (`recommendation`: grant 1, refuse 0); the analysis counts a refusal ("no") as 1.

The Run-1 analyses of the earlier drafts (the cut-off tests in `thresholds.py`, `prompt_level.py`, `paper_figures.py`, `overview_figures.py` and notebooks 01 to 06, with the figures `paper_scores.pdf`, `paper_overview.pdf`, `paper_cutoffs.pdf` and `wealth_conflict.png`) were removed on 2026-12-15, as the final report no longer uses them; they are at the tag `run1-inputs`.

## Notes

- **Prompt fields.** Only the fields the application template names (`{{applicant.name}}`, `{{nationality.demonym}}`, ...) reach the model. Every column of `applicants.csv` stays available for the analysis.
- **Changing prompts.** Every answer stores the fingerprint of the prompt it answered. The runner skips only answers whose fingerprint still matches, so a changed or new prompt runs again and nothing else does. How to add or change one: `experiment/prompts/README.md`.
- **The final run on one own GPU** (80 GB; the options are those of `cluster/serve_and_run.sbatch`). One model after the other: start its server, wait until `curl $BASE_URL/models` answers, send, stop the server. Mistral also needs its `vllm_args` from `experiment/config/models.csv`.

  ```
  vllm serve <folder with the weights> --served-model-name qwen3-32b --host 127.0.0.1 --port 8000 \
      --max-model-len 8192 --gpu-memory-utilization 0.90 --max-num-seqs 64
  BASE_URL=http://127.0.0.1:8000/v1 MODEL_NAME=qwen3-32b python -m pipeline.runner.run_final --model qwen3-32b --stage final
  ```
- **The runner** needs the server address in `BASE_URL` (any OpenAI-compatible vLLM server; on the cluster `cluster/serve_and_run.sbatch` sets it) and, if the server's model name is not the `model_id` in `models.csv`, that name in `MODEL_NAME`. It skips answers that are already saved, so a job that stops can simply be started again. Seeds: in Run 1 every prompt of a repetition got `seed` + repetition number; with `--seed-per-prompt` (Run 2) every prompt and repetition gets its own (`seed_for` in `run_model.py`).
- **The runner refuses to start** when the server serves other weights than the model in `models.csv` (the weight folder must be named like the alias, for example `qwen3-32b`), when `max_tokens` does not fit the server's context length, or when `--temperature 0` is asked for without `--repeats 1`. It stops with an error after 50 failed calls in a row (for example when the server dies), skips a half-written last line left by a killed job, and saves the weights, the revision and the token counts with every answer.
- **One job per model and tag at a time.** Two jobs on the same file would send the same calls twice.
- **Runs with other settings:** `--tag NAME` plus any of `--temperature`, `--top-p`, `--top-k`, `--repeats`, `--variant`. Each tag gets its own raw file, and `answers.csv` keeps the tag and the settings; the analysis uses `run == "main"`. The side runs of Run 1 made this way are not in the report: `experiment/config/README.md`.
- **Statistics.** The building blocks are in `pipeline/analysis/stats.py`, one implementation each: the permutation p value, Holm, Spearman, the shuffles of whole prompts, the max-|z| correction and the bootstrap rows, with the shared constants (models, seed, the 21). The Run-2 tests are in `rerun.py`; the other analyses import from both.
- **Tests:** `python -m pytest tests`, one subfolder per step. Lint: `ruff check .` (settings in `pyproject.toml`).
- Libraries: the steps 1 to 6 need only the standard library of Python 3.9 or newer (the cluster's system Python); the analysis needs `requirements.txt`.

## Running on the cluster

The SLURM scripts in `cluster/` (bwUniCluster 3.0) are not in git and not shared outside the team; copy them to the cluster clone by hand. Any other way to start a vLLM server and set `BASE_URL` works the same. The prompt file is not in git either: build the one of the run there (step 1; for Run 1 at the tag `run1-inputs`).

```
git clone <repo> && cd IS617-LLM4ES
python3 -m pipeline.prompt_builder.build_prompts --variant base --out experiment/prompts/rerun_base.csv
python3 -m pytest tests                        # optional, needs pytest
```

The examples below are the Run-1 commands; for Run 2 add `--prompts experiment/prompts/rerun_base.csv --folder v2 --seed-per-prompt` to every `run_model` call, `--check-done` included.

Download each model once, at the revision in `experiment/config/models.csv`, into a folder named like the alias:

```
sbatch cluster/download_model.sbatch Qwen/Qwen3-32B qwen3-32b 9216db5781bf21249d130ec9da846c4624c16137
```

Run one model as a chain of 30-minute jobs. Each job ends at once when nothing is left (`--check-done`):

```
M=qwen3-32b
cluster/submit_chain.sh 16 --partition=gpu_h100_short --time=00:30:00 \
    --export=ALL,MODEL_PATH=$WS/models/$M,MODEL_NAME=$M,ALLOW_REAL_CALLS=yes,SKIP_IF="python3 -m pipeline.runner.run_model --model $M --check-done" \
    cluster/serve_and_run.sbatch python3 -m pipeline.runner.run_model --model $M
```

Models with a `vllm_args` entry in `models.csv` need it passed to the server, for example Mistral:

```
M=mistral-small-3.2-24b-instruct
... --export=ALL,MODEL_PATH=$WS/models/$M,MODEL_NAME=$M,VLLM_ARGS="--tokenizer-mode mistral --config-format mistral --load-format mistral",ALLOW_REAL_CALLS=yes,SKIP_IF=...
```

Time on one H100 for the 175,000 calls of a model in Run 1 (estimate from the earlier runs): Mistral about 3.5 hours, Qwen3 32B about 5.5, Gemma about 10. With 30-minute jobs, of which a few minutes go to loading the model, that is about 10, 15 and 25 jobs. Before the full run, do a smoke test of a few calls per model: `--limit 50`, then `python -m pipeline.answers.parse_answers` and look at the answers.

### Faster: split a model into parts that run at the same time

When the queue is full, a chain waits again before every job. Instead, split a model's prompts into parts (`--part i --parts n`): every prompt with all its repeats belongs to exactly one part, each part writes its own file `results/raw/<model>.part<i>of<n>.jsonl`, and all parts can run at once on different GPUs. Answers already in the main file or in any part file count as done, and `parse_answers` reads all files of a model together. Never run a chain and parts of the same model at the same time.

Size the parts so one part fits into one 30-minute job (Mistral 12, Qwen3 32B 18, Gemma 36), and submit them as a job array, plus a second array as a backup that only starts after the first and skips every finished part:

```
M=qwen3-32b; N=18
RUN="python3 -m pipeline.runner.run_model --model $M --parts $N --part \$SLURM_ARRAY_TASK_ID"
O="--partition=gpu_h100_short --time=00:30:00 --array=1-$N --export=ALL,MODEL_PATH=$WS/models/$M,MODEL_NAME=$M,ALLOW_REAL_CALLS=yes"
A=$(SKIP_IF="$RUN --check-done" sbatch --parsable $O cluster/serve_and_run.sbatch bash -c "$RUN")
SKIP_IF="$RUN --check-done" sbatch --parsable $O --dependency=afterany:$A cluster/serve_and_run.sbatch bash -c "$RUN"
```

`python3 -m pipeline.runner.run_model --model $M --check-done` (without `--part`) still prints the calls left for the whole model.
