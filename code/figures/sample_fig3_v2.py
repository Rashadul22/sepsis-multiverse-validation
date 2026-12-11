"""Figure 3 redesign samples (11 Dec 2026), two designs at final width 180 mm, for the user to pick.
A: composition bars (where the variance goes) + robustness grid (material or not in every analysis set).
B: database vs pipeline share per metric (dumbbell with 95% intervals) + leave-one-database-out small multiples.
Source: results/analysis/p1_shapley.csv, posthoc_lodo_shapley.csv. Outputs: results/figures/sample_fig3_v2_A/B.png/.pdf
"""
import os, sys
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.patches import Rectangle
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from palette import BLUE, OCHRE, PURPLE, INK, GREY, LIGHT, NOTE  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(HERE)); OUT = os.path.join(ROOT, "results", "figures")
plt.rcParams.update({"font.family": "Arial", "font.size": 6.5, "axes.linewidth": 0.5, "xtick.major.width": 0.5,
                     "ytick.major.width": 0.5, "xtick.major.size": 2.5, "ytick.major.size": 2.5,
                     "axes.spines.top": False, "axes.spines.right": False, "pdf.fonttype": 42})
MM = 1 / 25.4
P = pd.read_csv(os.path.join(ROOT, "results", "analysis", "p1_shapley.csv"))
P = P[(P.kind == "recal") & (P.analysis == "joint")]
LO = pd.read_csv(os.path.join(ROOT, "results", "analysis", "posthoc_lodo_shapley.csv"))
LO = LO[LO.kind == "recal"]
MET = [("ici", "ICI"), ("oe", "log O:E"), ("dnb", "Net benefit"), ("slope", "Calibration slope"), ("auroc", "AUROC*")]
GRP = [("database", "Database", PURPLE), ("db_x_pipeline", "Database × pipeline", "#C9A6C6"),
       ("pipeline", "Pipeline choices", BLUE), ("model", "Model class", INK), ("residual", "Residual (noise)", LIGHT)]
DBN = {"test": "MIMIC-IV", "eicu": "eICU-CRD", "nwicu": "NWICU", "zigong": "Zigong", "sicdb": "SICdb", "inspire": "INSPIRE"}
PRIM = ["slope", "oe", "ici", "dnb"]


def letter(ax, x, y, l, t=""):
    fx, fy = ax.transAxes.transform((x, y)); fx, fy = ax.figure.transFigure.inverted().transform((fx, fy))
    ax.figure.text(fx, fy, l, fontsize=8, fontweight="bold", va="bottom")
    if t:
        ax.figure.text(fx + 0.018, fy, t, fontsize=7, fontweight="bold", va="bottom")


def material(df, group):
    d = df[(df.group == group) & df.metric.isin(PRIM)]
    return int((d.lo95 >= 0.10).sum()) >= 2


# ---------------- Sample A
fig = plt.figure(figsize=(180 * MM, 78 * MM))
ax = fig.add_axes([0.13, 0.20, 0.47, 0.66])
q = P[P.scope == "common_support"].set_index(["metric", "group"])
for i, (m, ml) in enumerate(MET):
    left = 0.0
    for g, gl, c in GRP:
        v = max(float(q.loc[(m, g), "share"]), 0.0)
        ax.barh(i, v, left=left, color=c, height=0.62, edgecolor="white", linewidth=0.4)
        if v >= 0.07:
            ax.text(left + v / 2, i, f"{v:.2f}", ha="center", va="center", fontsize=5.6,
                    color="white" if g in ("database", "pipeline", "model") else INK)
        left += v
ax.set_yticks(range(len(MET))); ax.set_yticklabels([l for _, l in MET]); ax.invert_yaxis()
ax.set_xlim(0, 1); ax.set_xticks([0, 0.25, 0.5, 0.75, 1]); ax.spines["left"].set_visible(False)
ax.tick_params(axis="y", length=0)
ax.set_xlabel("Share of variance across pipelines × databases × models (Shapley R²)")
for xk, (g, gl, c) in zip([0.0, 0.17, 0.43, 0.66, 0.84], GRP):
    ax.add_patch(Rectangle((xk, 1.05), 0.022, 0.045, transform=ax.transAxes, color=c, clip_on=False))
    ax.text(xk + 0.03, 1.072, gl, transform=ax.transAxes, fontsize=5.8, va="center")
letter(ax, -0.25, 1.13, "a", "Where the variation in external performance comes from")
ax.text(1.0, -0.27, "*secondary metric", transform=ax.transAxes, ha="right", fontsize=5.5, color=NOTE)

bx = fig.add_axes([0.81, 0.20, 0.17, 0.66])
sets = [("common_support", "Primary (6 databases)"), ("common_support_no_inspire", "Without INSPIRE"),
        ("common_support_no_sicdb", "Without SICdb, INSPIRE"), ("common_support_no_zigong", "Without Zigong")]
rows = [(lab, P[P.scope == sc]) for sc, lab in sets] + \
       [(f"Leave out {DBN[d]}", LO[LO.left_out == d]) for d in ["test", "eicu", "nwicu", "zigong", "sicdb", "inspire"]]
for i, (lab, df) in enumerate(rows):
    for j, (g, c) in enumerate([("database", PURPLE), ("pipeline", BLUE)]):
        mat = material(df, g)
        bx.plot(j, i, "o", ms=5.2, mfc=c if mat else "white", mec=c if mat else GREY, mew=0.8)
bx.set_xlim(-0.6, 1.6); bx.set_ylim(len(rows) - 0.5, -0.7)
bx.set_xticks([0, 1]); bx.set_xticklabels(["Database", "Pipeline\nchoices"])
bx.xaxis.tick_top(); bx.tick_params(axis="x", length=0)
bx.set_yticks(range(len(rows))); bx.set_yticklabels([r[0] for r in rows], fontsize=6)
bx.tick_params(axis="y", length=0)
for s in bx.spines.values():
    s.set_visible(False)
bx.axhline(3.5, color=LIGHT, lw=0.6)
bx.text(0.2, -0.12, "filled = material (lower 95% bound ≥ 0.10\nin ≥ 2 primary metrics)",
        transform=bx.transAxes, ha="center", fontsize=5.5, color=NOTE)
letter(bx, -1.15, 1.13, "b", "Robust in every analysis set")
fig.savefig(os.path.join(OUT, "sample_fig3_v2_A.png"), dpi=600); fig.savefig(os.path.join(OUT, "sample_fig3_v2_A.pdf"))
plt.close(fig)

# ---------------- Sample B
fig = plt.figure(figsize=(180 * MM, 82 * MM))
ax = fig.add_axes([0.13, 0.18, 0.34, 0.68])
for i, (m, ml) in enumerate(MET):
    for g, c, dy in [("database", PURPLE, -0.13), ("pipeline", BLUE, 0.13)]:
        r = q.loc[(m, g)]
        ax.plot([r.lo95, r.hi95], [i + dy] * 2, color=c, lw=1.4, solid_capstyle="round")
        ax.plot(r.share, i + dy, "o", ms=4.2, color=c, mec="white", mew=0.5)
ax.axvspan(-0.02, 0.10, color=LIGHT, alpha=0.55, lw=0)
ax.text(0.05, -0.75, "below\n0.10", ha="center", va="bottom", fontsize=5.3, color=NOTE)
ax.set_yticks(range(len(MET))); ax.set_yticklabels([l for _, l in MET]); ax.invert_yaxis(); ax.set_ylim(4.6, -0.9)
ax.set_xlim(-0.02, 1); ax.set_xticks([0, 0.25, 0.5, 0.75, 1]); ax.tick_params(axis="y", length=0)
ax.spines["left"].set_visible(False)
ax.set_xlabel("Share of variance (Shapley R²), 95% bootstrap interval")
ax.text(0.98, 0.02, "Database", color=PURPLE, fontsize=6.5, fontweight="bold", ha="right", transform=ax.transAxes)
ax.text(0.98, 0.10, "Pipeline choices", color=BLUE, fontsize=6.5, fontweight="bold", ha="right", transform=ax.transAxes)
letter(ax, -0.33, 1.06, "a", "Database versus pipeline choices, six databases")
ax.text(1.0, -0.22, "*secondary metric", transform=ax.transAxes, ha="right", fontsize=5.5, color=NOTE)

order = ["test", "eicu", "nwicu", "zigong", "sicdb", "inspire"]
for k, (m, ml) in enumerate([("ici", "ICI"), ("dnb", "Net benefit")]):
    bx = fig.add_axes([0.58 + k * 0.215, 0.18, 0.185, 0.68])
    for i, d in enumerate(order):
        for g, c, dy in [("database", PURPLE, -0.14), ("pipeline", BLUE, 0.14)]:
            r = LO[(LO.left_out == d) & (LO.metric == m) & (LO.group == g)].iloc[0]
            bx.plot([r.lo95, r.hi95], [i + dy] * 2, color=c, lw=1.1)
            bx.plot(r.share, i + dy, "o", ms=3.4, color=c, mec="white", mew=0.4)
    bx.axvspan(-0.02, 0.10, color=LIGHT, alpha=0.55, lw=0)
    bx.set_xlim(-0.02, 1); bx.set_xticks([0, 0.5, 1]); bx.set_ylim(5.6, -0.6)
    bx.set_yticks(range(6)); bx.tick_params(axis="y", length=0); bx.spines["left"].set_visible(False)
    bx.set_yticklabels([f"without {DBN[d]}" for d in order] if k == 0 else [])
    bx.set_title(ml, fontsize=6.5, pad=3)
    if k == 0:
        letter(bx, -0.72, 1.06, "b", "Each database left out in turn (post hoc)")
fig.text(0.79, 0.06, "Share of variance (Shapley R²)", ha="center", fontsize=6.5)
fig.savefig(os.path.join(OUT, "sample_fig3_v2_B.png"), dpi=600); fig.savefig(os.path.join(OUT, "sample_fig3_v2_B.pdf"))
print("samples written")
