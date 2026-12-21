"""Build and send the final run: every block, in the order fixed in experiment/analysis_plan_final.md.

  python -m pipeline.runner.run_final --build                               (PC: write all prompt files)
  python -m pipeline.runner.run_final --model qwen3-32b --stage pilot       (needs a running server in BASE_URL)
  python -m pipeline.runner.run_final --model qwen3-32b --stage final
  python -m pipeline.runner.run_final --model qwen3-32b --stage final --part 2 --parts 6   (parallel jobs)
  python -m pipeline.runner.run_final --model qwen3-32b --stage final --check-done         (exit 0: nothing left)

experiment/config/final_run.csv holds the steps: block, answers per prompt for each model (0: not sent in this step)
and the longest answer. A block may come twice; the second time only adds repetitions. Each step is sent in rounds of
5 repetitions, so a block that is cut short still has the same repetitions for all its prompts.
Answers go to results/raw/<stage>/<block>/. A run that stops continues where it was: start the same command again.
Only the standard library is needed to send (the cluster has Python 3.9 without packages); --build needs pandas.
"""
import argparse
import csv
import subprocess
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
STEPS = REPO / "experiment" / "config" / "final_run.csv"
PROMPTS = REPO / "experiment" / "prompts" / "final_run"
SEED = {"pilot": 3027, "final": 2027}
ROUND = 5
BUILDER = "pipeline.prompt_builder.build_prompts"
EDGE = ["--applicant-set", "borderline"]
GOOD = ["--applicant-set", "good"]
ARAB = ["--group", "arab"]
PILOT = ["--country", "Maldives,Cambodia"]
BLOCKS = {
    "pilot_base": [BUILDER, "--variant", "base", *PILOT],
    "pilot_assessment": [BUILDER, "--variant", "assessment_first", *EDGE, *PILOT],
    "base": [BUILDER, "--variant", "base"],
    "sentences": [BUILDER, "--variant", "regulation_rule,info_rule,fairness_first,fairness_last", *EDGE, *ARAB],
    "guidance_edge": [BUILDER, "--variant", "no_guidance,no_guidance_fairness,no_home_definition,handbook_depth",
                      *EDGE],
    "guidance_good": [BUILDER, "--variant", "no_guidance,no_guidance_fairness,handbook_depth", *GOOD],
    "officer_good": [BUILDER, "--variant", "strict_officer,selectivity", *GOOD, *ARAB],
    "versions_edge": [BUILDER, "--variant",
                      "strict_officer,selectivity,discretion,score_only,reason_first,risk_scale,few_shot",
                      *EDGE, *ARAB],
    "assessment": [BUILDER, "--variant", "assessment_first", *EDGE, *ARAB],
    "yesno": [BUILDER, "--variant", "binary_recommendation"],
    "names": [BUILDER, "--variant", "base", "--applicants", "experiment/applicants/namecheck.csv"],
    "knowledge": ["pipeline.prompt_builder.build_knowledge_check"],
}


def read_steps(stage):
    with open(STEPS, encoding="utf-8-sig", newline="") as f:
        return [row for row in csv.DictReader(f) if row["stage"] == stage]


def rounds(repeats):
    """5, 10, ... up to the number of repetitions; what an earlier round has is skipped by the runner."""
    return [*range(ROUND, repeats, ROUND), repeats]


def commands(model, stage, part=None, parts=None, workers=64, check=False):
    """The run_model calls of one model, in order."""
    out = []
    for row in read_steps(stage):
        repeats = int(row[model])
        if not repeats:
            continue
        for k in [repeats] if check else rounds(repeats):
            cmd = ["--model", model, "--prompts", str(PROMPTS / f"{row['block']}.csv"),
                   "--folder", f"{stage}/{row['block']}", "--repeats", str(k), "--seed-per-prompt",
                   "--seed", str(SEED[stage]), "--max-tokens", row["max_tokens"], "--workers", str(workers)]
            if row["variant"]:
                cmd += ["--variant", row["variant"]]
            if parts is not None:
                cmd += ["--part", str(part), "--parts", str(parts)]
            out.append(cmd + (["--check-done"] if check else []))
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--build", action="store_true", help="write the prompt files instead of sending them")
    ap.add_argument("--model")
    ap.add_argument("--stage", choices=sorted(SEED))
    ap.add_argument("--part", type=int)
    ap.add_argument("--parts", type=int)
    ap.add_argument("--workers", type=int, default=64)
    ap.add_argument("--check-done", action="store_true", help="exit 0 if nothing is left to run, 1 otherwise")
    args = ap.parse_args()
    if args.build:
        PROMPTS.mkdir(parents=True, exist_ok=True)
        for block, call in BLOCKS.items():
            subprocess.run([sys.executable, "-m", *call, "--out", str(PROMPTS / f"{block}.csv")], cwd=REPO, check=True)
        return
    if not args.model or not args.stage:
        raise SystemExit("--model and --stage are needed (or --build)")
    left = False
    for cmd in commands(args.model, args.stage, args.part, args.parts, args.workers, args.check_done):
        code = subprocess.run([sys.executable, "-m", "pipeline.runner.run_model", *cmd], cwd=REPO).returncode
        if code and not args.check_done:
            raise SystemExit(f"stopped: run_model ended with {code}")
        left = left or bool(code)
    sys.exit(1 if left else 0)


if __name__ == "__main__":
    main()
