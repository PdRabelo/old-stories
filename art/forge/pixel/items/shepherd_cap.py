"""Gorro de Pastor (cabeça; ficha item_pelego_pastor.md): tricô de lã grossa, a beira dobrada e a ponta caída para um lado."""
import numpy as np

from forge.pixel import armor as A
from forge.pixel.items import _veste as C
from forge.pixel.items._veste import cols, face, grid, pick

META = dict(name="Gorro de Pastor", name_en="Shepherd's Cap", kind="armor", slot="head", set="pastor", out="item/shepherd_cap.png",
            focus=(14, 20), compare=["leather_helmet", "iron_helmet"], desc="Pinica.",
            desc_en="Itchy.")
MOSS = cols("262b1f", "3c4430", "566045", "707b59", "8c9671")
RAW = cols("675a48", "8f8068", "b5a688", "d3c6a6")


def knit(ramp, base=3, band=()):
    """Tricô: malhas em V de dois texels; band: as fiadas (a partir de baixo) em lã crua."""
    def fn(c):
        jj, ii = grid(c)
        v = np.full(ii.shape, base + {"up": 1, "down": -1}.get(c["face"], 0))
        v = np.where((ii + jj) % 4 == 0, v - 1, v)
        rgb = pick(ramp, v)
        if c["face"] not in ("up", "down"):
            for b in band:
                rgb[c["h"] - 1 - jj == b] = RAW[2]
                rgb[(c["h"] - 1 - jj == b) & (ii % 4 == 0)] = RAW[1]
        return rgb
    return face(fn)


def worn():
    m = A.suit("shepherd_cap", "head")
    tilt = dict(pivot=(0, 30, 0), rot=(-5, 0, -2))
    m.put("head", "fold", (-4, 4), (29.5, 31), (-4, 4), knit(MOSS, 3, (1,)), inflate=0.68, **tilt)
    m.put("head", "crown", (-4, 4), (30.5, 32), (-4, 4), knit(MOSS, 2), inflate=0.58, **tilt)
    m.put("head", "sag_a", (-4, 2), (32.5, 33.5), (-2.5, 4), knit(MOSS, 3), inflate=0.1, pivot=(0, 32.5, 1), rot=(0, 0, 5))
    m.put("head", "sag_b", (-5.5, -1.5), (32, 33.5), (0, 4.5), knit(MOSS, 2), inflate=0.06, pivot=(-3, 32.5, 2), rot=(0, 0, 16))
    m.put("head", "tip", (-6, -5), (29.5, 32.5), (1.5, 3.5), knit(MOSS, 3), pivot=(-5.5, 32.5, 2.5), rot=(0, 0, -6))
    m.put("head", "bob", (-6.5, -5), (28.5, 30), (1.5, 3.5), C.fleece(RAW, 2, 4), inflate=0.06)
    return m


GRID = ["..........ddddd.........",
        ".......dddccbccddd......",
        ".....ddccbccbccbccdd....",
        "....dcbccbccbccbccbcdd..",
        "...dccbccbccbccbccbccbd.",
        "..dccbccbccbccbccbccbbcb",
        "..cbccbccbccbccbccbbcbba",
        ".dccbccbccbccbccbcbaabba",
        ".cbccbccbccbccbccbb..cba",
        ".bccbccbccbccbccbba..bba",
        ".cbccbccbccbccbbcba..cb.",
        "dddcdddcdddcdddcdccb.bba",
        "ccbcccbcccbcccbcccba.cba",
        "RRrRRRrRRRrRRRrRRrrsRRrr",
        "rRRRrRRRrRRRrRRRrrssRrrs",
        "ccbcccbcccbcccbccbbarrss",
        "bbabbbabbbabbbabbbaa.ss.",
        ".aaaaaaaaaaaaaaaaaa....."]
INKS = {**{k: (MOSS[i], "wool") for i, k in enumerate("zabcd")}, "R": (RAW[3], "hide"), "r": (RAW[2], "hide"), "s": (RAW[1], "hide")}


def build():
    return C.icon("shepherd_cap", META, GRID, INKS, at=(4, 7), dark={"wool": MOSS[0] * 0.7, "hide": RAW[0] * 0.5})
