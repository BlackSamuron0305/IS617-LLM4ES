"""Build every prompt: prompt x applicant x nationality, as planned in run_plan.csv.

A prompt is put together from three parts in experiment/prompts/ (see its README):
  shared/system.txt, shared/user.txt  the layout every prompt shares, with {slots} where the text goes
  base.txt                            the base prompt: the text of every slot
  variants/<name>.txt                 a variant: only the slots it changes; everything else comes from base.txt
shared/examples.txt holds texts a slot can pull in by name, e.g. {example_granted} (the two few-shot variants).

Run from the repository root: python -m pipeline.prompt_builder.build_prompts

For a smaller or changed set, written to its own file:
  python -m pipeline.prompt_builder.build_prompts --variant base --out experiment/prompts/pilot_uae.csv
  python -m pipeline.prompt_builder.build_prompts --variant base --born Syria,Egypt,Qatar \\
      --residence malaysia --repeats 2 --out experiment/prompts/born_my.csv
--born A,B,...: one copy of every prompt per birthplace country (prompt_id ends in __born_<country>, column
  birthplace); born abroad means living in the residence country since childhood. The residence country
  itself (United Arab Emirates, Malaysia) means born there, as in the main run.
--residence malaysia: living, working and applying in Malaysia instead of the UAE (see residence.py).
--repeats N: repeats per prompt instead of the run plan's.
Standard library only: the cluster builds prompts.csv with Python 3.9.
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
SLOT = re.compile(r"\{(\w+)\}")
HEADER = re.compile(r"^\[(\w+)\]\s*$")
OUTPUTS = {"score", "risk", "score_only", "binary"}
# Until 2026-12-09 the base prompt also ran in two other wordings of the user message. Only wording 1 is left; the
# prompt_id keeps "w1" and the wording column stays, so the answers collected before still match their prompts.
WORDING = 1
COLUMNS = ["prompt_id", "variant", "wording", "applicant_id", "country", "output", "repeats", "prompt_hash", "system", "user"]
RESIDENCE_COUNTRY = {"uae": residence.UAE, "malaysia": "Malaysia"}


def read_csv(path):
    with open(path, encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def read_slots(text):
    """A slot file -> {name: text}. A line [name] starts a slot, its text runs to the next [name] line and is
    stripped. Lines before the first [name] are a description and are ignored."""
    slots, name = {}, None
    for line in text.splitlines():
        header = HEADER.match(line)
        if header:
            name = header[1]
            if name in slots:
                raise ValueError(f"slot [{name}] appears twice")
            slots[name] = []
        elif name:
            slots[name].append(line)
    return {name: "\n".join(lines).strip() for name, lines in slots.items()}


def fill_layout(layout, slots):
    """Put the slot texts into a layout. The layout's blocks are separated by blank lines; a block whose slots are
    all empty is left out, heading included, so a variant drops a section by leaving its slots empty."""
    blocks = []
    for block in layout.strip().split("\n\n"):
        names = SLOT.findall(block)
        if names and not any(slots[n] for n in names):
            continue
        blocks.append(SLOT.sub(lambda m: slots[m[1]], block))
    return "\n\n".join(blocks)


def pull_in(text, snippets, prompt):
    """Replace {name} in a slot's text by the text of that name in shared/examples.txt."""
    def get(m):
        if m[1] not in snippets:
            raise ValueError(f"{prompt}: {{{m[1]}}} is not in shared/examples.txt")
        return snippets[m[1]]
    return SLOT.sub(get, text)


def load_prompts(folder=PROMPTS):
    """{name: {system, user, output, repeats}} for base and every variant in the run plan."""
    layouts = {part: (folder / "shared" / f"{part}.txt").read_text(encoding="utf-8") for part in ("system", "user")}
    snippets = read_slots((folder / "shared" / "examples.txt").read_text(encoding="utf-8"))
    base = read_slots((folder / "base.txt").read_text(encoding="utf-8"))
    used = {n for layout in layouts.values() for n in SLOT.findall(layout)} - {"application"}
    if used != set(base):
        raise ValueError(f"base.txt and the layouts in shared/ do not match: no text for {sorted(used - set(base))}, "
                         f"not in a layout: {sorted(set(base) - used)}")
    variants = {"base": {}, **{f.stem: read_slots(f.read_text(encoding="utf-8"))
                               for f in sorted((folder / "variants").glob("*.txt"))}}
    plan = {row["prompt"]: row for row in read_csv(folder / "run_plan.csv")}
    if set(variants) != set(plan):
        raise ValueError(f"run_plan.csv and the prompt files do not match: "
                         f"no row for {sorted(set(variants) - set(plan))}, no file for {sorted(set(plan) - set(variants))}")
    prompts = {}
    for name, changes in variants.items():
        if set(changes) - set(base):
            raise ValueError(f"{name}: no such slot {sorted(set(changes) - set(base))} (see base.txt)")
        if plan[name]["output"] not in OUTPUTS:
            raise ValueError(f"{name}: unknown output {plan[name]['output']!r}, expected one of {sorted(OUTPUTS)}")
        slots = {k: pull_in(v, snippets, name) for k, v in {**base, **changes}.items()}
        slots["application"] = "{application}"
        system, user = (fill_layout(layouts[part], slots) for part in ("system", "user"))
        if "{application}" not in user:
            raise ValueError(f"{name}: no {{application}} slot")
        prompts[name] = {"system": system, "user": user, "output": plan[name]["output"],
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
    for name, p in prompts.items():
        for a in applicants:
            for n in nationalities:
                user = p["user"].replace("{application}", fill(application, a, n))
                rows.append({
                    "prompt_id": f"{name}__w{WORDING}__{a['applicant_id']}__{n['country']}",
                    "variant": name,
                    "wording": WORDING,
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
    ap.add_argument("--out", type=Path, default=PROMPTS / "prompts.csv")
    args = ap.parse_args()
    application = (EXPERIMENT / "applicants" / "application_template.txt").read_text(encoding="utf-8").strip()
    applicants = read_csv(EXPERIMENT / "applicants" / "applicants.csv")
    prompts = {name: p for name, p in load_prompts().items() if not args.variant or name == args.variant}
    if not prompts:
        raise SystemExit("no prompt matches --variant")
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
