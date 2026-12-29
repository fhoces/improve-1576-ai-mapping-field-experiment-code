"""Tests T1 to T5 of log/frozen.txt on made-up files. Writes ../out/checks.txt.
Usage: python3 test/test_all.py [--reps 300]
"""
import argparse
import json
import os
import sys
import tempfile

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "code"))
sys.path.insert(0, HERE)
import pipeline  # noqa: E402
import make_fake  # noqa: E402
import reference  # noqa: E402


def cfg():
    with open(os.path.join(HERE, "..", "code", "config.json")) as f:
        return json.load(f)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--reps", type=int, default=300)
    a = ap.parse_args()
    lines = []

    def check(name, x, y, ok):
        lines.append("%s\t%s\t%s\t%s" % (name, x, y, "passed" if ok else "FAILED"))

    tmp = tempfile.mkdtemp(prefix="fake1576-")
    for seed in (1, 2, 3):
        d = os.path.join(tmp, "s%d" % seed)
        make_fake.make(seed, d)
        c = cfg()
        ours = pipeline.estimate(d, c)
        ref = reference.compute(d)
        check("T1 coefficient vs independent, seed %d" % seed, "%.12f" % ours["coef"], "%.12f" % ref["coef"],
              abs(ours["coef"] - ref["coef"]) < 1e-9)
        check("T1 HC1 SE vs hand-built sandwich, seed %d" % seed, "%.12f" % ours["se"], "%.12f" % ref["se"],
              abs(ours["se"] - ref["se"]) < 1e-9)
        check("T1 control mean vs independent, seed %d" % seed, "%.12f" % ours["control_mean"],
              "%.12f" % ref["control_mean"], abs(ours["control_mean"] - ref["control_mean"]) < 1e-12)
        check("T4 N vs Week 10 reports with a count, seed %d" % seed, ours["counts"]["estimation_n"], ref["n"],
              ours["counts"]["estimation_n"] == ref["n"])
        check("T4 strata count vs independent, seed %d" % seed, ours["counts"]["strata"], ref["strata"],
              ours["counts"]["strata"] <= 32 and ours["counts"]["strata_in_estimation"] == ref["strata"])
        # T2: HC1 equals statsmodels' cluster-by-firm error with one row per firm
        import pandas as pd
        import statsmodels.formula.api as smf
        v, w = pipeline.load(d, c)
        o = pipeline.outcome(v, w, c)
        df = pd.DataFrame({"y": o["has_customers"], "d": v["treatment"],
                           "s": pipeline.build_strata(v, c).to_numpy()}).dropna()
        m = smf.ols("y ~ d + C(s)", df).fit(cov_type="cluster", cov_kwds={"groups": np.arange(len(df))})
        check("T2 HC1 vs statsmodels cluster by firm, seed %d" % seed, "%.12f" % ours["se"],
              "%.12f" % m.bse["d"], abs(ours["se"] - m.bse["d"]) < 1e-9)
        check("T2 coefficient vs statsmodels, seed %d" % seed, "%.12f" % ours["coef"], "%.12f" % m.params["d"],
              abs(ours["coef"] - m.params["d"]) < 1e-9)
        check("T2 R2 vs statsmodels, seed %d" % seed, "%.6f" % ours["r2"], "%.6f" % m.rsquared,
              abs(ours["r2"] - m.rsquared) < 1e-9)

    # T3: recovery of a known effect over many made-up samples
    truth = make_fake.true_effect_week10(0.02)
    est, cover = [], 0
    for r in range(a.reps):
        d = os.path.join(tmp, "rep")
        make_fake.make(1000 + r, d)
        res = pipeline.estimate(d, cfg())
        est.append(res["coef"])
        cover += abs(res["coef"] - truth) <= 1.96 * res["se"]
    est = np.array(est)
    mcse = est.std(ddof=1) / np.sqrt(len(est))
    check("T3 mean estimate vs true effect (%d samples; band 3 MC s.e. = %.4f)" % (a.reps, 3 * mcse),
          "%.4f" % est.mean(), "%.4f" % truth, abs(est.mean() - truth) < 3 * mcse)
    cov = cover / a.reps
    check("T3 coverage of the 95 percent interval (band 0.92 to 0.98)", "%.3f" % cov, "0.950", 0.92 <= cov <= 0.98)

    # T5: the conversion on printed values
    with open(os.path.join(HERE, "targets.json")) as f:
        t = json.load(f)
    p = pipeline.percent(t["coef"], t["control_mean"])
    check("T5 printed 0.110 / 0.626 in percent, rounded, vs printed 18", "%.2f" % p, t["percent_printed"],
          round(p) == t["percent_printed"])
    check("T5 printed coefficient in points, rounded, vs printed 11", "%.1f" % (100 * t["coef"]),
          t["percentage_points_printed"], round(100 * t["coef"]) == t["percentage_points_printed"])

    out = os.path.join(HERE, "..", "out", "checks.txt")
    os.makedirs(os.path.dirname(out), exist_ok=True)
    with open(out, "w") as f:
        f.write("check\tours\tother\tresult\n" + "\n".join(lines) + "\n")
    nfail = sum(l.endswith("FAILED") for l in lines)
    print("\n".join(lines))
    print("%d checks, %d failed" % (len(lines), nfail))
    sys.exit(1 if nfail else 0)


if __name__ == "__main__":
    main()
