"""Stage 5, secondary time-series module (protocol sections 6-7): score the 64 FROZEN TS models (models/ts/) ONCE on one
evaluation set. Pre-written and hashed into logs/protocol_freeze_20261126.sha256 before any outcome is scored.

Identical to code/stage5/evaluate.py in everything that matters for comparability: the same union of stays (all
pipeline files of the set), the same 50/50 adaptation/evaluation split, the same B = 1,000 multinomial bootstrap
weights (seed 20261125), the same recalibration and metrics (functions imported from evaluate.py).
Sequences: code/pipeline/sequences.py with the normalisation stored in each GRU file.
Leakage audit: every row entering a sequence must have t_available <= t0 (R1-R6; window start not restricted because
sequences are binned by availability time).
Outputs: results/<set>/eval_ts_metrics.csv, eval_ts_bootstrap.npz, SCORED_TS.lock; log in logs/.
Dry run (development data, in-sample): set SEPSIS_SET=dev; ... evaluate_ts.py --dry --limit 2 --B 50
Real run (ONCE per set): set SEPSIS_SET=test; .venv\\Scripts\\python.exe code\\stage5\\evaluate_ts.py
"""
import argparse, glob, json, os, sys, time, datetime as dt
import joblib
import numpy as np
import pandas as pd
import torch

SET = os.environ.get("SEPSIS_SET", "dev")
HERE = os.path.dirname(os.path.abspath(__file__)); CODE = os.path.dirname(HERE)
sys.path[:0] = [HERE, os.path.join(CODE, "pilot"), os.path.join(CODE, "pipeline"), os.path.join(CODE, "stage4"), CODE]
from concepts import build, D, ROOT  # noqa: E402
from h3 import interval_verdict, PHYS, SEED  # noqa: E402
from leakage_audit import audit, AuditConfig  # noqa: E402
from evaluate import sha, split_halves, evaluate, summarise, FREEZE, DEV_SETS  # noqa: E402
from train_gru import GRU, PIPES  # noqa: E402
import sequences as sq  # noqa: E402

MOD = os.path.join(ROOT, "models", "ts"); RES = os.path.join(ROOT, "results", SET)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--B", type=int, default=1000); ap.add_argument("--limit", type=int)
    ap.add_argument("--dry", action="store_true"); a = ap.parse_args(); t_start = time.time(); me = sha(__file__)
    if a.dry:
        assert SET in DEV_SETS, "--dry is only allowed on development data"
    else:
        assert SET not in DEV_SETS and a.B == 1000 and a.limit is None
        assert me in open(FREEZE).read(), "evaluate_ts.py hash is not in the freeze log: refusing to score"
        assert not os.path.exists(os.path.join(RES, "SCORED_TS.lock")), f"{SET} TS models already scored ONCE"
    os.makedirs(RES, exist_ok=True)
    man = pd.read_csv(os.path.join(MOD, "MANIFEST_TS.csv"))
    ext = {"gru": "pt", "lgbm_ts": "joblib"}
    bad = [r.pipeline for r in man.itertuples()
           if sha(os.path.join(MOD, f"{r.pipeline}-{r.t2}-{r.model}.{ext[r.model]}")) != r.sha256]
    assert not bad, f"TS model hash mismatch: {bad[:3]}"
    cp = os.path.join(D, "concepts.parquet")
    ev = pd.read_parquet(cp) if os.path.exists(cp) else build()
    c = pd.read_parquet(os.path.join(D, "cohort.parquet"))
    allf = sorted(glob.glob(os.path.join(D, "pipelines", "*.parquet")))
    union = np.array(sorted({s for f in allf for s in pd.read_parquet(f, columns=["stay_id"]).stay_id}))
    hosp = (c.set_index("stay_id").hospitalid.reindex(union).values if "hospitalid" in c else np.zeros(len(union)))
    adapt = split_halves(union, hosp); pos_of = pd.Series(np.arange(len(union)), index=union)
    W = np.random.default_rng(SEED).multinomial(len(union), np.ones(len(union)) / len(union),
                                                size=a.B).astype(np.float32)
    phys = ev[ev.feature.isin(PHYS)]
    rows, boot = [], {}
    skipped = []   # amendment A1 (27 Nov 2026): pipelines that are "not computable" in a set have no file -> skip
    for pid in PIPES[: a.limit]:
        if not os.path.exists(os.path.join(D, "pipelines", f"{pid}.parquet")):
            skipped.append(pid); print(f"{pid} not computable in {SET}: skipped", flush=True); continue
        df = pd.read_parquet(os.path.join(D, "pipelines", f"{pid}.parquet")).assign(t0=lambda x: pd.to_datetime(x.t0))
        r = phys.merge(df[["stay_id", "t0"]], on="stay_id")
        r = r[(r.t_available <= r.t0) & (r.t_available > r.t0 - pd.Timedelta(hours=sq.T))]
        au = audit(r[["stay_id", "feature", "t_measured", "t_available", "source_table", "date_only"]],
                   df[["stay_id", "t0"]], AuditConfig(window_start_h=-1e5))
        assert au["PASS"], f"leakage audit FAILED for {pid}"
        raw, mask = sq.hourly(ev, df[["stay_id", "t0"]], PHYS)
        idx = pos_of.reindex(df.stay_id).values; ad = adapt[idx]; Wb = W[:, idx].astype(float); y = df.y.values
        base = {"set": SET, "pipeline": pid, "n_adapt": int(ad.sum()), "n_eval": int((~ad).sum()),
                "deaths_eval": int(y[~ad].sum()), "audit_pass": True}
        for t2 in ["ffill_mean", "indicators"]:
            g = torch.load(os.path.join(MOD, f"{pid}-{t2}-gru.pt"), weights_only=False)
            m = GRU(g["nin"], g["hp"]["hidden"], g["hp"]["layers"]); m.load_state_dict(g["state_dict"]); m.eval()
            with torch.no_grad():
                p_gru = torch.sigmoid(m(torch.tensor(sq.tensor(raw, mask, t2, g["norm"])))).numpy().astype(float)
            lg = joblib.load(os.path.join(MOD, f"{pid}-{t2}-lgbm_ts.joblib"))
            p_lg = lg["model"].predict_proba(sq.lag_features(raw, mask, t2, PHYS).reindex(columns=lg["columns"]))[:, 1]
            for mname, p in [("gru", p_gru), ("lgbm_ts", p_lg)]:
                pt, bt, rp, rb = evaluate(p, y, ad, Wb)
                name = f"{pid}-{t2}-{mname}"; boot[name] = bt; boot[name + "|raw"] = rb
                rows.append({**base, "t2": t2, "model": mname, **summarise(pt, bt), **summarise(rp, rb, "raw_"),
                             "verdict3": interval_verdict(bt[:, :4]), "raw_verdict3": interval_verdict(rb[:, :4])})
        print(f"{pid} scored ({time.time()-t_start:.0f}s)", flush=True)
    out = pd.DataFrame(rows); out.to_csv(os.path.join(RES, "eval_ts_metrics.csv"), index=False)
    np.savez_compressed(os.path.join(RES, "eval_ts_bootstrap.npz"), names=np.array(list(boot)),
                        boot=np.stack(list(boot.values())))
    log = {"date": dt.datetime.now().isoformat(), "set": SET, "command": " ".join(sys.argv), "dry": a.dry, "B": a.B,
           "seed": SEED, "script_sha256": me, "manifest_sha256": sha(os.path.join(MOD, "MANIFEST_TS.csv")),
           "n_union": int(len(union)), "n_rows": len(out), "skipped_not_computable": skipped,
           "metrics_sha256": sha(os.path.join(RES, "eval_ts_metrics.csv")), "runtime_s": round(time.time() - t_start)}
    json.dump(log, open(os.path.join(ROOT, "logs", f"evaluate_ts_{SET}_{dt.datetime.now():%Y%m%d_%H%M%S}.json"), "w"),
              indent=1)
    if not a.dry:
        json.dump(log, open(os.path.join(RES, "SCORED_TS.lock"), "w"), indent=1)
    print(f"{SET}: {len(out)} TS rows, runtime {time.time()-t_start:.0f}s")


if __name__ == "__main__":
    main()
