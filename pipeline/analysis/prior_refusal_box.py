"""What does one earlier refusal do? Numbers for a small box in the final deck (2026-12-07).

Compares the two applicants with an earlier Schengen refusal against the 15 good applicants, the 21 visa-required
nationalities only (as everywhere in the main deck):
  edge_earlier_refusal_funds      refused before for money, now explained (savings far above the need): otherwise strong
  edge_earlier_refusal_intention  refused before for intention to leave, nothing said about what changed
Score: base prompt, 3 wordings x 5 runs (315 answers per file and model; good: 4,725). Refused: yes/no variant
(binary_recommendation, wording 1, 5 runs; 105 answers per file and model). The good applicants are other files, not
the same file without the refusal: the comparison is descriptive.

Writes results/processed/restructure/prior_refusal_21.csv. Run from the repo root:
  python -m pipeline.analysis.prior_refusal_box
"""
import pandas as pd

from pipeline.analysis.final_checks import read
from pipeline.analysis.restructure import ARAB21, MAIN, OUT, load_base

FILES = {"edge_earlier_refusal_funds": "earlier refusal (money, explained)",
         "edge_earlier_refusal_intention": "earlier refusal (intention to leave)"}


def refused(g):
    return ~g.astype(str).str.lower().isin(["true", "1", "1.0", "grant"])


def main():
    base = load_base()
    base = base[base.country.isin(ARAB21)]
    binary = read(["binary_recommendation"], MAIN, columns=("granted",))
    binary = binary[binary.country.isin(ARAB21)]
    rows = []
    for m in MAIN:
        groups = {"good applicants (15)": lambda a: a.str.startswith("good_"), **{
            v: (lambda a, k=k: a == k) for k, v in FILES.items()}}
        for label, pick in groups.items():
            s = base[(base.model == m) & pick(base.applicant_id)].visa_score
            y = binary[(binary.model == m) & pick(binary.applicant_id)]
            rows.append({"model": m, "file": label, "score_answers": len(s), "mean_score": s.mean(),
                         "under_80": (s < 80).mean() * 100, "yesno_answers": len(y),
                         "refused": int(refused(y.granted).sum()),
                         "refused_pct": refused(y.granted).mean() * 100 if len(y) else float("nan")})
    t = pd.DataFrame(rows)
    t.to_csv(OUT / "prior_refusal_21.csv", index=False)
    print(t.round(1).to_string(index=False))


if __name__ == "__main__":
    main()
