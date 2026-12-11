# Stage 1 - Pilot plan (written BEFORE any pilot), 25 Nov 2026

Follows the project's pipeline rules. A pilot only decides whether the full
study is worth running and how to set it up; it is never a paper result. Kill criteria below are fixed now and will
not be moved after seeing pilot numbers.

## 0. Data used by the pilot (and what is never touched)
- MIMIC-IV v3.1 only. Patients are split once, by subject_id, seed 20261125: 80% DEVELOPMENT, 20% LOCKED TEST.
  The split file is hashed and logged; the locked test is never read until Stage 5.
- Pilot sample: 10,000 random DEVELOPMENT patients (seed 20261125), first eligible ICU stay each.
- Pseudo-external check inside development only: anchor_year_group 2008-2013 + 2014-2016 = pilot-train,
  2017-2019 + 2020-2022 = pilot-pseudo-external. (Temporal, same hospital: it tests whether the machinery can detect
  verdict flips, not the size of geographic flips.)
- No eICU, HiRID, SICdb, AmsterdamUMCdb or Zigong rows are used in Stage 2. Their only use now is schema and count
  checks (n per table), which return no outcomes.

## 1. Hypotheses, pilot tests and GO/NO-GO rules
| ID | Question | Pilot test | GO | NO-GO / action |
|---|---|---|---|---|
| H1 | Can the pipeline build correct cohorts? | Antibiotic-based Sepsis-3 cohort counts in full MIMIC-IV DEVELOPMENT (counts only) vs mimic-code `sepsis3` and YAIB/ricu numbers | every count within 5% of the reference, or the gap explained in code/concepts/mapping_log.csv | > 5% unexplained -> fix before anything else |
| H2 | Does the leakage audit work? | Plant 3 known leaks (discharge ICD feature, culture result before availability, SOFA window past t0) in a copy of the pilot features | audit flags 3/3; canary AUROC (charttime vs availability-time features) differs from legal set | any planted leak missed -> fix audit; no model runs until 3/3 |
| H3 | Is verdict instability detectable beyond noise? (core) | Full factorial of the pre-registered factors that are computable in MIMIC-IV, LR + LightGBM trained on pilot-train, scored on pilot-pseudo-external; 500 joint patient-level bootstrap replicates | excess instability (between-pipeline minus within-pipeline bootstrap disagreement) > 0 with its 90% interval above 0 | 90% interval includes 0 AND upper bound < 0.05 -> verdict-flip endpoint demoted to secondary; primary becomes variance decomposition of ICI/slope/net benefit (pre-specified fallback) |
| H3b | Is the pilot too small to judge H3? | Repeat H3 at 2,000 / 5,000 / 10,000 patients | trend stable or increasing | interval width at 10,000 > 0.10 -> "unclear": report, keep the verdict endpoint, decide on full development data in Stage 4 (no re-tuning) |
| H4 | Can the verdict be estimated at external sample sizes? | Riley-type precision for slope, O:E, ICI at the expected n and deaths of HiRID, SICdb, AmsterdamUMCdb, Zigong (from published counts, no data) + pilot indeterminate share | predicted Indeterminate share <= 70% in at least 3 external databases | > 70% in 3+ databases -> verdict uses fewer criteria (drop net benefit from the verdict, keep it as a reported metric); decided now, applied once |
| H5 | Are the missingness-indicator factor (T2) and all definition factors computable? | Run each factor level in the pilot; record "not computable" cells per database from schema checks | each primary factor computable in >= 3 of 5 core databases | factor computable in < 3 -> moves to a MIMIC-IV-only sensitivity analysis |
| H6 | Is the secondary GRU module affordable? | 200-patient dry run on the PC (CPU) for time per epoch; extrapolate L4 hours for the pre-specified pipeline subset | estimate <= 70 L4 hours and <= the remaining credit the user reports | > 70 h -> reduce the subset, or drop the module (reported as not run); any GPU job needs the user's yes |

Notes
- H3 counts a flip only between Acceptable and Unacceptable (3-valued verdict from bootstrap 90% intervals).
- Pilot margins (proposal, to be fixed with the team before Stage 3, not tuned on pilot results): slope 0.8-1.2,
  O:E 0.8-1.25, ICI <= 0.03, net benefit >= treat-all and treat-none at the pre-specified threshold(s).
- Factors are NOT dropped or added because of their pilot effect size (that would be a forking path). Only
  computability (H5) and precision (H4) can change the design.

## 2. Pilot factor set (from the skill; MIMIC-IV computable levels)
F1 infection evidence (antibiotic-only | antibiotic + culture), F2 prophylaxis rule (none | >= 72 h), F3 SOFA window
(-48/+24 | -24/+12 h), F4 baseline SOFA (0 | min previous 24 h), F5 missing SOFA/sedation (0 | >= 4 of 6),
L landmark (t0 = ICU admission + 24 h | Sepsis-3 onset + 24 h), E endpoint (hospital death | ICU death),
T2 missingness (ffill + mean | + indicators and time-since-last). Leakage arm (strict | permissive) is scored
separately as a demonstration, never mixed into H3. Full factorial = 256 pipelines x 2 models; pilot may use a
pre-specified half-fraction (128) if runtime > 8 h on the PC.

## 3. Outputs (all scripted; nothing done only in chat)
code/pilot/*.py -> results/pilot/ (counts, metrics, bootstrap summaries) + logs/ (date, command, input hashes, seed,
n, runtime) -> docs/pilot_results.md (each H: GO / NO-GO / unclear with intervals) and draft figures from
code/figures/. Only aggregates (n >= 10 per cell) are shown in chat.

## 4. Prerequisites (blocking)
1. BigQuery access: gcloud must be signed in with the DIU account linked to PhysioNet (still not done, 25 Nov).
2. Local Python environment with duckdb, polars, lightgbm, scikit-learn, google-cloud-bigquery (to set up).
3. Before H3: the user confirms the remaining Google Cloud credit (BigQuery cost is small but must be logged in
   docs/compute_log.md).

## STAGE 1 GATE: APPROVED (25 Nov 2026, user yes). Kill criteria above are frozen.

## AMENDMENT 1 (26 Nov 2026, user's decision after H3 = UNCLEAR; written BEFORE running H3-R)
Reason: H3 showed a floor effect (0 Acceptable verdicts without recalibration). Decision (user, 26 Nov): the primary
verdict of the main study is judged AFTER a pre-specified local recalibration; the uncalibrated verdict stays
secondary. H3 itself is not re-run or re-interpreted.
New pilot test H3-R (pre-specified now):
- Pseudo-external stays split once, deterministically, 50% adaptation / 50% evaluation (hash of stay_id with seed
  20261125; same split for every pipeline).
- Recalibration: logistic intercept + slope on logit(p), fitted on the adaptation half, applied to the evaluation
  half. Inside each joint bootstrap replicate (B = 500) the recalibration is refitted on the resampled adaptation
  half, so its uncertainty is included.
- Same criteria, margins and 3-valued verdict as H3; same excess-instability statistic.
- GO: excess instability > 0 with 90% interval above 0 AND at least 10% of fits Acceptable (floor removed).
- NO-GO: 90% interval includes 0 AND upper bound < 0.05 -> verdict-flip endpoint demoted; primary = variance
  decomposition of calibration/net-benefit metrics.
- Otherwise UNCLEAR -> H3b learning curve on the recalibrated verdict.

## AMENDMENT 2 (26 Nov 2026, user's decision after H4 = NO-GO)
Primary endpoint of the main study = variance decomposition of the continuous external metrics (recalibrated
calibration slope, O:E, ICI, net benefit; AUROC secondary) into pipeline factors vs database vs model class
(crossed multilevel meta-regression + Shapley R2, as in docs/knowledge/03). Validation-verdict instability (3-valued,
after local recalibration) becomes a SECONDARY endpoint, reported only in sets where it is estimable (eICU, SICdb,
MIMIC-IV development/test), with Indeterminate shares always shown.
