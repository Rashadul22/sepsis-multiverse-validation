"""POST HOC PH2 (literature review 2 Dec 2026): leave-one-database-out Shapley R2. The P1 joint decomposition
(common support, recalibrated and raw) is repeated with each scored database left out in turn, to show how much the
database share depends on any single database. Same functions, estimates and bootstrap replicates as p1_shapley.py;
nothing is re-scored. Output: results/analysis/posthoc_lodo_shapley.csv; log in logs/.
Run: .venv\\Scripts\\python.exe code\\analysis\\posthoc_lodo_shapley.py
"""
import datetime as dt, json, os, sys, time
import numpy as np
import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from p1_shapley import load, design, shapley, FACT, MET, OUT, ROOT, sha  # noqa: E402


def main():
    t0 = time.time(); d, bt, used = load(); res = []
    for left in sorted(d.db.unique()):
        for kind in ["recal", "raw"]:
            sel = (d.kind == kind) & (d.f1 == "abx_only") & (d.db != left)
            dd, bb = d[sel].reset_index(drop=True), bt[sel.values]
            for mi, met in enumerate(MET):
                if kind == "raw" and met == "auroc":
                    continue
                y = dd[met].values.astype(float); Yb = bb[:, :, mi].astype(float)
                if met == "oe":
                    y, Yb = np.log(y), np.log(Yb)
                ok = np.isfinite(Yb).all(0); Y = np.column_stack([y, Yb[:, ok]])
                X = design(dd, {"pipeline": FACT + ["t2"], "database": ["db"], "model": ["model"],
                                "db_x_pipeline": ["db_x_pipe"]})
                phi, full = shapley(X, Y)
                for g, v in {**phi, "residual": 1 - full}.items():
                    res.append({"left_out": left, "kind": kind, "metric": met, "group": g, "share": v[0],
                                "lo95": np.percentile(v[1:], 2.5), "hi95": np.percentile(v[1:], 97.5),
                                "n_databases": dd.db.nunique(), "B_used": int(ok.sum())})
    r = pd.DataFrame(res); f = os.path.join(OUT, "posthoc_lodo_shapley.csv"); r.to_csv(f, index=False)
    json.dump({"date": dt.datetime.now().isoformat(), "label": "POST HOC PH2", "script_sha256": sha(__file__),
               "inputs": used, "output_sha256": sha(f), "runtime_s": round(time.time() - t0)},
              open(os.path.join(ROOT, "logs", f"posthoc_lodo_shapley_{dt.datetime.now():%Y%m%d_%H%M%S}.json"), "w"),
              indent=1)
    q = r[(r.kind == "recal") & (r.group.isin(["database", "pipeline"]))]
    print(q.pivot_table(index=["left_out", "group"], columns="metric", values="share").round(2).to_string())


if __name__ == "__main__":
    main()
