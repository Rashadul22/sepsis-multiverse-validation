"""Figure 2 (final, 28 Nov 2026): cohort definitions select different patients.
a Jaccard overlap of cohorts between the two levels of each choice (mean and min-max over matched pipeline pairs),
per database; b cohort size range (min, median, max over pipelines) and mortality range per database.
Source: results/analysis/s3_cohorts.csv (aggregates). 180 mm, Arial. Outputs: results/figures/fig2_cohorts.pdf/.png,
fig2_cohorts_data.csv; PDF copied to docs/manuscript/latex/figures/.
"""
import os, shutil, sys
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd
from matplotlib.lines import Line2D
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from palette import BLUE, OCHRE, PURPLE, GREEN, INK, GREY, LIGHT, BROWN, OLIVE, WINE, SKY, PINK, NOTE  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(HERE))
OUT = os.path.join(ROOT, "results", "figures"); LX = os.path.join(ROOT, "docs", "manuscript", "latex", "figures")
plt.rcParams.update({"font.family": "Arial", "font.size": 6.5, "axes.linewidth": 0.6, "xtick.major.width": 0.6,
                     "ytick.major.width": 0.6, "axes.spines.top": False, "axes.spines.right": False,
                     "pdf.fonttype": 42})
MM = 1 / 25.4
DB = [("test", "MIMIC-IV locked test", BLUE), ("eicu", "eICU-CRD", OCHRE), ("nwicu", "NWICU", GREEN),
      ("zigong", "Zigong", WINE), ("sicdb", "SICdb", SKY), ("inspire", "INSPIRE", PINK)]
CON = [("f1", "F1 infection evidence"), ("f2", "F2 prophylaxis rule"), ("f3", "F3 SOFA window"),
       ("f4", "F4 baseline SOFA"), ("f5", "F5 missing SOFA"), ("landmark", "L landmark")]
s = pd.read_csv(os.path.join(ROOT, "results", "analysis", "s3_cohorts.csv"))
s.to_csv(os.path.join(OUT, "fig2_cohorts_data.csv"), index=False)

fig = plt.figure(figsize=(180 * MM, 70 * MM))
ax = fig.add_axes([0.155, 0.30, 0.42, 0.61]); bx = fig.add_axes([0.745, 0.30, 0.235, 0.61])
off = {k: (i - (len(DB) - 1) / 2) * 0.13 for i, (k, _, _) in enumerate(DB)}
ax.text(0.02, 0 + off["nwicu"], "other databases: not computable", color=NOTE, fontsize=5.6, va="center", ha="left")
for k, lab, col in DB:
    q = s[(s.set == k) & (s.contrast != "all")].set_index("contrast")
    for i, (c, _) in enumerate(CON):
        y = i + off[k]
        if c not in q.index or pd.isna(q.loc[c, "jaccard_mean"]):
            continue  # 12 Dec: F1 outside MIMIC-IV marked once by a text note (below), not by small crosses
        r = q.loc[c]
        ax.plot([r.jaccard_min, r.jaccard_max], [y, y], color=col, lw=1.0, solid_capstyle="butt")
        ax.plot(r.jaccard_mean, y, "o", ms=3.4, color=col, mec="white", mew=0.4)
ax.set_yticks(range(len(CON))); ax.set_yticklabels([l for _, l in CON]); ax.invert_yaxis()
ax.set_xlim(0, 1); ax.set_xticks([0, 0.25, 0.5, 0.75, 1])
ax.axvline(1, color=LIGHT, lw=0.6)
ax.set_xlabel("Jaccard overlap of the two cohorts (1 = same patients)")
ax.text(-0.33, 1.06, "a", transform=ax.transAxes, fontsize=8, fontweight="bold")
ax.text(-0.28, 1.06, "Overlap between cohorts that differ in one choice", transform=ax.transAxes, fontsize=6.8,
        fontweight="bold")

for j, (k, lab, col) in enumerate(DB):
    r = s[(s.set == k) & (s.contrast == "all")].iloc[0]
    bx.plot([r.n_min, r.n_max], [j, j], color=col, lw=4.5, solid_capstyle="butt", alpha=0.35)
    bx.plot(r.n_median, j, "|", color=col, ms=8, mew=1.4)
    bx.text(r.n_max * 1.12, j, f"{100 * r.mortality_min:.1f}–{100 * r.mortality_max:.1f}%", va="center",
            fontsize=5.8, color=INK)
bx.set_xscale("log"); bx.set_xlim(100, 60000); bx.set_xticks([100, 1000, 10000]); bx.set_xticklabels(["100", "1,000", "10,000"]); bx.set_ylim(len(DB) - 0.5, -0.5)
bx.set_yticks(range(len(DB))); bx.set_yticklabels([l for _, l, _ in DB])
bx.set_xlabel("Cohort size over pipelines (log scale)")
bx.text(-0.62, 1.06, "b", transform=bx.transAxes, fontsize=8, fontweight="bold")
bx.text(-0.55, 1.06, "Cohort size and mortality range", transform=bx.transAxes, fontsize=6.8, fontweight="bold")
bx.text(1.0, -0.36, "bar: min–max · tick: median · text: mortality min–max", transform=bx.transAxes, fontsize=5.6,
        color=GREY, ha="right")
fig.legend([Line2D([], [], marker="o", ls="-", color=c, ms=3.4, lw=1.0) for _, _, c in DB], [l for _, l, _ in DB],
           ncol=4, frameon=False, loc="lower left", bbox_to_anchor=(0.01, -0.005), fontsize=6,
           title="point: mean, line: min–max over matched pipeline pairs", title_fontsize=5.6, alignment="left")
for e in ("pdf", "png"):
    fig.savefig(os.path.join(OUT, f"fig2_cohorts.{e}"), dpi=600)
shutil.copy(os.path.join(OUT, "fig2_cohorts.pdf"), LX)
print("written fig2_cohorts")
