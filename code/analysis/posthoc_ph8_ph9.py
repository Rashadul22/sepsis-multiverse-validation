"""PH8 and PH9 (post hoc; hypotheses in docs/posthoc_ph5_ph10_npj_review.md, written before this run). Aggregates only.
PH8: three-category verdict disagreement (Gini-Simpson 1 - sum pi_k^2 over A/I/U point verdicts) per set and model,
     from results/<set>/eval_metrics.csv (descriptive; no noise baseline).
PH9: eICU-CRD hospitals, reference pipeline: tau by REML, pooled mean with Hartung-Knapp-Sidik-Jonkman interval,
     95% prediction interval with t(k-2); compared with DerSimonian-Laird and the between-pipeline SD
     (results/analysis/eicu_hospital_primary.csv, eicu_hospital_pooled.csv, eicu_hospital_tau_all.csv).
Outputs: results/analysis/posthoc_ph8_verdict_gini.csv, posthoc_ph9_reml_hksj.csv; log in logs/.
Run: .venv\\Scripts\\python.exe -I code\\analysis\\posthoc_ph8_ph9.py
"""
import datetime as dt, hashlib, json, os, sys
import numpy as np
import pandas as pd
from scipy import optimize, stats

HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(os.path.dirname(HERE))
A = os.path.join(ROOT, "results", "analysis")
sha = lambda p: hashlib.sha256(open(p, "rb").read()).hexdigest()

# PH8
rows = []
for s in ["test", "eicu", "nwicu", "zigong", "sicdb", "inspire"]:
    m = pd.read_csv(os.path.join(ROOT, "results", s, "eval_metrics.csv")); m = m[m.model.isin(["lr", "lgbm"])]
    for grp, g in [("all", m), *[(f"model={k}", v) for k, v in m.groupby("model")]]:
        p = g.verdict3.value_counts(normalize=True)
        rows.append({"set": s, "group": grp, "n_fits": len(g), **{f"pi_{k}": p.get(k, 0.0) for k in "AIU"},
                     "gini_simpson": 1 - float((p ** 2).sum()), "D_AU": 2 * p.get("A", 0) * p.get("U", 0)})
g8 = pd.DataFrame(rows); g8.to_csv(os.path.join(A, "posthoc_ph8_verdict_gini.csv"), index=False)


# PH9
def dl(y, v):
    w = 1 / v; mu = (w * y).sum() / w.sum(); Q = (w * (y - mu) ** 2).sum(); k = len(y)
    return max(0.0, (Q - (k - 1)) / (w.sum() - (w ** 2).sum() / w.sum()))


def reml(y, v):
    def nll(t2):
        w = 1 / (v + t2); mu = (w * y).sum() / w.sum()
        return 0.5 * (np.log(v + t2).sum() + np.log(w.sum()) + (w * (y - mu) ** 2).sum())
    r = optimize.minimize_scalar(nll, bounds=(0, 10 * np.var(y) + 1e-6), method="bounded"); return r.x


def pool(y, v, t2):
    w = 1 / (v + t2); mu = (w * y).sum() / w.sum(); k = len(y)
    q = (w * (y - mu) ** 2).sum() / (k - 1); se_hk = np.sqrt(q / w.sum()); tq = stats.t.ppf(.975, k - 1)
    se = np.sqrt(1 / w.sum()); tp = stats.t.ppf(.975, k - 2); hw = tp * np.sqrt(t2 + se ** 2)
    return mu, mu - tq * se_hk, mu + tq * se_hk, mu - hw, mu + hw


h = pd.read_csv(os.path.join(A, "eicu_hospital_primary.csv"))
ta = pd.read_csv(os.path.join(A, "eicu_hospital_tau_all.csv"))
REF = "abx_only-none-w48_24-zero-missing_zero-icu24-hospital_death"
out = []
for (mod), g in h.groupby("model"):
    for met in ["log_oe", "slope", "auroc"]:
        y = g[met].values.astype(float); v = g[f"{met}_se"].values.astype(float) ** 2
        ok = np.isfinite(y) & np.isfinite(v) & (v > 0); y, v = y[ok], v[ok]
        t2d, t2r = dl(y, v), reml(y, v)
        mu, lo, hi, plo, phi = pool(y, v, t2r)
        sd = ta[(ta.model == mod) & (ta.metric == met)].between_pipeline_sd.iloc[0]
        out.append({"model": mod, "metric": met, "k": len(y), "tau_dl": np.sqrt(t2d), "tau_reml": np.sqrt(t2r),
                    "pooled": mu, "hksj_lo95": lo, "hksj_hi95": hi, "pi_lo95": plo, "pi_hi95": phi,
                    "between_pipeline_sd": sd, "ratio_reml_tau_to_pipeline_sd": np.sqrt(t2r) / sd})
r9 = pd.DataFrame(out)
r9["pooled_exp"] = np.where(r9.metric == "log_oe", np.exp(r9.pooled), np.nan)
r9["pi_lo95_exp"] = np.where(r9.metric == "log_oe", np.exp(r9.pi_lo95), np.nan)
r9["pi_hi95_exp"] = np.where(r9.metric == "log_oe", np.exp(r9.pi_hi95), np.nan)
r9.to_csv(os.path.join(A, "posthoc_ph9_reml_hksj.csv"), index=False)
json.dump({"date": dt.datetime.now().isoformat(), "script_sha256": sha(__file__),
           "hypothesis": "docs/posthoc_ph5_ph10_npj_review.md"},
          open(os.path.join(ROOT, "logs", f"posthoc_ph8_ph9_{dt.datetime.now():%Y%m%d_%H%M%S}.json"), "w"), indent=1)
pd.set_option("display.width", 220)
print(g8.round(3).to_string(index=False)); print(r9.round(3).to_string(index=False))
