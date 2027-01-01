"""Pelego de Pastor (peito, o primeiro conjunto de couro; ficha item_pelego_pastor.md): um pelego com um buraco para a cabeça, a lã para fora,
amarrado com barbante. Os braços só têm a camisa arregaçada: é o que um pastor da Campina veste todo dia."""
import numpy as np

from forge.pixel import armor as A
from forge.pixel.items import _veste as C
from forge.pixel.items._veste import TAN, cloth, cols, fleece, hide

META = dict(name="Pelego de Pastor", name_en="Shepherd's Fleece", kind="armor", slot="chest", set="pastor", out="item/fleece_vest.png",
            focus=(15, 20), compare=["leather_chestplate", "iron_chestplate"], desc="A ovelha era brava.",
            desc_en="The sheep had a temper.")
SHEEP = cols("675a48", "8f8068", "b5a688", "d3c6a6", "e8ddc1")              # lã crua, um pouco suja
SMOCK = cols("383126", "4f4536", "695d49", "7f725a", "93866b")             # a camisa, de estopa


def _mark(c, rgb):
    """A marca de tinta do dono, como se pinta em ovelha: dois riscos tortos, quase apagados."""
    if c["face"] == "south":
        x, y = c["X"], c["Y"]
        hit = (np.abs(x - 0.45 * (y - 20) - 1.2) < 0.55) & (np.abs(y - 20) < 2.3)
        hit |= (np.abs(x - 0.45 * (y - 20) + 0.9) < 0.55) & (np.abs(y - 19.6) < 1.6)
        ink = cols("7d4a3c", "96604e")[(c["py"] % 3 == 0).astype(int)]
        rgb[hit] = ink[hit]
    return rgb


def worn():
    m = A.suit("fleece_vest", "chest")
    m.put("body", "shirt", (-4, 4), (12, 24), (-2, 2), cloth(SMOCK, 3, 5), inflate=C.SKIN)
    C.sleeve(m, "r", (18.5, 24), cloth(SMOCK, 3, 7))
    C.sleeve(m, "l", (17, 24), cloth(SMOCK, 3, 15))
    for s, y in (("r", 18), ("l", 16.5)):
        C.sleeve(m, s, (y, y + 1), cloth(SMOCK, 4, 21, 0), 0.4, "roll")
    # o pelego: frente e costas, as beiras em pontas desiguais
    wool, edge = fleece(SHEEP, 3, 3), fleece(SHEEP, 2, 9)
    m.put("body", "front", (-3.5, 3.5), (12.5, 22.5), (-2.5, -2), wool, inflate=0.12)
    for n, (x, y) in enumerate((((-3.5, -1), (22.5, 24)), ((1.5, 3.5), (22.5, 24)))):
        m.put("body", f"strap_{n}", x, y, (-2.5, -2), wool, inflate=0.1)
    for n, (x0, x1, y0) in enumerate(((-3.5, -1.5, 11), (-1, 1.5, 11.5), (2, 3.5, 10.5))):
        m.put("body", f"tuft_f{n}", (x0, x1), (y0, 12.5), (-2.5, -2), edge, inflate=0.06)
    m.put("body", "back", (-4, 4), (12, 24), (2, 2.5), fleece(SHEEP, 3, 13, _mark), inflate=0.12)
    for n, (x0, x1, y0) in enumerate(((-4, -2, 10), (-1.5, 1, 11), (1.5, 4, 9.5))):
        m.put("body", f"tuft_b{n}", (x0, x1), (y0, 12), (2, 2.5), edge, inflate=0.06)
    # tufos soltos, para o contorno não ser reto
    for n, (x, y, z) in enumerate(((-3, 20.5, -3), (1, 21, -3), (-0.5, 18, -3), (2, 17, -3), (-3.5, 16.5, -3), (-3.5, 21, 2.5), (2, 20.5, 2.5),
                                   (2.5, 16.5, 2.5), (-1.5, 17, 2.5), (-4, 13, 2.5), (1, 12.5, 2.5))):
        m.put("body", f"lock{n}", (x, x + 1.5), (y, y + 1), (z, z + 0.5), fleece(SHEEP, 4 if n % 2 else 3, 30 + n), inflate=-0.02)
    # o avesso de couro aparece na gola virada
    m.put("body", "collar", (-3, 3), (22.5, 24), (2.5, 3), hide(TAN, 3, 5), pivot=(0, 24, 2.5), rot=(-10, 0, 0), inflate=0.06)
    # os ombros: a pele passa por cima e cai um pouco
    for s in "rl":
        m.put(s + "arm", f"shoulder_{s}", C.mirror(s, (4, 7)), (24, 24.5), (-2, 2), wool, inflate=0.1)
        m.put(s + "arm", f"drop_{s}", C.mirror(s, (7, 7.5) if s == "r" else (7.5, 8)), (24, 24.5), (-1.5, 2), edge, inflate=0.06)
    # barbante em duas voltas, com o nó de lado e as pontas
    m.put("body", "cord", (-4, 4), (14.5, 15), (-2.5, 2.5), C.rope("x", 3), inflate=0.24, pivot=(0, 15, 0), rot=(0, 0, 3))
    m.put("body", "cord_2", (-4, 4), (15.5, 16), (-2.5, 2.5), C.rope("x", 8), inflate=0.2, pivot=(0, 15, 0), rot=(0, 0, -2))
    m.put("body", "knot", (1.5, 2.5), (14.5, 16), (-3, -2.5), C.rope("y", 5), inflate=0.1)
    for n, (x, y, rz) in enumerate(((1.25, 11.5, -7), (2.25, 12.5, 9))):
        m.put("body", f"end_{n}", (x, x + 0.5), (y, 14.5), (-3, -2.5), C.rope("y", 11), pivot=(x, 14.5, -2.75), rot=(0, 0, rz))
    return m


GRID = ["....lm............ml....",
        "...hhWl..........lWhh...",
        ".lhwWWWl.m....m.lWWWwhl.",
        "llWhwwWWlnm..mnlWWwhwWml",
        "llwWWwhWWlnnnnlWWhwWwwml",
        "lmwwhwWWwWllllWwWWwhwwmm",
        "lmmshwwWWhWWWWhwWWwwsmmm",
        "nnn.wwhWwwWhwWWwhWws.nnn",
        "....swWWwhwWWhwWWwhs....",
        "....wwhwWWwwhwWWhwws....",
        "....wWWwhwWWwwhwWWws....",
        "....shwWWwhwWWwwhwss....",
        "....RrRrRwwWWhwRrRrq....",
        "....wwsrRrRrRRrRrwss....",
        "....rRrRrrqqwRrqRrqq....",
        "....wWwwhwWWwqRrwhws....",
        "....swWWwwhwWrwqWwss....",
        "....whwWWwwhwRwrwwhs....",
        "....wwhswWWwsrwqswws....",
        "....sws.swhw.r.qwwss....",
        ".....s...sws...r.ss.....",
        "..........s.....s......."]
INKS = {"W": (SHEEP[4], "wool"), "w": (SHEEP[3], "wool"), "h": (SHEEP[2], "wool"), "s": (SHEEP[1], "wool"), "l": (SMOCK[4], "cloth"),
        "m": (SMOCK[3], "cloth"), "n": (SMOCK[1], "cloth"), "R": (C.ROPE[3], "hide"), "r": (C.ROPE[2], "hide"), "q": (C.ROPE[0], "hide")}


def build():
    return C.icon("fleece_vest", META, GRID, INKS, at=(4, 5), dark={"wool": SHEEP[0] * 0.5, "cloth": SMOCK[0] * 0.6})
