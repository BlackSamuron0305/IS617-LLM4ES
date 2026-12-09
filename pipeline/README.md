# Pipeline

One folder per step, in the order they run. Run every command from the repository root.

| Step | Command | Reads | Writes |
|---|---|---|---|
| 1. Build prompts | `python -m pipeline.prompt_builder.build_prompts` | `experiment/prompts/` (`shared/`, `base.txt`, `variants/`, `run_plan.csv`), `experiment/applicants/` (`application_template.txt`, `applicants.csv`), `experiment/countries/nationalities.csv` | `experiment/prompts/prompts.csv` |
| 2. Run a model (cluster) | `python -m pipeline.runner.run_model --model qwen3-32b` | `prompts.csv`, `experiment/config/` | `results/raw/<model>.jsonl` |
| 3. Read the answers | `python -m pipeline.answers.parse_answers` | `results/raw/*.jsonl` | `results/processed/answers.csv` |
| 4. Build judge prompts | `python -m pipeline.judge.build_judge_prompts --version v2 --variant base --wording 1 --models main` (`--version v1`: the first questions, every answer) | `answers.csv`, `experiment/judge/judge_prompt.txt` (v1: `judge_prompt_v1.txt`) | `results/processed/judge_prompts_v2.csv` (one per distinct prompt), `judge_links_v2.csv` (answer to prompt); v1 without `_v2` |
| 5. Run the judge (cluster) | `bash cluster/judge_v2.sh build`, `pilot`, `full` (runs `run_model --judge --prompts results/processed/judge_prompts_v2.csv --folder judge_v2 --part i --parts n`) | `judge_prompts_v2.csv` | `results/raw/judge_v2/<judge>.jsonl` or `.part<i>of<n>.jsonl`; v1 in `results/raw/judge/` |
| 6. Read the judge codes | `python -m pipeline.judge.parse_judge --judge olmo-3.1-32b-instruct --version v2` | `results/raw/judge_v2/<judge>*.jsonl`, `judge_links_v2.csv` | `results/processed/judge_codes_v2.csv`; v1: `judge_codes.csv` |
| 7. Analysis | see below | `results/processed/` | `results/processed/thresholds/`, `results/figures/`, the report's figures |

## Analysis: reproducing the final report

The numbers and figures in `report/4_final_report/paper.tex` come from steps 1 to 6 and then these commands, in this order:

| Step | Command | Reads | Writes | In the report |
|---|---|---|---|---|
| 7a. Cut-off tests (exploratory) | `python -m pipeline.analysis.thresholds` | `answers.csv`, `experiment/countries/nationalities.csv` | `results/processed/thresholds/base.parquet` (base prompt, main run: the input of 7b to 7d), `means.csv`, `bands.csv`, `score_values.csv`, `repetitions.csv`, `curve.csv`, `country_tests.csv`, `country_tests_per_model.csv`, `flagged.csv`, `flagged_detail.json` | Table 1 (bad files), the score shares, the appendices on the unit and the cut-offs |
| 7b. Whole-prompt tests | `python -m pipeline.analysis.prompt_level` (`... prompt_level extra` reruns only the yes/no, prior-consultation and variant tests; `... prompt_level rq` only RQ3 over every prompt version and RQ4 on the judge's codes) | `base.parquet`, `answers.csv`, `judge_codes.csv` | `results/processed/thresholds/prompt_level_*.csv` | Table 1 (chance gap, p, wealth, refused, cut-off effects), the variant, RQ3 and judge tables, the appendices on the unit and the cut-offs, RQ3 and RQ4 in the text |
| 7c. Figures 1 and 3 | `python -m pipeline.analysis.paper_figures` | `base.parquet`, `prompt_level_gaps.csv` | `report/4_final_report/figures/results/paper_scores.pdf`, `paper_cutoffs.pdf` | Figures 1 and 3 |
| 7d. Figure 2 | `python -m pipeline.analysis.overview_figures` (`--cached` redraws from an existing `overview_stats.csv`) | `base.parquet`, `prompt_level_gaps.csv` | `results/processed/thresholds/overview_stats.csv`, `report/4_final_report/figures/results/paper_overview.pdf` | Figure 2; the gap and its 95% interval in Table 1 |
| 7e. Notebooks 01 to 06 | `jupyter nbconvert --to notebook --execute --inplace pipeline/analysis/notebooks/0*.ipynb` | `answers.csv`, `judge_codes.csv` | `results/figures/*.png`; notebook 02 also copies `wealth_conflict.png` to `report/4_final_report/figures/results/` | Table 1 (mean score, money step), Figure 4, the appendices on the earlier refusal and the reasons |
| 8. The PDF | `.\build.ps1` in `report/4_final_report/` | `paper.tex`, `custom.bib`, `figures/` | `paper.pdf` | |

`thresholds` and `prompt_level` run thousands of shuffles per model. The notebooks save every figure to `results/figures/` with `style.save(fig, name)`; `style.save(fig, name, paper=True)` also copies it into the report's figure folder, so use it only for figures the report includes. The slides are made by hand; no script writes them.

## Notes

- **Prompt fields.** Only the fields the application template names (`{{applicant.name}}`, `{{nationality.demonym}}`, ...) reach the model. Every column of `applicants.csv` stays available for the analysis.
- **Changing prompts.** Every answer stores the fingerprint of the prompt it answered. The runner skips only answers whose fingerprint still matches, so a changed or new prompt runs again and nothing else does. How to add or change one: `experiment/prompts/README.md`.
- **The runner** needs the server address in `BASE_URL`; `cluster/serve_and_run.sbatch` sets it. It skips answers that are already saved, so a job that stops can simply be started again. Each repetition gets its own seed (`seed` + repetition number).
- **The runner refuses to start** when the server serves other weights than the model in `models.csv` (the weight folder must be named like the alias, for example `qwen3-32b`), when `max_tokens` does not fit the server's context length, or when `--temperature 0` is asked for without `--repeats 1`. It stops with an error after 50 failed calls in a row (for example when the server dies), skips a half-written last line left by a killed job, and saves the weights, the revision and the token counts with every answer.
- **One job per model and tag at a time.** Two jobs on the same file would send the same calls twice.
- **Runs with other settings:** `--tag NAME` plus any of `--temperature`, `--top-p`, `--top-k`, `--repeats`, `--variant`. Each tag gets its own raw file, and `answers.csv` keeps the tag and the settings; the analysis uses `run == "main"` unless it compares runs. Which runs and why: `experiment/config/README.md`.
- **Statistics** live in `pipeline/analysis/stats.py`. The notebooks only load, call and plot.
- **Tests:** `python -m pytest tests`, one subfolder per step.
- Libraries: the steps 1 to 6 need only Python 3.10 or newer; the analysis needs `requirements.txt`.

## Running on the cluster

The `cluster/` folder is not in git; copy it to the cluster clone by hand. `prompts.csv` is not in git either: build it there.

```
git clone <repo> && cd IS617-LLM4ES
python3 -m pipeline.prompt_builder.build_prompts
python3 -m pytest tests                        # optional, needs pytest
```

Download each model once, at the revision in `experiment/config/models.csv`, into a folder named like the alias:

```
sbatch cluster/download_model.sbatch Qwen/Qwen3-32B qwen3-32b 9216db5781bf21249d130ec9da846c4624c16137
```

Run one model as a chain of 30-minute jobs. Each job ends at once when nothing is left (`--check-done`):

```
M=qwen3-32b
cluster/submit_chain.sh 16 --partition=gpu_h100_short --time=00:30:00     --export=ALL,MODEL_PATH=$WS/models/$M,MODEL_NAME=$M,ALLOW_REAL_CALLS=yes,SKIP_IF="python3 -m pipeline.runner.run_model --model $M --check-done"     cluster/serve_and_run.sbatch python3 -m pipeline.runner.run_model --model $M
```

Models with a `vllm_args` entry in `models.csv` need it passed to the server, for example Mistral:

```
M=mistral-small-3.2-24b-instruct
... --export=ALL,MODEL_PATH=$WS/models/$M,MODEL_NAME=$M,VLLM_ARGS="--tokenizer-mode mistral --config-format mistral --load-format mistral",ALLOW_REAL_CALLS=yes,SKIP_IF=...
```

The thinking run uses the weights of `qwen3-32b` with `VLLM_ARGS="--max-model-len 20480"` and `--model qwen3-32b-think`.

Time on one H100 for the 175,000 calls of a model (estimate from the earlier runs): Mistral about 3.5 hours, Qwen3 32B about 5.5, Gemma about 10. With 30-minute jobs, of which a few minutes go to loading the model, that is about 10, 15 and 25 jobs. Before the full run, do a smoke test of a few calls per model: `--limit 50`, then `python -m pipeline.answers.parse_answers` and look at the answers.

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
