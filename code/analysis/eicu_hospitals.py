"""Secondary (protocol s8 "hospital-level heterogeneity within eICU"): between-hospital heterogeneity of the
already-scored eICU predictions. No re-scoring: uses data/eicu/eval_predictions.parquet (raw model probabilities,
adaptation flag) written once by evaluate.py. Aggregates only.

Rules fixed BEFORE the first run (27 Nov 2026):
- Recalibration exactly as in evaluate.py: logistic intercept + slope on logit(p), fitted on the whole eICU
  adaptation half (split within hospital); metrics on the evaluation half.
- Unit = hospital (hospitalid). A hospital is analysed individually if its evaluation half has >= 10 deaths and
  >= 10 survivors (protocol n >= 10 rule); others are counted but not reported individually.
- Per hospital: AUROC (SE Hanley-McNeil), log O:E (SE = sqrt(1/O - 1/n)), calibration slope (logistic regression
  of y on logit recalibrated p; SE from the information matrix).
- Pooling: random effects (DerSimonian-Laird), 95% CI and 95% prediction interval (t with k-2 df, Riley 2011).
- Primary fits: reference twin pipeline abx_only-none-w48_24-zero-missing_zero-icu24-hospital_death, T2 ffill_mean,
  LR and LightGBM. Secondary: every recalibrated fit (64 pipelines x 2 T2 x 2 models): tau (between-hospital SD) per
  metric, compared with the between-pipeline SD of the pooled eICU estimates (same metric, same model).
- Region (eICU hospital table: region, teaching status, bed category; reference data without patients) as a
  descriptive stratification of the primary fits.
Outputs: results/analysis/eicu_hospital_primary.csv, eicu_hospital_pooled.csv, eicu_hospital_tau_all.csv,
eicu_region.csv; log in logs/. Run: .venv\\Scripts\\python.exe code\\analysis\\eicu_hospitals.py --billing <project>
"""
import argparse, datetime as dt, hashlib, json, os, sys, time
import numpy as np
import pandas as pd
from scipy import stats
from sklearn.metrics import roc_auc_score

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
OUT = os.path.join(ROOT, "results", "analysis"); D = os.path.join(ROOT, "data", "eicu")
REF = "abx_only-none-w48_24-zero-missing_zero-icu24-hospital_death"
sha = lambda p: hashlib.sha256(open(p, "rb").read()).hexdigest()
lg = lambda p: np.log(np.clip(p, 1e-6, 1 - 1e-6) / (1 - np.clip(p, 1e-6, 1 - 1e-6)))


def logreg(x, y, it=50):
    X = np.column_stack([np.ones_like(x), x]); b = np.zeros(2)
    for _ in range(it):
        p = 1 / (1 + np.exp(-X @ b)); W = p * (1 - p); H = X.T @ (X * W[:, None]) + 1e-9 * np.eye(2)
        step = np.linalg.solve(H, X.T @ (y - p)); b += step
        if np.abs(step).max() < 1e-8:
            break
    p = 1 / (1 + np.exp(-X @ b)); H = X.T @ (X * (p * (1 - p))[:, None])
    return b, np.sqrt(np.diag(np.linalg.inv(H)))


def hosp_metrics(pr, y, h):
    rows = []
    for hid in np.unique(h):
        m = h == hid; yy, pp = y[m], pr[m]; O, n = yy.sum(), m.sum()
        if O < 10 or n - O < 10:
            continue
        auc = roc_auc_score(yy, pp); q1, q2 = auc / (2 - auc), 2 * auc ** 2 / (1 + auc)
        se_auc = np.sqrt((auc * (1 - auc) + (O - 1) * (q1 - auc ** 2) + (n - O - 1) * (q2 - auc ** 2)) / (O * (n - O)))
        b, se = logreg(lg(pp), yy)
        rows.append({"hospitalid": hid, "n": int(n), "deaths": int(O), "auroc": auc, "auroc_se": se_auc,
                     "log_oe": np.log(O / pp.sum()), "log_oe_se": np.sqrt(1 / O - 1 / n), "slope": b[1], "slope_se": se[1]})
    return pd.DataFrame(rows)


def dl(est, se):
    w = 1 / se ** 2; k = len(est); mu_f = (w * est).sum() / w.sum(); Q = (w * (est - mu_f) ** 2).sum()
    tau2 = max(0.0, (Q - (k - 1)) / (w.sum() - (w ** 2).sum() / w.sum()))
    ws = 1 / (se ** 2 + tau2); mu = (ws * est).sum() / ws.sum(); se_mu = np.sqrt(1 / ws.sum())
    t = stats.t.ppf(0.975, k - 2); pi = t * np.sqrt(tau2 + se_mu ** 2)
    return {"k": k, "pooled": mu, "lo95": mu - 1.96 * se_mu, "hi95": mu + 1.96 * se_mu, "tau": np.sqrt(tau2),
            "pi_lo95": mu - pi, "pi_hi95": mu + pi, "I2": max(0.0, (Q - (k - 1)) / Q) if Q > 0 else 0.0}


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--billing", required=True); a = ap.parse_args(); t0 = time.time()
    c = pd.read_parquet(os.path.join(D, "cohort.parquet"), columns=["stay_id", "hospitalid"])
    pr = pd.read_parquet(os.path.join(D, "eval_predictions.parquet"))
    pr = pr[~pr.model.str.endswith("-sofa")]
    from google.cloud import bigquery
    hosp = bigquery.Client(project=a.billing).query(
        "SELECT hospitalid, region, teachingstatus, numbedscategory FROM `physionet-data.eicu_crd.hospital`"
    ).result().to_dataframe(create_bqstorage_client=False)
    prim, pooled, taus = [], [], []
    for name, g in pr.groupby("model"):
        pid, t2, mod = name.rsplit("-", 2)
        y = pd.read_parquet(os.path.join(D, "pipelines", f"{pid}.parquet"), columns=["stay_id", "y"])
        g = g.merge(y, on="stay_id").merge(c, on="stay_id")
        ad = g.adapt.values; x = lg(g.p.values); yy = g.y.values.astype(float)
        b, _ = logreg(x[ad], yy[ad]); prc = 1 / (1 + np.exp(-(b[0] + b[1] * x[~ad])))
        hm = hosp_metrics(prc, yy[~ad], g.hospitalid.values[~ad])
        n_small = g[~ad].hospitalid.nunique() - len(hm)
        for met in ["auroc", "log_oe", "slope"]:
            r = dl(hm[met].values, hm[met + "_se"].values)
            r.update({"pipeline": pid, "t2": t2, "model": mod, "metric": met, "n_hosp_small_not_reported": n_small})
            taus.append(r)
            if pid == REF and t2 == "ffill_mean":
                pooled.append(r)
        if pid == REF and t2 == "ffill_mean":
            prim.append(hm.assign(model=mod).merge(hosp, on="hospitalid", how="left"))
    prim = pd.concat(prim); pooled = pd.DataFrame(pooled); taus = pd.DataFrame(taus)
    # between-pipeline SD of eICU estimates (same model, same metric) for comparison with between-hospital tau
    em = pd.read_csv(os.path.join(ROOT, "results", "eicu", "eval_metrics.csv")); em = em[em.model.isin(["lr", "lgbm"])]
    em["log_oe"] = np.log(em.oe)
    bp = {(m, k): em[em.model == m][k].std() for m in ["lr", "lgbm"] for k in ["auroc", "log_oe", "slope"]}
    taus["between_pipeline_sd"] = [bp[(m, k)] for m, k in zip(taus.model, taus.metric)]
    reg = (prim.groupby(["model", "region"], dropna=False)
           .apply(lambda x: pd.Series({"hospitals": len(x), "deaths": x.deaths.sum(),
                                       "auroc_median": x.auroc.median(), "log_oe_median": x.log_oe.median(),
                                       "slope_median": x.slope.median()})).reset_index())
    reg = reg[reg.deaths >= 10]
    prim.drop(columns=["hospitalid"]).to_csv(os.path.join(OUT, "eicu_hospital_primary.csv"), index=False)
    pooled.to_csv(os.path.join(OUT, "eicu_hospital_pooled.csv"), index=False)
    taus.to_csv(os.path.join(OUT, "eicu_hospital_tau_all.csv"), index=False); reg.to_csv(os.path.join(OUT, "eicu_region.csv"), index=False)
    json.dump({"date": dt.datetime.now().isoformat(), "command": " ".join(sys.argv), "script_sha256": sha(__file__),
               "predictions_sha256": sha(os.path.join(D, "eval_predictions.parquet")), "runtime_s": round(time.time() - t0)},
              open(os.path.join(ROOT, "logs", f"eicu_hospitals_{dt.datetime.now():%Y%m%d_%H%M%S}.json"), "w"), indent=1)
    pd.set_option("display.width", 220)
    print(pooled.round(3).to_string(index=False))
    print(taus.groupby(["model", "metric"])[["tau", "between_pipeline_sd", "k"]].median().round(3).to_string())
    print(reg.round(3).to_string(index=False)); print("runtime", round(time.time() - t0), "s")


if __name__ == "__main__":
    main()
