"""PH6 (post hoc; hypothesis in docs/posthoc_ph5_ph10_npj_review.md, written before this run): Zigong hospital death
with same-day post-discharge deaths counted (rule Z12). Alternative label for Zigong hospital-death pipelines only:
discharge status 'Dead' OR Death_Date (day level) <= discharge time. ICU-death pipelines unchanged. Metrics recomputed
from the frozen predictions stored once by evaluate.py with the stored split and the same joint bootstrap weights
(seed 20261125, B = 1000; recalibration refitted per replicate, h3.metrics as in evaluate.py); a reproduction check
with the original label must match eval_metrics.csv. Then the primary decomposition with those Zigong rows replaced.
Reads raw Zigong tables locally (data/raw/zigong); only aggregates are written.
Outputs: results/analysis/posthoc_ph6_zigong_metrics.csv, posthoc_ph6_shapley.csv, posthoc_ph6_material.csv; log.
Run: .venv\\Scripts\\python.exe -I code\\analysis\\posthoc_ph6_zigong_label.py
"""
import datetime as dt, glob, hashlib, json, os, sys, time, warnings
import numpy as np
import pandas as pd
from sklearn.metrics import roc_auc_score

HERE = os.path.dirname(os.path.abspath(__file__)); CODE = os.path.dirname(HERE); ROOT = os.path.dirname(CODE)
sys.path[:0] = [HERE, os.path.join(CODE, "pilot"), os.path.join(CODE, "pipeline")]
from p1_shapley import load, design, shapley, FACT, PRIMARY  # noqa: E402
from h3 import metrics, _logit, _wlogreg  # noqa: E402

SEED = 20261125; B = 1000
Z = os.path.join(ROOT, "data", "raw", "zigong", "tables", "DataTables"); D = os.path.join(ROOT, "data", "zigong")
OUT = os.path.join(ROOT, "results", "analysis")
sha = lambda p: hashlib.sha256(open(p, "rb").read()).hexdigest()
warnings.filterwarnings("ignore")
num = lambda s: pd.to_numeric(s, errors="coerce").where(lambda h: h.between(-24 * 365, 24 * 365 * 5))


def alt_label():
    b = pd.read_csv(os.path.join(Z, "dtBaseline.csv"), low_memory=False, usecols=["INP_NO", "PATIENT_ID",
                                                                                   "DISCHARGE_DATE_TIME"])
    o = pd.read_csv(os.path.join(Z, "dtOutCome.csv"), usecols=["PATIENT_ID", "Death_Date"])
    icd = pd.read_csv(os.path.join(Z, "dtICD.csv"), usecols=["INP_NO", "Status_Discharge"]).drop_duplicates("INP_NO")
    c = b.merge(o, on="PATIENT_ID", how="left").merge(icd, on="INP_NO", how="left")
    dd, dis = num(c.Death_Date), num(c.DISCHARGE_DATE_TIME)
    alt = (c.Status_Discharge == "Dead") | (dd.notna() & dis.notna() & (dd <= dis))
    return pd.Series(alt.astype(int).values, index=c.INP_NO.values).groupby(level=0).max()


def main():
    t0 = time.time(); alt = alt_label()
    files = sorted(glob.glob(os.path.join(D, "pipelines", "*.parquet")))
    pipes = {os.path.basename(f)[:-8]: pd.read_parquet(f, columns=["stay_id", "y"]) for f in files}
    union = np.array(sorted({x for df in pipes.values() for x in df.stay_id}))
    Wall = np.random.default_rng(SEED).multinomial(len(union), np.ones(len(union)) / len(union), size=B).astype(float)
    pos_of = pd.Series(np.arange(len(union)), index=union)
    pr = pd.read_parquet(os.path.join(D, "eval_predictions.parquet"))
    em = pd.read_csv(os.path.join(ROOT, "results", "zigong", "eval_metrics.csv"))
    em = em.assign(key=em.pipeline + "-" + em.t2 + "-" + em.model).set_index("key")
    rows, boots, maxdiff = [], {}, 0.0
    for name, g in pr.groupby("model", sort=False):
        pid, t2, model = name.rsplit("-", 2)
        if not pid.endswith("hospital_death"):
            continue
        y0 = pipes[pid].set_index("stay_id").y.reindex(g.stay_id.values).values.astype(float)
        ya = np.maximum(y0, alt.reindex(g.stay_id.values).fillna(0).values)
        ad = g.adapt.values.astype(bool); x = _logit(g.p.values); Za = np.column_stack([np.ones(ad.sum()), x[ad]])
        Wb = Wall[:, pos_of.reindex(g.stay_id.values).values]
        res = {}
        for lab, y in [("orig", y0), ("alt", ya)]:
            def one(wa, we):
                cf = _wlogreg(Za, y[ad], wa); p = 1 / (1 + np.exp(-(cf[0] + cf[1] * x[~ad])))
                return np.array(metrics(p, y[~ad], we))
            pt = one(np.ones(ad.sum()), np.ones((~ad).sum()))
            auc = roc_auc_score(y[~ad], x[~ad]) if 0 < y[~ad].sum() < (~ad).sum() else np.nan
            res[lab] = (pt, auc, y)
        r0 = em.loc[name]; maxdiff = max(maxdiff, float(np.nanmax(np.abs(res["orig"][0] -
                                                                   r0[["slope", "oe", "ici", "dnb"]].values.astype(float)))))
        y = ya; bt = np.full((B, 5), np.nan)
        for b in range(B):
            try:
                cf = _wlogreg(Za, y[ad], Wb[b, ad]); p = 1 / (1 + np.exp(-(cf[0] + cf[1] * x[~ad])))
                bt[b, :4] = metrics(p, y[~ad], Wb[b, ~ad])
            except Exception:
                pass
        boots[name] = bt
        rows.append({"pipeline": pid, "t2": t2, "model": model, "n": len(y0), "deaths_orig": int(y0.sum()),
                     "deaths_alt": int(ya.sum()), "auroc_orig": res["orig"][1], "auroc_alt": res["alt"][1],
                     **{f"{k}_orig": v for k, v in zip(["slope", "oe", "ici", "dnb"], res["orig"][0])},
                     **{f"{k}_alt": v for k, v in zip(["slope", "oe", "ici", "dnb"], res["alt"][0])}})
    print("reproduction max abs diff (orig label vs eval_metrics):", f"{maxdiff:.2e}", flush=True)
    assert maxdiff < 1e-6, maxdiff
    m = pd.DataFrame(rows); m.to_csv(os.path.join(OUT, "posthoc_ph6_zigong_metrics.csv"), index=False)
    # decomposition with the Zigong hospital-death rows replaced
    d, bt, _ = load(); sel = ((d.kind == "recal") & (d.f1 == "abx_only")).values
    dd, bb = d[sel].reset_index(drop=True), bt[sel].astype(float).copy()
    key = dd.pipeline + "-" + dd.t2 + "-" + dd.model; mk = m.assign(k=m.pipeline + "-" + m.t2 + "-" + m.model).set_index("k")
    rep = ((dd.db == "zigong") & dd.pipeline.str.endswith("hospital_death")).values
    for i in np.where(rep)[0]:
        for j, met in enumerate(["slope", "oe", "ici", "dnb"]):
            dd.loc[i, met] = mk.loc[key[i], f"{met}_alt"]; bb[i, :, j] = boots[key[i]][:, j]
    X = design(dd, {"pipeline": FACT + ["t2"], "database": ["db"], "model": ["model"], "db_x_pipeline": ["db_x_pipe"]})
    out = []
    for j, met in enumerate(["slope", "oe", "ici", "dnb"]):
        y = dd[met].values.astype(float); Yb = bb[:, :, j]
        if met == "oe":
            y, Yb = np.log(y), np.log(Yb)
        ok = np.isfinite(Yb).all(0); phi, full = shapley(X, np.column_stack([y, Yb[:, ok]]))
        for g, v in {**phi, "residual": 1 - full}.items():
            out.append({"metric": met, "group": g, "share": v[0], "lo95": np.percentile(v[1:], 2.5),
                        "hi95": np.percentile(v[1:], 97.5), "B_used": int(ok.sum())})
    s = pd.DataFrame(out); s.to_csv(os.path.join(OUT, "posthoc_ph6_shapley.csv"), index=False)
    q = s[(s.group != "residual") & s.metric.isin(PRIMARY)]
    mat = q.assign(m=q.lo95 >= 0.10).groupby("group").m.sum().rename("n_primary_metrics_lo95_ge_0.10").reset_index()
    mat["material"] = mat["n_primary_metrics_lo95_ge_0.10"] >= 2
    mat.to_csv(os.path.join(OUT, "posthoc_ph6_material.csv"), index=False)
    ref = pd.read_parquet(os.path.join(D, "pipelines", "abx_only-none-w48_24-zero-missing_zero-icu24-hospital_death.parquet"))
    log = {"date": dt.datetime.now().isoformat(), "command": " ".join(sys.argv), "script_sha256": sha(__file__),
           "hypothesis": "docs/posthoc_ph5_ph10_npj_review.md", "seed": SEED, "B": B, "reproduction_max_abs_diff": maxdiff,
           "ref_cohort_n": len(ref), "ref_deaths_orig": int(ref.y.sum()),
           "ref_deaths_alt": int(np.maximum(ref.y.values, alt.reindex(ref.stay_id.values).fillna(0).values).sum()),
           "runtime_s": round(time.time() - t0)}
    json.dump(log, open(os.path.join(ROOT, "logs", f"posthoc_ph6_zigong_{dt.datetime.now():%Y%m%d_%H%M%S}.json"), "w"),
              indent=1)
    print(json.dumps({k: log[k] for k in ["ref_cohort_n", "ref_deaths_orig", "ref_deaths_alt"]}))
    print(m[["deaths_orig", "deaths_alt", "auroc_orig", "auroc_alt", "oe_alt", "ici_alt"]].median().round(3).to_string())
    print(s[s.group.isin(["database", "pipeline", "db_x_pipeline"])].round(3).to_string(index=False))
    print(mat.to_string(index=False))


if __name__ == "__main__":
    main()
