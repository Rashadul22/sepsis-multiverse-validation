"""Draft Figure: Shapley R2 shares of external-performance variation (P1), from results/analysis/p1_shapley.csv.
Panel a: primary (common support, all scored databases); panel b: post hoc sensitivity without Zigong.
Output: results/figures/fig_p1_shapley.png/.pdf
"""
import os, sys
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from palette import BLUE, VERMILION, GREEN, OCHRE, LIGHT, INK  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(HERE))
OUT = os.path.join(ROOT, "results", "figures"); os.makedirs(OUT, exist_ok=True)
st = os.path.join(HERE, "journal.mplstyle")
if os.path.exists(st):
    plt.style.use(st)
r = pd.read_csv(os.path.join(ROOT, "results", "analysis", "p1_shapley.csv"))
G = [("pipeline", "Pipeline choices", BLUE), ("db_x_pipeline", "Database × pipeline", GREEN),
     ("database", "Database", VERMILION), ("model", "Model class", OCHRE), ("residual", "Residual", LIGHT)]
M = [("slope", "Calibration slope"), ("oe", "log O:E"), ("ici", "ICI"), ("dnb", "Net benefit (Δ)"), ("auroc", "AUROC")]
fig, axes = plt.subplots(1, 2, figsize=(7.2, 2.9), sharey=True)
for ax, (scope, title) in zip(axes, [("common_support", "a  All scored databases (primary)"),
                                     ("common_support_no_zigong", "b  Without Zigong (post hoc)")]):
    q = r[(r.scope == scope) & (r.kind == "recal") & (r.analysis == "joint")].set_index(["metric", "group"]).share
    left = [0.0] * len(M)
    for g, lab, col in G:
        v = [max(q.get((m, g), 0), 0) for m, _ in M]
        ax.barh(range(len(M)), v, left=left, color=col, edgecolor="white", linewidth=0.6, label=lab, height=0.68)
        left = [a + b for a, b in zip(left, v)]
    ax.set_yticks(range(len(M))); ax.set_yticklabels([l for _, l in M]); ax.invert_yaxis()
    ax.set_xlim(0, 1); ax.set_xlabel("Share of variance (Shapley R²)"); ax.set_title(title, loc="left", fontsize=9, color=INK)
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
fig.tight_layout(rect=(0, 0, 1, 0.9))
h, l = axes[0].get_legend_handles_labels()
fig.legend(h, l, ncol=5, fontsize=7, frameon=False, loc="upper center", bbox_to_anchor=(0.5, 1.0))
for ext in ("png", "pdf"):
    fig.savefig(os.path.join(OUT, f"fig_p1_shapley.{ext}"), dpi=300, bbox_inches="tight")
print("written results/figures/fig_p1_shapley.png")
