"""H1 step 2 (pilot_plan.md): count-only checks. (a) eICU-CRD totals; (b) our own suspected-infection rule in
MIMIC-IV v3.1 vs mimic-code's derived suspicion_of_infection, at admission (hadm_id) level.

Own rule (Sepsis-3, Seymour 2016 windows): antibiotic start (mimic-code antibiotic list used only to FLAG drugs)
with a culture specimen within 72 h before or 24 h after; specimen time = charttime, else chartdate (date-only).
Only counts are returned. Writes results/pilot/h1_step2.csv and logs/h1_step2_<ts>.log.
Run: .venv\\Scripts\\python.exe code\\pilot\\h1_step2.py --billing <project> [--dry]
"""
import argparse, csv, datetime as dt, hashlib, os, sys, time
from google.cloud import bigquery

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
P = "physionet-data"
OWN = f"""
WITH ab AS (SELECT subject_id, hadm_id, starttime t FROM `{P}.mimiciv_3_1_derived.antibiotic` WHERE hadm_id IS NOT NULL),
cx AS (SELECT subject_id, COALESCE(charttime, CAST(chartdate AS DATETIME)) t
       FROM `{P}.mimiciv_3_1_hosp.microbiologyevents`
       GROUP BY subject_id, micro_specimen_id, charttime, chartdate)
SELECT COUNT(DISTINCT ab.hadm_id) n FROM ab JOIN cx USING (subject_id)
WHERE cx.t BETWEEN DATETIME_SUB(ab.t, INTERVAL 72 HOUR) AND DATETIME_ADD(ab.t, INTERVAL 24 HOUR)"""
QUERIES = {
    "eicu_unitstays": f"SELECT COUNT(*) n FROM `{P}.eicu_crd.patient`",
    "eicu_patients": f"SELECT COUNT(DISTINCT uniquepid) n FROM `{P}.eicu_crd.patient`",
    "eicu_hospitals": f"SELECT COUNT(DISTINCT hospitalid) n FROM `{P}.eicu_crd.patient`",
    "eicu_hosp_deaths_stays": f"SELECT COUNTIF(hospitaldischargestatus = 'Expired') n FROM `{P}.eicu_crd.patient`",
    "eicu_hospitals_with_microlab": f"""SELECT COUNT(DISTINCT p.hospitalid) n FROM `{P}.eicu_crd.microlab` m
        JOIN `{P}.eicu_crd.patient` p USING (patientunitstayid)""",
    "mimic_own_suspicion_hadm": OWN,
    "mimic_ref_suspicion_hadm": f"""SELECT COUNT(DISTINCT hadm_id) n FROM `{P}.mimiciv_3_1_derived.suspicion_of_infection`
        WHERE suspected_infection = 1""",
}


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--billing", required=True); ap.add_argument("--dry", action="store_true")
    ap.add_argument("--skip-eicu", action="store_true", help="when eICU BigQuery access is not yet granted")
    a = ap.parse_args(); c = bigquery.Client(project=a.billing)
    for d in ("results/pilot", "logs"): os.makedirs(os.path.join(ROOT, d), exist_ok=True)
    ts = dt.datetime.now().strftime("%Y%m%d_%H%M%S")
    log = open(os.path.join(ROOT, "logs", f"h1_step2_{ts}.log"), "w", encoding="utf-8")
    log.write(f"date {ts}\ncommand {' '.join(sys.argv)}\nscript_sha256 {hashlib.sha256(open(__file__,'rb').read()).hexdigest()}\n")
    rows, tb, t0 = [], 0, time.time()
    for k, q in QUERIES.items():
        if a.skip_eicu and k.startswith("eicu"):
            continue
        j = c.query(q, job_config=bigquery.QueryJobConfig(dry_run=a.dry))
        n = None if a.dry else list(j.result())[0]["n"]
        b = j.total_bytes_processed or 0; tb += b
        rows.append({"check": k, "n": n, "bytes_processed": b}); log.write(f"{k}\tn={n}\tbytes={b}\n")
    own, ref = (rows[-2]["n"], rows[-1]["n"])
    if own and ref:
        diff = 100 * (own - ref) / ref
        rows.append({"check": "own_vs_ref_suspicion_pct_diff", "n": round(diff, 2), "bytes_processed": 0})
        log.write(f"own_vs_ref_pct_diff {diff:.2f}\n")
    log.write(f"total_GB {tb/1e9:.3f}\nruntime_s {time.time()-t0:.1f}\n"); log.close()
    if not a.dry:
        with open(os.path.join(ROOT, "results", "pilot", "h1_step2.csv"), "w", newline="") as f:
            w = csv.DictWriter(f, fieldnames=["check", "n", "bytes_processed"]); w.writeheader(); w.writerows(rows)
    for r in rows: print(f"{r['check']}: n={r['n']}  ({r['bytes_processed']/1e9:.3f} GB)")
    print(f"total scanned: {tb/1e9:.3f} GB")


if __name__ == "__main__":
    main()
