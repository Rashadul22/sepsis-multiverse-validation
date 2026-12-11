"""Own SOFA and Sepsis-3 variants (factors F1-F5, landmark L) for the pilot. See code/pipeline/factors.yaml.

All component values are taken by AVAILABILITY time (t_available <= window end) to stay leakage-free.
Input: concept long table from code/pilot/concepts.py plus urine/vaso/vent parquet files.
"""
from __future__ import annotations
import os
import numpy as np
import pandas as pd

H = pd.Timedelta(hours=1)
VASO = {221906: "norepinephrine", 221289: "epinephrine", 221662: "dopamine", 221653: "dobutamine"}


def load_aux(D):
    ur = pd.read_parquet(os.path.join(D, "urine.parquet"))
    ur = ur.rename(columns={"charttime": "t"}).assign(t=lambda x: pd.to_datetime(x.t))
    va = pd.read_parquet(os.path.join(D, "vaso.parquet"))
    va = va[va.itemid.isin(VASO)].copy()
    va["drug"] = va.itemid.map(VASO)
    w = va.patientweight.where(va.patientweight.between(20, 300), 80.0)
    va["dose"] = np.where(va.rateuom.str.contains("kg", na=False), va.rate, va.rate / w)
    va["t"] = pd.to_datetime(va.starttime)
    ve = pd.read_parquet(os.path.join(D, "vent.parquet"))
    ve = ve[ve.ventilation_status.isin(["InvasiveVent", "Tracheostomy"])]
    for k in ("starttime", "endtime"):
        ve[k] = pd.to_datetime(ve[k])
    return ur, va[["stay_id", "t", "drug", "dose"]], ve[["stay_id", "starttime", "endtime"]]


def _score(v, cuts):  # cuts ascending thresholds for scores 1..4 on "worse = higher" scale
    return np.select([v >= c for c in cuts[::-1]], [4, 3, 2, 1], 0).astype(float)


def sofa_window(ev, aux, win):
    """win: DataFrame stay_id, ws, we. Returns stay_id, sofa, n_components (observed) using worst values."""
    ur, va, ve = aux
    e = ev.merge(win, on="stay_id")
    e = e[(e.t_measured >= e.ws) & (e.t_available <= e.we)]
    g = lambda f, agg: e[e.feature == f].groupby("stay_id").value.agg(agg)
    out = pd.DataFrame(index=win.stay_id)
    out["coag"] = _score(-g("platelets", "min").reindex(out.index), [-150, -100, -50, -20])
    out["liver"] = _score(g("bilirubin", "max").reindex(out.index), [1.2, 2.0, 6.0, 12.0])
    out["renal_cr"] = _score(g("creatinine", "max").reindex(out.index), [1.2, 2.0, 3.5, 5.0])
    out["cns"] = _score(-g("gcs", "min").reindex(out.index), [-14, -12, -9, -5])
    mp = g("map", "min").reindex(out.index)
    # respiration: PaO2 / last FiO2 within 4 h before (default 21%), ventilation for scores 3-4
    pa = e[e.feature == "pao2"][["stay_id", "t_measured", "value"]].sort_values("t_measured")
    fi = ev[ev.feature == "fio2"][["stay_id", "t_measured", "value"]].sort_values("t_measured")
    pf = pd.merge_asof(pa, fi.rename(columns={"value": "fio2"}), on="t_measured", by="stay_id",
                       tolerance=4 * H, direction="backward")
    pf["ratio"] = pf.value / (pf.fio2.fillna(21) / 100)
    pf = pf.reset_index(drop=True); pf["rid"] = pf.index
    vv = pf[["rid", "stay_id", "t_measured"]].merge(ve, on="stay_id", how="inner")
    vv["vent"] = (vv.t_measured >= vv.starttime) & (vv.t_measured <= vv.endtime)
    pf["vent"] = vv.groupby("rid").vent.any().reindex(pf.rid).fillna(False).values
    pf["r"] = np.select([pf.ratio < 100, pf.ratio < 200, pf.ratio < 300, pf.ratio < 400], [4, 3, 2, 1], 0)
    pf.loc[(pf.r >= 3) & ~pf.vent.fillna(False).astype(bool), "r"] = 2
    out["resp"] = pf.groupby("stay_id").r.max().reindex(out.index)
    # cardiovascular
    v = va.merge(win, on="stay_id"); v = v[(v.t >= v.ws) & (v.t <= v.we)]
    d = v.pivot_table(index="stay_id", columns="drug", values="dose", aggfunc="max").reindex(out.index)
    for k in VASO.values():
        if k not in d:
            d[k] = np.nan
    cv = np.where(mp < 70, 1.0, np.where(mp.notna(), 0.0, np.nan))
    cv = np.where((d.dopamine <= 5) | d.dobutamine.notna(), 2, cv)
    cv = np.where((d.dopamine > 5) | (d.epinephrine <= 0.1) | (d.norepinephrine <= 0.1), 3, cv)
    cv = np.where((d.dopamine > 15) | (d.epinephrine > 0.1) | (d.norepinephrine > 0.1), 4, cv)
    out["cardio"] = cv
    # renal by urine output (scaled to 24 h if the window is >= 12 h)
    u = ur.merge(win, on="stay_id"); u = u[(u.t >= u.ws) & (u.t <= u.we)]
    hrs = ((win.set_index("stay_id").we - win.set_index("stay_id").ws) / H).reindex(out.index)
    u24 = u.groupby("stay_id").urineoutput.sum().reindex(out.index) / hrs * 24
    u24 = u24.where(hrs >= 12)
    out["renal_uo"] = np.select([u24 < 200, u24 < 500], [4, 3], 0).astype(float)
    out.loc[u24.isna(), "renal_uo"] = np.nan
    out["renal"] = out[["renal_cr", "renal_uo"]].max(axis=1, skipna=True)
    comps = ["resp", "coag", "liver", "cardio", "cns", "renal"]
    out.loc[g("platelets", "min").reindex(out.index).isna(), "coag"] = np.nan
    out.loc[g("bilirubin", "max").reindex(out.index).isna(), "liver"] = np.nan
    out.loc[g("creatinine", "max").reindex(out.index).isna() & u24.isna(), "renal"] = np.nan
    out.loc[g("gcs", "min").reindex(out.index).isna(), "cns"] = np.nan
    res = pd.DataFrame({"n_comp": out[comps].notna().sum(axis=1), "sofa": out[comps].fillna(0).sum(axis=1)})
    return res.reset_index()


def suspicion(ev, f1):
    ab = ev[ev.feature == "antibiotic"][["stay_id", "t_measured"]].rename(columns={"t_measured": "ta"})
    if f1 == "abx_only":
        ab = ab.sort_values(["stay_id", "ta"])
        ab["nxt"] = ab.groupby("stay_id").ta.shift(-1)
        hit = ab[(ab.nxt - ab.ta) <= 24 * H]
        return hit.groupby("stay_id").ta.min().rename("t_susp").reset_index()
    cx = ev[ev.feature == "culture_taken"][["stay_id", "t_measured"]].rename(columns={"t_measured": "tc"})
    p = ab.merge(cx, on="stay_id")
    p = p[(p.tc >= p.ta - 72 * H) & (p.tc <= p.ta + 24 * H)]
    p["t_susp"] = p[["ta", "tc"]].min(axis=1)
    return p.groupby("stay_id").t_susp.min().reset_index()


def sepsis_cohort(ev, aux, stays, f1, f2, f3, f4, f5, landmark):
    """stays: stay_id, intime, outtime, deathtime. Returns stay_id, t_susp, t0 for stays meeting the definition."""
    s = suspicion(ev, f1).merge(stays, on="stay_id")
    s["t0"] = s.intime + 24 * H if landmark == "icu24" else s.t_susp + 24 * H
    s = s[s.t_susp <= s.t0]                                     # suspicion known by t0
    a, b = (48, 24) if f3 == "w48_24" else (24, 12)
    win = pd.DataFrame({"stay_id": s.stay_id, "ws": s.t_susp - a * H,
                        "we": np.minimum(s.t_susp + b * H, s.t0)})
    so = sofa_window(ev, aux, win)
    if f4 == "prior24":
        bw = pd.DataFrame({"stay_id": win.stay_id, "ws": win.ws - 24 * H, "we": win.ws})
        base = sofa_window(ev, aux, bw).set_index("stay_id").sofa
    else:
        base = pd.Series(0.0, index=so.stay_id)
    so = so.set_index("stay_id")
    ok = (so.sofa - base.reindex(so.index).fillna(0)) >= 2
    if f5 == "min4of6":
        ok &= so.n_comp >= 4
    s = s.set_index("stay_id").loc[ok[ok].index]
    if f2 == "abx_2days":
        ab = ev[ev.feature == "antibiotic"].merge(s[["t0"]].reset_index(), on="stay_id")
        days = ab[ab.t_measured <= ab.t0].groupby("stay_id").t_measured.apply(lambda x: x.dt.normalize().nunique())
        s = s[days.reindex(s.index).fillna(0) >= 2]
    return s.reset_index()[["stay_id", "t_susp", "t0"]]
