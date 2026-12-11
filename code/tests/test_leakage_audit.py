"""H2 test on SYNTHETIC data (no patient data): the audit must catch 3/3 planted leaks and pass a clean table.
Run: .venv\\Scripts\\python.exe code\\tests\\test_leakage_audit.py
"""
import os, sys
import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from leakage_audit import audit  # noqa: E402

T0 = pd.Timestamp("2030-01-02 12:00")
t0 = pd.DataFrame({"stay_id": [1, 2], "t0": [T0, T0]})


def row(stay, feat, meas_h, avail_h, src="labevents", date_only=False):
    return {"stay_id": stay, "feature": feat, "t_measured": T0 + pd.Timedelta(hours=meas_h),
            "t_available": T0 + pd.Timedelta(hours=avail_h), "source_table": src, "date_only": date_only}


clean = pd.DataFrame([
    row(1, "lactate_max", -5, -4), row(1, "heart_rate_mean", -10, -10, "chartevents"),
    row(2, "creatinine_last", -20, -19), row(2, "sofa_baseline", -20, -19, "derived_sofa"),
])
leak_a = row(1, "icd_discharge_sepsis", -100, -100, "diagnoses_icd")      # discharge code (blacklist)
leak_b = row(2, "culture_positive", -6, 30, "microbiologyevents")          # result available after t0
leak_c = row(1, "sofa_24h_max", 6, 7, "derived_sofa")                      # label component after t0

res_clean = audit(clean, t0)
assert res_clean["PASS"], res_clean

caught = []
for name, leak in {"discharge_icd": leak_a, "culture_after_t0": leak_b, "sofa_after_t0": leak_c}.items():
    r = audit(pd.concat([clean, pd.DataFrame([leak])], ignore_index=True), t0)
    if not r["PASS"] and leak["feature"] in r["features_flagged"]:
        caught.append(name)
    else:
        print("MISSED", name, r)

# date-only row on the t0 day must be flagged by R6
r6 = audit(pd.concat([clean, pd.DataFrame([row(2, "culture_taken", -1, -1, "microbiologyevents", True)])]), t0)
assert r6["R6_date_only_rows_not_before_t0_date"] == 1, r6

# a stay without t0 must be flagged by R1
r1 = audit(pd.concat([clean, pd.DataFrame([row(3, "heart_rate_mean", -2, -2, "chartevents")])]), t0)
assert r1["R1_rows_without_t0"] == 1, r1

print(f"planted leaks caught: {len(caught)}/3 -> {caught}")
print("clean table PASS:", res_clean["PASS"])
assert len(caught) == 3
print("H2 synthetic test: PASS")
