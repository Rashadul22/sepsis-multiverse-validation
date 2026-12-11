"""PH12 (post hoc, hypothesis in docs/posthoc_ph11_ph13.md, written before this run): stays and hospital deaths lost to
the 24-h ICU landmark. A first adult ICU stay is lost if it left the ICU or died within 24 h of ICU admission.
Cohort tables only (data/<set>/cohort.parquet, as Table 1); aggregates only, counts < 10 reported as "<10".
Output: results/analysis/posthoc_ph12_landmark_loss.csv; log in logs/.
Run: .venv\\Scripts\\python.exe -I code\\analysis\\posthoc_ph12_landmark_loss.py
"""
import datetime as dt, hashlib, json, os, sys, time
import db_dtypes  # noqa: F401
import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
SETS = [("dev", "MIMIC-IV development"), ("test", "MIMIC-IV locked test"), ("eicu", "eICU-CRD"), ("nwicu", "NWICU"),
        ("zigong", "Zigong"), ("sicdb", "SICdb"), ("inspire", "INSPIRE")]
t0 = time.time(); rows = []
for s, name in SETS:
    c = pd.read_parquet(os.path.join(ROOT, "data", s, "cohort.parquet"))
    for k in ("intime", "outtime", "deathtime"):
        c[k] = pd.to_datetime(c[k], errors="coerce")
    lm = c.intime + pd.Timedelta(hours=24)
    lost = (c.outtime < lm) | (c.deathtime.notna() & (c.deathtime < lm))
    dead = c.hospital_expire_flag.astype(int) == 1
    nl, dl, dt_ = int(lost.sum()), int((lost & dead).sum()), int(dead.sum())
    rows.append({"database": name, "n_stays": len(c), "n_lost": nl, "pct_stays_lost": 100 * nl / len(c),
                 "hospital_deaths": dt_, "deaths_in_lost": dl if dl >= 10 else "<10",
                 "pct_deaths_in_lost": 100 * dl / dt_ if dl >= 10 else float("nan"),
                 "mortality_lost_pct": 100 * dl / nl if dl >= 10 else float("nan"),
                 "mortality_kept_pct": 100 * (dt_ - dl) / (len(c) - nl)})
out = pd.DataFrame(rows)
out.to_csv(os.path.join(ROOT, "results", "analysis", "posthoc_ph12_landmark_loss.csv"), index=False)
json.dump({"date": dt.datetime.now().isoformat(), "label": "POST HOC PH12", "command": " ".join(sys.argv),
           "script_sha256": hashlib.sha256(open(__file__, "rb").read()).hexdigest(),
           "hypothesis": "docs/posthoc_ph11_ph13.md", "runtime_s": round(time.time() - t0)},
          open(os.path.join(ROOT, "logs", f"posthoc_ph12_{dt.datetime.now():%Y%m%d_%H%M%S}.json"), "w"), indent=1)
print(out.round(1).to_string(index=False))
