"""POST HOC PH3 (literature review 2 Dec 2026): "labels move, verdicts do not". For every database and every
one-factor contrast, pairs of pipelines that differ only in that factor (same T2 and model) are compared:
cohort overlap (Jaccard, from S3) against the absolute change in recalibrated metrics and the share of pairs whose
three-valued verdict differs. Yardstick: the same pipeline compared between databases. Existing results only;
nothing is re-scored. Output: results/analysis/posthoc_labels_verdicts.csv; log in logs/.
Run: .venv\\Scripts\\python.exe code\\analysis\\posthoc_labels_verdicts.py
"""
import datetime as dt, hashlib, itertools, json, os
import numpy as np
import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
OUT = os.path.join(ROOT, "results", "analysis")
SETS = [s for s in ["test", "eicu", "nwicu", "zigong", "sicdb", "inspire"] if os.path.exists(os.path.join(ROOT, "results", s, "SCORED.lock"))]
FACT = ["f1", "f2", "f3", "f4", "f5", "landmark", "endpoint"]
MET = ["ici", "oe", "dnb", "auroc", "slope"]


def load():
    m = pd.concat([pd.read_csv(os.path.join(ROOT, "results", s, "eval_metrics.csv")) for s in SETS], ignore_index=True)
    m = m[m.model.isin(["lr", "lgbm"])].copy()
    m[FACT] = m.pipeline.str.split("-", expand=True)
    m["log_oe"] = np.log(m.oe)
    return m


def main():
    m = load(); s3 = pd.read_csv(os.path.join(OUT, "s3_cohorts.csv")); rows = []
    for s in SETS:
        d = m[m.set == s]
        for f in FACT:
            other = [g for g in FACT if g != f] + ["t2", "model"]
            lv = sorted(d[f].unique())
            if len(lv) < 2:
                continue
            a = d[d[f] == lv[0]].set_index(other); b = d[d[f] == lv[1]].set_index(other)
            j = a.join(b, lsuffix="_a", rsuffix="_b", how="inner")
            if j.empty:
                continue
            r = {"set": s, "contrast": f, "n_pairs": len(j),
                 "verdict_changed_share": float((j.verdict3_a != j.verdict3_b).mean())}
            for k in ["ici", "log_oe", "dnb", "auroc", "slope"]:
                r[f"abs_diff_{k}_median"] = float((j[k + "_a"] - j[k + "_b"]).abs().median())
            jac = s3[(s3.set == s) & (s3.contrast == f)]
            r["jaccard_mean"] = float(jac.jaccard_mean.iloc[0]) if len(jac) else np.nan
            rows.append(r)
    # yardstick: same pipeline x T2 x model in two different databases
    common = m[m.f1 == "abx_only"]
    for s1, s2 in itertools.combinations(SETS, 2):
        a = common[common.set == s1].set_index(["pipeline", "t2", "model"])
        b = common[common.set == s2].set_index(["pipeline", "t2", "model"])
        j = a.join(b, lsuffix="_a", rsuffix="_b", how="inner")
        r = {"set": f"{s1}|{s2}", "contrast": "database", "n_pairs": len(j),
             "verdict_changed_share": float((j.verdict3_a != j.verdict3_b).mean()), "jaccard_mean": 0.0}
        for k in ["ici", "log_oe", "dnb", "auroc", "slope"]:
            r[f"abs_diff_{k}_median"] = float((j[k + "_a"] - j[k + "_b"]).abs().median())
        rows.append(r)
    out = pd.DataFrame(rows); f = os.path.join(OUT, "posthoc_labels_verdicts.csv"); out.to_csv(f, index=False)
    json.dump({"date": dt.datetime.now().isoformat(), "label": "POST HOC PH3", "sets": SETS,
               "script_sha256": hashlib.sha256(open(__file__, "rb").read()).hexdigest()},
              open(os.path.join(ROOT, "logs", f"posthoc_labels_verdicts_{dt.datetime.now():%Y%m%d_%H%M%S}.json"), "w"),
              indent=1)
    print(out.round(3).to_string(index=False))


if __name__ == "__main__":
    main()
