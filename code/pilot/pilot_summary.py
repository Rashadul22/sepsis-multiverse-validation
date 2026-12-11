"""Aggregate-only summary of data/pilot (no row-level output). Writes results/pilot/pilot_summary.csv."""
import os
import db_dtypes  # noqa: F401  (registers BigQuery date dtype used in the parquet files)
import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
D = os.path.join(ROOT, "data", "pilot")
c = pd.read_parquet(os.path.join(D, "cohort.parquet"))
y = pd.read_parquet(os.path.join(D, "yeargroup.parquet"))
c = c.merge(y, on="subject_id", how="left")
rows = [("stays", len(c)), ("patients", c.subject_id.nunique()),
        ("hospital_deaths", int(c.hospital_expire_flag.sum())),
        ("hospital_mortality_pct", round(100 * c.hospital_expire_flag.mean(), 1)),
        ("age_median", float(c.age.median())), ("female_pct", round(100 * (c.gender == "F").mean(), 1))]
for g, n in c.anchor_year_group.value_counts().sort_index().items():
    rows.append((f"yeargroup_{g}", int(n)))
for name in ["chart", "lab", "vaso", "urine", "vent", "abx", "micro"]:
    df = pd.read_parquet(os.path.join(D, f"{name}.parquet"))
    rows.append((f"{name}_stays_with_any", int(df.stay_id.nunique())))
out = pd.DataFrame(rows, columns=["check", "value"])
out.to_csv(os.path.join(ROOT, "results", "pilot", "pilot_summary.csv"), index=False)
print(out.to_string(index=False))
