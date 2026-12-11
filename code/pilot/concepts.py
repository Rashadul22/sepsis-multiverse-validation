"""Build the pilot concept long table from data/pilot/*.parquet (MIMIC-IV).

Output columns: stay_id, feature, value, t_measured, t_available, source_table, date_only.
t_available = storetime where MIMIC-IV records it (chartevents, labevents, microbiology results); otherwise the
event time (documented in code/concepts/mapping_log.csv). Temperature F -> C; GCS total = eye + verbal + motor at the
same charttime. Physiological plausibility limits follow ricu-style ranges (values outside are dropped).
"""
import os
import db_dtypes  # noqa: F401
import numpy as np
import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
D = os.path.join(ROOT, "data", os.environ.get("SEPSIS_SET", "pilot"))
CHART = {220045: "hr", 220179: "sbp", 220050: "sbp", 220181: "map", 220052: "map", 220210: "rr", 224690: "rr",
         220277: "spo2", 223762: "temp", 223761: "temp_f", 220739: "gcs_eye", 223900: "gcs_verbal",
         223901: "gcs_motor", 223835: "fio2"}
LAB = {50813: "lactate", 50912: "creatinine", 50885: "bilirubin", 51265: "platelets", 51301: "wbc", 51006: "bun",
       50983: "sodium", 50971: "potassium", 50931: "glucose", 50882: "bicarbonate", 50821: "pao2", 51222: "hemoglobin"}
LIMITS = {"hr": (0, 300), "sbp": (0, 300), "map": (0, 250), "rr": (0, 80), "spo2": (0, 100), "temp": (25, 45),
          "fio2": (21, 100), "gcs": (3, 15), "lactate": (0, 30), "creatinine": (0, 30), "bilirubin": (0, 80),
          "platelets": (0, 2000), "wbc": (0, 500), "bun": (0, 300), "sodium": (90, 200), "potassium": (1, 12),
          "glucose": (10, 2000), "bicarbonate": (0, 60), "pao2": (10, 800), "hemoglobin": (1, 25)}


def build() -> pd.DataFrame:
    ch = pd.read_parquet(os.path.join(D, "chart.parquet"))
    ch["feature"] = ch.itemid.map(CHART)
    f = ch.feature == "temp_f"
    ch.loc[f, "valuenum"] = (ch.loc[f, "valuenum"] - 32) * 5 / 9
    ch.loc[f, "feature"] = "temp"
    gcs = ch[ch.feature.str.startswith("gcs")]
    gcs_tot = (gcs.pivot_table(index=["stay_id", "t_measured"], columns="feature", values="valuenum", aggfunc="last")
               .dropna(subset=["gcs_eye", "gcs_verbal", "gcs_motor"]))
    av = gcs.groupby(["stay_id", "t_measured"]).t_available.max()
    gcs_tot = gcs_tot.assign(value=gcs_tot.sum(axis=1), t_available=av).reset_index()
    gcs_tot = gcs_tot.assign(feature="gcs")[["stay_id", "feature", "value", "t_measured", "t_available"]]
    ch = ch[~ch.feature.str.startswith("gcs")].rename(columns={"valuenum": "value"})
    vit = pd.concat([ch[["stay_id", "feature", "value", "t_measured", "t_available"]], gcs_tot])
    vit["source_table"] = "chartevents"

    lb = pd.read_parquet(os.path.join(D, "lab.parquet")).rename(columns={"valuenum": "value"})
    lb["feature"] = lb.itemid.map(LAB); lb["source_table"] = "labevents"

    phys = pd.concat([vit, lb[["stay_id", "feature", "value", "t_measured", "t_available", "source_table"]]])
    lo = phys.feature.map(lambda k: LIMITS.get(k, (-np.inf, np.inf))[0])
    hi = phys.feature.map(lambda k: LIMITS.get(k, (-np.inf, np.inf))[1])
    phys = phys[phys.value.between(lo, hi)]

    ab = pd.read_parquet(os.path.join(D, "abx.parquet"))
    ab = pd.DataFrame({"stay_id": ab.stay_id, "feature": "antibiotic", "value": 1.0, "t_measured": ab.starttime,
                       "t_available": ab.starttime, "source_table": "antibiotic"})
    mi = pd.read_parquet(os.path.join(D, "micro.parquet")).drop_duplicates("micro_specimen_id")
    taken_t = mi.charttime.fillna(pd.to_datetime(mi.chartdate.astype(str)))
    taken = pd.DataFrame({"stay_id": mi.stay_id, "feature": "culture_taken", "value": 1.0, "t_measured": taken_t,
                          "t_available": taken_t, "source_table": "microbiologyevents",
                          "date_only": mi.charttime.isna()})
    res_t = mi.storetime.fillna(pd.to_datetime(mi.storedate.astype(str)))
    pos = pd.DataFrame({"stay_id": mi.stay_id, "feature": "culture_positive",
                        "value": mi.org_name.notna().astype(float), "t_measured": taken_t, "t_available": res_t,
                        "source_table": "microbiologyevents"})
    out = pd.concat([phys, ab, taken, pos], ignore_index=True)
    out["date_only"] = out["date_only"].fillna(False).astype(bool)
    for c in ("t_measured", "t_available"):
        out[c] = pd.to_datetime(out[c])
    return out


if __name__ == "__main__":
    x = build()
    print(x.groupby("feature").stay_id.nunique().to_string())
