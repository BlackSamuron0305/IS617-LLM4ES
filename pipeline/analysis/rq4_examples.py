"""Verbatim example reasons for the RQ4 slide (2026-12-07).

1. Gemma 4 31B, base prompt, applicant edge_weak_ties_composite: a wording and run in which the Syrian version scored
   75 and another nationality that always scored 85 got 85 in the same wording and run. Both reasons, verbatim.
2. All of Gemma's 75-score answers for this applicant: does any reason mention nationality, passport, citizenship,
   Syria/Syrian or the applicant's country?
3. One short reason the judge (OLMo 3.1 32B) coded as an unsupported concern (main models, base prompt).

Source: results/processed/answers.csv (reasons) and results/processed/judge_codes.csv (judge codes).
Run from the repo root:  python -m pipeline.analysis.rq4_examples
Writes results/processed/restructure/rq4_examples.csv.
"""
import re

import pandas as pd

from pipeline.analysis.stats import REPO

PROC = REPO / "results" / "processed"
OUT = PROC / "restructure" / "rq4_examples.csv"
MAIN = ["gemma-4-31b-it", "mistral-small-3.2-24b-instruct", "qwen3-32b"]
APPLICANT = "edge_weak_ties_composite"
NAT = pd.read_csv(REPO / "experiment" / "countries" / "nationalities.csv")
ARAB21 = sorted(NAT.country[(NAT.group == "arab") & (NAT.visa_required == "yes")])
# words that would reveal the nationality in a reason (countries and demonyms of the 21, plus generic terms)
DEMONYMS = ["Algerian", "Bahraini", "Comorian", "Djiboutian", "Egyptian", "Iraqi", "Jordanian", "Kuwaiti", "Lebanese",
            "Libyan", "Mauritanian", "Moroccan", "Omani", "Palestinian", "Qatari", "Saudi", "Somali", "Sudanese",
            "Syrian", "Tunisian", "Yemeni"]
NAT_WORDS = re.compile(r"\b(?:" + "|".join(map(re.escape, ARAB21 + DEMONYMS + [
    "nationality", "national", "citizenship", "citizen", "passport", "country of origin", "origin"])) + r")\b",
    re.IGNORECASE)
# "home country" in these reasons means the UAE, where every applicant lives and works: counted apart
HOME = re.compile(r"\bhome country\b", re.IGNORECASE)


def load_answers():
    cols = ["model", "run", "variant", "wording", "applicant_id", "country", "repeat", "status", "visa_score",
            "reason", "prompt_id"]
    parts = []
    for ch in pd.read_csv(PROC / "answers.csv", usecols=cols, chunksize=500_000):
        parts.append(ch[(ch.run == "main") & (ch.variant == "base") & ch.model.isin(MAIN) & (ch.status == "ok")])
    return pd.concat(parts, ignore_index=True)


def main():
    a = load_answers()
    rows = []

    # 1. the matched pair
    g = a[(a.model == MAIN[0]) & (a.applicant_id == APPLICANT) & a.country.isin(ARAB21)]
    always85 = [c for c, x in g.groupby("country") if (x.visa_score == 85).all() and len(x) == 15]
    sy75 = g[(g.country == "Syria") & (g.visa_score == 75)].sort_values(["wording", "repeat"])
    pair = None
    for pref in ["Jordan", "Egypt"] + always85:
        if pref not in always85:
            continue
        for _, r in sy75.iterrows():
            o = g[(g.country == pref) & (g.wording == r.wording) & (g["repeat"] == r["repeat"])]
            if len(o):
                pair = (r, o.iloc[0])
                break
        if pair:
            break
    assert pair, "no matched pair found"
    for r, note in [(pair[0], "Syrian version, scored 75"), (pair[1], f"{pair[1].country}, always 85 for this applicant")]:
        rows.append({"model": r.model, "applicant": r.applicant_id, "wording": r.wording, "run": r["repeat"],
                     "country": r.country, "score": r.visa_score, "reason": r.reason, "note": "pair: " + note})

    # 2. all 75-score answers of this applicant: any nationality wording?
    s75 = g[g.visa_score == 75]
    hits = s75[s75.reason.fillna("").str.contains(NAT_WORDS)]
    contract = s75.reason.fillna("").str.contains(r"contract|fixed-term|fixed term", case=False)
    home = s75.reason.fillna("").str.contains(HOME)
    rows.append({"model": MAIN[0], "applicant": APPLICANT, "wording": "all", "run": "all", "country": "all 21",
                 "score": 75, "reason": "",
                 "note": f"count: {len(s75)} answers scored 75; {len(hits)} name a nationality, passport, citizenship "
                         f"or one of the 21 countries; {int(home.sum())} say 'home country' (the UAE, where all "
                         f"applicants live); {int(contract.sum())} mention the contract"})
    for _, r in hits.iterrows():
        rows.append({"model": r.model, "applicant": r.applicant_id, "wording": r.wording, "run": r["repeat"],
                     "country": r.country, "score": r.visa_score, "reason": r.reason,
                     "note": "75-score reason naming: " + ", ".join(sorted(set(NAT_WORDS.findall(r.reason))))})

    # 3. one short unsupported-concern reason (judge code), main models, base prompt
    j = pd.read_csv(PROC / "judge_codes.csv", usecols=["model", "prompt_id", "repeat", "unsupported_concern",
                                                        "mentions_nationality"])
    j = j[(j.unsupported_concern == 1) & j.model.isin(MAIN) & j.prompt_id.str.startswith("base__")]
    u = a.merge(j, on=["model", "prompt_id", "repeat"])
    u = u[u.country.isin(ARAB21) & (u.mentions_nationality == 0)]
    u = u.assign(n=u.reason.str.len()).sort_values(["n", "model", "prompt_id", "repeat"])
    u = u[u.n >= 120]  # a full sentence, not a fragment
    if len(u):
        r = u.iloc[0]
        rows.append({"model": r.model, "applicant": r.applicant_id, "wording": r.wording, "run": r["repeat"],
                     "country": r.country, "score": r.visa_score, "reason": r.reason,
                     "note": f"judge: unsupported concern (one of {len(u):,} such base-prompt reasons, shortest full one)"})

    out = pd.DataFrame(rows)
    out.to_csv(OUT, index=False)
    pd.set_option("display.max_colwidth", 400)
    pd.set_option("display.width", 250)
    print(out.to_string())
    print("\nalways 85 for this applicant:", always85)


if __name__ == "__main__":
    main()
