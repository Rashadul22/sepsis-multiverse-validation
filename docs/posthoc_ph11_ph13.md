# Post hoc checks PH11-PH13 (hypotheses written 12 Dec 2026, BEFORE any of these scripts was run)

Trigger: a second internal pre-submission review;
the user approved this batch on 12 Dec 2026. All three are post hoc, use only development data, cohort tables or the
stored predictions of the single scoring run, and re-run no frozen model on any evaluation set. Results are reported
whether or not the predictions hold.

## PH11 Missing predictors versus setting (MIMIC-IV development data only)
Question: how much of the AUROC drop seen in NWICU and SICdb could come from predictors that these databases do not
record, rather than from the setting itself?
Design: reference pipeline (antibiotic-only twin of the reference, as in Table 1), MIMIC-IV development set, 5-fold
cross-validation by a hash of stay_id (as PH3), frozen hyperparameters, T2 = summaries. For each fold, LR and LightGBM
are trained on all predictors and evaluated on the held-out fold (a) with all predictors, (b) with the predictors
missing in NWICU (gcs, fio2, pao2) set to missing (what a frozen model meets there), (c) with the predictor missing
in SICdb (gcs) set to missing. Also (b') and (c'): models retrained without those predictors. Metric: AUROC
difference from (a), with 95% paired stay-level bootstrap intervals (B = 500, seed 20261212). The cohort is held
fixed (the effect of missing SOFA components on who enters the cohort is not part of this check).
Yardstick: observed median LightGBM AUROC drop from the MIMIC-IV locked test to NWICU (0.872 -> 0.772, 0.100) and to
SICdb (0.872 -> 0.834, 0.038), Table 2.
Predictions: (1) the NWICU predictor loss lowers AUROC by less than half of the observed NWICU drop (< 0.050) for both
model classes; (2) the SICdb loss (gcs) lowers AUROC by < 0.020; (3) retraining without the predictors recovers part
of the loss (b' >= b).

## PH12 Stays and deaths lost to the 24-h ICU landmark (cohort tables only)
Question: does the landmark remove different shares of patients and deaths in different databases?
Design: all first adult ICU stays per database (as Table 1). A stay is lost to the ICU landmark if it left the ICU or
died within 24 h of ICU admission. Report per database: % of stays lost, % of hospital deaths that occurred in lost
stays. Counts < 10 shown as "<10".
Predictions: (1) INSPIRE loses the largest share of stays (median ICU stay 1.0 day), at least 40%; (2) in every
database the lost stays contain a smaller share of the hospital deaths than of the stays (early ICU exits are mostly
alive discharges), except possibly Zigong.

## PH13 Prevalence-standardised net benefit without Zigong (stored predictions)
Question: is the PH7 result (database the only material source for net benefit / mortality) driven by Zigong, where
tiny mortality denominators make the standardised value unstable?
Design: PH7 repeated on the common support without Zigong (five databases), same bootstrap replicates and seed;
materiality with the other primary metrics taken from the without-Zigong primary decomposition.
Predictions: (1) the database share of standardised net benefit stays >= 0.50 with lower bound >= 0.10; (2) the
pipeline share stays < 0.10; (3) the point estimate no longer sits at the upper end of its interval.

## Results (appended after the runs, 12 Dec 2026)
PH11 (results/analysis/posthoc_ph11_feature_drop.csv; n 17,253, 2,470 deaths; AUROC loss vs all predictors, 95% CI):
- LightGBM (AUROC 0.869): NWICU-missing masked 0.061 (0.054-0.068); retrained 0.030 (0.025-0.035); SICdb gcs masked
  0.042 (0.036-0.047); retrained 0.020 (0.016-0.023).
- Logistic regression (0.853): NWICU masked 0.078 (0.070-0.087); retrained 0.050 (0.044-0.057); SICdb masked 0.056
  (0.049-0.063); retrained 0.034 (0.029-0.040).
- Prediction (1) FAILED: the loss is more than half of the observed NWICU drop (LightGBM 0.061 of 0.100; LR 0.078 of
  0.114). Prediction (2) FAILED: the gcs loss (0.042 / 0.056) is about the whole observed SICdb drop (0.038 / 0.061).
  Prediction (3) HELD: retraining without the predictors recovers about half of the loss.
- Meaning: much of the lower discrimination in NWICU and SICdb is a recording (schema) effect inside the "database"
  factor; reported in Results and Discussion. The primary claim concerns recalibrated calibration and net benefit and
  is not changed, but "database" must be read as patients + care + recording.
PH12 (results/analysis/posthoc_ph12_landmark_loss.csv): stays lost to the ICU landmark 21-49% in the evaluation sets
(INSPIRE 49%); share of hospital deaths in lost stays 24-38%. Prediction (1) HELD (INSPIRE 49% >= 40%). Prediction (2)
FAILED in MIMIC-IV (development 24.0% of deaths vs 20.9% of stays; test 26.0 vs 21.0) and eICU-CRD (30.7 vs 30.3);
held in NWICU, SICdb and INSPIRE; Zigong 35.7 vs 21.2 (excepted beforehand).
PH13 (results/analysis/posthoc_ph13_snb.csv; reproduction of stored dNB exact in all five sets): standardised net
benefit without Zigong, database share 0.65 (0.38-0.77), pipeline 0.06 (0.02-0.12); database the only material
source. Predictions (1), (2), (3) HELD (point estimate inside its interval).
