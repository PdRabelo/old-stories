"""Calça de Batedor (pernas; ficha item_couro_batedor.md): lona de viagem. A perna direita ganhou a outra aba da sela, de perneira; a esquerda,
um remendo no joelho e a corda que segura a barra."""
import numpy as np

from forge.pixel import armor as A
from forge.pixel.items import _veste as C
from forge.pixel.items._veste import FLAP, SADDLE, TAN, cloth, cols, hide

META = dict(name="Calça de Batedor", name_en="Scout's Trousers", kind="armor", slot="legs", set="batedor", out="item/scout_trousers.png",
            focus=(10, 14), compare=["leather_leggings", "iron_leggings"], desc="O joelho gastou antes do caminho.",
            desc_en="The knee wore out before the road did.")
CANVAS = cols("29251f", "3f392f", "575042", "6f6756", "887f6b")


def _buckles(c, rgb):
    """As três tiras que prendem a perneira por trás."""
    if c["face"] == "east":
        for y in (10, 7.5, 5.5):
            rgb[np.abs(c["Y"] - y) < 0.3] = FLAP[1]
    return rgb


def worn():
    m = A.suit("scout_trousers", "legs")
    for s, seed in (("r", 3), ("l", 9)):
        C.leg(m, s, (3.5, 12), cloth(CANVAS, 3, seed, 0.16))
    # a perneira: a aba da sela, mais comprida por fora
    m.put("rleg", "chap_side", (4, 4.5), (4, 11.5), (-2, 2), hide(FLAP, 4, 21, post=_buckles), inflate=0.14)
    m.put("rleg", "chap_a", (1, 4.5), (7, 11), (-2.5, -2), hide(SADDLE, 3, 5, stitch=("left",)), inflate=0.1)
    m.put("rleg", "chap_b", (1.5, 4.5), (4.5, 7), (-2.5, -2), hide(SADDLE, 3, 8, stitch=("down",)), inflate=0.07)
    m.put("rleg", "chap_back", (2.5, 4.5), (5, 11), (2, 2.5), hide(FLAP, 3, 13), inflate=0.1)
    for n, y in enumerate((9.5, 5.5)):
        m.put("rleg", f"strap{n}", (0, 4), (y, y + 0.5), (-2, 2), hide(FLAP, 2, 17), inflate=0.38)
    # o joelho esquerdo e a corda
    m.put("lleg", "knee", (-3.5, -0.5), (5.5, 8.5), (-2.5, -2), hide(TAN, 3, 31, post=C.square(SADDLE)), pivot=(-2, 7, -2.25), rot=(0, 0, -7))
    m.put("lleg", "cord", (-4, 0), (4, 4.5), (-2, 2), C.rope("y", 5), inflate=0.42, pivot=(-2, 4, 0), rot=(0, 0, 3))
    m.put("lleg", "cord_end", (-4.75, -4.25), (2, 4.5), (-1, -0.5), C.rope("y", 7), pivot=(-4.5, 4.5, -1), rot=(0, 0, -6))
    return m


CHAP = ["SSSSSS..", "TSsssd..", "xsssssd.", "fxxxxxx.", "xSsssdd.", "TSssssd.", "xSsssddx", "xSsssdd.", "TSssssd.", "xSSsssd.",
        "fxxxxxx.", "xSsssdd.", "TsSsssd.", "xsssddd.", "dTsTdT..", ".dddd..."]
KNEE = ["kTttkk", "TTtttk", "tTttts", "kttttk", "ttTttk", "kkttkt"]
CORD = ["RrRrRrqq", "rRrRrqrq"]
INKS = {"S": (SADDLE[4], "hide"), "s": (SADDLE[3], "hide"), "d": (SADDLE[2], "hide"), "k": (SADDLE[1], "hide"), "f": (FLAP[3], "flap"),
        "x": (FLAP[1], "flap"), "T": (TAN[3], "hide"), "t": (TAN[2], "hide"), "R": (C.ROPE[3], "hide"), "r": (C.ROPE[2], "hide"), "q": (C.ROPE[1], "hide")}


def build():
    ic = C.trousers(CANVAS, CANVAS, seed=5)
    C.stamp(ic, CHAP, INKS, (6, 8))
    C.stamp(ic, KNEE, INKS, (19, 15))
    C.stamp(ic, CORD, INKS, (18, 25))
    return C.finish("scout_trousers", META, ic, dark={"cloth": CANVAS[0]})
