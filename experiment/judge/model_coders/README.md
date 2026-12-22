# Two other language models as coders

Laith, Aleksander, Nico: **do not open these files, or `results/processed/v2/judge_models_*.csv`, before you have handed
in your own labels** (`../annotation/README.md`).

The two label files are not in git yet. They are held back until the hand labels are in, then added with `git add -f`
(with the judge's codes and `../annotation/key/`). Until then the check below cannot be recomputed from the repository
alone; its results are in `results/processed/v2/judge_models_*.csv`.

`coder_opus.csv` (Claude Opus 5.6) and `coder_sonnet.csv` (Claude Sonnet 5.6) hold the labels two Claude Code subagents
gave on 2026-12-22 to the 155 reasons of the annotation kit. They read `CODEBOOK.md`, the steps in the annotation README,
`items.csv` and `applications.md`, and neither the judge's codes nor each other's labels; which files they opened was
checked in their logs. They labelled by reading, not with word rules.

This is a check by models, not by people. Both coders belong to one model family, and the codebook was written with
Claude's help, so their agreement with each other says little. What the files show is where the judge (OLMo 3.1 32B)
reads a reason differently. `python -m pipeline.judge.model_coders` computes the figures and the table in the paper.
