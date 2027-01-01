"""Calça de Barqueiro (pernas; ficha item_ferragens_barqueiro.md): estopa alcatroada, com a tampa da panela amarrada no joelho esquerdo."""
import numpy as np

from forge.pixel import armor as A
from forge.pixel.items import _oficio as O
from forge.pixel.items import _vau as V
from forge.pixel.items import _veste as C
from forge.pixel.items._veste import cloth, cols, quilt

META = dict(name="Calça de Barqueiro", name_en="Boatman's Trousers", kind="armor", slot="legs", set="barqueiro", out="item/boatman_trousers.png",
            focus=(20, 16), compare=["leather_leggings", "iron_leggings"], desc="A tampa da panela também serviu.",
            desc_en="The pot's lid came in handy too.")
SAIL = cols("2a2622", "433c33", "625848", "7d715c", "978a72")               # lona de vela velha
POT = cols("15161a", "23252b", "343740", "484c57", "636873", "868b94")


def lid(c):
    """A tampa: o aro claro, o miolo mais escuro com um anel batido."""
    rgb = O.iron_rgb(c, (c["h"], c["w"]), 4, ramp=POT)
    if c["face"] == "north":
        r = np.hypot(c["X"] + 2, c["Y"] - 7.25)
        rgb[r < 1.7] = POT[3]
        rgb[(r < 1.25) & (r > 0.8)] = POT[2]
    return rgb


def worn():
    m = A.suit("boatman_trousers", "legs")
    for s, y0, seed in (("r", 2.5, 3), ("l", 2, 7)):
        C.leg(m, s, (y0, 12), cloth(SAIL, 3, seed, 0.18))
        C.leg(m, s, (8.5, 12), quilt(SAIL, 2, 4, seed), 0.42, "thigh")
    lidded = dict(pivot=(-2, 7.25, -2.5), rot=(0, 0, 10))
    m.put("lleg", "lid", (-3.5, -0.5), (5.75, 8.75), (-2.9, -2.4), C.face(lid), **lidded)
    m.put("lleg", "lid_x", (-4, 0), (6.5, 8), (-2.9, -2.4), C.face(lid), inflate=-0.04, **lidded)
    m.put("lleg", "lid_y", (-2.75, -1.25), (5.25, 9.25), (-2.9, -2.4), C.face(lid), inflate=-0.08, **lidded)
    m.put("lleg", "knob", (-2.5, -1.5), (6.75, 7.75), (-3.5, -3), V.wood(V.HEART, 4, 5), inflate=0.04)
    for n, (y, rz) in enumerate(((6, -4), (8, 5))):
        m.put("lleg", f"tie{n}", (-4.5, 0), (y, y + 0.5), (-2.5, 2.5), C.rope("y", 5 + n), inflate=0.02, pivot=(-2, y, 0), rot=(0, 0, rz))
    return m


LID = ["..eeee..", ".edddde.", "edcccccd", "RdcHHcbR", "rdcHhcbr", "edcccbbd", ".cbbbbc.", "..cccc.."]
INKS = {"e": (POT[5], "iron"), "d": (POT[4], "iron"), "c": (POT[3], "iron"), "b": (POT[2], "iron"), "H": (V.HEART[5], "iron"), "h": (V.HEART[3], "iron"),
        "R": (C.ROPE[3], "rope"), "r": (C.ROPE[2], "rope"), "q": (C.ROPE[1], "rope")}


def build():
    ic = C.trousers(SAIL, SAIL, seed=13)
    C.stamp(ic, LID, INKS, (18, 13))
    return C.finish("boatman_trousers", META, ic, dark={"cloth": SAIL[0], "rope": SAIL[0]})
