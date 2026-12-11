"""Fig 5 (POST HOC, 2 Dec 2026): different patients, similar validation; a mismatched definition shifts calibration only
when it changes the outcome. a: cohort overlap (Jaccard) of one-choice contrasts vs median absolute change in
recalibrated log O:E (PH3), with the range of between-database changes as yardstick. b, c: mismatched minus matched
log O:E and AUROC on MIMIC-IV development data (PH1, 5-fold CV, 95% bootstrap intervals). 180 x 78 mm.
Inputs: results/analysis/posthoc_labels_verdicts.csv, posthoc_mismatch.csv. Outputs: results/figures/fig5_posthoc.*,
fig5_posthoc_data.csv, copy in docs/manuscript/latex/figures/.
"""
import os, shutil, sys
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from palette import BLUE, OCHRE, GREEN, PURPLE, BROWN, OLIVE, INK, GREY, LIGHT, NOTE, WINE, SKY, PINK  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(HERE))
plt.rcParams.update({"font.family": "Arial", "font.size": 6, "pdf.fonttype": 42, "axes.linewidth": 0.6,
                     "xtick.major.width": 0.6, "ytick.major.width": 0.6, "axes.spines.top": False,
                     "axes.spines.right": False})
MM = 1 / 25.4
DBC = {"test": BLUE, "eicu": OCHRE, "nwicu": GREEN, "zigong": WINE, "sicdb": SKY, "inspire": PINK}
DBN = {"test": "MIMIC-IV test", "eicu": "eICU-CRD", "nwicu": "NWICU", "zigong": "Zigong", "sicdb": "SICdb", "inspire": "INSPIRE"}
FL = {"f1": "F1", "f2": "F2", "f3": "F3", "f4": "F4", "f5": "F5", "landmark": "L"}
lv = pd.read_csv(os.path.join(ROOT, "results", "analysis", "posthoc_labels_verdicts.csv"))
mm = pd.read_csv(os.path.join(ROOT, "results", "analysis", "posthoc_mismatch.csv"))

fig = plt.figure(figsize=(180 * MM, 78 * MM))
ax = fig.add_axes([0.06, 0.22, 0.36, 0.65]); bx = fig.add_axes([0.53, 0.22, 0.20, 0.65])
cx = fig.add_axes([0.78, 0.22, 0.20, 0.65], sharey=bx)


def head(a, l, t, x=-0.16):
    a.text(x, 1.06, l, transform=a.transAxes, fontsize=8, fontweight="bold", va="bottom")
    a.text(x + 0.08 * (0.36 / a.get_position().width), 1.06, t, transform=a.transAxes, fontsize=6.8,
           fontweight="bold", va="bottom")


# a
d = lv[lv.contrast.isin(FL)].dropna(subset=["jaccard_mean"])
db = lv[(lv.contrast == "database") & ~lv.set.str.contains("zigong")]
ax.axhspan(db.abs_diff_log_oe_median.min(), db.abs_diff_log_oe_median.max(), color=LIGHT, lw=0, zorder=0)
ax.text(0.02, db.abs_diff_log_oe_median.max() + 0.004, "between-database changes (excl. Zigong)", fontsize=5.6,
        color=NOTE, va="bottom")
for s in [k for k in DBC if k in set(d["set"])]:  # fixed database order (11 Dec)
    g = d[d["set"] == s]
    ax.scatter(g.jaccard_mean, g.abs_diff_log_oe_median, s=14, color=DBC[s], edgecolor="white", lw=0.4, zorder=3,
               label=DBN[s])
    for _, r in g.iterrows():
        if r.abs_diff_log_oe_median > 0.04 or (r.contrast in ("f2", "landmark") and r.jaccard_mean < 0.7):  # 12 Dec: no labels inside the dense cluster
            x, y = r.jaccard_mean, r.abs_diff_log_oe_median  # label left if another point sits just to the right
            crowd = ((d.jaccard_mean > x) & (d.jaccard_mean < x + 0.06) & ((d.abs_diff_log_oe_median - y).abs() < 0.012)).any()
            ax.text(x - 0.012 if crowd else x + 0.012, y, FL[r.contrast], fontsize=5.2, color=INK, va="center",
                    ha="right" if crowd else "left")
ax.set_xlim(0, 1.02); ax.set_ylim(0, max(0.24, d.abs_diff_log_oe_median.max() * 1.1))
ax.set_xlabel("Cohort overlap of the two pipelines (Jaccard)")
ax.set_ylabel("Median |change in recalibrated log O:E|")
ax.legend(frameon=False, fontsize=5.6, loc="upper right", handletextpad=0.2, borderaxespad=0.2)
head(ax, "a", "Different patients, similar calibration")

# b, c
order = ["F1", "F2", "F3", "F4", "F5", "L", "E"]
ypos = {f: i for i, f in enumerate(order[::-1])}
off = {("lgbm", "ref_to_alt"): 0.27, ("lgbm", "alt_to_ref"): 0.09, ("lr", "ref_to_alt"): -0.09, ("lr", "alt_to_ref"): -0.27}
for a, met, lab, thr in [(bx, "log_oe", "Mismatched minus matched log O:E", 0.10),
                         (cx, "auroc", "Mismatched minus matched AUROC", 0.02)]:
    a.axvline(0, color=GREY, lw=0.6); a.axvspan(-thr, thr, color=LIGHT, lw=0, zorder=0)
    for _, r in mm[mm.metric == met].iterrows():
        y = ypos[r.factor] + off[(r.model, r.direction)]; col = INK if r.model == "lgbm" else GREY  # 11 Dec: model classes in neutrals, DB hues reserved
        a.plot([r.lo95, r.hi95], [y, y], color=col, lw=0.9)
        a.scatter(r["diff"], y, s=9, color=col if r.direction == "ref_to_alt" else "white", edgecolor=col, lw=0.7,
                  zorder=3)
    a.set_xlabel(lab)
bx.set_yticks(range(len(order))); bx.set_yticklabels(order[::-1]); bx.set_ylim(-0.6, len(order) - 0.4)
plt.setp(cx.get_yticklabels(), visible=False)
cx.set_xlim(-0.05, 0.05); cx.set_xticks([-0.04, 0, 0.04])
head(bx, "b", "Definition A model in cohort B", x=-0.30)
head(cx, "c", "", x=-0.12)
from matplotlib.lines import Line2D  # noqa: E402
h = [Line2D([], [], color=INK, marker="o", lw=0.9, ms=3, label="LightGBM"),
     Line2D([], [], color=GREY, marker="o", lw=0.9, ms=3, label="Logistic regression"),
     Line2D([], [], color=INK, marker="o", lw=0, ms=3, label="reference to alternative"),
     Line2D([], [], color=INK, marker="o", lw=0, ms=3, mfc="white", label="alternative to reference")]
fig.legend(handles=h, loc="lower center", bbox_to_anchor=(0.755, -0.005), ncol=2, frameon=False, fontsize=5.6,
           handletextpad=0.3, columnspacing=1.0)
out = os.path.join(ROOT, "results", "figures"); os.makedirs(out, exist_ok=True)
for ext in ["pdf", "png"]:
    fig.savefig(os.path.join(out, f"fig5_posthoc.{ext}"), dpi=600)
pd.concat([d.assign(panel="a"), db.assign(panel="a_yardstick"), mm.assign(panel="b_c")]).to_csv(
    os.path.join(out, "fig5_posthoc_data.csv"), index=False)
shutil.copy(os.path.join(out, "fig5_posthoc.pdf"), os.path.join(ROOT, "docs", "manuscript", "latex", "figures"))
print("written fig5_posthoc")
