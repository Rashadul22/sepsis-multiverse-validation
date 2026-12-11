"""INSPIRE v1.4.2 (Seoul National University Hospital, South Korea, 2011-2020) -> the project's common format
(external set "inspire"). Amendment A4 (docs/protocol_deviations.md). Writes data/inspire/: cohort.parquet,
concepts.parquet, urine.parquet, vaso.parquet, vent.parquet. Row-level data stays local; console prints counts only.
Then: set SEPSIS_SET=inspire; .venv\\Scripts\\python.exe code\\pilot\\pipeline_cohorts.py

Harmonisation rules (fixed 10 Dec 2026 from the schema aggregates in results/inspire/inspect_*.csv and
docs/inspire_eligibility_20261210.md, BEFORE any INSPIRE outcome is scored):
I1 Time base: all times are relative minutes (multiples of 5) on a per-patient time line shared by every table;
   a fixed calendar origin (2000-01-01) is used. ICU intime = icuin_time, outtime = icuout_time (operations table,
   post-operative ICU admission).
I2 ICU stays: operations rows with icuin_time and icuout_time present and age >= 18; first ICU stay per subject_id
   (earliest icuin_time, then op_id). stay_id = op_id, hadm_id = hadm_id. All stays are post-operative
   (surgical = True); first_careunit = surgical department.
I3 Hospital death = inhosp_death_time present; deathtime = that time; dischtime = discharge_time (or the death time
   if later). The ICU-death endpoint uses the common rule (death <= ICU outtime + 6 h). all-cause death after
   discharge is not used.
I4 Vitals from ward_vitals only (ward and ICU charting): hr, rr, spo2, temp (bt), sbp (art_sbp, else nibp_sbp), map
   (nibp_mbp; no arterial MAP exists in ward_vitals), fio2 (%). Intra-operative anaesthesia monitoring (vitals
   table) is NOT used: it is a different recording process with no counterpart in the other databases.
   t_measured = t_available = chart_time.
I5 GCS total = gcs_e + gcs_m + gcs_v recorded at the same chart_time; if gcs_v is missing and vent = 1 at that time
   (intubated), verbal = 1 (as for Zigong 'T'). Rows with a missing eye or motor score give no GCS.
I6 Labs (labs table; chart_time used as measured and available time; units already as in MIMIC-IV): creatinine,
   total_bilirubin -> bilirubin, platelet (/nL = 10^9/L) -> platelets, wbc, bun, sodium, potassium, glucose,
   hco3 (arterial blood gas) -> bicarbonate, hb -> hemoglobin, lacate -> lactate, pao2.
I7 Antibiotics: medications with ATC J01* and route iv or po (route 'ex' = external/topical excluded); chart_time
   (order time; 76% on whole hours) = start time; window ICU intime +/- 7 days. Most are perioperative prophylaxis;
   no exclusion is made here, the pipeline factor F2 handles prophylaxis exactly as in the other databases.
I8 No microbiology table: F1 = abx_culture NOT COMPUTABLE.
I9 Vasopressors: medications contain orders without dose or rate. Rows with route iv and atc C01CA03
   (norepinephrine), C01CA24 (epinephrine), C01CA04 (dopamine), C01CA07 (dobutamine) whose chart_time lies inside the
   ICU stay are taken as infusions at a NOMINAL dose: norepinephrine/epinephrine 0.05 mcg/kg/min (cardiovascular
   SOFA 3), dopamine 5 mcg/kg/min (SOFA 2), dobutamine any (SOFA 2). Cardiovascular SOFA 4 is therefore not reachable
   in INSPIRE (stated as a limitation). Vasopressin and phenylephrine are not part of SOFA and are not used.
I10 Ventilation: ward_vitals vent = 1 at chart_time -> invasive ventilation interval [t - 2 h, t + 2 h].
I11 Urine output: ward_vitals uo (mL recorded at chart_time); recorded for few stays, so renal SOFA rests mainly on
   creatinine.
I12 Leakage blacklist: diagnosis (ICD-10-CM), asa, icd10_pcs, discharge and all-cause death fields, and intra-operative
   data are never used as predictors.
Run: .venv\\Scripts\\python.exe -I code\\external\\inspire_extract.py
"""
import datetime as dt, hashlib, json, os, time
import duckdb
import numpy as np
import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
B = os.path.join(ROOT, "data", "raw", "inspire",
                 "inspire-a-publicly-available-research-dataset-for-perioperative-medicine-1.4.2").replace("\\", "/") + "/"
OUT = os.path.join(ROOT, "data", "inspire"); os.makedirs(OUT, exist_ok=True)
ORIGIN = pd.Timestamp("2000-01-01")
W_LO, W_HI = -48 * 60, 72 * 60          # minutes around ICU intime for physiology
WV = {"hr": "hr", "rr": "rr", "spo2": "spo2", "bt": "temp", "art_sbp": "sbp_art", "nibp_sbp": "sbp",
      "nibp_mbp": "map", "fio2": "fio2"}
LAB = {"creatinine": "creatinine", "total_bilirubin": "bilirubin", "platelet": "platelets", "wbc": "wbc",
       "bun": "bun", "sodium": "sodium", "potassium": "potassium", "glucose": "glucose", "hco3": "bicarbonate",
       "hb": "hemoglobin", "lacate": "lactate", "pao2": "pao2"}
LIMITS = {"hr": (0, 300), "sbp": (0, 300), "map": (0, 250), "rr": (0, 80), "spo2": (0, 100), "temp": (25, 45),
          "fio2": (21, 100), "gcs": (3, 15), "lactate": (0, 30), "creatinine": (0, 30), "bilirubin": (0, 80),
          "platelets": (0, 2000), "wbc": (0, 500), "bun": (0, 300), "sodium": (90, 200), "potassium": (1, 12),
          "glucose": (10, 2000), "bicarbonate": (0, 60), "pao2": (10, 800), "hemoglobin": (1, 25)}
VASO = {"C01CA03": (221906, 0.05), "C01CA24": (221289, 0.05), "C01CA04": (221662, 5.0), "C01CA07": (221653, 1.0)}


def main():
    t_start = time.time()
    con = duckdb.connect()
    for t in ["operations", "medications", "labs", "ward_vitals"]:
        con.sql(f"CREATE VIEW {t} AS SELECT * FROM read_csv_auto('{B}{t}.csv.gz', header=true, quote='\"', "
                f"escape='\"', sample_size=-1)")
    c = con.sql("""SELECT * FROM (SELECT op_id, subject_id, hadm_id, age, sex, department, icuin_time, icuout_time,
                   discharge_time, inhosp_death_time,
                   ROW_NUMBER() OVER (PARTITION BY subject_id ORDER BY icuin_time, op_id) rn FROM operations
                   WHERE icuin_time IS NOT NULL AND icuout_time IS NOT NULL AND age >= 18) WHERE rn = 1""").df()
    mn = lambda s: ORIGIN + pd.to_timedelta(pd.to_numeric(s, errors="coerce").astype(float), unit="m")
    dead = c.inhosp_death_time.notna()
    death = mn(c.inhosp_death_time)
    disch = pd.concat([mn(c.discharge_time), death, mn(c.icuout_time)], axis=1).max(axis=1)
    coh = pd.DataFrame({"subject_id": c.subject_id, "hadm_id": c.hadm_id, "stay_id": c.op_id,
                        "intime": mn(c.icuin_time), "outtime": mn(c.icuout_time), "dischtime": disch,
                        "deathtime": death.where(dead), "hospital_expire_flag": dead.astype(int), "age": c.age,
                        "gender": c.sex, "first_careunit": c.department, "surgical": True})
    coh.to_parquet(os.path.join(OUT, "cohort.parquet"), index=False)
    con.register("coh", c[["op_id", "subject_id", "icuin_time", "icuout_time"]])

    wv = con.sql(f"""SELECT coh.op_id, w.chart_time t, w.item_name, w.value FROM ward_vitals w JOIN coh USING (subject_id)
                     WHERE w.chart_time >= coh.icuin_time + {W_LO} AND w.chart_time <= coh.icuin_time + {W_HI}""").df()
    v = wv[wv.item_name.isin(WV)].copy()
    v["feature"] = v.item_name.map(WV)
    art = v[v.feature == "sbp_art"][["op_id", "t"]].drop_duplicates().assign(has_art=True)   # art_sbp preferred
    v = v.merge(art, on=["op_id", "t"], how="left")
    v = v[~((v.feature == "sbp") & v.has_art.fillna(False).astype(bool))]
    v.loc[v.feature == "sbp_art", "feature"] = "sbp"
    g = wv[wv.item_name.isin(["gcs_e", "gcs_m", "gcs_v", "vent"])].pivot_table(
        index=["op_id", "t"], columns="item_name", values="value", aggfunc="min").reset_index()
    for k in ("gcs_e", "gcs_m", "gcs_v", "vent"):
        if k not in g:
            g[k] = np.nan
    verbal = g.gcs_v.where(g.gcs_v.notna(), np.where(g.vent == 1, 1.0, np.nan))
    g["value"] = g.gcs_e + g.gcs_m + verbal
    g = g.dropna(subset=["value"])
    V = pd.concat([pd.DataFrame({"stay_id": v.op_id, "feature": v.feature, "value": v.value, "t": v.t}),
                   pd.DataFrame({"stay_id": g.op_id, "feature": "gcs", "value": g.value, "t": g.t})])
    V = pd.DataFrame({"stay_id": V.stay_id, "feature": V.feature, "value": V.value, "t_measured": mn(V.t),
                      "t_available": mn(V.t), "source_table": "ward_vitals"})
    names = ",".join(f"'{k}'" for k in LAB)
    lb = con.sql(f"""SELECT coh.op_id, l.chart_time t, l.item_name, l.value FROM labs l JOIN coh USING (subject_id)
                     WHERE l.item_name IN ({names}) AND l.chart_time >= coh.icuin_time + {W_LO}
                     AND l.chart_time <= coh.icuin_time + {W_HI}""").df()
    L = pd.DataFrame({"stay_id": lb.op_id, "feature": lb.item_name.map(LAB), "value": lb.value,
                      "t_measured": mn(lb.t), "t_available": mn(lb.t), "source_table": "labs"})
    phys = pd.concat([V, L], ignore_index=True)
    phys["value"] = pd.to_numeric(phys.value, errors="coerce")
    phys = phys.dropna(subset=["value", "t_measured"])
    lo = phys.feature.map(lambda k: LIMITS[k][0]); hi = phys.feature.map(lambda k: LIMITS[k][1])
    phys = phys[phys.value.between(lo, hi)]

    med = con.sql(f"""SELECT coh.op_id, m.chart_time t, m.atc_code, m.route, coh.icuin_time, coh.icuout_time
                      FROM medications m JOIN coh USING (subject_id)
                      WHERE m.chart_time >= coh.icuin_time - {7 * 24 * 60} AND m.chart_time <= coh.icuin_time + {7 * 24 * 60}
                      AND (m.atc_code LIKE 'J01%' OR m.atc_code IN ('C01CA03','C01CA24','C01CA04','C01CA07'))""").df()
    ab = med[med.atc_code.str.startswith("J01") & med.route.isin(["iv", "po"])]
    A = pd.DataFrame({"stay_id": ab.op_id, "feature": "antibiotic", "value": 1.0, "t_measured": mn(ab.t),
                      "t_available": mn(ab.t), "source_table": "antibiotic"})
    ev = pd.concat([phys, A], ignore_index=True); ev["date_only"] = False
    ev.to_parquet(os.path.join(OUT, "concepts.parquet"), index=False)

    va = med[med.atc_code.isin(VASO) & (med.route == "iv") & (med.t >= med.icuin_time) & (med.t <= med.icuout_time)]
    pd.DataFrame({"stay_id": va.op_id, "itemid": va.atc_code.map(lambda a: VASO[a][0]), "starttime": mn(va.t),
                  "endtime": mn(va.t + 60), "rate": va.atc_code.map(lambda a: VASO[a][1]), "rateuom": "mcg/kg/min",
                  "patientweight": 80.0}).to_parquet(os.path.join(OUT, "vaso.parquet"), index=False)
    ur = wv[wv.item_name == "uo"]
    pd.DataFrame({"stay_id": ur.op_id, "charttime": mn(ur.t), "urineoutput": pd.to_numeric(ur.value, errors="coerce")}
                 ).to_parquet(os.path.join(OUT, "urine.parquet"), index=False)
    ve = wv[(wv.item_name == "vent") & (pd.to_numeric(wv.value, errors="coerce") == 1)]
    pd.DataFrame({"stay_id": ve.op_id, "starttime": mn(ve.t - 120), "endtime": mn(ve.t + 120),
                  "ventilation_status": "InvasiveVent"}).to_parquet(os.path.join(OUT, "vent.parquet"), index=False)

    log = {"date": dt.datetime.now().isoformat(), "script_sha256": hashlib.sha256(open(__file__, "rb").read()).hexdigest(),
           "n_first_adult_icu_stays": int(len(coh)), "hospital_deaths": int(coh.hospital_expire_flag.sum()),
           "n_stays_with_abx": int(A.stay_id.nunique()),
           "stays_with_feature": {k: int(n) for k, n in ev.groupby("feature").stay_id.nunique().items()},
           "n_stays_vaso": int(va.op_id.nunique()), "n_stays_vent": int(ve.op_id.nunique()),
           "n_stays_urine": int(ur.op_id.nunique()), "runtime_s": round(time.time() - t_start)}
    os.makedirs(os.path.join(ROOT, "logs"), exist_ok=True)
    json.dump(log, open(os.path.join(ROOT, "logs", f"inspire_extract_{dt.datetime.now():%Y%m%d_%H%M%S}.json"), "w"),
              indent=1)
    print(json.dumps({k: v for k, v in log.items() if k != "script_sha256"}, indent=1))


if __name__ == "__main__":
    main()
