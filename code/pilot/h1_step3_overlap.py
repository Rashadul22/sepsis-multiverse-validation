"""H1 step 3b: overlap of own Sepsis-3 stays vs mimic-code sepsis3 stays (counts only) to locate the +13% gap.
Run: .venv\\Scripts\\python.exe code\\pilot\\h1_step3_overlap.py --billing <project>
"""
import argparse, datetime as dt, os, sys
from google.cloud import bigquery
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from h1_step3 import OWN, P, ROOT  # noqa: E402

OWN_SET = OWN.replace("SELECT COUNT(DISTINCT so.stay_id) n FROM", "SELECT DISTINCT so.stay_id FROM")
Q = f"""
WITH own AS ({OWN_SET}),
ref AS (SELECT DISTINCT stay_id FROM `{P}.mimiciv_3_1_derived.sepsis3` WHERE sepsis3),
ab_stays AS (SELECT DISTINCT stay_id FROM `{P}.mimiciv_3_1_derived.antibiotic` WHERE stay_id IS NOT NULL),
ref_soi AS (SELECT DISTINCT stay_id FROM `{P}.mimiciv_3_1_derived.suspicion_of_infection`
            WHERE suspected_infection = 1 AND stay_id IS NOT NULL)
SELECT
  (SELECT COUNT(*) FROM own JOIN ref USING (stay_id)) both_n,
  (SELECT COUNT(*) FROM own WHERE stay_id NOT IN (SELECT stay_id FROM ref)) own_only,
  (SELECT COUNT(*) FROM ref WHERE stay_id NOT IN (SELECT stay_id FROM own)) ref_only,
  (SELECT COUNT(*) FROM own WHERE stay_id NOT IN (SELECT stay_id FROM ref_soi)) own_only_no_ref_suspicion,
  (SELECT COUNT(*) FROM ab_stays) stays_with_antibiotic,
  (SELECT COUNT(*) FROM ref_soi) ref_stays_with_suspicion
"""

if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("--billing", required=True); a = ap.parse_args()
    r = list(bigquery.Client(project=a.billing).query(Q).result())[0]
    out = dict(r.items())
    os.makedirs(os.path.join(ROOT, "results", "pilot"), exist_ok=True)
    with open(os.path.join(ROOT, "results", "pilot", "h1_step3_overlap.csv"), "w") as f:
        f.write("check,n\n" + "".join(f"{k},{v}\n" for k, v in out.items()))
    with open(os.path.join(ROOT, "logs", f"h1_step3_overlap_{dt.datetime.now():%Y%m%d_%H%M%S}.log"), "w") as f:
        f.write(f"command {' '.join(sys.argv)}\n{out}\n")
    for k, v in out.items(): print(f"{k}: {v}")
