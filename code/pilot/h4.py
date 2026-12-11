"""H4 (pilot_plan.md): can the (recalibrated, Amendment 1) verdict be estimated at the real external sample sizes?

Method (empirical, development data only): 32 pipelines drawn with seed 20261125 x {LR, LightGBM}; models trained on
pilot-train, recalibrated on the adaptation half of pilot-pseudo-external; the evaluation half is resampled with
replacement to each target size and the 3-valued verdict is computed from B = 200 bootstrap replicates (the
recalibration is refitted in each replicate on an adaptation sample of the same size).
Target evaluation sizes (ASSUMPTIONS, from published counts, no external data used): eval stays = 0.5 x 25% sepsis
share x general ICU cohort size; Zigong = 0.5 x 50% of 2,790 infection patients.
  HiRID 12,859 -> 1,600; SICdb ~20,000 -> 2,500; AmsterdamUMCdb 10,535 -> 1,300; Zigong -> 700; eICU 113,382 -> 14,000.
Pilot mortality of the evaluation half is kept (resampling), so deaths scale with n.
GO: predicted Indeterminate share <= 70% in >= 3 of {HiRID, SICdb, AmsterdamUMCdb, Zigong}.
Otherwise: net benefit leaves the verdict (reported metric only) - checked with the 3-criterion verdict here too.
Output: results/pilot/h4_precision.csv
"""
import glob, os, sys, time
import numpy as np
import pandas as pd
import lightgbm as lgb
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from concepts import build, D, ROOT  # noqa: E402
from h3 import features, metrics, _logit, _wlogreg, TRAIN_GROUPS, SEED  # noqa: E402
import hashlib  # noqa: E402

TARGETS = {"Zigong": 700, "AmsterdamUMCdb": 1300, "HiRID": 1600, "SICdb": 2500, "eICU": 14000}
B = 200


def verdict(arr, use_nb):
    lo, hi = np.percentile(arr, 5, axis=0), np.percentile(arr, 95, axis=0)
    met = [lo[0] >= 0.8 and hi[0] <= 1.2, lo[1] >= 0.8 and hi[1] <= 1.25, hi[2] <= 0.03, lo[3] >= 0]
    fail = [hi[0] < 0.8 or lo[0] > 1.2, hi[1] < 0.8 or lo[1] > 1.25, lo[2] > 0.03, hi[3] < 0]
    k = 4 if use_nb else 3
    return "A" if all(met[:k]) else ("U" if any(fail[:k]) else "I")


t_start = time.time()
c = pd.read_parquet(os.path.join(D, "cohort.parquet")).merge(pd.read_parquet(os.path.join(D, "yeargroup.parquet")),
                                                              on="subject_id")
train_ids = set(c.stay_id[c.anchor_year_group.isin(TRAIN_GROUPS)])
ev = build()
rng = np.random.default_rng(SEED)
files = sorted(glob.glob(os.path.join(D, "pipelines", "*.parquet")))
files = list(rng.choice(files, 32, replace=False))
rows = []
for f in files:
    df = pd.read_parquet(f); df["t0"] = pd.to_datetime(df.t0)
    X = features(ev, df[["stay_id", "t0"]], "ffill_mean"); y = df.y.values; tr = df.stay_id.isin(train_ids).values
    ext = df.stay_id[~tr].values
    ad = np.array([int(hashlib.md5(f"{SEED}-{s}".encode()).hexdigest(), 16) % 2 == 0 for s in ext])
    for mname in ["lr", "lgbm"]:
        m = (make_pipeline(SimpleImputer(strategy="median"), StandardScaler(), LogisticRegression(max_iter=3000, C=0.1))
             if mname == "lr" else lgb.LGBMClassifier(n_estimators=200, learning_rate=0.05, num_leaves=15,
                                                      min_child_samples=20, subsample=0.8, subsample_freq=1,
                                                      colsample_bytree=0.8, random_state=SEED, verbose=-1))
        m.fit(X[tr], y[tr]); p = m.predict_proba(X[~tr])[:, 1]; ye = y[~tr]
        pa, ya, pe, yv = p[ad], ye[ad], p[~ad], ye[~ad]
        for db, n in TARGETS.items():
            arr = []
            for b in range(B):
                ia = rng.integers(0, len(pa), n); ie = rng.integers(0, len(pe), n)
                cf = _wlogreg(np.column_stack([np.ones(n), _logit(pa[ia])]), ya[ia], np.ones(n))
                pr = 1 / (1 + np.exp(-(cf[0] + cf[1] * _logit(pe[ie]))))
                arr.append(metrics(pr, yv[ie], np.ones(n)))
            arr = np.array(arr)
            rows.append({"pipeline": os.path.basename(f)[:-8], "model": mname, "db": db, "n_eval": n,
                         "deaths_eval_expected": round(n * yv.mean()),
                         "verdict4": verdict(arr, True), "verdict3_no_nb": verdict(arr, False)})
    print(os.path.basename(f)[:40], f"{time.time()-t_start:.0f}s", flush=True)
out = pd.DataFrame(rows)
s = out.groupby("db").agg(n_eval=("n_eval", "first"), deaths=("deaths_eval_expected", "median"),
                          I_share_4crit=("verdict4", lambda v: round((v == "I").mean(), 3)),
                          A_share_4crit=("verdict4", lambda v: round((v == "A").mean(), 3)),
                          I_share_3crit=("verdict3_no_nb", lambda v: round((v == "I").mean(), 3)),
                          A_share_3crit=("verdict3_no_nb", lambda v: round((v == "A").mean(), 3))).sort_values("n_eval")
s.to_csv(os.path.join(ROOT, "results", "pilot", "h4_precision.csv"))
core = s.loc[["HiRID", "SICdb", "AmsterdamUMCdb", "Zigong"]]
print(s.to_string())
print("DBs with I<=70% (4 criteria):", int((core.I_share_4crit <= 0.70).sum()), "of 4;",
      "(3 criteria):", int((core.I_share_3crit <= 0.70).sum()), "of 4", f"runtime {time.time()-t_start:.0f}s")
