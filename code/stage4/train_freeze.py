"""Stage 4 step 2 (protocol section 5): train every pipeline x T2 x model ONCE on the full MIMIC-IV development cohort
with the frozen hyperparameters, run the leakage audit, save and hash all models. Development data only.

Feature tables are built once per t0 definition (icu24, onset24 per F1 level) and subset per pipeline; the pipeline's
own t0 is asserted to match. Outputs:
  models/<pipeline>-<t2>-<model>.joblib  (fitted model + feature column list)
  models/MANIFEST.csv                    (n, deaths, audit PASS, sha256 per model)
  logs/train_freeze_<ts>.json
Run: set SEPSIS_SET=dev; .venv\\Scripts\\python.exe code\\stage4\\train_freeze.py
"""
import glob, hashlib, json, os, sys, time, datetime as dt
import joblib
import numpy as np
import pandas as pd
import lightgbm as lgb
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

os.environ.setdefault("SEPSIS_SET", "dev")
HERE = os.path.dirname(os.path.abspath(__file__)); CODE = os.path.dirname(HERE)
sys.path[:0] = [os.path.join(CODE, "pilot"), os.path.join(CODE, "pipeline"), CODE]
from concepts import build, D, ROOT  # noqa: E402
from h3 import features, PHYS  # noqa: E402
from leakage_audit import audit  # noqa: E402
from sepsis_sofa import suspicion  # noqa: E402

HP = json.load(open(os.path.join(HERE, "frozen_hyperparameters.json")))["chosen"]
MOD = os.path.join(ROOT, "models"); os.makedirs(MOD, exist_ok=True)
t_start = time.time()
ev = build()
c = pd.read_parquet(os.path.join(D, "cohort.parquet")); c["intime"] = pd.to_datetime(c.intime)
t0_tables = {"icu24": c[["stay_id"]].assign(t0=c.intime + pd.Timedelta(hours=24))}
for f1 in ["abx_only", "abx_culture"]:
    s = suspicion(ev, f1); t0_tables[f"onset24_{f1}"] = pd.DataFrame({"stay_id": s.stay_id,
                                                                       "t0": s.t_susp + pd.Timedelta(hours=24)})
feat = {(k, t2): features(ev, v, t2) for k, v in t0_tables.items() for t2 in ["ffill_mean", "indicators"]}
print(f"feature tables built ({time.time()-t_start:.0f}s)", flush=True)
phys = ev[ev.feature.isin(PHYS)]
rows, files = [], sorted(glob.glob(os.path.join(D, "pipelines", "*.parquet")))
for f in files:
    pid = os.path.basename(f)[:-8]; parts = pid.split("-")
    df = pd.read_parquet(f); df["t0"] = pd.to_datetime(df.t0)
    key = "icu24" if parts[5] == "icu24" else f"onset24_{parts[0]}"
    ref = t0_tables[key].set_index("stay_id").t0.reindex(df.stay_id)
    assert (ref.values == df.t0.values).all(), f"t0 mismatch {pid}"
    # leakage audit on the rows that build this pipeline's features
    r = phys.merge(df[["stay_id", "t0"]], on="stay_id")
    r = r[(r.t_measured >= r.t0 - pd.Timedelta(hours=24)) & (r.t_available <= r.t0)]
    a = audit(r[["stay_id", "feature", "t_measured", "t_available", "source_table", "date_only"]],
              df[["stay_id", "t0"]])
    for t2 in ["ffill_mean", "indicators"]:
        X = feat[(key, t2)].reindex(df.stay_id); y = df.y.values
        for mname in ["lr", "lgbm"]:
            m = (make_pipeline(SimpleImputer(strategy="median"), StandardScaler(),
                               LogisticRegression(max_iter=5000, **HP["lr"]))
                 if mname == "lr" else lgb.LGBMClassifier(**HP["lgbm"]))
            m.fit(X, y)
            path = os.path.join(MOD, f"{pid}-{t2}-{mname}.joblib")
            joblib.dump({"model": m, "columns": list(X.columns), "pipeline": pid, "t2": t2}, path)
            rows.append({"pipeline": pid, "t2": t2, "model": mname, "n": len(df), "deaths": int(y.sum()),
                         "audit_pass": a["PASS"], "sha256": hashlib.sha256(open(path, "rb").read()).hexdigest()})
    print(f"{pid} audit={a['PASS']} ({time.time()-t_start:.0f}s)", flush=True)
man = pd.DataFrame(rows); man.to_csv(os.path.join(MOD, "MANIFEST.csv"), index=False)
json.dump({"date": dt.datetime.now().isoformat(), "command": " ".join(sys.argv), "n_models": len(man),
           "all_audits_pass": bool(man.audit_pass.all()), "hyperparameters": HP,
           "manifest_sha256": hashlib.sha256(open(os.path.join(MOD, "MANIFEST.csv"), "rb").read()).hexdigest(),
           "script_sha256": hashlib.sha256(open(__file__, "rb").read()).hexdigest(),
           "runtime_s": round(time.time() - t_start)},
          open(os.path.join(ROOT, "logs", f"train_freeze_{dt.datetime.now():%Y%m%d_%H%M%S}.json"), "w"), indent=1)
print("models:", len(man), "all audits pass:", bool(man.audit_pass.all()), f"runtime {time.time()-t_start:.0f}s")
