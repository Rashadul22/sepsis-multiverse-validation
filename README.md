# Multiverse analysis shows databases outweigh cohort definitions in external validation of sepsis mortality models

Code and aggregate results for the pre-registered multiverse study of the same title (manuscript under review;
preprint DOI to be added).

- Pre-registration: https://osf.io/z3kpm
- Archived release: https://doi.org/10.5281/zenodo.25084328 (version 1.0.0)
- Code repository: https://github.com/Rashadul22/sepsis-multiverse-validation

## What the study did
Eight binary analytic choices (infection evidence, prophylaxis rule, SOFA window, baseline SOFA, missing SOFA,
landmark, endpoint, missing-data encoding) define 256 pipelines. For each, logistic regression and LightGBM were
trained once on the MIMIC-IV development split, frozen and hashed, and scored once in the MIMIC-IV locked test and five
external databases (eICU-CRD, NWICU, Zigong, SICdb, INSPIRE). Variation in recalibrated calibration and net benefit was
decomposed into database, pipeline, database x pipeline and model shares (Shapley R2, joint patient-level bootstrap).

## Contents
| Folder / file | What it holds |
|---|---|
| `code/pilot/` | MIMIC-IV extraction (BigQuery), concept building, pilot analyses; `pipeline_cohorts.py` builds every cohort |
| `code/pipeline/` | Sepsis-3 cohort definitions (`sepsis_sofa.py`), the 8 factors (`factors.yaml`), hourly sequences |
| `code/external/` | Extraction and harmonisation of eICU-CRD, NWICU, Zigong, SICdb and INSPIRE |
| `code/stage4/` | Tuning, one-time training and freezing (`train_freeze.py`, `train_gru.py`), frozen hyperparameters |
| `code/stage5/` | One-time scoring of the frozen models (`evaluate.py`, `evaluate_ts.py`) |
| `code/leakage_audit.py`, `code/tests/` | Availability-time leakage audit run before training |
| `code/analysis/` | Primary decomposition (`p1_shapley.py`), secondary and post hoc analyses (PH1-PH13), tables, claims ledger |
| `code/figures/`, `code/manuscript/` | Every figure, table and manuscript number is generated from the results files |
| `results/` | Aggregate results only: metrics per pipeline, model and database, bootstrap replicates of the metrics, analysis outputs, figures with their source data |
| `docs/` | Protocol, deviations and amendments, pilot plan and results, post hoc hypotheses (written before each run), claims ledger, freeze hash log |
| `frozen_models_MANIFEST.csv`, `frozen_ts_models_MANIFEST.csv` | sha256 of every frozen model (model files are not included) |
| `MANIFEST.csv` | sha256 of every file in this release |
| `PRIVACY_CHECK.txt` | What was suppressed or checked before release |

## Data access and privacy
No patient-level data are included. All six databases are available from PhysioNet (https://physionet.org) to
credentialed users who sign each data use agreement; the extraction scripts rebuild every cohort from the source
tables. Counts from 1 to 9 in the results are shown as "<10". The trained models are not distributed here because they
were fitted to credentialed data; their hashes allow any copy to be verified.

## Reproducing
Python 3.13; exact package versions in `code/requirements_lock.txt` (`pip install -r code/requirements_lock.txt`).
Order: (1) `code/pilot/extract_pilot.py` (MIMIC-IV via BigQuery; needs a linked PhysioNet account and a billing
project) and the `code/external/*_extract.py` scripts; (2) `code/pilot/pipeline_cohorts.py` per database
(`SEPSIS_SET=<set>`); (3) `code/stage4/tune.py`, `train_freeze.py`, `train_gru.py` on development data; (4)
`code/stage5/evaluate.py` and `evaluate_ts.py` once per evaluation set (guards refuse a second scoring); (5)
`code/analysis/*.py`, then `code/figures/*.py` and `code/manuscript/*.py`. Each script's header states its inputs,
outputs and command; each writes a log with date, input hashes, seed, n and runtime. Seeds: 20261125 (split,
bootstrap), others stated in each script. Most steps run on a laptop CPU; the GRU module used one GPU.

## Licence
Code: MIT (`LICENSE`). Aggregate results, figures and documents: CC BY 4.0 (`LICENSE-results.md`).

## Citation
See `CITATION.cff`. Please also cite the source databases (MIMIC-IV, eICU-CRD, NWICU, Zigong, SICdb, INSPIRE) and
PhysioNet.
