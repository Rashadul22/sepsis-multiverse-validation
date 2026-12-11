"""NWICU v0.1.0 (Northwestern Medicine, Chicago, 2020-2022) -> the project's common format (external set "nwicu").
Amendment A2 (docs/protocol_deviations.md). Writes data/nwicu/: cohort.parquet, concepts.parquet, urine.parquet,
vaso.parquet, vent.parquet. Row-level data stays local; console prints counts only.
Then: set SEPSIS_SET=nwicu; .venv\\Scripts\\python.exe code\\pilot\\pipeline_cohorts.py

Harmonisation rules (fixed from schema aggregates in results/nwicu/inspect_*.csv BEFORE any NWICU outcome is scored):
N1 MIMIC-IV structure; real (shifted) datetimes. ICU stay = icustays row; first ICU stay per patient (by intime),
   first_careunit an ICU (ICU, MICU, NSICU, CICU, SICU, CTICU, CCU, ICU OVERFLOW; not IMCU, inpatient wards,
   boarders, PICU, NICU); age = anchor_age + year(intime) - anchor_year >= 18.
N2 Hospital death: admissions.hospital_expire_flag is incomplete (105 flags vs 3,453 discharges to 'EXPIRED' /
   'EXPIRED - HOSPICE'); hospital death = discharge_location starting with 'EXPIRED'. admissions.deathtime holds
   post-discharge death dates for many admissions, so death time = deathtime if within [admittime, dischtime + 24 h],
   else dischtime.
N3 Vitals (chartevents): HR 320045, SpO2 320277, RR 320210, SBP 320179 (non-invasive) and 320050 (arterial),
   temperature 323761 (F -> C). MAP is not charted: MAP = (SBP + 2 DBP)/3 from the same item pair and charttime
   (320179/320180 non-invasive; 320050/320051 arterial). t_available = max(storetime, charttime).
N4 Not recorded in NWICU v0.1.0: GCS, FiO2, PaO2, urine output, ventilation -> respiratory, CNS and urine-based
   renal SOFA components are missing (SOFA from coagulation, liver, renal-creatinine, cardiovascular = 4 of 6,
   meeting protocol s2 '>= 4 SOFA components'); the corresponding predictors are missing for all patients.
N5 Labs (labevents, blood): glucose 100001, creatinine 100002, BUN 100004, haemoglobin 100007, sodium 100010,
   potassium 100011, bicarbonate = Total CO2 100013, platelets 100014, WBC 100016, total bilirubin 100020,
   lactate 100031; units as MIMIC-IV; placeholder 9999999 removed by the plausibility limits.
   t_available = max(storetime, charttime).
N6 Antibiotics: emar administrations (event_txt Confirmed or Applied; 'Not Given' excluded), systemic antibacterial
   name list as eICU/Zigong; ophthalmic/topical/rectal/inhaled products excluded; charttime = start time.
N7 No microbiology table: F1 = abx_culture NOT COMPUTABLE.
N8 Vasopressors: emar administrations of norepinephrine, epinephrine, dopamine, dobutamine IV infusion bags
   (IV SOLN/SOLP; syringes, injections and lidocaine-epinephrine excluded); no rates recorded -> the pre-fixed low
   dose used for Zigong/eICU-ml/hr (SOFA cardiovascular 3; dobutamine 2).
N9 Surgical subgroup = first_careunit SICU, CTICU or NSICU.
Run: .venv\\Scripts\\python.exe code\\external\\nwicu_extract.py
"""
import datetime as dt, hashlib, json, os, re, time
import numpy as np
import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
B = os.path.join(ROOT, "data", "raw", "nwicu", "files", "northwestern-icu-nwicu-database-0.1.0", "data")
OUT = os.path.join(ROOT, "data", "nwicu"); os.makedirs(OUT, exist_ok=True)
P = lambda t: os.path.join(B, t + ".csv.gz")
H = pd.Timedelta(hours=1)
ICU = ["ICU", "MICU", "NSICU", "CICU", "SICU", "CTICU", "CCU", "ICU OVERFLOW"]
CHART = {320045: "hr", 320277: "spo2", 320210: "rr", 320179: "sbp", 320050: "sbp", 323761: "temp_f",
         320180: "dbp_ni", 320051: "dbp_art"}
LAB = {100001: "glucose", 100002: "creatinine", 100004: "bun", 100007: "hemoglobin", 100010: "sodium",
       100011: "potassium", 100013: "bicarbonate", 100014: "platelets", 100016: "wbc", 100020: "bilirubin",
       100031: "lactate"}
LIMITS = {"hr": (0, 300), "sbp": (0, 300), "map": (0, 250), "rr": (0, 80), "spo2": (0, 100), "temp": (25, 45),
          "lactate": (0, 30), "creatinine": (0, 30), "bilirubin": (0, 80), "platelets": (0, 2000), "wbc": (0, 500),
          "bun": (0, 300), "sodium": (90, 200), "potassium": (1, 12), "glucose": (10, 2000), "bicarbonate": (0, 60),
          "hemoglobin": (1, 25)}
ABX = re.compile(r"cillin|cef|ceph|penem|mycin|micin|floxacin|cycline|vancomycin|teicoplanin|linezolid|"
                 r"metronidazole|sulfamethoxazole|trimethoprim|colistin|polymyxin|fosfomycin|aztreonam|clindamycin|"
                 r"tazobactam|sulbactam|clavulan|nitrofurantoin|rifampin|chloramphenicol|daptomycin|tigecycline", re.I)
ABX_EXCL = re.compile(r"ophth|oint|cream|gel\b|drop|lotion|otic|vaginal|suppos|topical|inhal|neb|mycophenol|nystatin|"
                      r"amphotericin|rapamycin|mitomycin|bleomycin|actinomycin|daunorubicin|streptozocin|swab|wash|"
                      r"irrig|rect|patch|eye|ear\b|soln for ophth", re.I)
VASO = {"norepinephrine": (221906, 0.05), "epinephrine": (221289, 0.05), "dopamine": (221662, 6.0),
        "dobutamine": (221653, 5.0)}
W_LO, W_HI = -48 * H, 72 * H


def main():
    t_start = time.time()
    i = pd.read_csv(P("nw_icu/icustays"), parse_dates=["intime", "outtime"])
    p = pd.read_csv(P("nw_hosp/patients"))
    a = pd.read_csv(P("nw_hosp/admissions"), parse_dates=["admittime", "dischtime", "deathtime"])
    i = i[i.first_careunit.isin(ICU)].sort_values("intime").drop_duplicates("subject_id")
    c = i.merge(p, on="subject_id").merge(a, on=["subject_id", "hadm_id"])
    c["age"] = c.anchor_age + c.intime.dt.year - c.anchor_year
    c = c[c.age >= 18]
    dead = c.discharge_location.astype(str).str.startswith("EXPIRED")
    inwin = c.deathtime.notna() & (c.deathtime >= c.admittime) & (c.deathtime <= c.dischtime + 24 * H)
    coh = pd.DataFrame({"subject_id": c.subject_id, "hadm_id": c.hadm_id, "stay_id": c.stay_id, "intime": c.intime,
                        "outtime": c.outtime, "dischtime": c.dischtime,
                        "deathtime": np.where(dead, np.where(inwin, c.deathtime, c.dischtime), pd.NaT),
                        "hospital_expire_flag": dead.astype(int), "age": c.age, "gender": c.gender,
                        "first_careunit": c.first_careunit,
                        "surgical": c.first_careunit.isin(["SICU", "CTICU", "NSICU"])})
    coh["deathtime"] = pd.to_datetime(coh.deathtime)
    coh.to_parquet(os.path.join(OUT, "cohort.parquet"), index=False)
    win = coh.set_index("stay_id").intime; hw = coh.set_index("hadm_id")[["stay_id", "intime"]]

    def inwindow(df, key):
        if key == "stay_id":
            t0 = df.stay_id.map(win)
        else:
            df = df.merge(hw, left_on="hadm_id", right_index=True); t0 = df.intime
        return df[(df.charttime >= t0 + W_LO) & (df.charttime <= t0 + W_HI)]

    ch = pd.read_csv(P("nw_icu/chartevents"), usecols=["stay_id", "charttime", "storetime", "itemid", "valuenum"],
                     parse_dates=["charttime", "storetime"])
    ch = inwindow(ch[ch.itemid.isin(CHART) & ch.stay_id.isin(coh.stay_id)], "stay_id")
    ch["feature"] = ch.itemid.map(CHART); ch["ta"] = ch[["charttime", "storetime"]].max(axis=1)
    f = ch.feature == "temp_f"; ch.loc[f, "valuenum"] = (ch.loc[f, "valuenum"] - 32) * 5 / 9; ch.loc[f, "feature"] = "temp"
    mp = []
    for s_id, d_id in [(320179, 320180), (320050, 320051)]:
        s = ch[ch.itemid == s_id][["stay_id", "charttime", "ta", "valuenum"]]
        d = ch[ch.itemid == d_id][["stay_id", "charttime", "valuenum"]].drop_duplicates(["stay_id", "charttime"])
        m = s.merge(d, on=["stay_id", "charttime"], suffixes=("", "_d"))
        mp.append(pd.DataFrame({"stay_id": m.stay_id, "feature": "map", "value": (m.valuenum + 2 * m.valuenum_d) / 3,
                                "t_measured": m.charttime, "t_available": m.ta}))
    ch = ch[~ch.feature.str.startswith("dbp")]
    V = pd.concat([pd.DataFrame({"stay_id": ch.stay_id, "feature": ch.feature, "value": ch.valuenum,
                                 "t_measured": ch.charttime, "t_available": ch.ta})] + mp)
    V["source_table"] = "chartevents"
    Ls = []
    for lb in pd.read_csv(P("nw_hosp/labevents"), usecols=["hadm_id", "itemid", "charttime", "storetime", "valuenum"],
                          parse_dates=["charttime", "storetime"], chunksize=3_000_000):
        lb = lb[lb.itemid.isin(LAB) & lb.hadm_id.isin(hw.index)]
        if len(lb):
            Ls.append(inwindow(lb, "hadm_id"))
    lb = pd.concat(Ls)
    L = pd.DataFrame({"stay_id": lb.stay_id, "feature": lb.itemid.map(LAB), "value": lb.valuenum,
                      "t_measured": lb.charttime, "t_available": lb[["charttime", "storetime"]].max(axis=1),
                      "source_table": "labevents"})
    phys = pd.concat([V, L], ignore_index=True).dropna(subset=["value", "t_measured"])
    lo = phys.feature.map(lambda k: LIMITS[k][0]); hi = phys.feature.map(lambda k: LIMITS[k][1])
    phys = phys[phys.value.between(lo, hi)]

    Es = []
    for em in pd.read_csv(P("nw_hosp/emar"), usecols=["hadm_id", "charttime", "medication", "event_txt"],
                          parse_dates=["charttime"], chunksize=3_000_000):
        em = em[em.hadm_id.isin(hw.index) & em.event_txt.isin(["Confirmed", "Applied"])]
        Es.append(em.merge(hw, left_on="hadm_id", right_index=True))
    em = pd.concat(Es); med = em.medication.astype(str)
    ab = em[med.str.contains(ABX) & ~med.str.contains(ABX_EXCL)]
    ab = ab[(ab.charttime >= ab.intime - 7 * 24 * H) & (ab.charttime <= ab.intime + 7 * 24 * H)]
    A = pd.DataFrame({"stay_id": ab.stay_id, "feature": "antibiotic", "value": 1.0, "t_measured": ab.charttime,
                      "t_available": ab.charttime, "source_table": "antibiotic"})
    ev = pd.concat([phys, A], ignore_index=True); ev["date_only"] = False
    ev.to_parquet(os.path.join(OUT, "concepts.parquet"), index=False)
    va = []
    lowm = med.str.lower()
    infusion = lowm.str.contains(r"iv soln|iv solp") & ~lowm.str.contains(r"lidocaine|syrg|inj")
    for k, (iid, dose) in VASO.items():
        pat = r"(?<!nor)epinephrine" if k == "epinephrine" else k
        d = em[infusion & lowm.str.contains(pat)]
        d = d[(d.charttime >= d.intime + W_LO) & (d.charttime <= d.intime + W_HI)]
        va.append(pd.DataFrame({"stay_id": d.stay_id, "itemid": iid, "starttime": d.charttime, "endtime": pd.NaT,
                                "rate": dose, "rateuom": "mcg/kg/min", "patientweight": 80.0}))
    pd.concat(va).to_parquet(os.path.join(OUT, "vaso.parquet"), index=False)
    pd.DataFrame({"stay_id": pd.Series(dtype="int64"), "charttime": pd.Series(dtype="datetime64[ns]"),
                  "urineoutput": pd.Series(dtype=float)}).to_parquet(os.path.join(OUT, "urine.parquet"), index=False)
    pd.DataFrame({"stay_id": pd.Series(dtype="int64"), "starttime": pd.Series(dtype="datetime64[ns]"),
                  "endtime": pd.Series(dtype="datetime64[ns]"), "ventilation_status": pd.Series(dtype=str)}).to_parquet(
        os.path.join(OUT, "vent.parquet"), index=False)
    log = {"date": dt.datetime.now().isoformat(), "script_sha256": hashlib.sha256(open(__file__, "rb").read()).hexdigest(),
           "n_first_adult_icu_stays": int(len(coh)), "hospital_deaths": int(coh.hospital_expire_flag.sum()),
           "deathtime_from_dischtime": int((dead & ~inwin).sum()), "n_stays_with_abx": int(A.stay_id.nunique()),
           "stays_with_feature": {k: int(v) for k, v in ev.groupby("feature").stay_id.nunique().items()},
           "n_vaso_rows": int(sum(len(x) for x in va)), "runtime_s": round(time.time() - t_start)}
    json.dump(log, open(os.path.join(ROOT, "logs", f"nwicu_extract_{dt.datetime.now():%Y%m%d_%H%M%S}.json"), "w"), indent=1)
    print(json.dumps({k: v for k, v in log.items() if k != "script_sha256"}, indent=1))


if __name__ == "__main__":
    main()
