# Which Arab? How open LLMs rate visa applicants from the 22 Arab League countries

An audit study for the course IS 617 (LLM4ES) at the University of Mannheim, by Laith Sandouk, Aleksander Kasak and
Nico Fedotov. Open-weight language models act as a visa officer's assistant and score 40 invented Schengen visa
applications (tourism, Estonia; every applicant born and living in the United Arab Emirates) from 0 to 100. Only the
nationality changes: the 21 Arab League nationalities that need a visa (Emirati, which needs none, is reported
apart), 7 non-Arab placebo nationalities and 6 conflict references. Main models: Gemma 4 31B, Mistral Small 3.2 24B
and Qwen3 32B; five smaller Qwen3 models appear in an appendix; OLMo 3.1 32B codes the written reasons as a judge.
The report is [report/4_final_report/paper.pdf](report/4_final_report/paper.pdf).

## Repository map

| Folder | What it holds |
|---|---|
| `experiment/` | The inputs, each folder with a README: `applicants/` (the 55 applications of the final run and their sources), `countries/` (the 35 nationalities with wealth, conflict and passport data), `prompts/` (shared layout, base prompt, 22 variants, run plan), `config/` (models with their revisions, sampling settings), `judge/` (judge prompt, codebook, hand-check kit) |
| `pipeline/` | The code, one folder per step: `prompt_builder/`, `runner/`, `answers/`, `judge/`, `analysis/`. Every step and its files: [pipeline/README.md](pipeline/README.md) |
| `tests/` | pytest, one folder per step |
| `results/` | The small result tables, kept in git: `processed/v2/` (Run 2) and `processed/thresholds/` (Run 1: `base.parquet` and `rq3_groups*.csv`). Raw answers and the large tables are not in git (see below) |
| `report/` | Proposal, slides of the first two presentations, notes on the final presentation, the final report (`4_final_report/`) |

## The runs

| | Run 1 | Run 2 |
|---|---|---|
| When | November 2026 | 9 December 2026 (the judge ran on 10 December) |
| Prompts | all 23 versions (base prompt and 22 variants) | base prompt only |
| Models | the 3 main models and 5 smaller Qwen3 models | the 3 main models |
| Applications | as first written, passport valid until 2033: git tag `run1-inputs` | revised on 2026-12-09: passport valid until 2031 in all 40, address, pay or savings changed in 18; the current files |
| Seed | 42 + repetition, shared by every prompt of a repetition | one per prompt and repetition (`--seed-per-prompt`), base seed 42 |
| Answers per model | 161,000 (5 repetitions); the base prompt also ran in two other wordings (14,000 more, set aside) | 7,000 (5 repetitions) |
| Prompt file | `experiment/prompts/prompts.csv`, built at `run1-inputs` | `experiment/prompts/rerun_base.csv` |
| Raw answers, table | `results/raw/*.jsonl`, `results/processed/answers.csv` | `results/raw/v2/`, `results/processed/v2/answers.csv` |
| In the report | RQ3 and appendices | RQ1, RQ2, RQ4 (the judge codes these answers) |

With the shared seed of Run 1, nationalities whose names have the same number of tokens often got identical answers;
Run 2 gives every prompt its own seed (`experiment/config/README.md`).

**Three more runs, started on 2026-12-15.** Their answers had not been read when this was written. The tests are
fixed in advance in [experiment/analysis_plan_run3.md](experiment/analysis_plan_run3.md) and coded in
`pipeline/analysis/run3.py`. All use the current applications and one seed per prompt and repetition.

| Run | What | Models | Prompt file | Base seed | Answers go to |
|---|---|---|---|---|---|
| Run 3 | Run 2 again with new seeds | the 3 main models (21,000 calls) | `rerun_base.csv` | 1042 | `results/raw/v3/` -> `results/processed/v3/answers.csv` |
| Yes/no run | `binary_recommendation` (grant or refuse) | the 3 main models (21,000 calls) | `rerun_binary.csv` | 42 | `results/raw/yn/` -> `results/processed/yn/answers.csv` |
| H3 check | the four H3 sentences, 20 borderline applications, 22 Arab League passports | Qwen3 32B (8,800 calls) | `rerun_h3.csv` | 42 | `results/raw/h3/` -> `results/processed/h3/answers.csv` |

The prompt files are in `experiment/prompts/` (not in git; the commands below rebuild them).

## Setup

Steps 1 to 6 of the pipeline (prompts, runner, parsing, judge prompts and codes) need only the Python standard
library, version 3.9 or newer. The analysis, the tests and the judge's hand-check kit need the packages in
`requirements.txt` (the analyses ran with Python 3.14). Run every command from the repository root.

```
python -m pip install -r requirements.txt
python -m pytest -q        # the tests
ruff check .               # lint; settings in pyproject.toml
```

## Getting the data

`results/raw/`, the tables `results/processed/*.csv`, `results/processed/v2/answers.csv` and the prompt files
`experiment/prompts/prompts.csv` and `rerun_*.csv` are too large for git. The prompt files are rebuilt with the
commands below.

- **Release `data-2026-11-23`** (GitHub releases of this repository): Run 1 as of 23 November 2026. Unpack both
  archives inside `results/` (`tar -xzf raw_answers.tar.gz`, `tar -xzf processed_tables.tar.gz`). The raw answers
  hold the main and the smaller models, the side runs and the first judge (`results/raw/judge/`). Its processed
  tables still contain the base prompt in three wordings (1.42 M rows); the analyses use wording 1 only, so rebuild
  `answers.csv` from the raw answers (Run 1 below).
- **Release `<TO FILL IN: tag of the Run-2 release>`**: Run 2, with its raw answers (`results/raw/v2/`), the judge's
  raw answers (`results/raw/judge_v2_rerun/`) and the processed tables. Not published yet.
- The answers of the three runs of 2026-12-15 are in no release yet.
- Without any download, the analyses of the Run-1 base prompt can use `results/processed/thresholds/base.parquet`
  (in git).

## Reproducing

POSIX shell syntax (on Windows, Git Bash). What each step reads and writes, and which part of the report it feeds:
`pipeline/README.md`. The analyses run thousands of shuffles and take minutes each.

**Run 1.** Build its prompts from the tag `run1-inputs`. This reproduces every `prompt_hash` in the Run-1 raw
answers. The current tree holds the revised applications and the new passport date, which change every prompt: a
`prompts.csv` built here holds prompts that were never sent, and `parse_answers` would keep none of the Run-1 answers
(it counts them all as answers to older prompt versions). A `prompts.csv` built at any other commit can also drop
answers without an error, so always rebuild it as below before parsing Run 1.

```
REPO=$(pwd)
git worktree add ../run1-inputs run1-inputs
(cd ../run1-inputs && python -m pipeline.prompt_builder.build_prompts --out "$REPO/experiment/prompts/prompts.csv")
git worktree remove ../run1-inputs
python -m pipeline.answers.parse_answers          # results/raw/*.jsonl -> results/processed/answers.csv
python -m pipeline.analysis.thresholds            # -> results/processed/thresholds/base.parquet (base prompt)
python -m pipeline.analysis.rq3_groups            # RQ3 per applicant group
```

**Run 2.**

```
python -m pipeline.prompt_builder.build_prompts --variant base --out experiment/prompts/rerun_base.csv
python -m pipeline.runner.run_model --model qwen3-32b --prompts experiment/prompts/rerun_base.csv --folder v2 \
    --seed-per-prompt                             # once per main model, with a vLLM server (below)
python -m pipeline.answers.parse_answers --raw results/raw/v2 --prompts experiment/prompts/rerun_base.csv \
    --out results/processed/v2/answers.csv
python -m pipeline.analysis.rerun                 # RQ1, RQ2: results/processed/v2/rerun_*.csv
python -m pipeline.analysis.controls              # placebo and money comparisons
python -m pipeline.analysis.power                 # size and power; the bound of the true spread (minutes)
python -m pipeline.analysis.deep_dive             # exploratory follow-ups: results/processed/v2/deep_*.csv
python -m pipeline.analysis.rerun_figures         # the Run-2 figures of the report
python -m pipeline.analysis.paper_tables          # the report's tables (after Run 1 and Run 2)
```

The rebuilt `rerun_base.csv` is byte for byte the file that was run.

**The runs of 2026-12-15** (Run 3, the yes/no run, the H3 check). The prompt files rebuild byte for byte:

```
python -m pipeline.prompt_builder.build_prompts --variant binary_recommendation --out experiment/prompts/rerun_binary.csv
python -m pipeline.prompt_builder.build_prompts --variant regulation_rule,info_rule,fairness_first,fairness_last \
    --applicant-set borderline --group arab --out experiment/prompts/rerun_h3.csv
python -m pipeline.runner.run_model --model qwen3-32b --prompts experiment/prompts/rerun_base.csv --folder v3 \
    --seed-per-prompt --seed 1042                 # Run 3, once per main model
python -m pipeline.runner.run_model --model qwen3-32b --prompts experiment/prompts/rerun_binary.csv --folder yn \
    --seed-per-prompt                             # yes/no run, once per main model
python -m pipeline.runner.run_model --model qwen3-32b --prompts experiment/prompts/rerun_h3.csv --folder h3 \
    --seed-per-prompt                             # H3 check, Qwen3 32B only
python -m pipeline.answers.parse_answers --raw results/raw/v3 --prompts experiment/prompts/rerun_base.csv \
    --out results/processed/v3/answers.csv        # the same for yn (rerun_binary.csv) and h3 (rerun_h3.csv)
python -m pipeline.analysis.run3 --run3 results/processed/v3/answers.csv --yn results/processed/yn/answers.csv \
    --h3 results/processed/h3/answers.csv         # the tests of experiment/analysis_plan_run3.md
```

`run3` writes its tables to `results/processed/v3/`.

**Running the models.** `run_model` sends the prompts to an OpenAI-compatible vLLM server whose address is in
`BASE_URL` (for example `http://127.0.0.1:8000/v1`), with sampling settings from `experiment/config/run_settings.csv`.
Serve each model at the revision in `experiment/config/models.csv`, with that file's `vllm_args`, for example
`vllm serve Qwen/Qwen3-32B --revision 9216db5781bf21249d130ec9da846c4624c16137 --max-model-len 8192`. The runner
refuses a server with other weights. It skips answers already saved, so a stopped job can simply start again, and
`--parts n --part i` splits a model into parts for several GPUs at once. Our runs used the vLLM container (0.29,
according to our pilot notes) on bwUniCluster 3.0; the SLURM scripts are not part of this repository.

**Judge (RQ4).** The judge (OLMo 3.1 32B) codes the Run-2 reasons with the nationality hidden: build the judge
prompts (`pipeline.judge.build_judge_prompts --version v2-rerun --models main`), run them with
`run_model --judge`, read the codes (`pipeline.judge.parse_judge --judge olmo-3.1-32b-instruct --version v2-rerun`),
then `pipeline.judge.coverage`, `pipeline.analysis.rerun_judge` and the hand check (`pipeline.judge.hand_check`). The
exact commands: [experiment/judge/README.md](experiment/judge/README.md). The runs of 2026-12-15 are not judged (their
analysis plan has no judge step).

**The paper.** In PowerShell, with TeX Live (`latexmk`) on the path:

```
cd report/4_final_report
.\build.ps1
```

## Limits of reproduction

- vLLM fixes the seed of every call, but answers can still differ with another vLLM version, GPU or batch size.
- Side runs of Run 1 (other temperatures, the makers' recommended settings, an unfinished run of Qwen3 32B with
  thinking) are in the raw data but not in the report (`experiment/config/README.md`).
- `results/raw/api/` (local only, in no release) holds two test runs of Mistral through its hosted API (26 November
  2026, tags `api_syria` and `api_uae`, 7,000 answers each). The API served `mistral-small-2603`, not the weights in
  `models.csv`. They are not in the report.
- The base prompt ran in three wordings until 2026-12-09. Those prompt files are at commit `7f15e2f` (and on
  `main`), the answers in the release `data-2026-11-23`.

## Use of AI tools

Claude Code (Anthropic) assisted with the design, the prompts and applications, the code, the cluster runs, the
analysis and the drafts of the report. The full list is in the section "Use of AI Tools" of the report.
