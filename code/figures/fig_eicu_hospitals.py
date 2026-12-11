"""Draft figure: between-hospital (eICU) vs between-pipeline variation, from results/analysis/eicu_hospital_*.csv.
a) per-hospital O:E (reference twin pipeline, LightGBM) with pooled estimate and 95% prediction interval;
b) between-hospital SD (tau, median over all fits) vs between-pipeline SD per metric and model.
Output: results/figures/fig_eicu_hospitals.png/.pdf
"""
import os, sys
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from palette import BLUE, VERMILION, GREY, INK, BAND  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(HERE)); A = os.path.join(ROOT, "results", "analysis")
st = os.path.join(HERE, "journal.mplstyle")
if os.path.exists(st):
    plt.style.use(st)
h = pd.read_csv(os.path.join(A, "eicu_hospital_primary.csv")); h = h[h.model == "lgbm"].sort_values("log_oe")
p = pd.read_csv(os.path.join(A, "eicu_hospital_pooled.csv")); p = p[(p.model == "lgbm") & (p.metric == "log_oe")].iloc[0]
t = pd.read_csv(os.path.join(A, "eicu_hospital_tau_all.csv"))
fig, (a1, a2) = plt.subplots(1, 2, figsize=(7.2, 3.4), gridspec_kw={"width_ratios": [1.2, 1]})
y = np.arange(len(h))
a1.axvspan(np.exp(p.pi_lo95), np.exp(p.pi_hi95), color=BAND, zorder=0, label="95% prediction interval")
a1.errorbar(np.exp(h.log_oe), y, xerr=[np.exp(h.log_oe) - np.exp(h.log_oe - 1.96 * h.log_oe_se),
            np.exp(h.log_oe + 1.96 * h.log_oe_se) - np.exp(h.log_oe)], fmt="o", ms=3, color=BLUE, lw=0.8, capsize=0)
a1.axvline(np.exp(p.pooled), color=INK, lw=0.9, label="Pooled"); a1.axvline(1, color=GREY, lw=0.6)
a1.set_xscale("log"); a1.set_xticks([0.3, 0.5, 1, 2, 3]); a1.set_xticklabels(["0.3", "0.5", "1", "2", "3"])
a1.minorticks_off(); a1.set_yticks([]); a1.set_xlabel("Observed:expected deaths (log scale)")
a1.set_ylabel(f"eICU hospitals with ≥10 deaths (n = {len(h)})")
a1.set_title("a  Calibration-in-the-large by hospital", loc="left", fontsize=9); a1.legend(frameon=False, fontsize=7)
m = t.groupby(["model", "metric"])[["tau", "between_pipeline_sd"]].median().reset_index()
lab = {"auroc": "AUROC", "log_oe": "log O:E", "slope": "Slope"}
m["l"] = m.metric.map(lab) + " · " + m.model.map({"lgbm": "LightGBM", "lr": "LR"})
yy = np.arange(len(m))
a2.barh(yy + 0.18, m.tau, 0.34, color=VERMILION, label="Between hospitals (τ)")
a2.barh(yy - 0.18, m.between_pipeline_sd, 0.34, color=BLUE, label="Between pipelines (SD)")
a2.set_yticks(yy); a2.set_yticklabels(m.l); a2.invert_yaxis(); a2.set_xlabel("Standard deviation")
a2.set_title("b  Hospitals vs pipeline choices", loc="left", fontsize=9); a2.legend(frameon=False, fontsize=7)
for ax in (a1, a2):
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
fig.tight_layout()
for e in ("png", "pdf"):
    fig.savefig(os.path.join(ROOT, "results", "figures", f"fig_eicu_hospitals.{e}"), dpi=300, bbox_inches="tight")
print("written fig_eicu_hospitals")
