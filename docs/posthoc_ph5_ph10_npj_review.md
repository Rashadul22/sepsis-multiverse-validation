# Post hoc analyses PH5-PH10 (written 11 Dec 2026, BEFORE any of them was run)

Trigger: internal pre-submission review.
The user said yes ("Hae calao ... sob calao ja ja dorkar", 11 Dec 2026). All are POST HOC and labelled so.
Rules kept: no model is re-run or re-trained; external sets are not re-scored. Only the frozen predictions written
once by code/stage5/evaluate.py (data/<set>/eval_predictions.parquet), the stored bootstrap files, aggregate results
files, and (PH6, PH10) the already extracted local data are used. Only aggregates leave the PC. No further variants
will be added after seeing results; each result is reported whatever it is.

## PH5 Single-split dependence (repeated random 50/50 splits)
Question: does the database share of recalibrated calibration depend on the one fixed adaptation/evaluation split?
Method: for each set, 100 random 50/50 splits of the union of stays (seed 20261211; same split for every pipeline and
model of a set, as in the primary design; simple random, not within hospital). In each split: logistic recalibration
on the adaptation half, slope, O:E, ICI and dNB(0.2) on the evaluation half (code of h3.metrics), then Shapley R2 in
the primary scope (common support, joint groups) on the point estimates of that split. Output: median and 2.5-97.5
percentiles over splits of each group's share.
Predictions: (a) the 2.5th percentile of the database share is >= 0.10 for ICI and for dNB; (b) the database share
exceeds the pipeline share for ICI and dNB in >= 95% of splits. Open (no prediction): the database share of log O:E,
which the review expects to be mostly split noise.
Decision: if (a) and (b) hold, Results say the database share of ICI and net benefit did not depend on the split;
if not, Results and Discussion say which share depended on the split and the abstract is weakened accordingly.

## PH6 Zigong outcome with same-day post-discharge deaths counted
Question: does the under-ascertained Zigong hospital death (rule Z12) change the decomposition?
Method: alternative label for Zigong hospital-death pipelines only: death = discharge status 'Dead' OR Death_Date
(day level) on or before the discharge date (ICU-death pipelines unchanged: day-level dates cannot place a death
relative to ICU discharge). Recompute Zigong metrics with the stored predictions, the stored split and the same
bootstrap weights (seed 20261125, B = 1000); replace those Zigong rows in the primary decomposition.
Predictions: Zigong hospital mortality rises at least two-fold; the database remains the only material source.
Decision: report the Zigong mortality and AUROC under both labels and the shares; if the conclusion changes, say so.

## PH7 Prevalence-standardised net benefit
Question: is the database share of net benefit only a prevalence effect?
Method: sNB = dNB(0.2) / prevalence of the evaluation half (net benefit in units of true positives per death), per
bootstrap replicate as in PH4 (reproduction check: dNB at 0.2 equals eval_bootstrap.npz); Shapley in primary scope;
materiality recomputed with sNB in place of dNB.
Prediction: the database share falls below the dNB share (0.77) but its lower bound stays >= 0.10, and the database
remains material.
Decision: if the database is not material with sNB, Results and Discussion state that its materiality rests on
prevalence-dependent net benefit.

## PH8 Three-category verdict disagreement
Method: Gini-Simpson index 1 - sum(pi_k^2) over acceptable / indeterminate / unacceptable point verdicts of the
pipelines, per set and model (descriptive; no noise baseline, which would need a double bootstrap).
Prediction: high (>= 0.3) where verdicts are mixed acceptable/indeterminate (MIMIC-IV test, SICdb), near 0 in eICU-CRD.

## PH9 REML with Hartung-Knapp-Sidik-Jonkman for eICU-CRD hospitals
Method: same per-hospital log O:E and SE (results/analysis/eicu_hospital_primary.csv); tau by REML; mean with HKSJ
interval; prediction interval with t(k-2); ratio of tau to the between-pipeline SD as in the primary analysis.
Prediction: REML tau >= DL tau, so the ratio stays above 1 (hospitals vary more than pipelines).

## PH10 Baseline SOFA window data (F4 prior24)
Method: for the reference infection rule (antibiotics) and each SOFA window (F3) and landmark, the share of stays with
suspected infection whose 24-h pre-window holds any SOFA component, and the share with baseline SOFA > 0; MIMIC-IV
development data and each external database (predictor data only; no outcome is read).
Prediction: under 50% of stays have any baseline data in databases that start at ICU admission (eICU-CRD, NWICU,
Zigong, SICdb), which explains why F4 changed cohorts little there.

## Results (run 11-12 Dec 2026; logs/posthoc_ph*_*.json; outputs results/analysis/posthoc_ph5..ph10_*)
- PH5 (100 splits): database share median (2.5-97.5 pct) ICI 0.36 (0.22-0.57), dNB 0.76 (0.72-0.79); db > pipeline in
  99% (ICI, 93 usable splits) and 100% (dNB). log O:E 0.28 (0.05-0.66): split-dependent. Predictions (a), (b) HELD.
- PH6 (Zigong label): reproduction exact; reference cohort deaths 80 -> 300 (n 1,641); median AUROC 0.723 -> 0.645;
  database only material (ICI 0.33 (0.26-0.54), dNB 0.64 (0.48-0.73)). Predictions HELD (and discrimination fell).
- PH7 (sNB): reproduction exact; database share 0.81 (0.36-0.81), pipeline 0.02 (0.01-0.05); database only material.
  Prediction "share falls below 0.77" FAILED (it did not fall); "lower bound >= 0.10, database material" HELD.
- PH8: Gini-Simpson 0.42 MIMIC-IV, 0.39 SICdb, 0.08 eICU-CRD (0.00 eICU LightGBM). Prediction HELD.
- PH9: REML tau of log O:E 0.170 (LightGBM; DL 0.180) and 0.229 (LR; DL 0.233); O:E PI 0.71-1.45 and 0.62-1.63; ratio to
  between-pipeline SD 7.8 and 12.1. Prediction "REML >= DL" FAILED (slightly lower); "ratio > 1" HELD.
- PH10: baseline window has any SOFA data for 0.4-2.4% of stays in the reference configuration, at most 36% in any
  configuration (Zigong w24_12). Prediction HELD.
