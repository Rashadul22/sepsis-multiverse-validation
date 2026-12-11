"""POST HOC experiment PH1 (docs/posthoc_mismatch_hypothesis.md, written before this script was run, 2 Dec 2026):
mismatched cohort definitions on MIMIC-IV DEVELOPMENT data only. A model trained under definition A is applied to the
cohort of definition B (one factor switched) and compared with the model trained under B. 5-fold CV by a hash of
stay_id; no recalibration; paired stay-level bootstrap (B = 500). Aggregates only.
Output: results/analysis/posthoc_mismatch.csv; log in logs/.
Run: set SEPSIS_SET=dev; .venv\\Scripts\\python.exe code\\analysis\\posthoc_mismatch.py
"""
import datetime as dt, hashlib, json, os, sys, time
import numpy as np
import pandas as pd
import lightgbm as lgb
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import roc_auc_score
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from statsmodels.nonparametric.smoothers_lowess import lowess

os.environ["SEPSIS_SET"] = "dev"
HERE = os.path.dirname(os.path.abspath(__file__)); CODE = os.path.dirname(HERE)
sys.path[:0] = [os.path.join(CODE, "pilot"), os.path.join(CODE, "pipeline"), CODE]
from concepts import build, D, ROOT  # noqa: E402
from h3 import features  # noqa: E402

HP = json.load(open(os.path.join(CODE, "stage4", "frozen_hyperparameters.json")))["chosen"]
B, SEED, K = 500, 20261202, 5
REF = ["abx_only", "none", "w48_24", "zero", "missing_zero", "icu24", "hospital_death"]
ALT = ["abx_culture", "abx_2days", "w24_12", "prior24", "min4of6", "onset24", "icu_death"]
NAMES = ["F1", "F2", "F3", "F4", "F5", "L", "E"]


def pid(levels):
    return "-".join(levels)


def fold(stay):
    return np.array([int(hashlib.sha256(str(s).encode()).hexdigest(), 16) % K for s in stay])


def logit(p):
    p = np.clip(p, 1e-6, 1 - 1e-6); return np.log(p / (1 - p))


def metrics(y, p):
    lp = logit(p); X = np.c_[np.ones_like(lp), lp]; b = np.zeros(2)
    for _ in range(25):
        mu = 1 / (1 + np.exp(-X @ b)); W = mu * (1 - mu) + 1e-9
        step = np.linalg.solve(X.T @ (X * W[:, None]) + 1e-8 * np.eye(2), X.T @ (y - mu)); b += step
        if np.abs(step).max() < 1e-8:
            break
    sm = lowess(y, p, frac=0.75, it=0, delta=0.005 * (p.max() - p.min()), return_sorted=False)
    return {"auroc": roc_auc_score(y, p), "slope": b[1], "log_oe": np.log(y.mean() / p.mean()),
            "ici": float(np.mean(np.abs(sm - p)))}


def make(m):
    return (make_pipeline(SimpleImputer(strategy="median"), StandardScaler(), LogisticRegression(max_iter=5000, **HP["lr"]))
            if m == "lr" else lgb.LGBMClassifier(**HP["lgbm"]))


def main():
    t0_ = time.time(); ev = build()
    print(f"concepts built ({time.time()-t0_:.0f}s)", flush=True)
    need = {pid(REF)} | {pid(REF[:i] + [ALT[i]] + REF[i + 1:]) for i in range(7)}
    P = {}
    for p_ in need:
        df = pd.read_parquet(os.path.join(D, "pipelines", p_ + ".parquet")); df["t0"] = pd.to_datetime(df.t0)
        X = features(ev, df[["stay_id", "t0"]], "ffill_mean")
        P[p_] = (df.reset_index(drop=True), X.reset_index(drop=True), fold(df.stay_id.values))
    print(f"features built ({time.time()-t0_:.0f}s)", flush=True)
    oof = {}  # (train_pid, eval_pid, model) -> predictions on eval cohort

    def predict(tr, evp, m):
        key = (tr, evp, m)
        if key in oof:
            return oof[key]
        dtr, Xtr, ftr = P[tr]; dev_, Xev, fev = P[evp]; pred = np.full(len(dev_), np.nan)
        for k in range(K):
            mod = make(m).fit(Xtr[ftr != k], dtr.y.values[ftr != k])
            Xe = Xev[fev == k].reindex(columns=Xtr.columns)
            pred[fev == k] = mod.predict_proba(Xe)[:, 1]
        oof[key] = pred; return pred

    rng = np.random.default_rng(SEED); rows = []
    for i, nm in enumerate(NAMES):
        a, b_ = pid(REF), pid(REF[:i] + [ALT[i]] + REF[i + 1:])
        for direction, (tr_mis, evp) in {"ref_to_alt": (a, b_), "alt_to_ref": (b_, a)}.items():
            y = P[evp][0].y.values.astype(float)
            for m in ["lr", "lgbm"]:
                pm, px = predict(evp, evp, m), predict(tr_mis, evp, m)
                mm, mx = metrics(y, pm), metrics(y, px)
                bs = []
                for _ in range(B):
                    ix = rng.integers(0, len(y), len(y))
                    if y[ix].sum() < 10:
                        continue
                    a1, a2 = metrics(y[ix], pm[ix]), metrics(y[ix], px[ix]); bs.append({k: a2[k] - a1[k] for k in a1})
                bs = pd.DataFrame(bs)
                for met in mm:
                    rows.append({"factor": nm, "direction": direction, "model": m, "metric": met,
                                 "train_definition": tr_mis, "eval_definition": evp, "n_eval": len(y),
                                 "deaths_eval": int(y.sum()), "matched": mm[met], "mismatched": mx[met],
                                 "diff": mx[met] - mm[met], "lo95": bs[met].quantile(.025),
                                 "hi95": bs[met].quantile(.975), "B_used": len(bs)})
                print(f"{nm} {direction} {m} done ({time.time()-t0_:.0f}s)", flush=True)
    out = pd.DataFrame(rows); out.to_csv(os.path.join(ROOT, "results", "analysis", "posthoc_mismatch.csv"), index=False)
    json.dump({"date": dt.datetime.now().isoformat(), "label": "POST HOC PH1", "B": B, "seed": SEED, "K": K,
               "script_sha256": hashlib.sha256(open(__file__, "rb").read()).hexdigest(),
               "runtime_s": round(time.time() - t0_)},
              open(os.path.join(ROOT, "logs", f"posthoc_mismatch_{dt.datetime.now():%Y%m%d_%H%M%S}.json"), "w"), indent=1)
    print(out[out.metric.isin(["auroc", "log_oe"])].round(3).to_string(index=False))


if __name__ == "__main__":
    main()
