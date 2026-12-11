"""Leakage audit (pilot_plan.md H2; rules from docs/knowledge/05_leakage_and_schemas.md A.4 and the project skill).

Input: a long feature table (one row per measurement used to build a feature) with columns
    stay_id, feature, t_measured, t_available, source_table, [date_only: bool]
and a t0 table with columns stay_id, t0 (one row per stay, for ONE pipeline).
All times are pandas datetimes. Window bounds are hours relative to t0 (window_end usually 0).

Rules (each returns counts only; no row-level output):
 R1 t0 present for every stay in the feature table.
 R2 availability: t_available <= t0 + window_end AND t_measured >= t0 + window_start.
 R3 blacklist: feature or source_table matches a never-allowed pattern (discharge codes, code status, outcome fields).
 R4 label components (cohort-defining variables, e.g. SOFA, antibiotics, cultures) only with t_measured < t0.
 R6 coarse time: date-only rows legal only if their date is strictly before the t0 date.
The audit FAILS if any rule has violations > 0 (tolerance 0).
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field

import pandas as pd

BLACKLIST = [
    r"icd", r"drg", r"charlson", r"elixhauser", r"code_?status", r"\bdnr\b", r"\bcmo\b", r"palliat", r"hospice",
    r"discharge_(location|destination|status)", r"\blos\b", r"length_of_stay", r"apache.*(pred|prob)",
    r"saps.*(pred|prob)", r"death", r"expire", r"mortality", r"activeupondischarge", r"diagnosisondeath",
]


@dataclass
class AuditConfig:
    window_start_h: float = -24.0
    window_end_h: float = 0.0
    label_components: list[str] = field(default_factory=lambda: ["sofa", "antibiotic", "culture", "suspicion"])
    blacklist: list[str] = field(default_factory=lambda: list(BLACKLIST))


def audit(features: pd.DataFrame, t0: pd.DataFrame, cfg: AuditConfig | None = None) -> dict:
    cfg = cfg or AuditConfig()
    f = features.merge(t0[["stay_id", "t0"]], on="stay_id", how="left")
    out: dict[str, object] = {"n_rows": int(len(f)), "n_stays": int(f["stay_id"].nunique())}

    missing_t0 = f["t0"].isna()
    out["R1_rows_without_t0"] = int(missing_t0.sum())
    g = f[~missing_t0]
    lo = g["t0"] + pd.to_timedelta(cfg.window_start_h, unit="h")
    hi = g["t0"] + pd.to_timedelta(cfg.window_end_h, unit="h")

    r2 = (g["t_available"] > hi) | (g["t_measured"] < lo) | g["t_available"].isna()
    out["R2_rows_outside_availability_window"] = int(r2.sum())

    pat = re.compile("|".join(cfg.blacklist).replace("(", "(?:").replace("(?:?:", "(?:"), re.IGNORECASE)
    r3 = g["feature"].str.contains(pat) | g["source_table"].fillna("").str.contains(pat)
    out["R3_rows_blacklisted"] = int(r3.sum())

    lab = re.compile("|".join(map(re.escape, cfg.label_components)), re.IGNORECASE)
    is_label = g["feature"].str.contains(lab)
    r4 = is_label & (g["t_measured"] >= g["t0"])
    out["R4_label_component_rows_at_or_after_t0"] = int(r4.sum())

    if "date_only" in g.columns:
        d = g["date_only"].fillna(False).astype(bool)
        r6 = d & (g["t_measured"].dt.normalize() >= g["t0"].dt.normalize())
        out["R6_date_only_rows_not_before_t0_date"] = int(r6.sum())
    else:
        out["R6_date_only_rows_not_before_t0_date"] = 0

    bad = r2 | r3 | r4
    out["features_flagged"] = sorted(g.loc[bad, "feature"].unique().tolist())
    out["PASS"] = all(v == 0 for k, v in out.items() if k.startswith("R"))
    return out
