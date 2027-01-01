"""Sapatos de Feltro (pés; ficha item_roupa_aprendiz.md): bico virado para cima, um com fivela de latão, o outro amarrado com barbante."""
from forge.pixel import armor as A
from forge.pixel.items import _veste as C
from forge.pixel.items._veste import FLAP, cloth, cols, hide

META = dict(name="Sapatos de Feltro", name_en="Felt Shoes", kind="armor", slot="feet", set="aprendiz", out="item/felt_shoes.png",
            focus=(12, 21), compare=["leather_boots", "iron_boots"], desc="A outra fivela pagou o almoço.",
            desc_en="The other buckle paid for lunch.")
FELT = cols("2a2119", "44372a", "5f4e3c", "7b6750", "957f65")
BRASS = cols("3a2b14", "5f481e", "8a6a2c", "b08c40", "cfae5f", "e6cf8d")


def worn():
    m = A.suit("felt_shoes", "feet")
    for s, seed in (("r", 3), ("l", 9)):
        x = lambda a, b: C.mirror(s, (a, b))
        C.boot(m, s, (0.5, 2.5), cloth(FELT, 3, seed, 0.1), 0.4, "shoe")
        C.boot(m, s, (2, 3), cloth(FELT, 4, seed + 1, 0), 0.5, "fold")
        C.boot(m, s, (0, 0.5), hide(FLAP, 2, seed), 0.44, "sole")
        m.put(s + "boot", f"toe_{s}", x(0.5, 3.5), (0, 1.5), (-3.25, -2.25), cloth(FELT, 3, seed + 2, 0), inflate=0.06)
        m.put(s + "boot", f"curl_{s}", x(1, 3), (1, 2), (-4, -3), cloth(FELT, 4, seed + 3, 0), pivot=(0, 1, -3), rot=(-14, 0, 0))
    m.put("rboot", "buckle", (1, 3), (1.5, 2.5), (-3, -2.5), C.ring(FELT[1], BRASS, 4), inflate=0.1)
    m.put("lboot", "cord", (-4, 0), (1.25, 1.75), (-2, 2), C.rope("y", 5), inflate=0.48, pivot=(-2, 1.5, 0), rot=(8, 0, 0))
    return m


FOLD = ["eeeeeee.", "eddddddc", "ccccccb."]
CURL = ["..ec.", ".eddc", "eddcb", "ddcc.", "dccb."]
BUCKLE = ["GGGG", "GbbG", "gbGg", "gggh"]
CORD = ["....rR", "...RrR", "rRrR.."]
INKS = {"e": (FELT[4], "hide"), "d": (FELT[3], "hide"), "c": (FELT[2], "hide"), "b": (FELT[1], "hide"), "G": (BRASS[5], "iron"), "g": (BRASS[4], "iron"),
        "h": (BRASS[2], "iron"), "R": (C.ROPE[3], "hide"), "r": (C.ROPE[2], "hide")}


def build():
    ic, _ = C.boots(FELT, 3, shaft=7, seed=6, toe=-1)
    for (ox, oy), deco in (((13, 2), CORD), ((4, 9), BUCKLE)):
        C.stamp(ic, FOLD, INKS, (ox, oy + 9))
        C.stamp(ic, CURL, INKS, (ox + 10, oy + 11))
        C.stamp(ic, deco, INKS, (ox + 5, oy + 12))
    return C.finish("felt_shoes", META, ic, dark={"hide": FELT[0], "iron": BRASS[0]})
