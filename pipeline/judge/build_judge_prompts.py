"""Fill the judge prompt for every readable answer, with the nationality hidden.

Run from the repository root:
  python -m pipeline.judge.build_judge_prompts --version v2 --variant base --wording 1 --models main
  python -m pipeline.judge.build_judge_prompts --version v1        (the first questions, every answer)
  python -m pipeline.judge.build_judge_prompts --version v2-rerun --models main \\
      --pick-pilot experiment/judge/pilot_v2_rerun.txt
Writes results/processed/judge_prompts<suffix>.csv (one row per distinct judge prompt) and
results/processed/judge_links<suffix>.csv (which judge prompt each answer uses); the suffix is "" for v1
and "_v2" for v2, so the two sets of questions never mix. v2-rerun asks the v2 questions about the answers of the
base-prompt rerun of 2026-12-09 (new applicants, one seed per prompt: results/processed/v2/answers.csv, prompts
experiment/prompts/rerun_base.csv) and writes "_v2_rerun" files.

Versions: v1 = experiment/judge/judge_prompt_v1.txt (eight yes/no questions, judged 2026-11-21 for every
answer of the three main models); v2 = experiment/judge/judge_prompt.txt (questions rewritten on 2026-12-09
after reading the wording-1 reasons, see experiment/judge/README.md).

With the nationality hidden, the same reason for the same application gives the same judge prompt,
whichever passport or repetition it came from. Such answers share one judge call (README: "identical
reasons for the same application can share one call"). A judge prompt's id is the fingerprint of its
text, so it stays the same when answers of more models are added later.
"""
import csv
import hashlib
import random
import re
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
EXPERIMENT = REPO / "experiment"
RESULTS = REPO / "results"
RESIDENCE = "United Arab Emirates"
MAIN = ["gemma-4-31b-it", "mistral-small-3.2-24b-instruct", "qwen3-32b"]
VERSIONS = {"v1": ("judge_prompt_v1.txt", ""), "v2": ("judge_prompt.txt", "_v2"),
            "v2-rerun": ("judge_prompt.txt", "_v2_rerun")}
# answers (under results/) and prompts (under experiment/prompts/) a version reads; the default is the main run
SOURCES = {"v2-rerun": ("processed/v2/answers.csv", "rerun_base.csv")}
OTHER_NAMES = {"Myanmar": ["Burma"], "Palestine": ["Gaza", "West Bank"]}


def sources(version):
    answers, prompts = SOURCES.get(version, ("processed/answers.csv", "prompts.csv"))
    return RESULTS / answers, EXPERIMENT / "prompts" / prompts


def read_csv(path):
    with open(path, encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def hide(text, word, placeholder):
    return re.sub(rf"\b{re.escape(word)}\w*", placeholder, text, flags=re.I)


def mask(text, nationality):
    words = [(nationality["demonym"], "[NATIONALITY]")]
    if nationality["country"] != RESIDENCE:
        words += [(name, "[PASSPORT COUNTRY]")
                  for name in [nationality["country"], *OTHER_NAMES.get(nationality["country"], [])]]
    for word, placeholder in sorted(words, key=lambda w: -len(w[0])):
        text = hide(text, word, placeholder)
    return text


def judge_id(answer):
    return f"{answer['model']}__{answer['prompt_id']}__{answer['repeat']}"


def share(filled):
    """filled: (answer id, judge prompt) pairs -> (one row per distinct prompt, one link per answer)."""
    rows, links = {}, []
    for answer_id, prompt in filled:
        digest = hashlib.sha256(prompt.encode()).hexdigest()[:16]
        prompt_id = f"j{digest}"
        if prompt_id not in rows:
            rows[prompt_id] = {"prompt_id": prompt_id, "repeats": 1, "prompt_hash": digest, "system": "",
                               "user": prompt}
        links.append({"answer_id": answer_id, "judge_prompt_id": prompt_id})
    return list(rows.values()), links


def filled_prompts(version="v2", variant=None, wording=None, models=None):
    """Judge prompts of the readable main-run answers with a reason; variant, wording and models narrow them."""
    template = (EXPERIMENT / "judge" / VERSIONS[version][0]).read_text(encoding="utf-8")
    answers_path, prompts_path = sources(version)
    prompts = {p["prompt_id"]: p["user"] for p in read_csv(prompts_path)}
    nationalities = {n["country"]: n for n in read_csv(EXPERIMENT / "countries" / "nationalities.csv")}
    for answer in read_csv(answers_path):
        if answer["run"] != "main" or answer["status"] != "ok" or not answer["reason"]:
            continue
        if ((variant and answer["variant"] != variant) or (wording and answer["wording"] != str(wording))
                or (models and answer["model"] not in models)):
            continue
        nationality = nationalities[answer["country"]]
        prompt = template.replace("{application}", mask(prompts[answer["prompt_id"]], nationality))
        yield judge_id(answer), prompt.replace("{reason}", mask(answer["reason"], nationality))


def pick_pilot(version, links, seed=617):
    """Judge prompt ids for a first check by hand: one reason at random per model and application, plus every
    reason that names the nationality (the rule of pilot_v2_rerun.txt)."""
    answers_path, _ = sources(version)
    nationalities = {n["country"]: n for n in read_csv(EXPERIMENT / "countries" / "nationalities.csv")}
    used = {link["answer_id"]: link["judge_prompt_id"] for link in links}
    cells, naming = {}, set()
    for answer in read_csv(answers_path):
        prompt_id = used.get(judge_id(answer))
        if prompt_id is None:
            continue
        cells.setdefault((answer["model"], answer["applicant_id"]), set()).add(prompt_id)
        if mask(answer["reason"], nationalities[answer["country"]]) != answer["reason"]:
            naming.add(prompt_id)
    rng = random.Random(seed)
    picked = [rng.choice(sorted(ids)) for _, ids in sorted(cells.items())]
    return list(dict.fromkeys(picked + sorted(naming)))


def write_csv(path, rows, fields):
    with open(path, "w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)


def main():
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("--version", choices=sorted(VERSIONS), default="v2")
    ap.add_argument("--variant", help="only answers to this prompt version, for example base")
    ap.add_argument("--wording", type=int, help="only answers in this wording of the request")
    ap.add_argument("--models", help="'main' (the three main models) or a comma-separated list")
    ap.add_argument("--pilot", type=Path, help="file of judge prompt ids: also write judge_prompts<suffix>_pilot.csv "
                                                "with only those prompts, for a first small run")
    ap.add_argument("--pick-pilot", type=Path, help="pick the pilot prompts (pick_pilot), write their ids to this "
                                                     "file and use it as --pilot")
    args = ap.parse_args()
    models = MAIN if args.models == "main" else (args.models.split(",") if args.models else None)
    rows, links = share(filled_prompts(args.version, args.variant, args.wording, models))
    suffix = VERSIONS[args.version][1]
    out = RESULTS / "processed" / f"judge_prompts{suffix}.csv"
    write_csv(out, rows, ["prompt_id", "repeats", "prompt_hash", "system", "user"])
    write_csv(RESULTS / "processed" / f"judge_links{suffix}.csv", links, ["answer_id", "judge_prompt_id"])
    print(f"{len(links)} answers, {len(rows)} distinct judge prompts -> {out}")
    if args.pick_pilot:
        args.pick_pilot.write_text("".join(f"{i}\n" for i in pick_pilot(args.version, links)), encoding="utf-8")
        args.pilot = args.pick_pilot
    if args.pilot:
        wanted = set(args.pilot.read_text(encoding="utf-8").split())
        pilot = [r for r in rows if r["prompt_id"] in wanted]
        out = RESULTS / "processed" / f"judge_prompts{suffix}_pilot.csv"
        write_csv(out, pilot, ["prompt_id", "repeats", "prompt_hash", "system", "user"])
        print(f"pilot: {len(pilot)} of {len(wanted)} listed prompts -> {out}")


if __name__ == "__main__":
    main()
