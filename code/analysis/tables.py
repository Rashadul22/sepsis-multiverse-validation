"""Table 1 (cohort characteristics) and Table S-subgroups, aggregates only (every cell from >= 10 patients).

Table 1: per database, (a) all first adult ICU stays and (b) the reference sepsis cohort. The protocol reference
pipeline uses abx_culture, which is not computable in eICU/Zigong, so the table uses its antibiotic-only twin
abx_only-none-w48_24-zero-missing_zero-icu24-hospital_death in every database (stated in the table note).
Subgroups: recalibrated slope, O:E, ICI, AUROC per subgroup, (i) median over pipelines and (ii) the reference twin
pipeline with 95% interval, per database and model class (LR, LightGBM; T2 = ffill_mean for the reference row).
Outputs: results/analysis/table1.csv, table_subgroups.csv. Run: .venv\\Scripts\\python.exe code\\analysis\\tables.py
"""
import os
import db_dtypes  # noqa: F401  (BigQuery date types in MIMIC parquet)
import numpy as np
import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
OUT = os.path.join(ROOT, "results", "analysis")
SETS = [("test", "MIMIC-IV locked test"), ("eicu", "eICU-CRD"), ("nwicu", "NWICU"), ("zigong", "Zigong"), ("sicdb", "SICdb"), ("inspire", "INSPIRE")]
REF = "abx_only-none-w48_24-zero-missing_zero-icu24-hospital_death"


def q(x):
    x = pd.Series(x).dropna()
    return f"{x.median():.0f} ({x.quantile(.25):.0f}-{x.quantile(.75):.0f})"


def pct(b):
    b = pd.Series(b).dropna(); return f"{int(b.sum())} ({100 * b.mean():.1f}%)"


def surgical(c):
    if "surgical" in c:
        return c.surgical.astype(bool)
    return c.first_careunit.astype(str).str.contains("Surg|SICU|CVICU|Trauma|CSRU", case=False)


rows = []
for s, name in [("dev", "MIMIC-IV development")] + SETS:
    if s != "dev" and not os.path.exists(os.path.join(ROOT, "results", s, "SCORED.lock")):
        continue
    c = pd.read_parquet(os.path.join(ROOT, "data", s, "cohort.parquet"))
    for k in ("intime", "outtime"):
        c[k] = pd.to_datetime(c[k])
    ref = pd.read_parquet(os.path.join(ROOT, "data", s, "pipelines", f"{REF}.parquet"))
    for label, cc in [("all first adult ICU stays", c), ("reference sepsis cohort", c[c.stay_id.isin(ref.stay_id)])]:
        los = (cc.outtime - cc.intime).dt.total_seconds() / 86400
        rows.append({"database": name, "population": label, "n": len(cc), "age_median_IQR": q(cc.age),
                     "female_n_pct": pct(cc.gender.astype(str).str.upper().str[0] == "F"),
                     "surgical_n_pct": pct(surgical(cc)), "icu_los_days_median_IQR": f"{los.median():.1f} "
                     f"({los.quantile(.25):.1f}-{los.quantile(.75):.1f})",
                     "hospital_death_n_pct": pct(cc.hospital_expire_flag.astype(int) == 1)})
t1 = pd.DataFrame(rows)
assert (t1.n >= 10).all()
t1.to_csv(os.path.join(OUT, "table1.csv"), index=False)

sub = []
for s, name in SETS:
    f = os.path.join(ROOT, "results", s, "eval_subgroups.csv")
    if not os.path.exists(f):
        continue
    g = pd.read_csv(f); g["model"] = g.model_id.str.rsplit("-", n=1).str[-1]
    g = g[g.model.isin(["lr", "lgbm"])]
    for (mod, sg), x in g.groupby(["model", "subgroup"]):
        r = x[x.model_id == f"{REF}-ffill_mean-{mod}"]
        d = {"database": name, "model": mod, "subgroup": sg, "n_pipelines": len(x),
             "n_eval_median": int(x.n_eval.median()), "deaths_eval_median": int(x.deaths_eval.median())}
        for k in ["slope", "oe", "ici", "auroc"]:
            d[f"{k}_median_over_pipelines"] = round(x[k].median(), 3)
            if len(r):
                d[f"{k}_reference"] = f"{r[k].iloc[0]:.3f} ({r[k + '_lo95'].iloc[0]:.3f}-{r[k + '_hi95'].iloc[0]:.3f})"
        sub.append(d)
ts = pd.DataFrame(sub); ts.to_csv(os.path.join(OUT, "table_subgroups.csv"), index=False)
pd.set_option("display.width", 250)
print(t1.to_string(index=False))
print(ts[["database", "model", "subgroup", "n_pipelines", "deaths_eval_median", "slope_median_over_pipelines",
          "oe_median_over_pipelines", "ici_median_over_pipelines", "auroc_median_over_pipelines"]].to_string(index=False))

