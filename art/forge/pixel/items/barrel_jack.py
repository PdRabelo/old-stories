"""Gibão de Barril (peito, o primeiro conjunto de ferro; ficha item_ferragens_barqueiro.md): pano grosso costurado em gomos, com dois aros de
barril apertados no peito, por cima de meio barril na frente e meio atrás. Um aro é mais novo que o outro."""
import numpy as np

from forge.pixel import armor as A
from forge.pixel.items import _oficio as O
from forge.pixel.items import _vau as V
from forge.pixel.items import _veste as C
from forge.pixel.items._veste import LINEN, cloth, cols, quilt

META = dict(name="Gibão de Barril", name_en="Barrel Jack", kind="armor", slot="chest", set="barqueiro", out="item/barrel_jack.png",
            focus=(15, 17), compare=["leather_chestplate", "iron_chestplate"], desc="Cheira a peixe salgado.",
            desc_en="Smells of salted fish.")
TAR = cols("1f1b19", "33291f", "4b3b29", "634f35", "7c6545")                # estopa alcatroada
RUST = cols("2a1914", "44271c", "643b28", "845339", "9e6c4c", "b58560")     # o aro velho


def _rivets(c, rgb):
    """Dois rebites onde o aro fecha."""
    if c["face"] == "north":
        for x in (1.75, 3.25):
            rgb[(np.abs(c["X"] - x) < 0.3) & (c["py"] == 1)] = O.IRON[5]
    return rgb


def worn():
    m = A.suit("barrel_jack", "chest")
    m.put("body", "jack", (-4, 4), (11.5, 24), (-2, 2), quilt(TAR, 3, 4, 3), inflate=0.36)
    m.put("body", "collar", (-3.5, 3.5), (23, 24), (-2, 2.5), quilt(TAR, 4, 4, 5), inflate=0.44)
    C.sleeve(m, "r", (17, 24), quilt(TAR, 3, 4, 7), 0.34)
    C.sleeve(m, "l", (15, 24), quilt(TAR, 3, 4, 9), 0.34)
    C.sleeve(m, "r", (14, 17.5), cloth(LINEN, 2, 11), 0.26, "shirt")
    C.sleeve(m, "r", (16.5, 17.5), cloth(TAR, 4, 13, 0), 0.46, "roll")
    # as aduelas: meio barril na frente e meio atrás, cada uma num comprimento
    for n, (x0, x1, y0, y1) in enumerate(((-3.5, -2, 14.5, 21), (-2, -0.5, 13.5, 22), (-0.5, 1, 14, 21.5), (1, 2.5, 13.5, 22.5), (2.5, 3.5, 15, 21))):
        m.put("body", f"stave{n}", (x0, x1), (y0, y1), (-2.75, -2.25), V.wood(V.WOOD, 4 - n % 2, 5 + 3 * n), inflate=-0.02 + 0.03 * (n % 2))
    for n, (x0, x1, y0, y1) in enumerate(((-3.5, -1.5, 14, 22), (-1.5, 0.5, 13.5, 22.5), (0.5, 2, 14.5, 21), (2, 3.5, 13.5, 22))):
        m.put("body", f"back{n}", (x0, x1), (y0, y1), (2.25, 2.75), V.wood(V.WOOD, 4 - n % 2, 25 + 3 * n), inflate=-0.02 + 0.03 * (n % 2))
    # os aros: o novo em cima, o velho embaixo e torto
    m.put("body", "hoop_top", (-4.5, 4.5), (19, 20), (-2.5, 2.5), C.iron(3, post=_rivets), inflate=0.38, pivot=(0, 19.5, 0), rot=(0, 0, 2))
    m.put("body", "hoop_low", (-4.5, 4.5), (15.5, 16.5), (-2.5, 2.5), C.iron(3, RUST, _rivets), inflate=0.35, pivot=(0, 16, 0), rot=(0, 0, -4))
    m.put("body", "lap", (1, 4), (19, 20), (-3.3, -2.8), C.iron(4), inflate=0.04, pivot=(0, 19.5, 0), rot=(0, 0, 2))
    # o ombro direito: um pedaço de aro batido por cima da manga
    m.put("rarm", "pad", (4, 8), (24, 24.5), (-1.5, 1.5), C.iron(3, RUST), inflate=0.08)
    m.put("rarm", "pad_drop", (8, 8.5), (20.5, 24.5), (-1.5, 1.5), C.iron(3, RUST), inflate=0.1)
    # corda de cintura com a cunha de madeira que se usa para apertar o aro
    m.put("body", "cord", (-4, 4), (12.5, 13), (-2, 2), C.rope("x", 3), inflate=0.56)
    m.put("body", "wedge", (-5, -4.5), (10.5, 14), (-1, 0.5), V.wood(V.HEART, 3, 9), pivot=(-4.75, 13, 0), rot=(6, 0, -3), inflate=0.04)
    return m


GRID = ["........bcccccb.........",
        ".....cccabbbbbacccc.....",
        "...pPPdcabbbbbacdcbcd...",
        "..pPqqqcbaaaaabcdcbcdb..",
        "..pqqqrcbcdcbcdbcdcbcd..",
        ".bpPqqrcbcdcbcdbcdcbcda.",
        ".bpqqqrcbWVWVWvbcdcbcda.",
        ".bcqqracbWVWUWvbcdabcda.",
        ".bcdcbajIIIIIIIIIjabcda.",
        ".bcdcb.jjiiioiioij.cdca.",
        ".bccba.xWVVWUWvbxx.cdcba",
        ".lLLlm..WVVWUWvbcd.bcdba",
        ".lLllm..WVVWUVvbcd.bcdcb",
        ".lLllm..WVVWUVvbcd.bccba",
        ".mlllm.QQQWUWVvbqq..aab.",
        "..mmm..qqqPPPPPPPr......",
        ".......rrqqqoqoqqr......",
        ".......cbWVxWrrrrb......",
        ".......cbcdWUWvbcda.....",
        ".......RrRrRrRrRrq......",
        ".......qrqHrqrqrqq......",
        ".......cbHhcbcdbcda.....",
        ".......bbHhbbcbbccb.....",
        ".........h.............."]
INKS = {"a": (TAR[1], "cloth"), "b": (TAR[2], "cloth"), "c": (TAR[3], "cloth"), "d": (TAR[4], "cloth"), "L": (LINEN[3], "cloth"), "l": (LINEN[2], "cloth"),
        "m": (LINEN[1], "cloth"), "W": (V.WOOD[4], "wood"), "V": (V.WOOD[3], "wood"), "U": (V.WOOD[5], "wood"), "v": (V.WOOD[2], "wood"),
        "I": (O.IRON[5], "iron"), "i": (O.IRON[4], "iron"), "j": (O.IRON[3], "iron"), "x": (TAR[0], "cloth"), "o": (O.IRON[1], "iron"),
        "P": (RUST[5], "rust"), "p": (RUST[4], "rust"), "Q": (RUST[4], "rust"), "q": (RUST[3], "rust"), "r": (RUST[2], "rust"),
        "R": (C.ROPE[3], "rope"), "H": (V.HEART[4], "wood"), "h": (V.HEART[3], "wood")}


def build():
    return C.icon("barrel_jack", META, GRID, {**INKS, "r": INKS["r"]}, at=(4, 4), dark={"cloth": TAR[0], "wood": V.WOOD[0], "rust": RUST[0], "rope": TAR[0]})
