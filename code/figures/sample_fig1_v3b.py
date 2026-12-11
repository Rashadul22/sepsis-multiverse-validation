"""Figure 1 (final, v2, 28 Nov 2026): study design overview at 180 mm, Arial. Design notes:
docs/manuscript/fig1_design_notes.md. a forking-path tree of the 8 binary choices (256 pipelines), b availability-time
timeline, c development and freezing, d once-only scoring in six databases (counts read from data files, aggregates
only), e analyses with glyphs. Outputs: results/figures/fig1_design.pdf/.png, fig1_design_data.csv; PDF copied to
docs/manuscript/latex/figures/. Previous draft: code/figures/_old_20261128/.
"""
import os, shutil, sys
import db_dtypes  # noqa: F401
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd
from matplotlib.patches import FancyBboxPatch, Rectangle, FancyArrowPatch, Ellipse, Arc, Circle
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from palette import BLUE, OCHRE, PURPLE, GREEN, VERMILION, INK, GREY, LIGHT, BAND, NOTE, BROWN, OLIVE, WINE, SKY, PINK  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(HERE))
OUT = os.path.join(ROOT, "results", "figures"); LX = os.path.join(ROOT, "docs", "manuscript", "latex", "figures")
plt.rcParams.update({"font.family": "Arial", "font.size": 6, "pdf.fonttype": 42})
MM = 1 / 25.4
W, H = 180, 128   # sample v3b: choice matrix + database table (drawn height 118 mm)
DBC = {"test": BLUE, "eicu": OCHRE, "nwicu": GREEN, "zigong": WINE, "sicdb": SKY, "inspire": PINK}
DBN = {"test": ("MIMIC-IV test", "USA · Boston"),
       "eicu": ("eICU-CRD", "USA · 208 hospitals"),
       "nwicu": ("NWICU", "USA · Chicago"),
       "zigong": ("Zigong", "China · Sichuan"),
       "sicdb": ("SICdb", "Austria · Salzburg"),
       "inspire": ("INSPIRE", "Korea · Seoul")}


def counts(s):
    c = pd.read_parquet(os.path.join(ROOT, "data", s, "cohort.parquet"), columns=["hospital_expire_flag"])
    p = pd.read_csv(os.path.join(ROOT, "results", s, "pipeline_cohorts.csv")); p = p[p.n > 0]
    return dict(n=len(c), d=int(c.hospital_expire_flag.sum()), pipes=len(p) * 2, nmin=int(p.n.min()),
                nmax=int(p.n.max()))


C = {s: counts(s) for s in DBC}
dev = len(pd.read_parquet(os.path.join(ROOT, "data", "dev", "cohort.parquet"), columns=["stay_id"]))
pd.DataFrame([dict(set=s, **v) for s, v in C.items()] + [dict(set="dev", n=dev)]).to_csv(
    os.path.join(OUT, "sample_fig1_v3b_data.csv"), index=False)
f = lambda v: f"{v:,}"
FACT = [("F1", "Infection evidence", "antibiotic", "+ culture"), ("F2", "Prophylaxis rule", "none", "≥2 days"),
        ("F3", "SOFA window", "−48/+24 h", "−24/+12 h"), ("F4", "Baseline SOFA", "zero", "prior 24 h"),
        ("F5", "Missing SOFA", "as 0", "≥4 of 6"), ("L", "Landmark", "ICU + 24 h", "onset + 24 h"),
        ("E", "Endpoint", "hospital death", "ICU death"), ("T2", "Missing data", "summaries", "+ indicators")]

fig = plt.figure(figsize=(W * MM, 122 * MM)); ax = fig.add_axes([0, 0, 1, 1])
ax.set_xlim(0, W); ax.set_ylim(6, 128); ax.set_aspect("equal"); ax.axis("off")


def rbox(x, y, w, h, ec=GREY, fc="white", lw=0.7, r=1.2, z=1):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle=f"round,pad=0,rounding_size={r}", fc=fc, ec=ec, lw=lw,
                                zorder=z))


def arrow(a, b, col=GREY, lw=0.9, cs="arc3"):
    ax.add_patch(FancyArrowPatch(a, b, arrowstyle="-|>", mutation_scale=6.5, color=col, lw=lw, connectionstyle=cs,
                                 shrinkA=0, shrinkB=0, zorder=3))


def head(x, y, t, title):
    ax.text(x, y, t, fontsize=8, fontweight="bold", va="top")
    ax.text(x + 3.2, y - 0.25, title, fontsize=6.8, va="top", fontweight="bold", color=INK)


def cylinder(x, y, w, h, col, z=4):
    e = h * 0.22
    ax.add_patch(Rectangle((x, y + e / 2), w, h - e, fc=col, ec="none", zorder=z))
    ax.add_patch(Ellipse((x + w / 2, y + e / 2), w, e, fc=col, ec="none", zorder=z))
    ax.add_patch(Ellipse((x + w / 2, y + h - e / 2), w, e, fc="white", ec=col, lw=0.8, zorder=z + 1))
    for k in (0.38, 0.62):
        ax.add_patch(Arc((x + w / 2, y + e / 2 + k * (h - e)), w, e, theta1=180, theta2=360, color="white",
                         lw=0.5, zorder=z + 1))


def padlock(x, y, s, col=INK, z=5):
    ax.add_patch(Arc((x + s / 2, y + s * 0.62), s * 0.62, s * 0.9, theta1=0, theta2=180, color=col, lw=1.0, zorder=z))
    ax.plot([x + s * 0.19] * 2, [y + s * 0.45, y + s * 0.62], color=col, lw=1.0, zorder=z)
    ax.plot([x + s * 0.81] * 2, [y + s * 0.45, y + s * 0.62], color=col, lw=1.0, zorder=z)
    ax.add_patch(FancyBboxPatch((x, y), s, s * 0.5, boxstyle="round,pad=0,rounding_size=0.3", fc=col, ec="none",
                                zorder=z))
    ax.add_patch(Circle((x + s / 2, y + s * 0.25), s * 0.08, fc="white", ec="none", zorder=z + 1))


# ---------------- a: forking-path tree (8 binary choices -> 256 pipelines)
head(1.5, H - 1.5, "a", "A pre-registered multiverse: 8 binary choices, 256 pipelines")
ROW = 5.6; y0 = 116.5
ax.text(40.5, y0 + 2.6, "reference option", fontsize=5.4, ha="center", va="center", color=NOTE)
ax.text(66.5, y0 + 2.6, "alternative", fontsize=5.4, ha="center", va="center", color=NOTE)
for k, (key, name, a, b) in enumerate(FACT):
    yy = y0 - k * ROW
    if k % 2 == 0:
        ax.add_patch(Rectangle((1.2, yy - ROW / 2), 78, ROW, fc=BAND, ec="none", zorder=0))
    ax.text(2.0, yy, key, fontsize=6, fontweight="bold", va="center")
    ax.text(7.0, yy, name, fontsize=6, va="center")
    rbox(30.5, yy - 1.7, 20, 3.4, ec=VERMILION, fc="white", lw=0.8, r=1.0)
    ax.text(40.5, yy, a, fontsize=5.6, ha="center", va="center")
    rbox(56.5, yy - 1.7, 20, 3.4, ec="#BFBFBF", fc="white", lw=0.6, r=1.0)
    ax.text(66.5, yy, b, fontsize=5.6, ha="center", va="center")
yb = y0 - 8 * ROW + 0.4
ax.text(2.0, yb, "2⁸ = 256 pipelines (one option per row). The 128 with F1 = antibiotic are computable in every",
        fontsize=5.6, va="center")
ax.text(2.0, yb - 2.6, "database; the 128 with F1 = + culture only in MIMIC-IV (no culture data elsewhere).",
        fontsize=5.6, va="center")
ax.add_patch(FancyBboxPatch((2.0, yb - 6.1), 4, 1.6, boxstyle="round,pad=0,rounding_size=0.5", fc="white",
                            ec=VERMILION, lw=0.8))
ax.text(7.2, yb - 5.3, "reference pipeline = all reference options", fontsize=5.6, va="center")

# ---------------- b: timeline by availability time
bx, bw = 104, 73
head(101, H - 1.5, "b", "Prediction at a landmark, using availability time")
yl = 95
ax.annotate("", xy=(bx + bw + 1, yl), xytext=(bx, yl), arrowprops=dict(arrowstyle="-|>", color=INK, lw=0.8,
                                                                       mutation_scale=6))
ev = [(0.03, "ICU\nadmission"), (0.30, "suspected\ninfection"), (0.62, "landmark\n(+24 h)"),
      (0.95, "death or\ndischarge")]
for fx, lab in ev:
    ax.plot([bx + fx * bw] * 2, [yl - 1, yl + 1], color=INK, lw=0.8)
    ax.text(bx + fx * bw, yl - 2, lab, fontsize=5.6, ha="center", va="top", linespacing=1.1)
t0 = bx + 0.62 * bw
ax.add_patch(Rectangle((bx + 0.03 * bw, yl + 1.8), t0 - bx - 0.03 * bw, 7.0, fc=GREY, alpha=0.13, ec="none"))
ax.add_patch(Rectangle((t0, yl + 1.8), bx + 0.95 * bw - t0, 7.0, fc=GREY, alpha=0.10, ec="none"))
ax.plot([t0, t0], [yl - 1, yl + 10.5], color=VERMILION, lw=0.9)
import numpy as np  # noqa: E402
rng = np.random.default_rng(3)       # schematic dots only (no data)
for row, yy in enumerate((yl + 3.6, yl + 6.8)):
    xs = np.sort(rng.uniform(bx + 0.05 * bw, bx + 0.93 * bw, 15))
    for xx in xs:
        used = xx < t0
        ax.add_patch(Circle((xx, yy), 0.55, fc=INK if used else "white", ec=INK if used else GREY, lw=0.6,
                            zorder=4))
ax.text(bx + 0.01 * bw, yl + 12.6, "measurements enter at the time they became available (charted / resulted)",
        fontsize=5.6, va="center", color=NOTE)
ax.text(bx + 0.32 * bw, yl + 9.9, "used as predictors", fontsize=5.6, ha="center", va="center", color=INK)
ax.text(bx + 0.785 * bw, yl + 9.9, "never used", fontsize=5.6, ha="center", va="center", color=GREY)
ax.add_patch(Rectangle((bx + 0.18 * bw, yl - 9.6), 0.36 * bw, 1.4, fc=GREY, alpha=0.45, ec="none"))
ax.text(bx + 0.36 * bw, yl - 11.2, "SOFA window around infection (F3)", fontsize=5.6, ha="center", va="top")
ax.add_patch(Rectangle((t0, yl - 9.6), bx + 0.95 * bw - t0, 1.4, fc=INK, alpha=0.55, ec="none"))
ax.text((t0 + bx + 0.95 * bw) / 2, yl - 11.2, "outcome (E)", fontsize=5.6, ha="center", va="top")

# ---------------- c: development and freezing
head(1.5, 61.5, "c", "Development in MIMIC-IV, then everything frozen")
cy, ch = 41.5, 15
ax.add_patch(Rectangle((8.6, cy + 10.2), 2.4, 2.0, fc=BLUE, ec="none"))
ax.text(13, cy + 11.2, "MIMIC-IV v3.1 development", fontsize=6, fontweight="bold", va="center")
ax.text(13, cy + 7.6, f"80% of patients (hash split)\n{f(dev)} first adult ICU stays", fontsize=5.6, va="center",
        linespacing=1.15)
arrow((47, cy + 7.5), (54, cy + 7.5))
rbox(55, cy + 1, 66, ch - 2, ec=INK, fc=BAND)
ax.text(57, cy + 11.3, "Per pipeline: logistic regression + LightGBM", fontsize=6, fontweight="bold", va="center")
ax.text(57, cy + 6.3, "512 models · hyperparameters tuned once on development data\n"
        "time-series module: GRU, LightGBM-TS (16 pipelines)\nleakage audit passed before training",
        fontsize=5.6, va="center", linespacing=1.2)
arrow((121.5, cy + 7.5), (128, cy + 7.5))
padlock(130, cy + 4.6, 5.2)
ax.text(137.5, cy + 10.6, "Frozen and hashed", fontsize=6, fontweight="bold", va="center")
ax.text(137.5, cy + 6.0, "models, thresholds, scoring scripts\nprotocol registered (OSF)\nbefore any scoring",
        fontsize=5.6, va="center", linespacing=1.15)

# ---------------- d: once-only scoring
head(1.5, 39.0, "d", "Scored once in six databases")
ax.plot([4, 176], [cy - 0.6, cy - 0.6], color=LIGHT, lw=0.5)
arrow((153, cy + 0.3), (153, 37.2), col=INK)
cols = [(4, "Database"), (38, "Setting"), (70, "ICU stays"), (88, "Deaths"), (104, "Pipelines"),
        (122, "Patients per pipeline"), (152, "Split 50/50")]
ty = 34.6
for x_, t_ in cols:
    ax.text(x_, ty, t_, fontsize=5.6, fontweight="bold", va="center", ha="left")
ax.plot([4, 176], [ty - 1.6, ty - 1.6], color=INK, lw=0.5)
for i, s in enumerate(DBC):
    c = C[s]; yy = ty - 4.0 - i * 3.3; col = DBC[s]
    ax.add_patch(Rectangle((4, yy - 1.0), 2.2, 2.0, fc=col, ec="none"))
    ax.text(7.4, yy, DBN[s][0], fontsize=5.8, fontweight="bold", va="center")
    for x_, t_ in [(38, DBN[s][1]), (70, f(c["n"])), (88, f(c["d"])), (104, str(c["pipes"])),
                   (122, f"{f(c['nmin'])}–{f(c['nmax'])}")]:
        ax.text(x_, yy, t_, fontsize=5.6, va="center")
    ax.add_patch(Rectangle((152, yy - 0.7), 11, 1.4, fc=LIGHT, ec="none"))
    ax.add_patch(Rectangle((163, yy - 0.7), 11, 1.4, fc=col, ec="none"))
ax.plot([4, 176], [ty - 4.0 - 5 * 3.3 - 1.9, ty - 4.0 - 5 * 3.3 - 1.9], color=INK, lw=0.5)
ax.text(4, 8.4, "Each database split 50/50:", fontsize=5.6, va="center", fontweight="bold")
ax.add_patch(Rectangle((32, 7.7), 3, 1.4, fc=LIGHT, ec="none"))
ax.text(36, 8.4, "adaptation half (logistic recalibration)", fontsize=5.6, va="center")
[ax.add_patch(Rectangle((78 + q * 0.75, 7.7), 0.75, 1.4, fc=cc, ec="none")) for q, cc in enumerate(DBC.values())]
ax.text(83.5, 8.4, "evaluation half (slope, O:E, ICI, net benefit, AUROC) · joint patient bootstrap, B = 1,000",
        fontsize=5.6, va="center")

for e in ("pdf", "png"):
    fig.savefig(os.path.join(OUT, f"sample_fig1_v3b.{e}"), dpi=600)
print("written fig1_design v2", {s: (v["n"], v["d"], v["pipes"]) for s, v in C.items()}, dev)
