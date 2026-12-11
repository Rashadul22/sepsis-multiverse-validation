# SICdb harmonisation decisions (draft, 29 Nov 2026; written BEFORE any SICdb outcome model was scored)

Source: aggregates in results/sicdb/ (code/external/sicdb_inspect.py) and the SICdb Documentation.pdf (v1.0.8).
These rules go into the docstring of code/external/sicdb_extract.py before scoring (amendment A3).

1. **Units / level of care.** SICdb includes intermediate-care wards (INIC, INID: no invasive ventilation, CRRT or
   ECMO; documentation: patients only on these units "did not receive high level intensive care"). MIMIC-IV and
   eICU-CRD contain ICU stays only. Decision: a case is an ICU stay if unitlog or cases.HospitalUnit shows a
   high-level ICU unit (CWIN, INBD, INCV, CWCV). First adult cases: 21,441 -> 10,717 on high-level units.
2. **First stay, adults.** First case per PatientID by OffsetAfterFirstAdmission; AgeOnAdmission >= 18 (ages are
   binned by 5 years, over 90 set to 90; age as predictor uses the binned value).
3. **Time zero / ICU admission.** Offsets are seconds from the first Metavision admission (may include preceding
   surgery); ICU admission = cases.ICUOffset. Landmark L = ICUOffset + 24 h, or suspicion time + 24 h.
4. **Outcomes.** Hospital death = HospitalDischargeType 'Sterbefall' (day resolution: HospitalDischargeDay;
   death must be after t0, using OffsetOfDeath when present). ICU death = DischargeState 'verstorben'; 'Unknown'
   (n=2,149 of all cases) treated as alive at ICU discharge unless OffsetOfDeath <= TimeOfStay + 6 h (protocol
   tolerance). 30-day death (protocol sensitivity, MIMIC-IV/SICdb) from OffsetOfDeath.
5. **Antibiotics.** Systemic antibiotics by name from the same list as the other extractors (cefuroxime,
   cefazolin, piperacillin/tazobactam, ampicillin/sulbactam, meropenem, vancomycin, ...). Erythromycin is
   EXCLUDED when given as a single low dose? -> decision: follow the MIMIC-IV list exactly (check whether
   erythromycin is in it; in ICUs it is often a prokinetic). SICdb is largely post-surgical: perioperative
   prophylaxis (cefazolin, cefuroxime) is frequent, so the prophylaxis factor F2 is expected to matter here.
6. **SOFA.** 5 of 6 components (no GCS; CNS component scored as missing, handled by factor F5 like other databases
   without GCS). SICdb's own processed SOFA field (DataID 3139) is NOT used (computed independently, same code as
   the other databases).
7. **Culture.** No microbiology -> antibiotic+culture pipelines "not computable".
8. **Leakage blacklist.** Do not use saps3, ICD10Main/Text, DiagnosisT2, AdmissionFormHasSepsis, discharge fields,
   KDIGO processed fields, or the processed SOFA as predictors.

Open item before extraction: confirm the antibiotic name list against code/external/eicu_extract.py and the MIMIC-IV
list (item 5).
