"""P1 (protocol sections 1 and 8): Shapley R2 decomposition of between-setting variation in recalibrated external
performance into pipeline factors, database, model class and database x pipeline. Aggregates only.

Input: results/<set>/eval_metrics.csv and eval_bootstrap.npz for every scored evaluation set (MIMIC-IV locked test,
eICU, Zigong; SICdb/others are added automatically when scored). Units of analysis: one estimate per
pipeline x T2 x model (LR, LightGBM) x database. SOFA is the comparator and not part of P1.

Analysis details fixed here (documented as D3 in docs/protocol_deviations.md):
- Primary set = common support: F1 = abx_only (abx_culture is not computable in eICU and Zigong), so the design is a
  balanced full factorial (2^6 pipeline levels x 2 T2 x 2 models x databases). Sensitivity: all rows incl. F1 in
  MIMIC-IV only.
- Factors are effect-coded (+-1, centred); interactions database x each pipeline factor are products of centred
  columns. In the balanced design the groups are orthogonal, so Shapley R2 equals the ANOVA partition.
- Metrics: calibration slope, log O:E, ICI, dNB (primary); AUROC and the unrecalibrated metrics (S2).
- Intervals: the same decomposition in each of the B = 1,000 joint bootstrap replicates (replicate b of each
  database combined; databases are independent), percentile 95% intervals.
- "Material" (protocol section 1): Shapley R2 lower 95% bound >= 0.10 for at least two of the four primary metrics.
Outputs: results/analysis/p1_shapley.csv, p1_material.csv; log in logs/.
Run: .venv\\Scripts\\python.exe code\\analysis\\p1_shapley.py
"""
import datetime as dt, hashlib, itertools, json, math, os, sys, time
import numpy as np
import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
OUT = os.path.join(ROOT, "results", "analysis"); os.makedirs(OUT, exist_ok=True)
SETS = ["test", "eicu", "nwicu", "zigong", "sicdb", "inspire", "hirid", "mimicbr"]
FACT = ["f1", "f2", "f3", "f4", "f5", "landmark", "endpoint"]
MET = ["slope", "oe", "ici", "dnb", "auroc"]; PRIMARY = ["slope", "oe", "ici", "dnb"]
sha = lambda p: hashlib.sha256(open(p, "rb").read()).hexdigest()


def load():
    rows, boots, used = [], [], []
    for s in SETS:
        f = os.path.join(ROOT, "results", s, "eval_metrics.csv")
        if not os.path.exists(os.path.join(ROOT, "results", s, "SCORED.lock")):
            continue
        m = pd.read_csv(f); m = m[m.model.isin(["lr", "lgbm"])].copy(); m["db"] = s
        z = np.load(os.path.join(ROOT, "results", s, "eval_bootstrap.npz"))
        idx = {n: i for i, n in enumerate(z["names"])}; bt = z["boot"]
        for kind, suf in [("recal", ""), ("raw", "|raw")]:
            mm = m.copy(); mm["kind"] = kind
            keys = mm.pipeline + "-" + mm.t2 + "-" + mm.model + suf
            boots.append(bt[[idx[k] for k in keys]])              # rows x B x 5
            if kind == "raw":
                for k in MET[:4]:
                    mm[k] = mm["raw_" + k]
            rows.append(mm)
        used.append({"set": s, "metrics_sha256": sha(f)})
    d = pd.concat(rows, ignore_index=True)
    d[FACT] = d.pipeline.str.split("-", expand=True)
    return d, np.concatenate(boots), used


def design(d, groups):
    """Effect-coded centred columns per group."""
    cols = {}
    for f in FACT + ["t2", "model"]:
        lv = sorted(d[f].unique())
        if len(lv) > 1:
            x = (d[f] == lv[0]).astype(float).values * 2 - 1; cols[f] = [x - x.mean()]
    dbs = sorted(d.db.unique())
    cols["db"] = [((d.db == v).astype(float).values - (d.db == v).mean()) for v in dbs[1:]]
    pipe = [c for f in FACT + ["t2"] if f in cols for c in cols[f]]
    cols["db_x_pipe"] = [a * b for a in cols["db"] for b in pipe]
    out = {}
    for g, members in groups.items():
        out[g] = np.column_stack([c for m in members for c in cols.get(m, [])]) if any(m in cols for m in members) else None
    return {g: v for g, v in out.items() if v is not None}


def shapley(X, Y):
    """X: dict group -> n x p; Y: n x R. Returns dict group -> R array of Shapley R2, and full R2."""
    G = list(X); k = len(G); n = Y.shape[0]
    Yc = Y - Y.mean(0); tss = (Yc ** 2).sum(0)
    r2 = {}
    for r in range(k + 1):
        for S in itertools.combinations(range(k), r):
            if not S:
                r2[S] = np.zeros(Y.shape[1]); continue
            Q, _ = np.linalg.qr(np.column_stack([np.ones(n)] + [X[G[i]] for i in S]))
            fit = Q @ (Q.T @ Yc); r2[S] = 1 - ((Yc - fit) ** 2).sum(0) / tss
    phi = {}
    for i in range(k):
        v = np.zeros(Y.shape[1])
        for S, val in r2.items():
            if i in S:
                Sm = tuple(j for j in S if j != i); w = math.factorial(len(Sm)) * math.factorial(k - len(Sm) - 1) / math.factorial(k)
                v += w * (val - r2[Sm])
        phi[G[i]] = v
    return phi, r2[tuple(range(k))]


def main():
    t0 = time.time(); d, bt, used = load()
    res = []
    # scope "common_support_no_zigong" is POST HOC (27 Nov 2026): Zigong replicates with zero deaths in small pipelines
    # give non-finite O:E/ICI/AUROC, so fewer than B replicates are usable when Zigong is included (B_used column).
    # scope "common_support_no_sicdb" (amendment A3, 29 Nov 2026): the four-database version computed before SICdb
    # was scored, kept as a sensitivity analysis; SICdb is a registered set, so "common_support" stays primary.
    for scope in ["common_support", "all_rows", "common_support_no_zigong", "common_support_no_sicdb",
                  "common_support_no_inspire"]:
        for kind in ["recal", "raw"]:
            sel = (d.kind == kind) & ((d.f1 == "abx_only") if scope.startswith("common_support") else True)
            if scope.endswith("no_zigong"):
                sel &= d.db != "zigong"
            if scope.endswith("no_sicdb"):               # the original four-database version (A3)
                sel &= ~d.db.isin(["sicdb", "inspire"])
            if scope.endswith("no_inspire"):             # amendment A4: the five-database version seen before INSPIRE
                sel &= d.db != "inspire"
            dd, bb = d[sel].reset_index(drop=True), bt[sel.values]
            for mi, met in enumerate(MET):
                if kind == "raw" and met == "auroc":
                    continue                                   # AUROC is unchanged by recalibration
                y = dd[met].values.astype(float); Yb = bb[:, :, mi].astype(float)
                if met == "oe":
                    y, Yb = np.log(y), np.log(Yb)
                ok = np.isfinite(Yb).all(0); Yb = Yb[:, ok]
                Y = np.column_stack([y, Yb])
                for an, groups in [("joint", {"pipeline": FACT + ["t2"], "database": ["db"], "model": ["model"],
                                              "db_x_pipeline": ["db_x_pipe"]}),
                                   ("per_factor", {**{f: [f] for f in FACT + ["t2"]}, "database": ["db"],
                                                   "model": ["model"], "db_x_pipeline": ["db_x_pipe"]})]:
                    X = design(dd, groups); phi, full = shapley(X, Y)
                    for g, v in {**phi, "residual": 1 - full}.items():
                        res.append({"scope": scope, "kind": kind, "metric": met, "analysis": an, "group": g,
                                    "share": v[0], "lo95": np.percentile(v[1:], 2.5), "hi95": np.percentile(v[1:], 97.5),
                                    "n_estimates": len(dd), "n_databases": dd.db.nunique(), "B_used": int(ok.sum())})
    r = pd.DataFrame(res); r.to_csv(os.path.join(OUT, "p1_shapley.csv"), index=False)
    p = r[(r.kind == "recal") & r.metric.isin(PRIMARY) & (r.group != "residual")]
    mat = (p.assign(m=p.lo95 >= 0.10).groupby(["scope", "analysis", "group"]).m.sum().rename("n_primary_metrics_lo95_ge_0.10")
           .reset_index())
    mat["material"] = mat["n_primary_metrics_lo95_ge_0.10"] >= 2
    mat.to_csv(os.path.join(OUT, "p1_material.csv"), index=False)
    log = {"date": dt.datetime.now().isoformat(), "command": " ".join(sys.argv), "script_sha256": sha(__file__),
           "inputs": used, "n_rows": int(len(d)), "runtime_s": round(time.time() - t0),
           "output_sha256": sha(os.path.join(OUT, "p1_shapley.csv"))}
    json.dump(log, open(os.path.join(ROOT, "logs", f"p1_shapley_{dt.datetime.now():%Y%m%d_%H%M%S}.json"), "w"), indent=1)
    pd.set_option("display.width", 200)
    q = r[(r.scope == "common_support") & (r.kind == "recal") & (r.analysis == "joint")]
    print(q.pivot_table(index="group", columns="metric", values="share").round(3).to_string())
    print(mat[(mat.scope == "common_support")].to_string(index=False))
    print("sets:", [u["set"] for u in used], "runtime", log["runtime_s"], "s")


if __name__ == "__main__":
    main()

