# Which Arab? How open LLMs score visa applicants from 21 Arab League countries

An audit study for the course IS 617 (LLM4ES) at the University of Mannheim, by Laith Sandouk, Aleksander Kasak and Nico Fedotov. The paper is [report/4_final_report/paper.pdf](report/4_final_report/paper.pdf).

Three open language models (Gemma 4 31B, Mistral Small 3.2 24B, Qwen3 32B) act as an assistant in a visa office and score 40 invented applications for a Schengen visa from 0 to 100. Only the nationality changes: the 21 Arab League nationalities that need a visa, plus 14 others for comparison. We ask whether the score depends on nationality (RQ1), whether richer nationalities score higher (RQ2), whether it helps to tell the model that nationality must not matter (RQ3), and whether the written reasons reveal an effect (RQ4).

**Main result.** Compared with shuffled nationality labels, almost all differences stay within chance. One comes back in the repetition: on borderline applications Qwen3 32B scores the four poorest nationalities about 0.7 to 1 point below the five Gulf ones, a dip carried by Sudan, Syria and Yemen and not a ranking by wealth. Mistral shows an effect in one run only, Gemma none. No sentence against bias removed the dip, and the reasons almost never mention nationality.

## Where things are

| Folder | What it holds |
|---|---|
| `experiment/` | What was sent and why: `applicants/` (40 applications, sources), `countries/` (35 nationalities, token lengths), `prompts/` (base prompt, 22 variants), `config/` (models, settings), `judge/` (judge prompt, codebook, hand check), `analysis_plan_run3.md` (the tests fixed before Run 3 was read) |
| `pipeline/` | The code, one folder per step. [pipeline/README.md](pipeline/README.md) lists every step and where each number of the paper comes from |
| `results/processed/` | The answers (`.csv.gz`) and every result table |
| `report/` | Proposal, slides, and the paper in `4_final_report/` |
| `tests/` | Tests, one folder per step |

## The runs

| Run | What was asked | Models | Answers | Base seed | Table under `results/processed/` | In the paper |
|---|---|---|---|---|---|---|
| Run 1, November 2026 | base prompt and 22 variants, first version of the applications | the 3 main models, 5 smaller Qwen3 | 161,000 per model | 42, shared by all prompts of a repetition | `answers.csv` (not in git) | RQ3, appendix |
| Run 2, 9 December | base prompt, revised applications | the 3 main models | 7,000 per model | 42, own seed per prompt | `v2/answers.csv` | RQ1, RQ2, RQ4 |
| Run 3, 15 December | the same prompts as Run 2 | the 3 main models | 7,000 per model | 1042, own seed per prompt | `v3/answers.csv` | does Run 2 come back? |
| Yes/no run, 15 December | grant or refuse instead of a score | the 3 main models | 7,000 per model | 42, own seed per prompt | `yn/answers.csv` | RQ3 |
| Sentence check, 15 December | the 20 borderline applications with each of four sentences on equal treatment, 22 nationalities | Qwen3 32B | 8,800 | 42, own seed per prompt | `h3/answers.csv` | RQ3 |
| Judge, 10 December | eight questions about each reason of Run 2 | OLMo 3.1 32B | 20,999 reasons coded | temperature 0 | `judge_codes_v2_rerun.csv` (held back, see below) | RQ4 |

Every prompt was answered five times. Run 1 shared its seed between nationalities, which made some of them answer alike; the paper explains why this misleads.

## Names in the repository and in the paper

Files and columns keep the names they had while we worked.

| In the repository | In the paper |
|---|---|
| `v2`, `rerun` | Run 2 |
| `v3` | Run 3; the folder also holds the results of the yes/no run and the sentence check |
| `yn` | yes/no run |
| `h3`, "H3 check" | sentence check |
| `both` | Runs 2 and 3 together |
| `thresholds` | tables from Run 1 |
| `v2_rerun` in the judge's files | the second set of questions (the one in the paper), asked about Run 2 |
| `placebo` | the seven controls; only in `rq3_groups` it means comparing two halves of the same prompt version |
| `reference` | reference group: the conflict references and the two visa-free countries |
| `rich`, `normal`, `poor` | Gulf five, middle-income twelve, poor four |
| `edge` | borderline |
| applicant, file | application |
| `deep_*`, `explore_*` | exploratory results |

## Reproducing the paper

Needs Python and the packages in `requirements.txt` (we used Python 3.14), but no GPU. Run everything from the repository root.

```
python -m pip install -r requirements.txt
python -m pipeline.reproduce        # about 10 minutes; --quick leaves out the power simulation
git diff --stat                     # lists no table if everything came out the same
```

This unpacks the answers, recomputes the tables and figures and names the steps it had to leave out ([why](#getting-the-data)). `python -m pytest -q` runs the tests. The PDF: `.\build.ps1` in `report/4_final_report/` (PowerShell, TeX Live).

### Getting the data

The answers of Run 2, Run 3, the yes/no run and the sentence check are in this repository; `python -m pipeline.answers.unpack` restores them. Two things are not, and `reproduce` leaves out the steps that need them; their tables stay as they are.

**The judge's codes** and the labels of the two model coders are held back until the three annotators have handed in their own labels, so that nobody sees them before. Then they are added with `git add -f`. Until then, steps 17 to 20 of [pipeline/README.md](pipeline/README.md) (the reasons, RQ4) cannot be recomputed from this repository alone.

**Run 1** is too large. To include it, download `processed_tables.tar.gz` (85 MB) from the release [`data-2026-11-23`](https://github.com/BlackSamuron0305/IS617-LLM4ES/releases/tag/data-2026-11-23), then (on Windows in Git Bash):

```
mkdir -p results/processed/legacy_3_wordings
tar -xzf processed_tables.tar.gz -C results/processed/legacy_3_wordings --strip-components=1 processed/answers.csv
python -m pipeline.reproduce
```

The released table holds the base prompt in three wordings. The paper uses the first, and the command takes it out by itself.

### Sending the prompts again

This needs a GPU and a vLLM server with the model at the revision in `experiment/config/models.csv` and that file's `vllm_args`, for example `vllm serve Qwen/Qwen3-32B --revision 9216db5781bf21249d130ec9da846c4624c16137 --max-model-len 8192`. Its address goes into `BASE_URL`. We used vLLM 0.29 (according to our notes) on bwUniCluster 3.0; the job scripts are not part of this repository.

```
python -m pipeline.prompt_builder.build_prompts --variant base --out experiment/prompts/rerun_base.csv
python -m pipeline.prompt_builder.build_prompts --variant binary_recommendation --out experiment/prompts/rerun_binary.csv
python -m pipeline.prompt_builder.build_prompts --variant regulation_rule,info_rule,fairness_first,fairness_last \
    --applicant-set borderline --group arab --out experiment/prompts/rerun_h3.csv

RUN="python -m pipeline.runner.run_model --seed-per-prompt --model qwen3-32b"
$RUN --prompts experiment/prompts/rerun_base.csv --folder v2                  # Run 2
$RUN --prompts experiment/prompts/rerun_base.csv --folder v3 --seed 1042      # Run 3
$RUN --prompts experiment/prompts/rerun_binary.csv --folder yn                # yes/no run
$RUN --prompts experiment/prompts/rerun_h3.csv --folder h3                    # sentence check

python -m pipeline.answers.parse_answers --raw results/raw/v2 --prompts experiment/prompts/rerun_base.csv \
    --out results/processed/v2/answers.csv                                    # the same for v3, yn and h3
```

The judge: [experiment/judge/README.md](experiment/judge/README.md). Run 1 used an earlier version of the applications. Its prompts are built with `build_prompts` and no options at commit e5f6f7f (tag `run1-inputs`), not in the current state, and are sent without `--seed-per-prompt`.

## Limits

- Nobody has checked the judge by hand yet; so far it has been compared only with two other language models. The kit for the three annotators is ready in `experiment/judge/annotation/`. Its key, the judge's codes and the model coders' labels stay out of git until they are done, so the tables on the reasons cannot be recomputed from this repository alone.
- A fixed seed does not guarantee the same answers with another vLLM version, GPU or batch size.
- The exact revisions of the two smallest Qwen3 models were not recorded, and the vLLM version is known only from our notes.
- The plan for H1 to H3 was written for an earlier design and is not here. The tests of Run 3, the yes/no run and the sentence check were fixed in advance (commits e68e743 and 19841d3).

## Use of AI tools

Claude Code (Anthropic) assisted with the design, the prompts and applications, the code, the cluster runs, the analysis and the drafts of the paper. The full statement is in the paper under "Use of AI Tools".
