"""Generate docs/claims_ledger.md: every headline number with the results file and the exact row selector it comes
from (project rule: every number in the paper traceable to a results file). Re-run after every new result.
Run: .venv\\Scripts\\python.exe code\\analysis\\claims_ledger.py
"""
import datetime as dt, hashlib, os
import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
R = lambda *p: os.path.join(ROOT, "results", *p)
sha = lambda p: hashlib.sha256(open(p, "rb").read()).hexdigest()[:12]
rows = []


def add(claim, file, query, value, fmt="{:.3f}"):
    rows.append((claim, os.path.relpath(file, ROOT).replace("\\", "/"), query,
                 fmt.format(value) if isinstance(value, float) else str(value)))


for s, name in [("test", "MIMIC-IV locked test"), ("eicu", "eICU"), ("nwicu", "NWICU"), ("zigong", "Zigong"), ("sicdb", "SICdb"), ("inspire", "INSPIRE")]:
    f = R(s, "eval_metrics.csv")
    if not os.path.exists(f):
        continue
    m = pd.read_csv(f)
    for mod in ["lgbm", "lr", "sofa"]:
        x = m[m.model == mod]
        for k in ["auroc", "slope", "ici"]:
            add(f"{name}: median recalibrated {k}, {mod}", f, f"median of {k} where model=={mod}", float(x[k].median()))
        v = x.verdict3.value_counts()
        add(f"{name}: verdicts {mod} (A/I/U)", f, f"verdict3 counts where model=={mod}",
            f"{v.get('A', 0)}/{v.get('I', 0)}/{v.get('U', 0)}")
    t = R(s, "eval_ts_metrics.csv")
    if os.path.exists(t):
        tt = pd.read_csv(t)
        for mod in ["gru", "lgbm_ts"]:
            add(f"{name}: median AUROC {mod} (time-series module)", t, f"median auroc where model=={mod}",
                float(tt[tt.model == mod].auroc.median()))
    pc = pd.read_csv(R(s, "pipeline_cohorts.csv")); pc = pc[pc.n > 0]
    add(f"{name}: computable pipelines", R(s, "pipeline_cohorts.csv"), "rows with n > 0", int(len(pc)), "{}")
    add(f"{name}: pipeline cohort size range", R(s, "pipeline_cohorts.csv"), "min-max of n where n > 0",
        f"{pc.n.min()}-{pc.n.max()}")

f = R("analysis", "p1_shapley.csv")
if os.path.exists(f):
    p = pd.read_csv(f)
    for scope in ["common_support", "common_support_no_zigong"]:
        q = p[(p.scope == scope) & (p.kind == "recal") & (p.analysis == "joint")]
        for r in q.itertuples():
            add(f"P1 Shapley R2 [{scope}] {r.metric}: {r.group}", f,
                f"scope=={scope}, kind==recal, analysis==joint, metric=={r.metric}, group=={r.group}",
                f"{r.share:.3f} [{r.lo95:.3f}, {r.hi95:.3f}]")
    q = p[(p.scope == "common_support") & (p.kind == "raw") & (p.analysis == "joint")]   # S2 unrecalibrated
    for r in q.itertuples():
        add(f"S2 Shapley R2 unrecalibrated [common_support] {r.metric}: {r.group}", f,
            f"scope==common_support, kind==raw, analysis==joint, metric=={r.metric}, group=={r.group}",
            f"{r.share:.3f} [{r.lo95:.3f}, {r.hi95:.3f}]")
    mt = pd.read_csv(R("analysis", "p1_material.csv"))
    mm = mt[(mt.scope == "common_support") & mt.material]
    add("P1 material factor groups (pre-specified rule)", R("analysis", "p1_material.csv"),
        "scope==common_support & material", ", ".join(sorted(set(mm.group))) or "none")
f = R("analysis", "s1_instability.csv")
if os.path.exists(f):
    for r in pd.read_csv(f).itertuples():
        add(f"S1 {r.set} {r.group}: D (3-valued); excess instability [90%]", f, f"set=={r.set}, group=={r.group}",
            f"{r.D_3valued:.3f}; {r.excess:.3f} [{r.excess_lo90:.3f}, {r.excess_hi90:.3f}]")
f = R("analysis", "s3_cohorts.csv")
if os.path.exists(f):
    for r in pd.read_csv(f).dropna(subset=["jaccard_mean"]).itertuples():
        add(f"S3 {r.set}: mean Jaccard for factor {r.contrast}", f, f"set=={r.set}, contrast=={r.contrast}",
            float(r.jaccard_mean))
f = R("analysis", "meta_variance.csv")
if os.path.exists(f):
    for r in pd.read_csv(f).itertuples():
        add(f"Meta [{r.scope}] {r.metric}: heterogeneity beyond sampling noise", f,
            f"scope=={r.scope}, metric=={r.metric}", f"{r.heterogeneity_beyond_noise:.5f}")

f = R("analysis", "eicu_hospital_pooled.csv")
if os.path.exists(f):
    for r in pd.read_csv(f).itertuples():
        add(f"eICU hospitals (reference twin, {r.model}) {r.metric}: pooled [95% CI]; tau; 95% PI; k", f,
            f"model=={r.model}, metric=={r.metric}",
            f"{r.pooled:.3f} [{r.lo95:.3f}, {r.hi95:.3f}]; tau {r.tau:.3f}; PI [{r.pi_lo95:.3f}, {r.pi_hi95:.3f}]; k={r.k}")
    t = pd.read_csv(R("analysis", "eicu_hospital_tau_all.csv"))
    for (m, k), x in t.groupby(["model", "metric"]):
        add(f"eICU {m} {k}: median between-hospital tau vs between-pipeline SD", R("analysis", "eicu_hospital_tau_all.csv"),
            f"model=={m}, metric=={k}; median tau over fits", f"{x.tau.median():.3f} vs {x.between_pipeline_sd.iloc[0]:.3f}")

# POST HOC (2 Dec 2026): PH1 mismatched definitions, PH2 leave-one-database-out Shapley, PH3 labels vs verdicts
import numpy as np  # noqa: E402
f = R("analysis", "posthoc_mismatch.csv")
if os.path.exists(f):
    mm = pd.read_csv(f)
    add("PH1: max |mismatched - matched AUROC| over 28 contrasts", f, "max abs(diff) where metric==auroc",
        float(mm[mm.metric == "auroc"]["diff"].abs().max()))
    e = mm[(mm.factor == "E") & (mm.metric == "log_oe")]["diff"].abs()
    add("PH1: E mismatch |delta log O:E| min-max", f, "factor==E, metric==log_oe, abs(diff)", f"{e.min():.2f}-{e.max():.2f}", "{}")
    add("PH1: E mismatch max delta ICI", f, "factor==E, metric==ici, max diff",
        float(mm[(mm.factor == "E") & (mm.metric == "ici")]["diff"].max()))
    for _, r in mm[mm.metric.isin(["slope", "ici", "log_oe", "auroc"])].iterrows():
        add(f"PH1: {r.factor} {r.direction} {r.model} {r.metric} diff (lo95-hi95)", f,
            f"factor=={r.factor}, direction=={r.direction}, model=={r.model}, metric=={r.metric}",
            f"{r['diff']:.2f} ({r.lo95:.2f} to {r.hi95:.2f})", "{}")
f = R("analysis", "posthoc_lodo_shapley.csv")
if os.path.exists(f):
    lo = pd.read_csv(f); lo = lo[(lo.kind == "recal") & lo.metric.isin(["slope", "oe", "ici", "dnb"])]
    lm = lo.assign(m=lo.lo95 >= 0.10).groupby(["left_out", "group"]).m.sum().unstack()
    add("PH2: leave-outs with database material / pipeline material (of 5)", f, "count lo95>=0.10 on >=2 primary metrics",
        f"{int((lm['database'] >= 2).sum())} / {int((lm['pipeline'] >= 2).sum())}", "{}")
    for _, r in lo[(lo.group == "database") & (lo.metric == "ici")].iterrows():
        add(f"PH2: database share ICI without {r.left_out}", f, f"left_out=={r.left_out}, group==database, metric==ici",
            f"{r.share:.2f} ({r.lo95:.2f}-{r.hi95:.2f})", "{}")
f = R("analysis", "posthoc_nb_thresholds.csv")
if os.path.exists(f):
    nt = pd.read_csv(f)
    for _, r in nt[nt.group.isin(["database", "pipeline"])].iterrows():
        add(f"PH4: {r.group} share of dNB at threshold {r.threshold:.2f}", f, f"threshold=={r.threshold:.2f}, group=={r.group}",
            f"{r.share:.2f} ({r.lo95:.2f}-{r.hi95:.2f})", "{}")
    nm = pd.read_csv(R("analysis", "posthoc_nb_material.csv"))
    add("PH4: material groups at thresholds 0.10/0.15", R("analysis", "posthoc_nb_material.csv"), "material==True",
        "; ".join(f"{t:.2f}: {', '.join(g.group[g.material])}" for t, g in nm.groupby("threshold")), "{}")
# PH5-PH10 (post hoc, 11 Dec 2026; docs/posthoc_ph5_ph10_npj_review.md)
f = R("analysis", "posthoc_ph5_summary.csv")
if os.path.exists(f):
    for _, r in pd.read_csv(f).iterrows():
        add(f"PH5: {r.group} share of {r.metric} over random splits, median (2.5-97.5 pct)", f,
            f"metric=={r.metric}, group=={r.group}", f"{r['median']:.2f} ({r.p025:.2f}-{r.p975:.2f}); n splits {r.n_splits}; "
            f"db>pipeline in {100 * r.share_splits_db_gt_pipeline:.0f}%", "{}")
f = R("analysis", "posthoc_ph6_shapley.csv")
if os.path.exists(f):
    for _, r in pd.read_csv(f).iterrows():
        add(f"PH6: {r.group} share of {r.metric}, Zigong alternative label", f, f"metric=={r.metric}, group=={r.group}",
            f"{r.share:.2f} ({r.lo95:.2f}-{r.hi95:.2f})", "{}")
    m6 = pd.read_csv(R("analysis", "posthoc_ph6_zigong_metrics.csv"))
    add("PH6: Zigong median AUROC original vs alternative label", R("analysis", "posthoc_ph6_zigong_metrics.csv"),
        "median over hospital-death fits", f"{m6.auroc_orig.median():.3f} vs {m6.auroc_alt.median():.3f}", "{}")
    import glob as _g, json as _j
    lgf = sorted(_g.glob(os.path.join(ROOT, "logs", "posthoc_ph6_zigong_*.json")))[-1]; lg = _j.load(open(lgf))
    add("PH6: Zigong reference cohort deaths original vs alternative", lgf, "ref_cohort_n, ref_deaths_orig/alt",
        f"n {lg['ref_cohort_n']:,}; deaths {lg['ref_deaths_orig']} vs {lg['ref_deaths_alt']}", "{}")
    m6m = pd.read_csv(R("analysis", "posthoc_ph6_material.csv"))
    add("PH6: material groups", R("analysis", "posthoc_ph6_material.csv"), "material==True",
        ", ".join(m6m.group[m6m.material]), "{}")
f = R("analysis", "posthoc_ph7_snb.csv")
if os.path.exists(f):
    for _, r in pd.read_csv(f).iterrows():
        add(f"PH7: {r.group} share of {r.metric} (snb = dNB/prevalence)", f, f"metric=={r.metric}, group=={r.group}",
            f"{r.share:.2f} ({r.lo95:.2f}-{r.hi95:.2f})", "{}")
    m7 = pd.read_csv(R("analysis", "posthoc_ph7_material.csv"))
    add("PH7: material groups with sNB", R("analysis", "posthoc_ph7_material.csv"), "nb_metric==snb, material==True",
        ", ".join(m7[(m7.nb_metric == "snb") & m7.material].group), "{}")
f = R("analysis", "posthoc_ph8_verdict_gini.csv")
if os.path.exists(f):
    for _, r in pd.read_csv(f).iterrows():
        add(f"PH8: three-category verdict disagreement {r.set} {r.group}", f, f"set=={r.set}, group=={r.group}",
            f"{r.gini_simpson:.2f}", "{}")
f = R("analysis", "posthoc_ph9_reml_hksj.csv")
if os.path.exists(f):
    for _, r in pd.read_csv(f).iterrows():
        add(f"PH9: eICU hospitals REML tau and ratio, {r.model} {r.metric}", f, f"model=={r.model}, metric=={r.metric}",
            f"tau {r.tau_reml:.3f} (DL {r.tau_dl:.3f}); ratio {r.ratio_reml_tau_to_pipeline_sd:.1f}; PI "
            + (f"{r.pi_lo95_exp:.2f}-{r.pi_hi95_exp:.2f}" if r.metric == "log_oe" else f"{r.pi_lo95:.3f}-{r.pi_hi95:.3f}"), "{}")
import glob as _g2
for f in sorted(_g2.glob(R("analysis", "posthoc_ph10_baseline_*.csv"))):
    for _, r in pd.read_csv(f).iterrows():
        add(f"PH10: baseline-window data {r.set} {r.landmark} {r.f3}", f, f"landmark=={r.landmark}, f3=={r.f3}",
            f"any data {100 * r.share_any_baseline_data:.1f}%; SOFA>0 {100 * r.share_baseline_sofa_gt0:.1f}%", "{}")
# PH11-PH13 (post hoc, 12 Dec 2026; docs/posthoc_ph11_ph13.md)
f = R("analysis", "posthoc_ph12_landmark_loss.csv")
if os.path.exists(f):
    for _, r in pd.read_csv(f).iterrows():
        add(f"PH12: stays and deaths lost to the ICU landmark, {r.database}", f, f"database=={r.database}",
            f"{r.pct_stays_lost:.0f}% of stays; {r.pct_deaths_in_lost:.0f}% of hospital deaths", "{}")
f = R("analysis", "posthoc_ph11_feature_drop.csv")
if os.path.exists(f):
    for _, r in pd.read_csv(f).iterrows():
        add(f"PH11: dev 5-fold AUROC, {r.model} {r.variant}", f, f"model=={r.model}, variant=={r.variant}",
            f"AUROC {r.auroc:.3f}; diff {r.diff_vs_all:.3f} ({r.lo95:.3f} to {r.hi95:.3f})", "{}")
f = R("analysis", "posthoc_ph13_snb.csv")
if os.path.exists(f):
    for _, r in pd.read_csv(f).iterrows():
        add(f"PH13: {r.group} share of {r.metric}, without Zigong", f, f"metric=={r.metric}, group=={r.group}",
            f"{r.share:.2f} ({r.lo95:.2f}-{r.hi95:.2f})", "{}")
f = R("analysis", "posthoc_labels_verdicts.csv")
if os.path.exists(f):
    lv = pd.read_csv(f)
    for _, r in lv.iterrows():
        add(f"PH3: {r.set} {r.contrast}: verdict changed share; median |d log O:E|", f, f"set=={r.set}, contrast=={r.contrast}",
            f"{100 * r.verdict_changed_share:.0f}% ; {r.abs_diff_log_oe_median:.3f}", "{}")

src = sorted({r[1] for r in rows})
with open(os.path.join(ROOT, "docs", "claims_ledger.md"), "w", encoding="utf-8") as fh:
    fh.write(f"# Claims ledger (generated {dt.date.today()} by code/analysis/claims_ledger.py - do not edit by hand)\n\n")
    fh.write("Every number used in the manuscript must appear here. Source files (sha256, first 12 hex):\n\n")
    for s in src:
        fh.write(f"- `{s}` {sha(os.path.join(ROOT, s))}\n")
    fh.write("\n| Claim | Value | File | Selector |\n|---|---|---|---|\n")
    for c, fl, q, v in rows:
        fh.write(f"| {c} | {v} | `{fl}` | {q} |\n")
print(len(rows), "claims written to docs/claims_ledger.md")

