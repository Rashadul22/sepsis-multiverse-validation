"""H3 (pilot_plan.md): is validation-verdict instability across pipelines larger than bootstrap noise?

Per pipeline (128 cohort x endpoint from pipeline_cohorts.py) x T2 (2) x model (LR, LightGBM):
  train on pilot-train (anchor_year_group 2008-2016), predict pilot-pseudo-external (2017-2022). Development data only.
Joint patient-level bootstrap (B replicates, seed 20261125): one multinomial resample of the union of pseudo-external
stays, shared by every pipeline and model.
Criteria (pilot margins, fixed in pilot_plan.md): calibration slope in [0.8, 1.2]; O:E in [0.8, 1.25]; ICI <= 0.03;
dNB = NB(model) - max(NB(treat all), 0) >= 0 at threshold 0.2. ICI uses a natural-spline logistic calibration curve
(3 knots on logit p) instead of loess, for speed (documented deviation).
Outputs (aggregates only): results/pilot/h3_pipeline_verdicts.csv, results/pilot/h3_summary.csv.
Run: .venv\\Scripts\\python.exe code\\pilot\\h3.py [--B 500] [--limit N]
"""
import argparse, glob, hashlib, json, os, sys, time, datetime as dt
import numpy as np
import pandas as pd
import lightgbm as lgb
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from concepts import build, D, ROOT  # noqa: E402

PHYS = ["hr", "sbp", "map", "rr", "spo2", "temp", "fio2", "gcs", "lactate", "creatinine", "bilirubin", "platelets",
        "wbc", "bun", "sodium", "potassium", "glucose", "bicarbonate", "pao2", "hemoglobin"]
TRAIN_GROUPS = {"2008 - 2010", "2011 - 2013", "2014 - 2016"}
THR, SEED = 0.2, 20261125


def features(ev, st, t2):
    """st: stay_id, t0. Summaries in [t0-24h, t0] by availability time; optional measurement indicators."""
    e = ev[ev.feature.isin(PHYS)].merge(st, on="stay_id")
    e = e[(e.t_measured >= e.t0 - pd.Timedelta(hours=24)) & (e.t_available <= e.t0)].sort_values("t_measured")
    g = e.groupby(["stay_id", "feature"])
    X = pd.concat({"min": g.value.min(), "max": g.value.max(), "mean": g.value.mean(), "last": g.value.last()},
                  axis=1).unstack("feature")
    if t2 == "indicators":
        since = (e.groupby(["stay_id", "feature"]).t0.first() - g.t_measured.max()).dt.total_seconds() / 3600
        X = X.join(pd.concat({"hrs_since": since}, axis=1).unstack("feature"))
        X = X.join(pd.concat({"measured": g.value.size().clip(upper=1)}, axis=1).unstack("feature"))
    X.columns = [f"{a}_{b}" for a, b in X.columns]
    X = X.reindex(st.stay_id)
    if t2 == "indicators":
        X[[c for c in X if c.startswith("measured_")]] = X[[c for c in X if c.startswith("measured_")]].fillna(0)
    return X


def _logit(p):
    p = np.clip(p, 1e-6, 1 - 1e-6); return np.log(p / (1 - p))


def _wlogreg(Z, y, w, it=25):
    b = np.zeros(Z.shape[1])
    for _ in range(it):
        mu = 1 / (1 + np.exp(-Z @ b)); W = w * mu * (1 - mu) + 1e-9
        H = Z.T @ (Z * W[:, None]) + 1e-6 * np.eye(Z.shape[1]); g = Z.T @ (w * (y - mu))
        step = np.linalg.solve(H, g); b += step
        if np.abs(step).max() < 1e-7:
            break
    return b


def _ns_basis(x, knots):
    k1, k2, k3 = knots
    d = lambda k: np.clip(x - k, 0, None) ** 3
    return np.column_stack([np.ones_like(x), x, (d(k1) - d(k3)) / (k3 - k1) - (d(k2) - d(k3)) / (k3 - k2)])


def metrics(p, y, w):
    lp = _logit(p); n = w.sum()
    oe = (w * y).sum() / (w * p).sum()
    slope = _wlogreg(np.column_stack([np.ones_like(lp), lp]), y, w)[1]
    kn = np.quantile(lp, [0.1, 0.5, 0.9])
    B = _ns_basis(lp, kn); cal = 1 / (1 + np.exp(-B @ _wlogreg(B, y, w)))
    ici = (w * np.abs(cal - p)).sum() / n
    pos = p >= THR; odds = THR / (1 - THR)
    nb = ((w * (pos & (y == 1))).sum() - (w * (pos & (y == 0))).sum() * odds) / n
    prev = (w * y).sum() / n
    dnb = nb - max(prev - (1 - prev) * odds, 0.0)
    return slope, oe, ici, dnb


def crit_flags(s, oe, ici, dnb):
    return np.array([0.8 <= s <= 1.2, 0.8 <= oe <= 1.25, ici <= 0.03, dnb >= 0])


def interval_verdict(arr):
    """arr: B x 4 metrics. Met if 90% interval inside region, failed if entirely outside."""
    lo, hi = np.percentile(arr, 5, axis=0), np.percentile(arr, 95, axis=0)
    met = [lo[0] >= 0.8 and hi[0] <= 1.2, lo[1] >= 0.8 and hi[1] <= 1.25, hi[2] <= 0.03, lo[3] >= 0]
    fail = [hi[0] < 0.8 or lo[0] > 1.2, hi[1] < 0.8 or lo[1] > 1.25, lo[2] > 0.03, hi[3] < 0]
    return "A" if all(met) else ("U" if any(fail) else "I")


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--B", type=int, default=500); ap.add_argument("--limit", type=int)
    ap.add_argument("--recal", action="store_true", help="amendment 1: verdict after local recalibration (H3-R)")
    a = ap.parse_args(); t_start = time.time()
    c = pd.read_parquet(os.path.join(D, "cohort.parquet")).merge(
        pd.read_parquet(os.path.join(D, "yeargroup.parquet")), on="subject_id")
    train_ids = set(c.stay_id[c.anchor_year_group.isin(TRAIN_GROUPS)])
    ev = build()
    files = sorted(glob.glob(os.path.join(D, "pipelines", "*.parquet")))[: a.limit]
    pipes = {os.path.basename(f)[:-8]: pd.read_parquet(f) for f in files}
    ext_union = np.array(sorted({s for df in pipes.values() for s in df.stay_id if s not in train_ids}))
    rng = np.random.default_rng(SEED)
    W = rng.multinomial(len(ext_union), np.ones(len(ext_union)) / len(ext_union), size=a.B)  # B x n_union
    pos_of = {s: i for i, s in enumerate(ext_union)}
    adapt = {s: int(hashlib.md5(f"{SEED}-{s}".encode()).hexdigest(), 16) % 2 == 0 for s in ext_union}
    feat_cache, rows, rep = {}, [], {}
    for pid, df in pipes.items():
        df = df.assign(t0=pd.to_datetime(df.t0))
        for t2 in ["ffill_mean", "indicators"]:
            key = (tuple(df.stay_id), tuple(df.t0), t2)
            h = hashlib.md5(repr(key).encode()).hexdigest()
            if h not in feat_cache:
                feat_cache[h] = features(ev, df[["stay_id", "t0"]], t2)
            X = feat_cache[h]; y = df.y.values; tr = df.stay_id.isin(train_ids).values
            idx = np.array([pos_of[s] for s in df.stay_id[~tr]])
            for mname in ["lr", "lgbm"]:
                if mname == "lr":
                    m = make_pipeline(SimpleImputer(strategy="median"), StandardScaler(),
                                      LogisticRegression(max_iter=3000, C=0.1))
                else:
                    m = lgb.LGBMClassifier(n_estimators=200, learning_rate=0.05, num_leaves=15, min_child_samples=20,
                                           subsample=0.8, subsample_freq=1, colsample_bytree=0.8,
                                           random_state=SEED, verbose=-1)
                m.fit(X[tr], y[tr]); p = m.predict_proba(X[~tr])[:, 1]; ye = y[~tr]
                if a.recal:  # amendment 1: recalibrate on adaptation half, evaluate on the other half
                    ad = np.array([adapt[s] for s in df.stay_id[~tr]])
                    Za = np.column_stack([np.ones(ad.sum()), _logit(p[ad])])
                    lpe = _logit(p[~ad])

                    def recal(wa):
                        cf = _wlogreg(Za, ye[ad], wa)
                        return 1 / (1 + np.exp(-(cf[0] + cf[1] * lpe)))
                    arr = np.array([metrics(recal(W[b, idx[ad]].astype(float)), ye[~ad],
                                            W[b, idx[~ad]].astype(float)) for b in range(a.B)])
                    full = metrics(recal(np.ones(ad.sum())), ye[~ad], np.ones((~ad).sum()))
                    ye = ye[~ad]
                else:
                    arr = np.array([metrics(p, ye, W[b, idx].astype(float)) for b in range(a.B)])
                    full = metrics(p, ye, np.ones(len(ye)))
                name = f"{pid}-{t2}-{mname}"
                rep[name] = np.array([crit_flags(*r).all() for r in arr])
                rows.append({"pipeline": name, "endpoint": pid.split("-")[-1], "t2": t2, "model": mname,
                             "n_train": int(tr.sum()), "n_ext": int((~tr).sum()), "deaths_ext": int(ye.sum()),
                             "slope": full[0], "oe": full[1], "ici": full[2], "dnb": full[3],
                             "verdict3": interval_verdict(arr), "share_replicates_acceptable": rep[name].mean()})
        print(f"{pid} done ({time.time()-t_start:.0f}s)", flush=True)
    out = pd.DataFrame(rows)
    out.to_csv(os.path.join(ROOT, "results", "pilot", f"h3{'_recal' if a.recal else ''}_pipeline_verdicts.csv"), index=False)
    summ = []
    for (grp, sel) in [("all", out), *[(f"model={k}", v) for k, v in out.groupby("model")],
                       *[(f"endpoint={k}", v) for k, v in out.groupby("endpoint")]]:
        R = np.array([rep[n] for n in sel.pipeline])                    # pipelines x B (point verdict per replicate)
        piA = R.mean(axis=0)                                             # per replicate share acceptable
        D_between = 2 * piA * (1 - piA)                                  # B values
        q = R.mean(axis=1); D_within = (2 * q * (1 - q)).mean()          # noise within a pipeline
        exc = D_between - D_within
        v = sel.verdict3.value_counts()
        pA, pU = v.get("A", 0) / len(sel), v.get("U", 0) / len(sel)
        summ.append({"group": grp, "n_pipelines": len(sel), "A": v.get("A", 0), "U": v.get("U", 0), "I": v.get("I", 0),
                     "D_3valued": round(2 * pA * pU, 3), "D_between_mean": round(D_between.mean(), 3),
                     "D_within": round(D_within, 3), "excess": round(exc.mean(), 3),
                     "excess_lo90": round(np.percentile(exc, 5), 3), "excess_hi90": round(np.percentile(exc, 95), 3)})
    s = pd.DataFrame(summ)
    s.to_csv(os.path.join(ROOT, "results", "pilot", f"h3{'_recal' if a.recal else ''}_summary.csv"), index=False)
    json.dump({"date": dt.datetime.now().isoformat(), "command": " ".join(sys.argv), "B": a.B, "seed": SEED,
               "script_sha256": hashlib.sha256(open(__file__, "rb").read()).hexdigest(),
               "runtime_s": round(time.time() - t_start)},
              open(os.path.join(ROOT, "logs", f"h3{'_recal' if a.recal else ''}_{dt.datetime.now():%Y%m%d_%H%M%S}.json"), "w"))
    print(s.to_string(index=False))


if __name__ == "__main__":
    main()
