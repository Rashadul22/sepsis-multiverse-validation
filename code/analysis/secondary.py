"""Protocol section 8 companions to P1 (aggregates only):
(1) META: crossed multilevel meta-regression with known sampling variances (REML), one per metric, over the P1
    common-support estimates (F1 = abx_only; pipeline x T2 x model x database). Fixed: effect-coded pipeline factors,
    T2, model class, database. Random: pipeline x T2 (crossed with database and model), database x pipeline x T2,
    residual heterogeneity; known variance = bootstrap SE^2 (log O:E: SE(O:E)/O:E). Sampling correlation between
    pipelines on the same patients is not modelled (limitation; Shapley intervals from joint replicates cover it).
(2) S1: verdict instability in eICU, MIMIC-IV locked test (and SICdb when scored): D = 2 pi_A pi_U on the 3-valued
    verdict; excess instability = between-pipeline minus within-pipeline replicate disagreement of the point verdict
    (same statistic as pilot H3), 90% intervals over the joint replicates. By model and by endpoint.
(3) S3: cohort-definition effects: cohort size, deaths, mortality per pipeline and mean Jaccard overlap between
    cohorts that differ in exactly one factor, per database.
Outputs: results/analysis/meta_regression.csv, meta_variance.csv, s1_instability.csv, s3_cohorts.csv; log in logs/.
Run: .venv\\Scripts\\python.exe code\\analysis\\secondary.py
"""
import datetime as dt, hashlib, itertools, json, os, sys, time
import numpy as np
import pandas as pd
from scipy.optimize import minimize

HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "pilot"))
from p1_shapley import load, FACT, ROOT, OUT  # noqa: E402
from h3 import crit_flags  # noqa: E402

sha = lambda p: hashlib.sha256(open(p, "rb").read()).hexdigest()
S1_SETS = ["test", "eicu", "nwicu", "sicdb", "inspire"]


def reml(y, X, Zs, S):
    """S: known sampling covariance (n x n)."""
    n, p = X.shape

    def nll(th):
        t = np.exp(th); V = S + np.eye(n) * t[-1]
        for k, Z in enumerate(Zs):
            V += t[k] * (Z @ Z.T)
        L = np.linalg.cholesky(V); Li = np.linalg.solve(L, np.eye(n)); Vi = Li.T @ Li
        XtViX = X.T @ Vi @ X; b = np.linalg.solve(XtViX, X.T @ Vi @ y); r = y - X @ b
        return 0.5 * (2 * np.log(np.diag(L)).sum() + np.linalg.slogdet(XtViX)[1] + r @ Vi @ r), b, XtViX
    v0 = np.log(np.var(y) / (len(Zs) + 1) + 1e-12)
    res = minimize(lambda th: nll(th)[0], np.full(len(Zs) + 1, v0), method="L-BFGS-B", bounds=[(-30, 5)] * (len(Zs) + 1))
    _, b, XtViX = nll(res.x)
    return b, np.sqrt(np.diag(np.linalg.inv(XtViX))), np.exp(res.x), res.success


def meta(d, bt, drop=None):
    out, var = [], []
    sel = ((d.kind == "recal") & (d.f1 == "abx_only") & (d.db != drop)).values
    dd = d[sel].reset_index(drop=True); bb = bt[sel]
    cols, names = [np.ones(len(dd))], ["intercept"]
    for f in FACT[1:] + ["t2", "model"]:
        lv = sorted(dd[f].unique()); cols.append(np.where(dd[f] == lv[1], 0.5, -0.5)); names.append(f"{f}:{lv[1]} vs {lv[0]}")
    ref = "test"
    for v in sorted(set(dd.db) - {ref}):
        cols.append((dd.db == v).astype(float).values); names.append(f"db:{v} vs {ref}")
    X = np.column_stack(cols)
    key1 = dd.pipeline + "|" + dd.t2; key2 = key1 + "|" + dd.db
    Zs = [pd.get_dummies(k).values.astype(float) for k in (key1, key2)]
    for mi, met in enumerate(["slope", "oe", "ici", "dnb", "auroc"]):
        # Known sampling covariance = joint-bootstrap covariance within each database (estimates on the same patients
        # are correlated; databases independent). Each estimate's replicates are winsorised at its 2.5/97.5
        # percentiles (rare extreme replicates in Zigong); non-finite replicates set to the winsorisation bound.
        # First run with independent SEs was degenerate (all tau2 at the bound) and is superseded.
        y = dd[met].values.astype(float); R = bb[:, :, mi].astype(float)
        with np.errstate(divide="ignore", invalid="ignore"):
            if met == "oe":
                y, R = np.log(y), np.log(R)
        R = np.where(np.isfinite(R), R, np.nan)
        lo, hi = np.nanpercentile(R, 2.5, axis=1)[:, None], np.nanpercentile(R, 97.5, axis=1)[:, None]
        R = np.clip(np.where(np.isnan(R), hi, R), lo, hi)
        # REML with the 384-dimensional bootstrap covariance was ill-conditioned (near-singular S, GLS estimates far
        # from the data, all tau2 at the bound) -> NOT used (deviation D4). Reported instead: OLS fixed effects on the
        # point estimates with percentile 95% intervals from refitting the same OLS in every joint replicate (this
        # carries the sampling correlation), and a moment estimate of residual heterogeneity beyond sampling noise.
        P = np.linalg.pinv(X); b = P @ y; Bb = P @ R                    # p, p x B
        res_pt = y - X @ b; res_rep = R - X @ Bb
        noise = np.mean(np.var(res_rep - res_rep.mean(1, keepdims=True), axis=1, ddof=1))
        for i, nm in enumerate(names):
            out.append({"scope": "without_" + drop if drop else "all", "metric": "log_oe" if met == "oe" else met, "term": nm, "estimate": b[i],
                        "lo95": np.percentile(Bb[i], 2.5), "hi95": np.percentile(Bb[i], 97.5)})
        var.append({"scope": "without_" + drop if drop else "all", "metric": "log_oe" if met == "oe" else met, "residual_var": float(np.var(res_pt, ddof=X.shape[1])),
                    "sampling_noise_var": float(noise),
                    "heterogeneity_beyond_noise": float(max(np.var(res_pt, ddof=X.shape[1]) - noise, 0)), "n": len(y)})
    return pd.DataFrame(out), pd.DataFrame(var)


def s1():
    rows = []
    for s in S1_SETS:
        if not os.path.exists(os.path.join(ROOT, "results", s, "SCORED.lock")):
            continue
        m = pd.read_csv(os.path.join(ROOT, "results", s, "eval_metrics.csv")); m = m[m.model.isin(["lr", "lgbm"])]
        m = m.assign(endpoint=m.pipeline.str.split("-").str[-1])
        z = np.load(os.path.join(ROOT, "results", s, "eval_bootstrap.npz")); idx = {n: i for i, n in enumerate(z["names"])}
        for grp, sel in [("all", m), *[(f"model={k}", v) for k, v in m.groupby("model")],
                         *[(f"endpoint={k}", v) for k, v in m.groupby("endpoint")]]:
            bt = z["boot"][[idx[k] for k in sel.pipeline + "-" + sel.t2 + "-" + sel.model]]   # fits x B x 5
            with np.errstate(invalid="ignore"):
                R = ((bt[:, :, 0] >= .8) & (bt[:, :, 0] <= 1.2) & (bt[:, :, 1] >= .8) & (bt[:, :, 1] <= 1.25)
                     & (bt[:, :, 2] <= .03) & (bt[:, :, 3] >= 0)).astype(float)
            piA = R.mean(0); Db = 2 * piA * (1 - piA); q = R.mean(1); Dw = (2 * q * (1 - q)).mean(); exc = Db - Dw
            v = sel.verdict3.value_counts(); pA, pU = v.get("A", 0) / len(sel), v.get("U", 0) / len(sel)
            rows.append({"set": s, "group": grp, "n_fits": len(sel), "A": int(v.get("A", 0)), "U": int(v.get("U", 0)),
                         "I": int(v.get("I", 0)), "D_3valued": 2 * pA * pU, "D_between_mean": Db.mean(), "D_within": Dw,
                         "excess": exc.mean(), "excess_lo90": np.percentile(exc, 5), "excess_hi90": np.percentile(exc, 95)})
    return pd.DataFrame(rows)


def s3():
    rows = []
    for s in ["test", "eicu", "nwicu", "zigong", "sicdb", "inspire"]:
        pc = os.path.join(ROOT, "results", s, "pipeline_cohorts.csv")
        if not os.path.exists(os.path.join(ROOT, "results", s, "SCORED.lock")):
            continue
        p = pd.read_csv(pc); p = p[p.n > 0]; p = p[p.endpoint == "hospital_death"]
        ids = {r.pipeline: set(pd.read_parquet(os.path.join(ROOT, "data", s, "pipelines", f"{r.pipeline}.parquet"),
                                               columns=["stay_id"]).stay_id) for r in p.itertuples()}
        rows.append({"set": s, "contrast": "all", "n_min": p.n.min(), "n_median": p.n.median(), "n_max": p.n.max(),
                     "mortality_min": (p.deaths / p.n).min(), "mortality_max": (p.deaths / p.n).max()})
        for f in ["f1", "f2", "f3", "f4", "f5", "landmark"]:
            J = []
            for a, b in itertools.combinations(p.itertuples(), 2):
                diff = [g for g in ["f1", "f2", "f3", "f4", "f5", "landmark"] if getattr(a, g) != getattr(b, g)]
                if diff == [f]:
                    A, B = ids[a.pipeline], ids[b.pipeline]; J.append(len(A & B) / len(A | B))
            if J:
                rows.append({"set": s, "contrast": f, "n_pairs": len(J), "jaccard_mean": np.mean(J),
                             "jaccard_min": np.min(J), "jaccard_max": np.max(J)})
    return pd.DataFrame(rows)


def main():
    t0 = time.time(); d, bt, used = load()
    m1, m2 = meta(d, bt), meta(d, bt, "zigong")   # without Zigong: POST HOC (D4)
    mr, mv = pd.concat([m1[0], m2[0]]), pd.concat([m1[1], m2[1]]); mr.to_csv(os.path.join(OUT, "meta_regression.csv"), index=False); mv.to_csv(os.path.join(OUT, "meta_variance.csv"), index=False)
    si = s1(); si.to_csv(os.path.join(OUT, "s1_instability.csv"), index=False)
    sc = s3(); sc.to_csv(os.path.join(OUT, "s3_cohorts.csv"), index=False)
    json.dump({"date": dt.datetime.now().isoformat(), "command": " ".join(sys.argv), "script_sha256": sha(__file__),
               "inputs": used, "runtime_s": round(time.time() - t0)},
              open(os.path.join(ROOT, "logs", f"secondary_{dt.datetime.now():%Y%m%d_%H%M%S}.json"), "w"), indent=1)
    pd.set_option("display.width", 220)
    print(mv.round(5).to_string(index=False))
    print(mr[mr.metric.isin(["log_oe", "ici", "dnb"])].round(4).to_string(index=False))
    print(si.round(3).to_string(index=False)); print(sc.round(3).to_string(index=False))
    print("runtime", round(time.time() - t0), "s")


if __name__ == "__main__":
    main()



