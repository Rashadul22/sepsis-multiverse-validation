"""SICdb v1.0.8 schema inspection and eligibility check (protocol s2; amendment A3). AGGREGATES ONLY: counts, item
names from the d_references dictionary, units and value quantiles over >= 10 values. No row-level data is printed or
written. Outputs: results/sicdb/inspect_*.csv, results/sicdb/eligibility.csv, log in logs/.
Run: .venv\\Scripts\\python.exe code\\external\\sicdb_inspect.py
"""
import datetime
import hashlib
import json
import os
import time

import duckdb

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
F = os.path.join(ROOT, "data", "raw", "sicdb", "files").replace("\\", "/") + "/"
OUT = os.path.join(ROOT, "results", "sicdb"); os.makedirs(OUT, exist_ok=True)
LOG = os.path.join(ROOT, "logs"); os.makedirs(LOG, exist_ok=True)
t0 = time.time()
con = duckdb.connect()
for t in ["cases", "d_references", "data_range", "data_ref", "laboratory", "medication", "unitlog"]:
    con.sql(f"CREATE VIEW {t} AS SELECT * FROM read_csv_auto('{F}{t}.csv.gz', sample_size=-1)")
con.sql(f"""CREATE VIEW data_float_h AS SELECT CaseID, DataID, "Offset", Val FROM read_csv('{F}data_float_h.csv.gz',
        columns={{'id':'BIGINT','CaseID':'BIGINT','DataID':'BIGINT','Offset':'BIGINT','Val':'DOUBLE','cnt':'BIGINT',
        'rawdata':'VARCHAR'}}, header=true)""")
con.sql("CREATE TABLE ref AS SELECT ReferenceGlobalID id, ReferenceValue name, ReferenceName grp, ReferenceUnit unit, "
        "LOINC_code loinc FROM d_references")
con.sql("COPY ref TO '" + os.path.join(OUT, "inspect_d_references.csv").replace("\\", "/") + "' (HEADER)")


def dump(sql, name):
    df = con.sql(sql).df(); df.to_csv(os.path.join(OUT, name), index=False); return df


# cases: categorical fields decoded, counts only (cells < 10 suppressed)
summary = {}
c = con.sql("SELECT COUNT(*) n, COUNT(DISTINCT PatientID) p, MIN(AdmissionYear) y0, MAX(AdmissionYear) y1, "
            "COUNT(ICUOffset) icuoff, COUNT(TimeOfStay) tos, COUNT(OffsetOfDeath) dead1y, "
            "SUM(CASE WHEN AgeOnAdmission >= 18 THEN 1 ELSE 0 END) adult FROM cases").df().iloc[0].to_dict()
summary["cases"] = {k: int(v) for k, v in c.items()}
for col in ["HospitalDischargeType", "DischargeState", "Sex", "HospitalUnit", "AdmissionFormHasSepsis",
            "AdmissionUrgency", "SurgicalAdmissionType", "EstimatedSurvivalObservationTime", "DischargeUnit"]:
    dump(f"""SELECT '{col}' field, r.name value, COUNT(*) n FROM cases LEFT JOIN ref r ON r.id = cases.{col}
             GROUP BY 1, 2 HAVING COUNT(*) >= 10 ORDER BY n DESC""", f"inspect_cases_{col}.csv")
dump("""SELECT CASE WHEN rn = 1 THEN 'first' ELSE 'readmission' END k, COUNT(*) n FROM
        (SELECT ROW_NUMBER() OVER (PARTITION BY PatientID ORDER BY OffsetAfterFirstAdmission NULLS FIRST, CaseID) rn
         FROM cases) GROUP BY 1""", "inspect_cases_first_vs_readmission.csv")

# item dictionaries with counts, units and quantiles (n >= 10)
dump("""SELECT m.DrugID id, r.name, r.unit, COUNT(*) n, COUNT(DISTINCT m.CaseID) cases,
        SUM(m.IsSingleDose) single_dose FROM medication m LEFT JOIN ref r ON r.id = m.DrugID
        GROUP BY 1, 2, 3 HAVING COUNT(*) >= 10 ORDER BY n DESC""", "inspect_medication_items.csv")
dump("""SELECT l.LaboratoryID id, r.name, r.unit, r.loinc, COUNT(*) n, COUNT(DISTINCT l.CaseID) cases,
        quantile_cont(l.LaboratoryValue, 0.05) q05, median(l.LaboratoryValue) q50,
        quantile_cont(l.LaboratoryValue, 0.95) q95 FROM laboratory l LEFT JOIN ref r ON r.id = l.LaboratoryID
        GROUP BY 1, 2, 3, 4 HAVING COUNT(*) >= 10 ORDER BY n DESC""", "inspect_lab_items.csv")
dump("""SELECT d.DataID id, r.name, r.unit, COUNT(*) n, COUNT(DISTINCT d.CaseID) cases,
        quantile_cont(d.Val, 0.05) q05, median(d.Val) q50, quantile_cont(d.Val, 0.95) q95
        FROM data_float_h d LEFT JOIN ref r ON r.id = d.DataID
        GROUP BY 1, 2, 3 HAVING COUNT(*) >= 10 ORDER BY n DESC""", "inspect_float_items.csv")
dump("""SELECT d.DataID id, r.name, COUNT(*) n, COUNT(DISTINCT d.CaseID) cases FROM data_range d
        LEFT JOIN ref r ON r.id = d.DataID GROUP BY 1, 2 HAVING COUNT(*) >= 10 ORDER BY n DESC""",
     "inspect_range_items.csv")
dump("""SELECT f.name field, v.name value, COUNT(*) n FROM data_ref d LEFT JOIN ref f ON f.id = d.FieldID
        LEFT JOIN ref v ON v.id = d.RefID GROUP BY 1, 2 HAVING COUNT(*) >= 10 ORDER BY 1, n DESC""",
     "inspect_data_ref_fields.csv")
dump("""SELECT r.name unit, COUNT(*) n, COUNT(DISTINCT u.CaseID) cases FROM unitlog u LEFT JOIN ref r
        ON r.id = u.HospitalUnit GROUP BY 1 HAVING COUNT(*) >= 10 ORDER BY n DESC""", "inspect_unitlog_units.csv")

summary["runtime_s"] = round(time.time() - t0, 1)
with open(os.path.join(OUT, "inspect_summary.json"), "w") as fh:
    json.dump(summary, fh, indent=1)
h = hashlib.sha256(open(os.path.abspath(__file__), "rb").read()).hexdigest()[:16]
with open(os.path.join(LOG, "sicdb_inspect.log"), "a") as fh:
    fh.write(f"{datetime.datetime.now().isoformat()} sicdb_inspect.py sha256[:16]={h} {json.dumps(summary)}\n")
print(json.dumps(summary, indent=1))
