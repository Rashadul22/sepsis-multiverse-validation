"""eICU-CRD v2.0 schema inspection for concept mapping (BigQuery). AGGREGATES ONLY (labels and counts, n >= 10);
no row-level data. Output: results/eicu/inspect_*.csv + console counts.
Run: .venv\\Scripts\\python.exe code\\external\\eicu_inspect.py --billing <project> [--dry]
"""
import argparse, os
from google.cloud import bigquery

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
OUT = os.path.join(ROOT, "results", "eicu"); os.makedirs(OUT, exist_ok=True)
E = "physionet-data.eicu_crd"
Q = {
    "hospitals": f"""
      WITH p AS (SELECT hospitalid, patientunitstayid FROM `{E}.patient`),
      m AS (SELECT DISTINCT patientunitstayid FROM `{E}.microlab`)
      SELECT p.hospitalid, COUNT(*) stays, COUNTIF(m.patientunitstayid IS NOT NULL) stays_with_micro
      FROM p LEFT JOIN m USING (patientunitstayid) GROUP BY 1 ORDER BY 3 DESC""",
    "labs": f"""SELECT labname, labmeasurenamesystem unit, COUNT(*) n,
      APPROX_QUANTILES(labresult, 20)[OFFSET(1)] q05, APPROX_QUANTILES(labresult, 2)[OFFSET(1)] q50,
      APPROX_QUANTILES(labresult, 20)[OFFSET(19)] q95,
      COUNTIF(labresultrevisedoffset > labresultoffset) n_revised_later
      FROM `{E}.lab` GROUP BY 1, 2 HAVING n >= 10 ORDER BY n DESC""",
    "nurse": f"""SELECT nursingchartcelltypevallabel lab, nursingchartcelltypevalname name, COUNT(*) n
      FROM `{E}.nursecharting` GROUP BY 1, 2 HAVING n >= 10 ORDER BY n DESC""",
    "resp": f"""SELECT respchartvaluelabel lab, COUNT(*) n FROM `{E}.respiratorycharting`
      GROUP BY 1 HAVING n >= 10 ORDER BY n DESC""",
    "infusion": f"""SELECT drugname, COUNT(*) n FROM `{E}.infusiondrug` GROUP BY 1 HAVING n >= 10 ORDER BY n DESC""",
    "io": f"""SELECT celllabel, cellpath, COUNT(*) n FROM `{E}.intakeoutput`
      WHERE LOWER(cellpath) LIKE '%output%' GROUP BY 1, 2 HAVING n >= 10 ORDER BY n DESC""",
    "meds": f"""SELECT LOWER(drugname) drugname, LOWER(routeadmin) route, COUNT(*) n FROM `{E}.medication`
      GROUP BY 1, 2 HAVING n >= 10 ORDER BY n DESC""",
    "treat": f"""SELECT treatmentstring, COUNT(*) n FROM `{E}.treatment`
      WHERE LOWER(treatmentstring) LIKE '%ventilat%' OR LOWER(treatmentstring) LIKE '%intubat%'
      GROUP BY 1 HAVING n >= 10 ORDER BY n DESC""",
    "patient": f"""SELECT unitdischargestatus, hospitaldischargestatus, COUNT(*) n FROM `{E}.patient` GROUP BY 1, 2""",
}


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--billing", required=True); ap.add_argument("--dry", action="store_true")
    a = ap.parse_args(); cl = bigquery.Client(project=a.billing); tot = 0
    for k, q in Q.items():
        job = cl.query(q, job_config=bigquery.QueryJobConfig(dry_run=a.dry)); tot += job.total_bytes_processed or 0
        if a.dry:
            print(k, f"{(job.total_bytes_processed or 0)/1e9:.2f} GB"); continue
        df = job.result().to_dataframe(create_bqstorage_client=False)
        df.to_csv(os.path.join(OUT, f"inspect_{k}.csv"), index=False); print(k, len(df), "rows")
    print(f"TOTAL {tot/1e9:.2f} GB")
    if not a.dry:
        import pandas as pd
        h = pd.read_csv(os.path.join(OUT, "inspect_hospitals.csv"))
        for thr in (0.0, 0.1, 0.3):
            s = h[h.stays_with_micro > thr * h.stays]
            print(f"hospitals with micro share > {thr}: {len(s)}, stays {s.stays.sum()}")


if __name__ == "__main__":
    main()
