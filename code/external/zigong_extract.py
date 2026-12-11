"""Zigong Fourth People's Hospital infection ICU database v1.1 -> the project's common format (external set "zigong").

Writes data/zigong/: cohort.parquet, concepts.parquet (long table: stay_id, feature, value, t_measured, t_available,
source_table, date_only), urine.parquet, vaso.parquet, vent.parquet. Row-level data stays local; console prints
counts only. Then run code/pilot/pipeline_cohorts.py with SEPSIS_SET=zigong.

Harmonisation decisions (also in code/concepts/mapping_log.csv; all fixed BEFORE any Zigong outcome is scored):
Z1 Times are hours from hospital admission; converted to datetimes from a fixed epoch (2000-01-01). Only relative
   times matter.
Z2 ICU stay = first contiguous block of ICU segments in dtTransfer (department name contains ICU/NICU/RICU/EICU;
   segments joined if the gap is <= 1 h). intime = block start, outtime = block end. One stay per patient (first
   admission only, as in the database).
Z3 No storage/result time is recorded: t_available = t_measured for every value (labs therefore look available
   slightly earlier than in MIMIC-IV; reported as a limitation).
Z4 Units converted to MIMIC-IV units: creatinine umol/L / 88.4, bilirubin umol/L / 17.1, urea mmol/L x 2.8 (BUN
   mg/dL), glucose mmol/L x 18, haemoglobin g/L / 10. Blood-gas THB and PO2(T)/P50 items are not used.
Z5 MAP is not charted: MAP = (SBP + 2 x DBP) / 3 from the same chart row (invasive if present, else non-invasive).
Z6 GCS components parsed from the leading digit of eye/motor/verbal text; verbal 'T' (artificial airway) = 1 (as
   MIMIC-IV records an intubated verbal score); motor 'S' = missing.
Z7 FiO2 is not recorded numerically (the FIO2 column holds only the unit). FiO2 is derived from documented oxygen
   therapy: room air (no device) 21%; nasal cannula / mask / Venturi / high-flow: 21 + 4 x flow (L/min), max 60%;
   endotracheal tube / tracheostomy / ventilator mode without flow: 40% (assumption). Used for both the predictor
   and the respiratory SOFA component; reported as a limitation.
Z8 Invasive ventilation = oxygen mode endotracheal tube or tracheostomy, or an invasive ventilator mode (SIMV, IPPV,
   V/C, VC, PC, P/C, PRVC, A/C); each charted row gives an interval [t - 2 h, t + 2 h].
Z9 Antibiotics: systemic antibacterial prescriptions (dtDrugs, prescription time; name list in ABX below); antifungal,
   antiviral and topical products excluded. Prescription time is treated as start time.
Z10 No microbiology table: culture-based infection evidence (F1 = abx_culture) is NOT COMPUTABLE in Zigong.
Z11 Vasopressors: prescriptions only, no rates. Dose set to a pre-fixed low value so that SOFA cardiovascular = 3
   for norepinephrine/adrenaline/dopamine (0.05 ug/kg/min; dopamine 6) and 2 for dobutamine; phenylephrine and
   metaraminol not scored (as in MIMIC-IV).
Z12 Hospital death = discharge status 'Dead' only (157 admissions; the publication reports 161 in-hospital deaths).
   Death_Date is day-level: 446 other patients have a death date <= discharge time, mostly 'Recovered'/'Uncovered'
   discharges dying the same day (palliative 'automatic discharge'); they are NOT counted as hospital deaths (checked
   27 Nov 2026 from aggregates, before any model was scored on Zigong). deathtime = min(death date, discharge time)
   for status 'Dead'.
Run: .venv\\Scripts\\python.exe code\\external\\zigong_extract.py
"""
import hashlib, json, os, re, sys, time, datetime as dt
import numpy as np
import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
Z = os.path.join(ROOT, "data", "raw", "zigong", "tables", "DataTables")
OUT = os.path.join(ROOT, "data", "zigong"); os.makedirs(OUT, exist_ok=True)
EPOCH = pd.Timestamp("2000-01-01")
H = pd.Timedelta(hours=1)
rd = lambda f, **k: pd.read_csv(os.path.join(Z, f), low_memory=False, **k)
def ts(h):  # Z1; offsets outside -1 y .. +5 y are corrupt in the source and set missing
    h = pd.Series(pd.to_numeric(h, errors="coerce"), index=getattr(h, "index", None)); h = h.where(h.between(-24 * 365, 24 * 365 * 5))
    return EPOCH + pd.to_timedelta(h, unit="h")
ICU_RE = re.compile(r"ICU|NICU|RICU|EICU", re.I)
LAB = {  # Item -> (feature, multiplier)
    "White blood cell (WBC)": ("wbc", 1), "Platelet (PLT)": ("platelets", 1), "Urea (urea)": ("bun", 2.8),
    "Creatinine (enzymatic method) (CRE)": ("creatinine", 1 / 88.4), "Potassium ion (K +)": ("potassium", 1),
    "Potassium (k)": ("potassium", 1), "Potassium ion concentration (CK +)": ("potassium", 1),
    "Sodium ion (Na +)": ("sodium", 1), "Sodium (NA)": ("sodium", 1), "Sodium ion concentration (CNA +)": ("sodium", 1),
    "Measured bicarbonate (hco3act)": ("bicarbonate", 1), "HCO3 - measured bicarbonate (HCO3 -)": ("bicarbonate", 1),
    "Hemoglobin (Hgb)": ("hemoglobin", 0.1), "Oxygen partial pressure (PO2)": ("pao2", 1),
    "Arterial oxygen partial pressure (PO2)": ("pao2", 1), "Glucose (Glu)": ("glucose", 18),
    "Glucose concentration (cglu)": ("glucose", 18), "Lactic acid (LAC)": ("lactate", 1),
    "Lactic acid concentration (CLAC)": ("lactate", 1), "Total bilirubin (TBIL)": ("bilirubin", 1 / 17.1),
}
ABX = re.compile(r"cillin|cef|ceph|penem|mycin|micin|floxacin|cycline|vancomycin|teicoplanin|linezolid|"
                 r"metronidazole|ornidazole|tinidazole|sulfamethoxazole|trimethoprim|colistin|polymyxin|"
                 r"fosfomycin|aztreonam|clindamycin|tazobactam|sulbactam|clavulan|nitrofurantoin|rifampicin|"
                 r"chloramphenicol|daptomycin|tigecycline", re.I)
ABX_EXCL = re.compile(r"eye|ointment|cream|gel|drops|lotion|ear |vaginal|suppositor|mycophenol|nystatin|"
                      r"amphotericin|rapamycin|mitomycin|bleomycin|actinomycin|daunorubicin|streptozocin", re.I)
VASO = {"Norepinephrine": (221906, 0.05), "Adrenaline": (221289, 0.05), "dopamine": (221662, 6.0),
        "Dobutamine": (221653, 5.0)}
LIMITS = {"hr": (0, 300), "sbp": (0, 300), "map": (0, 250), "rr": (0, 80), "spo2": (0, 100), "temp": (25, 45),
          "fio2": (21, 100), "gcs": (3, 15), "lactate": (0, 30), "creatinine": (0, 30), "bilirubin": (0, 80),
          "platelets": (0, 2000), "wbc": (0, 500), "bun": (0, 300), "sodium": (90, 200), "potassium": (1, 12),
          "glucose": (10, 2000), "bicarbonate": (0, 60), "pao2": (10, 800), "hemoglobin": (1, 25)}


def main():
    t_start = time.time()
    b = rd("dtBaseline.csv"); o = rd("dtOutCome.csv", usecols=["PATIENT_ID", "Death_Date"])
    icd = rd("dtICD.csv", usecols=["INP_NO", "Status_Discharge"]).drop_duplicates("INP_NO")
    t = rd("dtTransfer.csv")
    # Z2: first contiguous ICU block
    t = t[t.TransferDept.astype(str).str.contains(ICU_RE)].sort_values(["INP_NO", "StartTime"])
    t["new"] = (t.StartTime - t.groupby("INP_NO").StopTime.shift() > 1) | t.INP_NO.ne(t.INP_NO.shift())
    t["blk"] = t.groupby("INP_NO").new.cumsum()
    blk = t[t.blk == 1].groupby("INP_NO").agg(intime=("StartTime", "min"), outtime=("StopTime", "max"),
                                             first_careunit=("TransferDept", "first")).reset_index()
    c = b.merge(blk, on="INP_NO").merge(o, on="PATIENT_ID", how="left").merge(icd, on="INP_NO", how="left")
    c = c[c.Age >= 18]
    dead = c.Status_Discharge == "Dead"
    death_h = np.where(dead, np.fmin(c.Death_Date, c.DISCHARGE_DATE_TIME), np.nan)
    coh = pd.DataFrame({"subject_id": c.PATIENT_ID.values, "hadm_id": c.INP_NO.values, "stay_id": c.INP_NO.values,
                        "intime": ts(c.intime).values, "outtime": ts(c.outtime).values,
                        "dischtime": ts(c.DISCHARGE_DATE_TIME).values, "deathtime": ts(death_h).values,
                        "hospital_expire_flag": dead.astype(int).values, "age": c.Age.values,
                        "gender": c.SEX.astype(str).str[0].str.upper().values,
                        "first_careunit": c.first_careunit.values,
                        "surgical": c.AdmitDept.astype(str).str.contains("surg", case=False).values})
    coh.to_parquet(os.path.join(OUT, "cohort.parquet"), index=False)
    ids = set(coh.stay_id)
    win = coh.set_index("stay_id")[["intime"]]

    # labs (Z3, Z4)
    lab = rd("dtLab.csv", usecols=["INP_NO", "LabTime", "Item", "LabValue"])
    lab = lab[lab.Item.isin(LAB) & lab.INP_NO.isin(ids)]
    f = lab.Item.map(lambda k: LAB[k][0]); m = lab.Item.map(lambda k: LAB[k][1])
    L = pd.DataFrame({"stay_id": lab.INP_NO, "feature": f, "value": pd.to_numeric(lab.LabValue, errors="coerce") * m,
                      "t_measured": ts(lab.LabTime), "source_table": "dtLab"})

    # nursing chart (Z5-Z8)
    use = ["INP_NO", "ChartTime", "temperature", "heart_rate", "breathing", "Blood_oxygen_saturation",
           "Blood_pressure_high", "Blood_pressure_low", "Invasive_SBP", "Invasive_diastolic_blood_pressure",
           "Oxygen_inhalation_mode", "Oxygen_flow", "Breathing_pattern", "open_one's_eyes", "motion", "language",
           "Urine_volume"]
    n = rd("dtNursingChart.csv", usecols=use)
    n = n[n.INP_NO.isin(ids) & n.ChartTime.notna()]
    n["t"] = ts(n.ChartTime)
    num = lambda col: pd.to_numeric(n[col], errors="coerce")
    inv = num("Invasive_SBP").notna()
    sbp = num("Invasive_SBP").where(inv, num("Blood_pressure_high"))
    dbp = num("Invasive_diastolic_blood_pressure").where(inv, num("Blood_pressure_low"))
    def gd(col, T=None):
        s = n[col].astype("string").str.strip()
        v = pd.to_numeric(s.str.extract(r"^(\d)", expand=False), errors="coerce").astype(float)
        if T:
            v = v.mask(s.str.startswith(T).fillna(False).astype(bool), 1.0)
        return v
    gcs = gd("open_one's_eyes") + gd("motion") + gd("language", "T")
    mode = n.Oxygen_inhalation_mode.astype(str); flow = num("Oxygen_flow")
    airway = mode.isin(["气插导管", "气切导管"])
    ventmode = n.Breathing_pattern.astype(str).str.upper().isin(["SIMV", "IPPV", "V/C", "VC", "PC", "P/C", "PRVC", "A/C"])
    device = mode.isin(["鼻塞", "面罩", "文丘里", "经鼻高流量", "文丘里加温湿化"])
    fio2 = np.where(device & flow.notna(), np.minimum(21 + 4 * flow, 60),
                    np.where(airway | ventmode | (mode == "辅助"), 40.0,
                             np.where(n.Oxygen_inhalation_mode.isna() & n.Breathing_pattern.isna(), 21.0, np.nan)))
    V = []
    for feat, val in [("temp", num("temperature")), ("hr", num("heart_rate")), ("rr", num("breathing")),
                      ("spo2", num("Blood_oxygen_saturation")), ("sbp", sbp), ("map", (sbp + 2 * dbp) / 3),
                      ("gcs", gcs), ("fio2", pd.Series(fio2, index=n.index))]:
        V.append(pd.DataFrame({"stay_id": n.INP_NO, "feature": feat, "value": val, "t_measured": n.t,
                               "source_table": "dtNursingChart"}))
    phys = pd.concat([L] + V, ignore_index=True).dropna(subset=["value", "t_measured"])
    lo = phys.feature.map(lambda k: LIMITS[k][0]); hi = phys.feature.map(lambda k: LIMITS[k][1])
    phys = phys[phys.value.between(lo, hi)]

    # antibiotics (Z9), vasopressors (Z11)
    dr = rd("dtDrugs.csv", usecols=["PATIENT_ID", "DrugName", "Drug_time"])
    dr = dr.merge(coh[["subject_id", "stay_id"]], left_on="PATIENT_ID", right_on="subject_id")
    name = dr.DrugName.astype(str)
    ab = dr[name.str.contains(ABX) & ~name.str.contains(ABX_EXCL)]
    A = pd.DataFrame({"stay_id": ab.stay_id, "feature": "antibiotic", "value": 1.0, "t_measured": ts(ab.Drug_time),
                      "source_table": "antibiotic"}).dropna(subset=["t_measured"])
    ev = pd.concat([phys, A], ignore_index=True)
    ev["t_available"] = ev.t_measured; ev["date_only"] = False
    ev = ev[["stay_id", "feature", "value", "t_measured", "t_available", "source_table", "date_only"]]
    ev.to_parquet(os.path.join(OUT, "concepts.parquet"), index=False)
    va = []
    for key, (iid, dose) in VASO.items():
        d = dr[name.str.contains(key, case=False) & ~name.str.contains("Deoxy", case=False)]
        va.append(pd.DataFrame({"stay_id": d.stay_id, "itemid": iid, "starttime": ts(d.Drug_time), "endtime": pd.NaT,
                                "rate": dose, "rateuom": "mcg/kg/min", "patientweight": 80.0}))
    pd.concat(va).dropna(subset=["starttime"]).to_parquet(os.path.join(OUT, "vaso.parquet"), index=False)
    ur = n[num("Urine_volume").notna()]
    pd.DataFrame({"stay_id": ur.INP_NO, "charttime": ur.t, "urineoutput": pd.to_numeric(ur.Urine_volume)}).to_parquet(
        os.path.join(OUT, "urine.parquet"), index=False)
    vv = n[airway | ventmode]
    pd.DataFrame({"stay_id": vv.INP_NO, "starttime": vv.t - 2 * H, "endtime": vv.t + 2 * H,
                  "ventilation_status": "InvasiveVent"}).to_parquet(os.path.join(OUT, "vent.parquet"), index=False)

    cnt = ev.groupby("feature").stay_id.nunique().to_dict()
    log = {"date": dt.datetime.now().isoformat(), "script_sha256": hashlib.sha256(open(__file__, "rb").read()).hexdigest(),
           "n_baseline": int(len(b)), "n_icu_adult_stays": int(len(coh)),
           "hospital_deaths": int(coh.hospital_expire_flag.sum()), "stays_with_feature": cnt,
           "n_antibiotic_rows": int(len(A)), "n_vent_rows": int(len(vv)), "runtime_s": round(time.time() - t_start)}
    json.dump(log, open(os.path.join(ROOT, "logs", f"zigong_extract_{dt.datetime.now():%Y%m%d_%H%M%S}.json"), "w"),
              indent=1)
    print(json.dumps({k: v for k, v in log.items() if k != "script_sha256"}, indent=1))


if __name__ == "__main__":
    main()
