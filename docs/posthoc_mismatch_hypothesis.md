# Post hoc experiment PH1: mismatched cohort definitions (written 2 Dec 2026, BEFORE the script was run)

Label: POST HOC (not in the registered protocol). Motivation: the literature review of 2 Dec 2026
(docs/literature_review_20261129.md, red flag 2) - in the registered design every model is evaluated on a cohort
built with the SAME definition it was trained on; in practice a model built under definition A is often applied to a
hospital whose cohort is defined as B. Development data only (MIMIC-IV development split); no locked test or external
set is touched; nothing registered is changed.

## Hypothesis
H-PH1: For each one-factor change of the cohort definition (F1, F2, F3, F4, F5, landmark L, endpoint E), applying the
model trained under definition A to patients defined under B (mismatched) changes discrimination little
(|delta AUROC| < 0.02) compared with the model trained under B (matched), but can shift calibration-in-the-large
(|delta log O:E| >= 0.10) when the factor changes outcome prevalence (expected for E, L and F2).

## Design (fixed before running)
- Data: MIMIC-IV development split, pipelines in data/dev/pipelines/ (stay_id, t0, y); features exactly as in
  train_freeze.py (h3.features, T2 = ffill_mean); frozen hyperparameters (code/stage4/frozen_hyperparameters.json);
  models LR and LightGBM.
- Reference A = abx_only-none-w48_24-zero-missing_zero-icu24-hospital_death (first level of every factor). For each
  factor, B = A with that factor switched. Both directions (A->B and B->A): 7 factors x 2 directions x 2 models.
- 5-fold cross-validation with folds assigned by a hash of stay_id (same fold for a stay in every pipeline), so no
  test stay is ever in a training set. Out-of-fold predictions are pooled.
- Metrics on the evaluation cohort, WITHOUT recalibration (transport as is): AUROC, calibration slope, log O:E, ICI.
  Mismatched minus matched differences with 95% intervals from a paired stay-level bootstrap (B = 500, seed 20261202).
- Reading rule: a difference is "shown" only if its 95% interval excludes 0; "material" if it also exceeds
  0.02 AUROC, 0.10 log O:E, 0.10 slope or 0.01 ICI. Reported in full, including null results, as post hoc.
Script: code/analysis/posthoc_mismatch.py. Output: results/analysis/posthoc_mismatch.csv, log in logs/.
