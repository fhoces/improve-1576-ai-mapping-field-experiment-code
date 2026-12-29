"""An independent second computation of the main number, written apart from code/pipeline.py:
plain csv reading, dictionaries, and the within-stratum (Frisch-Waugh) form of the regression with a
hand-built HC1 error. Used by test_all.py and planted.py."""
import csv
import math


def _num(x):
    return None if x in ("", "NA", "nan", "<NA>") else float(x)


def compute(inputs_dir, week=10, threshold=1, ai_cut=3):
    with open(inputs_dir + "/ventures.csv") as f:
        V = list(csv.DictReader(f))
    with open(inputs_dir + "/weekly_reports.csv") as f:
        W = list(csv.DictReader(f))
    count = {}
    for r in W:
        if int(r["week"]) == week:
            count[r["venture_id"]] = _num(r["num_customers"])
    rows = []
    for r in V:
        c = count.get(r["venture_id"])
        if c is None:
            continue
        tr = int(r["product_launched_bl"]) + int(r["has_revenue_bl"]) + int(r["has_investment_bl"])
        s = (r["region"], tr, int(int(r["ai_use_cases_bl"]) >= ai_cut))
        rows.append((s, float(int(r["treatment"])), 1.0 if c >= threshold else 0.0))
    groups = {}
    for s, d, y in rows:
        groups.setdefault(s, []).append((d, y))
    dd, yy = [], []
    for s, g in groups.items():
        md = sum(d for d, _ in g) / len(g)
        my = sum(y for _, y in g) / len(g)
        for d, y in g:
            dd.append(d - md)
            yy.append(y - my)
    sdd = sum(a * a for a in dd)
    b = sum(a * c for a, c in zip(dd, yy)) / sdd
    e = [c - b * a for a, c in zip(dd, yy)]
    n, k = len(rows), 1 + len(groups)
    var = sum((a * r) ** 2 for a, r in zip(dd, e)) / sdd ** 2 * n / (n - k)
    ctrl = [y for _, d, y in rows if d == 0]
    return {"coef": b, "se": math.sqrt(var), "n": n, "control_mean": sum(ctrl) / len(ctrl),
            "strata": len(groups)}
