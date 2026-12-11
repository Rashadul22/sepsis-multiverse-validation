"""H1 step 3 (pilot_plan.md): own Sepsis-3 count in MIMIC-IV v3.1 vs mimic-code derived sepsis3 (count only).

Own rule: suspected infection = antibiotic start with a culture -72 h/+24 h (joined on subject_id, validated in
step 2); suspicion time = earlier of antibiotic and culture time; Sepsis-3 = any hourly 24-h SOFA (mimic-code
derived.sofa, used here only as the SOFA source; own SOFA comes in the pipeline) >= 2 with endtime in
[suspicion - 48 h, suspicion + 24 h], baseline SOFA 0. Unit = ICU stay. Writes results/pilot/h1_step3.csv + log.
Run: .venv\\Scripts\\python.exe code\\pilot\\h1_step3.py --billing <project> [--dry]
"""
import argparse, csv, datetime as dt, hashlib, os, sys, time
from google.cloud import bigquery

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
P = "physionet-data"
OWN = f"""
WITH ab AS (SELECT subject_id, stay_id, starttime t FROM `{P}.mimiciv_3_1_derived.antibiotic` WHERE stay_id IS NOT NULL),
cx AS (SELECT subject_id, COALESCE(charttime, CAST(chartdate AS DATETIME)) t
       FROM `{P}.mimiciv_3_1_hosp.microbiologyevents` GROUP BY subject_id, micro_specimen_id, charttime, chartdate),
pairs AS (SELECT ab.stay_id, LEAST(ab.t, cx.t) t_susp FROM ab JOIN cx USING (subject_id)
       WHERE cx.t BETWEEN DATETIME_SUB(ab.t, INTERVAL 72 HOUR) AND DATETIME_ADD(ab.t, INTERVAL 24 HOUR)),
si AS (SELECT stay_id, MIN(t_susp) t_susp FROM pairs GROUP BY stay_id),
so AS (SELECT stay_id, endtime FROM `{P}.mimiciv_3_1_derived.sofa` WHERE sofa_24hours >= 2)
SELECT COUNT(DISTINCT so.stay_id) n FROM so JOIN si USING (stay_id)
WHERE so.endtime BETWEEN DATETIME_SUB(si.t_susp, INTERVAL 48 HOUR) AND DATETIME_ADD(si.t_susp, INTERVAL 24 HOUR)"""
QUERIES = {
    "own_sepsis3_stays": OWN,
    "ref_sepsis3_stays": f"SELECT COUNT(DISTINCT stay_id) n FROM `{P}.mimiciv_3_1_derived.sepsis3` WHERE sepsis3",
}


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--billing", required=True); ap.add_argument("--dry", action="store_true")
    a = ap.parse_args(); c = bigquery.Client(project=a.billing)
    for d in ("results/pilot", "logs"): os.makedirs(os.path.join(ROOT, d), exist_ok=True)
    ts = dt.datetime.now().strftime("%Y%m%d_%H%M%S")
    log = open(os.path.join(ROOT, "logs", f"h1_step3_{ts}.log"), "w", encoding="utf-8")
    log.write(f"date {ts}\ncommand {' '.join(sys.argv)}\nscript_sha256 {hashlib.sha256(open(__file__,'rb').read()).hexdigest()}\n")
    rows, tb, t0 = [], 0, time.time()
    for k, q in QUERIES.items():
        j = c.query(q, job_config=bigquery.QueryJobConfig(dry_run=a.dry))
        n = None if a.dry else list(j.result())[0]["n"]
        b = j.total_bytes_processed or 0; tb += b
        rows.append({"check": k, "n": n, "bytes_processed": b}); log.write(f"{k}\tn={n}\tbytes={b}\n")
    if rows[0]["n"] and rows[1]["n"]:
        d = 100 * (rows[0]["n"] - rows[1]["n"]) / rows[1]["n"]
        rows.append({"check": "own_vs_ref_pct_diff", "n": round(d, 2), "bytes_processed": 0}); log.write(f"pct_diff {d:.2f}\n")
    log.write(f"total_GB {tb/1e9:.3f}\nruntime_s {time.time()-t0:.1f}\n"); log.close()
    if not a.dry:
        with open(os.path.join(ROOT, "results", "pilot", "h1_step3.csv"), "w", newline="") as f:
            w = csv.DictWriter(f, fieldnames=["check", "n", "bytes_processed"]); w.writeheader(); w.writerows(rows)
    for r in rows: print(f"{r['check']}: n={r['n']}  ({r['bytes_processed']/1e9:.3f} GB)")
    print(f"total scanned: {tb/1e9:.3f} GB")


if __name__ == "__main__":
    main()
