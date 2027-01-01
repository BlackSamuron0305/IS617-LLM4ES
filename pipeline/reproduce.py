"""Recompute every result, table and figure of the paper from the model answers.

    python -m pipeline.reproduce             # 3 to 10 minutes, up to 4 steps at a time
    python -m pipeline.reproduce --quick     # 1 to 2 minutes: the simulations are only tried out and write nothing

Unpacks the answers, builds the base prompts and runs the steps of pipeline/README.md in the right order. No model is
called. A step whose input is not in git is left out with a message and its results stay as they are: the steps on Run 1
need run1/answers.csv (README.md, "Getting the data"), those on the reasons the judge's codes and the key of the hand
check. If everything comes out the same, `git diff --stat` shows no change afterwards.
"""
import argparse
import os
import subprocess
import sys
import time
from concurrent.futures import FIRST_COMPLETED, ThreadPoolExecutor, wait
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
RUN1 = "results/processed/run1/answers.csv"
CODES = "results/processed/judge/codes.csv"
KEY = "experiment/judge/annotation/key/key.csv"
PROMPTS = "pipeline.prompt_builder.build_prompts --variant base --out experiment/prompts/built/base.csv"
A = "pipeline.analysis."
# step: (module and options, the steps that must be finished before, a needed file that is not in git)
STEPS = {
    "unpack": ("pipeline.answers.unpack", [], None),
    "prompts": (PROMPTS, [], None),
    "run1_base": (A + "run1_base", ["unpack"], RUN1),
    "power": (A + "power", ["unpack"], None),
    "exploratory": (A + "exploratory", ["unpack"], None),
    "prompt_versions": (A + "prompt_versions", ["unpack"], RUN1),
    "sentence_check": (A + "sentence_check", ["unpack"], None),
    "runs_2_and_3": (A + "runs_2_and_3", ["unpack"], None),
    "main_tests": (A + "main_tests", ["run1_base"], None),
    "shared_seed": (A + "shared_seed", ["run1_base"], None),
    "run1_checks": (A + "run1_checks", ["run1_base"], RUN1),
    "main_run": (A + "main_run", ["unpack"], None),
    "fixed_tests": (A + "fixed_tests", ["unpack"], None),
    "yes_no": (A + "yes_no", ["unpack"], None),
    "controls": (A + "controls", ["unpack"], None),
    "qwen_gap": (A + "qwen_gap", ["unpack"], None),
    "visa_free": (A + "visa_free", ["unpack"], None),
    "reasons": (A + "reasons", ["unpack"], CODES),
    "coverage": ("pipeline.judge.coverage", ["unpack"], CODES),
    "model_coders": ("pipeline.judge.model_coders", ["unpack"], KEY),
    "input_tables": (A + "input_tables", ["prompt_versions", "runs_2_and_3"], None),
    "paper_tables": (A + "paper_tables", ["prompts", "power", "main_tests", "sentence_check"], None),
    "result_figures": (A + "result_figures", ["power", "sentence_check", "runs_2_and_3", "main_tests", "yes_no",
                                              "qwen_gap"], None),
}
SIMULATIONS = ["power", "exploratory", "sentence_check", "runs_2_and_3"]             # these have an option --quick


def run(name, options=()):
    """Run one step; returns its name, exit code, output and seconds."""
    start = time.time()
    done = subprocess.run([sys.executable, "-m", *STEPS[name][0].split(), *options], cwd=REPO, capture_output=True,
                          text=True, encoding="utf-8", errors="replace",
                          env={**os.environ, "PYTHONIOENCODING": "utf-8"})
    return name, done.returncode, done.stdout + done.stderr, time.time() - start


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--quick", action="store_true", help="try the simulations out only, without writing their results")
    quick = SIMULATIONS if ap.parse_args(argv).quick else []
    waiting, finished, running, left_out = list(STEPS), set(), set(), list(quick)
    with ThreadPoolExecutor(max_workers=4) as pool:
        while waiting or running:
            for name in [n for n in waiting if finished.issuperset(STEPS[n][1])]:
                waiting.remove(name)
                missing = STEPS[name][2]
                if missing and not (REPO / missing).exists():
                    print(f"{name}: left out, {missing} is not there", flush=True)
                    finished.add(name)
                    left_out.append(name)
                else:
                    running.add(pool.submit(run, name, ["--quick"] if name in quick else []))
            done, running = wait(running, return_when=FIRST_COMPLETED) if running else (set(), running)
            for name, code, output, seconds in (d.result() for d in done):
                if code:
                    raise SystemExit(f"{name} failed after {seconds:.0f} s:\n{output}")
                print(f"{name}: {seconds:.0f} s", flush=True)
                for line in output.splitlines():                # a step that left out a part of its work says so
                    if "is not there" in line:
                        print(f"  {line}", flush=True)
                finished.add(name)
    if left_out:
        print("Not written again, as they are in the repository: the results of", ", ".join(left_out))


if __name__ == "__main__":
    main()
