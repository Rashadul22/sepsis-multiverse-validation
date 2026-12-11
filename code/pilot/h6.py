"""H6 (pilot_plan.md): cost of the secondary GRU module. Dry run on 200 development patients on the PC CPU.

Sequence: hourly bins from t0-48 h to t0 (availability time), 20 physiological concepts, forward fill + mask
(+ hours since last), standardised on the training rows. GRU(hidden 64, 1 layer) -> logistic output.
Measures CPU seconds per epoch per 1,000 patients, then extrapolates L4 hours for the pre-specified secondary subset.
Assumptions for extrapolation are printed and saved (results/pilot/h6_cost.csv). Development data only.
"""
import glob, os, sys, time
import numpy as np
import pandas as pd
import torch
from torch import nn

HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from concepts import build, D, ROOT  # noqa: E402
from h3 import PHYS, SEED  # noqa: E402

torch.manual_seed(SEED); np.random.seed(SEED)
f = sorted(glob.glob(os.path.join(D, "pipelines", "*icu24-hospital_death.parquet")))[0]
df = pd.read_parquet(f).sample(200, random_state=SEED); df["t0"] = pd.to_datetime(df.t0)
ev = build()
e = ev[ev.feature.isin(PHYS)].merge(df[["stay_id", "t0"]], on="stay_id")
e = e[(e.t_available <= e.t0) & (e.t_measured >= e.t0 - pd.Timedelta(hours=48))]
e["h"] = ((e.t_measured - (e.t0 - pd.Timedelta(hours=48))).dt.total_seconds() // 3600).clip(0, 47).astype(int)
g = e.groupby(["stay_id", "h", "feature"]).value.last().unstack("feature").reindex(columns=PHYS)
ids = df.stay_id.values; T, F = 48, len(PHYS)
full = g.reindex(pd.MultiIndex.from_product([ids, range(T)], names=["stay_id", "h"]))
mask = full.notna().astype(np.float32)
vals = full.groupby(level=0).ffill()
mu, sd = vals.mean(), vals.std().replace(0, 1)
vals = ((vals - mu) / sd).fillna(0).astype(np.float32)
x = np.concatenate([vals.values, mask.values], axis=1).reshape(len(ids), T, 2 * F)
X = torch.tensor(x); y = torch.tensor(df.y.values, dtype=torch.float32)


class GRU(nn.Module):
    def __init__(s):
        super().__init__(); s.g = nn.GRU(2 * F, 64, batch_first=True); s.o = nn.Linear(64, 1)

    def forward(s, z):
        return s.o(s.g(z)[0][:, -1]).squeeze(-1)


m = GRU(); opt = torch.optim.Adam(m.parameters(), 1e-3); lossf = nn.BCEWithLogitsLoss()
times = []
for ep in range(5):
    t = time.time()
    for i in range(0, len(ids), 32):
        opt.zero_grad(); loss = lossf(m(X[i:i + 32]), y[i:i + 32]); loss.backward(); opt.step()
    times.append(time.time() - t)
s_per_1k = np.median(times) / len(ids) * 1000

# extrapolation (assumptions, to be confirmed by a GPU dry run)
N_STAYS = 30000        # development sepsis stays per pipeline, full MIMIC-IV development set (approx.)
EPOCHS = 30            # with early stopping, upper bound
N_FITS = 16 * 2        # pre-specified secondary subset: 16 pipelines x 2 missingness encodings
SPEEDUP = (5, 20)      # L4 vs this CPU for a small GRU (range)
cpu_h = s_per_1k * N_STAYS / 1000 * EPOCHS * N_FITS / 3600
rows = {"cpu_s_per_epoch_per_1k_stays": round(s_per_1k, 2), "assumed_stays": N_STAYS, "assumed_epochs": EPOCHS,
        "assumed_fits": N_FITS, "cpu_hours_total": round(cpu_h, 1),
        "l4_hours_low": round(cpu_h / SPEEDUP[1], 1), "l4_hours_high": round(cpu_h / SPEEDUP[0], 1),
        "l4_cost_usd_low": round(cpu_h / SPEEDUP[1] * 0.89, 1), "l4_cost_usd_high": round(cpu_h / SPEEDUP[0] * 0.89, 1)}
pd.Series(rows).to_csv(os.path.join(ROOT, "results", "pilot", "h6_cost.csv"), header=["value"])
for k, v in rows.items():
    print(f"{k}: {v}")
