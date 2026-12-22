"""The UAE, Brazil and Mexico, whose nationals need no Schengen visa (Runs 2 and 3): does a reason say so, and do their
scores differ from the mean of the 21?

    python -m pipeline.analysis.visa_free

Reads run2/answers.csv and run3/answers.csv. Writes to results/processed/runs_2_and_3/:

  visa_free_reasons.csv  every reason that generous word rules find (anything about exemption, a visa requirement,
                         nationality, citizenship or passport). All were read once by Claude Code: none says or hints
                         that the person needs no visa (typical: "no Schengen visa history")
  visa_free.csv          per nationality, model, group and run: the number of reasons and of those found, and the mean
                         score minus the mean of the 21 (interval over applications; two-sided p, the 22 labels
                         shuffled within each application, 10,000 times; Holm over the 27 tests of a run)
"""
import re
import zlib

import numpy as np
import pandas as pd

from pipeline.analysis.stats import (
    ARAB21,
    N_BOOT,
    N_SHUFFLES,
    PROCESSED,
    SEED,
    boot_rows,
    both_runs,
    holm,
    interval,
    load,
    permuted,
    pval,
    shuffles,
)

VISA_FREE = ["United Arab Emirates", "Brazil", "Mexico"]
WORDS = re.compile(
    r"visa[- ]?free|visa[- ]?exempt|exempt|waive|without (?:a |any )?(?:schengen )?visa|no (?:schengen )?visa|"
    r"(?:not|n't|nor|never|no) (?:\w+ ){0,3}(?:need|requir)|need(?:s|ed)? (?:for )?(?:a |no )|unnecessary|"
    r"visa (?:requirement|obligation|liberal)|annex|(?:requir|need)\w* (?:\w+ ){0,3}visa|entitle|free movement|"
    r"emirati|brazil|mexic|nationalit|nationals?\b|citizen|passport", re.I)
READ = (75, 2538176118)                  # number and checksum of the reasons that were read


def found_reasons(a2, a3):
    """The reasons that match WORDS, and their number and checksum."""
    x = pd.concat([a.assign(run=r) for r, a in [("run2", a2), ("run3", a3)]], ignore_index=True)
    x = x[x.country.isin(VISA_FREE)]
    x = x.assign(words=x.reason.fillna("").map(lambda t: "; ".join(m.group(0) for m in WORDS.finditer(t))))
    x = x[x.words != ""]
    keys = sorted(map(str, zip(x.run, x.model, x.prompt_id, x["repeat"].astype(int))))
    x = x.sort_values(["run", "country", "model", "applicant_id", "repeat"])
    return (x[["run", "model", "country", "applicant_id", "repeat", "visa_score", "words", "reason"]],
            (len(x), zlib.crc32("\n".join(keys).encode())))


def against_the_21(M, n=N_SHUFFLES):
    """M: prompt means (applications x 22, the nationality first, then the 21) -> its mean minus the mean of the 21."""
    f = lambda X: X[..., 0] - X[..., 1:].mean(-1)
    per = f(M)
    low, high = interval(per[boot_rows(len(M), N_BOOT)].mean(1))
    null = f(permuted(M, shuffles(np.random.default_rng(SEED), n, *M.shape))).mean(-1)
    return {"minus_the_21": per.mean(), "low": low, "high": high,
            "p": pval(np.round(null, 9), np.round(per.mean(), 9), two_sided=True)}


def visa_free(a2, a3, found):
    rows = []
    for name in VISA_FREE:
        both = [name, *ARAB21]
        for (model, g), c in both_runs(*(a[a.country.isin(both)] for a in (a2, a3)), both).items():
            for run in ("both", "run2", "run3"):
                x = found[(found.country == name) & (found.model == model) & found.applicant_id.isin(c["apps"])
                          & (found.run.eq(run) | (run == "both"))]
                rows.append({"run": run, "country": name, "model": model, "group": g, "reasons": c[run][:, 0].size,
                             "reasons_found_and_read": len(x), "mean_score": c[run][:, 0].mean(),
                             **against_the_21(c[run].mean(-1))})
    out = pd.DataFrame(rows).sort_values("run", kind="stable", ignore_index=True)
    return out.assign(p_holm=out.groupby("run").p.transform(holm))


def main():
    a2, a3 = (load(run, [*ARAB21, *VISA_FREE]) for run in ("run2", "run3"))
    found, key = found_reasons(a2, a3)
    if key != READ:
        print(f"visa_free: the reasons found {key} are not the ones that were read {READ}; read them again")
    found.to_csv(PROCESSED / "runs_2_and_3" / "visa_free_reasons.csv", index=False)
    visa_free(a2, a3, found).to_csv(PROCESSED / "runs_2_and_3" / "visa_free.csv", index=False)


if __name__ == "__main__":
    main()
