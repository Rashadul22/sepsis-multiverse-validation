# Pilot results (Stage 2) - running record, 26 Nov 2026

Rules: pilot_plan.md (approved 25 Nov, kill criteria frozen). Pilot numbers are never paper results.
Data: 10,000 MIMIC-IV development patients (first adult ICU stay); pilot-train = 2008-2016, pseudo-external = 2017-2022.

| H | Result | Verdict | Evidence |
|---|---|---|---|
| H1 cohort counts | ICU stays 94,458 and patients 65,366 match MIMIC-IV v3.1; own suspicion -0.02% vs mimic-code; own Sepsis-3 explained vs exact port (BigQuery sepsis3 table built before its inputs) | PASS (Sepsis-3 part: probable explanation) | results/pilot/h1_*.csv; code/concepts/mapping_log.csv |
| H2 leakage audit | strict rows 0 violations; 3/3 planted real leaks caught; canary AUROC 0.869 strict vs 0.904 leaky | PASS | results/pilot/h2_real.csv |
| H5 computability (MIMIC-IV) | all 128 cohort x endpoint pipelines computable; cohort size 668-4,179 | PASS for MIMIC-IV (other DBs pending access) | results/pilot/pipeline_cohorts.csv |
| H3 verdict instability | see below | UNCLEAR (floor effect) | results/pilot/h3_summary.csv, h3_pipeline_verdicts.csv |
| H3b, H4, H6 | not yet run | - | - |

## H3 detail (B = 500 joint bootstrap replicates, 512 pipeline x model fits)
- Verdicts: Acceptable 0, Unacceptable 387, Indeterminate 125. LightGBM: 256/256 Unacceptable. LR: 131 U, 125 I.
- Excess instability (between-pipeline minus within-pipeline bootstrap disagreement): 0.004, 90% interval -0.055 to
  0.150. GO rule (interval above 0) not met; NO-GO rule (interval includes 0 AND upper < 0.05) not met -> UNCLEAR.
- Why: a floor effect. Without local recalibration almost every model fails the calibration criteria on the
  temporally shifted set (median calibration slope 0.62, range 0.34-0.84; median O:E 1.32). When nearly all
  verdicts are "Unacceptable", flips cannot occur, so the endpoint cannot show instability in either direction.
  Untuned LightGBM (pre-specified fixed hyperparameters) is the most overfitted (slope lowest).
- Indeterminate share differs strongly by endpoint (hospital death 38/256 vs ICU death 87/256 among all fits),
  so endpoint choice already changes conclusions descriptively.

## Design implication (for the team, before Stage 3; not applied to this pilot)
The verdict as specified mostly measures "uncalibrated models fail calibration after transport", which is already
known. Options to decide with the user (no re-running of H3 to make it pass):
1. Evaluate the verdict after a pre-specified local intercept+slope recalibration on a separate adaptation split
   of each external set (the realistic deployment question), keeping the uncalibrated verdict as secondary.
2. Keep the verdict as is and run H3b (learning curve) as planned.
Per the frozen rules, the next pre-specified step is H3b.

## H3-R (Amendment 1: verdict after local recalibration), B = 500, 512 fits - 26 Nov 2026
- Verdicts: Acceptable 0, Unacceptable 57, Indeterminate 455 (89%). Recalibration removed the floor (median slope
  0.98, median O:E 1.10) but the evaluation halves are small (median 695 stays, 56 deaths), so the 90% intervals are
  too wide to call "Acceptable" -> an indeterminacy ceiling.
- Excess instability 0.024 (90% -0.218 to 0.196). GO not met (interval includes 0; 0% Acceptable); NO-GO not met
  (upper 0.196 > 0.05) -> UNCLEAR.
- H3b rule check: interval width at the full pilot size (10,000) is 0.41 > 0.10 -> by the frozen rule the answer is
  "unclear: keep the verdict endpoint, decide on the full development data in Stage 4 (no re-tuning)". Running the
  2k/5k points cannot change this outcome, so they are not needed for the decision (can be run for the record).
- Consequence: precision, not the idea, is the binding constraint. H4 (precision at the real external sample
  sizes) now decides whether the 4-criterion verdict is feasible or whether net benefit must leave the verdict.

## H4 precision at external sizes (26 Nov 2026; code/pilot/h4.py; results/pilot/h4_precision.csv)
Recalibrated verdict, 32 random pipelines x 2 models, B = 200, target evaluation sizes from published counts (assumed).
| DB (assumed eval n) | Indeterminate, 4 criteria | Acceptable | Indeterminate, no net benefit |
|---|---|---|---|
| Zigong (700) | 81% | 0% | 81% |
| AmsterdamUMCdb (1,300) | 78% | 0% | 78% |
| HiRID (1,600) | 73% | 2% | 73% |
| SICdb (2,500) | 61% | 9% | 61% |
| eICU (14,000) | 33% | 20% | 33% |
- GO rule (Indeterminate <= 70% in >= 3 of HiRID, SICdb, AmsterdamUMCdb, Zigong): met in 1 of 4 -> NO-GO.
- The pre-specified remedy (drop net benefit from the verdict) does not help: identical shares, so net benefit is not
  the binding criterion; calibration precision (slope/ICI) is.
- Conclusion: with the planned databases the 3-valued verdict is informative only in large sets (eICU, SICdb, full
  MIMIC-IV development data). A design decision is needed before Stage 3 (see PROJECT_STATE.md).

## H6 GRU cost (26 Nov 2026; code/pilot/h6.py; results/pilot/h6_cost.csv)
200-patient dry run on the PC CPU (GRU hidden 64, 48 hourly bins, 20 concepts + masks): 0.33 s per epoch per 1,000
stays. Extrapolated for the secondary module (assumptions: 30,000 stays, 30 epochs, 32 fits): ~2.7 CPU hours in
total (L4 0.1-0.5 h, ~$0.1-0.5). GO (<= 70 L4 hours). Decision: run the GRU module on the PC CPU; no cloud GPU needed.
Torch 2.15.0+cpu added to the venv.
