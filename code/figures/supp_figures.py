"""Supplementary figures (28 Nov 2026), 180 mm, Arial, palette.py.
SF1 Shapley R2 share per factor group: recalibrated (filled) vs unrecalibrated (open), common support
    (results/analysis/p1_shapley.csv; S2).
SF2 eICU-CRD hospitals: O:E, calibration slope and AUROC per hospital for both model classes, reference pipeline
    (results/analysis/eicu_hospital_primary.csv, eicu_hospital_pooled.csv).
Outputs results/figures/supp/sfig*.pdf/.png + *_data.csv; PDFs copied to docs/manuscript/latex/supp/.
"""
import os, shutil, sys
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.lines import Line2D
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from palette import BLUE, OCHRE, PURPLE, INK, GREY, VERMILION  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(HERE)); A = os.path.join(ROOT, "results", "analysis")
OUT = os.path.join(ROOT, "results", "figures", "supp"); os.makedirs(OUT, exist_ok=True)
LX = os.path.join(ROOT, "docs", "manuscript", "latex", "supp")
plt.rcParams.update({"font.family": "Arial", "font.size": 6.5, "axes.linewidth": 0.6, "xtick.major.width": 0.6,
                     "ytick.major.width": 0.6, "axes.spines.top": False, "axes.spines.right": False,
                     "pdf.fonttype": 42})
MM = 1 / 25.4


def save(fig, name, data):
    data.to_csv(os.path.join(OUT, f"{name}_data.csv"), index=False)
    for e in ("pdf", "png"):
        fig.savefig(os.path.join(OUT, f"{name}.{e}"), dpi=600)
    shutil.copy(os.path.join(OUT, f"{name}.pdf"), LX); plt.close(fig); print("written", name)


# SF1
r = pd.read_csv(os.path.join(A, "p1_shapley.csv"))
r = r[(r.analysis == "joint") & (r.scope == "common_support")]
G = [("model", "Model class", "#6E6E6E"), ("pipeline", "Pipeline choices", VERMILION),  # 11 Dec: same colours as Fig 3
     ("db_x_pipeline", "Database × pipeline", "#B3B3B3"), ("database", "Database", INK)]
MET = [("slope", "Calibration slope"), ("oe", "log O:E"), ("ici", "ICI"), ("dnb", "Net benefit (Δ)")]
fig, axes = plt.subplots(1, 4, figsize=(180 * MM, 56 * MM), sharey=True)
for j, (ax, (m, ml)) in enumerate(zip(axes, MET)):
    for k, kind in enumerate(["recal", "raw"]):
        q = r[(r.kind == kind) & (r.metric == m)].set_index("group")
        for i, (g, _, col) in enumerate(G):
            y = i + (-0.14 if k == 0 else 0.14)
            ax.plot([q.lo95[g], q.hi95[g]], [y, y], color=col, lw=1.1, solid_capstyle="butt")
            ax.plot(q.share[g], y, "o", ms=3.6, mfc=col if k == 0 else "white", mec=col, mew=0.9)
    ax.axvline(0.10, color=GREY, lw=0.5); ax.set_xlim(-0.02, 1.02); ax.set_xticks([0, 0.5, 1])
    ax.set_xticklabels(["0", "0.5", "1"]); ax.set_title(ml, fontsize=7)
    ax.set_yticks(range(len(G))); ax.set_yticklabels([g[1] for g in G])
    ax.text(-0.05 if j else -0.74, 1.07, "abcd"[j], transform=ax.transAxes, fontsize=8, fontweight="bold")
    if j:
        ax.tick_params(labelleft=False)
axes[0].invert_yaxis()
fig.supxlabel("Share of variance (Shapley R²), point and 95% bootstrap interval", fontsize=7, y=0.1)
fig.legend([Line2D([], [], marker="o", ls="", mfc=INK, mec=INK, ms=4),
            Line2D([], [], marker="o", ls="", mfc="white", mec=INK, ms=4), Line2D([], [], color=GREY, lw=0.8)],
           ["After local recalibration (primary)", "Before recalibration (frozen model as transported)",
            "0.10: materiality threshold"], ncol=3, frameon=False, loc="lower center", bbox_to_anchor=(0.5, -0.02),
           fontsize=6.5)
fig.subplots_adjust(left=0.15, right=0.99, top=0.88, bottom=0.28, wspace=0.14)
save(fig, "sfig1_shapley_raw", r[r.metric.isin([m for m, _ in MET])])

# SF2
h = pd.read_csv(os.path.join(A, "eicu_hospital_primary.csv"))
pl = pd.read_csv(os.path.join(A, "eicu_hospital_pooled.csv"))
PAN = [("log_oe", "O:E (log scale)", True), ("slope", "Calibration slope", False), ("auroc", "AUROC", False)]
fig, axes = plt.subplots(2, 3, figsize=(180 * MM, 150 * MM))
for i, (m, ml) in enumerate([("lgbm", "LightGBM"), ("lr", "Logistic regression")]):
    hm = h[h.model == m].sort_values("log_oe").reset_index(drop=True)
    for j, (met, lab, lg) in enumerate(PAN):
        ax = axes[i, j]; q = pl[(pl.model == m) & (pl.metric == met)].iloc[0]
        est, se = hm[met], hm[f"{met}_se"]
        lo, hi = est - 1.96 * se, est + 1.96 * se
        tr = np.exp if lg else (lambda v: v)
        y = np.arange(len(hm))
        ax.axvspan(tr(q.pi_lo95), tr(q.pi_hi95), color=OCHRE, alpha=0.13, lw=0)
        ax.hlines(y, tr(lo), tr(hi), color=OCHRE, lw=0.6)
        ax.plot(tr(est), y, "o", ms=2.4, color=OCHRE)
        yp = len(hm) + 1
        ax.add_patch(plt.Polygon([(tr(q.lo95), yp), (tr(q.pooled), yp - 0.7), (tr(q.hi95), yp),
                                  (tr(q.pooled), yp + 0.7)], color=INK))
        ax.axvline(1 if met != "auroc" else 0.5, color=GREY, lw=0.5)
        if lg:
            ax.set_xscale("log"); ax.set_xlim(0.2, 5); ax.set_xticks([0.25, 0.5, 1, 2, 4])
            ax.set_xticklabels(["0.25", "0.5", "1", "2", "4"]); ax.minorticks_off()
        elif met == "slope":
            ax.set_xlim(-0.5, 3.5)
        else:
            ax.set_xlim(0.45, 1.0)
        ax.set_yticks([]); ax.spines["left"].set_visible(False); ax.set_ylim(yp + 1.5, -1)
        ax.set_xlabel(lab); ax.set_title(f"{ml}", fontsize=6.8, loc="left")
        ax.text(-0.04, 1.06, "abcdef"[i * 3 + j], transform=ax.transAxes, fontsize=8, fontweight="bold")
fig.subplots_adjust(left=0.04, right=0.98, top=0.95, bottom=0.06, wspace=0.12, hspace=0.25)
save(fig, "sfig2_eicu_hospitals", h)
