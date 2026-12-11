"""SICdb v1.0.8 (Salzburg, Austria, 2013-2021) -> the project's common format (external set "sicdb").
Amendment A3 (docs/protocol_deviations.md). Writes data/sicdb/: cohort.parquet, concepts.parquet, urine.parquet,
vaso.parquet, vent.parquet. Row-level data stays local; console prints counts only.
Then: set SEPSIS_SET=sicdb; .venv\\Scripts\\python.exe code\\pilot\\pipeline_cohorts.py

Harmonisation rules (fixed 29 Nov 2026 from schema aggregates in results/sicdb/inspect_*.csv and
docs/sicdb_harmonisation_notes.md, BEFORE any SICdb outcome is scored):
S1 Time base: all offsets are seconds from the case's first Metavision admission (may include preceding surgery);
   a fixed calendar origin (2000-01-01) is used for every case. ICU intime = origin + ICUOffset; ICU outtime =
   origin + TimeOfStay (end of the Metavision case).
S2 ICU stays only: SICdb also holds intermediate-care wards (INIC, INID: no invasive ventilation, CRRT or ECMO).
   A case counts if unitlog or cases.HospitalUnit shows a high-level ICU unit (CWIN, INBD, INCV, CWCV). First such
   case per PatientID (OffsetAfterFirstAdmission, then CaseID); AgeOnAdmission >= 18 (5-year bins, 90+ = 90).
S3 Hospital death = HospitalDischargeType 'Sterbefall' or DischargeState 'verstorben'. Death time = origin +
   OffsetOfDeath if present and not later than hospital discharge + 24 h, else the ICU outtime (ICU death) or the
   hospital discharge time (origin + HospitalDischargeDay days + 12 h). For ICU deaths the death time is capped at
   outtime so that the pipeline's ICU-death rule (death <= outtime + 6 h) holds. 'Unknown' ICU discharge state is
   alive unless the hospital death time falls within the ICU stay.
S4 Vitals from data_float_h (hourly aggregates over the hour starting at Offset): HR 707, SpO2 710, temperature 709,
   MAP 703 (arterial) or 706 (non-invasive), SBP 701 or 704, RR 2274 (ECG) or 719 / 2282 (ventilator), FiO2 2283
   (%). t_measured = Offset, t_available = Offset + 1 h (the hour must be complete).
S5 Labs (laboratory; Offset used as measured and available time): creatinine 367, total bilirubin 333, platelets
   314 (g/L = 10^9/L), WBC 301, BUN = urea 355 / 2.14, sodium 686/469, potassium 685/463, glucose 656/348,
   bicarbonate 666 (HCO3 act, BGA)/456, haemoglobin 289/658, lactate 657/465, PaO2 689 (arterial BGA; venous 694 and
   temperature-corrected 664 excluded).
S6 No GCS in SICdb (RASS only): the CNS SOFA component and the gcs predictor are missing for all patients (5 of 6
   SOFA components available; protocol s2 requires >= 4). SICdb's processed SOFA (DataID 3139) is not used.
S7 Antibiotics: medication rows whose DrugID name matches the systemic antibacterial name list (German spellings;
   41 items, results/sicdb/inspect_medication_items.csv); Offset = start time; window ICU intime +/- 7 days.
S8 No microbiology table: F1 = abx_culture NOT COMPUTABLE.
S9 Vasopressors: norepinephrine 773 and dobutamine 2307 (data_float_h, g/kg/h -> mcg/kg/min x 1e6/60);
   epinephrine 1502 and dopamine 1618 from medication (continuous rows, AmountPerMinute in g/min -> mcg/kg/min with
   WeightOnAdmission, 80 kg if missing). Vasopressin is not part of SOFA and is not used.
S10 Ventilation: data_range EndotrachealTube 720 and TrachealCannula 3041 (start/end) -> InvasiveVent.
S11 Urine output: data_float_h 725 'Urine (c)' (ml in the hour), charttime = Offset + 1 h.
S12 Surgical subgroup = SurgicalAdmissionType 'Elective Surgery' or 'Urgent Surgery'. Leakage blacklist: saps3,
   ICD10 fields, DiagnosisT2, AdmissionFormHasSepsis, discharge fields, KDIGO and SOFA processed fields are never
   used as predictors.
Run: .venv\\Scripts\\python.exe code\\external\\sicdb_extract.py
"""
import datetime as dt, hashlib, json, os, re, time
import duckdb
import numpy as np
import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
B = os.path.join(ROOT, "data", "raw", "sicdb", "files").replace("\\", "/") + "/"
OUT = os.path.join(ROOT, "data", "sicdb"); os.makedirs(OUT, exist_ok=True)
ORIGIN = pd.Timestamp("2000-01-01")
H = 3600
HL = ("CWIN", "INBD", "INCV", "CWCV")
FLOAT = {707: "hr", 710: "spo2", 709: "temp", 703: "map", 706: "map_ni", 701: "sbp", 704: "sbp_ni", 2274: "rr",
         719: "rr_vent", 2282: "rr_vent2", 2283: "fio2"}
LAB = {367: "creatinine", 333: "bilirubin", 314: "platelets", 301: "wbc", 355: "urea", 686: "sodium", 469: "sodium",
       685: "potassium", 463: "potassium", 656: "glucose", 348: "glucose", 666: "bicarbonate", 456: "bicarbonate",
       289: "hemoglobin", 658: "hemoglobin", 657: "lactate", 465: "lactate", 689: "pao2"}
LIMITS = {"hr": (0, 300), "sbp": (0, 300), "map": (0, 250), "rr": (0, 80), "spo2": (0, 100), "temp": (25, 45),
          "fio2": (21, 100), "gcs": (3, 15), "lactate": (0, 30), "creatinine": (0, 30), "bilirubin": (0, 80),
          "platelets": (0, 2000), "wbc": (0, 500), "bun": (0, 300), "sodium": (90, 200), "potassium": (1, 12),
          "glucose": (10, 2000), "bicarbonate": (0, 60), "pao2": (10, 800), "hemoglobin": (1, 25)}
ABX = re.compile(r"cillin|cef|penem|mycin|micin|floxacin|cyclin|vancomycin|teicoplanin|linezolid|metronidazol|"
                 r"sulfametoxazol|sulfamethoxazol|trimethoprim|colistin|polymyxin|fosfomycin|aztreonam|clindamycin|"
                 r"tazobactam|sulbactam|clavulan|nitrofurantoin|rifamp|chloramphenicol|daptomycin|tigecyclin|"
                 r"ceftazidim|imipenem", re.I)
ABX_EXCL = re.compile(r"salbe|augen|tropf|creme|gel\b|lotion|ohren|vagin|supp|inhal|vernebl|spül|mycophenol|"
                      r"nystatin|amphotericin|rapamycin|mitomycin|bleomycin|actinomycin|daunorubicin|streptozocin", re.I)
W_LO, W_HI = -48 * H, 72 * H


def main():
    t_start = time.time()
    con = duckdb.connect()
    for t in ["cases", "d_references", "data_range", "laboratory", "medication", "unitlog"]:
        con.sql(f"CREATE VIEW {t} AS SELECT * FROM read_csv_auto('{B}{t}.csv.gz', sample_size=-1)")
    con.sql(f"""CREATE VIEW fh AS SELECT CaseID, DataID, "Offset" o, Val FROM read_csv('{B}data_float_h.csv.gz',
            columns={{'id':'BIGINT','CaseID':'BIGINT','DataID':'BIGINT','Offset':'BIGINT','Val':'DOUBLE',
            'cnt':'BIGINT','rawdata':'VARCHAR'}}, header=true)""")
    con.sql("CREATE TABLE ref AS SELECT ReferenceGlobalID id, ReferenceValue v FROM d_references")
    hl = ",".join(f"'{u}'" for u in HL)
    c = con.sql(f"""
        WITH hlc AS (SELECT DISTINCT u.CaseID FROM unitlog u JOIN ref r ON r.id = u.HospitalUnit WHERE r.v IN ({hl})
                     UNION SELECT c.CaseID FROM cases c JOIN ref r ON r.id = c.HospitalUnit WHERE r.v IN ({hl})),
        k AS (SELECT c.*, ROW_NUMBER() OVER (PARTITION BY c.PatientID
                     ORDER BY c.OffsetAfterFirstAdmission NULLS FIRST, c.CaseID) rn
              FROM cases c WHERE c.CaseID IN (SELECT CaseID FROM hlc))
        SELECT k.CaseID, k.PatientID, k.ICUOffset, k.TimeOfStay, k.OffsetOfDeath, k.HospitalDischargeDay,
               k.AgeOnAdmission age, k.WeightOnAdmission weight, hd.v hosp_dis, ds.v icu_dis, sx.v sex, hu.v unit,
               sa.v surg FROM k
        LEFT JOIN ref hd ON hd.id = k.HospitalDischargeType LEFT JOIN ref ds ON ds.id = k.DischargeState
        LEFT JOIN ref sx ON sx.id = k.Sex LEFT JOIN ref hu ON hu.id = k.HospitalUnit
        LEFT JOIN ref sa ON sa.id = k.SurgicalAdmissionType
        WHERE k.rn = 1 AND k.AgeOnAdmission >= 18""").df()
    for col in ["ICUOffset", "TimeOfStay", "OffsetOfDeath", "HospitalDischargeDay", "age", "weight"]:
        c[col] = pd.to_numeric(c[col], errors="coerce").astype(float)
    sec = lambda s: ORIGIN + pd.to_timedelta(s, unit="s")
    intime, outtime = sec(c.ICUOffset), sec(c.TimeOfStay)
    dday = c.HospitalDischargeDay.fillna(c.TimeOfStay / 86400)
    disch = pd.concat([outtime, ORIGIN + pd.to_timedelta(dday * 24 + 12, unit="h")], axis=1).max(axis=1)
    icu_dead = c.icu_dis.eq("verstorben")
    dead = c.hosp_dis.eq("Sterbefall") | icu_dead
    dt_off = sec(c.OffsetOfDeath)
    ok_off = c.OffsetOfDeath.notna() & (dt_off <= disch + pd.Timedelta(hours=24))
    death = pd.Series(np.where(ok_off, dt_off, np.where(icu_dead, outtime, disch)), index=c.index)
    death = pd.to_datetime(death)
    death = death.where(~icu_dead, pd.concat([death, outtime], axis=1).min(axis=1))
    coh = pd.DataFrame({"subject_id": c.PatientID, "hadm_id": c.CaseID, "stay_id": c.CaseID, "intime": intime,
                        "outtime": outtime, "dischtime": disch, "deathtime": death.where(dead),
                        "hospital_expire_flag": dead.astype(int), "age": c.age,
                        "gender": c.sex.map({"male": "M", "female": "F"}), "first_careunit": c.unit,
                        "surgical": c.surg.isin(["Elective Surgery", "Urgent Surgery"])})
    coh["deathtime"] = pd.to_datetime(coh.deathtime)
    coh.to_parquet(os.path.join(OUT, "cohort.parquet"), index=False)
    con.register("coh", c[["CaseID", "ICUOffset", "weight"]])

    ids = ",".join(str(i) for i in list(FLOAT) + [725, 773, 2307])
    f = con.sql(f"""SELECT fh.CaseID, fh.DataID, fh.o, fh.Val FROM fh JOIN coh USING (CaseID)
                    WHERE fh.DataID IN ({ids}) AND fh.o >= coh.ICUOffset + {W_LO}
                    AND fh.o <= coh.ICUOffset + {W_HI}""").df()
    v = f[f.DataID.isin(FLOAT)].copy()
    v["feature"] = v.DataID.map(FLOAT).str.replace(r"_ni$|_vent2?$", "", regex=True)
    V = pd.DataFrame({"stay_id": v.CaseID, "feature": v.feature, "value": v.Val, "t_measured": sec(v.o),
                      "t_available": sec(v.o + H), "source_table": "data_float_h"})
    lab_ids = ",".join(str(i) for i in LAB)
    lb = con.sql(f"""SELECT l.CaseID, l.LaboratoryID, l."Offset" o, l.LaboratoryValue val FROM laboratory l
                     JOIN coh USING (CaseID) WHERE l.LaboratoryID IN ({lab_ids})
                     AND l."Offset" >= coh.ICUOffset + {W_LO} AND l."Offset" <= coh.ICUOffset + {W_HI}""").df()
    lb["feature"] = lb.LaboratoryID.map(LAB)
    u = lb.feature == "urea"; lb.loc[u, "val"] = lb.loc[u, "val"] / 2.14; lb.loc[u, "feature"] = "bun"
    L = pd.DataFrame({"stay_id": lb.CaseID, "feature": lb.feature, "value": lb.val, "t_measured": sec(lb.o),
                      "t_available": sec(lb.o), "source_table": "laboratory"})
    phys = pd.concat([V, L], ignore_index=True).dropna(subset=["value", "t_measured"])
    lo = phys.feature.map(lambda k: LIMITS[k][0]); hi = phys.feature.map(lambda k: LIMITS[k][1])
    phys = phys[phys.value.between(lo, hi)]

    names = con.sql("SELECT id, v FROM ref").df().set_index("id").v
    med = con.sql(f"""SELECT m.CaseID, m.DrugID, m."Offset" o, m.IsSingleDose sd, m.AmountPerMinute apm, coh.weight
                      FROM medication m JOIN coh USING (CaseID)
                      WHERE m."Offset" >= coh.ICUOffset - {7 * 24 * H}
                      AND m."Offset" <= coh.ICUOffset + {7 * 24 * H}""").df()
    nm = med.DrugID.map(names).astype(str)
    ab = med[nm.str.contains(ABX) & ~nm.str.contains(ABX_EXCL)]
    A = pd.DataFrame({"stay_id": ab.CaseID, "feature": "antibiotic", "value": 1.0, "t_measured": sec(ab.o),
                      "t_available": sec(ab.o), "source_table": "antibiotic"})
    ev = pd.concat([phys, A], ignore_index=True); ev["date_only"] = False
    ev.to_parquet(os.path.join(OUT, "concepts.parquet"), index=False)

    va = []
    for iid, did in [(221906, 773), (221653, 2307)]:
        d = f[(f.DataID == did) & (f.Val > 0)]
        d = d.merge(c[["CaseID", "ICUOffset"]], on="CaseID")
        d = d[(d.o >= d.ICUOffset + W_LO) & (d.o <= d.ICUOffset + W_HI)]
        va.append(pd.DataFrame({"stay_id": d.CaseID, "itemid": iid, "starttime": sec(d.o), "endtime": sec(d.o + H),
                                "rate": d.Val * 1e6 / 60, "rateuom": "mcg/kg/min", "patientweight": 80.0}))
    for iid, did in [(221289, 1502), (221662, 1618)]:
        d = med[(med.DrugID == did) & (med.sd.fillna(0) == 0) & (med.apm > 0)]
        w = d.weight.where(d.weight.between(20, 300), 80.0)
        d = d.merge(c[["CaseID", "ICUOffset"]], on="CaseID")
        d = d[(d.o >= d.ICUOffset + W_LO) & (d.o <= d.ICUOffset + W_HI)]
        va.append(pd.DataFrame({"stay_id": d.CaseID, "itemid": iid, "starttime": sec(d.o), "endtime": pd.NaT,
                                "rate": d.apm.values * 1e6 / w.reindex(d.index).fillna(80.0).values,
                                "rateuom": "mcg/kg/min", "patientweight": 80.0}))
    pd.concat(va, ignore_index=True).to_parquet(os.path.join(OUT, "vaso.parquet"), index=False)
    ur = f[f.DataID == 725]
    pd.DataFrame({"stay_id": ur.CaseID, "charttime": sec(ur.o + H), "urineoutput": ur.Val}).to_parquet(
        os.path.join(OUT, "urine.parquet"), index=False)
    ve = con.sql("""SELECT r.CaseID, r."Offset" o, r.OffsetEnd oe FROM data_range r JOIN coh USING (CaseID)
                    WHERE r.DataID IN (720, 3041)""").df()
    pd.DataFrame({"stay_id": ve.CaseID, "starttime": sec(ve.o), "endtime": sec(ve.oe),
                  "ventilation_status": "InvasiveVent"}).to_parquet(os.path.join(OUT, "vent.parquet"), index=False)

    log = {"date": dt.datetime.now().isoformat(), "script_sha256": hashlib.sha256(open(__file__, "rb").read()).hexdigest(),
           "n_first_adult_icu_stays": int(len(coh)), "hospital_deaths": int(coh.hospital_expire_flag.sum()),
           "icu_deaths_discharge_state": int(icu_dead.sum()),
           "deathtime_from_offsetofdeath": int((dead & ok_off).sum()), "n_stays_with_abx": int(A.stay_id.nunique()),
           "abx_items_matched": sorted(nm[nm.str.contains(ABX) & ~nm.str.contains(ABX_EXCL)].unique().tolist()),
           "stays_with_feature": {k: int(v) for k, v in ev.groupby("feature").stay_id.nunique().items()},
           "n_vaso_rows": int(sum(len(x) for x in va)), "n_vent_rows": int(len(ve)), "n_urine_rows": int(len(ur)),
           "runtime_s": round(time.time() - t_start)}
    os.makedirs(os.path.join(ROOT, "logs"), exist_ok=True)
    json.dump(log, open(os.path.join(ROOT, "logs", f"sicdb_extract_{dt.datetime.now():%Y%m%d_%H%M%S}.json"), "w"),
              indent=1)
    print(json.dumps({k: v for k, v in log.items() if k not in ("script_sha256", "abx_items_matched")}, indent=1))


if __name__ == "__main__":
    main()
