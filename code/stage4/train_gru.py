"""Stage 4, secondary time-series module (protocol section 6): train ONCE on MIMIC-IV development data and freeze.

16 pre-specified pipelines (F2 none, F4 zero, E hospital_death; all F1 x F3 x F5 x L) x 2 T2 levels x 2 models:
  gru     : GRU(hidden 64, 1 layer) on hourly 48-h sequences (code/pipeline/sequences.py), Adam 1e-3, batch 256,
            max 30 epochs, early stopping (patience 5, validation log loss) on a 10% development validation split
            (md5 of 'val20261125-<stay_id>' mod 10 == 0); weights of the best epoch are kept. Fixed architecture.
  lgbm_ts : LightGBM with lag/trend features from the same sequences, frozen Stage 4 hyperparameters, all dev rows.
No age/sex (same predictor set as the main models; protocol deviation D1).
Outputs: models/ts/<pipeline>-<t2>-<model>.{pt|joblib} (+ normalisation stats), models/ts/MANIFEST_TS.csv (sha256),
results/dev/ts_training.csv (epochs, validation loss), logs/train_gru_<ts>.json.
Dry run (PC, ~200 patients): set SEPSIS_SET=dev; .venv\\Scripts\\python.exe code\\stage4\\train_gru.py --dry
Real run: set SEPSIS_SET=dev; .venv\\Scripts\\python.exe code\\stage4\\train_gru.py
"""
import argparse, hashlib, itertools, json, os, sys, time, datetime as dt
import joblib
import numpy as np
import pandas as pd
import lightgbm as lgb
import torch
from torch import nn

os.environ.setdefault("SEPSIS_SET", "dev")
HERE = os.path.dirname(os.path.abspath(__file__)); CODE = os.path.dirname(HERE)
sys.path[:0] = [os.path.join(CODE, "pilot"), os.path.join(CODE, "pipeline"), CODE]
from concepts import build, D, ROOT  # noqa: E402
from h3 import PHYS, SEED  # noqa: E402
from sepsis_sofa import suspicion  # noqa: E402
import sequences as sq  # noqa: E402

HP = json.load(open(os.path.join(HERE, "frozen_hyperparameters.json")))["chosen"]["lgbm"]
GRU_HP = dict(hidden=64, layers=1, lr=1e-3, batch=256, max_epochs=30, patience=5)
PIPES = ["-".join([f1, "none", f3, "zero", f5, L, "hospital_death"]) for f1, f3, f5, L in
         itertools.product(["abx_only", "abx_culture"], ["w48_24", "w24_12"], ["missing_zero", "min4of6"],
                           ["icu24", "onset24"])]


class GRU(nn.Module):
    def __init__(s, nin, hidden=64, layers=1):
        super().__init__(); s.g = nn.GRU(nin, hidden, layers, batch_first=True); s.o = nn.Linear(hidden, 1)

    def forward(s, z):
        return s.o(s.g(z)[0][:, -1]).squeeze(-1)


def fit_gru(X, y, val):
    torch.manual_seed(SEED); np.random.seed(SEED)
    Xt, yt = torch.tensor(X[~val]), torch.tensor(y[~val], dtype=torch.float32)
    Xv, yv = torch.tensor(X[val]), torch.tensor(y[val], dtype=torch.float32)
    m = GRU(X.shape[2], GRU_HP["hidden"], GRU_HP["layers"]); opt = torch.optim.Adam(m.parameters(), GRU_HP["lr"])
    lossf = nn.BCEWithLogitsLoss(); best, best_state, wait, hist = np.inf, None, 0, []
    g = torch.Generator().manual_seed(SEED)
    for ep in range(GRU_HP["max_epochs"]):
        m.train(); perm = torch.randperm(len(Xt), generator=g)
        for i in range(0, len(Xt), GRU_HP["batch"]):
            b = perm[i:i + GRU_HP["batch"]]; opt.zero_grad(); lossf(m(Xt[b]), yt[b]).backward(); opt.step()
        m.eval()
        with torch.no_grad():
            vl = float(lossf(m(Xv), yv))
        hist.append(vl)
        if vl < best - 1e-5:
            best, best_state, wait = vl, {k: v.clone() for k, v in m.state_dict().items()}, 0
        else:
            wait += 1
            if wait >= GRU_HP["patience"]:
                break
    m.load_state_dict(best_state)
    return m, best, len(hist), int(np.argmin(hist)) + 1


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--dry", action="store_true"); a = ap.parse_args()
    torch.set_num_threads(os.cpu_count()); t_start = time.time()
    out_dir = os.path.join(ROOT, "models", "ts" if not a.dry else "ts_dry"); os.makedirs(out_dir, exist_ok=True)
    ev = build()
    c = pd.read_parquet(os.path.join(D, "cohort.parquet")); c["intime"] = pd.to_datetime(c.intime)
    t0_tables = {"icu24": c[["stay_id"]].assign(t0=c.intime + pd.Timedelta(hours=24))}
    for f1 in ["abx_only", "abx_culture"]:
        s = suspicion(ev, f1); t0_tables[f"onset24_{f1}"] = pd.DataFrame({"stay_id": s.stay_id,
                                                                           "t0": s.t_susp + pd.Timedelta(hours=24)})
    pipes = PIPES[:2] if a.dry else PIPES
    rows, train_rows = [], []
    seq_cache = {}
    for pid in pipes:
        df = pd.read_parquet(os.path.join(D, "pipelines", f"{pid}.parquet")); df["t0"] = pd.to_datetime(df.t0)
        if a.dry:
            df = df.sample(200, random_state=SEED)
        parts = pid.split("-"); key = "icu24" if parts[5] == "icu24" else f"onset24_{parts[0]}"
        ref = t0_tables[key].set_index("stay_id").t0.reindex(df.stay_id)
        assert (ref.values == df.t0.values).all(), f"t0 mismatch {pid}"
        ck = (key, a.dry and pid)
        if ck not in seq_cache:
            st = t0_tables[key] if not a.dry else df[["stay_id", "t0"]]
            seq_cache[ck] = (st.stay_id.values, *sq.hourly(ev, st, PHYS))
        ids, raw_all, mask_all = seq_cache[ck]
        pos = pd.Series(np.arange(len(ids)), index=ids).reindex(df.stay_id).values
        raw, mask, y = raw_all[pos], mask_all[pos], df.y.values
        val = np.array([int(hashlib.md5(f"val{SEED}-{s}".encode()).hexdigest(), 16) % 10 == 0 for s in df.stay_id])
        norm = sq.fit_norm(raw[~val])
        for t2 in ["ffill_mean", "indicators"]:
            X = sq.tensor(raw, mask, t2, norm)
            m, vl, n_ep, best_ep = fit_gru(X, y, val)
            p_gru = os.path.join(out_dir, f"{pid}-{t2}-gru.pt")
            torch.save({"state_dict": m.state_dict(), "nin": X.shape[2], "hp": GRU_HP, "norm": norm,
                        "pipeline": pid, "t2": t2}, p_gru)
            F = sq.lag_features(raw, mask, t2, PHYS)
            lg = lgb.LGBMClassifier(**{**HP, "verbose": -1}).fit(F, y)
            p_lg = os.path.join(out_dir, f"{pid}-{t2}-lgbm_ts.joblib")
            joblib.dump({"model": lg, "columns": list(F.columns), "pipeline": pid, "t2": t2}, p_lg)
            for mname, path in [("gru", p_gru), ("lgbm_ts", p_lg)]:
                rows.append({"pipeline": pid, "t2": t2, "model": mname, "n": len(df), "deaths": int(y.sum()),
                             "sha256": hashlib.sha256(open(path, "rb").read()).hexdigest()})
            train_rows.append({"pipeline": pid, "t2": t2, "n_train": int((~val).sum()), "n_val": int(val.sum()),
                               "epochs_run": n_ep, "best_epoch": best_ep, "val_logloss": round(vl, 4)})
        print(f"{pid} done ({time.time()-t_start:.0f}s)", flush=True)
    man = pd.DataFrame(rows); man.to_csv(os.path.join(out_dir, "MANIFEST_TS.csv"), index=False)
    tr = pd.DataFrame(train_rows)
    tr.to_csv(os.path.join(ROOT, "results", "dev", "ts_training_dry.csv" if a.dry else "ts_training.csv"), index=False)
    json.dump({"date": dt.datetime.now().isoformat(), "command": " ".join(sys.argv), "dry": a.dry, "seed": SEED,
               "gru_hp": GRU_HP, "lgbm_hp": HP, "n_models": len(man),
               "manifest_sha256": hashlib.sha256(open(os.path.join(out_dir, "MANIFEST_TS.csv"), "rb").read()).hexdigest(),
               "script_sha256": hashlib.sha256(open(__file__, "rb").read()).hexdigest(),
               "sequences_sha256": hashlib.sha256(open(sq.__file__, "rb").read()).hexdigest(),
               "runtime_s": round(time.time() - t_start)},
              open(os.path.join(ROOT, "logs", f"train_gru_{'dry_' if a.dry else ''}{dt.datetime.now():%Y%m%d_%H%M%S}.json"),
                   "w"), indent=1)
    print(tr.to_string(index=False)); print(f"models: {len(man)} runtime {time.time()-t_start:.0f}s")


if __name__ == "__main__":
    main()
