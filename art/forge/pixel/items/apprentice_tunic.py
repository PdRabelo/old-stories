"""Túnica de Aprendiz (peito, o primeiro conjunto de pano; ficha item_roupa_aprendiz.md): lã desbotada, uma manga que pegou fogo na aula, o bolso
com papel enrolado e a faixa de amarrar com um caderninho pendurado."""
import numpy as np

from forge.pixel import armor as A
from forge.pixel.items import _vau as V
from forge.pixel.items import _veste as C
from forge.pixel.items._veste import LINEN, cloth, cols, hide

META = dict(name="Túnica de Aprendiz", name_en="Apprentice's Tunic", kind="armor", slot="chest", set="aprendiz", out="item/apprentice_tunic.png",
            focus=(6, 20), compare=["leather_chestplate", "iron_chestplate"], desc="A manga foi culpa do professor.",
            desc_en="The sleeve was the teacher's fault.")
PLUM = cols("261a24", "3d2a38", "573d4e", "705263", "8a6a79")               # lã tingida de amora, desbotada
PAPER = cols("8d7a58", "b9a67c", "d9c9a0", "ece0c0")
INK = cols("1d2030", "2c3350")


def scorch(y0):
    """post: a beira queimada em línguas a partir de y0, do carvão à brasa apagada."""
    def post(c, rgb):
        d = y0 + 2.2 * V._hash(np.floor(c["ii"] if "ii" in c else c["px"]) // 2, C.SIDE[c["face"]], 7) - c["Y"]
        rgb[d > 0] = V.CHAR[3]
        rgb[d > 0.6] = V.CHAR[2]
        rgb[d > 1.2] = V.CHAR[1]
        return rgb
    return post


def blot(c, rgb):
    """Tinta derramada na manga de escrever."""
    if c["face"] in ("north", "west"):
        u = c["X"] + 6 if c["face"] == "north" else c["Z"] + 1
        r = np.hypot(u, (c["Y"] - 15.2) * 0.8)
        rgb[(r < 1.0) & (u < 0.6)] = INK[1]
        rgb[(np.abs(u + 0.3) < 0.3) & (c["Y"] < 15.5)] = INK[0]                  # escorreu
    return rgb


def trim(c, rgb):
    """A barra de linha crua."""
    rgb[(c["h"] - 1 - c["py"]) == 1] = LINEN[2]
    return rgb


def worn():
    m = A.suit("apprentice_tunic", "chest")
    m.put("body", "tunic", (-4, 4), (11.5, 24), (-2, 2), cloth(PLUM, 3, 3, 0.16), inflate=0.32)
    m.put("body", "neck", (-1.5, 1.5), (21.5, 24), (-2.25, -1.75), cloth(LINEN, 3, 5, 0), inflate=0.12)
    for s, x0, x1, rz in (("a", 0.5, 2, 14), ("b", -2, -0.5, -14)):         # a gola em V
        m.put("body", f"lapel_{s}", (x0, x1), (20.5, 24), (-2.5, -2), cloth(PLUM, 4, 7, 0), inflate=0.06, pivot=((x0 + x1) / 2, 24, -2.25), rot=(0, 0, rz))
    # a saia curta: quatro panos, abertos dos lados
    for name, x, y0, z, rx, seed in (("fr", (0, 4), 8.5, (-2.5, -2), 3, 11), ("fl", (-4, -0.5), 9, (-2.5, -2), 3, 13),
                                     ("br", (0.5, 4), 9, (2, 2.5), -3, 17), ("bl", (-4, 0), 8, (2, 2.5), -3, 19)):
        m.put("body", f"skirt_{name}", x, (y0, 13), z, cloth(PLUM, 3, seed, 0.16, trim), inflate=0.08, pivot=(0, 13, z[0]), rot=(rx, 0, 0))
    # a manga esquerda larga e manchada; a direita queimada, com a camisa de fora
    C.sleeve(m, "l", (16, 24), cloth(PLUM, 3, 23, 0.16), 0.32)
    C.sleeve(m, "l", (13.5, 17), cloth(PLUM, 3, 27, 0.1, lambda c, rgb: blot(c, trim(c, rgb))), 0.5, "bell")
    C.sleeve(m, "r", (16, 24), cloth(PLUM, 3, 29, 0.16, scorch(16)), 0.34)
    C.sleeve(m, "r", (13, 16.5), cloth(LINEN, 3, 31), 0.26, "shirt")
    m.put("rarm", "shred", (5, 6.5), (14.5, 16), (-2.5, -2), cloth(PLUM, 2, 33, 0, scorch(15.5)), pivot=(5.5, 16, -2.25), rot=(5, 0, 6))
    # a faixa, o nó e as pontas
    m.put("body", "sash", (-4, 4), (12.5, 14), (-2, 2), cloth(LINEN, 2, 37, 0.25), inflate=0.46, pivot=(0, 13, 0), rot=(0, 0, 3))
    for n, (x, y0, rz) in enumerate(((1, 8, -5), (2, 9.5, 8))):
        m.put("body", f"sash_{n}", (x, x + 1), (y0, 13.5), (-3, -2.5), cloth(LINEN, 3 - n, 41 + n, 0, trim), pivot=(x, 13.5, -2.75), rot=(2, 0, rz), inflate=0.04 * n)
    # o bolso com o papel, e o caderninho no quadril
    m.put("body", "roll_a", (-3, -2.5), (18, 22), (-3, -2.5), cloth(PAPER, 2, 43, 0), pivot=(-2.75, 18, -2.75), rot=(0, 0, 9), inflate=0.1)
    m.put("body", "roll_b", (-2, -1.5), (18, 21), (-3, -2.5), cloth(PAPER, 3, 47, 0), pivot=(-1.75, 18, -2.75), rot=(0, 0, -6), inflate=0.08)
    m.put("body", "pocket", (-3.5, -1), (16.5, 19.5), (-3, -2.5), cloth(PLUM, 2, 49, 0, C.square(LINEN, 5, LINEN[1])), inflate=0.06)
    m.put("body", "book", (-5.5, -4.5), (9, 12), (-1.5, 1), cloth(PAPER, 2, 51, 0), pivot=(-5, 12.5, 0), rot=(0, 0, -5))
    m.put("body", "book_skin", (-5.5, -4.5), (9, 12), (-2, 1), hide(C.TAN, 2, 53), pivot=(-5, 12.5, 0), rot=(0, 0, -5), inflate=-0.1)
    return m


GRID = ["........dLLLLLd.........",
        ".....ddcdLlllLdcdd......",
        "...dddccddLlLddccddd....",
        "..ddcccccddLddbccccdd...",
        "..dcccbcccddPcbbcccccb..",
        ".ddcccbcccccPpPpcccccb..",
        ".dcccbbcccccPpPpcbcccbb.",
        ".dcccb.cccbbbPpPbcbccca.",
        ".ccxcb.cccbbmbmbmbaccba.",
        ".xxxxx.cccbbbbbbbba.cccb",
        ".xyxyx.cccbbmbbbbma.cccb",
        ".yyLyy.cccbbbmbmbba.dccb",
        ".LLLll.cccbcccccbba.dccb",
        ".LllLm.LLLlLLlLlllm.ckkb",
        ".Lllmm.llLlmlllmlmm.kkkb",
        ".mllm..ccLlcLlccbba.LLLL",
        "..mm...ccLlcLlccbTTTbbba",
        ".......ccLlccLlcbTPPT...",
        "......dccLmccLlccTPpT...",
        "......dccLLcbmmccTPpt...",
        "......cccmmcbcccctttt...",
        "......LLLLLLbcccba......",
        "......cbbbbbbLLLLL......",
        "............cbbbbb......"]
INKS = {"d": (PLUM[4], "cloth"), "c": (PLUM[3], "cloth"), "b": (PLUM[2], "cloth"), "a": (PLUM[1], "cloth"), "L": (LINEN[3], "linen"), "l": (LINEN[2], "linen"),
        "m": (LINEN[1], "linen"), "x": (V.CHAR[3], "char"), "y": (V.CHAR[1], "char"), "P": (PAPER[3], "linen"), "p": (PAPER[1], "linen"),
        "k": (INK[1], "cloth"), "T": (C.TAN[2], "hide"), "t": (C.TAN[1], "hide")}


def build():
    return C.icon("apprentice_tunic", META, GRID, INKS, at=(4, 4), dark={"cloth": PLUM[0], "linen": PLUM[0], "char": V.CHAR[0]})
