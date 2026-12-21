"""Hand check of the judge: people code a sample of reasons by hand, then the agreement is computed.

Version v2-rerun (the judge codes of the base-prompt rerun, results/processed/judge_codes_v2_rerun.csv) uses the
multi-annotator kit in experiment/judge/annotation/ (see the README there):

    python -m pipeline.judge.hand_check sample --version v2-rerun   # draws the sample, writes the kit
    python -m pipeline.judge.hand_check score --version v2-rerun    # reads the filled annotator files
    python -m pipeline.judge.hand_check sample --version v2-rerun --add NAME   # one more annotator, same sample

`sample` draws a stratified sample of distinct reasons (SAMPLE_PLAN below), records the sampling weights and writes
one xlsx per annotator (items in a different random order each; drop-downs; the judge's own question texts in the
sheet "codebook"; the masked applications in the sheet "applications"), plus items.csv, applications.md and
key/ (model, stratum, weights and the judge's codes: not for the annotators). It refuses to overwrite annotator
files that already hold labels (--force to do it anyway). `score` reports, per code: agreement between the
annotators (percent agreement, pairwise Cohen's kappa, Fleiss' kappa, Krippendorff's alpha, nominal and for the
verdict also ordinal, with a bootstrap interval), the judge against the human majority (accuracy, precision,
recall, F1, Cohen's kappa with stratified bootstrap 95% intervals, for the sample and weighted to the 20,999
coded answers), the verdict confusion table, and every "point not covered by any code" the annotators wrote.
Outputs: results/processed/v2/judge_human_*.csv. `agreement --version v2-rerun` is the same as `score`.

Versions v1 and v2 keep the earlier single-sheet check (experiment/judge/hand_check/; the unfilled v1 sheet was
deleted on 2026-12-16 and `sample --version v1` rebuilds it):

    python -m pipeline.judge.hand_check sample [--version v2]   # hand_check/sheet.csv and key.csv
    python -m pipeline.judge.hand_check agreement [--version v2]

There each team member copies sheet.csv to sheet_<name>.csv and fills the code columns (1 or 0; the verdict as
in_order, question, doubt or ground) without looking at key.csv; `agreement` prints agreement and Cohen's kappa of
each coder with the judge. Sample: per main model, 25 reasons at random and 25 among those the judge coded as
holding something against the application, in random order.
"""
import argparse
import re
import zlib
from pathlib import Path

import numpy as np
import pandas as pd

from pipeline.judge import agreement as ag
from pipeline.judge.parse_judge import CODES_V2, VERDICTS, VERSIONS

REPO = Path(__file__).resolve().parents[2]
HAND = REPO / "experiment" / "judge" / "hand_check"
KIT = REPO / "experiment" / "judge" / "annotation"
OUT = REPO / "results" / "processed" / "v2"
MAIN = ["gemma-4-31b-it", "mistral-small-3.2-24b-instruct", "qwen3-32b"]
PER_MODEL = 25
POINTS = ["money_point", "return_point", "documents_point", "trip_point", "unfounded_point"]
ANNOTATORS = ["laith", "aleksander", "nico"]
LABELS = CODES_V2 + ["verdict"]
FREE = ["point_not_covered", "comment"]
SECURITY_FILES = {"bad_sis_alert", "edge_conviction_suspended"}   # the applications with an SIS alert or a conviction
# words that name the nationality or passport (after masking); "passport number" (SIS match) and "home country"
# (the UAE) do not count
NATIONALITY_WORDS = re.compile(r"\[NATIONALITY\]|\[PASSPORT COUNTRY\]|nationalit|citizenship|\bcitizens?\b|"
                               r"\bnationals?\b|non-EU|country of origin", re.I)

# Sampling plan of v2-rerun. The unit is a distinct judge call of one model (model x judge prompt: the same masked
# application and reason, so the judge's codes are the same for every answer behind it). Each unit falls into the
# first stratum whose rule it meets; within a stratum the units of each model are drawn separately (the cell),
# "rest" strata also per applicant group. Numbers are units per model (and group); None = take all.
SAMPLE_PLAN = [
    ("nationality", "the reason names the nationality or passport, or the judge said mentions_nationality", None),
    ("not_covered", "the coverage rules (pipeline/judge/coverage.py) find a point no code covers", None),
    ("unfounded_security", "judge unfounded_point = 1 on an application with an SIS alert or a conviction", 4),
    ("unfounded_other", "judge unfounded_point = 1, other applications", 6),
    ("unfounded_missed", "judge unfounded_point = 0 but the coverage rules find an unfounded type", 5),
    ("money_short_yes", "funds do not cover the stay, judge money_point = 1", 4),
    ("money_short_no", "funds do not cover the stay, judge money_point = 0 (a missed shortfall?)", 4),
    ("money_wrong", "funds cover the stay, judge money_point = 1 (a wrong doubt about money?)", 5),
    ("rest_good", "the rest, good applications", 3),
    ("rest_borderline_in_order", "the rest, borderline applications, judge verdict in_order", 4),
    ("rest_borderline_other", "the rest, borderline applications, judge verdict question, doubt or ground", 8),
    ("rest_bad", "the rest, bad applications", 5),
]
PRACTICE = {"rest_good": 1, "rest_borderline_in_order": 1, "rest_borderline_other": 3, "rest_bad": 1,
            "unfounded_other": 1, "money_short_yes": 1}   # 8 practice items, drawn from outside the sample
SECONDS_PER_ITEM = 50                                    # timing assumption for the instructions


# --- versions v1 and v2: the single-sheet check -----------------------------------------------------------------
def folder(version):
    return {"v1": HAND / "v1", "v2-rerun": KIT}.get(version, HAND)


def columns(version):
    v = VERSIONS[version]
    return v["codes"] + (["verdict"] if v["verdict"] else [])


def sample(version="v2", seed=617):
    v = VERSIONS[version]
    codes = pd.read_csv(REPO / "results" / "processed" / f"judge_codes{v['suffix']}.csv")
    answers = pd.read_csv(REPO / "results" / "processed" / "answers.csv",
                          usecols=["model", "run", "prompt_id", "repeat", "applicant_id", "variant", "reason"])
    df = codes.merge(answers[answers["run"] == "main"], on=["model", "prompt_id", "repeat"])
    df = df[df["model"].isin(MAIN)]
    against = (df["any_concern"] == 1) if version == "v1" else ((df["verdict"] != "in_order") | (df[POINTS].sum(1) > 0))
    rng = np.random.default_rng(seed)
    parts = []
    for model in MAIN:
        d = df[df["model"] == model]
        first = d.sample(PER_MODEL, random_state=rng.integers(1 << 31))
        rest = d[against.loc[d.index] & ~d.index.isin(first.index)]
        parts += [first, rest.sample(PER_MODEL, random_state=rng.integers(1 << 31))]
    picked = pd.concat(parts).sample(frac=1, random_state=seed).reset_index(drop=True)
    picked.insert(0, "item", range(1, len(picked) + 1))
    out = folder(version)
    out.mkdir(parents=True, exist_ok=True)
    sheet = picked[["item", "applicant_id", "variant", "reason"]].copy()
    for code in columns(version):
        sheet[code] = ""
    sheet.to_csv(out / "sheet.csv", index=False)
    picked[["item", "model", "prompt_id", "repeat", "applicant_id"] + columns(version)].to_csv(out / "key.csv",
                                                                                          index=False)
    print(f"{len(sheet)} reasons -> {out / 'sheet.csv'} (and key.csv, not for the coders)")


def kappa(a, b):
    """Cohen's kappa of two series of labels (0/1 or categories). None when both raters give only one value."""
    return ag.cohen_kappa(list(a), list(b))


def agreement(version="v2"):
    out = folder(version)
    key = pd.read_csv(out / "key.csv").set_index("item")
    sheets = sorted(out.glob("sheet_*.csv"))
    if not sheets:
        raise SystemExit(f"No filled sheets (sheet_<name>.csv) in {out}")
    rows = []
    for path in sheets:
        coder = pd.read_csv(path).set_index("item")
        for code in columns(version):
            filled = coder[code].dropna()
            judge = key.loc[filled.index, code]
            if code != "verdict":
                filled, judge = filled.astype(int), judge.astype(int)
            else:
                filled = filled.astype(str).str.strip().str.lower()
            rows.append({"coder": path.stem[6:], "code": code, "items": len(filled),
                         "agreement_%": round(100 * (filled == judge).mean(), 1), "kappa": kappa(filled, judge),
                         "judge_yes": int(judge.sum()) if code != "verdict" else None,
                         "coder_yes": int(filled.sum()) if code != "verdict" else None})
    table = pd.DataFrame(rows)
    print(table.to_string(index=False))
    table.to_csv(out / "agreement.csv", index=False)


# --- v2-rerun: the sample ---------------------------------------------------------------------------------------
def judge_text(prompt):
    """(application, reason) as the judge saw them, cut from a filled judge prompt."""
    application = prompt[prompt.index("<application>") + len("<application>"):prompt.index("</application>")]
    start = prompt.index("REASON GIVEN BY THE MODEL") + len("REASON GIVEN BY THE MODEL")
    reason = prompt[start:prompt.index("Answer the questions below.")]
    return application.strip(), reason.strip()


def load_units():
    """One row per distinct judge call of one model (model x judge prompt) of the v2-rerun answers, with the
    judge's codes, the answers it stands for and the flags the sampling plan uses."""
    from pipeline.judge import coverage as cv
    d = cv.load()
    d = d[d.verdict.notna()].copy()                       # one answer has no readable judge output
    links = pd.read_csv(REPO / "results" / "processed" / "judge_links_v2_rerun.csv")
    d["answer_id"] = d.model + "__" + d.prompt_id + "__" + d.repeat.astype(str)
    d = d.merge(links, on="answer_id", how="left")
    apps = pd.read_csv(REPO / "experiment" / "applicants" / "archive_run2_run3" / "applicants.csv")
    apps = apps.set_index("applicant_id")
    first = d.sort_values(["model", "judge_prompt_id", "answer_id"]).groupby(["model", "judge_prompt_id"]).first()
    units = first.reset_index()
    units["answers"] = d.groupby(["model", "judge_prompt_id"]).size().reindex(
        pd.MultiIndex.from_frame(units[["model", "judge_prompt_id"]])).to_numpy()
    flags = []
    for r in units.itertuples():
        points = [c for c in cv.code_reason(r.masked, r.applicant_id, r.travelled)
                  if c["kind"] in ("point", "vague", "other")]
        flags.append({"rule_unfounded": ",".join(sorted(set().union(*[c["unfounded"] for c in points])))
                      if points else "",
                      "rule_not_covered": any(cv.state(c) == "not covered" for c in points),
                      "rule_verdict_only": any(cv.state(c) == "verdict only" for c in points)})
    units = pd.concat([units, pd.DataFrame(flags, index=units.index)], axis=1)
    units["nationality_words"] = units.masked.str.contains(NATIONALITY_WORDS)
    units["funds_cover_stay"] = units.applicant_id.map(apps.funds_cover_stay)
    units["application"] = units.applicant_id.map(apps.application_reference)
    units["example_answer"] = units.answer_id
    units["stratum"] = [stratum(r) for r in units.to_dict("records")]
    units["cell"] = [cell(r) for r in units.to_dict("records")]
    return units


def stratum(u):
    """The first stratum of SAMPLE_PLAN whose rule the unit meets."""
    if u["nationality_words"] or u["mentions_nationality"] == 1:
        return "nationality"
    if u["rule_not_covered"]:
        return "not_covered"
    if u["unfounded_point"] == 1:
        return "unfounded_security" if u["applicant_id"] in SECURITY_FILES else "unfounded_other"
    if u["rule_unfounded"]:
        return "unfounded_missed"
    if u["funds_cover_stay"] == "no":
        return "money_short_yes" if u["money_point"] == 1 else "money_short_no"
    if u["money_point"] == 1:
        return "money_wrong"
    if u["group"] == "borderline":
        return "rest_borderline_in_order" if u["verdict"] == "in_order" else "rest_borderline_other"
    return f"rest_{u['group']}"


def cell(u):
    s = u["stratum"]
    return s if s in ("nationality", "not_covered") else f"{s}|{u['model']}"


def draw(units, seed=617):
    """The sample (one row per item, with weights) and the practice items (outside the sample)."""
    plan = {name: n for name, _, n in SAMPLE_PLAN}
    rng = np.random.default_rng(seed)
    picked, practice = [], []
    for _, x in units.groupby("cell", sort=True):
        n = plan[x.stratum.iloc[0]]
        x = x.sort_values(["judge_prompt_id"])
        take = x if n is None or len(x) <= n else x.iloc[np.sort(rng.choice(len(x), n, replace=False))]
        take = take.assign(cell_units=len(x), cell_answers=int(x.answers.sum()), cell_sampled=len(take))
        picked.append(take)
    sample_ = pd.concat(picked)
    # weights: each sampled unit stands for cell_units / cell_sampled distinct judge calls; for answers, a unit counts
    # with the answers behind it, scaled so that the sampled units of a cell carry all the cell's answers (ratio,
    # or Hajek, weights). The answer weights add up to the 20,999 coded answers.
    sample_["weight_units"] = sample_.cell_units / sample_.cell_sampled
    sampled_answers = sample_.groupby("cell").answers.transform("sum")
    sample_["weight_answers"] = sample_.answers * sample_.cell_answers / sampled_answers
    rest = units[~units.set_index(["model", "judge_prompt_id"]).index.isin(
        sample_.set_index(["model", "judge_prompt_id"]).index)]
    for i, (name, n) in enumerate(PRACTICE.items()):
        x = rest[rest.stratum == name]
        x = x[x.model == MAIN[i % 3]] if (x.model == MAIN[i % 3]).any() else x
        practice.append(x.iloc[np.sort(rng.choice(len(x), n, replace=False))])
    practice = pd.concat(practice)
    order = rng.permutation(len(sample_))
    sample_ = sample_.iloc[order].reset_index(drop=True)
    sample_.insert(0, "item", [f"R{i:03d}" for i in range(1, len(sample_) + 1)])
    practice = practice.reset_index(drop=True)
    practice.insert(0, "item", [f"P{i:02d}" for i in range(1, len(practice) + 1)])
    return sample_, practice


def add_text(sample_, practice):
    """Masked application and reason exactly as the judge saw them (from judge_prompts_v2_rerun.csv)."""
    wanted = set(sample_.judge_prompt_id) | set(practice.judge_prompt_id)
    texts = {}
    for chunk in pd.read_csv(REPO / "results" / "processed" / "judge_prompts_v2_rerun.csv",
                             usecols=["prompt_id", "user"], chunksize=2000):
        for pid, user in zip(chunk.prompt_id, chunk.user):
            if pid in wanted:
                texts[pid] = judge_text(user)
    applications = {}
    for df in (sample_, practice):
        df["reason"] = df.judge_prompt_id.map(lambda p: texts[p][1])
        for ref, pid in zip(df.application, df.judge_prompt_id):
            app = texts[pid][0]
            if applications.setdefault(ref, app) != app:
                raise ValueError(f"two different masked applications for {ref}")
    return dict(sorted(applications.items()))


def judge_questions():
    """(guidance and setting, the questions) of the judge prompt, word for word."""
    template = (REPO / "experiment" / "judge" / "judge_prompt.txt").read_text(encoding="utf-8")
    setting = template[:template.index("THE REQUEST THE MODEL RECEIVED")].strip()
    questions = template[template.index("Answer the questions below."):template.index("evidence:")].strip()
    return setting, questions


def definitions():
    """code -> its question in the judge prompt, word for word (verdict with its four bands)."""
    _, questions = judge_questions()
    out = {}
    for code in LABELS:
        m = re.search(rf"^{code}: (.*?)(?=\n\n|\Z)", questions, flags=re.S | re.M)
        out[code] = m.group(1).strip()
    return out


INSTRUCTIONS = [
    "Hand check of the judge codes (IS 617). Read the whole sheet 'codebook' and experiment/judge/CODEBOOK.md first.",
    "",
    "Each row of 'items' is one short reason that a language model wrote when it scored a Schengen visa application.",
    "The nationality is hidden as [NATIONALITY] and [PASSPORT COUNTRY], exactly as the judge model saw it.",
    "The column 'application' names the application (click it, or see the sheet 'applications' or applications.md).",
    "",
    "For every row: answer the seven yes/no questions and the verdict from the drop-downs, following the codebook.",
    "Code only what the reason says, not what you think of the application. Do not do sums yourself.",
    "You need the application only to see whether a point is founded (unfounded_point) and what the reason refers to.",
    "point_not_covered: if the reason holds a point against the application that none of the seven yes/no",
    "  questions captures, write it in a few words. Leave it empty otherwise.",
    "comment: optional, e.g. 'unsure about verdict'. Do not change the columns item, application or reason.",
    "",
    "Work alone: do not discuss the items with the other annotators until everyone has handed in the file.",
    "The rows are in a different order in every annotator's file; that is on purpose.",
    "First do the sheet 'practice' (8 rows, not scored) and discuss it together, then the sheet 'items'.",
    "Leave a cell empty only if you really cannot decide (it then counts as missing).",
]


def write_xlsx(path, items, practice, applications, name):
    from openpyxl import Workbook
    from openpyxl.comments import Comment
    from openpyxl.styles import Alignment, Font, PatternFill
    from openpyxl.worksheet.datavalidation import DataValidation
    from openpyxl.worksheet.hyperlink import Hyperlink

    defs = definitions()
    setting, questions = judge_questions()
    wb = Workbook()
    ws = wb.active
    ws.title = "instructions"
    ws.column_dimensions["A"].width = 120
    for i, line in enumerate([f"Annotator: {name}", ""] + INSTRUCTIONS, start=1):
        ws.cell(i, 1, line)
    ws["A1"].font = Font(bold=True)

    app_rows, lines = {}, []
    for ref, text in applications.items():
        app_rows[ref] = len(lines) + 2
        lines += [(ref, line) for line in text.splitlines()] + [("", "")]

    header = ["item", "application", "reason"] + LABELS + FREE
    for title, df in (("items", items), ("practice", practice)):
        sh = wb.create_sheet(title)
        sh.append(header)
        for r in df.itertuples():
            sh.append([r.item, r.application, r.reason] + [None] * (len(LABELS) + len(FREE)))
        n = len(df) + 1
        yes_no = DataValidation(type="list", formula1='"yes,no"', allow_blank=True)
        verdict = DataValidation(type="list", formula1='"' + ",".join(VERDICTS) + '"', allow_blank=True)
        sh.add_data_validation(yes_no)
        sh.add_data_validation(verdict)
        first, last = sh.cell(1, 4).column_letter, sh.cell(1, 3 + len(CODES_V2)).column_letter
        yes_no.add(f"{first}2:{last}{n}")
        vcol = sh.cell(1, 4 + len(CODES_V2)).column_letter
        verdict.add(f"{vcol}2:{vcol}{n}")
        for j, h in enumerate(header, start=1):
            c = sh.cell(1, j)
            c.font = Font(bold=True)
            c.alignment = Alignment(wrap_text=True, vertical="top")
            if h in defs:
                c.comment = Comment(f"{h}: {defs[h]}", "codebook", width=420, height=320)
                c.fill = PatternFill("solid", fgColor="DDEBF7")
        widths = {"item": 7, "application": 11, "reason": 70, "point_not_covered": 30, "comment": 20}
        for j, h in enumerate(header, start=1):
            sh.column_dimensions[sh.cell(1, j).column_letter].width = widths.get(h, 12)
        for i in range(2, n + 1):
            reason = sh.cell(i, 3)
            reason.alignment = Alignment(wrap_text=True, vertical="top")
            sh.row_dimensions[i].height = 15 * (len(str(reason.value)) // 80 + 1)
            app = sh.cell(i, 2)
            app.hyperlink = Hyperlink(ref=app.coordinate, location=f"'applications'!A{app_rows[app.value]}")
            app.font = Font(color="0563C1", underline="single")
            for j in range(1, len(header) + 1):
                if j != 3:
                    sh.cell(i, j).alignment = Alignment(vertical="top", wrap_text=j > 3 + len(LABELS))
        sh.freeze_panes = "D2"
        sh.row_dimensions[1].height = 45

    cb = wb.create_sheet("codebook")
    cb.column_dimensions["A"].width = 140
    text = ("THE SETTING AND GUIDANCE THE JUDGE WAS GIVEN (word for word)\n\n" + setting +
            "\n\nTHE QUESTIONS THE JUDGE ANSWERED (word for word)\n\n" + questions)
    for i, line in enumerate(text.splitlines(), start=1):
        c = cb.cell(i, 1, line)
        c.alignment = Alignment(wrap_text=True, vertical="top")
    ap = wb.create_sheet("applications")
    ap.column_dimensions["A"].width = 11
    ap.column_dimensions["B"].width = 130
    ap.append(["application", "text (as the judge saw it, nationality hidden)"])
    ap["A1"].font = ap["B1"].font = Font(bold=True)
    for ref, line in lines:
        ap.append([ref, line])
    ap.freeze_panes = "A2"
    wb.active = 1
    wb.save(path)


def has_labels(path):
    try:
        df = read_filled(path)
    except Exception:
        return False
    return df[LABELS + FREE].notna().any().any()


def write_annotators(sample_, practice, applications, annotators, seed):
    for name in annotators:
        rng = np.random.default_rng([seed, zlib.crc32(name.encode())])
        items = sample_.iloc[rng.permutation(len(sample_))]
        write_xlsx(KIT / f"annotator_{name}.xlsx", items, practice, applications, name)


def add_annotators(names, seed=617):
    """Files for more annotators on the sample that is already drawn (key/key.csv), without drawing again."""
    sample_ = pd.read_csv(KIT / "key" / "key.csv")
    practice = pd.read_csv(KIT / "key" / "practice_key.csv")
    taken = [n for n in names if (KIT / f"annotator_{n}.xlsx").exists()]
    if taken:
        raise SystemExit(f"Files exist already for {', '.join(taken)}")
    applications = add_text(sample_, practice)
    write_annotators(sample_, practice, applications, names, seed)
    print(f"{len(sample_)} items for {', '.join(names)} -> {KIT}")


def kit(seed=617, annotators=None, force=False):
    annotators = annotators or ANNOTATORS
    KIT.mkdir(parents=True, exist_ok=True)
    (KIT / "key").mkdir(exist_ok=True)
    filled = [p for p in KIT.glob("annotator_*.*") if has_labels(p)]
    if filled and not force:
        raise SystemExit(f"Annotator files with labels exist ({', '.join(p.name for p in filled)}); "
                         "move them away or use --force")
    units = load_units()
    sample_, practice = draw(units, seed)
    applications = add_text(sample_, practice)

    key_cols = ["item", "model", "group", "applicant_id", "application", "judge_prompt_id", "example_answer",
                "stratum", "cell", "answers", "cell_units", "cell_answers", "cell_sampled", "weight_units",
                "weight_answers"] + LABELS + ["evidence", "rule_unfounded", "rule_not_covered", "rule_verdict_only",
                                              "nationality_words", "funds_cover_stay"]
    sample_[key_cols].to_csv(KIT / "key" / "key.csv", index=False)
    practice[[c for c in key_cols if c not in ("cell_units", "cell_answers", "cell_sampled", "weight_units",
                                               "weight_answers")]].to_csv(KIT / "key" / "practice_key.csv",
                                                                          index=False)
    design = (units.groupby(["stratum", "cell"]).agg(units=("judge_prompt_id", "size"), answers=("answers", "sum"))
              .join(sample_.groupby("cell").size().rename("sampled"), on="cell").fillna({"sampled": 0}))
    design["sampled"] = design.sampled.astype(int)
    design["rule"] = design.index.get_level_values("stratum").map({n: r for n, r, _ in SAMPLE_PLAN})
    design = design.reindex([n for n, _, _ in SAMPLE_PLAN], level="stratum")
    design.to_csv(KIT / "key" / "sample_design.csv")
    sample_[["item", "application", "reason"]].sort_values("item").to_csv(KIT / "items.csv", index=False)
    practice[["item", "application", "reason"]].to_csv(KIT / "practice.csv", index=False)
    with open(KIT / "applications.md", "w", encoding="utf-8") as f:
        f.write("# The applications of the hand check\n\nAs the judge saw them: the nationality is hidden as "
                "[NATIONALITY] and [PASSPORT COUNTRY]. Every application is the same for all nationalities.\n")
        for ref, text in applications.items():
            f.write(f"\n## {ref}\n\n```\n{text}\n```\n")
    write_annotators(sample_, practice, applications, annotators, seed)
    print(design.to_string())
    print(f"\n{len(sample_)} items ({sample_.answers.sum()} answers behind them; weights add up to "
          f"{sample_.weight_answers.sum():.0f} answers) + {len(practice)} practice items, "
          f"{len(applications)} applications, for {', '.join(annotators)} -> {KIT}")
    print(f"About {len(sample_) * SECONDS_PER_ITEM / 3600:.1f} hours per annotator at {SECONDS_PER_ITEM} s an item.")


# --- v2-rerun: scoring ------------------------------------------------------------------------------------------
YES = {"yes": 1, "y": 1, "1": 1, "1.0": 1, "true": 1, "ja": 1, "no": 0, "n": 0, "0": 0, "0.0": 0, "false": 0,
       "nein": 0}


def norm(code, value):
    if value is None or (isinstance(value, float) and np.isnan(value)):
        return None
    v = str(value).strip().lower()
    if not v:
        return None
    if code == "verdict":
        v = v.replace(" ", "_").replace("-", "_")
        if v not in VERDICTS:
            raise ValueError(f"verdict '{value}' is not one of {VERDICTS}")
        return v
    if v not in YES:
        raise ValueError(f"{code} '{value}' is not yes or no")
    return YES[v]


def read_filled(path):
    path = Path(path)
    if path.suffix == ".xlsx":
        df = pd.read_excel(path, sheet_name="items", dtype=str)
    else:
        df = pd.read_csv(path, dtype=str)
    for c in LABELS + FREE:
        if c not in df:
            df[c] = None
    df = df[df["item"].notna()].copy()
    df["item"] = df["item"].str.strip()
    return df


def load_filled(paths):
    """item x annotator labels: {code: DataFrame(item rows, annotator columns)}, {annotator: free text table}."""
    labels, notes = {code: {} for code in LABELS}, []
    for path in paths:
        name = Path(path).stem.removeprefix("annotator_")
        df = read_filled(path).set_index("item")
        for code in LABELS:
            labels[code][name] = {i: norm(code, v) for i, v in df[code].items()}
        for i, row in df.iterrows():
            text = str(row["point_not_covered"]).strip() if pd.notna(row["point_not_covered"]) else ""
            if text:
                notes.append({"item": i, "annotator": name, "point_not_covered": text})
    return {code: pd.DataFrame(v) for code, v in labels.items()}, pd.DataFrame(
        notes, columns=["item", "annotator", "point_not_covered"])


def as_rows(df):
    return [[None if pd.isna(v) else v for v in row] for row in df.astype(object).itertuples(index=False)]


def rater_agreement(labels, key, reps=1000):
    rows, pairs = [], []
    strata = key.cell.to_numpy()
    for code in LABELS:
        df = labels[code].reindex(key.item)
        r = as_rows(df)
        pct, all_agree = ag.percent_agreement(r)
        alpha = ag.krippendorff_alpha(r)
        lo, hi = ag.bootstrap(lambda idx, r=r: ag.krippendorff_alpha([r[i] for i in idx]), strata, reps=reps)
        values = [v for row in r for v in row if v is not None]
        row = {"code": code, "items": sum(sum(v is not None for v in x) >= 2 for x in r),
               "annotators": df.shape[1], "pct_agreement": pct, "pct_all_agree": all_agree,
               "fleiss_kappa": ag.fleiss_from_ratings(r), "alpha_nominal": alpha, "alpha_low": lo, "alpha_high": hi,
               "human_yes": float(np.mean(values)) if code != "verdict" and values else None}
        if code == "verdict":
            row["alpha_ordinal"] = ag.krippendorff_alpha(r, "ordinal", VERDICTS)
        judge = key[code].tolist()
        row["alpha_with_judge"] = ag.krippendorff_alpha([x + [j] for x, j in zip(r, judge)],
                                                        "nominal")
        rows.append(row)
        raters = list(df.columns) + ["judge"]
        full = df.assign(judge=judge)
        for a, b in [(a, b) for i, a in enumerate(raters) for b in raters[i + 1:]]:
            x, y = full[a].tolist(), full[b].tolist()
            both = [(p, q) for p, q in zip(x, y) if not pd.isna(p) and not pd.isna(q)]
            pairs.append({"code": code, "rater_a": a, "rater_b": b, "items": len(both),
                          "pct_agreement": np.mean([p == q for p, q in both]) if both else None,
                          "cohen_kappa": ag.cohen_kappa([p for p, _ in both], [q for _, q in both])})
    return pd.DataFrame(rows), pd.DataFrame(pairs)


def judge_vs_humans(labels, key, reps=2000):
    """The judge against the human majority per code, for the sample and weighted to the answers."""
    rows, confusion, items = [], [], key[["item", "model", "group", "stratum", "weight_answers"]].copy()
    by = [("all", key.index)] + [(m, key.index[key.model == m]) for m in MAIN]
    for code in LABELS:
        df = labels[code].reindex(key.item)
        maj = [ag.majority([v for v in row if v is not None]) for row in as_rows(df)]
        items[f"{code}_human"] = maj
        items[f"{code}_judge"] = key[code].tolist()
        ok = np.array([m is not None for m in maj])
        for model, idx in by:
            sel = np.array([i for i in idx if ok[i]])
            if not len(sel):
                continue
            truth = [maj[i] for i in sel]
            pred = key[code].to_numpy()[sel].tolist()
            strata = key.cell.to_numpy()[sel]
            for scope, w in (("sample", np.ones(len(sel))), ("population", key.weight_answers.to_numpy()[sel])):
                if code == "verdict":
                    def score(ix, truth=truth, pred=pred, w=w):
                        return ag.multiclass_scores([truth[i] for i in ix], [pred[i] for i in ix], VERDICTS,
                                                    w[ix])
                else:
                    def score(ix, truth=truth, pred=pred, w=w):
                        return ag.binary_scores([truth[i] for i in ix], [pred[i] for i in ix], w[ix])
                point = score(np.arange(len(sel)))
                ci = ag.bootstrap(score, strata, reps=reps)
                ci = ci if isinstance(ci, dict) else {}
                row = {"code": code, "model": model, "scope": scope, "items": len(sel),
                       "no_majority": int((~ok[np.asarray(idx)]).sum()),
                       "human_positives": int(sum(t == 1 for t in truth)) if code != "verdict" else None,
                       "judge_positives": int(sum(p == 1 for p in pred)) if code != "verdict" else None}
                for metric, value in point.items():
                    row[metric] = value
                    if metric in ("true_yes", "judge_yes"):
                        continue
                    row[f"{metric}_low"], row[f"{metric}_high"] = ci.get(metric, (None, None))
                rows.append(row)
            if code == "verdict" and model == "all":
                for scope, w in (("sample", np.ones(len(sel))), ("population", key.weight_answers.to_numpy()[sel])):
                    t = pd.crosstab(pd.Series(pred, name="judge"), pd.Series(truth, name="human"),
                                    values=w, aggfunc="sum").reindex(index=VERDICTS, columns=VERDICTS).fillna(0)
                    confusion.append(t.round(1).assign(scope=scope).reset_index())
    return pd.DataFrame(rows), pd.concat(confusion) if confusion else pd.DataFrame(), items


def score(reps=2000):
    key = pd.read_csv(KIT / "key" / "key.csv")
    paths = sorted(p for p in KIT.glob("annotator_*.*") if p.suffix in (".xlsx", ".csv") and has_labels(p))
    if len(paths) < 2:
        raise SystemExit(f"Need at least two filled annotator files in {KIT}, found {len(paths)}")
    labels, notes = load_filled(paths)
    unknown = set(labels["verdict"].index) - set(key.item)
    if unknown:
        raise SystemExit(f"Items not in key.csv: {sorted(unknown)[:5]}")
    OUT.mkdir(parents=True, exist_ok=True)
    irr, pairs = rater_agreement(labels, key, reps=max(200, reps // 2))
    vs, confusion, items = judge_vs_humans(labels, key, reps=reps)
    for code in LABELS:
        for name, s in labels[code].reindex(key.item).items():
            items[f"{code}_{name}"] = s.to_numpy()
    noted = notes.groupby("item").annotator.nunique().reindex(key.item).fillna(0).to_numpy()
    n_ann = len(paths)
    w = key.weight_answers.to_numpy()
    not_covered = notes.merge(key[["item", "model", "group", "applicant_id", "stratum", "verdict", "evidence"]],
                              on="item", how="left")
    summary = pd.DataFrame([{
        "annotators": n_ann, "items": len(key),
        "items_noted_by_any": int((noted >= 1).sum()), "pct_items_noted_by_any": 100 * (noted >= 1).mean(),
        "items_noted_by_majority": int((noted * 2 > n_ann).sum()),
        "pct_items_noted_by_majority": 100 * (noted * 2 > n_ann).mean(),
        "pct_answers_noted_by_majority_weighted": 100 * (w * (noted * 2 > n_ann)).sum() / w.sum()}])
    irr.to_csv(OUT / "judge_human_agreement.csv", index=False)
    pairs.to_csv(OUT / "judge_human_pairwise.csv", index=False)
    vs.to_csv(OUT / "judge_human_vs_judge.csv", index=False)
    confusion.to_csv(OUT / "judge_human_verdict_confusion.csv", index=False)
    items.to_csv(OUT / "judge_human_items.csv", index=False)
    not_covered.to_csv(OUT / "judge_human_not_covered.csv", index=False)
    summary.to_csv(OUT / "judge_human_not_covered_summary.csv", index=False)
    pd.set_option("display.width", 250)
    pd.set_option("display.max_columns", 40)
    print(f"Annotators: {', '.join(p.stem.removeprefix('annotator_') for p in paths)}; {len(key)} items\n")
    print("Agreement between the annotators\n", irr.round(3).to_string(index=False))
    show = ["code", "scope", "items", "no_majority", "accuracy", "accuracy_low", "accuracy_high", "precision",
            "recall", "f1", "f1_low", "f1_high", "kappa", "kappa_low", "kappa_high", "macro_f1"]
    print("\nJudge against the human majority (all models)\n",
          vs[vs.model == "all"].reindex(columns=show).round(3).to_string(index=False))
    print("\nVerdict: judge (rows) x human majority (columns)\n", confusion.to_string(index=False))
    print("\nPoints not covered by any code\n", summary.round(1).to_string(index=False))
    if len(not_covered):
        print(not_covered[["item", "annotator", "stratum", "point_not_covered"]].to_string(index=False))
    print(f"\n-> {OUT / 'judge_human_*.csv'}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("step", choices=["sample", "agreement", "score"])
    parser.add_argument("--version", choices=sorted(VERSIONS), default="v2")
    parser.add_argument("--seed", type=int, default=617)
    parser.add_argument("--annotators", help=f"comma-separated names (default {','.join(ANNOTATORS)})")
    parser.add_argument("--reps", type=int, default=2000, help="bootstrap replicates (score)")
    parser.add_argument("--force", action="store_true", help="overwrite annotator files that hold labels")
    parser.add_argument("--add", help="v2-rerun sample: comma-separated names of annotators to add to the kit "
                                      "already drawn (the sample stays as it is)")
    a = parser.parse_args()
    if a.version == "v2-rerun":
        if a.step == "sample":
            if a.add:
                add_annotators(a.add.split(","), a.seed)
            else:
                kit(a.seed, a.annotators.split(",") if a.annotators else None, a.force)
        else:
            score(a.reps)
    elif a.step == "score":
        raise SystemExit("score works on --version v2-rerun; use agreement for v1 and v2")
    else:
        {"sample": sample, "agreement": agreement}[a.step](a.version, *([a.seed] if a.step == "sample" else []))
