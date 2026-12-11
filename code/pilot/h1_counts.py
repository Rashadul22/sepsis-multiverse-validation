"""H1 (pilot_plan.md): count-only cohort checks on MIMIC-IV v3.1 via BigQuery.

Returns ONLY aggregate counts (no rows). Writes results/pilot/h1_counts.csv and logs/h1_counts_<ts>.log.
Run:  H:\\sepsis-paper\\.venv\\Scripts\\python.exe code\\pilot\\h1_counts.py --billing <gcp-project-id>
Requires gcloud signed in with the Google account linked to PhysioNet (DIU account).
Step 1 of H1: reference counts (adult first ICU stays; mimic-code sepsis3). Our own Sepsis-3 variants are added
in h1_sepsis_variants.py once these references are confirmed.
"""
import argparse, csv, datetime as dt, hashlib, os, sys, time

from google.cloud import bigquery

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
P = "physionet-data"
QUERIES = {
    "icu_stays_all": f"SELECT COUNT(*) n FROM `{P}.mimiciv_3_1_icu.icustays`",
    "patients_all": f"SELECT COUNT(DISTINCT subject_id) n FROM `{P}.mimiciv_3_1_icu.icustays`",
    "first_icu_stay_adult": f"""
        WITH s AS (
          SELECT i.stay_id, i.subject_id,
                 ROW_NUMBER() OVER (PARTITION BY i.subject_id ORDER BY i.intime) rn,
                 p.anchor_age + (EXTRACT(YEAR FROM i.intime) - p.anchor_year) age
          FROM `{P}.mimiciv_3_1_icu.icustays` i
          JOIN `{P}.mimiciv_3_1_hosp.patients` p USING (subject_id))
        SELECT COUNT(*) n FROM s WHERE rn = 1 AND age >= 18""",
    "ref_sepsis3_stays": f"SELECT COUNT(DISTINCT stay_id) n FROM `{P}.mimiciv_3_1_derived.sepsis3` WHERE sepsis3",
    "ref_suspicion_any": f"""SELECT COUNT(DISTINCT stay_id) n
        FROM `{P}.mimiciv_3_1_derived.suspicion_of_infection` WHERE suspected_infection = 1""",
    "hosp_deaths_first_adult_stays": f"""
        WITH s AS (
          SELECT i.hadm_id, ROW_NUMBER() OVER (PARTITION BY i.subject_id ORDER BY i.intime) rn,
                 p.anchor_age + (EXTRACT(YEAR FROM i.intime) - p.anchor_year) age
          FROM `{P}.mimiciv_3_1_icu.icustays` i
          JOIN `{P}.mimiciv_3_1_hosp.patients` p USING (subject_id))
        SELECT COUNTIF(a.hospital_expire_flag = 1) n
        FROM s JOIN `{P}.mimiciv_3_1_hosp.admissions` a USING (hadm_id) WHERE rn = 1 AND age >= 18""",
}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--billing", required=True, help="GCP project that pays for the queries")
    ap.add_argument("--dry", action="store_true", help="dry run: report bytes only, no cost")
    a = ap.parse_args()
    client = bigquery.Client(project=a.billing)
    os.makedirs(os.path.join(ROOT, "results", "pilot"), exist_ok=True)
    os.makedirs(os.path.join(ROOT, "logs"), exist_ok=True)
    ts = dt.datetime.now().strftime("%Y%m%d_%H%M%S")
    log = open(os.path.join(ROOT, "logs", f"h1_counts_{ts}.log"), "w", encoding="utf-8")
    log.write(f"date {ts}\ncommand {' '.join(sys.argv)}\nscript_sha256 "
              f"{hashlib.sha256(open(__file__, 'rb').read()).hexdigest()}\n")
    rows, total_bytes, t0 = [], 0, time.time()
    for name, q in QUERIES.items():
        cfg = bigquery.QueryJobConfig(dry_run=a.dry, use_query_cache=True)
        job = client.query(q, job_config=cfg)
        if a.dry:
            n = None
        else:
            n = list(job.result())[0]["n"]
        b = job.total_bytes_processed or 0
        total_bytes += b
        rows.append({"check": name, "n": n, "bytes_processed": b})
        log.write(f"{name}\tn={n}\tbytes={b}\n")
    log.write(f"total_GB {total_bytes / 1e9:.3f}\nruntime_s {time.time() - t0:.1f}\n")
    log.close()
    if not a.dry:
        with open(os.path.join(ROOT, "results", "pilot", "h1_counts.csv"), "w", newline="") as f:
            w = csv.DictWriter(f, fieldnames=["check", "n", "bytes_processed"])
            w.writeheader(); w.writerows(rows)
    for r in rows:
        print(f"{r['check']}: n={r['n']}  ({r['bytes_processed'] / 1e9:.3f} GB)")
    print(f"total scanned: {total_bytes / 1e9:.3f} GB")


if __name__ == "__main__":
    main()
