"""PH10 (post hoc; hypothesis in docs/posthoc_ph5_ph10_npj_review.md, written before this run): how often the 24-h
baseline window of F4 = prior24 (the 24 h before the SOFA window) holds any SOFA data. Predictor data only, no outcome.
For the antibiotic-only suspicion rule, each SOFA window (F3) and landmark (L): share of stays with suspected infection
known by t0 and alive in the ICU at t0 whose baseline window has >= 1 SOFA component, and share with baseline SOFA > 0.
Run per set: set SEPSIS_SET=<dev|eicu|nwicu|zigong|sicdb|inspire>; .venv\\Scripts\\python.exe -I <this script>
Output: results/analysis/posthoc_ph10_baseline_<set>.csv; log in logs/.
"""
import datetime as dt, hashlib, json, os, sys, time
import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__)); CODE = os.path.dirname(HERE); ROOT = os.path.dirname(CODE)
sys.path[:0] = [os.path.join(CODE, "pilot"), os.path.join(CODE, "pipeline")]
from concepts import build, D  # noqa: E402
from sepsis_sofa import load_aux, suspicion, sofa_window  # noqa: E402

H = pd.Timedelta(hours=1); SET = os.environ.get("SEPSIS_SET", "pilot")
sha = lambda p: hashlib.sha256(open(p, "rb").read()).hexdigest()
t0_ = time.time()
c = pd.read_parquet(os.path.join(D, "cohort.parquet"))
for k in ("intime", "outtime", "deathtime"):
    c[k] = pd.to_datetime(c[k])
stays = c[["stay_id", "intime", "outtime", "deathtime"]]
cp = os.path.join(D, "concepts.parquet")
ev, aux = (pd.read_parquet(cp) if os.path.exists(cp) else build()), load_aux(D)
base = suspicion(ev, "abx_only").merge(stays, on="stay_id")
rows = []
for land in ["icu24", "onset24"]:
    s = base.copy(); s["t0"] = s.intime + 24 * H if land == "icu24" else s.t_susp + 24 * H
    s = s[(s.t_susp <= s.t0) & (s.outtime > s.t0) & (s.deathtime.isna() | (s.deathtime > s.t0))]
    for f3, a in [("w48_24", 48), ("w24_12", 24)]:
        ws = s.t_susp - a * H
        so = sofa_window(ev, aux, pd.DataFrame({"stay_id": s.stay_id, "ws": ws - 24 * H, "we": ws})).set_index("stay_id")
        nc = so.n_comp.reindex(s.stay_id).fillna(0).values; sf = so.sofa.reindex(s.stay_id).fillna(0).values
        pre_icu = (ws - 24 * H < s.intime).mean()
        rows.append({"set": SET, "landmark": land, "f3": f3, "n": len(s), "share_any_baseline_data": float((nc > 0).mean()),
                     "share_baseline_sofa_gt0": float((sf > 0).mean()), "share_window_starts_before_icu": float(pre_icu)})
out = pd.DataFrame(rows)
out.to_csv(os.path.join(ROOT, "results", "analysis", f"posthoc_ph10_baseline_{SET}.csv"), index=False)
json.dump({"date": dt.datetime.now().isoformat(), "set": SET, "script_sha256": sha(__file__),
           "hypothesis": "docs/posthoc_ph5_ph10_npj_review.md", "runtime_s": round(time.time() - t0_)},
          open(os.path.join(ROOT, "logs", f"posthoc_ph10_{SET}_{dt.datetime.now():%Y%m%d_%H%M%S}.json"), "w"), indent=1)
print(out.round(3).to_string(index=False))
