"""The 21 against the control nationalities (Runs 2 and 3): the main tests only compare the 21 with each other, so a
shift of all 21 together would not show there.

    python -m pipeline.analysis.controls

Reads run2/answers.csv and run3/answers.csv. Writes to results/processed/run2/ and run3/:

  controls_difference.csv    mean of the 21 minus the seven controls, and of the four conflict references that need a
                             visa minus the controls, in points: interval over applications, two-sided p (the labels of
                             both sets shuffled within each application), Holm over the nine model x group cells
  controls_spread.csv        the spread among the seven controls, with the columns of spread.csv (main_tests.py)
  other_poor_countries.csv   exploratory: the poor four, the Gulf five and six non-Arab nationalities with low income or
                             extreme conflict against each other (all 35 labels shuffled, two-sided, Holm over the
                             nine tests of a group of applications)
"""
import numpy as np
import pandas as pd

from pipeline.analysis.main_tests import spread_table
from pipeline.analysis.stats import (
    ARAB21,
    CONFLICT4,
    CONTROLS7,
    GROUPS,
    GULF5,
    MAIN,
    MIDDLE,
    N_BOOT,
    NAMES,
    NATIONALITIES,
    POOR4,
    PROCESSED,
    SEED,
    WITH_ALL,
    boot_rows,
    difference,
    holm,
    holm_cells,
    in_group,
    interval,
    load,
    matrix,
    permuted,
    pval,
    shuffles,
)

N = 5000
# Non-Arab nationalities that need a visa and have a low income (World Bank) or extreme conflict (ACLED)
OTHER_POOR = ["Malawi", "Ecuador", "Haiti", "Myanmar", "Nigeria", "Pakistan"]
# All 35; the shuffles depend on this order
ALL35 = [*POOR4, *NAMES[MIDDLE], *GULF5, "United Arab Emirates", *CONTROLS7,
         *sorted(NATIONALITIES.index[NATIONALITIES.group == "reference"])]


def shuffled_difference(x, countries, pairs):
    """One model. For every pair (name, up, down) and group: the mean of the nationalities `up` minus the mean of
    `down`, with the labels of all `countries` shuffled within each application."""
    M, apps = matrix(x, countries=countries)
    Mn = permuted(M, shuffles(np.random.default_rng(SEED), N, *M.shape))
    rows = []
    for name, up, down in pairs:
        up, down = np.isin(countries, up), np.isin(countries, down)
        d, dn = difference(M, up, down), difference(Mn, up, down)
        for g in WITH_ALL:
            i = in_group(apps, g)
            low, high = interval(d[i][boot_rows(i.sum(), N_BOOT)].mean(1))
            rows.append({"comparison": name, "group": g, "applications": int(i.sum()), "difference": d[i].mean(),
                         "low": low, "high": high, "p": pval(dn[:, i].mean(1), d[i].mean(), two_sided=True)})
    return pd.DataFrame(rows)


def against_controls(a):
    """controls_difference.csv: each set and the controls shuffled among themselves only."""
    out = []
    for name, countries in [("the 21 minus the controls", ARAB21),
                            ("conflict references minus the controls", CONFLICT4)]:
        both = [*countries, *CONTROLS7]
        t = pd.concat([shuffled_difference(a[a.model == model], both, [(name, countries, CONTROLS7)])
                       .assign(model=model) for model in MAIN], ignore_index=True)
        out.append(t.assign(p_holm=holm_cells(t, "p")))
    return pd.concat(out, ignore_index=True)


def other_poor_countries(a):
    pairs = [("poor four minus Gulf five", POOR4, GULF5), ("poor four minus the other six", POOR4, OTHER_POOR),
             ("the other six minus Gulf five", OTHER_POOR, GULF5)]
    out = pd.concat([shuffled_difference(a[a.model == model], ALL35, pairs).assign(model=model) for model in MAIN],
                    ignore_index=True)
    out = out[out.group.isin(GROUPS)]
    return out.assign(p_holm=out.groupby("group").p.transform(holm))


def main():
    for run in ("run2", "run3"):
        a = load(run, list(NATIONALITIES.index))
        for name, table in [("controls_difference", against_controls(a)),
                            ("controls_spread", spread_table(a, CONTROLS7)),
                            ("other_poor_countries", other_poor_countries(a))]:
            table.to_csv(PROCESSED / run / f"{name}.csv", index=False)


if __name__ == "__main__":
    main()
