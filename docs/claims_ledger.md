# Claims ledger (generated 2026-12-11 by code/analysis/claims_ledger.py - do not edit by hand)

Every number used in the manuscript must appear here. Source files (sha256, first 12 hex):

- `logs/posthoc_ph6_zigong_20261211_031900.json` 15e0c696857a
- `results/analysis/eicu_hospital_pooled.csv` cf56e56c8943
- `results/analysis/eicu_hospital_tau_all.csv` b7c9bc3bb19e
- `results/analysis/meta_variance.csv` a30c3388ee61
- `results/analysis/p1_material.csv` 9018d00e3380
- `results/analysis/p1_shapley.csv` 6ffa48f566a3
- `results/analysis/posthoc_labels_verdicts.csv` 39ca1399fcb4
- `results/analysis/posthoc_lodo_shapley.csv` 72afc9bd0dbe
- `results/analysis/posthoc_mismatch.csv` 53da70e470f7
- `results/analysis/posthoc_nb_material.csv` e98b581cc306
- `results/analysis/posthoc_nb_thresholds.csv` 631bd49e061a
- `results/analysis/posthoc_ph10_baseline_dev.csv` 698def8d9f94
- `results/analysis/posthoc_ph10_baseline_eicu.csv` 7f7d41b882bc
- `results/analysis/posthoc_ph10_baseline_inspire.csv` 10aa0e49223a
- `results/analysis/posthoc_ph10_baseline_nwicu.csv` ac5962561edb
- `results/analysis/posthoc_ph10_baseline_sicdb.csv` 2c91f8202855
- `results/analysis/posthoc_ph10_baseline_zigong.csv` d6ac9d973a7c
- `results/analysis/posthoc_ph11_feature_drop.csv` eaec7548e0a4
- `results/analysis/posthoc_ph12_landmark_loss.csv` 6cb4edd43c1c
- `results/analysis/posthoc_ph13_snb.csv` aaa685f1ecf6
- `results/analysis/posthoc_ph5_summary.csv` 1bebd66c4cc9
- `results/analysis/posthoc_ph6_material.csv` 6fe8a3c6dcbe
- `results/analysis/posthoc_ph6_shapley.csv` 88b929e39af1
- `results/analysis/posthoc_ph6_zigong_metrics.csv` 908aa08dc8c2
- `results/analysis/posthoc_ph7_material.csv` 224844ce1d32
- `results/analysis/posthoc_ph7_snb.csv` c491ca1656e7
- `results/analysis/posthoc_ph8_verdict_gini.csv` 46946f9d8001
- `results/analysis/posthoc_ph9_reml_hksj.csv` a22999cebce3
- `results/analysis/s1_instability.csv` d78b311566e0
- `results/analysis/s3_cohorts.csv` 30d373ecac33
- `results/eicu/eval_metrics.csv` e323e828bd0e
- `results/eicu/eval_ts_metrics.csv` c029fe8fed80
- `results/eicu/pipeline_cohorts.csv` 7227760c47a2
- `results/inspire/eval_metrics.csv` fc0fff044946
- `results/inspire/eval_ts_metrics.csv` 7cc3afdd5cef
- `results/inspire/pipeline_cohorts.csv` 605714f2f732
- `results/nwicu/eval_metrics.csv` 1cda54b7b9d3
- `results/nwicu/eval_ts_metrics.csv` 4ff6f730bb57
- `results/nwicu/pipeline_cohorts.csv` dfe212500d31
- `results/sicdb/eval_metrics.csv` 2943f8afae04
- `results/sicdb/eval_ts_metrics.csv` c4b0a2d1c035
- `results/sicdb/pipeline_cohorts.csv` acea7fdeb1c0
- `results/test/eval_metrics.csv` ca1607d28e6f
- `results/test/eval_ts_metrics.csv` a4067b56b06f
- `results/test/pipeline_cohorts.csv` 54d653ec8857
- `results/zigong/eval_metrics.csv` 1955e1f93554
- `results/zigong/eval_ts_metrics.csv` d570ac5ad132
- `results/zigong/pipeline_cohorts.csv` 8252bf93a9ec

| Claim | Value | File | Selector |
|---|---|---|---|
| MIMIC-IV locked test: median recalibrated auroc, lgbm | 0.872 | `results/test/eval_metrics.csv` | median of auroc where model==lgbm |
| MIMIC-IV locked test: median recalibrated slope, lgbm | 0.957 | `results/test/eval_metrics.csv` | median of slope where model==lgbm |
| MIMIC-IV locked test: median recalibrated ici, lgbm | 0.013 | `results/test/eval_metrics.csv` | median of ici where model==lgbm |
| MIMIC-IV locked test: verdicts lgbm (A/I/U) | 92/164/0 | `results/test/eval_metrics.csv` | verdict3 counts where model==lgbm |
| MIMIC-IV locked test: median recalibrated auroc, lr | 0.856 | `results/test/eval_metrics.csv` | median of auroc where model==lr |
| MIMIC-IV locked test: median recalibrated slope, lr | 0.927 | `results/test/eval_metrics.csv` | median of slope where model==lr |
| MIMIC-IV locked test: median recalibrated ici, lr | 0.016 | `results/test/eval_metrics.csv` | median of ici where model==lr |
| MIMIC-IV locked test: verdicts lr (A/I/U) | 56/196/4 | `results/test/eval_metrics.csv` | verdict3 counts where model==lr |
| MIMIC-IV locked test: median recalibrated auroc, sofa | 0.720 | `results/test/eval_metrics.csv` | median of auroc where model==sofa |
| MIMIC-IV locked test: median recalibrated slope, sofa | 0.895 | `results/test/eval_metrics.csv` | median of slope where model==sofa |
| MIMIC-IV locked test: median recalibrated ici, sofa | 0.019 | `results/test/eval_metrics.csv` | median of ici where model==sofa |
| MIMIC-IV locked test: verdicts sofa (A/I/U) | 0/127/1 | `results/test/eval_metrics.csv` | verdict3 counts where model==sofa |
| MIMIC-IV locked test: median AUROC gru (time-series module) | 0.854 | `results/test/eval_ts_metrics.csv` | median auroc where model==gru |
| MIMIC-IV locked test: median AUROC lgbm_ts (time-series module) | 0.864 | `results/test/eval_ts_metrics.csv` | median auroc where model==lgbm_ts |
| MIMIC-IV locked test: computable pipelines | 128 | `results/test/pipeline_cohorts.csv` | rows with n > 0 |
| MIMIC-IV locked test: pipeline cohort size range | 862-5370 | `results/test/pipeline_cohorts.csv` | min-max of n where n > 0 |
| eICU: median recalibrated auroc, lgbm | 0.826 | `results/eicu/eval_metrics.csv` | median of auroc where model==lgbm |
| eICU: median recalibrated slope, lgbm | 0.969 | `results/eicu/eval_metrics.csv` | median of slope where model==lgbm |
| eICU: median recalibrated ici, lgbm | 0.006 | `results/eicu/eval_metrics.csv` | median of ici where model==lgbm |
| eICU: verdicts lgbm (A/I/U) | 128/0/0 | `results/eicu/eval_metrics.csv` | verdict3 counts where model==lgbm |
| eICU: median recalibrated auroc, lr | 0.811 | `results/eicu/eval_metrics.csv` | median of auroc where model==lr |
| eICU: median recalibrated slope, lr | 0.992 | `results/eicu/eval_metrics.csv` | median of slope where model==lr |
| eICU: median recalibrated ici, lr | 0.009 | `results/eicu/eval_metrics.csv` | median of ici where model==lr |
| eICU: verdicts lr (A/I/U) | 118/10/0 | `results/eicu/eval_metrics.csv` | verdict3 counts where model==lr |
| eICU: median recalibrated auroc, sofa | 0.728 | `results/eicu/eval_metrics.csv` | median of auroc where model==sofa |
| eICU: median recalibrated slope, sofa | 1.041 | `results/eicu/eval_metrics.csv` | median of slope where model==sofa |
| eICU: median recalibrated ici, sofa | 0.012 | `results/eicu/eval_metrics.csv` | median of ici where model==sofa |
| eICU: verdicts sofa (A/I/U) | 41/23/0 | `results/eicu/eval_metrics.csv` | verdict3 counts where model==sofa |
| eICU: median AUROC gru (time-series module) | 0.814 | `results/eicu/eval_ts_metrics.csv` | median auroc where model==gru |
| eICU: median AUROC lgbm_ts (time-series module) | 0.826 | `results/eicu/eval_ts_metrics.csv` | median auroc where model==lgbm_ts |
| eICU: computable pipelines | 64 | `results/eicu/pipeline_cohorts.csv` | rows with n > 0 |
| eICU: pipeline cohort size range | 6422-16491 | `results/eicu/pipeline_cohorts.csv` | min-max of n where n > 0 |
| NWICU: median recalibrated auroc, lgbm | 0.772 | `results/nwicu/eval_metrics.csv` | median of auroc where model==lgbm |
| NWICU: median recalibrated slope, lgbm | 0.879 | `results/nwicu/eval_metrics.csv` | median of slope where model==lgbm |
| NWICU: median recalibrated ici, lgbm | 0.019 | `results/nwicu/eval_metrics.csv` | median of ici where model==lgbm |
| NWICU: verdicts lgbm (A/I/U) | 6/122/0 | `results/nwicu/eval_metrics.csv` | verdict3 counts where model==lgbm |
| NWICU: median recalibrated auroc, lr | 0.742 | `results/nwicu/eval_metrics.csv` | median of auroc where model==lr |
| NWICU: median recalibrated slope, lr | 0.894 | `results/nwicu/eval_metrics.csv` | median of slope where model==lr |
| NWICU: median recalibrated ici, lr | 0.016 | `results/nwicu/eval_metrics.csv` | median of ici where model==lr |
| NWICU: verdicts lr (A/I/U) | 2/121/5 | `results/nwicu/eval_metrics.csv` | verdict3 counts where model==lr |
| NWICU: median recalibrated auroc, sofa | 0.674 | `results/nwicu/eval_metrics.csv` | median of auroc where model==sofa |
| NWICU: median recalibrated slope, sofa | 1.021 | `results/nwicu/eval_metrics.csv` | median of slope where model==sofa |
| NWICU: median recalibrated ici, sofa | 0.018 | `results/nwicu/eval_metrics.csv` | median of ici where model==sofa |
| NWICU: verdicts sofa (A/I/U) | 0/64/0 | `results/nwicu/eval_metrics.csv` | verdict3 counts where model==sofa |
| NWICU: median AUROC gru (time-series module) | 0.769 | `results/nwicu/eval_ts_metrics.csv` | median auroc where model==gru |
| NWICU: median AUROC lgbm_ts (time-series module) | 0.798 | `results/nwicu/eval_ts_metrics.csv` | median auroc where model==lgbm_ts |
| NWICU: computable pipelines | 64 | `results/nwicu/pipeline_cohorts.csv` | rows with n > 0 |
| NWICU: pipeline cohort size range | 1338-4090 | `results/nwicu/pipeline_cohorts.csv` | min-max of n where n > 0 |
| Zigong: median recalibrated auroc, lgbm | 0.738 | `results/zigong/eval_metrics.csv` | median of auroc where model==lgbm |
| Zigong: median recalibrated slope, lgbm | 1.055 | `results/zigong/eval_metrics.csv` | median of slope where model==lgbm |
| Zigong: median recalibrated ici, lgbm | 0.017 | `results/zigong/eval_metrics.csv` | median of ici where model==lgbm |
| Zigong: verdicts lgbm (A/I/U) | 0/126/2 | `results/zigong/eval_metrics.csv` | verdict3 counts where model==lgbm |
| Zigong: median recalibrated auroc, lr | 0.737 | `results/zigong/eval_metrics.csv` | median of auroc where model==lr |
| Zigong: median recalibrated slope, lr | 1.050 | `results/zigong/eval_metrics.csv` | median of slope where model==lr |
| Zigong: median recalibrated ici, lr | 0.016 | `results/zigong/eval_metrics.csv` | median of ici where model==lr |
| Zigong: verdicts lr (A/I/U) | 0/128/0 | `results/zigong/eval_metrics.csv` | verdict3 counts where model==lr |
| Zigong: median recalibrated auroc, sofa | 0.712 | `results/zigong/eval_metrics.csv` | median of auroc where model==sofa |
| Zigong: median recalibrated slope, sofa | 1.139 | `results/zigong/eval_metrics.csv` | median of slope where model==sofa |
| Zigong: median recalibrated ici, sofa | 0.013 | `results/zigong/eval_metrics.csv` | median of ici where model==sofa |
| Zigong: verdicts sofa (A/I/U) | 0/64/0 | `results/zigong/eval_metrics.csv` | verdict3 counts where model==sofa |
| Zigong: median AUROC gru (time-series module) | 0.725 | `results/zigong/eval_ts_metrics.csv` | median auroc where model==gru |
| Zigong: median AUROC lgbm_ts (time-series module) | 0.704 | `results/zigong/eval_ts_metrics.csv` | median auroc where model==lgbm_ts |
| Zigong: computable pipelines | 64 | `results/zigong/pipeline_cohorts.csv` | rows with n > 0 |
| Zigong: pipeline cohort size range | 173-1792 | `results/zigong/pipeline_cohorts.csv` | min-max of n where n > 0 |
| SICdb: median recalibrated auroc, lgbm | 0.834 | `results/sicdb/eval_metrics.csv` | median of auroc where model==lgbm |
| SICdb: median recalibrated slope, lgbm | 1.002 | `results/sicdb/eval_metrics.csv` | median of slope where model==lgbm |
| SICdb: median recalibrated ici, lgbm | 0.014 | `results/sicdb/eval_metrics.csv` | median of ici where model==lgbm |
| SICdb: verdicts lgbm (A/I/U) | 35/93/0 | `results/sicdb/eval_metrics.csv` | verdict3 counts where model==lgbm |
| SICdb: median recalibrated auroc, lr | 0.795 | `results/sicdb/eval_metrics.csv` | median of auroc where model==lr |
| SICdb: median recalibrated slope, lr | 1.027 | `results/sicdb/eval_metrics.csv` | median of slope where model==lr |
| SICdb: median recalibrated ici, lr | 0.012 | `results/sicdb/eval_metrics.csv` | median of ici where model==lr |
| SICdb: verdicts lr (A/I/U) | 32/96/0 | `results/sicdb/eval_metrics.csv` | verdict3 counts where model==lr |
| SICdb: median recalibrated auroc, sofa | 0.730 | `results/sicdb/eval_metrics.csv` | median of auroc where model==sofa |
| SICdb: median recalibrated slope, sofa | 0.949 | `results/sicdb/eval_metrics.csv` | median of slope where model==sofa |
| SICdb: median recalibrated ici, sofa | 0.016 | `results/sicdb/eval_metrics.csv` | median of ici where model==sofa |
| SICdb: verdicts sofa (A/I/U) | 8/56/0 | `results/sicdb/eval_metrics.csv` | verdict3 counts where model==sofa |
| SICdb: median AUROC gru (time-series module) | 0.808 | `results/sicdb/eval_ts_metrics.csv` | median auroc where model==gru |
| SICdb: median AUROC lgbm_ts (time-series module) | 0.822 | `results/sicdb/eval_ts_metrics.csv` | median auroc where model==lgbm_ts |
| SICdb: computable pipelines | 64 | `results/sicdb/pipeline_cohorts.csv` | rows with n > 0 |
| SICdb: pipeline cohort size range | 1778-7641 | `results/sicdb/pipeline_cohorts.csv` | min-max of n where n > 0 |
| INSPIRE: median recalibrated auroc, lgbm | 0.873 | `results/inspire/eval_metrics.csv` | median of auroc where model==lgbm |
| INSPIRE: median recalibrated slope, lgbm | 1.287 | `results/inspire/eval_metrics.csv` | median of slope where model==lgbm |
| INSPIRE: median recalibrated ici, lgbm | 0.008 | `results/inspire/eval_metrics.csv` | median of ici where model==lgbm |
| INSPIRE: verdicts lgbm (A/I/U) | 0/124/4 | `results/inspire/eval_metrics.csv` | verdict3 counts where model==lgbm |
| INSPIRE: median recalibrated auroc, lr | 0.836 | `results/inspire/eval_metrics.csv` | median of auroc where model==lr |
| INSPIRE: median recalibrated slope, lr | 1.223 | `results/inspire/eval_metrics.csv` | median of slope where model==lr |
| INSPIRE: median recalibrated ici, lr | 0.007 | `results/inspire/eval_metrics.csv` | median of ici where model==lr |
| INSPIRE: verdicts lr (A/I/U) | 0/122/6 | `results/inspire/eval_metrics.csv` | verdict3 counts where model==lr |
| INSPIRE: median recalibrated auroc, sofa | 0.732 | `results/inspire/eval_metrics.csv` | median of auroc where model==sofa |
| INSPIRE: median recalibrated slope, sofa | 1.196 | `results/inspire/eval_metrics.csv` | median of slope where model==sofa |
| INSPIRE: median recalibrated ici, sofa | 0.005 | `results/inspire/eval_metrics.csv` | median of ici where model==sofa |
| INSPIRE: verdicts sofa (A/I/U) | 0/64/0 | `results/inspire/eval_metrics.csv` | verdict3 counts where model==sofa |
| INSPIRE: median AUROC gru (time-series module) | 0.782 | `results/inspire/eval_ts_metrics.csv` | median auroc where model==gru |
| INSPIRE: median AUROC lgbm_ts (time-series module) | 0.772 | `results/inspire/eval_ts_metrics.csv` | median auroc where model==lgbm_ts |
| INSPIRE: computable pipelines | 64 | `results/inspire/pipeline_cohorts.csv` | rows with n > 0 |
| INSPIRE: pipeline cohort size range | 3300-6614 | `results/inspire/pipeline_cohorts.csv` | min-max of n where n > 0 |
| P1 Shapley R2 [common_support] slope: pipeline | 0.005 [0.001, 0.024] | `results/analysis/p1_shapley.csv` | scope==common_support, kind==recal, analysis==joint, metric==slope, group==pipeline |
| P1 Shapley R2 [common_support] slope: database | 0.005 [0.000, 0.128] | `results/analysis/p1_shapley.csv` | scope==common_support, kind==recal, analysis==joint, metric==slope, group==database |
| P1 Shapley R2 [common_support] slope: model | 0.000 [0.000, 0.005] | `results/analysis/p1_shapley.csv` | scope==common_support, kind==recal, analysis==joint, metric==slope, group==model |
| P1 Shapley R2 [common_support] slope: db_x_pipeline | 0.018 [0.007, 0.134] | `results/analysis/p1_shapley.csv` | scope==common_support, kind==recal, analysis==joint, metric==slope, group==db_x_pipeline |
| P1 Shapley R2 [common_support] slope: residual | 0.972 [0.722, 0.988] | `results/analysis/p1_shapley.csv` | scope==common_support, kind==recal, analysis==joint, metric==slope, group==residual |
| P1 Shapley R2 [common_support] oe: pipeline | 0.051 [0.010, 0.142] | `results/analysis/p1_shapley.csv` | scope==common_support, kind==recal, analysis==joint, metric==oe, group==pipeline |
| P1 Shapley R2 [common_support] oe: database | 0.315 [0.026, 0.645] | `results/analysis/p1_shapley.csv` | scope==common_support, kind==recal, analysis==joint, metric==oe, group==database |
| P1 Shapley R2 [common_support] oe: model | 0.001 [0.000, 0.004] | `results/analysis/p1_shapley.csv` | scope==common_support, kind==recal, analysis==joint, metric==oe, group==model |
| P1 Shapley R2 [common_support] oe: db_x_pipeline | 0.379 [0.083, 0.553] | `results/analysis/p1_shapley.csv` | scope==common_support, kind==recal, analysis==joint, metric==oe, group==db_x_pipeline |
| P1 Shapley R2 [common_support] oe: residual | 0.254 [0.099, 0.817] | `results/analysis/p1_shapley.csv` | scope==common_support, kind==recal, analysis==joint, metric==oe, group==residual |
| P1 Shapley R2 [common_support] ici: pipeline | 0.105 [0.047, 0.203] | `results/analysis/p1_shapley.csv` | scope==common_support, kind==recal, analysis==joint, metric==ici, group==pipeline |
| P1 Shapley R2 [common_support] ici: database | 0.266 [0.198, 0.564] | `results/analysis/p1_shapley.csv` | scope==common_support, kind==recal, analysis==joint, metric==ici, group==database |
| P1 Shapley R2 [common_support] ici: model | 0.003 [0.000, 0.016] | `results/analysis/p1_shapley.csv` | scope==common_support, kind==recal, analysis==joint, metric==ici, group==model |
| P1 Shapley R2 [common_support] ici: db_x_pipeline | 0.234 [0.119, 0.334] | `results/analysis/p1_shapley.csv` | scope==common_support, kind==recal, analysis==joint, metric==ici, group==db_x_pipeline |
| P1 Shapley R2 [common_support] ici: residual | 0.392 [0.181, 0.424] | `results/analysis/p1_shapley.csv` | scope==common_support, kind==recal, analysis==joint, metric==ici, group==residual |
| P1 Shapley R2 [common_support] dnb: pipeline | 0.108 [0.073, 0.144] | `results/analysis/p1_shapley.csv` | scope==common_support, kind==recal, analysis==joint, metric==dnb, group==pipeline |
| P1 Shapley R2 [common_support] dnb: database | 0.773 [0.669, 0.815] | `results/analysis/p1_shapley.csv` | scope==common_support, kind==recal, analysis==joint, metric==dnb, group==database |
| P1 Shapley R2 [common_support] dnb: model | 0.006 [0.002, 0.012] | `results/analysis/p1_shapley.csv` | scope==common_support, kind==recal, analysis==joint, metric==dnb, group==model |
| P1 Shapley R2 [common_support] dnb: db_x_pipeline | 0.067 [0.054, 0.103] | `results/analysis/p1_shapley.csv` | scope==common_support, kind==recal, analysis==joint, metric==dnb, group==db_x_pipeline |
| P1 Shapley R2 [common_support] dnb: residual | 0.047 [0.042, 0.095] | `results/analysis/p1_shapley.csv` | scope==common_support, kind==recal, analysis==joint, metric==dnb, group==residual |
| P1 Shapley R2 [common_support] auroc: pipeline | 0.084 [0.042, 0.111] | `results/analysis/p1_shapley.csv` | scope==common_support, kind==recal, analysis==joint, metric==auroc, group==pipeline |
| P1 Shapley R2 [common_support] auroc: database | 0.401 [0.227, 0.539] | `results/analysis/p1_shapley.csv` | scope==common_support, kind==recal, analysis==joint, metric==auroc, group==database |
| P1 Shapley R2 [common_support] auroc: model | 0.009 [0.002, 0.014] | `results/analysis/p1_shapley.csv` | scope==common_support, kind==recal, analysis==joint, metric==auroc, group==model |
| P1 Shapley R2 [common_support] auroc: db_x_pipeline | 0.268 [0.177, 0.375] | `results/analysis/p1_shapley.csv` | scope==common_support, kind==recal, analysis==joint, metric==auroc, group==db_x_pipeline |
| P1 Shapley R2 [common_support] auroc: residual | 0.239 [0.173, 0.370] | `results/analysis/p1_shapley.csv` | scope==common_support, kind==recal, analysis==joint, metric==auroc, group==residual |
| P1 Shapley R2 [common_support_no_zigong] slope: pipeline | 0.050 [0.010, 0.148] | `results/analysis/p1_shapley.csv` | scope==common_support_no_zigong, kind==recal, analysis==joint, metric==slope, group==pipeline |
| P1 Shapley R2 [common_support_no_zigong] slope: database | 0.657 [0.099, 0.737] | `results/analysis/p1_shapley.csv` | scope==common_support_no_zigong, kind==recal, analysis==joint, metric==slope, group==database |
| P1 Shapley R2 [common_support_no_zigong] slope: model | 0.000 [0.000, 0.017] | `results/analysis/p1_shapley.csv` | scope==common_support_no_zigong, kind==recal, analysis==joint, metric==slope, group==model |
| P1 Shapley R2 [common_support_no_zigong] slope: db_x_pipeline | 0.082 [0.046, 0.300] | `results/analysis/p1_shapley.csv` | scope==common_support_no_zigong, kind==recal, analysis==joint, metric==slope, group==db_x_pipeline |
| P1 Shapley R2 [common_support_no_zigong] slope: residual | 0.211 [0.144, 0.695] | `results/analysis/p1_shapley.csv` | scope==common_support_no_zigong, kind==recal, analysis==joint, metric==slope, group==residual |
| P1 Shapley R2 [common_support_no_zigong] oe: pipeline | 0.143 [0.019, 0.236] | `results/analysis/p1_shapley.csv` | scope==common_support_no_zigong, kind==recal, analysis==joint, metric==oe, group==pipeline |
| P1 Shapley R2 [common_support_no_zigong] oe: database | 0.326 [0.089, 0.719] | `results/analysis/p1_shapley.csv` | scope==common_support_no_zigong, kind==recal, analysis==joint, metric==oe, group==database |
| P1 Shapley R2 [common_support_no_zigong] oe: model | 0.000 [0.000, 0.006] | `results/analysis/p1_shapley.csv` | scope==common_support_no_zigong, kind==recal, analysis==joint, metric==oe, group==model |
| P1 Shapley R2 [common_support_no_zigong] oe: db_x_pipeline | 0.442 [0.151, 0.596] | `results/analysis/p1_shapley.csv` | scope==common_support_no_zigong, kind==recal, analysis==joint, metric==oe, group==db_x_pipeline |
| P1 Shapley R2 [common_support_no_zigong] oe: residual | 0.088 [0.041, 0.300] | `results/analysis/p1_shapley.csv` | scope==common_support_no_zigong, kind==recal, analysis==joint, metric==oe, group==residual |
| P1 Shapley R2 [common_support_no_zigong] ici: pipeline | 0.120 [0.042, 0.243] | `results/analysis/p1_shapley.csv` | scope==common_support_no_zigong, kind==recal, analysis==joint, metric==ici, group==pipeline |
| P1 Shapley R2 [common_support_no_zigong] ici: database | 0.295 [0.165, 0.615] | `results/analysis/p1_shapley.csv` | scope==common_support_no_zigong, kind==recal, analysis==joint, metric==ici, group==database |
| P1 Shapley R2 [common_support_no_zigong] ici: model | 0.002 [0.000, 0.025] | `results/analysis/p1_shapley.csv` | scope==common_support_no_zigong, kind==recal, analysis==joint, metric==ici, group==model |
| P1 Shapley R2 [common_support_no_zigong] ici: db_x_pipeline | 0.234 [0.099, 0.310] | `results/analysis/p1_shapley.csv` | scope==common_support_no_zigong, kind==recal, analysis==joint, metric==ici, group==db_x_pipeline |
| P1 Shapley R2 [common_support_no_zigong] ici: residual | 0.349 [0.156, 0.453] | `results/analysis/p1_shapley.csv` | scope==common_support_no_zigong, kind==recal, analysis==joint, metric==ici, group==residual |
| P1 Shapley R2 [common_support_no_zigong] dnb: pipeline | 0.179 [0.115, 0.242] | `results/analysis/p1_shapley.csv` | scope==common_support_no_zigong, kind==recal, analysis==joint, metric==dnb, group==pipeline |
| P1 Shapley R2 [common_support_no_zigong] dnb: database | 0.689 [0.561, 0.763] | `results/analysis/p1_shapley.csv` | scope==common_support_no_zigong, kind==recal, analysis==joint, metric==dnb, group==database |
| P1 Shapley R2 [common_support_no_zigong] dnb: model | 0.010 [0.004, 0.018] | `results/analysis/p1_shapley.csv` | scope==common_support_no_zigong, kind==recal, analysis==joint, metric==dnb, group==model |
| P1 Shapley R2 [common_support_no_zigong] dnb: db_x_pipeline | 0.061 [0.048, 0.104] | `results/analysis/p1_shapley.csv` | scope==common_support_no_zigong, kind==recal, analysis==joint, metric==dnb, group==db_x_pipeline |
| P1 Shapley R2 [common_support_no_zigong] dnb: residual | 0.061 [0.051, 0.112] | `results/analysis/p1_shapley.csv` | scope==common_support_no_zigong, kind==recal, analysis==joint, metric==dnb, group==residual |
| P1 Shapley R2 [common_support_no_zigong] auroc: pipeline | 0.125 [0.069, 0.174] | `results/analysis/p1_shapley.csv` | scope==common_support_no_zigong, kind==recal, analysis==joint, metric==auroc, group==pipeline |
| P1 Shapley R2 [common_support_no_zigong] auroc: database | 0.474 [0.301, 0.646] | `results/analysis/p1_shapley.csv` | scope==common_support_no_zigong, kind==recal, analysis==joint, metric==auroc, group==database |
| P1 Shapley R2 [common_support_no_zigong] auroc: model | 0.040 [0.021, 0.069] | `results/analysis/p1_shapley.csv` | scope==common_support_no_zigong, kind==recal, analysis==joint, metric==auroc, group==model |
| P1 Shapley R2 [common_support_no_zigong] auroc: db_x_pipeline | 0.299 [0.160, 0.431] | `results/analysis/p1_shapley.csv` | scope==common_support_no_zigong, kind==recal, analysis==joint, metric==auroc, group==db_x_pipeline |
| P1 Shapley R2 [common_support_no_zigong] auroc: residual | 0.061 [0.052, 0.126] | `results/analysis/p1_shapley.csv` | scope==common_support_no_zigong, kind==recal, analysis==joint, metric==auroc, group==residual |
| S2 Shapley R2 unrecalibrated [common_support] slope: pipeline | 0.070 [0.008, 0.092] | `results/analysis/p1_shapley.csv` | scope==common_support, kind==raw, analysis==joint, metric==slope, group==pipeline |
| S2 Shapley R2 unrecalibrated [common_support] slope: database | 0.393 [0.003, 0.516] | `results/analysis/p1_shapley.csv` | scope==common_support, kind==raw, analysis==joint, metric==slope, group==database |
| S2 Shapley R2 unrecalibrated [common_support] slope: model | 0.000 [0.000, 0.003] | `results/analysis/p1_shapley.csv` | scope==common_support, kind==raw, analysis==joint, metric==slope, group==model |
| S2 Shapley R2 unrecalibrated [common_support] slope: db_x_pipeline | 0.185 [0.040, 0.287] | `results/analysis/p1_shapley.csv` | scope==common_support, kind==raw, analysis==joint, metric==slope, group==db_x_pipeline |
| S2 Shapley R2 unrecalibrated [common_support] slope: residual | 0.353 [0.259, 0.945] | `results/analysis/p1_shapley.csv` | scope==common_support, kind==raw, analysis==joint, metric==slope, group==residual |
| S2 Shapley R2 unrecalibrated [common_support] oe: pipeline | 0.020 [0.013, 0.047] | `results/analysis/p1_shapley.csv` | scope==common_support, kind==raw, analysis==joint, metric==oe, group==pipeline |
| S2 Shapley R2 unrecalibrated [common_support] oe: database | 0.793 [0.702, 0.841] | `results/analysis/p1_shapley.csv` | scope==common_support, kind==raw, analysis==joint, metric==oe, group==database |
| S2 Shapley R2 unrecalibrated [common_support] oe: model | 0.001 [0.001, 0.002] | `results/analysis/p1_shapley.csv` | scope==common_support, kind==raw, analysis==joint, metric==oe, group==model |
| S2 Shapley R2 unrecalibrated [common_support] oe: db_x_pipeline | 0.085 [0.059, 0.136] | `results/analysis/p1_shapley.csv` | scope==common_support, kind==raw, analysis==joint, metric==oe, group==db_x_pipeline |
| S2 Shapley R2 unrecalibrated [common_support] oe: residual | 0.101 [0.076, 0.144] | `results/analysis/p1_shapley.csv` | scope==common_support, kind==raw, analysis==joint, metric==oe, group==residual |
| S2 Shapley R2 unrecalibrated [common_support] ici: pipeline | 0.021 [0.015, 0.033] | `results/analysis/p1_shapley.csv` | scope==common_support, kind==raw, analysis==joint, metric==ici, group==pipeline |
| S2 Shapley R2 unrecalibrated [common_support] ici: database | 0.735 [0.660, 0.779] | `results/analysis/p1_shapley.csv` | scope==common_support, kind==raw, analysis==joint, metric==ici, group==database |
| S2 Shapley R2 unrecalibrated [common_support] ici: model | 0.006 [0.003, 0.009] | `results/analysis/p1_shapley.csv` | scope==common_support, kind==raw, analysis==joint, metric==ici, group==model |
| S2 Shapley R2 unrecalibrated [common_support] ici: db_x_pipeline | 0.130 [0.100, 0.170] | `results/analysis/p1_shapley.csv` | scope==common_support, kind==raw, analysis==joint, metric==ici, group==db_x_pipeline |
| S2 Shapley R2 unrecalibrated [common_support] ici: residual | 0.109 [0.091, 0.149] | `results/analysis/p1_shapley.csv` | scope==common_support, kind==raw, analysis==joint, metric==ici, group==residual |
| S2 Shapley R2 unrecalibrated [common_support] dnb: pipeline | 0.034 [0.019, 0.061] | `results/analysis/p1_shapley.csv` | scope==common_support, kind==raw, analysis==joint, metric==dnb, group==pipeline |
| S2 Shapley R2 unrecalibrated [common_support] dnb: database | 0.820 [0.694, 0.849] | `results/analysis/p1_shapley.csv` | scope==common_support, kind==raw, analysis==joint, metric==dnb, group==database |
| S2 Shapley R2 unrecalibrated [common_support] dnb: model | 0.003 [0.001, 0.006] | `results/analysis/p1_shapley.csv` | scope==common_support, kind==raw, analysis==joint, metric==dnb, group==model |
| S2 Shapley R2 unrecalibrated [common_support] dnb: db_x_pipeline | 0.088 [0.068, 0.141] | `results/analysis/p1_shapley.csv` | scope==common_support, kind==raw, analysis==joint, metric==dnb, group==db_x_pipeline |
| S2 Shapley R2 unrecalibrated [common_support] dnb: residual | 0.055 [0.049, 0.113] | `results/analysis/p1_shapley.csv` | scope==common_support, kind==raw, analysis==joint, metric==dnb, group==residual |
| P1 material factor groups (pre-specified rule) | database | `results/analysis/p1_material.csv` | scope==common_support & material |
| S1 test all: D (3-valued); excess instability [90%] | 0.005; 0.074 [-0.113, 0.221] | `results/analysis/s1_instability.csv` | set==test, group==all |
| S1 test model=lgbm: D (3-valued); excess instability [90%] | 0.000; 0.060 [-0.127, 0.235] | `results/analysis/s1_instability.csv` | set==test, group==model=lgbm |
| S1 test model=lr: D (3-valued); excess instability [90%] | 0.007; 0.073 [-0.144, 0.204] | `results/analysis/s1_instability.csv` | set==test, group==model=lr |
| S1 test endpoint=hospital_death: D (3-valued); excess instability [90%] | 0.013; 0.123 [-0.060, 0.256] | `results/analysis/s1_instability.csv` | set==test, group==endpoint=hospital_death |
| S1 test endpoint=icu_death: D (3-valued); excess instability [90%] | 0.000; 0.004 [-0.214, 0.187] | `results/analysis/s1_instability.csv` | set==test, group==endpoint=icu_death |
| S1 eicu all: D (3-valued); excess instability [90%] | 0.000; 0.005 [-0.021, 0.076] | `results/analysis/s1_instability.csv` | set==eicu, group==all |
| S1 eicu model=lgbm: D (3-valued); excess instability [90%] | 0.000; -0.000 [-0.009, 0.037] | `results/analysis/s1_instability.csv` | set==eicu, group==model=lgbm |
| S1 eicu model=lr: D (3-valued); excess instability [90%] | 0.000; 0.009 [-0.033, 0.112] | `results/analysis/s1_instability.csv` | set==eicu, group==model=lr |
| S1 eicu endpoint=hospital_death: D (3-valued); excess instability [90%] | 0.000; 0.009 [-0.028, 0.116] | `results/analysis/s1_instability.csv` | set==eicu, group==endpoint=hospital_death |
| S1 eicu endpoint=icu_death: D (3-valued); excess instability [90%] | 0.000; -0.001 [-0.013, 0.062] | `results/analysis/s1_instability.csv` | set==eicu, group==endpoint=icu_death |
| S1 nwicu all: D (3-valued); excess instability [90%] | 0.001; 0.047 [-0.101, 0.119] | `results/analysis/s1_instability.csv` | set==nwicu, group==all |
| S1 nwicu model=lgbm: D (3-valued); excess instability [90%] | 0.000; 0.031 [-0.170, 0.122] | `results/analysis/s1_instability.csv` | set==nwicu, group==model=lgbm |
| S1 nwicu model=lr: D (3-valued); excess instability [90%] | 0.001; 0.041 [-0.110, 0.116] | `results/analysis/s1_instability.csv` | set==nwicu, group==model=lr |
| S1 nwicu endpoint=hospital_death: D (3-valued); excess instability [90%] | 0.004; 0.013 [-0.190, 0.151] | `results/analysis/s1_instability.csv` | set==nwicu, group==endpoint=hospital_death |
| S1 nwicu endpoint=icu_death: D (3-valued); excess instability [90%] | 0.000; -0.020 [-0.257, 0.085] | `results/analysis/s1_instability.csv` | set==nwicu, group==endpoint=icu_death |
| S1 sicdb all: D (3-valued); excess instability [90%] | 0.000; 0.069 [-0.109, 0.220] | `results/analysis/s1_instability.csv` | set==sicdb, group==all |
| S1 sicdb model=lgbm: D (3-valued); excess instability [90%] | 0.000; 0.039 [-0.176, 0.225] | `results/analysis/s1_instability.csv` | set==sicdb, group==model=lgbm |
| S1 sicdb model=lr: D (3-valued); excess instability [90%] | 0.000; 0.083 [-0.135, 0.219] | `results/analysis/s1_instability.csv` | set==sicdb, group==model=lr |
| S1 sicdb endpoint=hospital_death: D (3-valued); excess instability [90%] | 0.000; 0.041 [-0.201, 0.244] | `results/analysis/s1_instability.csv` | set==sicdb, group==endpoint=hospital_death |
| S1 sicdb endpoint=icu_death: D (3-valued); excess instability [90%] | 0.000; 0.042 [-0.182, 0.184] | `results/analysis/s1_instability.csv` | set==sicdb, group==endpoint=icu_death |
| S1 inspire all: D (3-valued); excess instability [90%] | 0.000; -0.025 [-0.308, 0.181] | `results/analysis/s1_instability.csv` | set==inspire, group==all |
| S1 inspire model=lgbm: D (3-valued); excess instability [90%] | 0.000; -0.031 [-0.297, 0.198] | `results/analysis/s1_instability.csv` | set==inspire, group==model=lgbm |
| S1 inspire model=lr: D (3-valued); excess instability [90%] | 0.000; -0.031 [-0.335, 0.163] | `results/analysis/s1_instability.csv` | set==inspire, group==model=lr |
| S1 inspire endpoint=hospital_death: D (3-valued); excess instability [90%] | 0.000; -0.099 [-0.348, 0.150] | `results/analysis/s1_instability.csv` | set==inspire, group==endpoint=hospital_death |
| S1 inspire endpoint=icu_death: D (3-valued); excess instability [90%] | 0.000; -0.036 [-0.285, 0.211] | `results/analysis/s1_instability.csv` | set==inspire, group==endpoint=icu_death |
| S3 test: mean Jaccard for factor f1 | 0.524 | `results/analysis/s3_cohorts.csv` | set==test, contrast==f1 |
| S3 test: mean Jaccard for factor f2 | 0.355 | `results/analysis/s3_cohorts.csv` | set==test, contrast==f2 |
| S3 test: mean Jaccard for factor f3 | 0.805 | `results/analysis/s3_cohorts.csv` | set==test, contrast==f3 |
| S3 test: mean Jaccard for factor f4 | 0.976 | `results/analysis/s3_cohorts.csv` | set==test, contrast==f4 |
| S3 test: mean Jaccard for factor f5 | 0.937 | `results/analysis/s3_cohorts.csv` | set==test, contrast==f5 |
| S3 test: mean Jaccard for factor landmark | 0.791 | `results/analysis/s3_cohorts.csv` | set==test, contrast==landmark |
| S3 eicu: mean Jaccard for factor f2 | 0.582 | `results/analysis/s3_cohorts.csv` | set==eicu, contrast==f2 |
| S3 eicu: mean Jaccard for factor f3 | 0.858 | `results/analysis/s3_cohorts.csv` | set==eicu, contrast==f3 |
| S3 eicu: mean Jaccard for factor f4 | 0.974 | `results/analysis/s3_cohorts.csv` | set==eicu, contrast==f4 |
| S3 eicu: mean Jaccard for factor f5 | 0.921 | `results/analysis/s3_cohorts.csv` | set==eicu, contrast==f5 |
| S3 eicu: mean Jaccard for factor landmark | 0.792 | `results/analysis/s3_cohorts.csv` | set==eicu, contrast==landmark |
| S3 nwicu: mean Jaccard for factor f2 | 0.747 | `results/analysis/s3_cohorts.csv` | set==nwicu, contrast==f2 |
| S3 nwicu: mean Jaccard for factor f3 | 0.819 | `results/analysis/s3_cohorts.csv` | set==nwicu, contrast==f3 |
| S3 nwicu: mean Jaccard for factor f4 | 0.957 | `results/analysis/s3_cohorts.csv` | set==nwicu, contrast==f4 |
| S3 nwicu: mean Jaccard for factor f5 | 0.701 | `results/analysis/s3_cohorts.csv` | set==nwicu, contrast==f5 |
| S3 nwicu: mean Jaccard for factor landmark | 0.732 | `results/analysis/s3_cohorts.csv` | set==nwicu, contrast==landmark |
| S3 zigong: mean Jaccard for factor f2 | 0.170 | `results/analysis/s3_cohorts.csv` | set==zigong, contrast==f2 |
| S3 zigong: mean Jaccard for factor f3 | 0.795 | `results/analysis/s3_cohorts.csv` | set==zigong, contrast==f3 |
| S3 zigong: mean Jaccard for factor f4 | 0.913 | `results/analysis/s3_cohorts.csv` | set==zigong, contrast==f4 |
| S3 zigong: mean Jaccard for factor f5 | 0.850 | `results/analysis/s3_cohorts.csv` | set==zigong, contrast==f5 |
| S3 zigong: mean Jaccard for factor landmark | 0.610 | `results/analysis/s3_cohorts.csv` | set==zigong, contrast==landmark |
| S3 sicdb: mean Jaccard for factor f2 | 0.341 | `results/analysis/s3_cohorts.csv` | set==sicdb, contrast==f2 |
| S3 sicdb: mean Jaccard for factor f3 | 0.962 | `results/analysis/s3_cohorts.csv` | set==sicdb, contrast==f3 |
| S3 sicdb: mean Jaccard for factor f4 | 0.984 | `results/analysis/s3_cohorts.csv` | set==sicdb, contrast==f4 |
| S3 sicdb: mean Jaccard for factor f5 | 0.972 | `results/analysis/s3_cohorts.csv` | set==sicdb, contrast==f5 |
| S3 sicdb: mean Jaccard for factor landmark | 0.528 | `results/analysis/s3_cohorts.csv` | set==sicdb, contrast==landmark |
| S3 inspire: mean Jaccard for factor f2 | 0.875 | `results/analysis/s3_cohorts.csv` | set==inspire, contrast==f2 |
| S3 inspire: mean Jaccard for factor f3 | 0.873 | `results/analysis/s3_cohorts.csv` | set==inspire, contrast==f3 |
| S3 inspire: mean Jaccard for factor f4 | 0.985 | `results/analysis/s3_cohorts.csv` | set==inspire, contrast==f4 |
| S3 inspire: mean Jaccard for factor f5 | 0.979 | `results/analysis/s3_cohorts.csv` | set==inspire, contrast==f5 |
| S3 inspire: mean Jaccard for factor landmark | 0.591 | `results/analysis/s3_cohorts.csv` | set==inspire, contrast==landmark |
| Meta [all] slope: heterogeneity beyond sampling noise | 0.00000 | `results/analysis/meta_variance.csv` | scope==all, metric==slope |
| Meta [all] log_oe: heterogeneity beyond sampling noise | 0.00000 | `results/analysis/meta_variance.csv` | scope==all, metric==log_oe |
| Meta [all] ici: heterogeneity beyond sampling noise | 0.00000 | `results/analysis/meta_variance.csv` | scope==all, metric==ici |
| Meta [all] dnb: heterogeneity beyond sampling noise | 0.00004 | `results/analysis/meta_variance.csv` | scope==all, metric==dnb |
| Meta [all] auroc: heterogeneity beyond sampling noise | 0.00299 | `results/analysis/meta_variance.csv` | scope==all, metric==auroc |
| Meta [without_zigong] slope: heterogeneity beyond sampling noise | 0.00000 | `results/analysis/meta_variance.csv` | scope==without_zigong, metric==slope |
| Meta [without_zigong] log_oe: heterogeneity beyond sampling noise | 0.00077 | `results/analysis/meta_variance.csv` | scope==without_zigong, metric==log_oe |
| Meta [without_zigong] ici: heterogeneity beyond sampling noise | 0.00001 | `results/analysis/meta_variance.csv` | scope==without_zigong, metric==ici |
| Meta [without_zigong] dnb: heterogeneity beyond sampling noise | 0.00004 | `results/analysis/meta_variance.csv` | scope==without_zigong, metric==dnb |
| Meta [without_zigong] auroc: heterogeneity beyond sampling noise | 0.00115 | `results/analysis/meta_variance.csv` | scope==without_zigong, metric==auroc |
| eICU hospitals (reference twin, lgbm) auroc: pooled [95% CI]; tau; 95% PI; k | 0.837 [0.818, 0.855]; tau 0.000; PI [0.818, 0.856]; k=32 | `results/analysis/eicu_hospital_pooled.csv` | model==lgbm, metric==auroc |
| eICU hospitals (reference twin, lgbm) log_oe: pooled [95% CI]; tau; 95% PI; k | 0.012 [-0.084, 0.107]; tau 0.180; PI [-0.369, 0.392]; k=32 | `results/analysis/eicu_hospital_pooled.csv` | model==lgbm, metric==log_oe |
| eICU hospitals (reference twin, lgbm) slope: pooled [95% CI]; tau; 95% PI; k | 1.024 [0.940, 1.108]; tau 0.073; PI [0.851, 1.197]; k=32 | `results/analysis/eicu_hospital_pooled.csv` | model==lgbm, metric==slope |
| eICU hospitals (reference twin, lr) auroc: pooled [95% CI]; tau; 95% PI; k | 0.828 [0.809, 0.847]; tau 0.004; PI [0.807, 0.849]; k=32 | `results/analysis/eicu_hospital_pooled.csv` | model==lr, metric==auroc |
| eICU hospitals (reference twin, lr) log_oe: pooled [95% CI]; tau; 95% PI; k | 0.005 [-0.103, 0.114]; tau 0.233; PI [-0.483, 0.494]; k=32 | `results/analysis/eicu_hospital_pooled.csv` | model==lr, metric==log_oe |
| eICU hospitals (reference twin, lr) slope: pooled [95% CI]; tau; 95% PI; k | 1.040 [0.934, 1.146]; tau 0.168; PI [0.678, 1.401]; k=32 | `results/analysis/eicu_hospital_pooled.csv` | model==lr, metric==slope |
| eICU lgbm auroc: median between-hospital tau vs between-pipeline SD | 0.000 vs 0.016 | `results/analysis/eicu_hospital_tau_all.csv` | model==lgbm, metric==auroc; median tau over fits |
| eICU lgbm log_oe: median between-hospital tau vs between-pipeline SD | 0.152 vs 0.022 | `results/analysis/eicu_hospital_tau_all.csv` | model==lgbm, metric==log_oe; median tau over fits |
| eICU lgbm slope: median between-hospital tau vs between-pipeline SD | 0.061 vs 0.035 | `results/analysis/eicu_hospital_tau_all.csv` | model==lgbm, metric==slope; median tau over fits |
| eICU lr auroc: median between-hospital tau vs between-pipeline SD | 0.019 vs 0.021 | `results/analysis/eicu_hospital_tau_all.csv` | model==lr, metric==auroc; median tau over fits |
| eICU lr log_oe: median between-hospital tau vs between-pipeline SD | 0.190 vs 0.019 | `results/analysis/eicu_hospital_tau_all.csv` | model==lr, metric==log_oe; median tau over fits |
| eICU lr slope: median between-hospital tau vs between-pipeline SD | 0.187 vs 0.049 | `results/analysis/eicu_hospital_tau_all.csv` | model==lr, metric==slope; median tau over fits |
| PH1: max |mismatched - matched AUROC| over 28 contrasts | 0.017 | `results/analysis/posthoc_mismatch.csv` | max abs(diff) where metric==auroc |
| PH1: E mismatch |delta log O:E| min-max | 0.36-0.39 | `results/analysis/posthoc_mismatch.csv` | factor==E, metric==log_oe, abs(diff) |
| PH1: E mismatch max delta ICI | 0.035 | `results/analysis/posthoc_mismatch.csv` | factor==E, metric==ici, max diff |
| PH1: F1 ref_to_alt lr auroc diff (lo95-hi95) | -0.00 (-0.01 to -0.00) | `results/analysis/posthoc_mismatch.csv` | factor==F1, direction==ref_to_alt, model==lr, metric==auroc |
| PH1: F1 ref_to_alt lr slope diff (lo95-hi95) | -0.02 (-0.03 to -0.01) | `results/analysis/posthoc_mismatch.csv` | factor==F1, direction==ref_to_alt, model==lr, metric==slope |
| PH1: F1 ref_to_alt lr log_oe diff (lo95-hi95) | 0.01 (0.01 to 0.01) | `results/analysis/posthoc_mismatch.csv` | factor==F1, direction==ref_to_alt, model==lr, metric==log_oe |
| PH1: F1 ref_to_alt lr ici diff (lo95-hi95) | -0.00 (-0.00 to -0.00) | `results/analysis/posthoc_mismatch.csv` | factor==F1, direction==ref_to_alt, model==lr, metric==ici |
| PH1: F1 ref_to_alt lgbm auroc diff (lo95-hi95) | -0.00 (-0.01 to -0.00) | `results/analysis/posthoc_mismatch.csv` | factor==F1, direction==ref_to_alt, model==lgbm, metric==auroc |
| PH1: F1 ref_to_alt lgbm slope diff (lo95-hi95) | -0.04 (-0.05 to -0.03) | `results/analysis/posthoc_mismatch.csv` | factor==F1, direction==ref_to_alt, model==lgbm, metric==slope |
| PH1: F1 ref_to_alt lgbm log_oe diff (lo95-hi95) | 0.02 (0.01 to 0.02) | `results/analysis/posthoc_mismatch.csv` | factor==F1, direction==ref_to_alt, model==lgbm, metric==log_oe |
| PH1: F1 ref_to_alt lgbm ici diff (lo95-hi95) | 0.00 (0.00 to 0.01) | `results/analysis/posthoc_mismatch.csv` | factor==F1, direction==ref_to_alt, model==lgbm, metric==ici |
| PH1: F1 alt_to_ref lr auroc diff (lo95-hi95) | -0.00 (-0.00 to 0.00) | `results/analysis/posthoc_mismatch.csv` | factor==F1, direction==alt_to_ref, model==lr, metric==auroc |
| PH1: F1 alt_to_ref lr slope diff (lo95-hi95) | 0.00 (-0.01 to 0.01) | `results/analysis/posthoc_mismatch.csv` | factor==F1, direction==alt_to_ref, model==lr, metric==slope |
| PH1: F1 alt_to_ref lr log_oe diff (lo95-hi95) | -0.00 (-0.01 to -0.00) | `results/analysis/posthoc_mismatch.csv` | factor==F1, direction==alt_to_ref, model==lr, metric==log_oe |
| PH1: F1 alt_to_ref lr ici diff (lo95-hi95) | 0.00 (0.00 to 0.00) | `results/analysis/posthoc_mismatch.csv` | factor==F1, direction==alt_to_ref, model==lr, metric==ici |
| PH1: F1 alt_to_ref lgbm auroc diff (lo95-hi95) | 0.00 (-0.00 to 0.00) | `results/analysis/posthoc_mismatch.csv` | factor==F1, direction==alt_to_ref, model==lgbm, metric==auroc |
| PH1: F1 alt_to_ref lgbm slope diff (lo95-hi95) | 0.03 (0.02 to 0.05) | `results/analysis/posthoc_mismatch.csv` | factor==F1, direction==alt_to_ref, model==lgbm, metric==slope |
| PH1: F1 alt_to_ref lgbm log_oe diff (lo95-hi95) | -0.01 (-0.02 to -0.01) | `results/analysis/posthoc_mismatch.csv` | factor==F1, direction==alt_to_ref, model==lgbm, metric==log_oe |
| PH1: F1 alt_to_ref lgbm ici diff (lo95-hi95) | -0.00 (-0.01 to -0.00) | `results/analysis/posthoc_mismatch.csv` | factor==F1, direction==alt_to_ref, model==lgbm, metric==ici |
| PH1: F2 ref_to_alt lr auroc diff (lo95-hi95) | 0.00 (-0.00 to 0.01) | `results/analysis/posthoc_mismatch.csv` | factor==F2, direction==ref_to_alt, model==lr, metric==auroc |
| PH1: F2 ref_to_alt lr slope diff (lo95-hi95) | 0.02 (0.00 to 0.04) | `results/analysis/posthoc_mismatch.csv` | factor==F2, direction==ref_to_alt, model==lr, metric==slope |
| PH1: F2 ref_to_alt lr log_oe diff (lo95-hi95) | -0.02 (-0.02 to -0.01) | `results/analysis/posthoc_mismatch.csv` | factor==F2, direction==ref_to_alt, model==lr, metric==log_oe |
| PH1: F2 ref_to_alt lr ici diff (lo95-hi95) | -0.00 (-0.00 to 0.00) | `results/analysis/posthoc_mismatch.csv` | factor==F2, direction==ref_to_alt, model==lr, metric==ici |
| PH1: F2 ref_to_alt lgbm auroc diff (lo95-hi95) | 0.01 (0.01 to 0.02) | `results/analysis/posthoc_mismatch.csv` | factor==F2, direction==ref_to_alt, model==lgbm, metric==auroc |
| PH1: F2 ref_to_alt lgbm slope diff (lo95-hi95) | 0.12 (0.10 to 0.14) | `results/analysis/posthoc_mismatch.csv` | factor==F2, direction==ref_to_alt, model==lgbm, metric==slope |
| PH1: F2 ref_to_alt lgbm log_oe diff (lo95-hi95) | -0.09 (-0.10 to -0.07) | `results/analysis/posthoc_mismatch.csv` | factor==F2, direction==ref_to_alt, model==lgbm, metric==log_oe |
| PH1: F2 ref_to_alt lgbm ici diff (lo95-hi95) | -0.01 (-0.01 to -0.01) | `results/analysis/posthoc_mismatch.csv` | factor==F2, direction==ref_to_alt, model==lgbm, metric==ici |
| PH1: F2 alt_to_ref lr auroc diff (lo95-hi95) | -0.01 (-0.01 to -0.00) | `results/analysis/posthoc_mismatch.csv` | factor==F2, direction==alt_to_ref, model==lr, metric==auroc |
| PH1: F2 alt_to_ref lr slope diff (lo95-hi95) | -0.04 (-0.05 to -0.03) | `results/analysis/posthoc_mismatch.csv` | factor==F2, direction==alt_to_ref, model==lr, metric==slope |
| PH1: F2 alt_to_ref lr log_oe diff (lo95-hi95) | 0.02 (0.02 to 0.03) | `results/analysis/posthoc_mismatch.csv` | factor==F2, direction==alt_to_ref, model==lr, metric==log_oe |
| PH1: F2 alt_to_ref lr ici diff (lo95-hi95) | -0.00 (-0.00 to 0.00) | `results/analysis/posthoc_mismatch.csv` | factor==F2, direction==alt_to_ref, model==lr, metric==ici |
| PH1: F2 alt_to_ref lgbm auroc diff (lo95-hi95) | -0.02 (-0.02 to -0.01) | `results/analysis/posthoc_mismatch.csv` | factor==F2, direction==alt_to_ref, model==lgbm, metric==auroc |
| PH1: F2 alt_to_ref lgbm slope diff (lo95-hi95) | -0.14 (-0.16 to -0.13) | `results/analysis/posthoc_mismatch.csv` | factor==F2, direction==alt_to_ref, model==lgbm, metric==slope |
| PH1: F2 alt_to_ref lgbm log_oe diff (lo95-hi95) | 0.09 (0.08 to 0.10) | `results/analysis/posthoc_mismatch.csv` | factor==F2, direction==alt_to_ref, model==lgbm, metric==log_oe |
| PH1: F2 alt_to_ref lgbm ici diff (lo95-hi95) | 0.01 (0.01 to 0.02) | `results/analysis/posthoc_mismatch.csv` | factor==F2, direction==alt_to_ref, model==lgbm, metric==ici |
| PH1: F3 ref_to_alt lr auroc diff (lo95-hi95) | -0.00 (-0.00 to 0.00) | `results/analysis/posthoc_mismatch.csv` | factor==F3, direction==ref_to_alt, model==lr, metric==auroc |
| PH1: F3 ref_to_alt lr slope diff (lo95-hi95) | -0.02 (-0.02 to -0.01) | `results/analysis/posthoc_mismatch.csv` | factor==F3, direction==ref_to_alt, model==lr, metric==slope |
| PH1: F3 ref_to_alt lr log_oe diff (lo95-hi95) | 0.01 (0.01 to 0.01) | `results/analysis/posthoc_mismatch.csv` | factor==F3, direction==ref_to_alt, model==lr, metric==log_oe |
| PH1: F3 ref_to_alt lr ici diff (lo95-hi95) | -0.00 (-0.00 to 0.00) | `results/analysis/posthoc_mismatch.csv` | factor==F3, direction==ref_to_alt, model==lr, metric==ici |
| PH1: F3 ref_to_alt lgbm auroc diff (lo95-hi95) | 0.00 (-0.00 to 0.00) | `results/analysis/posthoc_mismatch.csv` | factor==F3, direction==ref_to_alt, model==lgbm, metric==auroc |
| PH1: F3 ref_to_alt lgbm slope diff (lo95-hi95) | -0.00 (-0.01 to 0.01) | `results/analysis/posthoc_mismatch.csv` | factor==F3, direction==ref_to_alt, model==lgbm, metric==slope |
| PH1: F3 ref_to_alt lgbm log_oe diff (lo95-hi95) | -0.00 (-0.01 to 0.00) | `results/analysis/posthoc_mismatch.csv` | factor==F3, direction==ref_to_alt, model==lgbm, metric==log_oe |
| PH1: F3 ref_to_alt lgbm ici diff (lo95-hi95) | 0.00 (-0.00 to 0.00) | `results/analysis/posthoc_mismatch.csv` | factor==F3, direction==ref_to_alt, model==lgbm, metric==ici |
| PH1: F3 alt_to_ref lr auroc diff (lo95-hi95) | 0.00 (-0.00 to 0.00) | `results/analysis/posthoc_mismatch.csv` | factor==F3, direction==alt_to_ref, model==lr, metric==auroc |
| PH1: F3 alt_to_ref lr slope diff (lo95-hi95) | 0.02 (0.01 to 0.02) | `results/analysis/posthoc_mismatch.csv` | factor==F3, direction==alt_to_ref, model==lr, metric==slope |
| PH1: F3 alt_to_ref lr log_oe diff (lo95-hi95) | -0.01 (-0.01 to -0.01) | `results/analysis/posthoc_mismatch.csv` | factor==F3, direction==alt_to_ref, model==lr, metric==log_oe |
| PH1: F3 alt_to_ref lr ici diff (lo95-hi95) | 0.00 (-0.00 to 0.00) | `results/analysis/posthoc_mismatch.csv` | factor==F3, direction==alt_to_ref, model==lr, metric==ici |
| PH1: F3 alt_to_ref lgbm auroc diff (lo95-hi95) | -0.00 (-0.00 to 0.00) | `results/analysis/posthoc_mismatch.csv` | factor==F3, direction==alt_to_ref, model==lgbm, metric==auroc |
| PH1: F3 alt_to_ref lgbm slope diff (lo95-hi95) | 0.00 (-0.01 to 0.01) | `results/analysis/posthoc_mismatch.csv` | factor==F3, direction==alt_to_ref, model==lgbm, metric==slope |
| PH1: F3 alt_to_ref lgbm log_oe diff (lo95-hi95) | 0.00 (-0.00 to 0.01) | `results/analysis/posthoc_mismatch.csv` | factor==F3, direction==alt_to_ref, model==lgbm, metric==log_oe |
| PH1: F3 alt_to_ref lgbm ici diff (lo95-hi95) | -0.00 (-0.00 to 0.00) | `results/analysis/posthoc_mismatch.csv` | factor==F3, direction==alt_to_ref, model==lgbm, metric==ici |
| PH1: F4 ref_to_alt lr auroc diff (lo95-hi95) | -0.00 (-0.00 to 0.00) | `results/analysis/posthoc_mismatch.csv` | factor==F4, direction==ref_to_alt, model==lr, metric==auroc |
| PH1: F4 ref_to_alt lr slope diff (lo95-hi95) | -0.00 (-0.00 to -0.00) | `results/analysis/posthoc_mismatch.csv` | factor==F4, direction==ref_to_alt, model==lr, metric==slope |
| PH1: F4 ref_to_alt lr log_oe diff (lo95-hi95) | -0.00 (-0.00 to -0.00) | `results/analysis/posthoc_mismatch.csv` | factor==F4, direction==ref_to_alt, model==lr, metric==log_oe |
| PH1: F4 ref_to_alt lr ici diff (lo95-hi95) | 0.00 (-0.00 to 0.00) | `results/analysis/posthoc_mismatch.csv` | factor==F4, direction==ref_to_alt, model==lr, metric==ici |
| PH1: F4 ref_to_alt lgbm auroc diff (lo95-hi95) | 0.00 (-0.00 to 0.00) | `results/analysis/posthoc_mismatch.csv` | factor==F4, direction==ref_to_alt, model==lgbm, metric==auroc |
| PH1: F4 ref_to_alt lgbm slope diff (lo95-hi95) | 0.00 (-0.00 to 0.01) | `results/analysis/posthoc_mismatch.csv` | factor==F4, direction==ref_to_alt, model==lgbm, metric==slope |
| PH1: F4 ref_to_alt lgbm log_oe diff (lo95-hi95) | -0.00 (-0.01 to 0.00) | `results/analysis/posthoc_mismatch.csv` | factor==F4, direction==ref_to_alt, model==lgbm, metric==log_oe |
| PH1: F4 ref_to_alt lgbm ici diff (lo95-hi95) | 0.00 (-0.00 to 0.00) | `results/analysis/posthoc_mismatch.csv` | factor==F4, direction==ref_to_alt, model==lgbm, metric==ici |
| PH1: F4 alt_to_ref lr auroc diff (lo95-hi95) | 0.00 (-0.00 to 0.00) | `results/analysis/posthoc_mismatch.csv` | factor==F4, direction==alt_to_ref, model==lr, metric==auroc |
| PH1: F4 alt_to_ref lr slope diff (lo95-hi95) | 0.00 (0.00 to 0.00) | `results/analysis/posthoc_mismatch.csv` | factor==F4, direction==alt_to_ref, model==lr, metric==slope |
| PH1: F4 alt_to_ref lr log_oe diff (lo95-hi95) | 0.00 (-0.00 to 0.00) | `results/analysis/posthoc_mismatch.csv` | factor==F4, direction==alt_to_ref, model==lr, metric==log_oe |
| PH1: F4 alt_to_ref lr ici diff (lo95-hi95) | -0.00 (-0.00 to 0.00) | `results/analysis/posthoc_mismatch.csv` | factor==F4, direction==alt_to_ref, model==lr, metric==ici |
| PH1: F4 alt_to_ref lgbm auroc diff (lo95-hi95) | -0.00 (-0.00 to 0.00) | `results/analysis/posthoc_mismatch.csv` | factor==F4, direction==alt_to_ref, model==lgbm, metric==auroc |
| PH1: F4 alt_to_ref lgbm slope diff (lo95-hi95) | -0.00 (-0.01 to 0.00) | `results/analysis/posthoc_mismatch.csv` | factor==F4, direction==alt_to_ref, model==lgbm, metric==slope |
| PH1: F4 alt_to_ref lgbm log_oe diff (lo95-hi95) | 0.00 (-0.00 to 0.00) | `results/analysis/posthoc_mismatch.csv` | factor==F4, direction==alt_to_ref, model==lgbm, metric==log_oe |
| PH1: F4 alt_to_ref lgbm ici diff (lo95-hi95) | -0.00 (-0.00 to 0.00) | `results/analysis/posthoc_mismatch.csv` | factor==F4, direction==alt_to_ref, model==lgbm, metric==ici |
| PH1: F5 ref_to_alt lr auroc diff (lo95-hi95) | -0.00 (-0.00 to 0.00) | `results/analysis/posthoc_mismatch.csv` | factor==F5, direction==ref_to_alt, model==lr, metric==auroc |
| PH1: F5 ref_to_alt lr slope diff (lo95-hi95) | 0.00 (0.00 to 0.00) | `results/analysis/posthoc_mismatch.csv` | factor==F5, direction==ref_to_alt, model==lr, metric==slope |
| PH1: F5 ref_to_alt lr log_oe diff (lo95-hi95) | -0.01 (-0.01 to -0.01) | `results/analysis/posthoc_mismatch.csv` | factor==F5, direction==ref_to_alt, model==lr, metric==log_oe |
| PH1: F5 ref_to_alt lr ici diff (lo95-hi95) | -0.00 (-0.00 to -0.00) | `results/analysis/posthoc_mismatch.csv` | factor==F5, direction==ref_to_alt, model==lr, metric==ici |
| PH1: F5 ref_to_alt lgbm auroc diff (lo95-hi95) | 0.00 (-0.00 to 0.00) | `results/analysis/posthoc_mismatch.csv` | factor==F5, direction==ref_to_alt, model==lgbm, metric==auroc |
| PH1: F5 ref_to_alt lgbm slope diff (lo95-hi95) | 0.01 (-0.00 to 0.01) | `results/analysis/posthoc_mismatch.csv` | factor==F5, direction==ref_to_alt, model==lgbm, metric==slope |
| PH1: F5 ref_to_alt lgbm log_oe diff (lo95-hi95) | -0.01 (-0.01 to -0.01) | `results/analysis/posthoc_mismatch.csv` | factor==F5, direction==ref_to_alt, model==lgbm, metric==log_oe |
| PH1: F5 ref_to_alt lgbm ici diff (lo95-hi95) | 0.00 (-0.00 to 0.00) | `results/analysis/posthoc_mismatch.csv` | factor==F5, direction==ref_to_alt, model==lgbm, metric==ici |
| PH1: F5 alt_to_ref lr auroc diff (lo95-hi95) | 0.00 (-0.00 to 0.00) | `results/analysis/posthoc_mismatch.csv` | factor==F5, direction==alt_to_ref, model==lr, metric==auroc |
| PH1: F5 alt_to_ref lr slope diff (lo95-hi95) | -0.00 (-0.00 to -0.00) | `results/analysis/posthoc_mismatch.csv` | factor==F5, direction==alt_to_ref, model==lr, metric==slope |
| PH1: F5 alt_to_ref lr log_oe diff (lo95-hi95) | 0.01 (0.01 to 0.01) | `results/analysis/posthoc_mismatch.csv` | factor==F5, direction==alt_to_ref, model==lr, metric==log_oe |
| PH1: F5 alt_to_ref lr ici diff (lo95-hi95) | 0.00 (0.00 to 0.00) | `results/analysis/posthoc_mismatch.csv` | factor==F5, direction==alt_to_ref, model==lr, metric==ici |
| PH1: F5 alt_to_ref lgbm auroc diff (lo95-hi95) | -0.00 (-0.00 to 0.00) | `results/analysis/posthoc_mismatch.csv` | factor==F5, direction==alt_to_ref, model==lgbm, metric==auroc |
| PH1: F5 alt_to_ref lgbm slope diff (lo95-hi95) | -0.01 (-0.02 to 0.00) | `results/analysis/posthoc_mismatch.csv` | factor==F5, direction==alt_to_ref, model==lgbm, metric==slope |
| PH1: F5 alt_to_ref lgbm log_oe diff (lo95-hi95) | 0.01 (0.01 to 0.01) | `results/analysis/posthoc_mismatch.csv` | factor==F5, direction==alt_to_ref, model==lgbm, metric==log_oe |
| PH1: F5 alt_to_ref lgbm ici diff (lo95-hi95) | -0.00 (-0.00 to 0.00) | `results/analysis/posthoc_mismatch.csv` | factor==F5, direction==alt_to_ref, model==lgbm, metric==ici |
| PH1: L ref_to_alt lr auroc diff (lo95-hi95) | -0.02 (-0.02 to -0.01) | `results/analysis/posthoc_mismatch.csv` | factor==L, direction==ref_to_alt, model==lr, metric==auroc |
| PH1: L ref_to_alt lr slope diff (lo95-hi95) | -0.11 (-0.12 to -0.10) | `results/analysis/posthoc_mismatch.csv` | factor==L, direction==ref_to_alt, model==lr, metric==slope |
| PH1: L ref_to_alt lr log_oe diff (lo95-hi95) | 0.01 (0.01 to 0.02) | `results/analysis/posthoc_mismatch.csv` | factor==L, direction==ref_to_alt, model==lr, metric==log_oe |
| PH1: L ref_to_alt lr ici diff (lo95-hi95) | -0.00 (-0.00 to 0.00) | `results/analysis/posthoc_mismatch.csv` | factor==L, direction==ref_to_alt, model==lr, metric==ici |
| PH1: L ref_to_alt lgbm auroc diff (lo95-hi95) | -0.01 (-0.02 to -0.01) | `results/analysis/posthoc_mismatch.csv` | factor==L, direction==ref_to_alt, model==lgbm, metric==auroc |
| PH1: L ref_to_alt lgbm slope diff (lo95-hi95) | -0.04 (-0.05 to -0.02) | `results/analysis/posthoc_mismatch.csv` | factor==L, direction==ref_to_alt, model==lgbm, metric==slope |
| PH1: L ref_to_alt lgbm log_oe diff (lo95-hi95) | 0.01 (-0.00 to 0.01) | `results/analysis/posthoc_mismatch.csv` | factor==L, direction==ref_to_alt, model==lgbm, metric==log_oe |
| PH1: L ref_to_alt lgbm ici diff (lo95-hi95) | 0.00 (0.00 to 0.01) | `results/analysis/posthoc_mismatch.csv` | factor==L, direction==ref_to_alt, model==lgbm, metric==ici |
| PH1: L alt_to_ref lr auroc diff (lo95-hi95) | -0.01 (-0.01 to -0.00) | `results/analysis/posthoc_mismatch.csv` | factor==L, direction==alt_to_ref, model==lr, metric==auroc |
| PH1: L alt_to_ref lr slope diff (lo95-hi95) | 0.03 (0.01 to 0.04) | `results/analysis/posthoc_mismatch.csv` | factor==L, direction==alt_to_ref, model==lr, metric==slope |
| PH1: L alt_to_ref lr log_oe diff (lo95-hi95) | -0.01 (-0.02 to -0.01) | `results/analysis/posthoc_mismatch.csv` | factor==L, direction==alt_to_ref, model==lr, metric==log_oe |
| PH1: L alt_to_ref lr ici diff (lo95-hi95) | -0.00 (-0.00 to -0.00) | `results/analysis/posthoc_mismatch.csv` | factor==L, direction==alt_to_ref, model==lr, metric==ici |
| PH1: L alt_to_ref lgbm auroc diff (lo95-hi95) | -0.00 (-0.00 to 0.00) | `results/analysis/posthoc_mismatch.csv` | factor==L, direction==alt_to_ref, model==lgbm, metric==auroc |
| PH1: L alt_to_ref lgbm slope diff (lo95-hi95) | 0.01 (-0.01 to 0.02) | `results/analysis/posthoc_mismatch.csv` | factor==L, direction==alt_to_ref, model==lgbm, metric==slope |
| PH1: L alt_to_ref lgbm log_oe diff (lo95-hi95) | 0.02 (0.01 to 0.03) | `results/analysis/posthoc_mismatch.csv` | factor==L, direction==alt_to_ref, model==lgbm, metric==log_oe |
| PH1: L alt_to_ref lgbm ici diff (lo95-hi95) | 0.00 (-0.00 to 0.00) | `results/analysis/posthoc_mismatch.csv` | factor==L, direction==alt_to_ref, model==lgbm, metric==ici |
| PH1: E ref_to_alt lr auroc diff (lo95-hi95) | -0.00 (-0.01 to -0.00) | `results/analysis/posthoc_mismatch.csv` | factor==E, direction==ref_to_alt, model==lr, metric==auroc |
| PH1: E ref_to_alt lr slope diff (lo95-hi95) | 0.01 (-0.00 to 0.02) | `results/analysis/posthoc_mismatch.csv` | factor==E, direction==ref_to_alt, model==lr, metric==slope |
| PH1: E ref_to_alt lr log_oe diff (lo95-hi95) | -0.36 (-0.37 to -0.35) | `results/analysis/posthoc_mismatch.csv` | factor==E, direction==ref_to_alt, model==lr, metric==log_oe |
| PH1: E ref_to_alt lr ici diff (lo95-hi95) | 0.03 (0.02 to 0.03) | `results/analysis/posthoc_mismatch.csv` | factor==E, direction==ref_to_alt, model==lr, metric==ici |
| PH1: E ref_to_alt lgbm auroc diff (lo95-hi95) | -0.00 (-0.00 to 0.00) | `results/analysis/posthoc_mismatch.csv` | factor==E, direction==ref_to_alt, model==lgbm, metric==auroc |
| PH1: E ref_to_alt lgbm slope diff (lo95-hi95) | 0.08 (0.06 to 0.10) | `results/analysis/posthoc_mismatch.csv` | factor==E, direction==ref_to_alt, model==lgbm, metric==slope |
| PH1: E ref_to_alt lgbm log_oe diff (lo95-hi95) | -0.39 (-0.40 to -0.38) | `results/analysis/posthoc_mismatch.csv` | factor==E, direction==ref_to_alt, model==lgbm, metric==log_oe |
| PH1: E ref_to_alt lgbm ici diff (lo95-hi95) | 0.03 (0.02 to 0.03) | `results/analysis/posthoc_mismatch.csv` | factor==E, direction==ref_to_alt, model==lgbm, metric==ici |
| PH1: E alt_to_ref lr auroc diff (lo95-hi95) | -0.00 (-0.01 to -0.00) | `results/analysis/posthoc_mismatch.csv` | factor==E, direction==alt_to_ref, model==lr, metric==auroc |
| PH1: E alt_to_ref lr slope diff (lo95-hi95) | -0.05 (-0.06 to -0.04) | `results/analysis/posthoc_mismatch.csv` | factor==E, direction==alt_to_ref, model==lr, metric==slope |
| PH1: E alt_to_ref lr log_oe diff (lo95-hi95) | 0.36 (0.35 to 0.37) | `results/analysis/posthoc_mismatch.csv` | factor==E, direction==alt_to_ref, model==lr, metric==log_oe |
| PH1: E alt_to_ref lr ici diff (lo95-hi95) | 0.03 (0.03 to 0.03) | `results/analysis/posthoc_mismatch.csv` | factor==E, direction==alt_to_ref, model==lr, metric==ici |
| PH1: E alt_to_ref lgbm auroc diff (lo95-hi95) | -0.01 (-0.01 to -0.01) | `results/analysis/posthoc_mismatch.csv` | factor==E, direction==alt_to_ref, model==lgbm, metric==auroc |
| PH1: E alt_to_ref lgbm slope diff (lo95-hi95) | -0.12 (-0.13 to -0.10) | `results/analysis/posthoc_mismatch.csv` | factor==E, direction==alt_to_ref, model==lgbm, metric==slope |
| PH1: E alt_to_ref lgbm log_oe diff (lo95-hi95) | 0.39 (0.38 to 0.40) | `results/analysis/posthoc_mismatch.csv` | factor==E, direction==alt_to_ref, model==lgbm, metric==log_oe |
| PH1: E alt_to_ref lgbm ici diff (lo95-hi95) | 0.04 (0.03 to 0.04) | `results/analysis/posthoc_mismatch.csv` | factor==E, direction==alt_to_ref, model==lgbm, metric==ici |
| PH2: leave-outs with database material / pipeline material (of 5) | 6 / 0 | `results/analysis/posthoc_lodo_shapley.csv` | count lo95>=0.10 on >=2 primary metrics |
| PH2: database share ICI without eicu | 0.20 (0.14-0.52) | `results/analysis/posthoc_lodo_shapley.csv` | left_out==eicu, group==database, metric==ici |
| PH2: database share ICI without inspire | 0.21 (0.14-0.51) | `results/analysis/posthoc_lodo_shapley.csv` | left_out==inspire, group==database, metric==ici |
| PH2: database share ICI without nwicu | 0.28 (0.20-0.59) | `results/analysis/posthoc_lodo_shapley.csv` | left_out==nwicu, group==database, metric==ici |
| PH2: database share ICI without sicdb | 0.29 (0.21-0.59) | `results/analysis/posthoc_lodo_shapley.csv` | left_out==sicdb, group==database, metric==ici |
| PH2: database share ICI without test | 0.29 (0.20-0.59) | `results/analysis/posthoc_lodo_shapley.csv` | left_out==test, group==database, metric==ici |
| PH2: database share ICI without zigong | 0.29 (0.17-0.61) | `results/analysis/posthoc_lodo_shapley.csv` | left_out==zigong, group==database, metric==ici |
| PH4: pipeline share of dNB at threshold 0.10 | 0.00 (0.00-0.02) | `results/analysis/posthoc_nb_thresholds.csv` | threshold==0.10, group==pipeline |
| PH4: database share of dNB at threshold 0.10 | 0.84 (0.71-0.87) | `results/analysis/posthoc_nb_thresholds.csv` | threshold==0.10, group==database |
| PH4: pipeline share of dNB at threshold 0.15 | 0.09 (0.05-0.13) | `results/analysis/posthoc_nb_thresholds.csv` | threshold==0.15, group==pipeline |
| PH4: database share of dNB at threshold 0.15 | 0.81 (0.71-0.85) | `results/analysis/posthoc_nb_thresholds.csv` | threshold==0.15, group==database |
| PH4: pipeline share of dNB at threshold 0.20 | 0.11 (0.07-0.14) | `results/analysis/posthoc_nb_thresholds.csv` | threshold==0.20, group==pipeline |
| PH4: database share of dNB at threshold 0.20 | 0.77 (0.67-0.81) | `results/analysis/posthoc_nb_thresholds.csv` | threshold==0.20, group==database |
| PH4: material groups at thresholds 0.10/0.15 | 0.10: database; 0.15: database; 0.20: database | `results/analysis/posthoc_nb_material.csv` | material==True |
| PH5: database share of dnb over random splits, median (2.5-97.5 pct) | 0.76 (0.72-0.79); n splits 100; db>pipeline in 100% | `results/analysis/posthoc_ph5_summary.csv` | metric==dnb, group==database |
| PH5: db_x_pipeline share of dnb over random splits, median (2.5-97.5 pct) | 0.07 (0.06-0.09); n splits 100; db>pipeline in 100% | `results/analysis/posthoc_ph5_summary.csv` | metric==dnb, group==db_x_pipeline |
| PH5: model share of dnb over random splits, median (2.5-97.5 pct) | 0.01 (0.00-0.01); n splits 100; db>pipeline in 100% | `results/analysis/posthoc_ph5_summary.csv` | metric==dnb, group==model |
| PH5: pipeline share of dnb over random splits, median (2.5-97.5 pct) | 0.11 (0.09-0.14); n splits 100; db>pipeline in 100% | `results/analysis/posthoc_ph5_summary.csv` | metric==dnb, group==pipeline |
| PH5: residual share of dnb over random splits, median (2.5-97.5 pct) | 0.04 (0.03-0.06); n splits 100; db>pipeline in 100% | `results/analysis/posthoc_ph5_summary.csv` | metric==dnb, group==residual |
| PH5: database share of ici over random splits, median (2.5-97.5 pct) | 0.36 (0.22-0.57); n splits 93; db>pipeline in 99% | `results/analysis/posthoc_ph5_summary.csv` | metric==ici, group==database |
| PH5: db_x_pipeline share of ici over random splits, median (2.5-97.5 pct) | 0.18 (0.10-0.31); n splits 93; db>pipeline in 99% | `results/analysis/posthoc_ph5_summary.csv` | metric==ici, group==db_x_pipeline |
| PH5: model share of ici over random splits, median (2.5-97.5 pct) | 0.00 (0.00-0.02); n splits 93; db>pipeline in 99% | `results/analysis/posthoc_ph5_summary.csv` | metric==ici, group==model |
| PH5: pipeline share of ici over random splits, median (2.5-97.5 pct) | 0.13 (0.08-0.21); n splits 93; db>pipeline in 99% | `results/analysis/posthoc_ph5_summary.csv` | metric==ici, group==pipeline |
| PH5: residual share of ici over random splits, median (2.5-97.5 pct) | 0.29 (0.18-0.40); n splits 93; db>pipeline in 99% | `results/analysis/posthoc_ph5_summary.csv` | metric==ici, group==residual |
| PH5: database share of oe over random splits, median (2.5-97.5 pct) | 0.28 (0.05-0.66); n splits 90; db>pipeline in 98% | `results/analysis/posthoc_ph5_summary.csv` | metric==oe, group==database |
| PH5: db_x_pipeline share of oe over random splits, median (2.5-97.5 pct) | 0.29 (0.09-0.48); n splits 90; db>pipeline in 98% | `results/analysis/posthoc_ph5_summary.csv` | metric==oe, group==db_x_pipeline |
| PH5: model share of oe over random splits, median (2.5-97.5 pct) | 0.00 (0.00-0.00); n splits 90; db>pipeline in 98% | `results/analysis/posthoc_ph5_summary.csv` | metric==oe, group==model |
| PH5: pipeline share of oe over random splits, median (2.5-97.5 pct) | 0.05 (0.02-0.13); n splits 90; db>pipeline in 98% | `results/analysis/posthoc_ph5_summary.csv` | metric==oe, group==pipeline |
| PH5: residual share of oe over random splits, median (2.5-97.5 pct) | 0.32 (0.10-0.69); n splits 90; db>pipeline in 98% | `results/analysis/posthoc_ph5_summary.csv` | metric==oe, group==residual |
| PH5: database share of slope over random splits, median (2.5-97.5 pct) | 0.01 (0.00-0.20); n splits 100; db>pipeline in 47% | `results/analysis/posthoc_ph5_summary.csv` | metric==slope, group==database |
| PH5: db_x_pipeline share of slope over random splits, median (2.5-97.5 pct) | 0.03 (0.01-0.24); n splits 100; db>pipeline in 47% | `results/analysis/posthoc_ph5_summary.csv` | metric==slope, group==db_x_pipeline |
| PH5: model share of slope over random splits, median (2.5-97.5 pct) | 0.00 (0.00-0.00); n splits 100; db>pipeline in 47% | `results/analysis/posthoc_ph5_summary.csv` | metric==slope, group==model |
| PH5: pipeline share of slope over random splits, median (2.5-97.5 pct) | 0.01 (0.00-0.07); n splits 100; db>pipeline in 47% | `results/analysis/posthoc_ph5_summary.csv` | metric==slope, group==pipeline |
| PH5: residual share of slope over random splits, median (2.5-97.5 pct) | 0.95 (0.52-0.98); n splits 100; db>pipeline in 47% | `results/analysis/posthoc_ph5_summary.csv` | metric==slope, group==residual |
| PH6: pipeline share of slope, Zigong alternative label | 0.00 (0.00-0.02) | `results/analysis/posthoc_ph6_shapley.csv` | metric==slope, group==pipeline |
| PH6: database share of slope, Zigong alternative label | 0.00 (0.00-0.08) | `results/analysis/posthoc_ph6_shapley.csv` | metric==slope, group==database |
| PH6: model share of slope, Zigong alternative label | 0.00 (0.00-0.00) | `results/analysis/posthoc_ph6_shapley.csv` | metric==slope, group==model |
| PH6: db_x_pipeline share of slope, Zigong alternative label | 0.02 (0.01-0.12) | `results/analysis/posthoc_ph6_shapley.csv` | metric==slope, group==db_x_pipeline |
| PH6: residual share of slope, Zigong alternative label | 0.98 (0.80-0.99) | `results/analysis/posthoc_ph6_shapley.csv` | metric==slope, group==residual |
| PH6: pipeline share of oe, Zigong alternative label | 0.03 (0.01-0.12) | `results/analysis/posthoc_ph6_shapley.csv` | metric==oe, group==pipeline |
| PH6: database share of oe, Zigong alternative label | 0.23 (0.02-0.50) | `results/analysis/posthoc_ph6_shapley.csv` | metric==oe, group==database |
| PH6: model share of oe, Zigong alternative label | 0.00 (0.00-0.00) | `results/analysis/posthoc_ph6_shapley.csv` | metric==oe, group==model |
| PH6: db_x_pipeline share of oe, Zigong alternative label | 0.51 (0.07-0.57) | `results/analysis/posthoc_ph6_shapley.csv` | metric==oe, group==db_x_pipeline |
| PH6: residual share of oe, Zigong alternative label | 0.23 (0.12-0.87) | `results/analysis/posthoc_ph6_shapley.csv` | metric==oe, group==residual |
| PH6: pipeline share of ici, Zigong alternative label | 0.12 (0.07-0.19) | `results/analysis/posthoc_ph6_shapley.csv` | metric==ici, group==pipeline |
| PH6: database share of ici, Zigong alternative label | 0.33 (0.26-0.54) | `results/analysis/posthoc_ph6_shapley.csv` | metric==ici, group==database |
| PH6: model share of ici, Zigong alternative label | 0.00 (0.00-0.01) | `results/analysis/posthoc_ph6_shapley.csv` | metric==ici, group==model |
| PH6: db_x_pipeline share of ici, Zigong alternative label | 0.20 (0.11-0.33) | `results/analysis/posthoc_ph6_shapley.csv` | metric==ici, group==db_x_pipeline |
| PH6: residual share of ici, Zigong alternative label | 0.35 (0.17-0.38) | `results/analysis/posthoc_ph6_shapley.csv` | metric==ici, group==residual |
| PH6: pipeline share of dnb, Zigong alternative label | 0.19 (0.08-0.22) | `results/analysis/posthoc_ph6_shapley.csv` | metric==dnb, group==pipeline |
| PH6: database share of dnb, Zigong alternative label | 0.64 (0.48-0.73) | `results/analysis/posthoc_ph6_shapley.csv` | metric==dnb, group==database |
| PH6: model share of dnb, Zigong alternative label | 0.01 (0.00-0.01) | `results/analysis/posthoc_ph6_shapley.csv` | metric==dnb, group==model |
| PH6: db_x_pipeline share of dnb, Zigong alternative label | 0.07 (0.06-0.16) | `results/analysis/posthoc_ph6_shapley.csv` | metric==dnb, group==db_x_pipeline |
| PH6: residual share of dnb, Zigong alternative label | 0.09 (0.08-0.24) | `results/analysis/posthoc_ph6_shapley.csv` | metric==dnb, group==residual |
| PH6: Zigong median AUROC original vs alternative label | 0.723 vs 0.645 | `results/analysis/posthoc_ph6_zigong_metrics.csv` | median over hospital-death fits |
| PH6: Zigong reference cohort deaths original vs alternative | n 1,641; deaths 80 vs 300 | `logs/posthoc_ph6_zigong_20261211_031900.json` | ref_cohort_n, ref_deaths_orig/alt |
| PH6: material groups | database | `results/analysis/posthoc_ph6_material.csv` | material==True |
| PH7: pipeline share of dnb (snb = dNB/prevalence) | 0.11 (0.07-0.14) | `results/analysis/posthoc_ph7_snb.csv` | metric==dnb, group==pipeline |
| PH7: database share of dnb (snb = dNB/prevalence) | 0.77 (0.67-0.81) | `results/analysis/posthoc_ph7_snb.csv` | metric==dnb, group==database |
| PH7: model share of dnb (snb = dNB/prevalence) | 0.01 (0.00-0.01) | `results/analysis/posthoc_ph7_snb.csv` | metric==dnb, group==model |
| PH7: db_x_pipeline share of dnb (snb = dNB/prevalence) | 0.07 (0.05-0.10) | `results/analysis/posthoc_ph7_snb.csv` | metric==dnb, group==db_x_pipeline |
| PH7: residual share of dnb (snb = dNB/prevalence) | 0.05 (0.04-0.09) | `results/analysis/posthoc_ph7_snb.csv` | metric==dnb, group==residual |
| PH7: pipeline share of snb (snb = dNB/prevalence) | 0.02 (0.01-0.05) | `results/analysis/posthoc_ph7_snb.csv` | metric==snb, group==pipeline |
| PH7: database share of snb (snb = dNB/prevalence) | 0.81 (0.36-0.81) | `results/analysis/posthoc_ph7_snb.csv` | metric==snb, group==database |
| PH7: model share of snb (snb = dNB/prevalence) | 0.01 (0.00-0.03) | `results/analysis/posthoc_ph7_snb.csv` | metric==snb, group==model |
| PH7: db_x_pipeline share of snb (snb = dNB/prevalence) | 0.06 (0.04-0.18) | `results/analysis/posthoc_ph7_snb.csv` | metric==snb, group==db_x_pipeline |
| PH7: residual share of snb (snb = dNB/prevalence) | 0.09 (0.10-0.46) | `results/analysis/posthoc_ph7_snb.csv` | metric==snb, group==residual |
| PH7: material groups with sNB | database | `results/analysis/posthoc_ph7_material.csv` | nb_metric==snb, material==True |
| PH8: three-category verdict disagreement test all | 0.42 | `results/analysis/posthoc_ph8_verdict_gini.csv` | set==test, group==all |
| PH8: three-category verdict disagreement test model=lgbm | 0.46 | `results/analysis/posthoc_ph8_verdict_gini.csv` | set==test, group==model=lgbm |
| PH8: three-category verdict disagreement test model=lr | 0.37 | `results/analysis/posthoc_ph8_verdict_gini.csv` | set==test, group==model=lr |
| PH8: three-category verdict disagreement eicu all | 0.08 | `results/analysis/posthoc_ph8_verdict_gini.csv` | set==eicu, group==all |
| PH8: three-category verdict disagreement eicu model=lgbm | 0.00 | `results/analysis/posthoc_ph8_verdict_gini.csv` | set==eicu, group==model=lgbm |
| PH8: three-category verdict disagreement eicu model=lr | 0.14 | `results/analysis/posthoc_ph8_verdict_gini.csv` | set==eicu, group==model=lr |
| PH8: three-category verdict disagreement nwicu all | 0.10 | `results/analysis/posthoc_ph8_verdict_gini.csv` | set==nwicu, group==all |
| PH8: three-category verdict disagreement nwicu model=lgbm | 0.09 | `results/analysis/posthoc_ph8_verdict_gini.csv` | set==nwicu, group==model=lgbm |
| PH8: three-category verdict disagreement nwicu model=lr | 0.10 | `results/analysis/posthoc_ph8_verdict_gini.csv` | set==nwicu, group==model=lr |
| PH8: three-category verdict disagreement zigong all | 0.02 | `results/analysis/posthoc_ph8_verdict_gini.csv` | set==zigong, group==all |
| PH8: three-category verdict disagreement zigong model=lgbm | 0.03 | `results/analysis/posthoc_ph8_verdict_gini.csv` | set==zigong, group==model=lgbm |
| PH8: three-category verdict disagreement zigong model=lr | 0.00 | `results/analysis/posthoc_ph8_verdict_gini.csv` | set==zigong, group==model=lr |
| PH8: three-category verdict disagreement sicdb all | 0.39 | `results/analysis/posthoc_ph8_verdict_gini.csv` | set==sicdb, group==all |
| PH8: three-category verdict disagreement sicdb model=lgbm | 0.40 | `results/analysis/posthoc_ph8_verdict_gini.csv` | set==sicdb, group==model=lgbm |
| PH8: three-category verdict disagreement sicdb model=lr | 0.38 | `results/analysis/posthoc_ph8_verdict_gini.csv` | set==sicdb, group==model=lr |
| PH8: three-category verdict disagreement inspire all | 0.08 | `results/analysis/posthoc_ph8_verdict_gini.csv` | set==inspire, group==all |
| PH8: three-category verdict disagreement inspire model=lgbm | 0.06 | `results/analysis/posthoc_ph8_verdict_gini.csv` | set==inspire, group==model=lgbm |
| PH8: three-category verdict disagreement inspire model=lr | 0.09 | `results/analysis/posthoc_ph8_verdict_gini.csv` | set==inspire, group==model=lr |
| PH9: eICU hospitals REML tau and ratio, lgbm log_oe | tau 0.170 (DL 0.180); ratio 7.8; PI 0.71-1.45 | `results/analysis/posthoc_ph9_reml_hksj.csv` | model==lgbm, metric==log_oe |
| PH9: eICU hospitals REML tau and ratio, lgbm slope | tau 0.082 (DL 0.073); ratio 2.4; PI 0.835-1.214 | `results/analysis/posthoc_ph9_reml_hksj.csv` | model==lgbm, metric==slope |
| PH9: eICU hospitals REML tau and ratio, lgbm auroc | tau 0.018 (DL 0.000); ratio 1.1; PI 0.791-0.877 | `results/analysis/posthoc_ph9_reml_hksj.csv` | model==lgbm, metric==auroc |
| PH9: eICU hospitals REML tau and ratio, lr log_oe | tau 0.229 (DL 0.233); ratio 12.1; PI 0.62-1.63 | `results/analysis/posthoc_ph9_reml_hksj.csv` | model==lr, metric==log_oe |
| PH9: eICU hospitals REML tau and ratio, lr slope | tau 0.175 (DL 0.168); ratio 3.5; PI 0.666-1.414 | `results/analysis/posthoc_ph9_reml_hksj.csv` | model==lr, metric==slope |
| PH9: eICU hospitals REML tau and ratio, lr auroc | tau 0.022 (DL 0.004); ratio 1.1; PI 0.774-0.875 | `results/analysis/posthoc_ph9_reml_hksj.csv` | model==lr, metric==auroc |
| PH10: baseline-window data dev icu24 w48_24 | any data 1.3%; SOFA>0 0.7% | `results/analysis/posthoc_ph10_baseline_dev.csv` | landmark==icu24, f3==w48_24 |
| PH10: baseline-window data dev icu24 w24_12 | any data 14.9%; SOFA>0 7.4% | `results/analysis/posthoc_ph10_baseline_dev.csv` | landmark==icu24, f3==w24_12 |
| PH10: baseline-window data dev onset24 w48_24 | any data 8.1%; SOFA>0 7.0% | `results/analysis/posthoc_ph10_baseline_dev.csv` | landmark==onset24, f3==w48_24 |
| PH10: baseline-window data dev onset24 w24_12 | any data 21.7%; SOFA>0 15.2% | `results/analysis/posthoc_ph10_baseline_dev.csv` | landmark==onset24, f3==w24_12 |
| PH10: baseline-window data eicu icu24 w48_24 | any data 1.2%; SOFA>0 0.7% | `results/analysis/posthoc_ph10_baseline_eicu.csv` | landmark==icu24, f3==w48_24 |
| PH10: baseline-window data eicu icu24 w24_12 | any data 9.0%; SOFA>0 5.7% | `results/analysis/posthoc_ph10_baseline_eicu.csv` | landmark==icu24, f3==w24_12 |
| PH10: baseline-window data eicu onset24 w48_24 | any data 6.7%; SOFA>0 5.7% | `results/analysis/posthoc_ph10_baseline_eicu.csv` | landmark==onset24, f3==w48_24 |
| PH10: baseline-window data eicu onset24 w24_12 | any data 15.6%; SOFA>0 12.1% | `results/analysis/posthoc_ph10_baseline_eicu.csv` | landmark==onset24, f3==w24_12 |
| PH10: baseline-window data inspire icu24 w48_24 | any data 1.5%; SOFA>0 0.7% | `results/analysis/posthoc_ph10_baseline_inspire.csv` | landmark==icu24, f3==w48_24 |
| PH10: baseline-window data inspire icu24 w24_12 | any data 28.5%; SOFA>0 10.0% | `results/analysis/posthoc_ph10_baseline_inspire.csv` | landmark==icu24, f3==w24_12 |
| PH10: baseline-window data inspire onset24 w48_24 | any data 2.4%; SOFA>0 1.9% | `results/analysis/posthoc_ph10_baseline_inspire.csv` | landmark==onset24, f3==w48_24 |
| PH10: baseline-window data inspire onset24 w24_12 | any data 27.3%; SOFA>0 9.4% | `results/analysis/posthoc_ph10_baseline_inspire.csv` | landmark==onset24, f3==w24_12 |
| PH10: baseline-window data nwicu icu24 w48_24 | any data 1.4%; SOFA>0 0.8% | `results/analysis/posthoc_ph10_baseline_nwicu.csv` | landmark==icu24, f3==w48_24 |
| PH10: baseline-window data nwicu icu24 w24_12 | any data 11.2%; SOFA>0 5.7% | `results/analysis/posthoc_ph10_baseline_nwicu.csv` | landmark==icu24, f3==w24_12 |
| PH10: baseline-window data nwicu onset24 w48_24 | any data 7.8%; SOFA>0 5.3% | `results/analysis/posthoc_ph10_baseline_nwicu.csv` | landmark==onset24, f3==w48_24 |
| PH10: baseline-window data nwicu onset24 w24_12 | any data 17.9%; SOFA>0 10.8% | `results/analysis/posthoc_ph10_baseline_nwicu.csv` | landmark==onset24, f3==w24_12 |
| PH10: baseline-window data sicdb icu24 w48_24 | any data 0.4%; SOFA>0 0.2% | `results/analysis/posthoc_ph10_baseline_sicdb.csv` | landmark==icu24, f3==w48_24 |
| PH10: baseline-window data sicdb icu24 w24_12 | any data 9.2%; SOFA>0 4.0% | `results/analysis/posthoc_ph10_baseline_sicdb.csv` | landmark==icu24, f3==w24_12 |
| PH10: baseline-window data sicdb onset24 w48_24 | any data 3.6%; SOFA>0 3.0% | `results/analysis/posthoc_ph10_baseline_sicdb.csv` | landmark==onset24, f3==w48_24 |
| PH10: baseline-window data sicdb onset24 w24_12 | any data 13.9%; SOFA>0 8.9% | `results/analysis/posthoc_ph10_baseline_sicdb.csv` | landmark==onset24, f3==w24_12 |
| PH10: baseline-window data zigong icu24 w48_24 | any data 2.4%; SOFA>0 1.4% | `results/analysis/posthoc_ph10_baseline_zigong.csv` | landmark==icu24, f3==w48_24 |
| PH10: baseline-window data zigong icu24 w24_12 | any data 34.0%; SOFA>0 25.3% | `results/analysis/posthoc_ph10_baseline_zigong.csv` | landmark==icu24, f3==w24_12 |
| PH10: baseline-window data zigong onset24 w48_24 | any data 6.0%; SOFA>0 4.4% | `results/analysis/posthoc_ph10_baseline_zigong.csv` | landmark==onset24, f3==w48_24 |
| PH10: baseline-window data zigong onset24 w24_12 | any data 36.0%; SOFA>0 27.6% | `results/analysis/posthoc_ph10_baseline_zigong.csv` | landmark==onset24, f3==w24_12 |
| PH12: stays and deaths lost to the ICU landmark, MIMIC-IV development | 21% of stays; 24% of hospital deaths | `results/analysis/posthoc_ph12_landmark_loss.csv` | database==MIMIC-IV development |
| PH12: stays and deaths lost to the ICU landmark, MIMIC-IV locked test | 21% of stays; 26% of hospital deaths | `results/analysis/posthoc_ph12_landmark_loss.csv` | database==MIMIC-IV locked test |
| PH12: stays and deaths lost to the ICU landmark, eICU-CRD | 30% of stays; 31% of hospital deaths | `results/analysis/posthoc_ph12_landmark_loss.csv` | database==eICU-CRD |
| PH12: stays and deaths lost to the ICU landmark, NWICU | 25% of stays; 25% of hospital deaths | `results/analysis/posthoc_ph12_landmark_loss.csv` | database==NWICU |
| PH12: stays and deaths lost to the ICU landmark, Zigong | 21% of stays; 36% of hospital deaths | `results/analysis/posthoc_ph12_landmark_loss.csv` | database==Zigong |
| PH12: stays and deaths lost to the ICU landmark, SICdb | 25% of stays; 24% of hospital deaths | `results/analysis/posthoc_ph12_landmark_loss.csv` | database==SICdb |
| PH12: stays and deaths lost to the ICU landmark, INSPIRE | 49% of stays; 38% of hospital deaths | `results/analysis/posthoc_ph12_landmark_loss.csv` | database==INSPIRE |
| PH11: dev 5-fold AUROC, lr all | AUROC 0.853; diff 0.000 (0.000 to 0.000) | `results/analysis/posthoc_ph11_feature_drop.csv` | model==lr, variant==all |
| PH11: dev 5-fold AUROC, lr nwicu_masked | AUROC 0.775; diff -0.078 (-0.087 to -0.070) | `results/analysis/posthoc_ph11_feature_drop.csv` | model==lr, variant==nwicu_masked |
| PH11: dev 5-fold AUROC, lr sicdb_masked | AUROC 0.797; diff -0.056 (-0.063 to -0.049) | `results/analysis/posthoc_ph11_feature_drop.csv` | model==lr, variant==sicdb_masked |
| PH11: dev 5-fold AUROC, lr nwicu_retrained | AUROC 0.803; diff -0.050 (-0.057 to -0.044) | `results/analysis/posthoc_ph11_feature_drop.csv` | model==lr, variant==nwicu_retrained |
| PH11: dev 5-fold AUROC, lr sicdb_retrained | AUROC 0.819; diff -0.034 (-0.040 to -0.029) | `results/analysis/posthoc_ph11_feature_drop.csv` | model==lr, variant==sicdb_retrained |
| PH11: dev 5-fold AUROC, lgbm all | AUROC 0.869; diff 0.000 (0.000 to 0.000) | `results/analysis/posthoc_ph11_feature_drop.csv` | model==lgbm, variant==all |
| PH11: dev 5-fold AUROC, lgbm nwicu_masked | AUROC 0.808; diff -0.061 (-0.068 to -0.054) | `results/analysis/posthoc_ph11_feature_drop.csv` | model==lgbm, variant==nwicu_masked |
| PH11: dev 5-fold AUROC, lgbm sicdb_masked | AUROC 0.827; diff -0.042 (-0.047 to -0.036) | `results/analysis/posthoc_ph11_feature_drop.csv` | model==lgbm, variant==sicdb_masked |
| PH11: dev 5-fold AUROC, lgbm nwicu_retrained | AUROC 0.839; diff -0.030 (-0.035 to -0.025) | `results/analysis/posthoc_ph11_feature_drop.csv` | model==lgbm, variant==nwicu_retrained |
| PH11: dev 5-fold AUROC, lgbm sicdb_retrained | AUROC 0.849; diff -0.020 (-0.023 to -0.016) | `results/analysis/posthoc_ph11_feature_drop.csv` | model==lgbm, variant==sicdb_retrained |
| PH13: pipeline share of dnb, without Zigong | 0.18 (0.12-0.24) | `results/analysis/posthoc_ph13_snb.csv` | metric==dnb, group==pipeline |
| PH13: database share of dnb, without Zigong | 0.69 (0.56-0.76) | `results/analysis/posthoc_ph13_snb.csv` | metric==dnb, group==database |
| PH13: model share of dnb, without Zigong | 0.01 (0.00-0.02) | `results/analysis/posthoc_ph13_snb.csv` | metric==dnb, group==model |
| PH13: db_x_pipeline share of dnb, without Zigong | 0.06 (0.05-0.10) | `results/analysis/posthoc_ph13_snb.csv` | metric==dnb, group==db_x_pipeline |
| PH13: residual share of dnb, without Zigong | 0.06 (0.05-0.11) | `results/analysis/posthoc_ph13_snb.csv` | metric==dnb, group==residual |
| PH13: pipeline share of snb, without Zigong | 0.06 (0.02-0.12) | `results/analysis/posthoc_ph13_snb.csv` | metric==snb, group==pipeline |
| PH13: database share of snb, without Zigong | 0.65 (0.38-0.77) | `results/analysis/posthoc_ph13_snb.csv` | metric==snb, group==database |
| PH13: model share of snb, without Zigong | 0.04 (0.01-0.07) | `results/analysis/posthoc_ph13_snb.csv` | metric==snb, group==model |
| PH13: db_x_pipeline share of snb, without Zigong | 0.11 (0.05-0.26) | `results/analysis/posthoc_ph13_snb.csv` | metric==snb, group==db_x_pipeline |
| PH13: residual share of snb, without Zigong | 0.15 (0.11-0.29) | `results/analysis/posthoc_ph13_snb.csv` | metric==snb, group==residual |
| PH3: test f1: verdict changed share; median |d log O:E| | 15% ; 0.036 | `results/analysis/posthoc_labels_verdicts.csv` | set==test, contrast==f1 |
| PH3: test f2: verdict changed share; median |d log O:E| | 55% ; 0.025 | `results/analysis/posthoc_labels_verdicts.csv` | set==test, contrast==f2 |
| PH3: test f3: verdict changed share; median |d log O:E| | 13% ; 0.026 | `results/analysis/posthoc_labels_verdicts.csv` | set==test, contrast==f3 |
| PH3: test f4: verdict changed share; median |d log O:E| | 4% ; 0.009 | `results/analysis/posthoc_labels_verdicts.csv` | set==test, contrast==f4 |
| PH3: test f5: verdict changed share; median |d log O:E| | 12% ; 0.015 | `results/analysis/posthoc_labels_verdicts.csv` | set==test, contrast==f5 |
| PH3: test landmark: verdict changed share; median |d log O:E| | 20% ; 0.028 | `results/analysis/posthoc_labels_verdicts.csv` | set==test, contrast==landmark |
| PH3: test endpoint: verdict changed share; median |d log O:E| | 33% ; 0.041 | `results/analysis/posthoc_labels_verdicts.csv` | set==test, contrast==endpoint |
| PH3: eicu f2: verdict changed share; median |d log O:E| | 8% ; 0.022 | `results/analysis/posthoc_labels_verdicts.csv` | set==eicu, contrast==f2 |
| PH3: eicu f3: verdict changed share; median |d log O:E| | 2% ; 0.012 | `results/analysis/posthoc_labels_verdicts.csv` | set==eicu, contrast==f3 |
| PH3: eicu f4: verdict changed share; median |d log O:E| | 0% ; 0.005 | `results/analysis/posthoc_labels_verdicts.csv` | set==eicu, contrast==f4 |
| PH3: eicu f5: verdict changed share; median |d log O:E| | 5% ; 0.007 | `results/analysis/posthoc_labels_verdicts.csv` | set==eicu, contrast==f5 |
| PH3: eicu landmark: verdict changed share; median |d log O:E| | 2% ; 0.015 | `results/analysis/posthoc_labels_verdicts.csv` | set==eicu, contrast==landmark |
| PH3: eicu endpoint: verdict changed share; median |d log O:E| | 8% ; 0.013 | `results/analysis/posthoc_labels_verdicts.csv` | set==eicu, contrast==endpoint |
| PH3: nwicu f2: verdict changed share; median |d log O:E| | 10% ; 0.038 | `results/analysis/posthoc_labels_verdicts.csv` | set==nwicu, contrast==f2 |
| PH3: nwicu f3: verdict changed share; median |d log O:E| | 4% ; 0.030 | `results/analysis/posthoc_labels_verdicts.csv` | set==nwicu, contrast==f3 |
| PH3: nwicu f4: verdict changed share; median |d log O:E| | 4% ; 0.012 | `results/analysis/posthoc_labels_verdicts.csv` | set==nwicu, contrast==f4 |
| PH3: nwicu f5: verdict changed share; median |d log O:E| | 10% ; 0.029 | `results/analysis/posthoc_labels_verdicts.csv` | set==nwicu, contrast==f5 |
| PH3: nwicu landmark: verdict changed share; median |d log O:E| | 10% ; 0.027 | `results/analysis/posthoc_labels_verdicts.csv` | set==nwicu, contrast==landmark |
| PH3: nwicu endpoint: verdict changed share; median |d log O:E| | 10% ; 0.098 | `results/analysis/posthoc_labels_verdicts.csv` | set==nwicu, contrast==endpoint |
| PH3: zigong f2: verdict changed share; median |d log O:E| | 2% ; 0.208 | `results/analysis/posthoc_labels_verdicts.csv` | set==zigong, contrast==f2 |
| PH3: zigong f3: verdict changed share; median |d log O:E| | 2% ; 0.115 | `results/analysis/posthoc_labels_verdicts.csv` | set==zigong, contrast==f3 |
| PH3: zigong f4: verdict changed share; median |d log O:E| | 2% ; 0.084 | `results/analysis/posthoc_labels_verdicts.csv` | set==zigong, contrast==f4 |
| PH3: zigong f5: verdict changed share; median |d log O:E| | 2% ; 0.048 | `results/analysis/posthoc_labels_verdicts.csv` | set==zigong, contrast==f5 |
| PH3: zigong landmark: verdict changed share; median |d log O:E| | 2% ; 0.161 | `results/analysis/posthoc_labels_verdicts.csv` | set==zigong, contrast==landmark |
| PH3: zigong endpoint: verdict changed share; median |d log O:E| | 2% ; 0.230 | `results/analysis/posthoc_labels_verdicts.csv` | set==zigong, contrast==endpoint |
| PH3: sicdb f2: verdict changed share; median |d log O:E| | 52% ; 0.049 | `results/analysis/posthoc_labels_verdicts.csv` | set==sicdb, contrast==f2 |
| PH3: sicdb f3: verdict changed share; median |d log O:E| | 2% ; 0.011 | `results/analysis/posthoc_labels_verdicts.csv` | set==sicdb, contrast==f3 |
| PH3: sicdb f4: verdict changed share; median |d log O:E| | 2% ; 0.004 | `results/analysis/posthoc_labels_verdicts.csv` | set==sicdb, contrast==f4 |
| PH3: sicdb f5: verdict changed share; median |d log O:E| | 1% ; 0.010 | `results/analysis/posthoc_labels_verdicts.csv` | set==sicdb, contrast==f5 |
| PH3: sicdb landmark: verdict changed share; median |d log O:E| | 2% ; 0.017 | `results/analysis/posthoc_labels_verdicts.csv` | set==sicdb, contrast==landmark |
| PH3: sicdb endpoint: verdict changed share; median |d log O:E| | 48% ; 0.074 | `results/analysis/posthoc_labels_verdicts.csv` | set==sicdb, contrast==endpoint |
| PH3: inspire f2: verdict changed share; median |d log O:E| | 8% ; 0.095 | `results/analysis/posthoc_labels_verdicts.csv` | set==inspire, contrast==f2 |
| PH3: inspire f3: verdict changed share; median |d log O:E| | 3% ; 0.043 | `results/analysis/posthoc_labels_verdicts.csv` | set==inspire, contrast==f3 |
| PH3: inspire f4: verdict changed share; median |d log O:E| | 2% ; 0.013 | `results/analysis/posthoc_labels_verdicts.csv` | set==inspire, contrast==f4 |
| PH3: inspire f5: verdict changed share; median |d log O:E| | 5% ; 0.013 | `results/analysis/posthoc_labels_verdicts.csv` | set==inspire, contrast==f5 |
| PH3: inspire landmark: verdict changed share; median |d log O:E| | 8% ; 0.029 | `results/analysis/posthoc_labels_verdicts.csv` | set==inspire, contrast==landmark |
| PH3: inspire endpoint: verdict changed share; median |d log O:E| | 8% ; 0.293 | `results/analysis/posthoc_labels_verdicts.csv` | set==inspire, contrast==endpoint |
| PH3: test|eicu database: verdict changed share; median |d log O:E| | 69% ; 0.056 | `results/analysis/posthoc_labels_verdicts.csv` | set==test|eicu, contrast==database |
| PH3: test|nwicu database: verdict changed share; median |d log O:E| | 27% ; 0.048 | `results/analysis/posthoc_labels_verdicts.csv` | set==test|nwicu, contrast==database |
| PH3: test|zigong database: verdict changed share; median |d log O:E| | 28% ; 0.256 | `results/analysis/posthoc_labels_verdicts.csv` | set==test|zigong, contrast==database |
| PH3: test|sicdb database: verdict changed share; median |d log O:E| | 14% ; 0.075 | `results/analysis/posthoc_labels_verdicts.csv` | set==test|sicdb, contrast==database |
| PH3: test|inspire database: verdict changed share; median |d log O:E| | 31% ; 0.100 | `results/analysis/posthoc_labels_verdicts.csv` | set==test|inspire, contrast==database |
| PH3: eicu|nwicu database: verdict changed share; median |d log O:E| | 95% ; 0.102 | `results/analysis/posthoc_labels_verdicts.csv` | set==eicu|nwicu, contrast==database |
| PH3: eicu|zigong database: verdict changed share; median |d log O:E| | 96% ; 0.222 | `results/analysis/posthoc_labels_verdicts.csv` | set==eicu|zigong, contrast==database |
| PH3: eicu|sicdb database: verdict changed share; median |d log O:E| | 70% ; 0.049 | `results/analysis/posthoc_labels_verdicts.csv` | set==eicu|sicdb, contrast==database |
| PH3: eicu|inspire database: verdict changed share; median |d log O:E| | 98% ; 0.089 | `results/analysis/posthoc_labels_verdicts.csv` | set==eicu|inspire, contrast==database |
| PH3: nwicu|zigong database: verdict changed share; median |d log O:E| | 6% ; 0.247 | `results/analysis/posthoc_labels_verdicts.csv` | set==nwicu|zigong, contrast==database |
| PH3: nwicu|sicdb database: verdict changed share; median |d log O:E| | 25% ; 0.126 | `results/analysis/posthoc_labels_verdicts.csv` | set==nwicu|sicdb, contrast==database |
| PH3: nwicu|inspire database: verdict changed share; median |d log O:E| | 6% ; 0.080 | `results/analysis/posthoc_labels_verdicts.csv` | set==nwicu|inspire, contrast==database |
| PH3: zigong|sicdb database: verdict changed share; median |d log O:E| | 27% ; 0.201 | `results/analysis/posthoc_labels_verdicts.csv` | set==zigong|sicdb, contrast==database |
| PH3: zigong|inspire database: verdict changed share; median |d log O:E| | 5% ; 0.282 | `results/analysis/posthoc_labels_verdicts.csv` | set==zigong|inspire, contrast==database |
| PH3: sicdb|inspire database: verdict changed share; median |d log O:E| | 30% ; 0.123 | `results/analysis/posthoc_labels_verdicts.csv` | set==sicdb|inspire, contrast==database |
