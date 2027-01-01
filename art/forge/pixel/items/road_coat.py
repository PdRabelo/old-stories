"""Manto de Estrada (peito, o segundo conjunto de pano; ficha item_manto_estrada.md): pano encerado de quem dorme onde a chuva deixa. Fecha torto,
com um bolso cheio de papel de cada lado e o cachecol de outra pessoa."""
import numpy as np

from forge.pixel import armor as A
from forge.pixel.items import _veste as C
from forge.pixel.items._veste import FLAP, LINEN, TAN, cloth, cols, hide
from forge.pixel.items.apprentice_tunic import PAPER

META = dict(name="Manto de Estrada", name_en="Road Coat", kind="armor", slot="chest", set="estrada", out="item/road_coat.png",
            focus=(13, 9), compare=["leather_chestplate", "iron_chestplate"], desc="Tem um mapa em cada bolso. Nenhum é daqui.",
            desc_en="There is a map in every pocket. None of them is of here.")
WAX = cols("171d1c", "26302d", "37443f", "4a5a52", "607066", "78877a")      # pano encerado verde-cinza
MUSTARD = cols("4a3012", "74501d", "9e7229", "be9140", "d5ae63")
BONE = cols("8d8368", "c6ba98", "e3dabd")


def seam(x):
    """post: a costura em pé na altura x."""
    def post(c, rgb):
        if c["face"] in ("north", "south"):
            rgb[(np.abs(c["X"] - x) < 0.26) & (c["py"] % 4 < 2)] = WAX[1]
        return rgb
    return post


def wet(c, rgb):
    """A barra molhada da estrada, em dentes desiguais."""
    from forge.pixel.items import _vau as V
    deep = 1 + np.floor(V._hash(c["px"] // 2, C.SIDE.get(c["face"], 5), 3) * 3)
    low = (c["h"] - 1 - c["py"]) < deep
    rgb[low] = cols("3a3226", "4a4032")[(c["px"] % 5 == 0).astype(int)][low]
    return rgb


def fringe(c, rgb):
    """A ponta do cachecol: duas listras e a franja."""
    up = c["h"] - 1 - c["py"]
    rgb[(up == 3) | (up == 5)] = MUSTARD[1]
    rgb[(up < 2) & (c["px"] % 2 == 0)] = MUSTARD[1]
    return rgb


def worn():
    m = A.suit("road_coat", "chest")
    m.put("body", "coat", (-4, 4), (11.5, 24), (-2, 2), cloth(WAX, 3, 3, 0.14, seam(-2.5)), inflate=0.32)
    # o lado direito passa por cima do esquerdo, de viés, com três botões de osso
    for n, (y0, y1, x0) in enumerate(((19.5, 23, -1), (16, 19.5, -1.5), (12.5, 16, -2.5))):
        m.put("body", f"over{n}", (x0, 4), (y0, y1), (-2.5, -2), cloth(WAX, 4, 7, 0.12), inflate=0.1 - 0.025 * n)
        m.put("body", f"button{n}", (x0 + 0.5, x0 + 1), (y0 + 1.5, y0 + 2), (-2.9, -2.4), C.iron(2, BONE), inflate=0.1)
    # as abas: atrás aberta no meio, compridas; na frente mais curtas
    for name, x, y0, z, rx, seed in (("fr", (-0.5, 4), 8, (-2.5, -2), 3, 11), ("fl", (-4, -1), 8.5, (-2.5, -2), 3, 13),
                                     ("br", (0.25, 4.25), 6.5, (2, 2.5), -4, 17), ("bl", (-4.25, -0.25), 7.5, (2, 2.5), -4, 19)):
        m.put("body", f"tail_{name}", x, (y0, 13), z, cloth(WAX, 3, seed, 0.14, wet), inflate=0.08, pivot=(0, 13, z[0]), rot=(rx, 0, 0))
    # as mangas, de punho virado; um cotovelo de couro
    C.sleeve(m, "r", (14, 24), cloth(WAX, 3, 23, 0.14), 0.33)
    C.sleeve(m, "l", (14, 24), cloth(WAX, 3, 29, 0.14), 0.33)
    C.sleeve(m, "r", (13.5, 15.5), cloth(WAX, 2, 31, 0), 0.45, "cuff")
    C.sleeve(m, "l", (13.5, 15), cloth(WAX, 2, 33, 0), 0.45, "cuff")
    m.put("rarm", "elbow", (5, 7.5), (16.5, 19.5), (2, 2.5), hide(TAN, 2, 35, post=C.square(FLAP)), inflate=0.06)
    # a capa curta dos ombros, que escorre a chuva
    for s, y in (("r", 21), ("l", 20.5)):
        m.put(s + "arm", f"cape_{s}", C.mirror(s, (4, 8)), (y, 24), (-2, 2), cloth(WAX, 4, 37, 0.1, C.square(WAX, 9, WAX[2])), inflate=0.46)
    m.put("body", "cape_b", (-4, 4), (19, 24), (2, 2.5), cloth(WAX, 4, 41, 0.1), inflate=0.16)
    # bolsos e papéis: o da esquerda não fecha mais
    m.put("body", "pocket_r", (1.5, 4), (9.5, 12), (-3, -2.5), cloth(WAX, 2, 43, 0), inflate=0.06, pivot=(0, 13, -2.5), rot=(3, 0, 0))
    m.put("body", "pocket_l", (-4, -1.5), (9.5, 12), (-3, -2.5), cloth(WAX, 2, 47, 0), inflate=0.06, pivot=(0, 13, -2.5), rot=(3, 0, 0))
    m.put("body", "map", (-3.5, -2), (10.5, 14), (-3, -2.5), cloth(PAPER, 2, 49, 0), pivot=(-2.75, 11, -2.75), rot=(3, 0, 11), inflate=-0.02)
    m.put("body", "note", (-2.5, -1.5), (10.5, 13), (-3, -2.5), cloth(PAPER, 3, 53, 0), pivot=(-2, 11, -2.75), rot=(3, 0, -9), inflate=-0.06)
    # a correia da bolsa, a bolsa chata nas costas
    m.put("body", "satchel", (-3, 2), (12.5, 16.5), (2.5, 3.5), hide(TAN, 2, 57, stitch=("down",), thread=LINEN[3]), inflate=0.1, pivot=(0, 14, 3), rot=(0, 0, -5))
    m.put("body", "satchel_lid", (-3, 2), (14.5, 16.5), (3.5, 4), hide(TAN, 3, 59), inflate=0.08, pivot=(0, 14, 3), rot=(0, 0, -5))
    # o cachecol: uma volta frouxa, uma ponta nas costas e outra na frente
    m.put("body", "scarf", (-3.5, 3.5), (22.5, 24), (-2, 2), cloth(MUSTARD, 3, 61, 0.25), inflate=0.7, pivot=(0, 23, 0), rot=(3, 0, 4))
    m.put("body", "scarf_f", (1, 3), (17, 23), (-3.25, -2.75), cloth(MUSTARD, 3, 67, 0.15, fringe), pivot=(2, 23, -3), rot=(2, 0, 6), inflate=0.06)
    m.put("body", "scarf_b", (-3, -1), (15.5, 23), (3, 3.5), cloth(MUSTARD, 3, 71, 0.15, fringe), pivot=(-2, 23, 3), rot=(-7, 0, -5), inflate=0.06)
    return m


GRID = [".......yyYYYYyy.........",
        ".....eyYYyYYyYYyee......",
        "..eeeeyyyyyyyyyyzeeee...",
        ".eddddezyyzzyyzzeddddc..",
        ".edddddezzdYYyzeddddddc.",
        ".edddddcddeYyyeedddddcc.",
        ".ddddddcddeYyyededddddc.",
        ".ccccccbddeYyzedbccccccb",
        ".dddcb.bddbzyzeed.bdddcb",
        ".ddddb.bddbYyyedd.bddccb",
        ".ddddb.bdeoYyyedc.bddccb",
        ".dddcb.bdeezyzedc.bdddcb",
        ".ddddb.cdeeYzyedc.bdddcb",
        ".ccccb.cdeoyzyddc.bccccb",
        ".cbbba.cdeeeeeddc.bbbbaa",
        ".cbbba.cdeeeedddc.bbbbaa",
        "......PpdeoeeedPPp......",
        "......PPcccccccPpPp.....",
        "......cbbbbdcbbbbbbc....",
        "......cbbbadcbbbbbac....",
        "......dbbbadcdbbbbac....",
        "......ddddcb.dddddccb...",
        "......dmddmb.dmddcmcb...",
        "......mmmm...mmmmmmmm..."]
INKS = {"e": (WAX[5], "cloth"), "d": (WAX[4], "cloth"), "c": (WAX[3], "cloth"), "b": (WAX[2], "cloth"), "a": (WAX[1], "cloth"), "m": (cols("4a4032")[0], "cloth"),
        "Y": (MUSTARD[4], "scarf"), "y": (MUSTARD[3], "scarf"), "z": (MUSTARD[1], "scarf"), "o": (BONE[2], "cloth"), "P": (PAPER[3], "paper"),
        "p": (PAPER[1], "paper")}


def build():
    return C.icon("road_coat", META, GRID, INKS, at=(4, 4), dark={"cloth": WAX[0], "scarf": MUSTARD[0], "paper": WAX[0]})
