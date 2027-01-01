"""Túnica de Aprendiz (peito, o primeiro conjunto de pano; ficha item_roupa_aprendiz.md): túnica roxa sem manga sobre a camisa clara, o livro da
escola preso nas costas por uma correia, e a manga direita queimada até o cotovelo.

Uma cor por peça (parecer de 2027-01-01, "monocolor, não dá pra entender o que é o quê"): capuz azul, camisa clara, túnica roxa, couro na correia e no
cinto, calça cor de areia."""
import numpy as np

from forge.pixel import armor as A
from forge.pixel.items import _vau as V
from forge.pixel.items import _veste as C
from forge.pixel.items._veste import FLAP, LINEN, SADDLE, cloth, cols, hide

META = dict(name="Túnica de Aprendiz", name_en="Apprentice's Tunic", kind="armor", slot="chest", set="aprendiz", out="item/apprentice_tunic.png",
            focus=(14, 17), compare=["leather_chestplate", "iron_chestplate"], desc="A manga foi culpa do professor.",
            desc_en="The sleeve was the teacher's fault.")
PLUM = cols("2a1526", "4a2742", "6c3b5f", "875079", "a36b94")               # lã tingida de amora
BLUE = cols("171f30", "27354f", "3b4f72", "536a90", "7088ab")               # azul de tinta: o capuz e uma das meias
PAPER = cols("8d7a58", "b9a67c", "d9c9a0", "ece0c0")
BRASS = cols("3a2b14", "5f481e", "8a6a2c", "b08c40", "cfae5f", "e6cf8d")
COVER = cols("2b0f0d", "551d18", "7d2f25", "9c4434", "b86350")              # a capa do livro
INK = BLUE


def scorch(y0):
    """post: a beira queimada em línguas a partir de y0, da queimadura clara ao carvão."""
    def post(c, rgb):
        d = y0 + 2.2 * V._hash(c["px"] // 2, C.SIDE[c["face"]], 7) - c["Y"]
        for low, tone in ((0, 4), (0.5, 3), (1.0, 1)):
            rgb[d > low] = V.CHAR[tone]
        return rgb
    return post


def blot(c, rgb):
    """Tinta derramada na manga de escrever, escorrendo."""
    if c["face"] in ("north", "west"):
        u = c["X"] + 6 if c["face"] == "north" else c["Z"] + 0.5
        rgb[np.hypot(u, (c["Y"] - 17.5) * 0.8) < 1.1] = INK[2]
        rgb[(np.abs(u + 0.3) < 0.3) & (c["Y"] < 17.5) & (c["Y"] > 15)] = INK[2]
    return rgb


def trim(c, rgb):
    """A barra de linha crua, dois texels."""
    up = c["h"] - 1 - c["py"]
    rgb[(up == 1) | (up == 2)] = LINEN[3]
    return rgb


def cover(c):
    """A capa do livro: cantoneiras de latão e um losango no meio; a lombada à direita de quem olha."""
    h, w = c["h"], c["w"]
    jj, ii = C.grid(c)
    rgb = C.pick(COVER, np.full((h, w), 3 + (c["face"] == "up") - (c["face"] == "down")))
    if c["face"] == "south":
        edge = np.minimum.reduce([ii, jj, w - 1 - ii, h - 1 - jj])
        rgb[edge == 1] = COVER[1]
        rgb[np.minimum(ii, w - 1 - ii) + np.minimum(jj, h - 1 - jj) < 3] = BRASS[4]
        far = np.abs(ii - (w - 1) / 2) + np.abs(jj - (h - 1) / 2)
        rgb[far < 2.6] = BRASS[4]
        rgb[far < 1.1] = COVER[1]
    return rgb


def pages(c):
    """O miolo: folhas em riscos finos."""
    jj, ii = C.grid(c)
    along = jj if c["face"] in ("up", "down") else ii
    return C.pick(PAPER, np.where(along % 2 == 0, 3, 1))


def worn():
    m = A.suit("apprentice_tunic", "chest")
    m.put("body", "tunic", (-4, 4), (11.5, 24), (-2, 2), cloth(PLUM, 3, 3, 0.1), inflate=0.34)
    # o decote em V mostra a camisa
    for n, (hx, y0) in enumerate(((2, 22.5), (1.5, 21.5), (0.5, 20.5))):
        m.put("body", f"neck{n}", (-hx, hx), (y0, y0 + (1.5 if n == 0 else 1)), (-2.25, -1.75), cloth(LINEN, 4, 5, 0), inflate=0.2 - 0.03 * n)
    # as mangas da camisa: a esquerda inteira, com punho e tinta; a direita acabou no cotovelo
    C.sleeve(m, "l", (13, 24), cloth(LINEN, 4, 23, 0.12, blot), 0.3)
    C.sleeve(m, "l", (13, 14), cloth(PLUM, 3, 27, 0), 0.44, "cuff")
    C.sleeve(m, "r", (17.5, 24), cloth(LINEN, 4, 29, 0.12, scorch(17.5)), 0.32)
    m.put("rarm", "shred", (5, 6.5), (16, 17.5), (-2.5, -2), cloth(LINEN, 2, 33, 0, scorch(17)), pivot=(5.5, 17.5, -2.25), rot=(5, 0, 6))
    for s in "rl":                                                            # a beira da túnica no ombro
        m.put(s + "arm", f"cap_{s}", C.mirror(s, (4, 6.5)), (22.5, 24), (-2, 2), cloth(PLUM, 4, 35, 0, trim), inflate=0.42)
    # a saia: dois panos na frente e um atrás, com a barra clara
    for name, x, y0, z, rx, seed in (("fr", (0.5, 4.5), 8.5, (-2.5, -2), 3, 11), ("fl", (-4.5, -0.5), 8.5, (-2.5, -2), 3, 13),
                                     ("b", (-4.5, 4.5), 8, (2, 2.5), -3, 17)):
        m.put("body", f"skirt_{name}", x, (y0, 13), z, cloth(PLUM, 3, seed, 0.1, trim), inflate=0.08, pivot=(0, 13, z[0]), rot=(rx, 0, 0))
    # o cinto, com a fivela de latão
    m.put("body", "belt", (-4, 4), (12.5, 14), (-2, 2), hide(SADDLE, 3, 37), inflate=0.48)
    m.put("body", "buckle", (-1, 1), (12, 14.5), (-3, -2.5), C.ring(SADDLE[1], BRASS, 4), inflate=0.02)
    # a correia do livro: do ombro direito ao quadril esquerdo, na frente e atrás
    lean = dict(pivot=(0, 19, 0), rot=(0, 0, -36))
    m.put("body", "strap_f", (-0.75, 0.75), (13.5, 24), (-3, -2.5), hide(SADDLE, 4, 41, stitch=("left",)), inflate=-0.02, **lean)
    # o livro, torto nas costas: capa, miolo, capa, e a tira que o fecha
    book = dict(pivot=(0, 18.5, 3), rot=(0, 0, 9))
    m.put("body", "book_in", (-2.5, 2.5), (15.5, 21.5), (2.5, 3), C.face(cover), inflate=0.02, **book)
    m.put("body", "book_pages", (-2, 2.5), (16, 21), (3, 4), C.face(pages), inflate=0.02, **book)
    m.put("body", "book_out", (-2.5, 2.5), (15.5, 21.5), (4, 4.5), C.face(cover), inflate=0.04, **book)
    m.put("body", "book_spine", (-3, -2.5), (15.5, 21.5), (2.5, 4.5), hide(COVER, 2, 43), inflate=0.0, **book)
    m.put("body", "book_band", (-3, 2.5), (16.5, 17.5), (2.5, 4.5), hide(SADDLE, 3, 47), inflate=0.14, **book)
    return m


GRID = ["......PPLLLLLLPP........",
        "...LLPPQPLLLLPQPPLL.....",
        "..LlLLPQQPLLPQQPLLlL....",
        ".LLLlLPQQQPPQQrRPLLlL...",
        ".LLlLLPQQQQQQrRrQLlLL...",
        ".LlLLmPQQQQQrRrQQmLLl...",
        ".LLlLmQQQQQrRrQQqmLlL...",
        ".xLxLmQQQQrRrQQQqmLLLl..",
        ".yxyxmQQQrRrQQQQqmLkkl..",
        "..y.y.QQrRrQQQQQqmLkkl..",
        "......QrRrQQQQQQqmLLkl..",
        "......QRrQQQQQQQqmLLkl..",
        "......rrrrGGGGrrs.PQQq..",
        "......RrrrGssGrrs.LLl...",
        "......ssssGGGGsss.......",
        "......QQQQQq.QQQQ.......",
        ".....QQQQQQq.QQQQq......",
        ".....QQQQQQq.QQQQq......",
        ".....QQQQQQq.QQQQq......",
        ".....LLLLLLl.LLLLl......",
        ".....QQQQQQq.QQQQq......"]
INKS = {"P": (PLUM[4], "cloth"), "Q": (PLUM[3], "cloth"), "q": (PLUM[2], "cloth"), "L": (LINEN[4], "linen"), "l": (LINEN[3], "linen"), "m": (LINEN[1], "linen"),
        "x": (V.CHAR[3], "char"), "y": (V.CHAR[1], "char"), "k": (BLUE[2], "linen"), "R": (SADDLE[5], "hide"), "r": (SADDLE[4], "hide"),
        "s": (SADDLE[2], "hide"), "G": (BRASS[4], "iron")}


def build():
    return C.icon("apprentice_tunic", META, GRID, INKS, at=(5, 5), dark={"cloth": PLUM[0], "linen": PLUM[0], "char": V.CHAR[0], "iron": SADDLE[0]})
