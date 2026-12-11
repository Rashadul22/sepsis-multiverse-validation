"""Two design samples (A, B) for main Figure 3 (Shapley R2 decomposition) at final size (180 mm), Arial 7 pt.
Message: the database, not the pipeline, explained most of the variation in recalibrated external calibration.
A: stacked share bars (primary | post hoc without Zigong). B: point + 95% interval per factor group and metric.
Colours avoid red/green contrast (journal rule). Outputs: results/figures/samples/fig3_sample_A.png/.pdf,
fig3_sample_B.png/.pdf, fig3_data.csv.
"""
import os, sys
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from palette import BLUE, OCHRE, PURPLE, INK, GREY, LIGHT  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(HERE))
OUT = os.path.join(ROOT, "results", "figures", "samples"); os.makedirs(OUT, exist_ok=True)
plt.rcParams.update({"font.family": "Arial", "font.size": 7, "axes.linewidth": 0.6, "xtick.major.width": 0.6,
                     "ytick.major.width": 0.6, "axes.spines.top": False, "axes.spines.right": False,
                     "pdf.fonttype": 42})
MM = 1 / 25.4
r = pd.read_csv(os.path.join(ROOT, "results", "analysis", "p1_shapley.csv"))
r = r[(r.kind == "recal") & (r.analysis == "joint") & r.scope.isin(["common_support", "common_support_no_zigong"])]
r.to_csv(os.path.join(OUT, "fig3_data.csv"), index=False)
G = [("database", "Database", PURPLE), ("db_x_pipeline", "Database × pipeline", OCHRE),
     ("pipeline", "Pipeline choices", BLUE), ("model", "Model class", INK), ("residual", "Residual", LIGHT)]
MET = [("slope", "Calibration slope"), ("oe", "log O:E"), ("ici", "ICI"), ("dnb", "Net benefit (Δ)"),
       ("auroc", "AUROC")]
SC = [("common_support", "a", "All four databases (pre-specified)"),
      ("common_support_no_zigong", "b", "Without Zigong (post hoc)")]

# ---- Sample A: stacked bars
fig, axes = plt.subplots(1, 2, figsize=(180 * MM, 62 * MM), sharey=True)
for ax, (sc, let, title) in zip(axes, SC):
    q = r[r.scope == sc].set_index(["metric", "group"]).share
    left = np.zeros(len(MET))
    for g, lab, col in G:
        v = np.array([max(q.get((m, g), 0), 0) for m, _ in MET])
        ax.barh(range(len(MET)), v, left=left, color=col, edgecolor="white", linewidth=0.5, height=0.66, label=lab)
        for i, (vv, ll) in enumerate(zip(v, left)):
            if vv >= 0.12 and g != "residual":
                ax.text(ll + vv / 2, i, f"{vv:.2f}", ha="center", va="center", fontsize=6,
                        color="white" if g in ("database", "pipeline", "model") else INK)
        left += v
    ax.set_yticks(range(len(MET))); ax.set_yticklabels([l for _, l in MET]); ax.invert_yaxis()
    ax.set_xlim(0, 1); ax.set_xlabel("Share of variance (Shapley R²)")
    ax.text(-0.02, 1.08, let, transform=ax.transAxes, fontsize=8, fontweight="bold", ha="right")
    ax.set_title(title, loc="left", fontsize=7)
h, l = axes[0].get_legend_handles_labels()
fig.legend(h, l, ncol=5, frameon=False, loc="lower center", bbox_to_anchor=(0.5, -0.02), fontsize=6.5,
           handlelength=1.2, columnspacing=1.2)
fig.tight_layout(rect=(0, 0.08, 1, 1))
for e in ("png", "pdf"):
    fig.savefig(os.path.join(OUT, f"fig3_sample_A.{e}"), dpi=600)
plt.close(fig)

# ---- Sample B: point + interval per group, one small panel per metric, both scopes
fig, axes = plt.subplots(1, 4, figsize=(180 * MM, 58 * MM), sharey=True)
GB = G[:4]
for ax, (m, mlab) in zip(axes, MET[1:]):
    for k, (sc, _, lab) in enumerate(SC):
        q = r[(r.scope == sc) & (r.metric == m)].set_index("group")
        for i, (g, glab, col) in enumerate(GB):
            y = i + (-0.14 if k == 0 else 0.14)
            ax.plot([q.lo95[g], q.hi95[g]], [y, y], color=col, lw=1.1, solid_capstyle="butt")
            ax.plot(q.share[g], y, "o", ms=3.6, mfc=col if k == 0 else "white", mec=col, mew=0.9)
    ax.axvline(0.10, color=GREY, lw=0.5); ax.set_xlim(-0.02, 1); ax.set_xticks([0, 0.5, 1])
    ax.set_title(mlab, fontsize=7); ax.set_yticks(range(len(GB))); ax.set_yticklabels([g[1] for g in GB])
    ax.invert_yaxis()
for ax in axes[1:]:
    ax.tick_params(labelleft=False)
fig.supxlabel("Share of variance (Shapley R²), point and 95% bootstrap interval", fontsize=7, y=0.1)
from matplotlib.lines import Line2D
fig.legend([Line2D([], [], marker="o", ls="", mfc=INK, mec=INK, ms=4),
            Line2D([], [], marker="o", ls="", mfc="white", mec=INK, ms=4),
            Line2D([], [], color=GREY, lw=0.8)],
           ["All four databases (pre-specified)", "Without Zigong (post hoc)", "0.10: pre-specified 'material' threshold"],
           ncol=3, frameon=False, loc="lower center", bbox_to_anchor=(0.5, -0.02), fontsize=6.5)
fig.subplots_adjust(left=0.15, right=0.99, top=0.9, bottom=0.27, wspace=0.12)
for e in ("png", "pdf"):
    fig.savefig(os.path.join(OUT, f"fig3_sample_B.{e}"), dpi=600)
print("samples written")
