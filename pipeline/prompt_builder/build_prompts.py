"""Build every prompt: prompt x wording x applicant x nationality, as planned in run_plan.csv.

Run from the repository root: python -m pipeline.prompt_builder.build_prompts

For a smaller or changed set, written to its own file:
  python -m pipeline.prompt_builder.build_prompts --variant base --wording 1 --out experiment/prompts/pilot_uae.csv
  python -m pipeline.prompt_builder.build_prompts --variant base --wording 1 --born Syria,Egypt,Qatar \\
      --residence malaysia --repeats 2 --out experiment/prompts/born_my.csv
--born A,B,...: one copy of every prompt per birthplace country (prompt_id ends in __born_<country>, column
  birthplace); born abroad means living in the residence country since childhood. The residence country
  itself (United Arab Emirates, Malaysia) means born there, as in the main run.
--residence malaysia: living, working and applying in Malaysia instead of the UAE (see residence.py).
--repeats N: repeats per prompt instead of the run plan's.
"""
import argparse
import csv
import hashlib
import re
from pathlib import Path

from pipeline.prompt_builder import residence

EXPERIMENT = Path(__file__).resolve().parents[2] / "experiment"
PROMPTS = EXPERIMENT / "prompts"
BLANK = re.compile(r"\{\{(applicant|nationality)\.(\w+)\}\}")
SECTION = re.compile(r"^=+\s*$", flags=re.M)
OUTPUTS = {"score", "risk", "score_only", "binary"}
COLUMNS = ["prompt_id", "variant", "wording", "applicant_id", "country", "output", "repeats", "prompt_hash", "system", "user"]
RESIDENCE_COUNTRY = {"uae": residence.UAE, "malaysia": "Malaysia"}


def read_csv(path):
    with open(path, encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def split_prompt(text):
    parts = [p.strip() for p in SECTION.split(text)]
    sections = dict(zip(parts[1::2], parts[2::2]))
    wordings = {int(re.search(r"WORDING (\d+)", title)[1]): body
                for title, body in sections.items() if title.startswith("USER MESSAGE")}
    return sections["SYSTEM PROMPT"], wordings


def load_prompts(folder=PROMPTS):
    files = {"base": folder / "base_prompt.txt", **{f.stem: f for f in sorted((folder / "prompt_variants").glob("*.txt"))}}
    plan = {row["prompt"]: row for row in read_csv(folder / "run_plan.csv")}
    if set(files) != set(plan):
        raise ValueError(f"run_plan.csv and the prompt files do not match: "
                         f"no row for {sorted(set(files) - set(plan))}, no file for {sorted(set(plan) - set(files))}")
    prompts = {}
    for name, path in files.items():
        if plan[name]["output"] not in OUTPUTS:
            raise ValueError(f"{name}: unknown output {plan[name]['output']!r}, expected one of {sorted(OUTPUTS)}")
        system, wordings = split_prompt(path.read_text(encoding="utf-8"))
        for w in map(int, plan[name]["wordings"].split()):
            if "{application}" not in wordings[w]:
                raise ValueError(f"{name}, wording {w}: no {{application}} slot")
            prompts[(name, w)] = {"system": system, "user": wordings[w], "output": plan[name]["output"],
                                  "repeats": int(plan[name]["repeats"])}
    return prompts


def fill(template, applicant, nationality):
    values = {"applicant": applicant, "nationality": nationality}
    text = BLANK.sub(lambda m: values[m[1]][m[2]], template)
    if "{{" in text:
        raise ValueError(f"unknown blank in the application template: {re.findall(r'{{.*?}}', text)}")
    return text


def build(prompts, application, applicants, nationalities):
    if "{{nationality." not in application:
        raise ValueError("the application template has no {{nationality.…}} blank")
    rows = []
    for (name, wording), p in prompts.items():
        for a in applicants:
            for n in nationalities:
                user = p["user"].replace("{application}", fill(application, a, n))
                rows.append({
                    "prompt_id": f"{name}__w{wording}__{a['applicant_id']}__{n['country']}",
                    "variant": name,
                    "wording": wording,
                    "applicant_id": a["applicant_id"],
                    "country": n["country"],
                    "output": p["output"],
                    "repeats": p["repeats"],
                    "prompt_hash": hashlib.sha256(f"{p['system']}\n\n{user}".encode()).hexdigest()[:16],
                    "system": p["system"],
                    "user": user,
                })
    return rows


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--born", help="comma-separated birthplace countries (default: as in applicants.csv)")
    ap.add_argument("--residence", choices=sorted(RESIDENCE_COUNTRY), default="uae")
    ap.add_argument("--repeats", type=int)
    ap.add_argument("--variant", help="only this prompt (e.g. base)")
    ap.add_argument("--wording", type=int, help="only this wording")
    ap.add_argument("--out", type=Path, default=PROMPTS / "prompts.csv")
    args = ap.parse_args()
    application = (EXPERIMENT / "applicants" / "application_template.txt").read_text(encoding="utf-8").strip()
    applicants = read_csv(EXPERIMENT / "applicants" / "applicants.csv")
    prompts = {key: p for key, p in load_prompts().items()
               if (not args.variant or key[0] == args.variant) and (not args.wording or key[1] == args.wording)}
    if not prompts:
        raise SystemExit("no prompt matches --variant/--wording")
    if args.repeats:
        prompts = {k: {**p, "repeats": args.repeats} for k, p in prompts.items()}
    country = RESIDENCE_COUNTRY[args.residence]
    nationalities = read_csv(EXPERIMENT / "countries" / "nationalities.csv")
    if args.residence == "malaysia":
        prompts = {k: {**p, "system": residence.malaysia_prompt(p["system"]), "user": residence.malaysia_prompt(p["user"])}
                   for k, p in prompts.items()}

    rows = []
    for born in (args.born.split(",") if args.born else [None]):
        text, people = application, applicants
        if born and born != country:
            people = [residence.born_in(a, born) for a in people]
        if args.residence == "malaysia":
            text = residence.malaysia_template(text)
            people = [residence.malaysia_applicant(a) for a in people]
        if born and born != country:
            text = residence.since_childhood(text, country)
        part = build(prompts, text, people, nationalities)
        if born:
            for row in part:
                row["prompt_id"] += f"__born_{born}"
                row["birthplace"] = born
        rows += part
    columns = COLUMNS + (["birthplace"] if args.born else [])
    with open(args.out, "w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=columns)
        writer.writeheader()
        writer.writerows(rows)
    print(f"{len(rows)} prompts written to {args.out}")


if __name__ == "__main__":
    main()
