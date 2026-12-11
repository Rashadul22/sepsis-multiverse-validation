"""Generate the pilot cohort for every sepsis/landmark/endpoint pipeline (counts only) -> H5 computability check.
Output: results/pilot/pipeline_cohorts.csv (n eligible, deaths per pipeline) and data/pilot/pipelines/<id>.parquet
(stay_id, t0, y) for the H3 run. Run: .venv\\Scripts\\python.exe code\\pilot\\pipeline_cohorts.py
"""
import itertools, os, sys, time
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(os.path.dirname(HERE), "pipeline"))
from concepts import build, D, ROOT  # noqa: E402
from sepsis_sofa import load_aux, sepsis_cohort  # noqa: E402

t_start = time.time()
c = pd.read_parquet(os.path.join(D, "cohort.parquet"))
for k in ("intime", "outtime", "deathtime", "dischtime"):
    c[k] = pd.to_datetime(c[k])
stays = c[["stay_id", "intime", "outtime", "deathtime"]]
_cp = os.path.join(D, "concepts.parquet")      # external sets: long table written by their extractor
ev, aux = (pd.read_parquet(_cp) if os.path.exists(_cp) else build()), load_aux(D)
OUTD = os.path.join(D, "pipelines"); os.makedirs(OUTD, exist_ok=True)
rows = []
levels = dict(f1=["abx_only", "abx_culture"], f2=["none", "abx_2days"], f3=["w48_24", "w24_12"],
              f4=["zero", "prior24"], f5=["missing_zero", "min4of6"], landmark=["icu24", "onset24"])
for combo in itertools.product(*levels.values()):
    kw = dict(zip(levels, combo))
    if kw["f1"] == "abx_culture" and not (ev.feature == "culture_taken").any():   # protocol: "not computable"
        for ep in ["hospital_death", "icu_death"]:
            rows.append({**kw, "endpoint": ep, "pipeline": "-".join(combo + (ep,)), "n": 0, "deaths": 0,
                         "not_computable": True})
        continue
    s = sepsis_cohort(ev, aux, stays, **kw).merge(c, on="stay_id")
    s = s[(s.outtime > s.t0) & (s.deathtime.isna() | (s.deathtime > s.t0))]      # alive and in ICU at t0
    for ep in ["hospital_death", "icu_death"]:
        y = s.hospital_expire_flag.astype(int) if ep == "hospital_death" else \
            (s.deathtime.notna() & (s.deathtime <= s.outtime + pd.Timedelta(hours=6))).astype(int)
        pid = "-".join(combo + (ep,))
        pd.DataFrame({"stay_id": s.stay_id, "t0": s.t0, "y": y.values}).to_parquet(os.path.join(OUTD, f"{pid}.parquet"))
        rows.append({**kw, "endpoint": ep, "pipeline": pid, "n": len(s), "deaths": int(y.sum())})
out = pd.DataFrame(rows)
out.to_csv(os.path.join(ROOT, "results", os.environ.get("SEPSIS_SET", "pilot"), "pipeline_cohorts.csv"), index=False)
print(out.groupby(["f1", "landmark"]).n.describe()[["count", "min", "50%", "max"]].to_string())
print("pipelines:", len(out), " n range:", out.n.min(), "-", out.n.max(),
      " death range:", out.deaths.min(), "-", out.deaths.max(), f" runtime {time.time()-t_start:.0f}s")
