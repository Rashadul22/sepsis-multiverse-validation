"""Generate docs/manuscript/numbers.tex (LaTeX macros) and the results tables (table1.tex, table2.tex) from results
files only, so the manuscript never contains a hand-typed number. Re-run after every new result; the PDF updates.
Run: .venv\\Scripts\\python.exe code\\manuscript\\make_numbers.py
"""
import os
import db_dtypes  # noqa: F401
import numpy as np
import glob
import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
R = lambda *p: os.path.join(ROOT, "results", *p)
OUT = os.path.join(ROOT, "docs", "manuscript"); os.makedirs(OUT, exist_ok=True)
DB = [("test", "Mimic", "MIMIC-IV (locked test)"), ("eicu", "Eicu", "eICU-CRD"), ("nwicu", "Nwicu", "NWICU"),
      ("zigong", "Zigong", "Zigong"), ("sicdb", "Sicdb", "SICdb"), ("inspire", "Inspire", "INSPIRE")]
DB = [d for d in DB if os.path.exists(R(d[0], "SCORED.lock"))]
M = {}
f2, f3 = lambda v: f"{v:.2f}", lambda v: f"{v:.3f}"
fi = lambda v: f"{int(round(v)):,}"
ci = lambda p, lo, hi, f=f2: f"{f(p)} ({f(lo)}--{f(hi)})"
MOD = {"lgbm": "Gbm", "lr": "Lr", "sofa": "Sofa", "gru": "Gru", "lgbm_ts": "Gbmts"}

M["nDb"] = str(len(DB)); M["nPipelines"] = "256"; M["nPipelinesComputableExt"] = "64"
for s, k, _ in DB:
    c = pd.read_parquet(os.path.join(ROOT, "data", s, "cohort.parquet"), columns=["hospital_expire_flag"])
    M[f"nStays{k}"] = fi(len(c)); M[f"nDeaths{k}"] = fi(c.hospital_expire_flag.sum())
    pc = pd.read_csv(R(s, "pipeline_cohorts.csv")); pc = pc[pc.n > 0]
    M[f"nPipes{k}"] = str(len(pc)); M[f"nMin{k}"] = fi(pc.n.min()); M[f"nMax{k}"] = fi(pc.n.max())
    M[f"deathsMin{k}"] = fi(pc.deaths.min()) if pc.deaths.min() >= 10 else "$<$10"  # small-cell rule (11 Dec)
    M[f"deathsMax{k}"] = fi(pc.deaths.max())
    m = pd.read_csv(R(s, "eval_metrics.csv"))
    for mod, g in m.groupby("model"):
        for met in ["auroc", "slope", "ici"]:
            M[f"{met}{MOD[mod]}{k}"] = (f2 if met == "slope" else f3)(g[met].median())  # slope 2 decimals (glossary)
        v = g.verdict3.value_counts(); M[f"verdA{MOD[mod]}{k}"] = str(v.get("A", 0))
        M[f"verdU{MOD[mod]}{k}"] = str(v.get("U", 0)); M[f"verdI{MOD[mod]}{k}"] = str(v.get("I", 0))
    if os.path.exists(R(s, "eval_ts_metrics.csv")):
        t = pd.read_csv(R(s, "eval_ts_metrics.csv"))
        for mod, g in t.groupby("model"):
            M[f"auroc{MOD[mod]}{k}"] = f3(g.auroc.median())

p = pd.read_csv(R("analysis", "p1_shapley.csv"))
GR = {"database": "Db", "pipeline": "Pipe", "db_x_pipeline": "DbPipe", "model": "Model", "residual": "Resid"}
MET = {"slope": "Slope", "oe": "Oe", "ici": "Ici", "dnb": "Dnb", "auroc": "Auroc"}
for scope, sk in [("common_support", ""), ("common_support_no_zigong", "NoZ"), ("all_rows", "All"),
                  ("common_support_no_sicdb", "NoS"), ("common_support_no_inspire", "NoI")]:
    q = p[(p.scope == scope) & (p.kind == "recal") & (p.analysis == "joint")]
    for r in q.itertuples():
        M[f"sh{GR[r.group]}{MET[r.metric]}{sk}"] = ci(r.share, r.lo95, r.hi95)
    M[f"bUsed{sk}"] = str(int(q.B_used.min()))
# unrecalibrated (frozen model as transported; secondary S2), common support (added 28 Nov 2026)
for r in p[(p.scope == "common_support") & (p.kind == "raw") & (p.analysis == "joint")].itertuples():
    M[f"sh{GR[r.group]}{MET[r.metric]}Raw"] = ci(r.share, r.lo95, r.hi95)
mat = pd.read_csv(R("analysis", "p1_material.csv"))
M["materialGroups"] = ", ".join(sorted(set(mat[(mat.scope == "common_support") & mat.material].group))) or "none"
M["nEstimates"] = fi(p[(p.scope == "common_support")].n_estimates.iloc[0])

# POST HOC (2 Dec 2026; docs/posthoc_mismatch_hypothesis.md, literature review): PH1 mismatched definitions (dev CV),
# PH2 leave-one-database-out Shapley, PH3 labels vs verdicts. Every macro is labelled post hoc in the text.
lo = pd.read_csv(R("analysis", "posthoc_lodo_shapley.csv"))
lo = lo[(lo.kind == "recal") & lo.metric.isin(["slope", "oe", "ici", "dnb"])]
lm = lo.assign(m=lo.lo95 >= 0.10).groupby(["left_out", "group"]).m.sum().unstack()
M["lodoN"] = str(len(lm)); M["lodoDbMaterial"] = str(int((lm["database"] >= 2).sum()))
M["lodoPipeMaterial"] = str(int((lm["pipeline"] >= 2).sum()))
# PH4 (post hoc, 11 Dec 2026; docs/posthoc_ph4_nb_thresholds.md): net benefit at thresholds 0.10 and 0.15
if os.path.exists(R("analysis", "posthoc_nb_thresholds.csv")):
    nt = pd.read_csv(R("analysis", "posthoc_nb_thresholds.csv")); nm = pd.read_csv(R("analysis", "posthoc_nb_material.csv"))
    for t, tk in [(0.10, "Tten"), (0.15, "Tfifteen")]:
        for g, gk in [("database", "Db"), ("pipeline", "Pipe")]:
            r = nt[(nt.threshold.round(2) == t) & (nt.group == g)].iloc[0]
            M[f"sh{gk}Dnb{tk}"] = ci(r.share, r.lo95, r.hi95)
    oth = nm[nm.threshold.round(2) < 0.2]
    M["phFourOnlyDb"] = "yes" if set(oth[oth.material].group) == {"database"} else "NO"
# PH5-PH10 (post hoc, 11 Dec 2026; docs/posthoc_ph5_ph10_npj_review.md)
if os.path.exists(R("analysis", "posthoc_ph5_summary.csv")):
    p5 = pd.read_csv(R("analysis", "posthoc_ph5_summary.csv")).set_index(["metric", "group"])
    for met, mk in [("ici", "Ici"), ("dnb", "Dnb"), ("oe", "Oe"), ("slope", "Slope")]:
        for g, gk in [("database", "Db"), ("pipeline", "Pipe")]:
            r = p5.loc[(met, g)]; M[f"phFive{gk}{mk}"] = ci(r["median"], r.p025, r.p975)
        M[f"phFiveDbGtPipe{mk}"] = f"{100 * p5.loc[(met, 'database')].share_splits_db_gt_pipeline:.0f}"
        M[f"phFiveN{mk}"] = str(int(p5.loc[(met, "database")].n_splits))
if os.path.exists(R("analysis", "posthoc_ph6_shapley.csv")):
    import glob as _g, json as _j
    lg = _j.load(open(sorted(_g.glob(os.path.join(ROOT, "logs", "posthoc_ph6_zigong_*.json")))[-1]))
    M["phSixDeathsOrig"] = fi(lg["ref_deaths_orig"]); M["phSixDeathsAlt"] = fi(lg["ref_deaths_alt"])
    M["phSixRefN"] = fi(lg["ref_cohort_n"])
    m6 = pd.read_csv(R("analysis", "posthoc_ph6_zigong_metrics.csv"))
    M["phSixAucOrig"] = f3(m6.auroc_orig.median()); M["phSixAucAlt"] = f3(m6.auroc_alt.median())
    s6 = pd.read_csv(R("analysis", "posthoc_ph6_shapley.csv")).set_index(["metric", "group"])
    for met, mk in [("ici", "Ici"), ("dnb", "Dnb")]:
        for g, gk in [("database", "Db"), ("pipeline", "Pipe")]:
            r = s6.loc[(met, g)]; M[f"phSix{gk}{mk}"] = ci(r.share, r.lo95, r.hi95)
    m6m = pd.read_csv(R("analysis", "posthoc_ph6_material.csv"))
    M["phSixOnlyDb"] = "yes" if set(m6m[m6m.material].group) == {"database"} else "NO"
if os.path.exists(R("analysis", "posthoc_ph7_snb.csv")):
    s7 = pd.read_csv(R("analysis", "posthoc_ph7_snb.csv")).set_index(["metric", "group"])
    for g, gk in [("database", "Db"), ("pipeline", "Pipe")]:
        r = s7.loc[("snb", g)]; M[f"phSeven{gk}"] = ci(r.share, r.lo95, r.hi95)
    m7 = pd.read_csv(R("analysis", "posthoc_ph7_material.csv")); m7 = m7[m7.nb_metric == "snb"]
    M["phSevenOnlyDb"] = "yes" if set(m7[m7.material].group) == {"database"} else "NO"
if os.path.exists(R("analysis", "posthoc_ph8_verdict_gini.csv")):
    g8 = pd.read_csv(R("analysis", "posthoc_ph8_verdict_gini.csv")).set_index(["set", "group"])
    M["phEightMimic"] = f2(g8.loc[("test", "all")].gini_simpson); M["phEightSicdb"] = f2(g8.loc[("sicdb", "all")].gini_simpson)
    M["phEightEicu"] = f2(g8.loc[("eicu", "all")].gini_simpson)
    for _s, _k in [("nwicu", "Nwicu"), ("inspire", "Inspire"), ("zigong", "Zigong")]:
        M[f"phEight{_k}"] = f2(g8.loc[(_s, "all")].gini_simpson)
    M["phEightMax"] = f2(g8.gini_simpson.max())
if os.path.exists(R("analysis", "posthoc_ph9_reml_hksj.csv")):
    r9 = pd.read_csv(R("analysis", "posthoc_ph9_reml_hksj.csv")).set_index(["model", "metric"])
    for mod, mk in [("lgbm", "Gbm"), ("lr", "Lr")]:
        r = r9.loc[(mod, "log_oe")]
        M[f"phNineTau{mk}"] = f3(r.tau_reml); M[f"phNineRatio{mk}"] = f"{r.ratio_reml_tau_to_pipeline_sd:.1f}"
        M[f"phNinePi{mk}"] = f"{r.pi_lo95_exp:.2f}--{r.pi_hi95_exp:.2f}"
p10 = sorted(glob.glob(R("analysis", "posthoc_ph10_baseline_*.csv")))
if p10:
    t10 = pd.concat([pd.read_csv(f) for f in p10]); ref = t10[(t10.landmark == "icu24") & (t10.f3 == "w48_24")]
    pc1 = lambda v: f"{100 * v:.1f}"
    M["phTenRefMin"] = pc1(ref.share_any_baseline_data.min()); M["phTenRefMax"] = pc1(ref.share_any_baseline_data.max())
    M["phTenAllMax"] = f"{100 * t10.share_any_baseline_data.max():.0f}"
    M["phTenSofaMax"] = f"{100 * t10.share_baseline_sofa_gt0.max():.0f}"
# PH11-PH13 (post hoc, 12 Dec 2026; docs/posthoc_ph11_ph13.md)
if os.path.exists(R("analysis", "posthoc_ph12_landmark_loss.csv")):
    t12 = pd.read_csv(R("analysis", "posthoc_ph12_landmark_loss.csv")); ev12 = t12[t12.database != "MIMIC-IV development"]
    M["phTwelveStaysMin"] = f"{ev12.pct_stays_lost.min():.0f}"; M["phTwelveStaysMax"] = f"{ev12.pct_stays_lost.max():.0f}"
    M["phTwelveDeathsMin"] = f"{ev12.pct_deaths_in_lost.min():.0f}"; M["phTwelveDeathsMax"] = f"{ev12.pct_deaths_in_lost.max():.0f}"
    M["phTwelveInspire"] = f"{t12.set_index('database').loc['INSPIRE'].pct_stays_lost:.0f}"
if os.path.exists(R("analysis", "posthoc_ph11_feature_drop.csv")):
    t11 = pd.read_csv(R("analysis", "posthoc_ph11_feature_drop.csv")).set_index(["model", "variant"])
    for mod, mk in [("lgbm", "Gbm"), ("lr", "Lr")]:
        for v, vk in [("nwicu_masked", "NwMask"), ("nwicu_retrained", "NwRetr"), ("sicdb_masked", "SiMask"), ("sicdb_retrained", "SiRetr")]:
            r = t11.loc[(mod, v)]; M[f"phEleven{vk}{mk}"] = f"{-r.diff_vs_all:.3f} ({-r.hi95:.3f}--{-r.lo95:.3f})"  # AUROC loss, positive
        M[f"phElevenAll{mk}"] = f3(t11.loc[(mod, "all")].auroc)
if os.path.exists(R("analysis", "posthoc_ph13_snb.csv")):
    t13 = pd.read_csv(R("analysis", "posthoc_ph13_snb.csv")).set_index(["metric", "group"])
    M["phThirteenDb"] = ci(t13.loc[("snb", "database")].share, t13.loc[("snb", "database")].lo95, t13.loc[("snb", "database")].hi95)
    M["phThirteenPipe"] = ci(t13.loc[("snb", "pipeline")].share, t13.loc[("snb", "pipeline")].lo95, t13.loc[("snb", "pipeline")].hi95)
    m13 = pd.read_csv(R("analysis", "posthoc_ph13_material.csv")); m13 = m13[m13.nb_metric == "snb"]
    M["phThirteenOnlyDb"] = "yes" if set(m13[m13.material].group) == {"database"} else "NO"
for r in lo[(lo.group == "database") & (lo.metric == "ici")].itertuples():
    M["lodoDbIciNo" + {"test": "Mimic", "eicu": "Eicu", "nwicu": "Nwicu", "zigong": "Zigong", "sicdb": "Sicdb", "inspire": "Inspire"}[r.left_out]] =         ci(r.share, r.lo95, r.hi95)
lv = pd.read_csv(R("analysis", "posthoc_labels_verdicts.csv"))
pct = lambda v: f"{100 * v:.0f}\%"
for (st, ct), mk in {("test", "f2"): "FtwoMimic", ("sicdb", "f2"): "FtwoSicdb", ("sicdb", "endpoint"): "EndSicdb"}.items():
    M["verdChange" + mk] = pct(lv[(lv.set == st) & (lv.contrast == ct)].verdict_changed_share.iloc[0])
one = lv[(lv.contrast != "database") & (lv.set != "zigong")]; dbs = lv[(lv.contrast == "database") & ~lv.set.str.contains("zigong")]
# 11 Dec 2026: the sentence concerns choices that change the patients (Jaccard defined); the endpoint contrast keeps
# the same patients and is reported separately (oneChoiceEndOeMax), as in Fig. 5a.
M["oneChoiceOeMax"] = f3(one[one.jaccard_mean.notna()].abs_diff_log_oe_median.max())
M["oneChoiceEndOeMax"] = f3(one[one.contrast == "endpoint"].abs_diff_log_oe_median.max())
M["oneChoiceEndOeInspire"] = f3(lv[(lv.set == "inspire") & (lv.contrast == "endpoint")].abs_diff_log_oe_median.iloc[0])
M["dbSwitchOeMin"] = f3(dbs.abs_diff_log_oe_median.min())
M["dbSwitchOeMax"] = f3(dbs.abs_diff_log_oe_median.max())
mm = pd.read_csv(R("analysis", "posthoc_mismatch.csv"))
M["mmAurocMax"] = f3(mm[mm.metric == "auroc"]["diff"].abs().max())
e = mm[(mm.factor == "E") & (mm.metric == "log_oe")]["diff"].abs(); M["mmOeEMin"] = f2(e.min()); M["mmOeEMax"] = f2(e.max())
M["mmIciEMax"] = f3(mm[(mm.factor == "E") & (mm.metric == "ici")]["diff"].max())
for (fa, di, mo), mk in {("F2", "alt_to_ref", "lgbm"): "SlopeFtwoGbm", ("L", "ref_to_alt", "lr"): "SlopeLLr"}.items():
    r = mm[(mm.factor == fa) & (mm.direction == di) & (mm.model == mo) & (mm.metric == "slope")].iloc[0]
    neg = lambda v: f"$-${abs(v):.2f}" if v < 0 else f"{v:.2f}"
    M["mm" + mk] = f"{neg(r['diff'])} ({neg(r.lo95)} to {neg(r.hi95)})"

s1 = pd.read_csv(R("analysis", "s1_instability.csv")); s1 = s1[s1.group == "all"]
for r in s1.itertuples():
    k = dict((a, b) for a, b, _ in DB)[r.set]
    M[f"Dthree{k}"] = f3(r.D_3valued); M[f"excess{k}"] = ci(r.excess, r.excess_lo90, r.excess_hi90, f3)
s3 = pd.read_csv(R("analysis", "s3_cohorts.csv")).dropna(subset=["jaccard_mean"])
FK = {"f1": "Fone", "f2": "Ftwo", "f3": "Fthree", "f4": "Ffour", "f5": "Ffive", "landmark": "Land"}
for r in s3.itertuples():
    M[f"jac{FK[r.contrast]}{dict((a, b) for a, b, _ in DB)[r.set]}"] = f2(r.jaccard_mean)
for f, k in FK.items():
    v = s3[s3.contrast == f].jaccard_mean
    if len(v):
        M[f"jac{k}Min"], M[f"jac{k}Max"] = f2(v.min()), f2(v.max())

hp = pd.read_csv(R("analysis", "eicu_hospital_pooled.csv")); ht = pd.read_csv(R("analysis", "eicu_hospital_tau_all.csv"))
M["nHospEicu"] = str(int(hp.k.iloc[0])); M["nHospEicuSmall"] = str(int(hp.n_hosp_small_not_reported.iloc[0]))
for r in hp.itertuples():
    k = f"{MOD[r.model]}{MET.get(r.metric, 'Oe') if r.metric != 'log_oe' else 'Oe'}"
    M[f"hospPooled{k}"] = ci(r.pooled, r.lo95, r.hi95, f3); M[f"hospTau{k}"] = f3(r.tau)
    if r.metric == "log_oe":
        M[f"hospPiOe{MOD[r.model]}"] = f"{np.exp(r.pi_lo95):.2f}--{np.exp(r.pi_hi95):.2f}"
for (mod, met), g in ht.groupby(["model", "metric"]):
    k = f"{MOD[mod]}{'Oe' if met == 'log_oe' else MET[met]}"
    M[f"tauMed{k}"] = f3(g.tau.median()); M[f"sdPipe{k}"] = f3(g.between_pipeline_sd.iloc[0])
    M[f"tauRatio{k}"] = f"{g.tau.median() / g.between_pipeline_sd.iloc[0]:.1f}"

M["nStaysDev"] = fi(len(pd.read_parquet(os.path.join(ROOT, "data", "dev", "cohort.parquet"), columns=["stay_id"])))
mv = pd.read_csv(R("analysis", "meta_variance.csv"))
for r in mv.itertuples():
    k = ("All" if r.scope == "all" else "NoZ") + {"slope": "Slope", "log_oe": "Oe", "ici": "Ici", "dnb": "Dnb",
                                                  "auroc": "Auroc"}[r.metric]
    M[f"hetBeyond{k}"] = f"{r.heterogeneity_beyond_noise:.5f}"; M[f"noiseVar{k}"] = f"{r.sampling_noise_var:.5f}"
    M[f"residVar{k}"] = f"{r.residual_var:.5f}"

with open(os.path.join(OUT, "numbers.tex"), "w", encoding="utf-8") as fh:
    fh.write("% GENERATED by code/manuscript/make_numbers.py from results/ - do not edit by hand\n")
    for k, v in sorted(M.items()):
        assert k.isalpha(), k
        fh.write(f"\\newcommand{{\\{k}}}{{{v}}}\n")

# Table 1 (from results/analysis/table1.csv)
t1 = pd.read_csv(R("analysis", "table1.csv"))
import re as _re
_c = lambda v: _re.sub(r"\b(\d{4,})\b", lambda m: f"{int(m.group(1)):,}", str(v))
_d = lambda v: _re.sub(r"(\d)-(\d)", r"\1--\2", str(v))  # en dash in ranges (layout pass, 28 Nov 2026)
rows = []; _prev = None
for r in t1.itertuples():
    if _prev is not None and r.database != _prev:
        rows.append("\\addlinespace")
    db = (r.database if r.database != _prev else "").replace("MIMIC-IV locked test", "MIMIC-IV (locked test)").replace("MIMIC-IV development", "MIMIC-IV (development)")
    _prev = r.database
    rows.append(f"{db} & {str(r.population)[:1].upper() + str(r.population)[1:]} & {int(r.n):,} & "
                f"{_d(r.age_median_IQR)} & {_c(r.female_n_pct)} & {_c(r.surgical_n_pct)} & "
                f"{_d(r.icu_los_days_median_IQR)} & {_c(r.hospital_death_n_pct)} \\\\")
tex = ("\\begin{tabular}{llrrrrrr}\n\\toprule\nDatabase & Population & n & Age, y & Female & Surgical$^a$ & "
       "ICU LOS, d & Hospital death \\\\\n\\midrule\n" + "\n".join(rows).replace("%", "\\%") +
       "\n\\bottomrule\n\\end{tabular}\n")
open(os.path.join(OUT, "table1.tex"), "w", encoding="utf-8").write(tex)

# Table 2: median (IQR) over pipelines per database and model; full range -> supplementary table2_range.tex
rows = []; rrows = []
for s, k, name in DB:
    m = pd.read_csv(R(s, "eval_metrics.csv"))
    if os.path.exists(R(s, "eval_ts_metrics.csv")):
        m = pd.concat([m, pd.read_csv(R(s, "eval_ts_metrics.csv"))])
    for mod, lab in [("lgbm", "LightGBM"), ("lr", "Logistic regression"), ("sofa", "SOFA (recalibrated)"),
                     ("gru", "GRU (time series)$^b$"), ("lgbm_ts", "LightGBM-TS$^b$")]:
        g = m[m.model == mod]
        if g.empty:
            continue
        cell = lambda c, f=f3: f"{f(g[c].median())} ({f(g[c].quantile(.25))}--{f(g[c].quantile(.75))})"
        rng = lambda c, f=f3: f"{f(g[c].median())} ({f(g[c].min())}--{f(g[c].max())})"
        first = not rows or rows[-1] == "\\addlinespace"
        name_ = name if first else ""
        rows.append(f"{name_} & {lab} & {len(g)} & {cell('auroc')} & {cell('slope', f2)} & {cell('oe', f2)} & "
                    f"{cell('ici')} \\\\")
        rrows.append(f"{name_} & {lab} & {len(g)} & {rng('auroc')} & {rng('slope', f2)} & {rng('oe', f2)} & "
                     f"{rng('ici')} \\\\")
    rows.append("\\addlinespace"); rrows.append("\\addlinespace")
HEAD2 = "\\begin{tabular}{llrrrrr}\n\\toprule\nDatabase & Model & Fits & AUROC & Calibration slope & O:E & ICI \\\\\n\\midrule\n"
for fn, rr in (("table2.tex", rows), ("table2_range.tex", rrows)):
    open(os.path.join(OUT, fn), "w", encoding="utf-8").write(
        HEAD2 + "\n".join(rr[:-1]) + "\n\\bottomrule\n\\end{tabular}\n")
print(len(M), "macros; tables written")


# copy generated files into the LaTeX folder so the Overleaf zip is self-contained (28 Nov 2026)
import shutil as _sh
import runpy as _rp
import sys as _sys
_sys.argv = ["tidy_bib.py", os.path.join(OUT, "refs.bib")]
_rp.run_path(os.path.join(os.path.dirname(os.path.abspath(__file__)), "tidy_bib.py"))  # idempotent
for _f in ("numbers.tex", "table1.tex", "table2.tex", "table2_range.tex", "refs.bib"):
    _sh.copy(os.path.join(OUT, _f), os.path.join(OUT, "latex", _f))
print("copied numbers/tables/refs into latex/")
