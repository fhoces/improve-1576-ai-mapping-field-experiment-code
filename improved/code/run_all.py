"""One command: python3 code/run_all.py <inputs folder> [--config code/config.json] [--out out]

Computes Table 4, column 3 ("Has Customers") of Kim, Kim and Koning (2026) from the venture file and the
weekly progress reports: the treatment coefficient with strata fixed effects, its standard error, N, the
control mean and the percent (coefficient over control mean). Our code, never run on the authors' data.
"""
import argparse
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pipeline  # noqa: E402

CHOICES = [
    ("strata_source", "rebuild", "Section 3.2.1 (strata from region, traction score, baseline AI use); registry AEARCTR-0016746", "stored"),
    ("ai_high_cutoff", "3", "Section 3.2.1: 0 to 2 use cases low, 3 or more high", "any integer"),
    ("outcome_week", "10", "Table 4 notes: all outcomes measured at Week 10 (endline)", "last_reported via attrition = carry_forward"),
    ("customers_threshold", "1", "Section 4.2: 'acquired customers'; the question's wording and how 'paying' was established are not printed", "any integer"),
    ("attrition", "drop", "Table 4: N = 479; Table A1: 479 of 515 answered in Week 10; Figure A4 note", "carry_forward (diagnostic)"),
    ("item_blank", "drop", "Not stated; N = 479 equals the Week 10 respondents, so no blanks seem to exist", "none other"),
    ("controls", "none", "Table 4 notes: strata fixed effects only", "list of baseline columns (diagnostic)"),
    ("se_type", "HC1", "Section 4.3: clustered at the firm level; Table 3 notes: robust at the firm level; identical with one row per firm", "HC0, HC2, HC3, cluster_stratum"),
    ("control_mean_sample", "estimation", "Table 4: 'Control Mean' printed under 'Observations 479'", "all_control"),
    ("percent", "coef / control mean", "Section 5.3: '11 percentage points (18%)'", "none"),
]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("inputs")
    here = os.path.dirname(os.path.abspath(__file__))
    ap.add_argument("--config", default=os.path.join(here, "config.json"))
    ap.add_argument("--out", default=os.path.join(here, "..", "out"))
    a = ap.parse_args()
    with open(a.config) as f:
        cfg = json.load(f)
    try:
        res = pipeline.estimate(a.inputs, cfg)
    except pipeline.StopRun as e:
        print("STOP:", e)
        sys.exit(2)
    os.makedirs(a.out, exist_ok=True)
    with open(os.path.join(a.out, "result.json"), "w") as f:
        json.dump(res, f, indent=1, sort_keys=True)
    with open(os.path.join(a.out, "choices.tsv"), "w") as f:
        f.write("switch\tvalue in this run\tdefault\tplace in the paper\tother options\n")
        for name, default, place, other in CHOICES:
            val = cfg.get(name, "") if name not in ("percent",) else default
            if isinstance(val, list):
                val = ",".join(val) if val else "none"
            f.write("%s\t%s\t%s\t%s\t%s\n" % (name, val, default, place, other))
    c = res["counts"]
    print("ventures %d (treated %d, control %d); strata %d, smallest %d" % (
        c["ventures"], c["treated"], c["control"], c["strata"], c["smallest_stratum"]))
    print("reported in outcome week %d; blank counts %d; N %d" % (
        c["reported_outcome_week"], c["blank_count_in_report"], c["estimation_n"]))
    print("Has Customers: coefficient %.4f (SE %.4f, %s), control mean %.4f, %.1f percent, R2 %.3f" % (
        res["coef"], res["se"], cfg["se_type"], res["control_mean"], res["percent"], res["r2"]))


if __name__ == "__main__":
    main()
