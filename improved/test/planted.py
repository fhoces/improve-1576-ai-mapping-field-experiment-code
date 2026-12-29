"""Planted errors P1 to P5 of log/frozen.txt. Each is put into a copy of the pipeline's functions in memory;
each must make the comparison with the independent computation (T1 or T4) fail, or stop the run.
Writes ../out/planted.txt. Usage: python3 test/planted.py
"""
import json
import os
import sys
import tempfile

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "code"))
sys.path.insert(0, HERE)
import pipeline  # noqa: E402
import make_fake  # noqa: E402
import reference  # noqa: E402

ORIG = {k: getattr(pipeline, k) for k in ("week_rows", "outcome", "ols_fe", "build_strata")}


def cfg():
    with open(os.path.join(HERE, "..", "code", "config.json")) as f:
        return json.load(f)


def p1_week7(w, c, week):
    return ORIG["week_rows"](w, c, 7)


def p2_positional(v, w, c):
    col = c["columns"]
    r = ORIG["week_rows"](w, c, c["outcome_week"])
    out = v[[col["venture_id"]]].copy()
    vals = np.full(len(v), np.nan)
    k = min(len(r), len(v))
    vals[:k] = r[col["customers"]].to_numpy(float)[:k]  # joined by row position, not by id
    out[col["customers"]] = vals
    out["has_customers"] = np.where(np.isnan(vals), np.nan, (vals >= c["customers_threshold"]).astype(float))
    out["reported"] = ~np.isnan(vals)
    return out


def p4_no_fe(y, d, strata, X=None, se_type="HC1", ids=None):
    return ORIG["ols_fe"](y, d, np.zeros(len(np.asarray(y))), X, se_type, ids)


def p5_wrong_traction(v, c):
    v2 = v.copy()
    v2[c["columns"]["investment_bl"]] = v["has_customers_bl"]
    return ORIG["build_strata"](v2, c)


PLANTS = [
    ("P1 wrong filter: Week 7 in place of Week 10", "week_rows", p1_week7, None),
    ("P2 wrong merge key: join by row position", "outcome", p2_positional, None),
    ("P3 wrong threshold: count of 0 or more", None, None, ("customers_threshold", 0)),
    ("P4 wrong aggregation: no strata fixed effects", "ols_fe", p4_no_fe, None),
    ("P5 wrong stratum: has customers in place of has investment", "build_strata", p5_wrong_traction, None),
]


def main():
    d = os.path.join(tempfile.mkdtemp(prefix="plant1576-"), "fake")
    make_fake.make(11, d)
    ref = reference.compute(d)
    lines = []
    clean = pipeline.estimate(d, cfg())
    ok_clean = abs(clean["coef"] - ref["coef"]) < 1e-9 and clean["counts"]["estimation_n"] == ref["n"]
    lines.append("no error planted\tcoef %.6f, N %d\tcoef %.6f, N %d\t%s" % (
        clean["coef"], clean["counts"]["estimation_n"], ref["coef"], ref["n"],
        "passed (tests pass)" if ok_clean else "FAILED (tests should pass)"))
    for name, fn, repl, cfgchange in PLANTS:
        c = cfg()
        if fn:
            setattr(pipeline, fn, repl)
        if cfgchange:
            c[cfgchange[0]] = cfgchange[1]
        try:
            res = pipeline.estimate(d, c)
            same = abs(res["coef"] - ref["coef"]) < 1e-9 and res["counts"]["estimation_n"] == ref["n"] \
                and abs(res["se"] - ref["se"]) < 1e-9
            got = "coef %.6f, N %d" % (res["coef"], res["counts"]["estimation_n"])
            caught = not same
        except pipeline.StopRun as e:
            got = "STOP: %s" % e
            caught = True
        finally:
            for k, f in ORIG.items():
                setattr(pipeline, k, f)
        lines.append("%s\t%s\tcoef %.6f, N %d\t%s" % (name, got, ref["coef"], ref["n"],
                                                       "caught" if caught else "NOT CAUGHT"))
    out = os.path.join(HERE, "..", "out", "planted.txt")
    with open(out, "w") as f:
        f.write("planted error\tpipeline with the error\tindependent computation\tresult\n" + "\n".join(lines) + "\n")
    print("\n".join(lines))
    bad = [l for l in lines if l.endswith("NOT CAUGHT") or "FAILED" in l]
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
