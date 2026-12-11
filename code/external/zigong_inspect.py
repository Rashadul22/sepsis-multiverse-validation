"""Zigong v1.1 schema inspection for concept mapping. AGGREGATES ONLY (item names, counts, units, value ranges as
quantiles over >= 10 values); no row-level data is printed. Output: results/zigong/inspect_*.csv + console summary.
Run: .venv\\Scripts\\python.exe code\\external\\zigong_inspect.py
"""
import os
import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
Z = os.path.join(ROOT, "data", "raw", "zigong", "tables", "DataTables")
OUT = os.path.join(ROOT, "results", "zigong"); os.makedirs(OUT, exist_ok=True)
rd = lambda f, **k: pd.read_csv(os.path.join(Z, f), low_memory=False, **k)

b = rd("dtBaseline.csv"); o = rd("dtOutCome.csv", usecols=["PATIENT_ID", "Follow_Vital", "Death_Date"])
t = rd("dtTransfer.csv"); icd = rd("dtICD.csv", usecols=["INP_NO", "Status_Discharge"])
print("baseline rows", len(b), "patients", b.PATIENT_ID.nunique(), "admissions", b.INP_NO.nunique())
print("outcome rows", len(o), "death_date non-null", int(o.Death_Date.notna().sum()))
print("Follow_Vital counts:", o.Follow_Vital.value_counts(dropna=False).to_dict())
print("Status_Discharge (per admission):", icd.drop_duplicates("INP_NO").Status_Discharge.value_counts().to_dict())
print("TransferDept counts:", t.TransferDept.value_counts().head(25).to_dict())
print("AdmitDept top:", b.AdmitDept.value_counts().head(10).to_dict())
print("ICU_discharge_time non-null:", int(b.ICU_discharge_time.notna().sum()))

lab = rd("dtLab.csv", usecols=["Item", "Unit", "LabValue", "Category"])
lab["num"] = pd.to_numeric(lab.LabValue, errors="coerce")
li = lab.groupby(["Category", "Item", "Unit"], dropna=False).agg(n=("num", "size"), n_num=("num", "count"),
                                                               q05=("num", lambda x: x.quantile(.05)),
                                                               q50=("num", "median"),
                                                               q95=("num", lambda x: x.quantile(.95))).reset_index()
li = li[li.n >= 10].sort_values("n", ascending=False); li.to_csv(os.path.join(OUT, "inspect_lab_items.csv"), index=False)

nc = rd("dtNursingChart.csv")
rows = []
for c in nc.columns:
    s = nc[c]; num = pd.to_numeric(s, errors="coerce").astype(float)
    top = s.dropna().astype(str).value_counts()
    top = top[top >= 10].head(8).to_dict() if num.notna().sum() < 0.5 * s.notna().sum() else {}
    rows.append({"column": c, "non_null": int(s.notna().sum()), "numeric": int(num.notna().sum()),
                 "q05": num.quantile(.05), "q50": num.median(), "q95": num.quantile(.95), "top_text_values": top})
pd.DataFrame(rows).to_csv(os.path.join(OUT, "inspect_nursing_columns.csv"), index=False)

dr = rd("dtDrugs.csv", usecols=["DrugName", "Drug_time"])
dn = dr.DrugName.value_counts(); dn = dn[dn >= 10]
dn.rename("n").to_csv(os.path.join(OUT, "inspect_drug_names.csv"))
print("lab items (n>=10):", len(li), " nursing columns:", len(nc.columns), " drug names (n>=10):", len(dn))
