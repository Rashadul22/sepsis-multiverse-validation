"""Stage 5 (protocol sections 7-8): score the FROZEN models ONCE on one evaluation set. Pre-written and hashed into
logs/protocol_freeze_20261126.sha256 before any test or external outcome is read.

Evaluation set = SEPSIS_SET (e.g. test = MIMIC-IV locked test, eicu, sicdb, hirid, zigong). data/<set>/ must hold
cohort.parquet, pipelines/<pipeline>.parquet (stay_id, t0, y) built with the SAME code as development
(pipeline_cohorts.py / sepsis_sofa.py), and either concepts.parquet (external extractors write the long table) or the
MIMIC raw tables read by concepts.build(). Optional cohort columns: hospitalid (eICU split within hospital), age,
gender, first_careunit or surgical (subgroups).

Steps, all fixed here:
 1. Guards: script hash must be in the freeze log; the set must not have been scored before (results/<set>/SCORED.lock);
    every model file must match its sha256 in models/MANIFEST.csv; leakage audit must PASS per pipeline.
 2. Split: 50/50 by hash of stay id (md5 of '20261125-<stay_id>'), alternating ranks within hospital (eICU) or within
    the whole set, into an adaptation half and an evaluation half.
 3. Recalibration: logistic intercept + slope on logit(p) fitted on the adaptation half; refitted in every replicate.
 4. Metrics on the evaluation half: calibration slope, O:E, ICI (natural-spline logistic curve), dNB at 0.2
    (= NB - max(treat-all, 0)), AUROC (secondary). Also the untransported ("raw", no recalibration) metrics.
 5. Joint patient-level bootstrap B = 1,000 (seed 20261125): one multinomial resample of the union of stays, shared by
    every pipeline, model and the SOFA comparator.
 6. Comparator: SOFA over [t0-24 h, t0] (availability time), logistic recalibration on the adaptation half.
 7. Subgroups (model, not SOFA): age < 65 / >= 65, sex, medical / surgical; recalibrated metrics, same replicates.
Outputs (aggregates only): results/<set>/eval_metrics.csv, eval_subgroups.csv, eval_bootstrap.npz, SCORED.lock;
log in logs/. Row-level predictions are written only to data/<set>/eval_predictions.parquet (never printed).
Dry run on development data (no lock, no hash guard; in-sample, runtime check only):
  set SEPSIS_SET=dev; .venv\\Scripts\\python.exe code\\stage5\\evaluate.py --dry --limit 4 --B 50
Real run (ONCE per set): set SEPSIS_SET=test; .venv\\Scripts\\python.exe code\\stage5\\evaluate.py
"""
import argparse, glob, hashlib, json, os, sys, time, datetime as dt
import joblib
import numpy as np
import pandas as pd

SET = os.environ.get("SEPSIS_SET", "dev")
HERE = os.path.dirname(os.path.abspath(__file__)); CODE = os.path.dirname(HERE)
sys.path[:0] = [os.path.join(CODE, "pilot"), os.path.join(CODE, "pipeline"), CODE]
from concepts import build, D, ROOT  # noqa: E402
from h3 import features, metrics, interval_verdict, _logit, _wlogreg, PHYS, SEED  # noqa: E402
from leakage_audit import audit  # noqa: E402
from sepsis_sofa import load_aux, sofa_window  # noqa: E402

MOD = os.path.join(ROOT, "models"); RES = os.path.join(ROOT, "results", SET)
FREEZE = os.path.join(ROOT, "logs", "protocol_freeze_20261126.sha256")
DEV_SETS = {"dev", "pilot"}
H24 = pd.Timedelta(hours=24)
NAMES = ["slope", "oe", "ici", "dnb", "auroc"]


def sha(path):
    return hashlib.sha256(open(path, "rb").read()).hexdigest()


def wauc(p, y, W):
    """Weighted AUROC for every row of W (B x n) at once; ties get half credit."""
    o = np.argsort(p, kind="mergesort"); p, y, W = p[o], y[o], W[:, o]
    _, inv = np.unique(p, return_inverse=True)
    neg = W * (y == 0); pos = W * (y == 1)
    gneg = np.zeros((W.shape[0], inv.max() + 1)); np.add.at(gneg.T, inv, neg.T)
    below = np.cumsum(gneg, axis=1) - gneg                       # negatives with strictly lower score
    num = (pos * (below[:, inv] + 0.5 * gneg[:, inv])).sum(axis=1)
    return num / (pos.sum(axis=1) * neg.sum(axis=1))


def split_halves(stays, hosp):
    h = np.array([int(hashlib.md5(f"{SEED}-{s}".encode()).hexdigest(), 16) % (2 ** 61) for s in stays])
    df = pd.DataFrame({"s": stays, "h": h, "g": hosp}).sort_values(["g", "h"])
    df["adapt"] = df.groupby("g").cumcount() % 2 == 0
    return df.set_index("s").adapt.reindex(stays).values


def evaluate(score, y, ad, Wb, recal_on_logit=True):
    """score: model probability (or SOFA). ad: adaptation mask. Wb: B x n weights. Returns point (5,), boot (B x 5),
    raw point (5,), raw boot (B x 5); raw = no recalibration (models only)."""
    x = _logit(score) if recal_on_logit else score.astype(float)
    Za, xe, ye = np.column_stack([np.ones(ad.sum()), x[ad]]), x[~ad], y[~ad]

    def recal(wa):
        cf = _wlogreg(Za, y[ad], wa); return 1 / (1 + np.exp(-(cf[0] + cf[1] * xe)))
    one = np.ones(len(y))
    pt = np.r_[metrics(recal(one[ad]), ye, one[~ad]), wauc(xe, ye, one[None, ~ad])]
    au = wauc(xe, ye, Wb[:, ~ad])
    bt = np.array([metrics(recal(Wb[b, ad]), ye, Wb[b, ~ad]) for b in range(len(Wb))])
    bt = np.column_stack([bt, au])
    if not recal_on_logit:
        return pt, bt, None, None
    pe = score[~ad]
    rp = np.r_[metrics(pe, ye, one[~ad]), pt[4]]
    rb = np.column_stack([np.array([metrics(pe, ye, Wb[b, ~ad]) for b in range(len(Wb))]), au])
    return pt, bt, rp, rb


def summarise(pt, bt, prefix=""):
    d = {f"{prefix}{k}": pt[i] for i, k in enumerate(NAMES)}
    for i, k in enumerate(NAMES):
        d[f"{prefix}{k}_lo95"], d[f"{prefix}{k}_hi95"] = np.nanpercentile(bt[:, i], [2.5, 97.5])
        d[f"{prefix}{k}_se"] = np.nanstd(bt[:, i], ddof=1)
    return d


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--B", type=int, default=1000); ap.add_argument("--limit", type=int)
    ap.add_argument("--dry", action="store_true", help="development data only: no lock, no hash guard")
    a = ap.parse_args(); t_start = time.time(); me = sha(__file__)
    if a.dry:
        assert SET in DEV_SETS, "--dry is only allowed on development data"
    else:
        assert SET not in DEV_SETS, "real scoring is for test / external sets"
        assert a.B == 1000 and a.limit is None, "real run uses the pre-specified B = 1,000 and all pipelines"
        assert me in open(FREEZE).read(), "evaluate.py hash is not in the freeze log: refusing to score"
        assert not os.path.exists(os.path.join(RES, "SCORED.lock")), f"{SET} was already scored ONCE: refusing"
    os.makedirs(RES, exist_ok=True)
    man = pd.read_csv(os.path.join(MOD, "MANIFEST.csv"))
    bad = [r.pipeline for r in man.itertuples()
           if sha(os.path.join(MOD, f"{r.pipeline}-{r.t2}-{r.model}.joblib")) != r.sha256]
    assert not bad, f"model hash mismatch: {bad[:3]}"
    print(f"{len(man)} frozen models verified ({time.time()-t_start:.0f}s)", flush=True)

    cp = os.path.join(D, "concepts.parquet")
    ev = pd.read_parquet(cp) if os.path.exists(cp) else build()
    aux = load_aux(D)
    c = pd.read_parquet(os.path.join(D, "cohort.parquet"))
    files = sorted(glob.glob(os.path.join(D, "pipelines", "*.parquet")))[: a.limit]
    pipes = {os.path.basename(f)[:-8]: pd.read_parquet(f).assign(t0=lambda x: pd.to_datetime(x.t0)) for f in files}
    union = np.array(sorted({s for df in pipes.values() for s in df.stay_id}))
    hosp = (c.set_index("stay_id").hospitalid.reindex(union).values if "hospitalid" in c else np.zeros(len(union)))
    adapt = split_halves(union, hosp); pos_of = pd.Series(np.arange(len(union)), index=union)
    W = np.random.default_rng(SEED).multinomial(len(union), np.ones(len(union)) / len(union),
                                                size=a.B).astype(np.float32)
    cs = c.set_index("stay_id")
    sub = {}
    if "age" in cs:
        sub["age<65"] = cs.age < 65; sub["age>=65"] = cs.age >= 65
    if "gender" in cs:
        sub["female"] = cs.gender.astype(str).str.upper().str[0] == "F"
        sub["male"] = cs.gender.astype(str).str.upper().str[0] == "M"
    if "surgical" in cs:
        sg = cs.surgical.astype(bool)
    elif "first_careunit" in cs:
        sg = cs.first_careunit.astype(str).str.contains("Surg|SICU|CVICU|Trauma|CSRU|Neuro SICU", case=False)
    else:
        sg = None
    if sg is not None:
        sub["surgical"] = sg; sub["medical"] = ~sg
    phys = ev[ev.feature.isin(PHYS)]
    feat_cache, rows, srows, boot, preds = {}, [], [], {}, []
    for pid, df in pipes.items():
        r = phys.merge(df[["stay_id", "t0"]], on="stay_id")
        r = r[(r.t_measured >= r.t0 - H24) & (r.t_available <= r.t0)]
        au = audit(r[["stay_id", "feature", "t_measured", "t_available", "source_table", "date_only"]],
                   df[["stay_id", "t0"]])
        assert au["PASS"], f"leakage audit FAILED for {pid}: refusing to score"
        idx = pos_of.reindex(df.stay_id).values; ad = adapt[idx]; Wb = W[:, idx].astype(float); y = df.y.values
        base = {"set": SET, "pipeline": pid, "n_adapt": int(ad.sum()), "n_eval": int((~ad).sum()),
                "deaths_eval": int(y[~ad].sum()), "audit_pass": True}
        so = sofa_window(ev, aux, df[["stay_id"]].assign(ws=df.t0 - H24, we=df.t0)).set_index("stay_id")
        pt, bt, _, _ = evaluate(so.sofa.reindex(df.stay_id).fillna(0).values, y, ad, Wb, recal_on_logit=False)
        boot[f"{pid}-none-sofa"] = bt
        rows.append({**base, "t2": "none", "model": "sofa", **summarise(pt, bt), "verdict3": interval_verdict(bt[:, :4])})
        for t2 in ["ffill_mean", "indicators"]:
            k = (hashlib.md5(repr((tuple(df.stay_id), tuple(df.t0))).encode()).hexdigest(), t2)
            if k not in feat_cache:
                feat_cache[k] = features(ev, df[["stay_id", "t0"]], t2)
            for mname in ["lr", "lgbm"]:
                obj = joblib.load(os.path.join(MOD, f"{pid}-{t2}-{mname}.joblib"))
                X = feat_cache[k].reindex(columns=obj["columns"])
                p = obj["model"].predict_proba(X)[:, 1]
                pt, bt, rp, rb = evaluate(p, y, ad, Wb)
                name = f"{pid}-{t2}-{mname}"; boot[name] = bt; boot[name + "|raw"] = rb
                rows.append({**base, "t2": t2, "model": mname, **summarise(pt, bt), **summarise(rp, rb, "raw_"),
                             "verdict3": interval_verdict(bt[:, :4]), "raw_verdict3": interval_verdict(rb[:, :4])})
                preds.append(pd.DataFrame({"model": name, "stay_id": df.stay_id.values, "p": p, "adapt": ad}))
                for sname, mask in sub.items():
                    m = mask.reindex(df.stay_id).fillna(False).values
                    if (m & ad).sum() < 50 or y[m & ~ad].sum() < 10:
                        continue
                    spt, sbt, _, _ = evaluate(p[m], y[m], ad[m], Wb[:, m])
                    srows.append({"set": SET, "model_id": name, "subgroup": sname, "n_eval": int((m & ~ad).sum()),
                                  "deaths_eval": int(y[m & ~ad].sum()), **summarise(spt, sbt)})
        print(f"{pid} scored ({time.time()-t_start:.0f}s)", flush=True)
    out = pd.DataFrame(rows); out.to_csv(os.path.join(RES, "eval_metrics.csv"), index=False)
    pd.DataFrame(srows).to_csv(os.path.join(RES, "eval_subgroups.csv"), index=False)
    np.savez_compressed(os.path.join(RES, "eval_bootstrap.npz"), names=np.array(list(boot)),
                        boot=np.stack(list(boot.values())), metrics=np.array(NAMES))
    pd.concat(preds).to_parquet(os.path.join(D, "eval_predictions.parquet"), index=False)
    log = {"date": dt.datetime.now().isoformat(), "set": SET, "command": " ".join(sys.argv), "dry": a.dry, "B": a.B,
           "seed": SEED, "script_sha256": me, "manifest_sha256": sha(os.path.join(MOD, "MANIFEST.csv")),
           "n_pipelines": len(pipes), "n_union": int(len(union)), "n_rows": len(out),
           "metrics_sha256": sha(os.path.join(RES, "eval_metrics.csv")), "runtime_s": round(time.time() - t_start)}
    json.dump(log, open(os.path.join(ROOT, "logs", f"evaluate_{SET}_{dt.datetime.now():%Y%m%d_%H%M%S}.json"), "w"),
              indent=1)
    if not a.dry:
        json.dump(log, open(os.path.join(RES, "SCORED.lock"), "w"), indent=1)
    print(f"{SET}: {len(out)} rows, {len(srows)} subgroup rows, union n={len(union)}, "
          f"runtime {time.time()-t_start:.0f}s")


if __name__ == "__main__":
    main()
