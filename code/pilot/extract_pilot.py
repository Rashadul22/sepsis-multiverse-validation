"""Pilot extraction (pilot_plan.md section 0): MIMIC-IV v3.1 via BigQuery.

1. Patient split by subject_id, deterministic hash with seed 20261125: 80% DEVELOPMENT / 20% LOCKED TEST.
   (FARM_FINGERPRINT of 'split20261125-<subject_id>' mod 100 < 80 -> development). The test set is never extracted.
2. Pilot sample: 10,000 development patients, ordered by FARM_FINGERPRINT('pilot20261125-<subject_id>').
3. For each pilot patient: first ICU stay, age >= 18. Raw events from ICU admission - 48 h to + 72 h, keeping both
   measured time and availability time (storetime) for the leakage audit. Pipelines/features are built later, locally.
Row-level output goes ONLY to data/pilot/*.parquet (never printed). Console and results/ get counts only.
Run: .venv\\Scripts\\python.exe code\\pilot\\extract_pilot.py --billing <project> [--dry]
"""
import argparse, datetime as dt, hashlib, json, os, sys, time
from google.cloud import bigquery

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
P, V = "physionet-data", "mimiciv_3_1"
OUT = os.path.join(ROOT, "data", os.environ.get("SEPSIS_SET", "pilot"))

CHART_ITEMS = {  # MIMIC-IV icu.d_items
    220045: "hr", 220179: "sbp", 220050: "sbp", 220181: "map", 220052: "map", 220210: "rr", 224690: "rr",
    220277: "spo2", 223762: "temp_c", 223761: "temp_f", 220739: "gcs_eye", 223900: "gcs_verbal",
    223901: "gcs_motor", 223835: "fio2",
}
LAB_ITEMS = {  # MIMIC-IV hosp.d_labitems
    50813: "lactate", 50912: "creatinine", 50885: "bilirubin", 51265: "platelets", 51301: "wbc", 51006: "bun",
    50983: "sodium", 50971: "potassium", 50931: "glucose", 50882: "bicarbonate", 50821: "pao2", 51222: "hemoglobin",
}
VASO_ITEMS = {221906: "norepinephrine", 221289: "epinephrine", 221662: "dopamine", 222315: "vasopressin",
              221749: "phenylephrine", 221653: "dobutamine"}

SET = os.environ.get("SEPSIS_SET", "pilot")
LIMIT = "" if SET in ("dev", "test") else "LIMIT 10000"
# SEPSIS_SET=test (Stage 5 only, after models and evaluation scripts are frozen): LOCKED-TEST patients only.
SPLIT_FILTER = "NOT dev" if SET == "test" else "dev"
COHORT = f"""
WITH pts AS (
  SELECT subject_id, anchor_age, anchor_year, gender, dod,
         MOD(ABS(FARM_FINGERPRINT(CONCAT('split20261125-', CAST(subject_id AS STRING)))), 100) < 80 AS dev
  FROM `{P}.{V}_hosp.patients`),
pilot AS (
  SELECT subject_id FROM pts JOIN (SELECT DISTINCT subject_id FROM `{P}.{V}_icu.icustays`) USING (subject_id)
  WHERE {SPLIT_FILTER}
  ORDER BY FARM_FINGERPRINT(CONCAT('pilot20261125-', CAST(subject_id AS STRING))) {LIMIT}),
st AS (
  SELECT i.*, ROW_NUMBER() OVER (PARTITION BY i.subject_id ORDER BY i.intime) rn
  FROM `{P}.{V}_icu.icustays` i JOIN pilot USING (subject_id))
SELECT st.subject_id, st.hadm_id, st.stay_id, st.intime, st.outtime, st.first_careunit,
       p.gender, p.anchor_age + (EXTRACT(YEAR FROM st.intime) - p.anchor_year) AS age, p.dod,
       a.admittime, a.dischtime, a.deathtime, a.hospital_expire_flag, a.admission_type, a.anchor_year_group_dummy
FROM st JOIN pts p USING (subject_id)
JOIN (SELECT hadm_id, admittime, dischtime, deathtime, hospital_expire_flag, admission_type,
             NULL AS anchor_year_group_dummy FROM `{P}.{V}_hosp.admissions`) a USING (hadm_id)
WHERE st.rn = 1 AND p.anchor_age + (EXTRACT(YEAR FROM st.intime) - p.anchor_year) >= 18"""
YEARGROUP = f"""SELECT subject_id, anchor_year_group FROM `{P}.{V}_hosp.patients`"""


def ids(d):
    return ",".join(str(k) for k in d)


def event_queries(stays_sql):
    w = "BETWEEN DATETIME_SUB(c.intime, INTERVAL 48 HOUR) AND DATETIME_ADD(c.intime, INTERVAL 72 HOUR)"
    return {
        "chart": f"""SELECT e.stay_id, e.itemid, e.charttime t_measured, e.storetime t_available, e.valuenum
            FROM `{P}.{V}_icu.chartevents` e JOIN ({stays_sql}) c USING (stay_id)
            WHERE e.itemid IN ({ids(CHART_ITEMS)}) AND e.charttime {w}""",
        "lab": f"""SELECT c.stay_id, e.itemid, e.charttime t_measured, e.storetime t_available, e.valuenum
            FROM `{P}.{V}_hosp.labevents` e JOIN ({stays_sql}) c USING (subject_id)
            WHERE e.itemid IN ({ids(LAB_ITEMS)}) AND e.charttime {w}""",
        "vaso": f"""SELECT e.stay_id, e.itemid, e.starttime, e.endtime, e.rate, e.rateuom, e.patientweight
            FROM `{P}.{V}_icu.inputevents` e JOIN ({stays_sql}) c USING (stay_id)
            WHERE e.itemid IN ({ids(VASO_ITEMS)}) AND e.starttime {w}""",
        "urine": f"""SELECT u.stay_id, u.charttime, u.urineoutput FROM `{P}.{V}_derived.urine_output` u
            JOIN ({stays_sql}) c USING (stay_id) WHERE u.charttime {w}""",
        "vent": f"""SELECT v.stay_id, v.starttime, v.endtime, v.ventilation_status FROM `{P}.{V}_derived.ventilation` v
            JOIN ({stays_sql}) c USING (stay_id) WHERE v.starttime <= DATETIME_ADD(c.intime, INTERVAL 72 HOUR)""",
        "abx": f"""SELECT c.stay_id, a.stay_id abx_stay_id, a.antibiotic, a.route, a.starttime, a.stoptime
            FROM `{P}.{V}_derived.antibiotic` a JOIN ({stays_sql}) c USING (subject_id)
            WHERE a.starttime BETWEEN DATETIME_SUB(c.intime, INTERVAL 7 DAY) AND DATETIME_ADD(c.intime, INTERVAL 7 DAY)""",
        "micro": f"""SELECT c.stay_id, m.micro_specimen_id, m.chartdate, m.charttime, m.storedate, m.storetime,
                   m.spec_type_desc, m.org_name
            FROM `{P}.{V}_hosp.microbiologyevents` m JOIN ({stays_sql}) c USING (subject_id)
            WHERE COALESCE(m.charttime, DATETIME(m.chartdate))
                  BETWEEN DATETIME_SUB(c.intime, INTERVAL 7 DAY) AND DATETIME_ADD(c.intime, INTERVAL 7 DAY)""",
    }


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--billing", required=True); ap.add_argument("--dry", action="store_true")
    a = ap.parse_args(); cl = bigquery.Client(project=a.billing)
    cohort_sql = COHORT.replace(", a.anchor_year_group_dummy", "").replace(",\n             NULL AS anchor_year_group_dummy", "")
    stays_sql = f"SELECT subject_id, stay_id, intime FROM ({cohort_sql})"
    queries = {"cohort": cohort_sql, "yeargroup": YEARGROUP, **event_queries(stays_sql)}
    split_sql = f"""SELECT COUNTIF(MOD(ABS(FARM_FINGERPRINT(CONCAT('split20261125-', CAST(subject_id AS STRING)))), 100) < 80) dev,
                   COUNT(*) total FROM `{P}.{V}_hosp.patients`"""
    os.makedirs(OUT, exist_ok=True); os.makedirs(os.path.join(ROOT, "results", "pilot"), exist_ok=True)
    ts = dt.datetime.now().strftime("%Y%m%d_%H%M%S")
    log = {"date": ts, "command": " ".join(sys.argv),
           "script_sha256": hashlib.sha256(open(__file__, "rb").read()).hexdigest(), "tables": {}}
    total, t0 = 0, time.time()
    if not a.dry:
        r = list(cl.query(split_sql).result())[0]
        log["split"] = {"patients_total": r["total"], "development": r["dev"], "locked_test": r["total"] - r["dev"]}
    for name, q in queries.items():
        job = cl.query(q, job_config=bigquery.QueryJobConfig(dry_run=a.dry))
        b = job.total_bytes_processed or 0; total += b
        entry = {"bytes": b}
        if not a.dry:
            df = job.result().to_dataframe(create_bqstorage_client=False)
            if name == "yeargroup":
                coh = __import__("pandas").read_parquet(os.path.join(OUT, "cohort.parquet"))
                df = df[df["subject_id"].isin(coh["subject_id"])]
            path = os.path.join(OUT, f"{name}.parquet"); df.to_parquet(path, index=False)
            entry.update({"rows": int(len(df)), "sha256": hashlib.sha256(open(path, "rb").read()).hexdigest()})
        log["tables"][name] = entry
        print(f"{name}: {entry.get('rows', '-')} rows, {b/1e9:.2f} GB scanned")
    log["total_GB"] = round(total / 1e9, 3); log["runtime_s"] = round(time.time() - t0, 1)
    print(f"TOTAL scanned {total/1e9:.2f} GB (~${total/1e12*6.25:.2f} if billed)")
    if not a.dry:
        json.dump(log, open(os.path.join(ROOT, "logs", f"extract_pilot_{ts}.json"), "w"), indent=1, default=str)
        print("split:", log["split"])


if __name__ == "__main__":
    main()
