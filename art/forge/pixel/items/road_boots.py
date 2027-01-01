"""Botas de Estrada (pés; ficha item_manto_estrada.md): cano alto de amarrar, barro seco até o tornozelo e a sola esquerda presa com barbante."""
import numpy as np

from forge.pixel import armor as A
from forge.pixel.items import _vau as V
from forge.pixel.items import _veste as C
from forge.pixel.items._veste import FLAP, LINEN, cols, hide

META = dict(name="Botas de Estrada", name_en="Road Boots", kind="armor", slot="feet", set="estrada", out="item/road_boots.png",
            focus=(12, 22), compare=["leather_boots", "iron_boots"], desc="A sola abriu antes da cidade.",
            desc_en="The sole gave up before the city.")
HIDE = cols("1d1613", "32261f", "4b3a2f", "665040", "816755", "9b7f6a")
MUD = cols("4c4234", "65594a", "7b6e5b")


def mud(y0):
    """Barro seco até y0, a beira de cima em dentes."""
    def post(c, rgb):
        d = y0 + 1.3 * V._hash(c["px"] // 2, C.SIDE.get(c["face"], 5), 5) - c["Y"]
        rgb[d > 0] = MUD[1]
        rgb[(d > 0) & (V._hash(c["px"] // 3, c["py"], 9) > 0.7)] = MUD[2]
        return rgb
    return post


def laces(c, rgb):
    """O cordão em zigue-zague na frente."""
    if c["face"] == "north":
        mid = c["w"] // 2
        rgb[(c["px"] == mid - 1 - (c["py"] % 4 < 2)) | (c["px"] == mid + (c["py"] % 4 < 2))] = HIDE[1]
        rgb[((c["px"] == mid - 2) | (c["px"] == mid + 1)) & (c["py"] % 3 == 1)] = LINEN[2]
    return rgb


def worn():
    m = A.suit("road_boots", "feet")
    for s, top, seed in (("r", 7, 3), ("l", 6.5, 9)):
        x = lambda a, b: C.mirror(s, (a, b))
        C.boot(m, s, (0, top), hide(HIDE, 3, seed, post=lambda c, rgb: mud(1.2)(c, laces(c, rgb))), 0.4)
        C.boot(m, s, (top - 1, top), hide(HIDE, 4, seed + 1), 0.48, "cuff")
        C.boot(m, s, (0, 0.5), hide(FLAP, 1, seed + 2), 0.47, "sole")
        m.put(s + "boot", f"toe_{s}", x(0.5, 3.5), (0, 2), (-3, -2.5), hide(HIDE, 3, seed + 3, post=mud(0.6)), inflate=0.06)
        m.put(s + "boot", f"tongue_{s}", x(1, 3), (top - 0.5, top + 1), (-2.75, -2.25), hide(HIDE, 2, seed + 4), inflate=0.02, pivot=(0, top, -2.5), rot=(9, 0, 0))
    m.put("lboot", "flap_sole", (-3.5, -0.5), (-0.5, 0), (-3.5, -2), hide(FLAP, 2, 21), inflate=0.02, pivot=(-2, 0, -2), rot=(6, 0, 0))
    m.put("lboot", "twine", (-3.5, -0.5), (-0.25, 2.25), (-2.9, -2.4), C.rope("y", 5), pivot=(-2, 1, -2.5), rot=(0, 0, 0), inflate=-0.1)
    m.put("lboot", "twine_up", (-4, 0), (1.5, 2), (-2, 2), C.rope("y", 7), inflate=0.5, pivot=(-2, 1.5, 0), rot=(5, 0, 0))
    return m


CUFF = ["eeeeeee", "dcddcdb"]
LACE = ["l", ".", "l", ".", "l", ".", "l"]
MUDDY = ["..m.....m.....", "m.mm..m.mmm.m.", "mnmmmmmnmmmmnm", "mmmnmmmmmnmmmm"]
TWINE = [".R", "Rr", "R.", "r."]
INKS = {"e": (HIDE[5], "hide"), "d": (HIDE[4], "hide"), "c": (HIDE[3], "hide"), "b": (HIDE[2], "hide"), "l": (LINEN[3], "hide"), "m": (MUD[1], "hide"),
        "n": (MUD[2], "hide"), "R": (C.ROPE[3], "hide"), "r": (C.ROPE[2], "hide")}


def build():
    ic, _ = C.boots(HIDE, 3, shaft=14, seed=5)
    for ox, oy in ((13, 2), (4, 9)):
        C.stamp(ic, CUFF, INKS, (ox, oy + 3))
        C.stamp(ic, LACE, INKS, (ox + 5, oy + 6))
        C.stamp(ic, MUDDY, INKS, (ox, oy + 13))
    C.stamp(ic, TWINE, INKS, (12, 22))
    return C.finish("road_boots", META, ic, dark={"hide": HIDE[0]})
