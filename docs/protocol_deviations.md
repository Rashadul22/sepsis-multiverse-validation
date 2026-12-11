# Deviations from the frozen protocol (v1, 26 Nov 2026)

Each deviation is reported in the paper (Methods, "Deviations from protocol") with its reason.

| # | Date found | Protocol text | What was done | Reason | Impact |
|---|---|---|---|---|---|
| D1 | 27 Nov 2026 | Section 3: predictors = 20 physiological concepts "; age and sex" | The 512 frozen models (Stage 4) use only the 20 physiological concepts (min/max/mean/last; + indicators for T2), no age or sex | The feature builder (code/pilot/h3.py `features`) used in the pilot was reused unchanged in Stage 4; age and sex were never added. Found when writing the Stage 5 script, before any test or external outcome was read | Models were frozen and are NOT retrained (train-once rule). Expected effect: somewhat lower discrimination than with age; no effect on the multiverse comparison because all pipelines share the same predictor set. Age and sex are still used for subgroups |
| D2 | 27 Nov 2026 | Section 7: 50/50 split by hash of stay id | Halves are formed by alternating ranks of md5('20261125-<stay_id>') within hospital (eICU) or within the set, giving exactly 50/50 | Exact balance; within-hospital stratification for eICU as the protocol requires | None on the estimand |

## A1 (27 Nov 2026) evaluate_ts.py skips not-computable pipelines
After the MIMIC-IV locked test was scored and before any external set was scored, evaluate_ts.py was amended to skip pipelines that have no cohort file (protocol: 'not computable', e.g. abx_culture in Zigong, which has no culture table). No change for sets where all pipelines exist. New hash appended to the freeze log. 32 stale abx_culture files from a failed first Zigong cohort run (before the not-computable rule) were moved to data/zigong/_old_20261127_stale_abx_culture/ and are not scored.

## D3 (27 Nov 2026) P1 analysis details fixed at analysis time
- Primary P1 set = common support (F1 = abx_only), because abx_culture is not computable in eICU and Zigong; all-rows analysis kept as sensitivity. Effect coding, database x pipeline two-way interactions, log O:E. Defined in code/analysis/p1_shapley.py before its first run.
- POST HOC: sensitivity without Zigong, because Zigong bootstrap replicates with zero deaths in small pipelines make O:E/ICI/AUROC non-finite (only 634-836 of 1,000 replicates usable with Zigong).
- Not yet done: crossed multilevel meta-regression with known variances (protocol section 8) and S1 verdict instability.

## D4 (27 Nov 2026) meta-regression method
The pre-specified crossed multilevel meta-regression with known sampling variances could not be fitted reliably: with independent bootstrap SEs, and again with the full within-database joint-bootstrap covariance, REML put every variance component at its bound and gave GLS estimates far from the data (the 384-dimensional covariance from 1,000 replicates is near-singular). Reported instead: OLS fixed effects (effect-coded factors, model, database) on the point estimates, with percentile 95% intervals from refitting in every joint replicate, plus a moment estimate of residual heterogeneity beyond sampling noise. POST HOC: the same without Zigong (extreme replicates make O:E intervals uninformative). Code: code/analysis/secondary.py.

## D5 (27 Nov 2026) surgical subgroup definition in MIMIC-IV
The frozen evaluate.py defines surgical in MIMIC-IV by first_careunit matching Surg|SICU|CVICU|Trauma|CSRU, which also matches the mixed 'Medical/Surgical Intensive Care Unit (MICU/SICU)'; hence 60.8% 'surgical' in the MIMIC-IV test vs 20-24% in eICU/Zigong (admission source / admitting department). Not re-scored (scoring is once). Reported as a limitation; Table 1 uses the same definition for consistency.

## A2 (27 Nov 2026) NWICU added as an external evaluation set (written BEFORE any NWICU data were opened)
NWICU v0.1.0 (Northwestern Medicine, Chicago; 2020-2022; PhysioNet Credentialed Health Data License 1.5.0; DOI 10.13026/s84w-1829) was not listed in protocol section 2; it became accessible on 27 Nov 2026 without contributor review. It is added under the same rules as every external set: eligibility check on counts (protocol s2), harmonisation rules written before scoring, frozen models, frozen evaluate.py / evaluate_ts.py, scored ONCE. Pipelines not computable (e.g. no microbiology table) are reported as not computable. All P1/S1/S3 analyses are re-run automatically; results with and without NWICU are both reported, and NWICU is labelled as added after registration. Rationale: an independent US health system and era (COVID period), no patient overlap with MIMIC-IV/eICU; it does not add a continent.

## A3 (29 Nov 2026) SICdb scored as registered, after the other sets (written BEFORE any SICdb data were downloaded or opened)
SICdb v1.0.8 (Salzburg, Austria; PhysioNet Contributor Review Health Data License 1.5.0; DOI 10.13026/8m72-6j83) is a registered external set (protocol s2, "access pending"); access was approved on 29 Nov 2026 for this project only. It is handled exactly like the other external sets: eligibility check on counts (protocol s2), harmonisation rules written in the extractor docstring before scoring, frozen models, frozen evaluate.py / evaluate_ts.py, scored ONCE, pipelines that are not computable reported as such. Disclosure: P1, S1, S3 and the meta-analysis were already computed and drafted without SICdb (MIMIC-IV test, eICU-CRD, NWICU, Zigong). After SICdb is scored, every analysis is re-run unchanged; the version WITH SICdb is reported as the registered primary analysis (SICdb was in the registered set and S1 lists it), and the four-database version that was seen first is reported as a sensitivity analysis. No analysis choice is changed after seeing SICdb results. Only the tables needed by the protocol are downloaded (cases, d_references, data_float_h, data_range, data_ref, laboratory, medication, unitlog: the full 2.2 GB set, which is small); no SICdb row-level data enter any chat. SICdb may not be used for any other project (the approval names this proposal only).

## A4 (10 Dec 2026) INSPIRE added as a candidate external set (written BEFORE any INSPIRE data were downloaded or opened)
INSPIRE v1.4.2 (Seoul National University Hospital, South Korea, 2011-2020; PhysioNet Korea Credentialed Health Data
License 1.0.0; DOI 10.13026/1eay-yc85) was not in the registered protocol. It was identified on 10 Dec 2026 in a
search for further public adult ICU databases and became
accessible the same day (DUA signed by the user; no contributor review). It is handled exactly like NWICU (A2): the
eligibility check of protocol s2 is done on counts BEFORE any outcome model is scored; if it fails, INSPIRE is
reported as "not eligible" and dropped. If eligible: harmonisation rules are written in the extractor docstring
before scoring; the frozen models and the frozen evaluate.py / evaluate_ts.py score it ONCE; pipelines that are not
computable are reported as such; all analyses are re-run; results with and without INSPIRE are both reported, and
INSPIRE is labelled as added after registration. INSPIRE contains only post-operative ICU admissions (ICU admission
within 24 h of surgery), so it is a surgical-ICU setting like SICdb; this is stated as a limitation. Deadline: if it
cannot be scored by 19 Dec 2026 the paper is submitted without it.
