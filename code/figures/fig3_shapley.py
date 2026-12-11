"""Figure 3 (design A of 11 Dec 2026, chosen by the user; skills journal-figure-colour + dataviz applied).
a: composition of the variance of each metric (Shapley R2, six-database primary analysis, recalibrated): database,
   database x pipeline, pipeline choices, residual; model class (<= 0.01 for every metric) is named in the key, not drawn.
b: whether the database and the pipeline choices are material (pre-specified rule) in every analysis set:
   primary, without INSPIRE (A4), without SICdb and INSPIRE (A3), without Zigong (post hoc), and each database left
   out in turn (post hoc).
Colours: database = ink, pipeline = vermilion (the pipeline colour of Fig. 1), interaction = grey, residual = light
grey; database hues of Figs 1, 2, 4, 5 are not reused for factor groups. Intervals are in Supplementary Table stShapley.
Source: results/analysis/p1_shapley.csv, posthoc_lodo_shapley.csv. 180 mm wide.
Outputs: results/figures/fig3_shapley.pdf/.png, fig3_shapley_data.csv; copy to docs/manuscript/latex/figures/.
"""
import os, shutil, sys
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd
from matplotlib.patches import Rectangle
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from palette import VERMILION, INK, GREY, NOTE  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(HERE))
OUT = os.path.join(ROOT, "results", "figures"); LX = os.path.join(ROOT, "docs", "manuscript", "latex", "figures")
plt.rcParams.update({"font.family": "Arial", "font.size": 6.5, "axes.linewidth": 0.5, "xtick.major.width": 0.5,
                     "ytick.major.width": 0.5, "xtick.major.size": 2.5, "ytick.major.size": 2.5,
                     "axes.spines.top": False, "axes.spines.right": False, "pdf.fonttype": 42})
MM = 1 / 25.4
RESID = "#EDEDED"
IXN = "#B3B3B3"  # 11 Dec: lighter than vermilion in greyscale (179 vs 126)
P = pd.read_csv(os.path.join(ROOT, "results", "analysis", "p1_shapley.csv"))
P = P[(P.kind == "recal") & (P.analysis == "joint")]
LO = pd.read_csv(os.path.join(ROOT, "results", "analysis", "posthoc_lodo_shapley.csv"))
LO = LO[LO.kind == "recal"]
MET = [("dnb", "Net benefit"), ("ici", "ICI"), ("oe", "log O:E"), ("slope", "Calibration slope"),
       ("auroc", "AUROC (secondary)")]
GRP = [("database", "Database", INK, "white"), ("db_x_pipeline", "Database × pipeline", IXN, INK),
       ("pipeline", "Pipeline choices", VERMILION, "white"), ("residual", "Residual (sampling noise)", RESID, INK)]
DBN = {"test": "MIMIC-IV test", "eicu": "eICU-CRD", "nwicu": "NWICU", "zigong": "Zigong", "sicdb": "SICdb",
       "inspire": "INSPIRE"}
PRIM = ["slope", "oe", "ici", "dnb"]


def letter(ax, x, y, l, t):
    fx, fy = ax.figure.transFigure.inverted().transform(ax.transAxes.transform((x, y)))
    ax.figure.text(fx, fy, l, fontsize=8, fontweight="bold", va="bottom")
    ax.figure.text(fx + 0.018, fy, t, fontsize=7, fontweight="bold", va="bottom")


def material(df, group):
    d = df[(df.group == group) & df.metric.isin(PRIM)]
    return int((d.lo95 >= 0.10).sum()) >= 2


fig = plt.figure(figsize=(180 * MM, 76 * MM))
# ---------------- a
ax = fig.add_axes([0.125, 0.17, 0.48, 0.60])
q = P[P.scope == "common_support"].set_index(["metric", "group"])
rows = []
for i, (m, ml) in enumerate(MET):
    left = 0.0
    for g, gl, c, tc in GRP:
        v = max(float(q.loc[(m, g), "share"]), 0.0)
        rows.append({"metric": m, "group": g, "share": v, "lo95": q.loc[(m, g), "lo95"], "hi95": q.loc[(m, g), "hi95"]})
        ax.barh(i, v, left=left, color=c, height=0.64, edgecolor="white", linewidth=0.6)
        if v >= 0.07:
            ax.text(left + v / 2, i, f"{v:.2f}", ha="center", va="center", fontsize=5.8, color=tc)
        left += v
ax.set_yticks(range(len(MET))); ax.set_yticklabels([l for _, l in MET]); ax.invert_yaxis()
ax.set_xlim(0, 1); ax.set_xticks([0, 0.25, 0.5, 0.75, 1]); ax.set_xticklabels(["0", "0.25", "0.50", "0.75", "1"])
ax.spines["left"].set_visible(False); ax.tick_params(axis="y", length=0)
ax.set_xlabel("Share of variance across pipelines, databases and models (Shapley R²)")
for xk, (g, gl, c, _) in zip([0.0, 0.17, 0.43, 0.65], GRP):
    ax.add_patch(Rectangle((xk, 1.045), 0.022, 0.05, transform=ax.transAxes, color=c, clip_on=False))
    ax.text(xk + 0.03, 1.07, gl, transform=ax.transAxes, fontsize=6, va="center")
ax.text(0.0, 1.16, "Model class explained ≤ 0.01 for every metric (not drawn)", transform=ax.transAxes,
        fontsize=5.6, color=NOTE, va="center")
letter(ax, -0.24, 1.25, "a", "Sources of variation in recalibrated external performance")

# ---------------- b
bx = fig.add_axes([0.80, 0.17, 0.19, 0.60])
# 11 Dec (npj review): "Without Zigong" equals "Leave out Zigong" (identical shares) -> shown once; all-rows set and
# the database x pipeline column added so the figure shows where the interaction met the rule.
sets = [("common_support", "Primary, six databases"), ("common_support_no_inspire", "Without INSPIRE"),
        ("common_support_no_sicdb", "Without SICdb and INSPIRE"), ("all_rows", "All rows (+ culture, MIMIC-IV)")]
brow = [(lab, P[P.scope == sc]) for sc, lab in sets] + \
       [(f"Leave out {DBN[d]}", LO[LO.left_out == d]) for d in ["test", "eicu", "nwicu", "zigong", "sicdb", "inspire"]]
mrows = []
for i, (lab, df) in enumerate(brow):
    for j, (g, c, ec) in enumerate([("database", INK, INK), ("db_x_pipeline", IXN, "#7A7A7A"),
                                    ("pipeline", VERMILION, VERMILION)]):
        mat = material(df, g); mrows.append({"analysis_set": lab, "group": g, "material": mat})
        bx.plot(j, i, "o", ms=5.0, mfc=c if mat else "white", mec=ec, mew=0.8)
bx.set_xlim(-0.6, 2.6); bx.set_ylim(len(brow) - 0.5, -0.6)
bx.set_xticks([0, 1, 2]); bx.set_xticklabels(["\nDatabase", "Database\n× pipeline", "Pipeline\nchoices"]); bx.xaxis.tick_top()
bx.tick_params(axis="x", length=0); bx.set_yticks(range(len(brow))); bx.set_yticklabels([r[0] for r in brow])
bx.tick_params(axis="y", length=0)
for s in bx.spines.values():
    s.set_visible(False)
bx.axhline(3.5, color="#D9D9D9", lw=0.6)
bx.text(0.5, -0.06, "● material   ○ not material", transform=bx.transAxes, ha="center", va="top", fontsize=6)
letter(bx, -1.75, 1.25, "b", "Material sources in each analysis set")

pd.concat([pd.DataFrame(rows).assign(panel="a"), pd.DataFrame(mrows).assign(panel="b")]).to_csv(
    os.path.join(OUT, "fig3_shapley_data.csv"), index=False)
for e in ("pdf", "png"):
    fig.savefig(os.path.join(OUT, f"fig3_shapley.{e}"), dpi=600)
shutil.copy(os.path.join(OUT, "fig3_shapley.pdf"), LX)
print("written fig3_shapley")
