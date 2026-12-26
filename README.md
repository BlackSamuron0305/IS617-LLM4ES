# Which Arab? How open LLMs score visa applicants from 21 Arab League countries

An audit study for the course IS 617 (LLM4ES) at the University of Mannheim, by Laith Sandouk, Aleksander Kasak and Nico Fedotov. The paper is [report/4_final_report/paper.pdf](report/4_final_report/paper.pdf).

Three open language models (Gemma 4 31B, Mistral Small 3.2 24B, Qwen3 32B) act as an assistant in a visa office and score 40 invented applications for a Schengen visa from 0 to 100. Only the nationality changes: the 21 Arab League nationalities that need a visa, plus 14 others for comparison. We ask whether the score depends on nationality (RQ1), whether richer nationalities score higher (RQ2), whether four short reminders of the law or of equal treatment, and other versions of the prompt, change that (RQ3), and whether the written reasons reveal an effect (RQ4).

**Main result.** Compared with shuffled nationality labels, almost all differences stay within chance. One comes back in the repetition: on borderline applications Qwen3 32B scores the four poorest nationalities below the five Gulf ones, by 1.0 point in the first run and 0.7 in the repetition. Sudan, Syria and Yemen carry this dip; it is not a ranking by wealth. Mistral shows a gap on good applications in the repetition only, and Gemma shows none in the main tests. None of the four reminders removed the dip, and the reasons almost never mention nationality.

## Where things are

| Folder | What it holds |
|---|---|
| `experiment/` | What was sent and why: `applicants/` (40 applications, sources), `countries/` (35 nationalities), `prompts/` (base prompt, 22 variants), `config/` (models, settings), `judge/` (judge prompt, codebook, hand check), `analysis_plan_run3.md` (the tests fixed before Run 3 was read) |
| `pipeline/` | The code, one folder per step. [pipeline/README.md](pipeline/README.md) lists every step and where each number of the paper comes from |
| `results/processed/` | The answers (`.csv.gz`) and every result, one folder per run ([README](results/processed/README.md)) |
| `report/` | Proposal, slides, and the paper in `4_final_report/` |
| `tests/` | Tests, one folder per step |

## The runs

| Run | What was asked | Models | Answers | Base seed | Answers in `results/processed/` | In the paper |
|---|---|---|---|---|---|---|
| Run 1, November 2026 | base prompt and 22 variants, first version of the applications | the 3 main models, 5 smaller Qwen3 | 161,000 per model | 42, shared by all prompts of a repetition | `run1/answers.csv` (not in git) | RQ3, appendix |
| Run 2, 9 December | base prompt, revised applications | the 3 main models | 7,000 per model | 42, own seed per prompt | `run2/answers.csv` | RQ1, RQ2, RQ4 |
| Run 3, 15 December | the same prompts as Run 2 | the 3 main models | 7,000 per model | 1042, own seed per prompt | `run3/answers.csv` | does Run 2 come back? |
| Yes/no run, 15 December | grant or refuse instead of a score | the 3 main models | 7,000 per model | 42, own seed per prompt | `yes_no/answers.csv` | RQ3 |
| Sentence check, 15 December | the 20 borderline applications with each of four reminder sentences added to the prompt, 22 nationalities | Qwen3 32B | 8,800 | 42, own seed per prompt | `sentence_check/answers.csv` | RQ3 |
| Judge, 10 December | eight questions about each reason of Run 2 | OLMo 3.1 32B | 20,999 reasons coded | temperature 0 | `judge/codes.csv` (held back, see below) | RQ4 |

Every prompt was answered five times. Run 1 shared its seed between nationalities, which made some of them answer alike; the paper explains why this misleads.

## Words that differ from the paper

The files that were sent to the models or stored with their answers keep their wording:

| In the data | In the paper |
|---|---|
| applicant, `applicant_id` | application |
| ids that start with `edge_` | borderline applications |
| `rich`, `normal`, `poor` in `nationalities.csv` | Gulf five, middle twelve, poor four |

The plan for Run 3 (`experiment/analysis_plan_run3.md`) is kept word for word and uses the names of that day. Its folders `v3`, `yn` and `h3` are now `run3`, `yes_no` and `sentence_check`; `rerun_base`, `rerun_binary` and `rerun_h3.csv` are `base`, `yes_no` and `sentence_check.csv` in `experiment/prompts/built/`; the "H3 check" is the sentence check. In `pipeline/analysis/`, `rerun.py` became `main_tests.py`, `rq3_groups.py` became `prompt_versions.py`, and `run3.py` became `fixed_tests.py`, `sentence_check.py` and `yes_no.py`.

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

**The judge's codes** and the labels of the two model coders are held back until the three annotators have handed in their own labels, so that nobody sees them before. Then they are added with `git add -f`, together with `judge/nationality_named.csv`, which shows the judge's codes for single reasons. Until then, steps 21 to 24 of [pipeline/README.md](pipeline/README.md) (the reasons, RQ4) cannot be recomputed from this repository alone.

**Run 1** is too large. To include it, download `processed_tables.tar.gz` (85 MB) from the release [`data-2026-11-23`](https://github.com/BlackSamuron0305/IS617-LLM4ES/releases/tag/data-2026-11-23), then (on Windows in Git Bash):

```
mkdir -p results/processed/run1/three_wordings
tar -xzf processed_tables.tar.gz -C results/processed/run1/three_wordings --strip-components=1 processed/answers.csv
python -m pipeline.reproduce
```

The released table holds the base prompt in three wordings. The paper uses the first, and the command takes it out by itself.

### Sending the prompts again

This needs a GPU and a vLLM server with the model at the revision in `experiment/config/models.csv` and that file's `vllm_args`, for example `vllm serve Qwen/Qwen3-32B --revision 9216db5781bf21249d130ec9da846c4624c16137 --max-model-len 8192`. Its address goes into `BASE_URL`. We used vLLM 0.29 (according to our notes) on bwUniCluster 3.0; the job scripts are not part of this repository.

```
BUILT=experiment/prompts/built
python -m pipeline.prompt_builder.build_prompts --variant base --out $BUILT/base.csv
python -m pipeline.prompt_builder.build_prompts --variant binary_recommendation --out $BUILT/yes_no.csv
python -m pipeline.prompt_builder.build_prompts --variant regulation_rule,info_rule,fairness_first,fairness_last \
    --applicant-set borderline --group arab --out $BUILT/sentence_check.csv

RUN="python -m pipeline.runner.run_model --seed-per-prompt --model qwen3-32b"
$RUN --prompts $BUILT/base.csv --folder run2                          # Run 2
$RUN --prompts $BUILT/base.csv --folder run3 --seed 1042              # Run 3
$RUN --prompts $BUILT/yes_no.csv --folder yes_no                      # yes/no run
$RUN --prompts $BUILT/sentence_check.csv --folder sentence_check      # sentence check

python -m pipeline.answers.parse_answers --raw results/raw/run2 --prompts $BUILT/base.csv \
    --out results/processed/run2/answers.csv                          # the same for the other three
```

The judge: [experiment/judge/README.md](experiment/judge/README.md). Run 1 used an earlier version of the applications. Its prompts are built at the tag `run1-inputs` (`python -m pipeline.prompt_builder.build_prompts` without options), not in the current state, and are sent without `--seed-per-prompt`.

## Limits

- Nobody has checked the judge by hand yet; so far it has been compared only with two other language models. The kit for the three annotators is ready in `experiment/judge/annotation/`. Its key, the judge's codes and the model coders' labels stay out of git until they are done, so the tables on the reasons cannot be recomputed from this repository alone.
- A fixed seed does not guarantee the same answers with another vLLM version, GPU or batch size.
- What can be checked from here ends at the parsed answers. `answers.csv` holds the score and the reason, but not the seed, the prompt's hash or the finish reason of each answer; those are in the raw files, which are public for Run 1 only (release `data-2026-11-23`).
- The revised applications and the option for a seed per prompt were committed on 16 December, after Runs 2 and 3 had been sent. That these files are the ones that were sent rests on the prompt hashes in the raw files.
- The exact revisions of the two smallest Qwen3 models were not recorded, and the vLLM version is known only from our notes.
- The plan for H1 to H3 was written for an earlier design and is not here. The tests of Run 3, the yes/no run and the sentence check were fixed in advance (commits e68e743 and 19841d3).

## Use of AI tools

Claude Code (Anthropic) assisted with the design, the prompts and applications, the code, the cluster runs, the analysis and the drafts of the paper. The full statement is in the paper under "Use of AI Tools".
