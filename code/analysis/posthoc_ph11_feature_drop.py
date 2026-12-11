"""PH11 (post hoc, hypothesis in docs/posthoc_ph11_ph13.md, written before this run): missing predictors versus
setting, on MIMIC-IV DEVELOPMENT data only. Reference pipeline (antibiotic-only twin), 5-fold CV by a hash of stay_id
(as PH3), frozen hyperparameters, T2 = summaries (ffill_mean features). Models trained on all predictors are evaluated
on the held-out fold (a) with all predictors, (b) with the NWICU-missing predictors (gcs, fio2, pao2) set to missing,
(c) with the SICdb-missing predictor (gcs) set to missing; (b2), (c2): models retrained without those predictors.
AUROC difference from (a) with 95% paired stay-level bootstrap intervals (B = 500). No evaluation data are touched.
Output: results/analysis/posthoc_ph11_feature_drop.csv; log in logs/.
Run: .venv\\Scripts\\python.exe code\\analysis\\posthoc_ph11_feature_drop.py
"""
import datetime as dt, hashlib, json, os, sys, time
import numpy as np
import pandas as pd
from sklearn.metrics import roc_auc_score

os.environ["SEPSIS_SET"] = "dev"
HERE = os.path.dirname(os.path.abspath(__file__)); CODE = os.path.dirname(HERE)
sys.path[:0] = [HERE, os.path.join(CODE, "pilot"), os.path.join(CODE, "pipeline"), CODE]
from concepts import build, D, ROOT  # noqa: E402
from h3 import features  # noqa: E402
from posthoc_mismatch import make, fold, K  # noqa: E402  (same models, hyperparameters and folds as PH3)

B, SEED = 500, 20261212
REF = "abx_only-none-w48_24-zero-missing_zero-icu24-hospital_death"
DROP = {"nwicu": ["gcs", "fio2", "pao2"], "sicdb": ["gcs"]}


def cols(X, vars_):
    return [c for c in X.columns if c.split("_", 1)[1] in vars_]


def main():
    t0 = time.time(); ev = build(); print(f"concepts built ({time.time()-t0:.0f}s)", flush=True)
    df = pd.read_parquet(os.path.join(D, "pipelines", REF + ".parquet")); df["t0"] = pd.to_datetime(df.t0)
    X = features(ev, df[["stay_id", "t0"]], "ffill_mean").reset_index(drop=True)
    y = df.y.values.astype(int); f = fold(df.stay_id.values)
    print(f"features {X.shape}, deaths {y.sum()} ({time.time()-t0:.0f}s)", flush=True)
    rng = np.random.default_rng(SEED); rows = []
    for m in ["lr", "lgbm"]:
        P = {k: np.full(len(y), np.nan) for k in ["all", "nwicu_masked", "sicdb_masked", "nwicu_retrained", "sicdb_retrained"]}
        for k in range(K):
            tr, te = f != k, f == k
            mod = make(m).fit(X[tr], y[tr]); P["all"][te] = mod.predict_proba(X[te])[:, 1]
            for db, v in DROP.items():
                Xm = X[te].copy(); Xm[cols(X, v)] = np.nan
                P[f"{db}_masked"][te] = mod.predict_proba(Xm)[:, 1]
                keep = [c for c in X.columns if c not in cols(X, v)]
                P[f"{db}_retrained"][te] = make(m).fit(X.loc[tr, keep], y[tr]).predict_proba(X.loc[te, keep])[:, 1]
        base = roc_auc_score(y, P["all"])
        idx = [rng.integers(0, len(y), len(y)) for _ in range(B)]
        for k, p in P.items():
            a = roc_auc_score(y, p)
            bs = np.array([roc_auc_score(y[i], p[i]) - roc_auc_score(y[i], P["all"][i]) for i in idx])
            rows.append({"model": m, "variant": k, "n": len(y), "deaths": int(y.sum()), "auroc": a,
                         "diff_vs_all": a - base, "lo95": np.percentile(bs, 2.5), "hi95": np.percentile(bs, 97.5), "B": B})
        print(f"{m} done ({time.time()-t0:.0f}s)", flush=True)
    out = pd.DataFrame(rows)
    out.to_csv(os.path.join(ROOT, "results", "analysis", "posthoc_ph11_feature_drop.csv"), index=False)
    json.dump({"date": dt.datetime.now().isoformat(), "label": "POST HOC PH11", "command": " ".join(sys.argv),
               "hypothesis": "docs/posthoc_ph11_ph13.md", "B": B, "seed": SEED, "K": K, "dropped": DROP,
               "n": len(y), "script_sha256": hashlib.sha256(open(__file__, "rb").read()).hexdigest(),
               "runtime_s": round(time.time() - t0)},
              open(os.path.join(ROOT, "logs", f"posthoc_ph11_{dt.datetime.now():%Y%m%d_%H%M%S}.json"), "w"), indent=1)
    print(out.round(3).to_string(index=False))


if __name__ == "__main__":
    main()
