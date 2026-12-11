"""PH5 (post hoc; hypothesis in docs/posthoc_ph5_ph10_npj_review.md, written before this run): dependence of the
decomposition on the single fixed 50/50 split. 100 random splits of the union of stays per set (seed 20261211, same
split for every pipeline/model of a set); in each split logistic recalibration on the adaptation half and slope, O:E,
ICI, dNB(0.2) on the evaluation half (h3.metrics, as in evaluate.py); Shapley R2 in the primary scope on the point
estimates of each split. Reuses only the frozen predictions stored once by code/stage5/evaluate.py.
Outputs: results/analysis/posthoc_ph5_splits.csv (share per split), posthoc_ph5_summary.csv; log in logs/.
Run: .venv\\Scripts\\python.exe -I code\\analysis\\posthoc_ph5_splits.py
"""
import datetime as dt, glob, hashlib, json, os, sys, time, warnings
import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__)); CODE = os.path.dirname(HERE); ROOT = os.path.dirname(CODE)
sys.path[:0] = [HERE, os.path.join(CODE, "pilot"), os.path.join(CODE, "pipeline")]
from p1_shapley import design, shapley, FACT  # noqa: E402
from h3 import metrics, _logit, _wlogreg  # noqa: E402

R = 100; SEED = 20261211; SETS = ["test", "eicu", "nwicu", "zigong", "sicdb", "inspire"]
MET = ["slope", "oe", "ici", "dnb"]
OUT = os.path.join(ROOT, "results", "analysis")
sha = lambda p: hashlib.sha256(open(p, "rb").read()).hexdigest()
warnings.filterwarnings("ignore")


def per_set(s, k):
    D = os.path.join(ROOT, "data", s)
    pipes = {os.path.basename(f)[:-8]: pd.read_parquet(f, columns=["stay_id", "y"])
             for f in sorted(glob.glob(os.path.join(D, "pipelines", "*abx_only*.parquet")))}
    union = np.array(sorted({x for df in pipes.values() for x in df.stay_id}))
    rng = np.random.default_rng(SEED + k)
    A = np.zeros((R, len(union)), bool)
    for r in range(R):
        A[r, rng.permutation(len(union))[: len(union) // 2]] = True
    pos_of = pd.Series(np.arange(len(union)), index=union)
    pr = pd.read_parquet(os.path.join(D, "eval_predictions.parquet"))
    pr = pr[pr.model.str.startswith("abx_only") & pr.model.str.rsplit("-", n=1).str[-1].isin(["lr", "lgbm"])]
    rows = []
    for name, g in pr.groupby("model", sort=False):
        pid, t2, model = name.rsplit("-", 2)
        y = pipes[pid].set_index("stay_id").y.reindex(g.stay_id.values).values.astype(float)
        x = _logit(g.p.values); cols = pos_of.reindex(g.stay_id.values).values
        out = np.full((R, 4), np.nan)
        for r in range(R):
            ad = A[r, cols]
            try:
                cf = _wlogreg(np.column_stack([np.ones(ad.sum()), x[ad]]), y[ad], np.ones(ad.sum()))
                p = 1 / (1 + np.exp(-(cf[0] + cf[1] * x[~ad])))
                out[r] = metrics(p, y[~ad], np.ones((~ad).sum()))
            except Exception:
                pass
        rows.append({"db": s, "pipeline": pid, "t2": t2, "model": model, "vals": out})
    return rows


def main():
    t0 = time.time(); rows = []
    for k, s in enumerate(SETS):
        rows += per_set(s, k); print(s, len(rows), f"{time.time() - t0:.0f}s", flush=True)
    d = pd.DataFrame([{kk: v for kk, v in r.items() if kk != "vals"} for r in rows])
    V = np.stack([r["vals"] for r in rows])                                  # models x R x 4
    d[FACT] = d.pipeline.str.split("-", expand=True)
    X = design(d, {"pipeline": FACT + ["t2"], "database": ["db"], "model": ["model"], "db_x_pipeline": ["db_x_pipe"]})
    res = []
    for mi, met in enumerate(MET):
        Y = V[:, :, mi].astype(float)
        if met == "oe":
            Y = np.log(Y)
        ok = np.isfinite(Y).all(0)
        phi, full = shapley(X, Y[:, ok])
        for g, v in {**phi, "residual": 1 - full}.items():
            for r, val in zip(np.where(ok)[0], v):
                res.append({"metric": met, "group": g, "split": int(r), "share": val})
    r = pd.DataFrame(res); r.to_csv(os.path.join(OUT, "posthoc_ph5_splits.csv"), index=False)
    w = r.pivot_table(index=["metric", "split"], columns="group", values="share")
    summ = r.groupby(["metric", "group"]).share.agg(median="median", p025=lambda x: np.percentile(x, 2.5),
                                                     p975=lambda x: np.percentile(x, 97.5), n_splits="size").reset_index()
    dom = (w["database"] > w["pipeline"]).groupby("metric").mean().rename("share_splits_db_gt_pipeline")
    summ = summ.merge(dom.reset_index(), on="metric")
    summ.to_csv(os.path.join(OUT, "posthoc_ph5_summary.csv"), index=False)
    log = {"date": dt.datetime.now().isoformat(), "command": " ".join(sys.argv), "script_sha256": sha(__file__),
           "hypothesis": "docs/posthoc_ph5_ph10_npj_review.md", "seed": SEED, "R": R, "n_models": len(d),
           "runtime_s": round(time.time() - t0)}
    json.dump(log, open(os.path.join(ROOT, "logs", f"posthoc_ph5_splits_{dt.datetime.now():%Y%m%d_%H%M%S}.json"), "w"),
              indent=1)
    print(summ[summ.group.isin(["database", "pipeline", "db_x_pipeline"])].round(3).to_string(index=False))


if __name__ == "__main__":
    main()
