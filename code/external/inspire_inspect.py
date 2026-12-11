"""INSPIRE v1.4.2 schema inspection and eligibility check (protocol s2; amendment A4). AGGREGATES ONLY: counts,
item names, quantiles over >= 10 values. No row-level data is printed or written; cells with n < 10 are shown "<10".
Eligibility (protocol s2): ICU admission/discharge times at hour level, antibiotic times, >= 4 SOFA components,
hospital or ICU death.
Outputs: results/inspire/inspect_*.csv, results/inspire/eligibility.csv, log in logs/.
Run: .venv\\Scripts\\python.exe code\\external\\inspire_inspect.py
"""
import hashlib, sys, time, datetime
from pathlib import Path
import duckdb, pandas as pd

ROOT = Path(__file__).resolve().parents[2]
SRC = ROOT / "data/raw/inspire/inspire-a-publicly-available-research-dataset-for-perioperative-medicine-1.4.2"
OUT = ROOT / "results/inspire"; OUT.mkdir(parents=True, exist_ok=True)
LOG = ROOT / "logs" / f"inspire_inspect_{datetime.date.today()}.log"
t_start = time.time()
con = duckdb.connect()
for t in ["operations", "medications", "labs", "ward_vitals", "diagnosis"]:
    con.execute(f"CREATE VIEW {t} AS SELECT * FROM read_csv_auto('{(SRC / (t + '.csv.gz')).as_posix()}', header=true, quote='\"', escape='\"', sample_size=-1)")


def q(sql):
    try:
        return con.execute(sql).df()
    except Exception as e:  # never echo DuckDB's "Original Line" (row-level data)
        msg = "\n".join(l for l in str(e).splitlines() if "Original Line" not in l)[:400]
        raise SystemExit(f"{type(e).__name__}: {msg}")


def mask(df, cols):
    for c in cols:
        df[c] = df[c].apply(lambda v: "<10" if pd.notna(v) and 0 < v < 10 else v)
    return df


lines = []
# 1. operations: ICU stays, adults, deaths, time resolution
ops = q("""
SELECT COUNT(*) n_ops, COUNT(DISTINCT subject_id) n_patients,
 SUM(icuin_time IS NOT NULL)::INT n_ops_icu,
 COUNT(DISTINCT CASE WHEN icuin_time IS NOT NULL THEN subject_id END) n_pat_icu,
 SUM(icuin_time IS NOT NULL AND icuout_time IS NOT NULL)::INT n_icu_both_times,
 SUM(icuin_time IS NOT NULL AND age >= 18)::INT n_icu_adult,
 SUM(icuin_time IS NOT NULL AND inhosp_death_time IS NOT NULL)::INT n_icu_inhosp_death,
 SUM(icuin_time IS NOT NULL AND discharge_time IS NOT NULL)::INT n_icu_with_discharge,
 SUM(icuin_time IS NOT NULL AND inhosp_death_time IS NOT NULL AND inhosp_death_time <= icuout_time + 360)::INT n_death_by_icuout_6h_if_min,
 SUM(icuin_time IS NOT NULL AND emop = 1)::INT n_icu_emergency
FROM operations""")
ops.to_csv(OUT / "inspect_operations.csv", index=False)
lines.append(ops.T.to_string())
# time unit: quantiles of ICU LOS and of the modulo pattern (are times whole minutes? multiples of 60?)
tu = q("""
SELECT quantile_cont(icuout_time - icuin_time, [0.1,0.5,0.9]) los_q,
 AVG(((icuin_time % 60) = 0)::INT) frac_icuin_mult60, AVG(((icuin_time % 5) = 0)::INT) frac_icuin_mult5,
 AVG(((opend_time % 5) = 0)::INT) frac_opend_mult5,
 quantile_cont(icuin_time - opend_time, [0.1,0.5,0.9]) icuin_minus_opend_q,
 quantile_cont(discharge_time - admission_time, [0.5]) hosp_los_q
FROM operations WHERE icuin_time IS NOT NULL AND icuout_time IS NOT NULL""")
tu.to_csv(OUT / "inspect_time_units.csv", index=False)
lines.append(tu.T.to_string())
# first ICU stay per adult patient
con.execute("""CREATE TEMP TABLE icu AS
SELECT * FROM (SELECT *, ROW_NUMBER() OVER (PARTITION BY subject_id ORDER BY icuin_time) rn FROM operations
 WHERE icuin_time IS NOT NULL AND icuout_time IS NOT NULL AND age >= 18) WHERE rn = 1""")
first = q("""SELECT COUNT(*) n_first_icu_adult, SUM(inhosp_death_time IS NOT NULL)::INT deaths_inhosp,
 SUM(inhosp_death_time IS NOT NULL AND inhosp_death_time > icuin_time + 1440)::INT deaths_after_icu24h,
 SUM(icuout_time - icuin_time >= 1440)::INT n_icu_ge24h FROM icu""")
first.to_csv(OUT / "inspect_first_icu.csv", index=False)
lines.append(first.T.to_string())
# 2. medications: routes, ATC J01 antibiotics, vasopressors, time resolution, coverage in ICU window
med = q("""SELECT route, COUNT(*) n_rows FROM medications GROUP BY route ORDER BY n_rows DESC""")
med.to_csv(OUT / "inspect_med_routes.csv", index=False)
lines.append(med.to_string())
abx = q("""SELECT substr(atc_code,1,4) atc4, route, COUNT(*) n_rows, COUNT(DISTINCT subject_id) n_pat
FROM medications WHERE atc_code LIKE 'J01%' OR atc_code LIKE 'C01CA%' OR atc_code LIKE 'H01BA%'
GROUP BY 1,2 ORDER BY n_rows DESC""")
abx = mask(abx, ["n_rows", "n_pat"])
abx.to_csv(OUT / "inspect_med_abx_vaso.csv", index=False)
lines.append(abx.to_string())
vaso_names = q("""SELECT drug_name, atc_code, COUNT(DISTINCT subject_id) n_pat FROM medications
WHERE atc_code LIKE 'C01CA%' OR atc_code LIKE 'H01BA%' GROUP BY 1,2 ORDER BY n_pat DESC""")
vaso_names = mask(vaso_names, ["n_pat"])
vaso_names.to_csv(OUT / "inspect_med_vaso_names.csv", index=False)
lines.append(vaso_names.to_string())
medtime = q("""SELECT AVG(((chart_time % 60) = 0)::INT) frac_mult60, AVG(((chart_time % 1440) = 0)::INT) frac_mult1440,
 COUNT(DISTINCT chart_time % 60) n_distinct_minute FROM medications""")
medtime.to_csv(OUT / "inspect_med_time.csv", index=False)
lines.append(medtime.T.to_string())
cov = q("""
WITH w AS (SELECT subject_id, icuin_time t0a FROM icu)
SELECT
 (SELECT COUNT(DISTINCT m.subject_id) FROM medications m JOIN w USING(subject_id)
   WHERE m.atc_code LIKE 'J01%' AND m.chart_time BETWEEN w.t0a - 2880 AND w.t0a + 1440) pat_abx_icu_window,
 (SELECT COUNT(DISTINCT m.subject_id) FROM medications m JOIN w USING(subject_id)
   WHERE m.atc_code LIKE 'J01%' AND m.route = 'iv' AND m.chart_time BETWEEN w.t0a - 2880 AND w.t0a + 1440) pat_iv_abx_icu_window,
 (SELECT COUNT(DISTINCT m.subject_id) FROM medications m JOIN w USING(subject_id)
   WHERE (m.atc_code LIKE 'C01CA%' OR m.atc_code LIKE 'H01BA%') AND m.chart_time BETWEEN w.t0a AND w.t0a + 1440) pat_vaso_icu24
""")
cov.to_csv(OUT / "inspect_med_coverage.csv", index=False)
lines.append(cov.T.to_string())
# 3. labs and ward vitals coverage in first 24 h of ICU (SOFA components and model concepts)
labcov = q("""SELECT l.item_name, COUNT(DISTINCT l.subject_id) n_pat_icu24, COUNT(*) n_rows,
 quantile_cont(l.value, 0.5) median_value
FROM labs l JOIN icu i USING(subject_id) WHERE l.chart_time BETWEEN i.icuin_time - 1440 AND i.icuin_time + 1440
GROUP BY 1 ORDER BY 2 DESC""")
labcov = mask(labcov, ["n_pat_icu24", "n_rows"])
labcov.to_csv(OUT / "inspect_labs_coverage.csv", index=False)
lines.append(labcov.to_string())
wcov = q("""SELECT w.item_name, COUNT(DISTINCT w.subject_id) n_pat_icu24, COUNT(*) n_rows,
 quantile_cont(w.value, 0.5) median_value
FROM ward_vitals w JOIN icu i USING(subject_id) WHERE w.chart_time BETWEEN i.icuin_time AND i.icuin_time + 1440
GROUP BY 1 ORDER BY 2 DESC""")
wcov = mask(wcov, ["n_pat_icu24", "n_rows"])
wcov.to_csv(OUT / "inspect_ward_vitals_coverage.csv", index=False)
lines.append(wcov.to_string())
n_first = int(first.n_first_icu_adult[0])
lines.append(f"n_first_icu_adult={n_first}")

# 4. eligibility (protocol s2)
def frac(item, df):
    r = df[df.item_name == item]
    return 0.0 if r.empty or r.n_pat_icu24.iloc[0] == "<10" else float(r.n_pat_icu24.iloc[0]) / n_first

sofa = {
    "respiration (pao2 + fio2)": min(frac("pao2", labcov), max(frac("fio2", wcov), 0.0)),
    "coagulation (platelet)": frac("platelet", labcov),
    "liver (total_bilirubin)": frac("total_bilirubin", labcov),
    "cardiovascular (MAP)": max(frac("nibp_mbp", wcov), frac("art_sbp", wcov)),
    "cns (gcs_m)": frac("gcs_m", wcov),
    "renal (creatinine)": frac("creatinine", labcov),
}
elig = pd.DataFrame([{"criterion": f"SOFA component: {k}", "value": round(v, 3), "rule": ">= 0.5 of first ICU stays in 24 h",
                      "met": v >= 0.5} for k, v in sofa.items()])
n_comp = int(elig.met.sum())
extra = [
    {"criterion": "ICU in/out times present", "value": int(ops.n_icu_both_times[0]), "rule": "present (minute-level relative time)", "met": int(ops.n_icu_both_times[0]) > 0},
    {"criterion": "antibiotic times (J01 rows)", "value": int(cov.pat_abx_icu_window[0]), "rule": "patients with J01 in [-48 h, +24 h] of ICU admission", "met": int(cov.pat_abx_icu_window[0]) >= 10},
    {"criterion": "SOFA components available", "value": n_comp, "rule": ">= 4 of 6", "met": n_comp >= 4},
    {"criterion": "hospital death", "value": int(first.deaths_inhosp[0]), "rule": "in-hospital death time present", "met": int(first.deaths_inhosp[0]) >= 10},
]
elig = pd.concat([elig, pd.DataFrame(extra)], ignore_index=True)
elig.to_csv(OUT / "eligibility.csv", index=False)
lines.append(elig.to_string())
txt = "\n\n".join(lines)
print(txt)
hashes = {p.name: hashlib.sha256(p.read_bytes()).hexdigest()[:16] for p in [SRC / "operations.csv.gz", SRC / "SHA256SUMS.txt"]}
LOG.write_text(f"date={datetime.datetime.now()}\ncmd={' '.join(sys.argv)}\ninputs={hashes}\nruntime_s={time.time()-t_start:.0f}\n\n{txt}\n", encoding="utf-8")
