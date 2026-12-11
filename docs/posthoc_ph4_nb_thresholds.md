# PH4 (post hoc): net benefit at other risk thresholds

Written 11 Dec 2026, BEFORE the analysis was run. Trigger: an internal pre-submission review
noted that net benefit at the single pre-specified threshold of 0.2 depends on the mortality of each database, which
differs several-fold (reference cohorts: INSPIRE 3.4-4.4%, MIMIC-IV 12.6-19.0%). The user approved the analysis in chat.

## Question
Is the finding "after local recalibration the database explains most of the variance in net benefit (dNB) and pipeline
choices are not material" specific to the threshold 0.2?

## Hypothesis and prediction (fixed now)
H: the database dominance in dNB is not an artefact of the threshold 0.2.
Prediction: at thresholds 0.10 and 0.15, in the primary scope (common support, six databases, recalibrated),
(1) the database share of dNB has a lower 95% bound >= 0.10, and (2) the pipeline-choice share of dNB has a lower
95% bound < 0.10. The materiality verdict (>= 2 of 4 primary metrics) is recomputed with dNB at each threshold, the
other three metrics unchanged.

## Decision rule
- Both (1) and (2) hold at both thresholds: report "the net-benefit result did not depend on the threshold".
- Otherwise: report at which threshold it changes and say the net-benefit conclusion is threshold-dependent
  (Discussion and Limitations); the primary result stays the pre-specified 0.2 analysis. No further thresholds are tried.

## Method (fixed)
- No model is run again and no new outcome is read: the frozen predictions written once by code/stage5/evaluate.py
  (data/<set>/eval_predictions.parquet), with the stored adaptation/evaluation split, are reused.
- The joint bootstrap weights are regenerated with the same seed and stay ordering; reproduction check: dNB at 0.2
  must equal the stored eval_bootstrap.npz values (max abs difference < 1e-9) for every model, else the run stops.
- dNB(t) = NB(t) - max(treat-all NB(t), 0), NB(t) = TP/n - FP/n * t/(1-t), after logistic recalibration refitted in
  each replicate (as in evaluate.py). Thresholds 0.10, 0.15 (0.20 as check).
- Shapley R2 with the code of code/analysis/p1_shapley.py (same design, groups, scope common_support, joint analysis).
- Label: post hoc PH4, reported in the Supplement and one sentence in Results/Discussion.

## Result (run 11 Dec 2026, logs/posthoc_nb_thresholds_*.json, runtime 1894 s)
Reproduction check: dNB at 0.20 matched eval_bootstrap.npz exactly (max abs difference 0) in all six sets.
Database share of dNB: 0.84 (0.71-0.87) at 0.10, 0.81 (0.71-0.85) at 0.15, 0.77 (0.67-0.81) at 0.20.
Pipeline share: 0.00 (0.00-0.02), 0.09 (0.05-0.13), 0.11 (0.07-0.14).
Materiality with dNB replaced: only the database at every threshold. Decision rule: both predictions held at both
thresholds -> "the net-benefit result did not depend on the threshold". Runtime warnings (exp overflow in Zigong
recalibration fits) do not change results (exact reproduction at 0.20).
Reporting: in Methods (v), Results and Discussion of the main text (one sentence each), not as a separate supplementary table; source data in results/analysis/posthoc_nb_*.csv.
