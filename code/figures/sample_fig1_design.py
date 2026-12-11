"""Two design samples for Figure 1 (study design) at final size 180 mm, Arial. Counts read from data/results files
(aggregates only). A = illustrated overview (factor grid, timeline, database cards, analysis); B = flow diagram with
counts (STROBE-like) plus the factor grid. Outputs: results/figures/samples/fig1_sample_A/B.png/.pdf
"""
import os, sys
import db_dtypes  # noqa: F401
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.patches import FancyBboxPatch, Rectangle, FancyArrowPatch
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from palette import BLUE, OCHRE, PURPLE, GREEN, INK, GREY, LIGHT, BAND  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(HERE))
OUT = os.path.join(ROOT, "results", "figures", "samples")
plt.rcParams.update({"font.family": "Arial", "font.size": 6.5, "pdf.fonttype": 42})
MM = 1 / 25.4
DBC = {"test": BLUE, "eicu": OCHRE, "nwicu": GREEN, "zigong": PURPLE}
DBN = {"test": ("MIMIC-IV locked test", "USA, Boston"), "eicu": ("eICU-CRD", "USA, 208 hospitals"),
       "nwicu": ("NWICU", "USA, Chicago"), "zigong": ("Zigong", "China, Sichuan")}


def counts(s):
    c = pd.read_parquet(os.path.join(ROOT, "data", s, "cohort.parquet"), columns=["hospital_expire_flag"])
    p = pd.read_csv(os.path.join(ROOT, "results", s, "pipeline_cohorts.csv")); p = p[p.n > 0]
    return dict(n=len(c), d=int(c.hospital_expire_flag.sum()), pipes=len(p) * 2, nmin=p.n.min(), nmax=p.n.max())


C = {s: counts(s) for s in DBC}
dev = len(pd.read_parquet(os.path.join(ROOT, "data", "dev", "cohort.parquet"), columns=["stay_id"]))
fmt = lambda v: f"{v:,}"
FACT = [("F1", "Infection evidence", "antibiotic", "+ culture"), ("F2", "Prophylaxis rule", "none", "≥2 days abx"),
        ("F3", "SOFA window", "−48/+24 h", "−24/+12 h"), ("F4", "Baseline SOFA", "0", "prior 24 h"),
        ("F5", "Missing SOFA", "0", "≥4 of 6"), ("L", "Landmark", "ICU + 24 h", "onset + 24 h"),
        ("E", "Endpoint", "hospital", "ICU death"), ("T2", "Missing data", "summaries", "+ indicators")]


def rbox(ax, x, y, w, h, ec=GREY, fc="white", lw=0.8, r=1.2):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle=f"round,pad=0,rounding_size={r}", fc=fc, ec=ec, lw=lw))


def arrow(ax, a, b, col=GREY):
    ax.add_patch(FancyArrowPatch(a, b, arrowstyle="-|>", mutation_scale=7, color=col, lw=0.9))


def letter(ax, x, y, t, title):
    ax.text(x, y, t, fontsize=8, fontweight="bold", va="top"); ax.text(x + 3, y, title, fontsize=7, va="top",
                                                                      fontweight="bold", color=INK)


def factor_grid(ax, x0, y0, w):
    rh = 3.1
    for i, (k, name, a, b) in enumerate(FACT):
        y = y0 - i * rh
        ax.text(x0, y, k, fontsize=6.3, fontweight="bold", color=BLUE, va="center")
        ax.text(x0 + 4.5, y, name, fontsize=6.2, va="center")
        for j, lev in enumerate([a, b]):
            xx = x0 + 0.42 * w + j * 0.29 * w
            rbox(ax, xx, y - 1.15, 0.27 * w, 2.3, ec=BLUE, fc=BAND if j == 0 else "white", lw=0.6, r=0.6)
            ax.text(xx + 0.135 * w, y, lev, fontsize=5.8, ha="center", va="center")
    ax.text(x0 + w / 2, y0 - len(FACT) * rh - 0.6, "2⁸ = 256 pipelines (128 cohort definitions × 2 encodings)",
            fontsize=6.2, ha="center", va="top", color=BLUE, fontweight="bold")


def timeline(ax, x0, y0, w):
    ax.plot([x0, x0 + w], [y0, y0], color=INK, lw=0.8)
    pts = [(0.05, "ICU\nadmission"), (0.32, "suspected\ninfection"), (0.62, "$t_0$ (landmark,\n+24 h)"), (0.95, "death or\ndischarge")]
    for f, lab in pts:
        ax.plot([x0 + f * w] * 2, [y0 - 0.8, y0 + 0.8], color=INK, lw=0.8)
        ax.text(x0 + f * w, y0 - 1.6, lab, fontsize=5.6, ha="center", va="top")
    ax.add_patch(Rectangle((x0 + 0.38 * w, y0 + 1.3), 0.24 * w, 1.6, fc=BLUE, alpha=0.25, ec="none"))
    ax.text(x0 + 0.50 * w, y0 + 3.4, "predictors: values AVAILABLE ≤ $t_0$", fontsize=5.6, ha="center", color=BLUE)
    ax.add_patch(Rectangle((x0 + 0.62 * w, y0 + 1.3), 0.33 * w, 1.6, fc=OCHRE, alpha=0.35, ec="none"))
    ax.text(x0 + 0.785 * w, y0 + 3.4, "outcome after $t_0$", fontsize=5.6, ha="center", color=INK)


def db_card(ax, x, y, w, h, s):
    c = C[s]; col = DBC[s]
    rbox(ax, x, y, w, h, ec=col, fc="white", lw=1.0)
    ax.add_patch(Rectangle((x, y + h - 2.6), w, 2.6, fc=col, ec="none"))
    ax.text(x + 1, y + h - 1.3, DBN[s][0], fontsize=6.3, color="white", fontweight="bold", va="center")
    ax.text(x + 1, y + h - 4.2, DBN[s][1], fontsize=5.8, va="center")
    ax.text(x + 1, y + h - 7.0, f"{fmt(c['n'])} ICU stays · {fmt(c['d'])} deaths", fontsize=5.8, va="center")
    ax.text(x + 1, y + h - 9.6, f"{c['pipes']} pipelines · n = {fmt(c['nmin'])}–{fmt(c['nmax'])}", fontsize=5.8,
            va="center")


# ---------------- Sample A: illustrated overview
fig = plt.figure(figsize=(180 * MM, 112 * MM)); ax = fig.add_axes([0, 0, 1, 1]); ax.set_xlim(0, 180); ax.set_ylim(0, 112)
ax.axis("off")
letter(ax, 2, 110, "a", "Pre-registered multiverse of analytic choices")
factor_grid(ax, 3, 101, 62)
letter(ax, 72, 110, "b", "Prediction at a landmark, by availability time")
timeline(ax, 75, 96, 100)
rbox(ax, 72, 64, 106, 18, ec=GREEN, fc=BAND)
ax.text(74, 79.5, "c  Development  ·  MIMIC-IV (80% of patients)", fontsize=7, fontweight="bold", va="top")
ax.text(74, 74.5, f"{fmt(dev)} first ICU stays  →  256 pipelines × (logistic regression, LightGBM)\n"
        "hyperparameters tuned once · leakage audit must pass · time-series module (GRU, LightGBM-TS)\n"
        "all models and scoring scripts hashed and frozen · protocol registered (OSF) before scoring",
        fontsize=6, va="top", linespacing=1.5)
arrow(ax, (64, 74), (71.5, 74)); arrow(ax, (125, 63.5), (125, 58))
letter(ax, 2, 56, "d", "Once-only scoring: locked test and external databases (frozen models, locked scripts)")
for i, s in enumerate(DBC):
    db_card(ax, 3 + i * 44.5, 39, 42, 13, s)
ax.add_patch(Rectangle((3, 33), 87, 3.2, fc=BLUE, alpha=0.25, ec="none"))
ax.add_patch(Rectangle((90, 33), 87, 3.2, fc=OCHRE, alpha=0.35, ec="none"))
ax.text(46.5, 34.6, "adaptation half: logistic recalibration", fontsize=5.8, ha="center", va="center")
ax.text(133.5, 34.6, "evaluation half: slope, O:E, ICI, net benefit, AUROC", fontsize=5.8, ha="center", va="center")
ax.text(90, 31, "each database split 50/50 · joint patient bootstrap B = 1,000 · recalibration refitted per replicate",
        fontsize=5.8, ha="center", va="top", color=GREY)
letter(ax, 2, 24, "e", "Analysis")
for i, (t, col) in enumerate([("Shapley R²: pipeline · database ·\ndatabase × pipeline · model", PURPLE),
                              ("verdict instability\nbeyond bootstrap noise", BLUE),
                              ("cohort overlap (Jaccard)\nper factor", GREEN),
                              ("between-hospital\nheterogeneity (eICU)", OCHRE)]):
    rbox(ax, 3 + i * 44.5, 6, 42, 12, ec=col); ax.text(5 + i * 44.5, 12, t, fontsize=6, va="center")
for e in ("png", "pdf"):
    fig.savefig(os.path.join(OUT, f"fig1_sample_A.{e}"), dpi=600)
plt.close(fig)

# ---------------- Sample B: flow diagram with counts + factor grid
fig = plt.figure(figsize=(180 * MM, 100 * MM)); ax = fig.add_axes([0, 0, 1, 1]); ax.set_xlim(0, 180); ax.set_ylim(0, 100)
ax.axis("off")
letter(ax, 2, 98, "a", "Analytic choices")
factor_grid(ax, 3, 89, 58)
letter(ax, 68, 98, "b", "Cohorts, freezing and once-only scoring")
rbox(ax, 70, 78, 46, 14, ec=GREEN)
ax.text(72, 89.5, "MIMIC-IV v3.1, split by patient (hash)", fontsize=6.3, fontweight="bold", va="top")
ax.text(72, 85, f"development 80%: {fmt(dev)} first ICU stays\nlocked test 20%: {fmt(C['test']['n'])} first ICU stays",
        fontsize=6, va="top", linespacing=1.5)
rbox(ax, 124, 78, 54, 14, ec=GREY, fc=BAND)
ax.text(126, 89.5, "Frozen before any scoring", fontsize=6.3, fontweight="bold", va="top")
ax.text(126, 85, "512 models + 64 time-series models (hashed)\nevaluation scripts hashed · OSF registration",
        fontsize=6, va="top", linespacing=1.5)
arrow(ax, (116, 85), (123.5, 85)); arrow(ax, (151, 78), (151, 71))
for i, s in enumerate(DBC):
    x = 70 + i * 27.3; c = C[s]; col = DBC[s]
    rbox(ax, x, 44, 25.5, 25, ec=col, lw=1.0)
    ax.add_patch(Rectangle((x, 66), 25.5, 3, fc=col, ec="none"))
    ax.text(x + 12.75, 67.5, DBN[s][0].replace(" locked test", ""), fontsize=6, color="white", ha="center",
            va="center", fontweight="bold")
    ax.text(x + 12.75, 62, f"{DBN[s][1]}\n\n{fmt(c['n'])} stays\n{fmt(c['d'])} deaths\n\n{c['pipes']} pipelines\n"
            f"n = {fmt(c['nmin'])}–{fmt(c['nmax'])}", fontsize=5.6, ha="center", va="top", linespacing=1.3)
ax.text(124, 41, "per database: 50/50 split (adaptation → recalibration; evaluation → metrics); B = 1,000 joint bootstrap",
        fontsize=5.6, ha="center", va="top", color=GREY)
letter(ax, 68, 34, "c", "Estimands")
rbox(ax, 70, 4, 108, 26, ec=PURPLE)
ax.text(72, 27.5, "Primary: share of variance (Shapley R²) of recalibrated slope, log O:E, ICI and net benefit\n"
        "explained by pipeline choices, database, database × pipeline and model class",
        fontsize=6, va="top", linespacing=1.45)
ax.text(72, 17, "Secondary: verdict instability beyond bootstrap noise · cohort overlap per factor ·\n"
        "between-hospital heterogeneity (eICU) · unrecalibrated metrics · subgroups · time-series module",
        fontsize=6, va="top", linespacing=1.45, color=INK)
ax.text(3, 50, "Not computable outside MIMIC-IV:\nF1 = + culture (no microbiology in\neICU-CRD*, NWICU, Zigong)",
        fontsize=5.8, va="top", color=GREY)
ax.text(3, 38, "*recorded in 22 of 208 hospitals only", fontsize=5.4, va="top", color=GREY)
for e in ("png", "pdf"):
    fig.savefig(os.path.join(OUT, f"fig1_sample_B.{e}"), dpi=600)
print("fig1 samples written")



