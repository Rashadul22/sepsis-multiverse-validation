"""H1 step 3c: exact port of mimic-code suspicion_of_infection.sql + sepsis3.sql logic (MIT-LCP/mimic-code main,
read 26 Nov 2026) on raw-ish tables, to test whether our code reproduces mimic-code's sepsis3 count (5% rule).
Differences from our simplified rule (h1_step3.py): per-antibiotic culture choice (earliest preceding within 72 h,
else following within 24 h), suspicion time = preceding culture time else antibiotic time, strict/inclusive bounds,
day-level matching for date-only cultures, first suspicion per stay chosen AFTER the SOFA join.
Run: .venv\\Scripts\\python.exe code\\pilot\\h1_step3_port.py --billing <project>
"""
import argparse, datetime as dt, os, sys
from google.cloud import bigquery

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
P = "physionet-data"
Q = f"""
WITH ab AS (
  SELECT subject_id, stay_id, starttime ab_t, DATETIME_TRUNC(starttime, DAY) ab_d,
         ROW_NUMBER() OVER (PARTITION BY subject_id ORDER BY starttime, stoptime, antibiotic, hadm_id, stay_id) ab_id
  FROM `{P}.mimiciv_3_1_derived.antibiotic`),
me AS (
  SELECT micro_specimen_id, MAX(subject_id) subject_id, CAST(MAX(chartdate) AS DATE) cd, MAX(charttime) ct
  FROM `{P}.mimiciv_3_1_hosp.microbiologyevents` GROUP BY micro_specimen_id),
before AS (
  SELECT ab.subject_id, ab.ab_id, COALESCE(me.ct, DATETIME(me.cd)) t,
         ROW_NUMBER() OVER (PARTITION BY ab.subject_id, ab.ab_id ORDER BY me.cd, me.ct NULLS LAST, me.micro_specimen_id) rn
  FROM ab JOIN me ON ab.subject_id = me.subject_id AND (
       (me.ct IS NOT NULL AND ab.ab_t > me.ct AND ab.ab_t <= DATETIME_ADD(me.ct, INTERVAL 72 HOUR)) OR
       (me.ct IS NULL AND DATE(ab.ab_d) >= me.cd AND DATE(ab.ab_d) <= DATE_ADD(me.cd, INTERVAL 3 DAY)))),
after AS (
  SELECT ab.subject_id, ab.ab_id, 1 hit,
         ROW_NUMBER() OVER (PARTITION BY ab.subject_id, ab.ab_id ORDER BY me.cd, me.ct NULLS LAST, me.micro_specimen_id) rn
  FROM ab JOIN me ON ab.subject_id = me.subject_id AND (
       (me.ct IS NOT NULL AND ab.ab_t >= DATETIME_SUB(me.ct, INTERVAL 24 HOUR) AND ab.ab_t < me.ct) OR
       (me.ct IS NULL AND DATE(ab.ab_d) >= DATE_SUB(me.cd, INTERVAL 1 DAY) AND DATE(ab.ab_d) <= me.cd))),
soi AS (
  SELECT ab.stay_id, COALESCE(b.t, ab.ab_t) t_susp, ab.ab_t
  FROM ab LEFT JOIN before b ON b.subject_id = ab.subject_id AND b.ab_id = ab.ab_id AND b.rn = 1
          LEFT JOIN after a ON a.subject_id = ab.subject_id AND a.ab_id = ab.ab_id AND a.rn = 1
  WHERE ab.stay_id IS NOT NULL AND (b.t IS NOT NULL OR a.hit IS NOT NULL)),
s1 AS (
  SELECT soi.stay_id FROM soi JOIN `{P}.mimiciv_3_1_derived.sofa` s
    ON s.stay_id = soi.stay_id AND s.sofa_24hours >= 2
   AND s.endtime >= DATETIME_SUB(soi.t_susp, INTERVAL 48 HOUR)
   AND s.endtime <= DATETIME_ADD(soi.t_susp, INTERVAL 24 HOUR))
SELECT COUNT(DISTINCT stay_id) n FROM s1"""

if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("--billing", required=True); a = ap.parse_args()
    j = bigquery.Client(project=a.billing).query(Q); n = list(j.result())[0]["n"]
    ref = 32899
    msg = f"port_sepsis3_stays,{n}\nref_sepsis3_stays,{ref}\npct_diff,{100*(n-ref)/ref:.2f}\nbytes,{j.total_bytes_processed}\n"
    open(os.path.join(ROOT, "results", "pilot", "h1_step3_port.csv"), "w").write("check,n\n" + msg)
    open(os.path.join(ROOT, "logs", f"h1_step3_port_{dt.datetime.now():%Y%m%d_%H%M%S}.log"), "w").write(f"command {' '.join(sys.argv)}\n{msg}")
    print(msg)
