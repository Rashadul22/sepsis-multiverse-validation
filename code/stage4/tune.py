"""Stage 4 step 1 (protocol section 5): ONE-TIME hyperparameter tuning on the reference pipeline, MIMIC-IV development
data only. Reference pipeline: abx_culture-none-w48_24-zero-missing_zero-icu24-hospital_death, T2 = ffill_mean.
5-fold patient-level CV (each patient has one stay), objective = log loss. Grids fixed in the protocol:
  LR C in {0.01, 0.1, 1};
  LightGBM: learning_rate {0.03, 0.1} x num_leaves {15, 31, 63} x min_child_samples {20, 100} x n_estimators {200, 500}.
Output: results/dev/tuning_cv.csv (all configs) and code/stage4/frozen_hyperparameters.json (chosen; then FIXED).
Run: set SEPSIS_SET=dev; .venv\\Scripts\\python.exe code\\stage4\\tune.py
"""
import hashlib, itertools, json, os, sys, time
import numpy as np
import pandas as pd
import lightgbm as lgb
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import log_loss
from sklearn.model_selection import StratifiedKFold
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

os.environ.setdefault("SEPSIS_SET", "dev")
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(os.path.dirname(HERE), "pilot"))
from concepts import build, D, ROOT  # noqa: E402
from h3 import features, SEED  # noqa: E402

REF = "abx_culture-none-w48_24-zero-missing_zero-icu24-hospital_death"
t_start = time.time()
df = pd.read_parquet(os.path.join(D, "pipelines", f"{REF}.parquet")); df["t0"] = pd.to_datetime(df.t0)
X = features(build(), df[["stay_id", "t0"]], "ffill_mean"); y = df.y.values
folds = list(StratifiedKFold(5, shuffle=True, random_state=SEED).split(X, y))


def cv(make):
    ll = []
    for tr, te in folds:
        m = make(); m.fit(X.iloc[tr], y[tr]); ll.append(log_loss(y[te], m.predict_proba(X.iloc[te])[:, 1]))
    return float(np.mean(ll)), float(np.std(ll))


rows = []
for C in [0.01, 0.1, 1]:
    mu, sd = cv(lambda: make_pipeline(SimpleImputer(strategy="median"), StandardScaler(),
                                      LogisticRegression(max_iter=5000, C=C)))
    rows.append({"model": "lr", "params": json.dumps({"C": C}), "cv_logloss": mu, "sd": sd})
for lr_, nl, mcs, ne in itertools.product([0.03, 0.1], [15, 31, 63], [20, 100], [200, 500]):
    p = dict(learning_rate=lr_, num_leaves=nl, min_child_samples=mcs, n_estimators=ne, subsample=0.8,
             subsample_freq=1, colsample_bytree=0.8, random_state=SEED, verbose=-1)
    mu, sd = cv(lambda: lgb.LGBMClassifier(**p))
    rows.append({"model": "lgbm", "params": json.dumps(p), "cv_logloss": mu, "sd": sd})
    print(f"lgbm {lr_} {nl} {mcs} {ne}: {mu:.4f} ({time.time()-t_start:.0f}s)", flush=True)
res = pd.DataFrame(rows)
os.makedirs(os.path.join(ROOT, "results", "dev"), exist_ok=True)
res.to_csv(os.path.join(ROOT, "results", "dev", "tuning_cv.csv"), index=False)
best = {m: json.loads(g.sort_values("cv_logloss").iloc[0].params) for m, g in res.groupby("model")}
out = {"reference_pipeline": REF, "t2": "ffill_mean", "n_stays": int(len(df)), "deaths": int(y.sum()),
       "cv": "5-fold stratified, seed 20261125, log loss", "chosen": best,
       "script_sha256": hashlib.sha256(open(__file__, "rb").read()).hexdigest(),
       "date": pd.Timestamp.now().isoformat(), "runtime_s": round(time.time() - t_start)}
json.dump(out, open(os.path.join(HERE, "frozen_hyperparameters.json"), "w"), indent=1)
print(res.sort_values("cv_logloss").groupby("model").head(3).to_string(index=False))
print("chosen:", best)
