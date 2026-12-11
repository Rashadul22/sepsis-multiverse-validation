"""eICU-CRD v2.0 (BigQuery physionet-data.eicu_crd) -> the project's common format (external set "eicu").

Writes data/eicu/: cohort.parquet, concepts.parquet (stay_id, feature, value, t_measured, t_available, source_table,
date_only), urine.parquet, vaso.parquet, vent.parquet. Row-level data stays local; console prints counts only.
Then: set SEPSIS_SET=eicu; .venv\\Scripts\\python.exe code\\pilot\\pipeline_cohorts.py

Harmonisation decisions (also in code/concepts/mapping_log.csv; all fixed BEFORE any eICU outcome is scored, from
schema aggregates in results/eicu/inspect_*.csv only):
E1 Times are minutes from unit admission (offsets); converted to datetimes from a fixed epoch (2000-01-01 = unit
   admission). Only relative times matter.
E2 Cohort: first unit stay per patient (uniquepid; order hospital discharge year, health-system stay id, unit visit
   number), age >= 18 ('> 89' = 90), known hospital discharge status, unit discharge offset > 0. All 208 hospitals.
   Event tables are extracted only for stays with >= 1 antibiotic order within +-7 days of unit admission (every
   sepsis pipeline requires an antibiotic, so this does not change any pipeline cohort).
E3 Outcome: death = hospital discharge status 'Expired' OR unit discharge status 'Expired'; death time = unit discharge
   offset if the unit status is 'Expired', else hospital discharge offset.
E4 Vital signs and GCS from nursecharting (nurse-validated, closest to MIMIC-IV chartevents), not the 5-minute
   vitalperiodic stream. t_available = nursingchartentryoffset (entry time, like MIMIC storetime), never earlier than
   the chart time. GCS = 'GCS Total' only. Invasive and non-invasive BP both map to sbp/map (as in MIMIC-IV).
   Temperature F -> C.
E5 Labs: lab table, labresultoffset used as both measured and available time (eICU stores no collection time;
   result time is the time the value became available). Units already match MIMIC-IV (mg/dL, mmol/L, K/mcL, g/dL).
   glucose = 'glucose' (laboratory, not bedside); bicarbonate = serum 'bicarbonate' (blood-gas HCO3 not used).
E6 FiO2: respiratorycharting labels FiO2 / FIO2 (%) / O2 Percentage / Set Fraction of Inspired Oxygen (FIO2); values
   <= 1 are fractions (x 100). Entry offset = availability.
E7 Invasive ventilation (no derived table in eICU): respiratorycharting rows with ventilator-setting labels (Vent Rate,
   Adult Con Pt/Vent*, Mechanical Ventilator*, Tidal Volume (set)) and treatment rows containing 'mechanical
   ventilation'; each row gives an interval [t - 4 h, t + 4 h] (respiratory therapists chart about every 4 h).
E8 Antibiotics: medication orders not cancelled, systemic antibacterial name list (same list as Zigong), topical /
   ophthalmic / otic / inhaled / vaginal routes and products excluded; drugstartoffset = start time.
E9 Microbiology: microlab rows exist in only 22 of 208 hospitals and cover 0-76% of stays there (inspection 27 Nov
   2026). Absence of a culture row therefore does not mean no culture was taken: F1 = abx_culture is NOT COMPUTABLE
   in eICU (protocol section 2 rule), as decided on 25 Nov 2026 ("antibiotic-only is the harmonised primary").
E10 Vasopressors (infusiondrug): norepinephrine/levophed, epinephrine, dopamine, dobutamine. Rates labelled
   mcg/kg/min used as is; mcg/min divided by admission weight (default 80 kg, as in MIMIC-IV load_aux); rates in
   ml/hr or without a unit cannot be converted (no reliable concentration) and get the pre-fixed low dose used for
   Zigong (SOFA cardiovascular 3; dobutamine 2). Zero or missing rates are dropped. Phenylephrine/vasopressin not
   scored (as in MIMIC-IV).
E11 Urine output: intakeoutput output cells labelled urine / foley / voided amount / urethral catheter (not mixed
   urine-stool, counts or occurrences); cellvaluenumeric in ml; entry offset not needed (SOFA renal by event time,
   as MIMIC-IV derived urine_output).
E12 Subgroups: surgical = unit admission source Operating Room / Recovery Room / PACU; hospitalid kept (split within
   hospital, protocol section 7).
Run: .venv\\Scripts\\python.exe code\\external\\eicu_extract.py --billing <project> [--dry]
"""
import argparse, datetime as dt, hashlib, json, os, sys, time
import numpy as np
import pandas as pd
from google.cloud import bigquery

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
OUT = os.path.join(ROOT, "data", "eicu"); os.makedirs(OUT, exist_ok=True)
E = "physionet-data.eicu_crd"
EPOCH = pd.Timestamp("2000-01-01")
ABX_RE = (r"cillin|cef|ceph|penem|mycin|micin|floxacin|cycline|vancomycin|teicoplanin|linezolid|metronidazole|"
          r"flagyl|zosyn|unasyn|bactrim|sulfamethoxazole|trimethoprim|colistin|polymyxin|fosfomycin|aztreonam|"
          r"clindamycin|tazobactam|sulbactam|clavulan|nitrofurantoin|rifampin|rifampicin|chloramphenicol|daptomycin|"
          r"tigecycline|rocephin|ancef|cefepime|maxipime|levaquin|cipro|merrem|invanz|primaxin|zyvox")
ABX_EXCL = (r"ophth|ointment|cream|gel|drop|lotion|otic|vaginal|suppositor|topical|inhal|neb|mycophenol|nystatin|"
            r"amphotericin|rapamycin|mitomycin|bleomycin|actinomycin|daunorubicin|streptozocin|swab|wash|irrig")
NURSE = {"Heart Rate": "hr", "Respiratory Rate": "rr", "O2 Saturation": "spo2", "Non-Invasive BP Systolic": "sbp",
         "Non-Invasive BP Mean": "map", "Invasive BP Systolic": "sbp", "Invasive BP Mean": "map",
         "Temperature (C)": "temp", "Temperature (F)": "temp_f", "GCS Total": "gcs"}
LAB = {"lactate": "lactate", "creatinine": "creatinine", "total bilirubin": "bilirubin", "platelets x 1000": "platelets",
       "WBC x 1000": "wbc", "BUN": "bun", "sodium": "sodium", "potassium": "potassium", "glucose": "glucose",
       "bicarbonate": "bicarbonate", "paO2": "pao2", "Hgb": "hemoglobin"}
FIO2 = ["FiO2", "FIO2 (%)", "O2 Percentage", "Set Fraction of Inspired Oxygen (FIO2)"]
LIMITS = {"hr": (0, 300), "sbp": (0, 300), "map": (0, 250), "rr": (0, 80), "spo2": (0, 100), "temp": (25, 45),
          "fio2": (21, 100), "gcs": (3, 15), "lactate": (0, 30), "creatinine": (0, 30), "bilirubin": (0, 80),
          "platelets": (0, 2000), "wbc": (0, 500), "bun": (0, 300), "sodium": (90, 200), "potassium": (1, 12),
          "glucose": (10, 2000), "bicarbonate": (0, 60), "pao2": (10, 800), "hemoglobin": (1, 25)}
VASO = {"norepinephrine": (221906, 0.05), "epinephrine": (221289, 0.05), "dopamine": (221662, 6.0),
        "dobutamine": (221653, 5.0)}
W_LO, W_HI = -48 * 60, 72 * 60          # event window around unit admission (minutes), as the MIMIC-IV extraction
q = lambda xs: ",".join("'" + x.replace("'", "\\'") + "'" for x in xs)

COHORT = f"""
WITH p AS (
  SELECT patientunitstayid stay_id, uniquepid, patienthealthsystemstayid hadm_id, hospitalid, unitadmitsource,
         unittype first_careunit, gender, SAFE_CAST(REPLACE(age, '> 89', '90') AS INT64) age, admissionweight,
         unitdischargeoffset, unitdischargestatus, hospitaldischargeoffset, hospitaldischargestatus,
         ROW_NUMBER() OVER (PARTITION BY uniquepid ORDER BY hospitaldischargeyear, patienthealthsystemstayid,
                            unitvisitnumber) rn
  FROM `{E}.patient`),
ab AS (SELECT DISTINCT patientunitstayid stay_id FROM `{E}.medication`
  WHERE drugordercancelled = 'No' AND drugstartoffset BETWEEN -10080 AND 10080
    AND REGEXP_CONTAINS(LOWER(drugname), r'{ABX_RE}') AND NOT REGEXP_CONTAINS(LOWER(drugname), r'{ABX_EXCL}')
    AND NOT REGEXP_CONTAINS(LOWER(IFNULL(routeadmin, '')), r'{ABX_EXCL}|eye|ear|rect|derm|skin|vag'))
SELECT p.* EXCEPT (rn), ab.stay_id IS NOT NULL AS has_abx FROM p LEFT JOIN ab USING (stay_id)
WHERE rn = 1 AND age >= 18 AND hospitaldischargestatus IS NOT NULL AND unitdischargeoffset > 0"""


def queries():
    s = f"SELECT stay_id FROM ({COHORT}) WHERE has_abx"
    return {
        "nurse": f"""SELECT patientunitstayid stay_id, nursingchartcelltypevalname name, nursingchartoffset t,
              GREATEST(nursingchartentryoffset, nursingchartoffset) ta, SAFE_CAST(nursingchartvalue AS FLOAT64) v
            FROM `{E}.nursecharting` WHERE nursingchartcelltypevalname IN ({q(NURSE)})
              AND nursingchartoffset BETWEEN {W_LO} AND {W_HI} AND patientunitstayid IN ({s})""",
        "lab": f"""SELECT patientunitstayid stay_id, labname name, labresultoffset t, labresult v FROM `{E}.lab`
            WHERE labname IN ({q(LAB)}) AND labresultoffset BETWEEN {W_LO} AND {W_HI} AND patientunitstayid IN ({s})""",
        "resp": f"""SELECT patientunitstayid stay_id, respchartvaluelabel name, respchartoffset t,
              GREATEST(respchartentryoffset, respchartoffset) ta,
              SAFE_CAST(REPLACE(respchartvalue, '%', '') AS FLOAT64) v
            FROM `{E}.respiratorycharting`
            WHERE (respchartvaluelabel IN ({q(FIO2)}) OR respchartvaluelabel IN ('Vent Rate', 'Tidal Volume (set)')
                   OR STARTS_WITH(respchartvaluelabel, 'Adult Con Pt/Vent')
                   OR STARTS_WITH(respchartvaluelabel, 'Mechanical Ventilator'))
              AND respchartoffset BETWEEN {W_LO} AND {W_HI} AND patientunitstayid IN ({s})""",
        "treat": f"""SELECT patientunitstayid stay_id, treatmentoffset t FROM `{E}.treatment`
            WHERE LOWER(treatmentstring) LIKE '%mechanical ventilation%'
              AND treatmentoffset BETWEEN {W_LO} AND {W_HI} AND patientunitstayid IN ({s})""",
        "abx": f"""SELECT patientunitstayid stay_id, drugstartoffset t FROM `{E}.medication`
            WHERE drugordercancelled = 'No' AND drugstartoffset BETWEEN -10080 AND 10080
              AND REGEXP_CONTAINS(LOWER(drugname), r'{ABX_RE}') AND NOT REGEXP_CONTAINS(LOWER(drugname), r'{ABX_EXCL}')
              AND NOT REGEXP_CONTAINS(LOWER(IFNULL(routeadmin, '')), r'{ABX_EXCL}|eye|ear|rect|derm|skin|vag')
              AND patientunitstayid IN ({s})""",
        "infusion": f"""SELECT patientunitstayid stay_id, LOWER(drugname) name, infusionoffset t,
              SAFE_CAST(drugrate AS FLOAT64) v FROM `{E}.infusiondrug`
            WHERE REGEXP_CONTAINS(LOWER(drugname), r'norepinephrine|levophed|epinephrine|adrenalin|dopamine|dobutamine')
              AND infusionoffset BETWEEN {W_LO} AND {W_HI} AND patientunitstayid IN ({s})""",
        "urine": f"""SELECT patientunitstayid stay_id, intakeoutputoffset t, cellvaluenumeric v FROM `{E}.intakeoutput`
            WHERE cellpath LIKE '%Output%'
              AND REGEXP_CONTAINS(LOWER(celllabel), r'urine|foley|voided amount|urethral catheter')
              AND NOT REGEXP_CONTAINS(LOWER(celllabel), r'stool|count|occurrence')
              AND intakeoutputoffset BETWEEN {W_LO} AND {W_HI} AND patientunitstayid IN ({s})""",
    }


def T(m):
    return EPOCH + pd.to_timedelta(pd.to_numeric(m, errors="coerce"), unit="min")


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--billing", required=True); ap.add_argument("--dry", action="store_true")
    a = ap.parse_args(); cl = bigquery.Client(project=a.billing); t_start = time.time()
    Q = {"cohort": COHORT, **queries()}; raw, gb = {}, {}
    for k, sql in Q.items():
        job = cl.query(sql, job_config=bigquery.QueryJobConfig(dry_run=a.dry)); gb[k] = (job.total_bytes_processed or 0) / 1e9
        if not a.dry:
            raw[k] = job.result().to_dataframe(create_bqstorage_client=False)
            print(f"{k}: {len(raw[k])} rows, {gb[k]:.2f} GB", flush=True)
    print(f"TOTAL scanned {sum(gb.values()):.2f} GB (~${sum(gb.values())/1e3*6.25:.2f} if billed)")
    if a.dry:
        print({k: round(v, 2) for k, v in gb.items()}); return

    c = raw["cohort"]
    unit_dead = c.unitdischargestatus == "Expired"; dead = unit_dead | (c.hospitaldischargestatus == "Expired")
    death_m = np.where(unit_dead, c.unitdischargeoffset, np.where(dead, c.hospitaldischargeoffset, np.nan))
    coh = pd.DataFrame({"subject_id": c.uniquepid, "hadm_id": c.hadm_id, "stay_id": c.stay_id,
                        "hospitalid": c.hospitalid, "intime": EPOCH, "outtime": T(c.unitdischargeoffset),
                        "dischtime": T(c.hospitaldischargeoffset), "deathtime": T(death_m),
                        "hospital_expire_flag": dead.astype(int), "age": c.age,
                        "gender": c.gender.astype(str).str[0].str.upper(), "first_careunit": c.first_careunit,
                        "surgical": c.unitadmitsource.isin(["Operating Room", "Recovery Room", "PACU"]),
                        "weight": c.admissionweight, "has_abx": c.has_abx})
    coh.to_parquet(os.path.join(OUT, "cohort.parquet"), index=False)

    n = raw["nurse"]; n["feature"] = n.name.map(NURSE)
    f = n.feature == "temp_f"; n.loc[f, "v"] = (n.loc[f, "v"] - 32) * 5 / 9; n.loc[f, "feature"] = "temp"
    N = pd.DataFrame({"stay_id": n.stay_id, "feature": n.feature, "value": n.v, "t_measured": T(n.t),
                      "t_available": T(n.ta), "source_table": "nursecharting"})
    lb = raw["lab"]
    L = pd.DataFrame({"stay_id": lb.stay_id, "feature": lb.name.map(LAB), "value": lb.v, "t_measured": T(lb.t),
                      "t_available": T(lb.t), "source_table": "lab"})
    r = raw["resp"]; fi = r[r.name.isin(FIO2)].copy(); fi["v"] = np.where(fi.v <= 1, fi.v * 100, fi.v)
    F = pd.DataFrame({"stay_id": fi.stay_id, "feature": "fio2", "value": fi.v, "t_measured": T(fi.t),
                      "t_available": T(fi.ta), "source_table": "respiratorycharting"})
    phys = pd.concat([N, L, F], ignore_index=True).dropna(subset=["value", "t_measured"])
    lo = phys.feature.map(lambda k: LIMITS[k][0]); hi = phys.feature.map(lambda k: LIMITS[k][1])
    phys = phys[phys.value.between(lo, hi)]
    ab = raw["abx"]
    A = pd.DataFrame({"stay_id": ab.stay_id, "feature": "antibiotic", "value": 1.0, "t_measured": T(ab.t),
                      "t_available": T(ab.t), "source_table": "antibiotic"})
    ev = pd.concat([phys, A], ignore_index=True); ev["date_only"] = False
    ev["feature"] = ev.feature.astype("category"); ev["source_table"] = ev.source_table.astype("category")
    ev.to_parquet(os.path.join(OUT, "concepts.parquet"), index=False)

    vr = r[~r.name.isin(FIO2)][["stay_id", "t"]]
    ve = pd.concat([vr, raw["treat"][["stay_id", "t"]]])
    pd.DataFrame({"stay_id": ve.stay_id, "starttime": T(ve.t - 240), "endtime": T(ve.t + 240),
                  "ventilation_status": "InvasiveVent"}).to_parquet(os.path.join(OUT, "vent.parquet"), index=False)
    inf = raw["infusion"]; inf = inf[inf.v > 0].copy()
    inf["drug"] = np.select([inf.name.str.contains("norepinephrine|levophed"),
                             inf.name.str.contains("epinephrine|adrenalin"), inf.name.str.contains("dopamine"),
                             inf.name.str.contains("dobutamine")], list(VASO), None)
    inf = inf[inf.drug.notna()]
    kg, mn = inf.name.str.contains(r"\(mcg/kg/min\)"), inf.name.str.contains(r"\(mcg/min\)")
    fixed = inf.drug.map(lambda d: VASO[d][1])
    wt = inf.stay_id.map(coh.set_index("stay_id").weight)
    pd.DataFrame({"stay_id": inf.stay_id, "itemid": inf.drug.map(lambda d: VASO[d][0]), "starttime": T(inf.t),
                  "endtime": pd.NaT, "rate": np.where(kg | mn, inf.v, fixed),
                  "rateuom": np.where(mn, "mcg/min", "mcg/kg/min"), "patientweight": wt.values,
                  "dose_source": np.where(kg | mn, "charted", "fixed")}).to_parquet(
        os.path.join(OUT, "vaso.parquet"), index=False)
    u = raw["urine"].dropna(subset=["v"]); u = u[u.v.between(0, 5000)]
    pd.DataFrame({"stay_id": u.stay_id, "charttime": T(u.t), "urineoutput": u.v}).to_parquet(
        os.path.join(OUT, "urine.parquet"), index=False)

    log = {"date": dt.datetime.now().isoformat(), "command": " ".join(sys.argv),
           "script_sha256": hashlib.sha256(open(__file__, "rb").read()).hexdigest(), "GB_scanned": round(sum(gb.values()), 2),
           "n_first_adult_stays": int(len(coh)), "n_hospitals": int(coh.hospitalid.nunique()),
           "n_stays_with_abx": int(coh.has_abx.sum()), "hospital_deaths": int(coh.hospital_expire_flag.sum()),
           "hospital_deaths_abx_stays": int(coh[coh.has_abx].hospital_expire_flag.sum()),
           "stays_with_feature": {k: int(v) for k, v in ev.groupby("feature", observed=True).stay_id.nunique().items()},
           "vaso_rows_fixed_dose_share": round(float((~(kg | mn)).mean()), 3), "n_vent_rows": int(len(ve)),
           "runtime_s": round(time.time() - t_start)}
    json.dump(log, open(os.path.join(ROOT, "logs", f"eicu_extract_{dt.datetime.now():%Y%m%d_%H%M%S}.json"), "w"), indent=1)
    print(json.dumps({k: v for k, v in log.items() if k != "script_sha256"}, indent=1))


if __name__ == "__main__":
    main()
