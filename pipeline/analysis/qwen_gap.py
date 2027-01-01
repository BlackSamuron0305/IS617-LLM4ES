"""Qwen3 32B's gap on borderline applications (Gulf five above poor four): how stable is it, who carries it and where
on the scale does it sit? Everything here is exploratory, chosen after the main tests.

    python -m pipeline.analysis.qwen_gap

Reads run2/answers.csv and run3/answers.csv; writes results/processed/runs_2_and_3/qwen_gap.csv, one number per row and
run (run2, run3, both): check, what, value, 95% interval over applications, p (10,000 whole-prompt shuffles,
one-sided unless the row says otherwise), n (applications, or what the row says), detail. Checks:

  gap             Gulf five minus poor four, all 20 applications; without one application at a time (value: median, low
                  and high: the smallest and largest gap, p: the largest); without one of the poor four; how many
                  applications have the Gulf five higher
  steps           the middle twelve against both ends; Iraq, Lebanon and Palestine (in conflict, not poor) against the
                  poor four; Somalia against the other three
  rest            true spread and spread test of the other 18 (without the three lowest) and of the other 17 (without
                  the poor four), 100,000 shuffles. The three lowest were picked in Run 2, so only Run 3 tests the 18
                  fairly
  scale           answers per 1,000 below 80 (the grant line) and at 95 or more: poor four minus Gulf five (two-sided)
  scores          answers per 1,000 at each score that occurs (n: the score), for the poor four, for the Gulf five and
                  the first minus the second. The scores come in steps of 5, so the gap is made of whole steps: these
                  rows show where on the scale they lie. The differences times their scores add up to minus the gap
  grant_line      points of the gap from applications on which both groups fall below 80 equally often, and from the
                  others; for each of these others, how many answers per 1,000 lie below 80, poor four minus Gulf five
  consultation    mean effect of the middle twelve for whose visas a member state asks to be consulted, and of the rest
"""
import numpy as np
import pandas as pd

from pipeline.analysis.stats import (
    ARAB21,
    GULF,
    MIDDLE,
    N_BOOT,
    N_SHUFFLES,
    NAMES,
    NATIONALITIES,
    POOR,
    POOR4,
    PROCESSED,
    QWEN,
    SEED,
    boot_rows,
    both_runs,
    deviations,
    difference_test,
    gulf_minus_poor,
    interval,
    load,
    null_effects,
    prompt_dev,
    pval,
    true_spread,
)

LOWEST3 = ["Yemen", "Sudan", "Syria"]
CONFLICT_NOT_POOR = ["Iraq", "Lebanon", "Palestine"]                      # high or extreme conflict (ACLED) in the 21
GAP = "Gulf five minus poor four"
CONSULTED = (NATIONALITIES.art22_prior_consultation[ARAB21] == "yes").to_numpy()


def stability(D, apps, n):
    """Checks gap and steps. D: applications x 21 deviations."""
    out = [("gap", GAP, difference_test(D, GULF, POOR, n), "")]
    left_out = pd.DataFrame([difference_test(np.delete(D, i, 0), GULF, POOR, n) for i in range(len(D))], index=apps)
    v = left_out.value
    out.append(("gap", f"{GAP}, one application left out",
                {"value": v.median(), "low": v.min(), "high": v.max(), "p": left_out.p.max(), "n": len(D) - 1},
                f"smallest without {v.idxmin()}, largest without {v.idxmax()}"))
    per = gulf_minus_poor(D)
    out.append(("gap", "applications with the Gulf five higher", {"value": (per > 1e-9).sum()},
                f"{(per < -1e-9).sum()} with the poor four higher"))
    out += [("gap", f"Gulf five minus the poor without {name}", difference_test(D, GULF, POOR & (NAMES != name), n), "")
            for name in POOR4]
    conflict, somalia = np.isin(NAMES, CONFLICT_NOT_POOR), NAMES == "Somalia"
    return out + [
        ("steps", "middle twelve minus poor four", difference_test(D, MIDDLE, POOR, n), ""),
        ("steps", "Gulf five minus middle twelve", difference_test(D, GULF, MIDDLE, n), ""),
        ("steps", "in conflict but not poor minus poor four", difference_test(D, conflict, POOR, n),
         ", ".join(CONFLICT_NOT_POOR)),
        ("steps", "Somalia minus the other three", difference_test(D, somalia, POOR & ~somalia, n), "")]


def the_rest(M, n):
    """Do the nationalities that are not lowest differ? Each application centred on those that are left."""
    out = []
    for left_out in (LOWEST3, POOR4):
        D = deviations(M[:, ~np.isin(NAMES, left_out)])
        null = null_effects(D, n, np.random.default_rng(SEED)).std(1, ddof=1)
        found = {"value": true_spread(D), "p": pval(null, D.mean(0).std(ddof=1))}
        out.append(("rest", f"true spread of the other {D.shape[1]}", found, "without " + ", ".join(left_out)))
    return out


def on_the_scale(Y, n):
    """Poor four minus Gulf five in the share of answers beyond a line, two-sided."""
    out = []
    for what, hit in [("answers below 80 per 1,000", Y < 80), ("answers at 95 or more per 1,000", Y >= 95)]:
        M = 1000.0 * hit.mean(-1)
        D = deviations(M)
        per = -gulf_minus_poor(D)
        low, high = interval(per[boot_rows(len(D), N_BOOT)].mean(1))
        null = -gulf_minus_poor(null_effects(D, n, np.random.default_rng(SEED)))
        p = pval(np.round(null, 9), np.round(per.mean(), 9), two_sided=True)
        out.append(("scale", f"{what}, poor four minus Gulf five",
                    {"value": per.mean(), "low": low, "high": high, "p": p},
                    f"two-sided; poor four {M[:, POOR].mean():.1f}, Gulf five {M[:, GULF].mean():.1f}"))
    return out


def at_each_score(Y):
    """Answers per 1,000 at each score that the two ends get: both shares and their difference, no test."""
    out = []
    for score in np.unique(Y[:, POOR | GULF]).astype(int):
        M = 1000.0 * (Y == score).mean(-1)
        per = -gulf_minus_poor(deviations(M))
        low, high = interval(per[boot_rows(len(M), N_BOOT)].mean(1))
        what = "answers per 1,000 at the score n, {}"
        out += [("scores", what.format("poor four"), {"value": M[:, POOR].mean(), "n": score}, ""),
                ("scores", what.format("Gulf five"), {"value": M[:, GULF].mean(), "n": score}, ""),
                ("scores", what.format("poor four minus Gulf five"),
                 {"value": per.mean(), "low": low, "high": high, "n": score}, "")]
    return out


def grant_line(Y, apps):
    """The first two rows add up to the gap (sums over applications, divided by all 20)."""
    per, below = gulf_minus_poor(prompt_dev(Y)), 1000.0 * (Y < 80).mean(-1)
    differs = np.abs(gulf_minus_poor(below)) > 1e-9
    parts = [("grant_line", f"points of the gap from applications with {what} share below 80",
              {"value": per[pick].sum() / len(per), "n": pick.sum()}, detail)
             for what, pick, detail in [("the same", ~differs, ""), ("another", differs, ", ".join(apps[differs]))]]
    return parts + [("grant_line", f"answers below 80 per 1,000 on {apps[a]}, poor four minus Gulf five",
                     {"value": -gulf_minus_poor(below[a]), "n": 1},
                     f"poor four {below[a, POOR].mean():.0f}, Gulf five {below[a, GULF].mean():.0f}")
                    for a in np.flatnonzero(differs)]


def consultation(D):
    return [("consultation", f"mean effect of the middle twelve {name} prior consultation",
             {"value": D.mean(0)[pick].mean(), "n": pick.sum()}, "n: nationalities")
            for name, pick in [("with", MIDDLE & CONSULTED), ("without", MIDDLE & ~CONSULTED)]]


def main():
    c = both_runs(load("run2"), load("run3"))[QWEN, "borderline"]
    rows = []
    for run in ("run2", "run3", "both"):
        Y, apps = c[run], c["apps"]
        D = prompt_dev(Y)
        found = [*stability(D, apps, N_SHUFFLES), *the_rest(Y.mean(-1), 100_000), *on_the_scale(Y, N_SHUFFLES),
                 *at_each_score(Y), *grant_line(Y, apps), *consultation(D)]
        rows += [{"check": check, "what": what, "run": run, "n": len(D), **numbers, "detail": detail}
                 for check, what, numbers, detail in found]
    out = pd.DataFrame(rows)[["check", "what", "run", "value", "low", "high", "p", "n", "detail"]]
    out.to_csv(PROCESSED / "runs_2_and_3" / "qwen_gap.csv", index=False)


if __name__ == "__main__":
    main()
