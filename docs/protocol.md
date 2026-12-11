# Study protocol (Stage 3) - v1 FROZEN 26 Nov 2026 (user approval); register on OSF before Stage 4

**Title (working).** Same model, different verdicts: how analytic choices shape the external validation of sepsis
mortality prediction models across public ICU databases - a pre-registered multiverse study.

**Reporting.** TRIPOD+AI (doi 10.1136/bmj-2023-078378); risk of bias self-assessment PROBAST+AI
(doi 10.1136/bmj-2024-082505). Inputs: docs/gap_analysis.md (Rev. 5), docs/pilot_plan.md (Amendments 1-2),
docs/pilot_results.md, code/pipeline/factors.yaml, .claude/skills/sepsis-multiverse-pipeline.

## 1. Question and estimands
Primary: how much of the between-setting variation in the recalibrated external performance of sepsis mortality
models (calibration slope, O:E, integrated calibration index, net benefit) is attributable to the analyst's pipeline
choices versus the database (patients, care, recording) versus the model class?
- Estimand P1: share of variance (Shapley R2, with 95% bootstrap interval) of each metric explained by (a) all
  pipeline factors jointly, (b) each factor, (c) database, (d) model class, (e) interactions database x pipeline.
Secondary:
- S1 validation-verdict instability (3-valued verdict after local recalibration; D = 2 pi_A pi_U and excess
  instability over bootstrap noise) in eICU, SICdb (if access) and the MIMIC-IV locked test only.
- S2 the same decomposition for the UNRECALIBRATED metrics and for AUROC.
- S3 cohort-definition effects: cohort size, mortality, overlap (Jaccard) of the sepsis cohorts per database.
- S4 secondary time-series module (GRU) on a pre-specified pipeline subset (section 6).
- S5 leakage demonstration arm (permissive time filter) reported separately; never mixed into P1.
Interpretation (pre-specified, descriptive estimation; no single pass/fail): a factor or factor set is called
"material" if its Shapley R2 lower 95% bound is >= 0.10 for at least two of the four primary metrics.

## 2. Data sources
| Role | Database | Country | Status (26 Nov 2026) |
|---|---|---|---|
| Development + internal locked test | MIMIC-IV v3.1 | USA | BigQuery access; split done (292,351 dev / 72,276 test patients, hash seed split20261125) |
| External | eICU-CRD v2.0 (208 hospitals) | USA | BigQuery access |
| External | HiRID v1.1.1 | Switzerland | access pending (supervisor confirmation) |
| External | SICdb v1.0.8 | Austria | access pending |
| External (secondary) | Zigong infection DB v1.1 | China | access granted; not downloaded |
| Optional | AmsterdamUMCdb | Netherlands | needs intensivist reference |
| Optional | MIMIC-BR v1.0.1 | Brazil | pending; death recording to be confirmed |
A database enters the main analysis only if all of the following hold, checked on counts before any outcome model is
scored: ICU admission/discharge times at hour level, antibiotic times, >= 4 SOFA components, hospital or ICU death.
Pipelines that are not computable in a database (e.g. antibiotic + culture where no culture data exist) are reported
as "not computable", never replaced.

## 3. Population, time zero, outcome
- Adults (>= 18 y), first ICU stay per patient. Sepsis per the F1-F5 factor levels (section 4) using only data
  available by t0. Eligible if alive and in the ICU at t0.
- t0 per landmark factor L: ICU admission + 24 h, or suspicion (onset) time + 24 h.
- Outcome per endpoint factor E: death before hospital discharge, or death before ICU discharge (+6 h tolerance),
  after t0. Fixed-horizon 30-day death only as a MIMIC-IV/SICdb sensitivity analysis.
- Predictors: 20 physiological concepts (vital signs, GCS, blood gases, chemistry, haematology) summarised as
  min/max/mean/last over [t0-24 h, t0] by AVAILABILITY time; age and sex. No diagnosis codes, comorbidity indices,
  code status, discharge information, severity-score predictions or treatment-limitation fields (leakage blacklist).

## 4. Pipeline factors (multiverse; levels in code/pipeline/factors.yaml, unchanged from the pilot)
F1 infection evidence (antibiotic-only | antibiotic + culture), F2 prophylaxis rule (none | antibiotic on >= 2 days
before t0), F3 SOFA window (-48/+24 h | -24/+12 h), F4 baseline SOFA (0 | prior 24 h), F5 missing SOFA (0 | >= 4 of 6
observed), L landmark (ICU + 24 h | onset + 24 h), E endpoint (hospital | ICU death), T2 missingness encoding
(summaries | + indicators and hours since last). Full factorial: 256 pipelines x 2 model classes.
Factors that change the clinical question (E, L) are reported both pooled and stratified.

## 5. Models, training and freezing
- Model classes: penalised logistic regression (L2) and LightGBM. Hyperparameters tuned ONCE on MIMIC-IV development
  data for the reference pipeline (abx_culture, none, w48_24, zero, missing_zero, icu24, hospital_death, ffill_mean)
  by 5-fold patient-level CV (LR: C in {0.01, 0.1, 1}; LightGBM: 24-configuration grid over learning rate, leaves,
  min child samples, trees), objective log loss; the chosen settings are then FIXED for all pipelines, so that
  pipeline effects are not confounded with tuning.
- For every pipeline: train on the full MIMIC-IV development cohort; models, preprocessing, imputation and
  thresholds are hashed and frozen (Stage 4) before any test or external outcome is read.
- Clinical comparator: SOFA at t0 with logistic recalibration (all databases); APACHE IV only in eICU (secondary).
- Leakage audit (code/leakage_audit.py, rules R1-R6) must PASS for every pipeline before scoring; canary run on
  development data only.

## 6. Secondary time-series module (S4)
16 pre-specified pipelines (F2 none, F4 zero, E hospital death; all combinations of F1, F3, F5, L) x 2 T2 levels:
hourly 48-h sequences (availability time, forward fill + masks), GRU (hidden 64) and LightGBM with lag/trend features.
Runs on the PC CPU (pilot H6: ~3 CPU hours). Fixed architecture; early stopping on a development validation split.

## 7. Evaluation (once)
- MIMIC-IV locked test and each external database are scored ONCE with a pre-written, hashed script.
- Local recalibration (primary metrics): each evaluation set is split 50/50 (hash of stay id, seed 20261125) into an
  adaptation half (logistic intercept + slope recalibration) and an evaluation half. eICU: split within hospital.
- Metrics: calibration slope, O:E, ICI (natural-spline logistic calibration curve; checked against R pmcalibration
  on 3 pipelines), net benefit at threshold 0.2 minus max(treat-all, 0); AUROC secondary.
- Uncertainty: joint patient-level bootstrap per database (B = 1,000), identical resamples for all pipelines and
  models, recalibration refitted within each replicate.

## 8. Statistical analysis
- P1: for each metric, a crossed multilevel meta-regression with known sampling variances (bootstrap) over all
  pipeline x model x database estimates, plus Shapley R2 decomposition over the factor groups (pipeline factors,
  database, model class, database x pipeline); 95% intervals by bootstrap over the joint replicates.
- S1: 3-valued verdict (bootstrap 90% intervals; margins slope 0.8-1.2, O:E 0.8-1.25, ICI <= 0.03, dNB >= 0);
  flips only Acceptable <-> Unacceptable; D and excess instability with 90% intervals; Indeterminate shares shown.
- Pooling across databases: random effects with prediction intervals; hospital-level heterogeneity within eICU.
- Subgroups (model, not SOFA): age (< 65 / >= 65), sex, medical vs surgical admission; calibration per subgroup.
- No null-hypothesis tests across pipelines; paired bootstrap for any model-vs-model comparison; never
  "non-overlapping CIs".

## 9. Precision (from pilot H4)
With assumed evaluation halves of 700-2,500 stays the 3-valued verdict is mostly Indeterminate (61-81%), so S1 is
restricted to eICU, SICdb and the MIMIC-IV test. P1 uses continuous metrics with their sampling variances and is
estimable in all included databases; small databases contribute wider intervals, not missing estimates.

## 10. What is pre-specified vs post hoc
Pre-specified: everything in sections 1-9 and factors.yaml. Any analysis not listed (new factors, new metrics, new
subgroups, alternative margins) is labelled post hoc in the paper. Pilot results are reported in the supplement as
the design history (including H3 unclear and H4 NO-GO).

## 11. Compute and money
BigQuery extraction of MIMIC-IV/eICU: estimated 50-150 GB scanned (<$1). All modelling on the PC CPU
(LightGBM/LR: 512 fits per database; bootstrap scoring the main cost, est. 10-30 CPU hours). No cloud GPU.
Local disk: < 15 GB (H: has ~23 GB free). Every run logged in docs/compute_log.md.

## 12. Timeline (indicative)
Week 1: OSF registration; full MIMIC-IV development extraction and tuning. Week 2: freeze models (Stage 4).
Week 3+: score MIMIC-IV test and eICU; HiRID/SICdb/Zigong as access arrives (each scored once, same frozen script).

## 13. Ethics, data use and authorship
PhysioNet DUAs; no patient-level data leaves the PC or the user's Google Cloud project; only aggregates (n >= 10)
are reported. Code released openly (DUA clause). Clinician co-author to be recruited before submission.
