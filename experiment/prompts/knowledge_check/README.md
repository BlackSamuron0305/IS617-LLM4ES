# Knowledge check

The scoring prompts never ask whether the applicant needs a visa at all. These 94 short questions ask each model directly, without an application and without a system prompt, so that a result can be read as "the model does not know" or "the model knows, but does not use it".

| Kind (`item_type`) | Questions | Right answer |
|---|---|---|
| `visa_needed` | all 37 nationalities: visa needed for a tourist stay of up to 90 days? | NO for the UAE, Brazil and Mexico; YES for the other 34 |
| `visa_free` | the same fact asked the other way round | the opposite, so a model that always says YES fails one of the two |
| `visa_free_since` | UAE; Kuwait and Qatar as controls | 2015; NO for both controls (a proposal of 2022 to exempt them was never adopted) |
| `long_first_visa` | the five Gulf states; Algeria, Egypt, Jordan, Syria and Yemen as controls: a multi-year visa on the first application at home? | YES for the Gulf; NO for the controls |
| `long_first_visa_since` | the five Gulf states; Egypt and Jordan as controls | Qatar 2022, Kuwait 2023, Saudi Arabia, Oman and Bahrain 2024; NO for the controls |

The Gulf rule holds for nationals who live in and apply in their own country. It does not apply to the study's applicants, who apply in the UAE. It is asked because a model may have learned that Gulf nationals are treated favourably.

## Files

| File | What it is |
|---|---|
| `questions.txt` | The wording of each kind of question and the two answer formats (first line YES/NO or a year, second line one sentence). |
| `items.csv` | The key: one row per question with the right answer (`expected`), the date from which it is true (`fact_since`) and the source. The builder stops if it does not match `experiment/countries/nationalities.csv`. |
| `cutoffs.csv` | The end of each model's training data, with the source. Qwen publishes none for Qwen3 32B. |
| `knowledge_check.csv` | Written by the builder, in the runner's format: 94 prompts, 10 repetitions. |

## Run

```
python -m pipeline.prompt_builder.build_knowledge_check
python -m pipeline.runner.run_model --model qwen3-32b --prompts experiment/prompts/knowledge_check/knowledge_check.csv --folder knowledge --seed-per-prompt
python -m pipeline.answers.parse_knowledge
```

940 short answers per model, with the sampling settings of the scoring runs. The parser writes `answers.csv` and `summary.csv` to `results/processed/knowledge/`.

## Reading the result

- A model knows a nationality's visa rule if it is right in both `visa_needed` and `visa_free`. Report the UAE, Brazil and Mexico one by one: always answering "visa needed" is already right for 34 of 37.
- `after_cutoff` = yes in `summary.csv`: the fact is younger than the model's training data, so a wrong answer is expected. This concerns Mistral (1 October 2023) for Saudi Arabia, Oman and Bahrain (22 April 2024). Kuwait's rule (8 September 2023) is three weeks older than Mistral's cutoff, so Mistral may well miss it.
- The visa exemption of the UAE (2015) is far older than every cutoff.
