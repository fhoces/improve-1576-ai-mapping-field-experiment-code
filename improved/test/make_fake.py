"""Made-up files shaped like the records the paper describes (sections 3.1, 3.2.1, 4.1; Tables 2 and A1).

ventures.csv: one row per venture (515), sorted by venture id; baseline columns; an assigned stratum number;
treatment assigned at random within strata of region x traction score x baseline AI use.
weekly_reports.csv: one row per venture-week submitted (weeks 1-7 and 10; none in 8 and 9), rows ordered by
week, ventures in a shuffled order within the week, so that a join by row position fails.

The made-up numbers are the generator's own. No printed result of the paper is in this file.
Usage: python3 test/make_fake.py <out folder> [--seed S]
"""
import argparse
import os

import numpy as np
import pandas as pd

REGIONS = ["Middle East and Africa", "Asia-Pacific", "Europe", "Americas"]
WEEKS = [1, 2, 3, 4, 5, 6, 7, 10]


def ventures(rng, n=515):
    ids = rng.choice(np.arange(1000, 9999), size=n, replace=False) if n < 8000 else np.arange(n)
    region = rng.choice(REGIONS, size=n, p=[0.34, 0.24, 0.22, 0.20])
    quality = rng.normal(size=n)
    launched = (quality + rng.normal(size=n) > 0).astype(int)
    customers = ((quality + rng.normal(size=n) > -0.2) & (rng.random(n) < 0.9)).astype(int)
    revenue = (customers * (quality + rng.normal(size=n) > 0.1)).astype(int)
    investment = (quality + rng.normal(size=n) > 0.5).astype(int)
    ai = rng.poisson(np.exp(0.9 + 0.3 * quality))
    v = pd.DataFrame({
        "venture_id": ["V%04d" % i for i in ids],
        "region": region,
        "product_launched_bl": launched,
        "has_customers_bl": customers,
        "has_revenue_bl": revenue,
        "has_investment_bl": investment,
        "ai_use_cases_bl": ai,
        "team_size": 1 + rng.poisson(2.5, size=n),
        "_quality": quality,
    })
    label = (v.region + "|T" + (launched + revenue + investment).astype(str)
             + "|AI" + (ai >= 3).astype(int).astype(str))
    labels = label.unique()
    nums = rng.permutation(len(labels)) + 1
    v["stratum"] = label.map(dict(zip(labels, nums)))
    treat = np.zeros(n, int)
    for lab in labels:
        idx = np.flatnonzero(label.to_numpy() == lab)
        idx = rng.permutation(idx)
        k = len(idx) // 2 + (rng.random() < 0.5) * (len(idx) % 2)
        treat[idx[:k]] = 1
    v["treatment"] = treat
    return v


def paths(rng, v, hazard_gain=0.02, uniforms=None):
    """Customer counts by week. Before week 3 (treatment starts in week 3) no gain. Returns counts (n x 8)
    and the uniforms used, so that both potential paths can be drawn with common numbers."""
    n = len(v)
    if uniforms is None:
        uniforms = rng.random((n, len(WEEKS), 3))
    q = v["_quality"].to_numpy()
    t = v["treatment"].to_numpy()
    has = v["has_customers_bl"].to_numpy().astype(bool)
    size = np.where(has, 1 + np.floor(-np.log(uniforms[:, 0, 2]) * 6), 0)
    counts = np.zeros((n, len(WEEKS)))
    prev_week = 0
    for j, wk in enumerate(WEEKS):
        steps = wk - prev_week if j > 0 else 1
        prev_week = wk
        if wk >= 3:
            h = 0.03 + 0.02 * (q > 0) + hazard_gain * t
            h_all = 1 - (1 - h) ** steps
            gain = (~has) & (uniforms[:, j, 0] < h_all)
            loss = has & (uniforms[:, j, 1] < 1 - (1 - 0.015) ** steps)
            has = (has | gain) & ~loss
            size = np.where(gain, 1 + np.floor(-np.log(uniforms[:, j, 2]) * 2), size)
            size = np.where(has, size + (uniforms[:, j, 2] < 0.3), 0)
        counts[:, j] = np.where(has, size, 0)
    return counts, uniforms


def weekly(rng, v, counts, blank_rate=0.004):
    resp_p = {1: 1.0, 2: 1.0, 3: 0.97, 4: 0.93, 5: 0.88, 6: 0.87, 7: 0.88, 10: 0.93}
    rows = []
    n = len(v)
    for j, wk in enumerate(WEEKS):
        answered = rng.random(n) < resp_p[wk]
        order = rng.permutation(np.flatnonzero(answered))
        for i in order:
            c = counts[i, j]
            rev = 0 if c == 0 else round(float(np.exp(rng.normal(7, 1.5))), -1)
            rows.append({
                "venture_id": v.venture_id.iat[i],
                "week": wk,
                "num_customers": np.nan if rng.random() < blank_rate else int(c),
                "total_revenue_usd": rev,
                "new_ai_use_cases": int(rng.poisson(1.2)),
            })
    w = pd.DataFrame(rows)
    w["num_customers"] = w["num_customers"].astype("Int64")
    return w


def make(seed, outdir=None, hazard_gain=0.02, n=515, blank_rate=0.004):
    rng = np.random.default_rng(seed)
    v = ventures(rng, n)
    counts, _ = paths(rng, v, hazard_gain)
    w = weekly(rng, v, counts, blank_rate)
    v_out = v.drop(columns=["_quality"]).sort_values("venture_id").reset_index(drop=True)
    if outdir:
        os.makedirs(outdir, exist_ok=True)
        v_out.to_csv(os.path.join(outdir, "ventures.csv"), index=False)
        w.to_csv(os.path.join(outdir, "weekly_reports.csv"), index=False)
    return v, v_out, w


def true_effect_week10(hazard_gain=0.02, n=200000, seed=7):
    """Population effect on 'count >= 1 at week 10': both potential paths with common random numbers."""
    rng = np.random.default_rng(seed)
    v = ventures(rng, n)
    v1 = v.copy(); v1["treatment"] = 1
    v0 = v.copy(); v0["treatment"] = 0
    c1, u = paths(rng, v1, hazard_gain)
    c0, _ = paths(rng, v0, hazard_gain, uniforms=u)
    j = WEEKS.index(10)
    return float(((c1[:, j] >= 1).astype(float) - (c0[:, j] >= 1).astype(float)).mean())


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("out")
    ap.add_argument("--seed", type=int, default=20261229)
    a = ap.parse_args()
    make(a.seed, a.out)
    print("made-up files written to", a.out)
