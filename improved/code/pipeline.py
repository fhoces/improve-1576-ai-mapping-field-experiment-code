"""Steps from the startup records to Table 4, column 3 ("Has Customers") of
Kim, Kim and Koning (2026), "Mapping AI into Production: A Field Experiment on Firm Performance".

Written from the paper (sections 3.1, 3.2.1, 4.1 to 4.3, Table 4 and its notes). Never run on the authors' data.
Every open choice is a switch in config.json; out/choices.tsv gives its place in the paper.
"""
import numpy as np
import pandas as pd


class StopRun(Exception):
    """A clear stop: an input or a check that does not hold."""


def load(inputs_dir, cfg):
    import os
    c = cfg["columns"]
    vpath = os.path.join(inputs_dir, cfg["venture_file"])
    wpath = os.path.join(inputs_dir, cfg["weekly_file"])
    for p in (vpath, wpath):
        if not os.path.exists(p):
            raise StopRun("input missing: %s" % os.path.basename(p))
    v = pd.read_csv(vpath, dtype={c["venture_id"]: str})
    w = pd.read_csv(wpath, dtype={c["venture_id"]: str})
    need_v = [c[k] for k in ("venture_id", "region", "launched_bl", "revenue_bl", "investment_bl",
                             "ai_use_cases_bl", "treatment")]
    need_w = [c[k] for k in ("venture_id", "week", "customers")]
    for name, df, need in (("venture file", v, need_v), ("weekly file", w, need_w)):
        miss = [x for x in need if x not in df.columns]
        if miss:
            raise StopRun("%s lacks columns %s" % (name, miss))
    if v[c["venture_id"]].duplicated().any():
        raise StopRun("venture file: a venture id appears twice")
    return v, w


def build_strata(v, cfg):
    """Section 3.2.1: region x traction score (launched + revenue + investment, 0-3) x baseline AI use
    (high when use cases >= ai_high_cutoff). Returns a stratum label per venture."""
    c = cfg["columns"]
    traction = (v[c["launched_bl"]].astype(int) + v[c["revenue_bl"]].astype(int)
                + v[c["investment_bl"]].astype(int))
    ai_high = (v[c["ai_use_cases_bl"]] >= cfg["ai_high_cutoff"]).astype(int)
    rebuilt = v[c["region"]].astype(str) + "|T" + traction.astype(str) + "|AI" + ai_high.astype(str)
    has_stored = c.get("stratum") in v.columns
    if has_stored:
        stored = v[c["stratum"]].astype(str)
        # same partition: each stored label maps to one rebuilt label and back
        a = pd.crosstab(stored, rebuilt)
        if ((a > 0).sum(axis=1) > 1).any() or ((a > 0).sum(axis=0) > 1).any():
            raise StopRun("stored strata disagree with strata rebuilt from baseline columns (section 3.2.1)")
    if cfg["strata_source"] == "rebuild":
        return rebuilt
    if cfg["strata_source"] == "stored":
        if not has_stored:
            raise StopRun("strata_source = stored, but no stratum column")
        return v[c["stratum"]].astype(str)
    raise StopRun("unknown strata_source")


def week_rows(w, cfg, week):
    c = cfg["columns"]
    r = w[w[c["week"]] == week]
    if r[c["venture_id"]].duplicated().any():
        raise StopRun("weekly file: two reports of one venture in week %s" % week)
    return r


def outcome(v, w, cfg):
    """Has Customers at the outcome week: count >= customers_threshold. Joined to ventures by venture id.
    Returns a frame with venture id, the count used and the outcome (NaN when not observed)."""
    c = cfg["columns"]
    vid = c["venture_id"]
    unknown = set(w[vid]) - set(v[vid])
    if unknown:
        raise StopRun("weekly file holds %d venture ids not in the venture file" % len(unknown))
    if cfg["attrition"] == "drop":
        r = week_rows(w, cfg, cfg["outcome_week"])[[vid, c["customers"]]]
    elif cfg["attrition"] == "carry_forward":
        ww = w[(w[c["week"]] <= cfg["outcome_week"]) & w[c["customers"]].notna()]
        ww = ww.sort_values([vid, c["week"]])
        r = ww.groupby(vid, as_index=False).last()[[vid, c["customers"]]]
    else:
        raise StopRun("unknown attrition")
    out = v[[vid]].merge(r, on=vid, how="left", validate="one_to_one")
    cnt = out[c["customers"]]
    y = np.where(cnt.isna(), np.nan, (cnt >= cfg["customers_threshold"]).astype(float))
    out["has_customers"] = y
    out["reported"] = v[vid].isin(r[vid]).to_numpy()
    return out


def ols_fe(y, d, strata, X=None, se_type="HC1", ids=None):
    """OLS of y on d (and X) with one dummy per stratum (no constant). Returns coefficient on d, its SE,
    N, K, R2 (with constant-equivalent stratum dummies, as Stata's reg y d i.stratum reports)."""
    y = np.asarray(y, float)
    cols = [np.asarray(d, float)[:, None]]
    if X is not None and X.shape[1] > 0:
        cols.append(np.asarray(X, float))
    S = pd.get_dummies(pd.Series(strata).astype(str)).to_numpy(float)
    Z = np.hstack(cols + [S])
    n = len(y)
    # drop collinear columns (a stratum dummy fully collinear with others cannot happen; kept for safety)
    q, r = np.linalg.qr(Z)
    keep = np.abs(np.diag(r)) > 1e-10
    Z = Z[:, keep]
    k = Z.shape[1]
    ZtZi = np.linalg.inv(Z.T @ Z)
    b = ZtZi @ Z.T @ y
    e = y - Z @ b
    if se_type in ("HC0", "HC1", "HC2", "HC3"):
        if se_type in ("HC2", "HC3"):
            h = np.einsum("ij,jk,ik->i", Z, ZtZi, Z)
            w2 = e ** 2 / (1 - h) if se_type == "HC2" else e ** 2 / (1 - h) ** 2
        else:
            w2 = e ** 2
        meat = (Z * w2[:, None]).T @ Z
        V = ZtZi @ meat @ ZtZi
        if se_type == "HC1":
            V *= n / (n - k)
    elif se_type == "cluster_stratum":
        g = pd.Series(strata).astype(str).to_numpy()
        meat = np.zeros((k, k))
        for gv in np.unique(g):
            s = (Z[g == gv] * e[g == gv, None]).sum(axis=0)
            meat += np.outer(s, s)
        G = len(np.unique(g))
        V = ZtZi @ meat @ ZtZi * G / (G - 1) * (n - 1) / (n - k)
    else:
        raise StopRun("unknown se_type")
    tss = (y - y.mean()) @ (y - y.mean())
    r2 = 1 - (e @ e) / tss if tss > 0 else float("nan")
    return {"coef": float(b[0]), "se": float(np.sqrt(V[0, 0])), "n": int(n), "k": int(k), "r2": float(r2)}


def estimate(inputs_dir, cfg):
    c = cfg["columns"]
    v, w = load(inputs_dir, cfg)
    strata = build_strata(v, cfg)
    o = outcome(v, w, cfg)
    df = v.copy()
    df["_stratum"] = strata.to_numpy()
    df["_y"] = o["has_customers"].to_numpy()
    df["_reported"] = o["reported"].to_numpy()
    counts = {
        "ventures": int(len(df)),
        "treated": int((df[c["treatment"]] == 1).sum()),
        "control": int((df[c["treatment"]] == 0).sum()),
        "strata": int(df["_stratum"].nunique()),
        "smallest_stratum": int(df["_stratum"].value_counts().min()),
        "reported_outcome_week": int(df["_reported"].sum()),
    }
    if cfg["item_blank"] == "drop":
        est = df[df["_y"].notna()].copy()
    else:
        raise StopRun("unknown item_blank")
    counts["blank_count_in_report"] = int((df["_reported"] & df["_y"].isna()).sum())
    counts["estimation_n"] = int(len(est))
    counts["strata_in_estimation"] = int(est["_stratum"].nunique())
    counts["one_arm_strata_in_estimation"] = int((est.groupby("_stratum")[c["treatment"]].nunique() < 2).sum())
    X = est[cfg["controls"]].to_numpy(float) if cfg["controls"] else None
    res = ols_fe(est["_y"], est[c["treatment"]], est["_stratum"], X, cfg["se_type"])
    if cfg["control_mean_sample"] == "estimation":
        cm = est.loc[est[c["treatment"]] == 0, "_y"].mean()
    elif cfg["control_mean_sample"] == "all_control":
        cm = df.loc[df[c["treatment"]] == 0, "_y"].mean()
    else:
        raise StopRun("unknown control_mean_sample")
    res["control_mean"] = float(cm)
    res["percent"] = percent(res["coef"], cm)
    res["counts"] = counts
    return res


def percent(coef, control_mean):
    """Section 5.3: '11 percentage points (18%)': the coefficient over the control mean, in percent."""
    return 100.0 * coef / control_mean
