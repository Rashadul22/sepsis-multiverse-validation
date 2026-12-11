"""PH13 (post hoc, hypothesis in docs/posthoc_ph11_ph13.md, written before this run): PH7 WITHOUT Zigong.
Copied from posthoc_ph7_snb.py on 12 Dec 2026; only the set list, the comparison scope and output names changed.
PH7 text follows. PH7 (post hoc, hypothesis in docs/posthoc_ph5_ph10_npj_review.md, written before this run): prevalence-standardised
net benefit sNB = dNB(0.2) / prevalence of the evaluation half (per replicate), Shapley R2 in the primary scope.
Adapted from PH4 (posthoc_nb_thresholds.py).
No model is re-run and no new outcome is read: reuses the frozen predictions written ONCE by code/stage5/evaluate.py
(data/<set>/eval_predictions.parquet, with the stored adaptation flag) and the pipeline labels. The joint bootstrap
weights are regenerated with the same seed and stay order; dNB at 0.2 must reproduce eval_bootstrap.npz.
Outputs (aggregates only): results/analysis/posthoc_ph7_snb.csv (Shapley shares), posthoc_ph7_material.csv,
posthoc_ph7_points.csv (dNB and sNB per model); log in logs/.
Run: .venv\\Scripts\\python.exe -I code\\analysis\\posthoc_ph7_snb.py
"""
import datetime as dt, glob, hashlib, json, os, sys, time
import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__)); CODE = os.path.dirname(HERE); ROOT = os.path.dirname(CODE)
sys.path[:0] = [HERE]
from p1_shapley import design, shapley, FACT, PRIMARY  # noqa: E402

SEED = 20261125; B = 1000; THRS = [0.20]
SETS = ["test", "eicu", "nwicu", "sicdb", "inspire"]  # PH13: no Zigong
OUT = os.path.join(ROOT, "results", "analysis")
sha = lambda p: hashlib.sha256(open(p, "rb").read()).hexdigest()


def logit(p):
    p = np.clip(p, 1e-6, 1 - 1e-6); return np.log(p / (1 - p))


def wlogreg_many(Z, y, W, it=25):
    """IRLS logistic regression for every row of W (R x n) at once; same update as h3._wlogreg."""
    R = W.shape[0]; b = np.zeros((R, Z.shape[1]))
    for _ in range(it):
        mu = 1 / (1 + np.exp(-(b @ Z.T))); w = W * mu * (1 - mu) + 1e-9
        H = np.einsum("rn,ni,nj->rij", w, Z, Z) + 1e-6 * np.eye(Z.shape[1])
        g = np.einsum("rn,ni->ri", W * (y - mu), Z)
        step = np.linalg.solve(H, g[..., None])[..., 0]; b += step
        if np.abs(step).max() < 1e-7:
            break
    return b


def dnb(P, y, W, t):
    """P, W: R x n. Returns R array."""
    n = W.sum(1); odds = t / (1 - t); pos = P >= t
    nb = ((W * (pos & (y == 1))).sum(1) - (W * (pos & (y == 0))).sum(1) * odds) / n
    prev = (W * y).sum(1) / n
    return nb - np.maximum(prev - (1 - prev) * odds, 0.0)


def per_set(s):
    D = os.path.join(ROOT, "data", s)
    files = sorted(glob.glob(os.path.join(D, "pipelines", "*.parquet")))
    pipes = {os.path.basename(f)[:-8]: pd.read_parquet(f, columns=["stay_id", "y"]) for f in files}
    union = np.array(sorted({x for df in pipes.values() for x in df.stay_id}))
    Wall = np.random.default_rng(SEED).multinomial(len(union), np.ones(len(union)) / len(union),
                                                   size=B).astype(np.float32)
    pos_of = pd.Series(np.arange(len(union)), index=union)
    pr = pd.read_parquet(os.path.join(D, "eval_predictions.parquet"))
    z = np.load(os.path.join(ROOT, "results", s, "eval_bootstrap.npz")); idx = {n: i for i, n in enumerate(z["names"])}
    rows, boots, maxdiff = [], [], 0.0
    for name, g in pr.groupby("model", sort=False):
        pid, t2, model = name.rsplit("-", 2)
        df = pipes[pid].set_index("stay_id").reindex(g.stay_id.values)
        y = df.y.values.astype(float); ad = g.adapt.values.astype(bool)
        Wb = Wall[:, pos_of.reindex(g.stay_id.values).values].astype(float)
        x = logit(g.p.values); Za = np.column_stack([np.ones(ad.sum()), x[ad]]); xe, ye = x[~ad], y[~ad]
        one = np.ones((1, len(y)))
        Wfit = np.vstack([one[:, ad], Wb[:, ad]]); cf = wlogreg_many(Za, y[ad], Wfit)
        P = 1 / (1 + np.exp(-(cf[:, :1] + cf[:, 1:2] * xe[None, :])))
        We = np.vstack([one[:, ~ad], Wb[:, ~ad]])
        d02 = dnb(P, ye, We, 0.20); prev = (We * ye).sum(1) / We.sum(1)
        vals = np.column_stack([d02, d02 / prev])                            # (1+B) x 2: dNB, sNB
        ref = z["boot"][idx[name]][:, 3]
        maxdiff = max(maxdiff, float(np.nanmax(np.abs(vals[1:, 0] - ref))))
        rows.append({"db": s, "pipeline": pid, "t2": t2, "model": model,
                     "dnb": vals[0, 0], "snb": vals[0, 1]})
        boots.append(vals[1:])
    return rows, boots, maxdiff


def main():
    t0 = time.time(); rows, boots, check = [], [], {}
    for s in SETS:
        if not os.path.exists(os.path.join(ROOT, "results", s, "SCORED.lock")):
            continue
        r, b, md = per_set(s); rows += r; boots += b; check[s] = md
        print(s, len(r), "models, max |dNB0.20 - stored|", f"{md:.2e}", f"({time.time()-t0:.0f}s)", flush=True)
        assert md < 1e-6, f"reproduction check failed for {s}: {md}"
    d = pd.DataFrame(rows); bt = np.stack(boots)                      # models x B x 3
    d[FACT] = d.pipeline.str.split("-", expand=True)
    d.to_csv(os.path.join(OUT, "posthoc_ph13_points.csv"), index=False)
    sel = (d.f1 == "abx_only").values
    dd, bb = d[sel].reset_index(drop=True), bt[sel]
    groups = {"pipeline": FACT + ["t2"], "database": ["db"], "model": ["model"], "db_x_pipeline": ["db_x_pipe"]}
    X = design(dd, groups); res = []
    for k, t in enumerate(["dnb", "snb"]):
        Y = np.column_stack([dd[t].values, bb[:, :, k]])
        ok = np.isfinite(Y).all(0); Y = Y[:, ok]
        phi, full = shapley(X, Y)
        for g, v in {**phi, "residual": 1 - full}.items():
            res.append({"scope": "common_support_no_zigong", "kind": "recal", "metric": t, "group": g,
                        "share": v[0], "lo95": np.percentile(v[1:], 2.5), "hi95": np.percentile(v[1:], 97.5),
                        "n_estimates": len(dd), "n_databases": dd.db.nunique(), "B_used": int(ok.sum()) - 1})
    r = pd.DataFrame(res); r.to_csv(os.path.join(OUT, "posthoc_ph13_snb.csv"), index=False)
    # materiality with dNB replaced, other primary metrics from the primary P1 run
    p1 = pd.read_csv(os.path.join(OUT, "p1_shapley.csv"))
    p1 = p1[(p1.scope == "common_support_no_zigong") & (p1.kind == "recal") & (p1.analysis == "joint")
            & p1.metric.isin([m for m in PRIMARY if m != "dnb"]) & (p1.group != "residual")]
    mat = []
    for t in ["dnb", "snb"]:
        q = pd.concat([p1[["metric", "group", "lo95"]],
                       r[(r.metric == t) & (r.group != "residual")][["metric", "group", "lo95"]]])
        for g, gg in q.groupby("group"):
            n = int((gg.lo95 >= 0.10).sum())
            mat.append({"nb_metric": t, "group": g, "n_primary_metrics_lo95_ge_0.10": n, "material": n >= 2})
    pd.DataFrame(mat).to_csv(os.path.join(OUT, "posthoc_ph13_material.csv"), index=False)
    log = {"date": dt.datetime.now().isoformat(), "command": " ".join(sys.argv), "script_sha256": sha(__file__),
           "hypothesis": "docs/posthoc_ph11_ph13.md", "seed": SEED, "B": B, "thresholds": THRS,
           "reproduction_max_abs_diff": check, "n_models": len(d), "runtime_s": round(time.time() - t0)}
    json.dump(log, open(os.path.join(ROOT, "logs", f"posthoc_ph13_snb_nozig_{dt.datetime.now():%Y%m%d_%H%M%S}.json"),
                        "w"), indent=1)
    print(r.pivot_table(index="group", columns="metric", values="share").round(3).to_string())
    print(r[r.group.isin(["database", "pipeline"])][["metric", "group", "share", "lo95", "hi95"]].round(3)
          .to_string(index=False))
    print(pd.DataFrame(mat).to_string(index=False))


if __name__ == "__main__":
    main()
