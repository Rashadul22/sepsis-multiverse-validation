"""Hourly sequences for the secondary time-series module (protocol section 6). Shared by training and evaluation.

Window [t0-48 h, t0]; a value enters the hour bin of its AVAILABILITY time (t_available), last value per bin.
T2 = ffill_mean: forward fill, remaining gaps = training mean (0 after standardisation); channels = 20 values.
T2 = indicators: + 20 measurement masks + 20 hours-since-last (capped 48, /48).
Standardisation statistics come from the training rows only and are stored with the model.
Tabular lag/trend features for the LightGBM arm: last, value 6/12/24 h before t0, change over 24 h, min/max over 48 h
(+ number of measured hours and hours since last for T2 = indicators).
"""
import numpy as np
import pandas as pd

T = 48
H = pd.Timedelta(hours=1)


def hourly(ev, st, phys):
    """st: stay_id, t0. Returns raw (n, T, F) values with NaN, mask (n, T, F), stay order = st.stay_id."""
    e = ev[ev.feature.isin(phys)][["stay_id", "feature", "value", "t_available"]].merge(st, on="stay_id")
    e = e[(e.t_available <= e.t0) & (e.t_available > e.t0 - T * H)]
    e["h"] = (T - 1 - ((e.t0 - e.t_available) / H).astype(int)).clip(0, T - 1)
    e = e.sort_values("t_available")
    g = e.groupby(["stay_id", "h", "feature"]).value.last().unstack("feature").reindex(columns=phys)
    ids = st.stay_id.values
    full = g.reindex(pd.MultiIndex.from_product([ids, range(T)], names=["stay_id", "h"]))
    raw = full.values.reshape(len(ids), T, len(phys)).astype(np.float32)
    return raw, ~np.isnan(raw)


def ffill(raw):
    out = raw.copy()
    for t in range(1, out.shape[1]):
        m = np.isnan(out[:, t]); out[:, t][m] = out[:, t - 1][m]
    return out


def hours_since(mask):
    n, Tn, F = mask.shape; out = np.full((n, Tn, F), float(Tn), dtype=np.float32); last = np.full((n, F), np.nan)
    for t in range(Tn):
        last = np.where(mask[:, t], t, last); out[:, t] = np.where(np.isnan(last), Tn, t - last)
    return out


def fit_norm(raw):
    v = ffill(raw).reshape(-1, raw.shape[2])
    mu = np.nanmean(v, axis=0); sd = np.nanstd(v, axis=0); sd[~(sd > 0)] = 1
    return {"mu": np.nan_to_num(mu).tolist(), "sd": sd.tolist()}


def tensor(raw, mask, t2, norm):
    v = (ffill(raw) - np.array(norm["mu"], dtype=np.float32)) / np.array(norm["sd"], dtype=np.float32)
    v = np.nan_to_num(v, nan=0.0).astype(np.float32)
    if t2 == "ffill_mean":
        return v
    return np.concatenate([v, mask.astype(np.float32), hours_since(mask) / T], axis=2).astype(np.float32)


def lag_features(raw, mask, t2, phys):
    f = ffill(raw); d = {}
    with np.errstate(all="ignore"):
        for j, k in enumerate(phys):
            d[f"last_{k}"] = f[:, -1, j]
            for L in (6, 12, 24):
                d[f"lag{L}_{k}"] = f[:, -1 - L, j]
            d[f"chg24_{k}"] = f[:, -1, j] - f[:, -25, j]
            d[f"min48_{k}"] = np.nanmin(np.where(mask[:, :, j], raw[:, :, j], np.nan), axis=1)
            d[f"max48_{k}"] = np.nanmax(np.where(mask[:, :, j], raw[:, :, j], np.nan), axis=1)
            if t2 == "indicators":
                d[f"nmeas_{k}"] = mask[:, :, j].sum(axis=1)
                d[f"hsince_{k}"] = hours_since(mask[:, :, j:j + 1])[:, -1, 0]
    return pd.DataFrame(d)
