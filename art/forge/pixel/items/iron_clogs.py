"""Tamancos Ferrados (pés; ficha item_ferragens_barqueiro.md): tamanco de convés, de pau, com a ponta e o salto ferrados e meia de lã por dentro."""
import numpy as np

from forge.pixel import armor as A
from forge.pixel.items import _oficio as O
from forge.pixel.items import _vau as V
from forge.pixel.items import _veste as C
from forge.pixel.items._veste import WOOL, cloth

META = dict(name="Tamancos Ferrados", name_en="Ironshod Clogs", kind="armor", slot="feet", set="barqueiro", out="item/iron_clogs.png",
            focus=(14, 24), compare=["leather_boots", "iron_boots"], desc="Ouve-se de longe no cais.",
            desc_en="You can hear them across the dock.")


def worn():
    m = A.suit("iron_clogs", "feet")
    for s, top, seed in (("r", 5.5, 3), ("l", 4.5, 9)):
        x = lambda a, b: C.mirror(s, (a, b))
        C.boot(m, s, (1.5, top), cloth(WOOL, 2, seed, 0.1), 0.38, "sock")
        C.boot(m, s, (top - 1, top), cloth(WOOL, 3, seed + 1, 0), 0.5, "sock_roll")
        C.boot(m, s, (0, 2), V.wood(V.HEART, 4, seed, axis="x"), 0.48, "clog")
        m.put(s + "boot", f"toe_{s}", x(0.5, 3.5), (0, 1.5), (-3.25, -2.25), V.wood(V.HEART, 4, seed + 4, axis="x"), inflate=0.06)
        m.put(s + "boot", f"tip_{s}", x(1, 3), (0.5, 2), (-3.75, -3.25), V.wood(V.HEART, 5, seed + 5, axis="x"), inflate=0.06)
        m.put(s + "boot", f"iron_{s}", x(0.5, 3.5), (0.25, 0.75), (-3.25, -2.25), C.iron(4), inflate=0.16)
        C.boot(m, s, (1, 1.5), C.iron(3), 0.56, "band")
    return m


SOCK = ["ccccccc.", "dcdcdcb.", "bbbbbba."]
SHAFT = ["bcbbbaa"] * 6
TIP = ["..HH", "HHHH", "HhhH", "hhhh"]
INKS = {"d": (WOOL[4], "wool"), "c": (WOOL[3], "wool"), "b": (WOOL[2], "wool"), "a": (WOOL[1], "wool"), "H": (V.HEART[5], "wood"), "h": (V.HEART[4], "wood"),
        "I": (O.IRON[5], "iron"), "i": (O.IRON[4], "iron"), "j": (O.IRON[2], "iron")}


def build():
    ic, (x, y) = C.boots(V.HEART, 4, sole=O.IRON + 20, shaft=10, seed=3, part="wood", solepart="iron", toe=1)
    for ox, oy in ((13, 2), (4, 9)):
        C.stamp(ic, SHAFT, INKS, (ox, oy + 7))
        C.stamp(ic, SOCK, INKS, (ox, oy + 6))
        C.stamp(ic, TIP, INKS, (ox + 11, oy + 12))
        C.stamp(ic, ["IIiiiiii" + "iiiij"], INKS, (ox, oy + 14))
    return C.finish("iron_clogs", META, ic, dark={"wood": V.HEART[0]})
