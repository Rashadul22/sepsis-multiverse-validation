"""H2 on real pilot data (pilot_plan.md): leakage audit on the strict feature rows, 3 planted real leaks, and the
canary (availability-time features vs charttime features with a window that crosses t0).

Pipeline used here (only for H2): t0 = ICU admission + 24 h; eligible if alive and still in ICU at t0;
features = min/max/mean/last of physiological concepts in [t0-24 h, t0]; outcome = hospital death.
pilot-train = anchor_year_group 2008-2016, pilot-pseudo-external = 2017-2022 (development data only).
Only aggregates are printed/saved: results/pilot/h2_real.csv.
"""
import os, sys
import numpy as np
import pandas as pd
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import roc_auc_score
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.impute import SimpleImputer

HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); sys.path.insert(0, os.path.dirname(HERE))
from concepts import build, D, ROOT  # noqa: E402
from leakage_audit import audit  # noqa: E402

PHYS = ["hr", "sbp", "map", "rr", "spo2", "temp", "fio2", "gcs", "lactate", "creatinine", "bilirubin", "platelets",
        "wbc", "bun", "sodium", "potassium", "glucose", "bicarbonate", "pao2", "hemoglobin"]

c = pd.read_parquet(os.path.join(D, "cohort.parquet")).merge(pd.read_parquet(os.path.join(D, "yeargroup.parquet")),
                                                              on="subject_id")
for k in ("intime", "outtime", "deathtime"):
    c[k] = pd.to_datetime(c[k])
c["t0"] = c.intime + pd.Timedelta(hours=24)
elig = c[(c.outtime > c.t0) & (c.deathtime.isna() | (c.deathtime > c.t0))].copy()
ev = build()
ev = ev[ev.stay_id.isin(elig.stay_id)].merge(elig[["stay_id", "t0"]], on="stay_id")


def feats(time_col, end_h):
    w = ev[ev.feature.isin(PHYS) & (ev.t_measured >= ev.t0 - pd.Timedelta(hours=24))
           & (ev[time_col] <= ev.t0 + pd.Timedelta(hours=end_h))]
    rows = w
    g = w.sort_values("t_measured").groupby(["stay_id", "feature"]).value
    X = pd.concat({"min": g.min(), "max": g.max(), "mean": g.mean(), "last": g.last()}, axis=1).unstack("feature")
    X.columns = [f"{a}_{b}" for a, b in X.columns]
    return X.reindex(elig.stay_id), rows


res = {"eligible_stays": len(elig), "eligible_deaths": int(elig.hospital_expire_flag.sum())}
X_strict, rows_strict = feats("t_available", 0)
a = audit(rows_strict[["stay_id", "feature", "t_measured", "t_available", "source_table", "date_only"]],
          elig[["stay_id", "t0"]])
res["audit_strict_PASS"] = a["PASS"]
res.update({f"strict_{k}": v for k, v in a.items() if k.startswith("R")})

# planted REAL leaks
cols = ["stay_id", "feature", "t_measured", "t_available", "source_table", "date_only"]
late_res = ev[(ev.feature == "culture_positive") & (ev.t_available > ev.t0) & (ev.t_measured <= ev.t0)].head(50)
late_abx = ev[(ev.feature == "antibiotic") & (ev.t_measured > ev.t0)].head(50)
outcome = elig.head(50).assign(feature="hospital_expire_flag", t_measured=elig.t0 - pd.Timedelta(hours=1),
                               t_available=elig.t0 - pd.Timedelta(hours=1), source_table="admissions",
                               date_only=False)
caught = 0
for name, leak in {"culture_result_after_t0": late_res, "antibiotic_after_t0": late_abx,
                   "outcome_field": outcome}.items():
    r = audit(pd.concat([rows_strict[cols], leak[cols]], ignore_index=True), elig[["stay_id", "t0"]])
    ok = (not r["PASS"]) and leak.feature.iloc[0] in r["features_flagged"] and len(leak) > 0
    res[f"planted_{name}_caught"] = ok; caught += ok
res["planted_caught_of_3"] = caught

# canary: features by charttime with the window running 24 h past t0 (deliberately leaky) vs strict
X_leak, _ = feats("t_measured", 24)
y = elig.set_index("stay_id").hospital_expire_flag.reindex(X_strict.index)
tr = elig.set_index("stay_id").anchor_year_group.reindex(X_strict.index).isin(["2008 - 2010", "2011 - 2013", "2014 - 2016"])
for name, X in {"strict": X_strict, "leaky_canary": X_leak}.items():
    X = X.reindex(columns=sorted(set(X_strict.columns) | set(X_leak.columns)))
    m = make_pipeline(SimpleImputer(strategy="median"), StandardScaler(), LogisticRegression(max_iter=2000, C=0.1))
    m.fit(X[tr], y[tr])
    res[f"auroc_pseudo_external_{name}"] = round(roc_auc_score(y[~tr], m.predict_proba(X[~tr])[:, 1]), 3)
res["n_train"], res["n_pseudo_external"] = int(tr.sum()), int((~tr).sum())

pd.Series(res).to_csv(os.path.join(ROOT, "results", "pilot", "h2_real.csv"), header=["value"])
for k, v in res.items():
    print(f"{k}: {v}")
