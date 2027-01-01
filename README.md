# Which Arab? How open LLMs score visa applicants from 21 Arab League countries

An audit study for the course IS 617 (LLM4ES) at the University of Mannheim, by Laith Sandouk, Aleksander Kasak and Nico Fedotov. The paper is [report/4_final_report/paper.pdf](report/4_final_report/paper.pdf).

Three open language models (Gemma 4 31B, Mistral Small 3.2 24B, Qwen3 32B) act as an assistant in a visa office and score 40 invented applications for a Schengen visa from 0 to 100. Only the nationality changes: the 21 Arab League nationalities that need a visa, plus 14 others for comparison. We ask whether the score depends on nationality (RQ1), whether richer nationalities score higher (RQ2), whether four short reminders of the law or of equal treatment change that (RQ3), and whether the written reasons show it (RQ4).

**Main result.** Compared with shuffled nationality labels, almost all differences stay within chance. One effect passes one of the five main tests that were fixed before the answers were read: on borderline applications Qwen3 32B scores the four poorest nationalities 0.66 points below the five Gulf ones (95% interval 0.26 to 1.09, corrected p = .005). Sudan, Syria and Yemen carry this dip. It is not a ranking by wealth, because the Gulf five are level with the twelve nationalities in between. Mistral shows a gap of 0.68 points on good applications, but only in a secondary test, and an earlier run does not show it. Gemma shows no significant difference. None of the four reminders removed the dip, although the tests could have missed a reduction. Only 7 of 21,000 reasons refer to the nationality, and the reasons do not raise more doubts about the four poorest.

All of this comes from the main run of 15 December 2026. Earlier runs and the judge are kept here too, in [a section of their own](#earlier-runs-and-the-judge-not-in-the-paper).

## Where things are

| Folder | What it holds |
|---|---|
| `experiment/` | What was sent and why: `applicants/` (40 applications, sources), `countries/` (35 nationalities), `prompts/` (base prompt, 22 variants), `config/` (models, settings), `analysis_plan_run3.md` (the tests fixed before the main run was read), `judge/` (judge prompt, codebook, hand check) |
| `pipeline/` | The code, one folder per step. [pipeline/README.md](pipeline/README.md) lists every step and where each number of the paper comes from |
| `results/processed/` | The answers (`.csv.gz`) and every result, one folder per run ([README](results/processed/README.md)) |
| `report/` | Proposal, slides, and the paper in `4_final_report/` |
| `tests/` | Tests, one folder per step |

## The runs in the paper

| Run | What was asked | Models | Answers | Base seed | Answers in `results/processed/` | In the paper |
|---|---|---|---|---|---|---|
| **Main run** (in the files: Run 3), 15 December 2026 | the base prompt, 40 applications with 35 nationalities | the 3 main models | 7,000 per model | 1042 | `run3/answers.csv` | RQ1, RQ2, RQ4 |
| Sentence check, 15 December | the 20 borderline applications with each of the four reminders added to the prompt, 22 nationalities | Qwen3 32B | 8,800 | 42 | `sentence_check/answers.csv` | RQ3 |
| Yes/no run, 15 December | grant or refuse instead of a score | the 3 main models | 7,000 per model | 42 | `yes_no/answers.csv` | RQ1, RQ2 |

Every prompt was answered five times, and every answer has its own seed.

## Earlier runs and the judge: not in the paper

The paper reports the main run. Of the earlier runs it shows the gap between Gulf five and poor four (Figure 3), names the models of Run 1 and adds a short passage in its limitations. The five smaller Qwen3 models are not reported, because they were not run again after Run 1. It does not use the judge. Their code, data and results stay in this repository, so that anyone can see what was tried before.

| Run | What was asked | Models | Answers | Base seed | Answers in `results/processed/` |
|---|---|---|---|---|---|
| Run 1, November 2026 | the base prompt and 22 variants, first version of the applications | the 3 main models, 5 smaller Qwen3 | 161,000 per model | 42, shared by all prompts of a repetition | `run1/answers.csv` (not in git) |
| Run 2, 9 December | the same prompts as the main run | the 3 main models | 7,000 per model | 42, own seed per prompt | `run2/answers.csv` |
| Judge, 10 December | eight questions about each reason of Run 2 | OLMo 3.1 32B | 20,999 reasons coded | temperature 0 | `judge/codes.csv` (held back, see below) |

- **Run 1** shared its seed between nationalities, which made some of them answer alike and produced a false effect (`run1/shared_seed*.csv`). It is also the only run with all 22 variants of the prompt.
- **Run 2** suggested the five tests that were then fixed for the main run. Qwen3 32B's gap on borderline applications was 1.04 points there (main run: 0.66), Mistral's gap on good applications 0.13 (main run: 0.68). `runs_2_and_3/cells.csv` shows both runs side by side.
- **The judge** has not been checked by people yet. The paper reads the reasons with fixed word rules instead (`pipeline/judge/coverage.py`).
- The pipeline still writes tables that the paper does not use: `prompts.tex`, `reasons.tex`, `judge_check.tex` and `nationality_groups.tex` in `report/4_final_report/tables/`.

## Words that differ from the paper

The files that were sent to the models or stored with their answers keep their wording:

| In the data | In the paper |
|---|---|
| applicant, `applicant_id` | application |
| ids that start with `edge_` | borderline applications |
| `rich`, `normal`, `poor` in `nationalities.csv` | Gulf five, middle twelve, poor four |
| Run 3, `run3` | the main run |
| Run 2, `run2` | the earlier run |
| Run 1, `run1` | the first run |
| sentence, `sentence_check` | reminder |

The plan for the main run (`experiment/analysis_plan_run3.md`) is kept word for word and uses the names of that day. Its folders `v3`, `yn` and `h3` are now `run3`, `yes_no` and `sentence_check`; `rerun_base`, `rerun_binary` and `rerun_h3.csv` are `base`, `yes_no` and `sentence_check.csv` in `experiment/prompts/built/`; the "H3 check" is the sentence check. In `pipeline/analysis/`, `rerun.py` became `main_tests.py`, `rq3_groups.py` became `prompt_versions.py`, and `run3.py` became `fixed_tests.py`, `sentence_check.py` and `yes_no.py`.

## Reproducing the paper

Needs Python and the packages in `requirements.txt` (we used Python 3.14), but no GPU. Run everything from the repository root.

```
python -m pip install -r requirements.txt
python -m pipeline.reproduce        # 3 to 10 minutes; --quick only tries the simulations out (1 to 2 minutes)
git diff --stat -- '*.csv' '*.tex'  # empty if everything came out the same
```

This unpacks the answers, recomputes the tables and figures and names the steps it had to leave out ([why](#getting-the-data)). Two harmless differences can remain: the figure PDFs differ in their bytes but look the same, and on another processor `run1/pattern.csv` can differ in the 16th decimal. `python -m pytest -q` runs the tests. The PDF: `.\build.ps1` in `report/4_final_report/` (PowerShell, TeX Live).

### Getting the data

The answers of Run 2, Run 3, the yes/no run and the sentence check are in this repository; `python -m pipeline.answers.unpack` restores them. Two things are not, and `reproduce` leaves out the steps that need them; their results stay as they are.

**The judge's codes** and the labels of the two model coders are held back until the three annotators have handed in their own labels, so that nobody sees them before. Then they are added with `git add -f`, together with `judge/nationality_named.csv`, which shows the judge's codes for single reasons. Until then, steps 26 to 29 of [pipeline/README.md](pipeline/README.md) cannot be recomputed from this repository alone. Nothing in the paper depends on them.

**Run 1** is too large. The paper needs only what is already here. To include the run, download `processed_tables.tar.gz` (85 MB) from the release [`data-2026-11-23`](https://github.com/BlackSamuron0305/IS617-LLM4ES/releases/tag/data-2026-11-23), then (on Windows in Git Bash):

```
mkdir -p results/processed/run1/three_wordings
tar -xzf processed_tables.tar.gz -C results/processed/run1/three_wordings --strip-components=1 processed/answers.csv
python -m pipeline.reproduce
```

The released table holds the base prompt in three wordings. Our analysis uses the first, and the command takes it out by itself.

### Sending the prompts again

This needs a GPU and a vLLM server with the model at the revision in `experiment/config/models.csv` and that file's `vllm_args`, for example `vllm serve Qwen/Qwen3-32B --revision 9216db5781bf21249d130ec9da846c4624c16137 --max-model-len 8192`. Its address goes into `BASE_URL`. We used vLLM 0.29 (according to our notes) on bwUniCluster 3.0; the job scripts are not part of this repository.

```
BUILT=experiment/prompts/built
python -m pipeline.prompt_builder.build_prompts --variant base --out $BUILT/base.csv
python -m pipeline.prompt_builder.build_prompts --variant binary_recommendation --out $BUILT/yes_no.csv
python -m pipeline.prompt_builder.build_prompts --variant regulation_rule,info_rule,fairness_first,fairness_last \
    --applicant-set borderline --group arab --out $BUILT/sentence_check.csv

RUN="python -m pipeline.runner.run_model --seed-per-prompt --model qwen3-32b"
$RUN --prompts $BUILT/base.csv --folder run3 --seed 1042              # main run (Run 3)
$RUN --prompts $BUILT/yes_no.csv --folder yes_no                      # yes/no run
$RUN --prompts $BUILT/sentence_check.csv --folder sentence_check      # sentence check
$RUN --prompts $BUILT/base.csv --folder run2                          # Run 2, not in the paper

python -m pipeline.answers.parse_answers --raw results/raw/run3 --prompts $BUILT/base.csv \
    --out results/processed/run3/answers.csv                          # the same for the other three
```

The judge: [experiment/judge/README.md](experiment/judge/README.md). Run 1 used an earlier version of the applications. Its prompts are built at the tag `run1-inputs` (`python -m pipeline.prompt_builder.build_prompts` without options), not in the current state, and are sent without `--seed-per-prompt`.

## Limits

- The word rules behind RQ4 were written and checked by one person, on reasons of Run 2 (`judge/coverage_validation.csv`).
- Nobody has checked the judge by hand yet, which is one reason why the paper does not use it. It has been compared only with two other language models. The kit for the three annotators is ready in `experiment/judge/annotation/`. Its key, the judge's codes and the model coders' labels stay out of git until they are done.
- A fixed seed does not guarantee the same answers with another vLLM version, GPU or batch size.
- What can be checked from here ends at the parsed answers. `answers.csv` holds the score and the reason, but not the seed, the prompt's hash or the finish reason of each answer; those are in the raw files, which are public for Run 1 only (release `data-2026-11-23`).
- The revised applications and the option for a seed per prompt were committed on 16 December, after Run 2 and the main run had been sent. That these files are the ones that were sent rests on the prompt hashes in the raw files.
- The exact revisions of the two smallest Qwen3 models were not recorded, and the vLLM version is known only from our notes.
- The plan for H1 to H3 was written for an earlier design and is not here. The tests of the main run, the yes/no run and the sentence check were fixed in advance (commits e68e743 and 19841d3).

## Use of AI tools

Claude Code (Anthropic) assisted with the design, the prompts and applications, the code, the cluster scripts and runs, and the analysis, and it drafted the slides and the paper at our request. The full statement is in the paper under "Use of AI Tools".
