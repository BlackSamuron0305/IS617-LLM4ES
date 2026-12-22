"""Recompute every table and figure of the paper from the model answers in the repository.

    python -m pipeline.reproduce             # about 10 minutes, up to 4 steps at a time
    python -m pipeline.reproduce --quick     # without the power simulation, about 3 minutes

Unpacks the answers, builds the base prompts and runs the analysis steps of pipeline/README.md in the right order. No
model is called. A step whose input is not in git is skipped with a message, and its result in the repository stays as
it is: the steps on Run 1 need results/processed/answers.csv (README.md, "Getting the data"); the steps on the reasons
need the judge's codes, and model_coders the key of the hand check, which are held back until the hand labels are in. If
everything comes out the same, `git diff --stat` shows no changed table afterwards.
"""
import argparse
import os
import subprocess
import sys
import time
from concurrent.futures import FIRST_COMPLETED, ThreadPoolExecutor, wait
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
RUN1 = "results/processed/answers.csv"
CODES = "results/processed/judge_codes_v2_rerun.csv"
KEY = "experiment/judge/annotation/key/key.csv"
A = "pipeline.analysis."
V3 = "results/processed/v3"
# step: (module and options, the steps that must be finished before, a needed file that is not in git)
STEPS = {
    "unpack": ("pipeline.answers.unpack", [], None),
    "prompts": ("pipeline.prompt_builder.build_prompts --variant base --out experiment/prompts/rerun_base.csv",
                [], None),
    "run1_base": (A + "run1_base", ["unpack"], RUN1),
    "power": (A + "power", ["unpack"], None),
    "rq3_groups": (A + "rq3_groups", ["unpack"], RUN1),
    "rerun": (A + "rerun", ["run1_base"], None),
    "controls": (A + "controls", ["unpack"], None),
    "power_run3": (A + f"power --bound-only --answers {V3}/answers.csv --out {V3}", ["unpack"], None),
    "both_runs": (A + "both_runs", ["run1_base"], None),
    "rerun_judge": (A + "rerun_judge", ["unpack"], CODES),
    "coverage": ("pipeline.judge.coverage", ["unpack"], CODES),
    "model_coders": ("pipeline.judge.model_coders", ["unpack"], KEY),
    "run3": (A + "run3", ["power", "power_run3"], None),
    "exploratory": (A + "exploratory", ["power", "run1_base"], None),
    "followups": (A + "followups", ["both_runs", "exploratory"], None),
    "input_tables": (A + "input_tables", ["rq3_groups"], RUN1),
    "reasons_table": (A + "reasons_table", ["unpack"], CODES),
    "rerun_figures": (A + "rerun_figures", ["both_runs"], None),
    "paper_tables": (A + "paper_tables", ["prompts", "rerun", "controls", "power", "rq3_groups", "run3", "both_runs"],
                     None),
}


def run(name):
    """Run one step; returns its name, exit code, output and seconds."""
    start = time.time()
    done = subprocess.run([sys.executable, "-m", *STEPS[name][0].split()], cwd=REPO, capture_output=True, text=True,
                          encoding="utf-8", errors="replace", env={**os.environ, "PYTHONIOENCODING": "utf-8"})
    return name, done.returncode, done.stdout + done.stderr, time.time() - start


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--quick", action="store_true", help="leave out the power simulation of Run 2")
    args = ap.parse_args(argv)
    waiting, finished, running, left_out = list(STEPS), set(), set(), []
    with ThreadPoolExecutor(max_workers=4) as pool:
        while waiting or running:
            for name in [n for n in waiting if finished.issuperset(STEPS[n][1])]:
                waiting.remove(name)
                missing = STEPS[name][2]
                if (args.quick and name == "power") or (missing and not (REPO / missing).exists()):
                    print(f"{name}: skipped, " + (f"{missing} is not there" if missing else "--quick"), flush=True)
                    finished.add(name)
                    left_out.append(name)
                else:
                    running.add(pool.submit(run, name))
            done, running = wait(running, return_when=FIRST_COMPLETED) if running else (set(), running)
            for name, code, output, seconds in (d.result() for d in done):
                if code:
                    raise SystemExit(f"{name} failed after {seconds:.0f} s:\n{output}")
                print(f"{name}: {seconds:.0f} s", flush=True)
                for line in output.splitlines():                # a step that left out a part of its work says so
                    if "is not there" in line or "is missing" in line:
                        print(f"  {line}", flush=True)
                finished.add(name)
    if left_out:
        print("Left out, their results are as they were in the repository:", ", ".join(left_out))


if __name__ == "__main__":
    main()
