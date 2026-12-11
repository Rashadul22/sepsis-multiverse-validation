"""NWICU v0.1.0 schema inspection (AGGREGATES ONLY: headers, dictionary items, counts n >= 10, quantiles).
Also verifies every file against SHA256SUMS.txt. Output: results/nwicu/inspect_*.csv + console.
Run: .venv\\Scripts\\python.exe code\\external\\nwicu_inspect.py
"""
import hashlib, os
import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
B = os.path.join(ROOT, "data", "raw", "nwicu", "files", "northwestern-icu-nwicu-database-0.1.0")
OUT = os.path.join(ROOT, "results", "nwicu"); os.makedirs(OUT, exist_ok=True)
P = lambda *p: os.path.join(B, "data", *p)

bad = 0
for line in open(os.path.join(B, "SHA256SUMS.txt")):
    h, f = line.split(maxsplit=1); f = f.strip()
    if not f.startswith("data/"):
        continue
    hh = hashlib.sha256(open(os.path.join(B, f), "rb").read()).hexdigest(); bad += hh != h
print("sha256 mismatches:", bad)
for t in ["nw_hosp/admissions", "nw_hosp/patients", "nw_icu/icustays", "nw_hosp/labevents", "nw_icu/chartevents",
          "nw_hosp/emar", "nw_hosp/prescriptions", "nw_icu/procedureevents"]:
    print(t, list(pd.read_csv(P(t + ".csv.gz"), nrows=0).columns))
a = pd.read_csv(P("nw_hosp/admissions.csv.gz")); i = pd.read_csv(P("nw_icu/icustays.csv.gz"))
p = pd.read_csv(P("nw_hosp/patients.csv.gz"))
print("admissions", len(a), "patients", a.subject_id.nunique(), "hospital_expire_flag sum", int(a.hospital_expire_flag.sum()),
      "deathtime non-null", int(a.deathtime.notna().sum()))
print("icustays", len(i), "patients", i.subject_id.nunique(), "careunits", i.first_careunit.value_counts().to_dict())
print("patients dod non-null", int(p.dod.notna().sum()), "age q:", p.anchor_age.quantile([.05, .5, .95]).to_dict())
print("intime sample-free check: hour-level times present:", i.intime.astype(str).str.len().value_counts().to_dict())
pd.read_csv(P("nw_icu/d_items.csv.gz")).to_csv(os.path.join(OUT, "inspect_d_items.csv"), index=False)
pd.read_csv(P("nw_hosp/d_labitems.csv.gz")).to_csv(os.path.join(OUT, "inspect_d_labitems.csv"), index=False)
ch = pd.read_csv(P("nw_icu/chartevents.csv.gz"), usecols=["itemid", "valuenum"])
ch.groupby("itemid").valuenum.describe(percentiles=[.05, .5, .95])[lambda x: x["count"] >= 10].to_csv(os.path.join(OUT, "inspect_chart_items.csv"))
lb = pd.read_csv(P("nw_hosp/labevents.csv.gz"), usecols=["itemid", "valuenum"])
lb.groupby("itemid").valuenum.describe(percentiles=[.05, .5, .95])[lambda x: x["count"] >= 10].to_csv(os.path.join(OUT, "inspect_lab_items.csv"))
em = pd.read_csv(P("nw_hosp/emar.csv.gz"), usecols=lambda c: c in ("medication", "event_txt"))
em.groupby(["medication", "event_txt"], dropna=False).size().rename("n")[lambda x: x >= 10].to_csv(os.path.join(OUT, "inspect_emar.csv"))
pr = pd.read_csv(P("nw_hosp/prescriptions.csv.gz"), nrows=0).columns
print("prescriptions columns:", list(pr))
print("written results/nwicu/inspect_*.csv")
