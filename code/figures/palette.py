"""Paper-wide colours (supervisor, 20 Nov 2026: Nature-quality, tasteful, neither garish nor black-and-white).
Softened Okabe-Ito, validated with the dataviz palette checker (lightness band, chroma floor, colour-blind and
normal-vision separation all pass; ochre needs direct labels).
Every figure imports from here so the same thing always has the same colour.
"""
import numpy as np
from matplotlib.colors import LinearSegmentedColormap

BLUE, VERMILION, GREEN, OCHRE, PURPLE = "#3B6FB6", "#D1603D", "#3A9E7E", "#C99A2E", "#A35C9E"
BROWN = "#7A5230"  # fifth database (SICdb), 29 Nov 2026
OLIVE = "#6B7A2A"  # sixth database (INSPIRE), 11 Dec 2026
INK, GREY, LIGHT, BAND, NOTE = "#2B2B2B", "#8C8C8C", "#D9D9D9", "#F3F3F3", "#555555"
REF_LS = "-"            # solid reference lines (21 Nov 2026: no dashed lines)

# ECG classes (fixed across all figures)
CLASS = {"Normal": BLUE, "Ischemia": VERMILION, "Arrhythmia_Block": GREEN, "Rate_Abnormality": OCHRE,
         "Others": PURPLE}
CLASS_MARKER = {"Normal": "o", "Ischemia": "s", "Arrhythmia_Block": "^", "Rate_Abnormality": "D", "Others": "v"}
# methods / routes
METHOD = {"image": BLUE, "machine_values": OCHRE, "digitise": GREEN, "other_backbone": PURPLE, "fusion": INK,
          "reference": GREY}

DIV = LinearSegmentedColormap.from_list(
    "paper_div", ["#B3541E", "#E39A6B", "#F6D9C6", "#F2F2F2", "#C9D6EA", "#7B9CCB", "#2F5D8A"])
SEQ = LinearSegmentedColormap.from_list("paper_seq", ["#FFFFFF", "#C9D6EA", "#7B9CCB", "#3B6FB6", "#1F3F6E"])
MINUS = "−"


def fmt(v, nd=3, sign=False):
    s = f"{v:+.{nd}f}" if sign else f"{v:.{nd}f}"
    return s.replace("-", MINUS)


def pale(rgba, w=0.70, grey=0.95):
    """same colour washed out towards light grey: 'not significant'"""
    from matplotlib.colors import to_rgba
    c = np.array(to_rgba(rgba)[:3])
    return tuple((1 - w) * c + w * np.array([grey] * 3)) + (1.0,)

# 11 Dec 2026: six-database palette re-chosen with the dataviz validator (--pairs all): BROWN/OLIVE failed the
# normal-vision floor and PURPLE vs BLUE failed protan separation. Result: all checks pass (worst CVD dE 8.7,
# normal 15.1); ochre, sky and pink are below 3:1 contrast, so databases are always direct-labelled.
WINE, SKY, PINK = "#913C5B", "#4AB0E4", "#E77AB5"
DBCOL = {"test": BLUE, "eicu": OCHRE, "nwicu": GREEN, "zigong": WINE, "sicdb": SKY, "inspire": PINK}
