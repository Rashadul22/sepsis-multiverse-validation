"""Figure 4 (final, 28 Nov 2026): within eICU-CRD, hospitals varied far more in calibration-in-the-large than
pipelines did, while validation verdicts rarely flipped beyond bootstrap noise.
a O:E per eICU hospital (reference pipeline, LightGBM; hospitals with >=10 deaths and >=10 survivors in the evaluation
  half), pooled random-effects estimate and 95% prediction interval;
b between-hospital SD (tau) of log O:E across the 128 computable pipelines vs the between-pipeline SD, per model;
c verdict shares (A / I / U) per database and model, d excess instability (90% interval) per database and model.
Sources: results/analysis/eicu_hospital_primary.csv, eicu_hospital_pooled.csv, eicu_hospital_tau_all.csv,
s1_instability.csv (aggregates). 180 mm, Arial. Outputs: results/figures/fig4_hospitals_verdicts.pdf/.png,
fig4_hospitals_verdicts_data.csv; PDF copied to docs/manuscript/latex/figures/.
"""
import os, shutil, sys
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from palette import BLUE, OCHRE, GREEN, VERMILION, INK, GREY, LIGHT, NOTE, BROWN, OLIVE, WINE, SKY, PINK  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(HERE)); A = os.path.join(ROOT, "results", "analysis")
OUT = os.path.join(ROOT, "results", "figures"); LX = os.path.join(ROOT, "docs", "manuscript", "latex", "figures")
plt.rcParams.update({"font.family": "Arial", "font.size": 6.5, "axes.linewidth": 0.6, "xtick.major.width": 0.6,
                     "ytick.major.width": 0.6, "axes.spines.top": False, "axes.spines.right": False,
                     "pdf.fonttype": 42})
MM = 1 / 25.4
h = pd.read_csv(os.path.join(A, "eicu_hospital_primary.csv")); h = h[h.model == "lgbm"].sort_values("log_oe")
p = pd.read_csv(os.path.join(A, "eicu_hospital_pooled.csv"))
pl = p[(p.model == "lgbm") & (p.metric == "log_oe")].iloc[0]
t = pd.read_csv(os.path.join(A, "eicu_hospital_tau_all.csv")); t = t[t.metric == "log_oe"]
s = pd.read_csv(os.path.join(A, "s1_instability.csv"))
pd.concat([h.assign(src="hospital"), t.assign(src="tau_all"), s.assign(src="s1")]).to_csv(
    os.path.join(OUT, "fig4_hospitals_verdicts_data.csv"), index=False)
VA, VI, VU = INK, LIGHT, GREY  # 11 Dec: greys only; blue = MIMIC-IV, vermilion = pipeline choices
DB = [("test", "MIMIC-IV", BLUE), ("eicu", "eICU-CRD", OCHRE), ("nwicu", "NWICU", GREEN), ("sicdb", "SICdb", SKY), ("inspire", "INSPIRE", PINK)]

fig = plt.figure(figsize=(180 * MM, 92 * MM))
ax = fig.add_axes([0.03, 0.12, 0.30, 0.80])
bx = fig.add_axes([0.43, 0.60, 0.22, 0.24])
cx = fig.add_axes([0.43, 0.12, 0.17, 0.32])
dx = fig.add_axes([0.83, 0.12, 0.16, 0.80])


def letter(a, x, y, l, title):
    a.text(x, y, l, transform=a.transAxes, fontsize=8, fontweight="bold", va="bottom")
    a.text(x + 0.07 * (0.30 / a.get_position().width), y, title, transform=a.transAxes, fontsize=6.8,
           fontweight="bold", va="bottom")


# a forest
y = np.arange(len(h))
oe, lo, hi = np.exp(h.log_oe), np.exp(h.log_oe - 1.96 * h.log_oe_se), np.exp(h.log_oe + 1.96 * h.log_oe_se)
ax.axvspan(np.exp(pl.pi_lo95), np.exp(pl.pi_hi95), color=OCHRE, alpha=0.13, lw=0)
ax.hlines(y, lo, hi, color=OCHRE, lw=0.7)
ax.scatter(oe, y, s=np.clip(h.n / 25, 3, 30), color=OCHRE, edgecolor="white", linewidth=0.3, zorder=3)
yp = len(h) + 1.2
d = [(np.exp(pl.lo95), yp), (np.exp(pl.pooled), yp - 0.7), (np.exp(pl.hi95), yp), (np.exp(pl.pooled), yp + 0.7)]
ax.add_patch(plt.Polygon(d, color=INK))
ax.axvline(1, color=GREY, lw=0.5)
ax.set_xscale("log"); ax.set_xlim(0.25, 4); ax.set_xticks([0.25, 0.5, 1, 2, 4])
ax.set_xticklabels(["0.25", "0.5", "1", "2", "4"]); ax.minorticks_off()
ax.set_yticks([]); ax.spines["left"].set_visible(False); ax.set_ylim(yp + 3.6, -1)
ax.set_xlabel("Observed-to-expected deaths (O:E), log scale")
ax.text(4, yp, f"pooled {np.exp(pl.pooled):.2f}", fontsize=5.8, va="center", ha="right")
ax.text(0.26, yp + 2.6, f"{int(pl.k)} hospitals · shaded: 95% prediction interval "
        f"{np.exp(pl.pi_lo95):.2f}–{np.exp(pl.pi_hi95):.2f}", fontsize=5.8, va="center", ha="left", color=NOTE)
letter(ax, -0.02, 1.01, "a", "eICU-CRD hospitals, reference pipeline")

# b tau vs between-pipeline SD
for i, (m, lab) in enumerate([("lgbm", "LightGBM"), ("lr", "Logistic\nregression")]):
    q = t[t.model == m]
    jit = np.random.default_rng(1).uniform(-0.18, 0.18, len(q))
    bx.scatter(q.tau, i + jit, s=2.5, color=OCHRE, alpha=0.6, lw=0)
    bx.plot([q.tau.median()] * 2, [i - 0.3, i + 0.3], color=INK, lw=1.0)
    bsd = q.between_pipeline_sd.median()
    bx.plot([bsd] * 2, [i - 0.3, i + 0.3], color=VERMILION, lw=1.4)
bx.set_yticks([0, 1]); bx.set_yticklabels(["LightGBM", "Logistic\nregression"]); bx.set_ylim(1.5, -0.6)
bx.set_xlim(0, max(0.45, t.tau.max() * 1.05)); bx.set_xlabel("SD of log O:E")
bx.text(0.0, 1.04, "dots: between-hospital SD (τ), one per pipeline;\nblack: median τ; vermilion: between-pipeline SD",
        transform=bx.transAxes, fontsize=5.6, ha="left", va="bottom", color=NOTE)
letter(bx, -0.27, 1.42, "b", "Hospitals vs pipelines")

# c verdict shares
for i, (k, lab, col) in enumerate(DB):
    for j, m in enumerate(["lgbm", "lr"]):
        r = s[(s.set == k) & (s.group == f"model={m}")].iloc[0]
        x = i * 3.1 + j * 1.35
        tot = r.A + r.I + r.U; b0 = 0
        for v, c in [(r.A, VA), (r.I, VI), (r.U, VU)]:
            cx.bar(x, v / tot, bottom=b0, color=c, width=0.85, lw=0); b0 += v / tot
        cx.text(x, -0.04, "LGBM" if m == "lgbm" else "LR", ha="center", va="top", fontsize=5.0, rotation=90)
    cx.text(i * 3.1 + 0.675, -0.25 - 0.065 * (i % 2), {"MIMIC-IV": "MIMIC", "eICU-CRD": "eICU"}.get(lab, lab), ha="center", va="top",
            fontsize=5.6, color=INK, fontweight="bold")
cx.set_xticks([]); cx.spines["bottom"].set_visible(False); cx.set_ylim(0, 1); cx.set_yticks([0, 0.5, 1])
cx.set_ylabel("Share of pipelines")
for v, (c, l) in enumerate([(VA, "acceptable"), (VI, "indeterminate"), (VU, "unacceptable")]):
    cx.add_patch(plt.Rectangle((1.02, 0.80 - v * 0.14), 0.05, 0.08, color=c, transform=cx.transAxes, clip_on=False))
    cx.text(1.09, 0.84 - v * 0.14, l, transform=cx.transAxes, fontsize=5.6, va="center")
letter(cx, -0.36, 1.04, "c", "Validation verdicts")

# d excess instability
rows = []
for k, lab, col in DB:
    for m, ml in [("lgbm", "LGBM"), ("lr", "LR")]:
        rows.append((s[(s.set == k) & (s.group == f"model={m}")].iloc[0], f"{lab} · {ml}", col))
for i, (r, lab, col) in enumerate(rows):
    dx.plot([r.excess_lo90, r.excess_hi90], [i, i], color=col, lw=1.0)
    dx.plot(r.excess, i, "o", ms=3.4, color=col, mec="white", mew=0.4)
dx.axvline(0, color=GREY, lw=0.5)
dx.set_yticks(range(len(rows))); dx.set_yticklabels([l for _, l, _ in rows], fontsize=5.8)
dx.set_ylim(len(rows) - 0.5, -0.5)
dx.set_xlabel("Excess instability (between −\nwithin pipeline), 90% interval")
letter(dx, -0.75, 1.01, "d", "Instability beyond noise")
for e in ("pdf", "png"):
    fig.savefig(os.path.join(OUT, f"fig4_hospitals_verdicts.{e}"), dpi=600)
shutil.copy(os.path.join(OUT, "fig4_hospitals_verdicts.pdf"), LX)
print("written fig4", int(pl.k), round(np.exp(pl.pi_lo95), 2), round(np.exp(pl.pi_hi95), 2),
      t.groupby("model").tau.median().round(3).to_dict(), t.groupby("model").between_pipeline_sd.median().round(3).to_dict())
