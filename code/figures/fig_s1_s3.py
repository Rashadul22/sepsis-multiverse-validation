"""Draft figures from results/analysis/: S1 verdict shares and excess instability; S3 cohort overlap per factor.
Outputs: results/figures/fig_s1_instability.png/.pdf, fig_s3_jaccard.png/.pdf
"""
import os, sys
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from palette import BLUE, VERMILION, GREEN, OCHRE, LIGHT, INK, GREY, PURPLE, BROWN, OLIVE, WINE, SKY, PINK  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(HERE))
A = os.path.join(ROOT, "results", "analysis"); OUT = os.path.join(ROOT, "results", "figures")
st = os.path.join(HERE, "journal.mplstyle")
if os.path.exists(st):
    plt.style.use(st)
SET = {"test": "MIMIC-IV test", "eicu": "eICU-CRD", "nwicu": "NWICU", "zigong": "Zigong", "sicdb": "SICdb", "inspire": "INSPIRE"}


def clean(ax):
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)


# S1
s = pd.read_csv(os.path.join(A, "s1_instability.csv"))
g = s[s.group.isin(["model=lgbm", "model=lr"])].copy()
g["lab"] = g.set.map(SET) + " · " + g.group.str.replace("model=", "").map({"lgbm": "LightGBM", "lr": "LR"})
fig, (a1, a2) = plt.subplots(1, 2, figsize=(7.2, 4.4), gridspec_kw={"width_ratios": [1.3, 1]})
y = np.arange(len(g)); left = np.zeros(len(g))
for k, lab, col in [("A", "Acceptable", INK), ("I", "Indeterminate", LIGHT), ("U", "Unacceptable", GREY)]:
    v = (g[k] / g.n_fits).values
    a1.barh(y, v, left=left, color=col, edgecolor="white", height=0.65, label=lab); left += v
a1.set_yticks(y); a1.set_yticklabels(g.lab); a1.invert_yaxis(); a1.set_xlim(0, 1)
a1.set_xlabel("Share of pipelines"); a1.set_title("a  Three-valued verdict", loc="left", fontsize=9)
a1.legend(frameon=False, fontsize=7, ncol=3, loc="upper left", bbox_to_anchor=(0, -0.22)); clean(a1)
a2.errorbar(g.excess, y, xerr=[g.excess - g.excess_lo90, g.excess_hi90 - g.excess], fmt="o", color=INK,
            ecolor=INK, capsize=0, ms=4)
a2.axvline(0, color=GREY, lw=0.8); a2.set_yticks(y); a2.set_yticklabels([]); a2.invert_yaxis()
a2.set_xlabel("Excess instability (90% interval)"); a2.set_title("b  Beyond bootstrap noise", loc="left", fontsize=9)
clean(a2); fig.tight_layout()
for e in ("png", "pdf"):
    fig.savefig(os.path.join(OUT, f"fig_s1_instability.{e}"), dpi=300, bbox_inches="tight")

# S3
c = pd.read_csv(os.path.join(A, "s3_cohorts.csv")).dropna(subset=["jaccard_mean"])
F = [("f2", "Prophylaxis rule (F2)"), ("f1", "Culture required (F1)"), ("landmark", "Landmark (L)"),
     ("f3", "SOFA window (F3)"), ("f5", "Missing SOFA rule (F5)"), ("f4", "Baseline SOFA (F4)")]
col = {"test": BLUE, "eicu": OCHRE, "nwicu": GREEN, "zigong": WINE, "sicdb": SKY, "inspire": PINK}
fig, ax = plt.subplots(figsize=(4.6, 2.8))
for j, (s_, off) in enumerate(zip(["test", "eicu", "nwicu", "zigong", "sicdb", "inspire"], [-0.30, -0.18, -0.06, 0.06, 0.18, 0.30])):
    d = c[c.set == s_].set_index("contrast")
    if d.empty:
        continue
    yy = [i + off for i, (f, _) in enumerate(F) if f in d.index]
    ff = [f for f, _ in F if f in d.index]
    ax.errorbar(d.loc[ff, "jaccard_mean"], yy, xerr=[d.loc[ff, "jaccard_mean"] - d.loc[ff, "jaccard_min"],
                d.loc[ff, "jaccard_max"] - d.loc[ff, "jaccard_mean"]], fmt="o", ms=4, color=col[s_], capsize=0,
                lw=0.9, label=SET[s_])
ax.set_yticks(range(len(F))); ax.set_yticklabels([l for _, l in F]); ax.invert_yaxis(); ax.set_xlim(0, 1)
ax.set_xlabel("Cohort overlap, Jaccard (mean, range)")
ax.legend(frameon=False, fontsize=7, loc="lower left"); clean(ax); fig.tight_layout()
for e in ("png", "pdf"):
    fig.savefig(os.path.join(OUT, f"fig_s3_jaccard.{e}"), dpi=300, bbox_inches="tight")
print("written fig_s1_instability, fig_s3_jaccard")

