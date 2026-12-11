"""Build the LOCAL public-release folder release/ (code + aggregate results only). Nothing is uploaded by this script.

Version 2 (12 Dec 2026; v1 in code/release/_old_20261212/). Rules (project rules, PhysioNet data use agreements):
- No row-level data: data/ and models/ are never copied; any CSV with a patient, stay or admission identifier column
  stops the build; bootstrap .npz files may only hold metric replicates (keys names/boot/metrics).
- Small cells: in every CSV, count-like integer columns (n, deaths, stays, events, fits, pairs, hospitals, ...) with
  values 1-9 are written as "<10". Other integer columns with values 1-9 are listed in release/PRIVACY_CHECK.txt for a
  human look.
- Frozen models are represented by their sha256 (frozen_models_MANIFEST.csv), not by the files.
- Excluded: results/*/inspect_* (raw dictionaries of restricted databases), *.lock, _old_* folders, pilot results, logs.
Outputs: release/ with README.md, LICENSE, LICENSE-results.md, CITATION.cff, .zenodo.json, .gitignore, code/, results/,
docs/, frozen_models_MANIFEST.csv, MANIFEST.csv (sha256 of every file), PRIVACY_CHECK.txt.
Run: .venv\\Scripts\\python.exe code\\release\\make_release.py
"""
import hashlib, json, os, re, shutil, sys
import numpy as np
import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(ROOT, "release")
SETS = ["dev", "test", "eicu", "nwicu", "zigong", "sicdb", "inspire", "analysis"]
ID_COLS = {"stay_id", "subject_id", "hadm_id", "patientunitstayid", "patienthealthsystemstayid", "uniquepid", "caseid",
           "patientid", "patient_id", "op_id", "admissionid", "icustay_id"}
COUNT_RE = re.compile(r"(^n$|^n_|_n$|^k$|death|stay|event|fits?$|pairs?$|hospitals?$|count|^[AIU]$|^verd|lost|n_eval|"
                      r"n_adapt|patients)", re.I)
DOCS = ["logs/protocol_freeze_20261126.sha256", "docs/protocol.md", "docs/protocol_deviations.md", "docs/pilot_plan.md", "docs/pilot_results.md",
        "docs/posthoc_mismatch_hypothesis.md", "docs/posthoc_ph4_nb_thresholds.md", "docs/posthoc_ph5_ph10_npj_review.md",
        "docs/posthoc_ph11_ph13.md", "docs/sicdb_harmonisation_notes.md", "docs/claims_ledger.md"]
# counts of databases, hospitals, metrics or pipelines (not of patients) are kept as they are
NOT_PATIENT = {"k", "hospitals", "n_databases", "n_primary_metrics_lo95_ge_0.10", "A", "U", "I", "n_hosp_small_not_reported"}
sha = lambda p: hashlib.sha256(open(p, "rb").read()).hexdigest()

if os.path.exists(OUT):
    sys.exit("release/ exists: move it to results/_old_<date>/ first (nothing is deleted).")
review, suppressed = [], []


def is_int_col(s):
    v = pd.to_numeric(s, errors="coerce").dropna()
    return len(v) > 0 and np.all(np.isclose(v, np.round(v)))


def clean_csv(src, dst):
    d = pd.read_csv(src, low_memory=False)
    bad = ID_COLS & {c.lower() for c in d.columns}
    if bad:
        sys.exit(f"identifier column {bad} in {src}: build stopped")
    for c in d.columns:
        if not pd.api.types.is_numeric_dtype(d[c]) or not is_int_col(d[c]):
            continue
        small = d[c].between(1, 9)
        if not small.any():
            continue
        if COUNT_RE.search(str(c)) and str(c) not in NOT_PATIENT:
            d[c] = d[c].astype(object).where(~small, "<10"); suppressed.append(f"{os.path.relpath(dst, OUT)}: {c} ({int(small.sum())} cells)")
        else:
            review.append(f"{os.path.relpath(dst, OUT)}: {c} has {int(small.sum())} values 1-9 (not count-like, kept)")
    os.makedirs(os.path.dirname(dst), exist_ok=True); d.to_csv(dst, index=False)


def check_npz(p):
    z = np.load(p, allow_pickle=False)
    if not set(z.files) <= {"names", "boot", "metrics"}:
        sys.exit(f"unexpected arrays {z.files} in {p}: build stopped")


# code
shutil.copytree(os.path.join(ROOT, "code"), os.path.join(OUT, "code"),
                ignore=shutil.ignore_patterns("__pycache__", "*.pyc", "_old_*", "wording_map.json"))
# results (aggregates)
for s in SETS:
    src = os.path.join(ROOT, "results", s)
    if not os.path.isdir(src):
        continue
    for f in sorted(os.listdir(src)):
        p = os.path.join(src, f); dst = os.path.join(OUT, "results", s, f)
        if not os.path.isfile(p) or f.startswith("inspect_") or f.endswith(".lock"):
            continue
        if f.endswith(".csv"):
            clean_csv(p, dst)
        elif f.endswith(".npz"):
            check_npz(p); os.makedirs(os.path.dirname(dst), exist_ok=True); shutil.copy(p, dst)
        elif f.endswith((".json", ".md", ".txt")):
            os.makedirs(os.path.dirname(dst), exist_ok=True); shutil.copy(p, dst)
fsrc = os.path.join(ROOT, "results", "figures")
for f in sorted(os.listdir(fsrc)):
    p = os.path.join(fsrc, f); dst = os.path.join(OUT, "results", "figures", f)
    if not os.path.isfile(p):
        continue
    if f.endswith(".csv"):
        clean_csv(p, dst)
    elif f.endswith((".pdf", ".png")):
        os.makedirs(os.path.dirname(dst), exist_ok=True); shutil.copy(p, dst)
# docs and frozen-model hashes
for f in DOCS + ["code/pipeline/factors.yaml"]:
    if os.path.exists(os.path.join(ROOT, f)):
        dst = os.path.join(OUT, "docs", os.path.basename(f)); os.makedirs(os.path.dirname(dst), exist_ok=True)
        shutil.copy(os.path.join(ROOT, f), dst)
for man, name in [("models/MANIFEST.csv", "frozen_models_MANIFEST.csv"), ("models/ts/MANIFEST_TS.csv", "frozen_ts_models_MANIFEST.csv")]:
    if os.path.exists(os.path.join(ROOT, man)):
        shutil.copy(os.path.join(ROOT, man), os.path.join(OUT, name))
# templates (README, licences, citation, Zenodo metadata, .gitignore)
for f in os.listdir(os.path.join(HERE, "templates")):
    shutil.copy(os.path.join(HERE, "templates", f), os.path.join(OUT, f.replace("dot_", ".")))
# wording: internal file paths and tool names in comments/notes are replaced by neutral words (code/release/
# wording_map.json, not released); files hashed at the protocol freeze are never changed
FROZEN = {l.split()[1].lstrip("*") for l in open(os.path.join(ROOT, "logs", "protocol_freeze_20261126.sha256")) if l.strip()}
WMAP = json.load(open(os.path.join(HERE, "wording_map.json"), encoding="utf-8"))
used = set()
for dp, _, fs in os.walk(OUT):
    for f in fs:
        if not f.endswith((".py", ".md", ".yaml", ".txt", ".cff")):
            continue
        p = os.path.join(dp, f); rel = os.path.relpath(p, OUT).replace("\\", "/")
        if rel in FROZEN or rel.replace("docs/", "docs/", 1) in FROZEN:
            continue
        b = open(p, "rb").read(); t = b.decode("utf-8")
        for i, (o, n) in enumerate(WMAP):
            if o in t:
                t = t.replace(o, n); used.add(i)
        if t.encode("utf-8") != b:
            open(p, "wb").write(t.encode("utf-8"))
unused = [WMAP[i][0] for i in range(len(WMAP)) if i not in used]
if unused:
    sys.exit(f"wording map entries not found (sources changed?): {unused}")
# privacy report and manifest
with open(os.path.join(OUT, "PRIVACY_CHECK.txt"), "w", encoding="utf-8") as fh:
    fh.write("Release privacy check (generated by code/release/make_release.py)\n"
             "- No data/ or models/ files copied; identifier columns would have stopped the build.\n"
             "- Bootstrap .npz files hold metric replicates only (names, boot, metrics).\n\n"
             f"Suppressed to <10 ({len(suppressed)} columns):\n" + "\n".join(suppressed) +
             f"\n\nInteger columns with values 1-9 kept for review ({len(review)}):\n" + "\n".join(review) + "\n")
rows = [{"file": os.path.relpath(os.path.join(dp, f), OUT).replace("\\", "/"), "sha256": sha(os.path.join(dp, f)),
         "bytes": os.path.getsize(os.path.join(dp, f))} for dp, _, fs in os.walk(OUT) for f in fs]
pd.DataFrame(rows).sort_values("file").to_csv(os.path.join(OUT, "MANIFEST.csv"), index=False)
print(len(rows), "files,", round(sum(r["bytes"] for r in rows) / 1e6, 1), "MB in release/ (local only, nothing uploaded)")
print(len(suppressed), "columns suppressed;", len(review), "columns listed for review (PRIVACY_CHECK.txt)")
