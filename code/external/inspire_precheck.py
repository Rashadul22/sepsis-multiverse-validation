"""INSPIRE pre-scoring check (outcome-free): leakage audit per computable pipeline, reading only stay_id and t0 from
data/inspire/pipelines/*.parquet (the label column y is never loaded). Writes results/inspire/precheck_audit.csv.
Run: .venv\\Scripts\\python.exe code\\external\\inspire_precheck.py
"""
import glob, os, sys
import pandas as pd
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(ROOT, "code"))
from leakage_audit import audit  # noqa: E402
D = os.path.join(ROOT, "data", "inspire"); H24 = pd.Timedelta(hours=24)
ev = pd.read_parquet(os.path.join(D, "concepts.parquet"))
phys = ev[ev.feature != "antibiotic"]
rows = []
for f in sorted(glob.glob(os.path.join(D, "pipelines", "*.parquet"))):
    df = pd.read_parquet(f, columns=["stay_id", "t0"]).assign(t0=lambda x: pd.to_datetime(x.t0))
    r = phys.merge(df, on="stay_id")
    r = r[(r.t_measured >= r.t0 - H24) & (r.t_available <= r.t0)]
    au = audit(r[["stay_id", "feature", "t_measured", "t_available", "source_table", "date_only"]], df)
    cov = r.groupby("feature").stay_id.nunique() / max(len(df), 1)
    rows.append({"pipeline": os.path.basename(f)[:-8], "n": len(df), "PASS": au["PASS"],
                 **{f"cov_{k}": round(v, 3) for k, v in cov.items()}})
out = pd.DataFrame(rows); out.to_csv(os.path.join(ROOT, "results", "inspire", "precheck_audit.csv"), index=False)
print(f"pipelines={len(out)} all_pass={bool(out.PASS.all())}")
print(out.filter(like="cov_").median().round(2).to_string())
