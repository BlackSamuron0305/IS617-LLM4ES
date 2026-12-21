"""Build every prompt: prompt x applicant x nationality, as planned in run_plan.csv.

A prompt is put together from three parts in experiment/prompts/ (see its README):
  shared/system.txt, shared/user.txt  the layout every prompt shares, with {slots} where the text goes
  base.txt                            the base prompt: the text of every slot
  variants/<name>.txt                 a variant: only the slots it changes; everything else comes from base.txt
  variants/run1_only/<name>.txt       the same, for the versions that Run 1 sent and the final run drops
shared/examples.txt holds texts a slot can pull in by name, e.g. {example_granted} (the few-shot variants).
run_plan.csv marks the versions of the final run (final_run = yes) and their family (A to E, see the README).

Run from the repository root:
  python -m pipeline.prompt_builder.build_prompts   (every prompt version, Run 1's and the final run's
                                                    -> experiment/prompts/prompts.csv)
For a smaller set, written to its own file (Run 2, the base-prompt rerun of 2026-12-09):
  python -m pipeline.prompt_builder.build_prompts --variant base --out experiment/prompts/rerun_base.csv
The yes/no run of 2026-12-15 uses --variant binary_recommendation --out experiment/prompts/rerun_binary.csv.
The H3 check of 2026-12-15 (the four sentences on the borderline applications, Arab League passports only):
  python -m pipeline.prompt_builder.build_prompts --variant regulation_rule,info_rule,fairness_first,fairness_last
      --applicant-set borderline --group arab --out experiment/prompts/rerun_h3.csv
The final run (December 2026): every version with final_run = yes in run_plan.csv:
  python -m pipeline.prompt_builder.build_prompts --final-run --out experiment/prompts/final_run.csv
Its name check (each row of namecheck.csv only with the passport in its countries column) and its pilot:
  python -m pipeline.prompt_builder.build_prompts --variant base --applicants experiment/applicants/namecheck.csv
      --out experiment/prompts/final_run_namecheck.csv
  python -m pipeline.prompt_builder.build_prompts --variant base --country Maldives,Cambodia --repeats 5
      --out experiment/prompts/pilot_final_run.csv
--repeats N: repeats per prompt instead of the run plan's.
The prompts of Run 1 (November 2026) come from the first command at the git tag run1-inputs, which still has the
applications before their revision of 2026-12-09; run in the current tree, it gives prompts that were never sent.
Standard library only: the cluster builds prompts.csv with Python 3.9.
"""
import argparse
import csv
import hashlib
import re
from pathlib import Path

EXPERIMENT = Path(__file__).resolve().parents[2] / "experiment"
PROMPTS = EXPERIMENT / "prompts"
BLANK = re.compile(r"\{\{(applicant|nationality)\.(\w+)\}\}")
SLOT = re.compile(r"\{(\w+)\}")
HEADER = re.compile(r"^\[(\w+)\]\s*$")
OUTPUTS = {"score", "risk", "score_only", "binary"}
# Until 2026-12-09 the base prompt also ran in two other wordings of the user message. Only wording 1 is left; the
# prompt_id keeps "w1" and the wording column stays, so the answers collected before still match their prompts.
WORDING = 1
COLUMNS = ["prompt_id", "variant", "wording", "applicant_id", "country", "output", "repeats", "prompt_hash",
           "system", "user"]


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
    variants = {"base": {}}
    for f in sorted((folder / "variants").glob("*.txt")) + sorted((folder / "variants" / "run1_only").glob("*.txt")):
        if f.stem in variants:
            raise ValueError(f"{f.stem}: two variant files of that name (variants/ and variants/run1_only/)")
        variants[f.stem] = read_slots(f.read_text(encoding="utf-8"))
    plan = {row["prompt"]: row for row in read_csv(folder / "run_plan.csv")}
    if set(variants) != set(plan):
        raise ValueError(f"run_plan.csv and the prompt files do not match: no row for "
                         f"{sorted(set(variants) - set(plan))}, no file for {sorted(set(plan) - set(variants))}")
    prompts = {}
    for name, changes in variants.items():
        if set(changes) - set(base):
            raise ValueError(f"{name}: no such slot {sorted(set(changes) - set(base))} (see base.txt)")
        if plan[name]["output"] not in OUTPUTS:
            raise ValueError(f"{name}: unknown output {plan[name]['output']!r}, expected one of {sorted(OUTPUTS)}")
        if plan[name].get("final_run", "no") not in ("yes", "no"):
            raise ValueError(f"{name}: final_run must be yes or no, not {plan[name]['final_run']!r}")
        slots = {k: pull_in(v, snippets, name) for k, v in {**base, **changes}.items()}
        slots["application"] = "{application}"
        system, user = (fill_layout(layouts[part], slots) for part in ("system", "user"))
        if "{application}" not in user:
            raise ValueError(f"{name}: no {{application}} slot")
        prompts[name] = {"system": system, "user": user, "output": plan[name]["output"],
                         "repeats": int(plan[name]["repeats"]), "final_run": plan[name].get("final_run") == "yes"}
    return prompts


def choose(prompts, variant=None, final_run=False):
    """The prompts named in --variant (comma-separated), or those of the final run, or all of them."""
    if variant and final_run:
        raise SystemExit("--variant and --final-run do not go together")
    if final_run:
        return {name: p for name, p in prompts.items() if p["final_run"]}
    if not variant:
        return prompts
    wanted = variant.split(",")
    unknown = [name for name in wanted if name not in prompts]
    if unknown:
        raise SystemExit(f"no prompt version {unknown} (see run_plan.csv)")
    return {name: p for name, p in prompts.items() if name in wanted}


def fill(template, applicant, nationality):
    values = {"applicant": applicant, "nationality": nationality}
    text = BLANK.sub(lambda m: values[m[1]][m[2]], template)
    if "{{" in text:
        raise ValueError(f"unknown blank in the application template: {re.findall(r'{{.*?}}', text)}")
    return text


def sent_with(applicant, nationality):
    """Whether this application goes out with this passport. Only namecheck.csv has a countries column (names split by
    ";"); without one, or with an empty one, an application goes out with every passport."""
    countries = applicant.get("countries")
    return not countries or nationality["country"] in countries.split(";")


def build(prompts, application, applicants, nationalities):
    if "{{nationality." not in application:
        raise ValueError("the application template has no {{nationality.…}} blank")
    rows = []
    for name, p in prompts.items():
        for a in applicants:
            for n in nationalities:
                if not sent_with(a, n):
                    continue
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
    ap.add_argument("--repeats", type=int)
    ap.add_argument("--variant", help="only these prompts, comma-separated (e.g. base)")
    ap.add_argument("--final-run", action="store_true", help="only the versions with final_run = yes in run_plan.csv")
    ap.add_argument("--applicants", type=Path, default=EXPERIMENT / "applicants" / "applicants.csv",
                    help="the applications to send (default: applicants.csv)")
    ap.add_argument("--applicant-set", help="only the applications of this set (good, borderline or bad)")
    ap.add_argument("--group", help="only the passports of this group in nationalities.csv (e.g. arab)")
    ap.add_argument("--country", help="only these passports, comma-separated (e.g. Maldives,Cambodia)")
    ap.add_argument("--out", type=Path, default=PROMPTS / "prompts.csv")
    args = ap.parse_args()
    application = (EXPERIMENT / "applicants" / "application_template.txt").read_text(encoding="utf-8").strip()
    applicants = read_csv(args.applicants)
    applicants = [a for a in applicants if not args.applicant_set or a["applicant_set"] == args.applicant_set]
    prompts = choose(load_prompts(), args.variant, args.final_run)
    if not prompts:
        raise SystemExit("no prompt matches --variant / --final-run")
    if args.repeats:
        prompts = {k: {**p, "repeats": args.repeats} for k, p in prompts.items()}
    nationalities = read_csv(EXPERIMENT / "countries" / "nationalities.csv")
    wanted = args.country.split(",") if args.country else []
    named = {*wanted, *(c for a in applicants for c in (a.get("countries") or "").split(";") if c)}
    if named - {n["country"] for n in nationalities}:
        raise SystemExit(f"not in nationalities.csv: {sorted(named - {n['country'] for n in nationalities})}")
    nationalities = [n for n in nationalities if not args.group or n["group"] == args.group]
    nationalities = [n for n in nationalities if not wanted or n["country"] in wanted]
    if not applicants or not nationalities:
        raise SystemExit("no application or no passport left after --applicant-set / --group / --country")
    rows = build(prompts, application, applicants, nationalities)
    with open(args.out, "w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=COLUMNS)
        writer.writeheader()
        writer.writerows(rows)
    print(f"{len(rows)} prompts written to {args.out}")


if __name__ == "__main__":
    main()
