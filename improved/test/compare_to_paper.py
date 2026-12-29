"""For whoever runs code/run_all.py on the authors' files: compares out/result.json with the printed values of
Table 4, column 3, by the match rule frozen in log/frozen.txt. Never used on made-up files.
Usage: python3 test/compare_to_paper.py <out folder>
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))


def main():
    with open(os.path.join(sys.argv[1], "result.json")) as f:
        r = json.load(f)
    with open(os.path.join(HERE, "targets.json")) as f:
        t = json.load(f)
    n_ok = r["counts"]["estimation_n"] == t["n"]
    c_ok = abs(r["coef"] - t["coef"]) <= 0.04 * abs(t["coef"]) and round(r["coef"], 3) == t["coef"]
    p_ok = round(r["percent"]) == t["percent_printed"]
    print("N %d vs %d: %s" % (r["counts"]["estimation_n"], t["n"], "passed" if n_ok else "FAILED"))
    print("coefficient %.4f vs %.3f (SE %.4f vs %.3f): %s" % (r["coef"], t["coef"], r["se"], t["se"],
                                                          "match" if c_ok else "miss"))
    print("control mean %.4f vs %.3f" % (r["control_mean"], t["control_mean"]))
    print("percent %.1f vs %d: %s" % (r["percent"], t["percent_printed"], "match" if p_ok else "miss"))


if __name__ == "__main__":
    main()
