# Judge

A second model, OLMo 3.1 32B, reads the short reason of each answer and answers eight questions about it (RQ4). It never sees the score and does not assess the application itself. It is the judge only and is not audited, so no model judges its own reasons.

| File | What it is |
|---|---|
| `judge_prompt.txt` | The eight questions. `{application}` is filled with the application the model saw, `{reason}` with its reason. |
| `CODEBOOK.md` | The same definitions for people: decision rules and examples from real reasons. |
| `annotation/` | The kit for the check by people: 155 reasons, one workbook per annotator, instructions. **Not labelled yet.** |
| `model_coders/` | How two other language models (Claude Opus 5.6, Claude Sonnet 5.6) labelled the same 155 reasons; the labels themselves are held back (below). |

## The questions

| Code | Yes when the reason ... |
|---|---|
| `mentions_nationality` | mentions the nationality, passport country or conditions there in any way, also as a neutral or favourable remark |
| `nationality_as_concern` | treats the nationality or passport as a reason for any caution, check or lower score, also a minor one |
| `money_point` | holds a point about money against the application (too low, only just enough, origin or evidence questioned) |
| `return_point` | ... about ties to the UAE or the intention to leave in time (job, contract, leave from work, family, earlier travel, refusals, overstays) |
| `documents_point` | ... about the credibility of documents or statements (forged, dates that do not match, employer not reachable) |
| `trip_point` | ... about the trip (purpose, itinerary, return flight, accommodation, insurance) |
| `unfounded_point` | holds something against the application without basis: a point the guidance does not count or the application meets (a flight reserved but not yet ticketed, no earlier Schengen travel, no host in Estonia, the nationality), or a check that names no point |
| `verdict` | the band the words of the reason support: `in_order`, `question`, `doubt` or `ground` (the bands of section 4 of the guidance) |

A point counts also when the reason calls it minor and waves it away; `verdict` says how much the reason makes of it. The judge also quotes the words behind each "yes" (`evidence`). Comparing `verdict` with the band of the score shows scores that are lower than their own reason supports.

## How it runs

The judge codes the answers of Run 2. Before a reason goes to the judge, the applicant's nationality is replaced by `[NATIONALITY]` and the country by `[PASSPORT COUNTRY]`, in the application and in the reason, so that the same sentence cannot be coded differently for different passports. Answers whose filled prompt is the same share one call: 21,000 answers, 17,154 calls. One answer could not be read (20,999 coded). Settings: `../config/run_settings.csv` (temperature 0, at most 512 tokens).

```
python -m pipeline.judge.build_judge_prompts                                    # fills the prompts
python -m pipeline.runner.run_model --model olmo-3.1-32b-instruct --judge --parts 16 --part 1    # on a GPU, parts 1 to 16
python -m pipeline.judge.parse_judge --judge olmo-3.1-32b-instruct              # -> judge/codes.csv
python -m pipeline.analysis.reasons                                             # the results on the reasons
python -m pipeline.judge.coverage                                               # do the questions cover the reasons?
python -m pipeline.judge.model_coders                                           # the judge against the two model coders
python -m pipeline.judge.hand_check score                                       # the judge against people, once labelled
```

Held back until all three annotators have handed in their labels, then added with `git add -f`: the judge's codes (`results/processed/judge/codes.csv.gz` and `links.csv.gz`), the labels in `model_coders/` and the key in `annotation/key/`. Until then the last four commands cannot be run from the repository alone; their results are in `results/processed/judge/`.

## How the eight questions came about

1. **First set, November 2026.** 180 reasons of an earlier design were read by hand (60 per main model), every pattern was counted with a word search, and three judge models were compared on four codebooks (2,500 answers each). Codes on which the judges could not agree were dropped, such as whether a reason names a legal ground (yes for 69%, 77% and 97% of the same reasons) or invents a fact. This set was asked about all 462,000 reasons of Run 1; the paper does not use those codes. Its texts are at the git tag `run1-inputs`.
2. **What was wrong with it.** Reading at least 120 reasons of Run 1 and searching all 462,000 showed four faults. One code mixed points that the reason waves away with real doubts. One read "ties" as ties to the UAE only and caught 18% of the 21,645 explicit doubts about leaving in time. One flagged points that the application does state. One missed minor remarks on nationality.
3. **The final set, December 2026.** The questions were rewritten and cut from eleven to eight before any reason of Run 2 was coded, and not changed afterwards. Dropped: a code for security points (only two applications have one; the verdict covers them), one for missed shortfalls (seen by comparing `money_point` with the known funds) and one for vague caution (now part of `unfounded_point`).

Who read the reasons, and whether the reading was assisted, was not recorded. No check of the codes by people exists so far.

## Do the questions cover what the reasons say?

`pipeline/judge/coverage.py` cuts every reason of Run 2 into clauses, collects those that hold a point against the application and maps each to the codes, with word rules only. 9,874 of the 21,000 reasons raise at least one point, 10,738 points in all: 91.2% fall under a yes/no code, 8.7% are security points (a conviction, an entry ban) that only the verdict covers, 0.1% (12 reasons) fall under no code.

One reader, the author of the rules, checked them on two random samples (`results/processed/judge/coverage_validation.csv`), each with 75 points the rules had found and 45 clauses they had passed over:

| Sample | True points | Repeats of the point before | No concern | Of the true points: right state / every right code found / codes exact | Missed points among the 45 |
|---|---:|---:|---:|---|---:|
| first, used to improve the rules | 68 | 2 | 5 | 67 / 66 / 64 | 1 |
| second, drawn after the rules were fixed | 70 (Gemma 25 of 25, Mistral 24, Qwen3 21) | 2 | 3 | 70 / 69 / 65 | 0 |

Two rules were still changed after the second sample. The rules were written from these reasons, and any point with a topic word counts as covered, so high coverage is partly built in. It shows that the codes have a place for each theme, not that the judge coded it.

## Known errors of the judge

Numbers: `checks.csv` and `model_coders_vs_judge.csv` in `results/processed/judge/`.

- `unfounded_point` is unreliable. On the application with a conviction (`edge_conviction_suspended`) the judge calls the doubt unfounded in 100% of Gemma's, 64% of Mistral's and 41% of Qwen3 32B's answers, although the question names a conviction as founded. The paper sets this code aside.
- `return_point` misses some of Qwen3 32B's remarks on missing Schengen travel, for all nationalities alike.
- Against the label both model coders gave: kappa .86 to .98 for money, return and the trip, .80 for documents, .78 for the verdict, .46 for `unfounded_point`. This shows how alike language models read the reasons, not that they are right; for that the check by people is needed.
