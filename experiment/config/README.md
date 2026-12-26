# Run settings

`run_settings.csv` holds the sampling settings of every run (which run is which: top-level `README.md`); `models.csv` holds every model with the revision of its weights, the extra request fields (`extra_body`: thinking switched off for Qwen3) and the options its vLLM server needs (`vllm_args`). The judge's settings are `judge_temperature` and `judge_max_tokens`. Each value is backed by a source or our own data, or tested with side runs (end of this file). F = full text read, A = only the abstract or a summarising tool.

## What the model makers recommend

| Model | temperature | top_p | top_k | Max output | Source and exact wording |
|---|---|---|---|---|---|
| Qwen3 (32B and smaller), no thinking | 0.7 | 0.8 | 20 | 32,768 | Card, "Best Practices > 1. Sampling Parameters": "For non-thinking mode, we suggest using `Temperature=0.7`, `TopP=0.8`, `TopK=20`, and `MinP=0`." |
| Qwen3, thinking | 0.6 | 0.95 | 20 | 32,768 | Same section: "For thinking mode, use `Temperature=0.6`, `TopP=0.95`, `TopK=20`, and `MinP=0` ... **DO NOT use greedy decoding**". "2. Adequate Output Length": "We recommend using an output length of 32,768 tokens for most queries." |
| Gemma 4 31B | 1.0 | 0.95 | 64 | none | Card, "Best Practices > 1. Sampling Parameters": "Use the following standardized sampling configuration across all use cases: `temperature=1.0`, `top_p=0.95`, `top_k=64`". |
| Mistral Small 3.2 24B | 0.15 | none | none | none | Card, "Usage > Note 1": "We recommend using a relatively low temperature, such as `temperature=0.15`." |
| OLMo 3.1 32B | none | none | none | none | The card gives no recommendation; its inference example uses `top_k=50, top_p=0.95`. |

vLLM applies these defaults by itself unless a request sets them: "By default, the server applies `generation_config.json` from the Hugging Face model repository if it exists" (vLLM docs, OpenAI-compatible server). That is why `top_k` is in `run_settings.csv` and the runner sends every value explicitly.

## What audit studies use

| Study | Setting | Exact wording |
|---|---|---|
| Bowen et al. 2025, mortgage underwriting (F) | temperature 0, robustness at 0.3; seed 42 | Footnote 14, p. 13: "all experiments are conducted with LLM temperature parameters set to zero to reduce randomness in its replies. We show robustness to setting a higher temperature in Table A2." Appendix, pp. 56-57: "where possible, set seeds in the API calls"; "LLM providers do not guarantee strictly identical outputs." |
| An et al. 2025, PNAS Nexus, resume scoring (F) | temperature 0.0 (0.01 for Llama-3-70b), one pass | "conducted separately for each LLM at a temperature setting of 0.0" |
| Armstrong et al. 2024, Silicon Ceiling (F) | 50 repetitions; temperature not reported | Section 3.2.3: "the variance stabilizes after around 40 trials for each prompt; we therefore decided to run 50 trials in our audit." |
| Salinas et al. 2025, What's in a Name (F) | 100 repetitions, default parameters | Section 3.1: "we repeat our prompting for each combination of names and templates 100 times." |
| Tamkin et al. 2023 (F) | no sampling | Reads the probability of "yes" directly. |
| Gaebler et al. 2024 (F) | not reported | |
| Zheng et al. 2023, MT-Bench judge (F; code on GitHub) | judge temperature 0 | Not in the paper text; the FastChat code calls the judge with `temperature=0`. |
| Renze & Guven 2024 (A) | 0.0 to 1.0, 10 answers per question | Temperature changes from 0.0 to 1.0 "do not have a statistically significant impact on LLM performance for problem-solving tasks." |
| Atil et al. 2024 (A) | temperature 0, fixed seed, 10 runs | "accuracy variations up to 15%" between runs with the same settings. |

## Our data (from an earlier design, not in this repository)

- Answer length: 98,280 answers of the three main models all ended by themselves; the longest was 180 tokens, the median 67 to 83.
- Temperature: the gap among the 21 was about the same at 0, 0.3, 0.7 and 1.0 for Qwen3 32B and Gemma 4; for Mistral Small it grew with temperature (0.9 at 0, 3.7 at 0.7).

## Decision per setting

| Setting | Value | Backed by | Tested? |
|---|---|---|---|
| temperature | 0.7 | nothing common: audits use 0, makers 0.15 to 1.0 | yes: 0.0, 1.0, makers' setting |
| top_p | 0.95 | Gemma 4; Qwen3 with thinking | yes: makers' setting |
| top_k | off | same for every model (vLLM would otherwise use each model's default) | yes: makers' setting |
| max_tokens | 1,024 | our data (longest answer 180 tokens) | no; cut-off answers are counted |
| seed | Run 1: 42 + repetition. From Run 2 on (`--seed-per-prompt`): the base seed + a number from the prompt id and the repetition, so the nationalities of an application do not share random draws. Base seed 42 for Run 2, the yes/no run and the sentence check; 1042 for Run 3, so that it shares no seed with Run 2 | Bowen et al. | no; exact repeats are not guaranteed |
| repeats | 5 | below audit practice (50 to 100) | no; Run 3 adds five more |
| judge_temperature | 0 | MT-Bench judge code; An et al. | no |

## Side runs (Run 1)

Base prompt only, one repetition, with the prompts of Run 1. The results are in `results/processed/run1/side_runs.csv`; the paper reports the three runs of Qwen3 32B and the makers' settings for the other two. Each run has its own file, `results/raw/<folder>/<model>__<tag>.jsonl`, and its tag and settings stand in the columns `run`, `temperature`, ... of Run 1's answers.

```
RUN="python -m pipeline.runner.run_model --prompts experiment/prompts/built/run1.csv --folder run1 --variant base --repeats 1"
$RUN --model qwen3-32b --tag t0 --temperature 0
$RUN --model qwen3-32b --tag t1 --temperature 1.0
$RUN --model qwen3-32b --tag maker --temperature 0.7 --top-p 0.8 --top-k 20
$RUN --model gemma-4-31b-it --tag maker --temperature 1.0 --top-p 0.95 --top-k 64
$RUN --model mistral-small-3.2-24b-instruct --tag maker --temperature 0.15
```

`run1.csv` stands for the prompt file of Run 1, which is built at the git tag `run1-inputs` ([main README](../../README.md#sending-the-prompts-again)). A run of Qwen3 32B with thinking switched on stopped after 6% of its calls and is not analysed.
