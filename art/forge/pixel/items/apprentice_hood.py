"""Capuz de Aprendiz (cabeça; ficha item_roupa_aprendiz.md): a mesma lã, a ponta caída para trás e uma pena de escrever espetada na beira."""
from forge.pixel import armor as A
from forge.pixel.items import _veste as C
from forge.pixel.items._veste import LINEN, cloth, cols
from forge.pixel.items.apprentice_tunic import INK, PLUM

META = dict(name="Capuz de Aprendiz", name_en="Apprentice's Hood", kind="armor", slot="head", set="aprendiz", out="item/apprentice_hood.png",
            focus=(22, 12), compare=["leather_helmet", "iron_helmet"], desc="Bom para dormir na aula.",
            desc_en="Good for sleeping through class.")
QUILL = cols("8f9094", "bdbab2", "e2dccd", "f4efe2")


def edge(side):
    """A beira do rosto em linha crua."""
    def post(c, rgb):
        if c["face"] in ("east", "west"):
            rgb[(c["Z"] < side) & (c["py"] % 3 < 2)] = LINEN[2]
        return rgb
    return post


def worn():
    m = A.suit("apprentice_hood", "head")
    m.put("head", "shell", (-4, 4), (24.5, 32), (-0.5, 4), cloth(PLUM, 3, 3, 0.16), inflate=0.6)
    m.put("head", "top", (-4, 4), (30.5, 32), (-4, -0.5), cloth(PLUM, 3, 5, 0.1), inflate=0.64)
    m.put("head", "peak", (-2.5, 2.5), (31, 32.5), (-4.5, -4), cloth(PLUM, 4, 6, 0), inflate=0.3)
    for s in "rl":
        for n, (y0, y1, z0) in enumerate(((28, 31, -4), (25.5, 28, -3.5), (24, 25.5, -2.5))):   # o lado recua para o queixo
            m.put("head", f"side{n}_{s}", C.mirror(s, (4, 4.5)), (y0, y1), (z0, -0.5), cloth(PLUM, 3, 7 + n, 0.1, edge(z0 + 0.5)), inflate=(0.17, 0.05, 0.01)[n])
    # a ponta, dobrada duas vezes
    m.put("head", "fall_a", (-2.5, 2.5), (29, 32), (4.5, 6.5), cloth(PLUM, 3, 11, 0.1), pivot=(0, 32, 4.5), rot=(-14, 0, 0), inflate=0.06)
    m.put("head", "fall_b", (-1.5, 1.5), (26, 29.5), (5.5, 7), cloth(PLUM, 2, 13, 0.1), pivot=(0, 29.5, 6), rot=(-4, 0, 7), inflate=0.03)
    m.put("head", "fall_c", (-0.5, 1), (23.5, 26.5), (5.5, 6.5), cloth(PLUM, 3, 17, 0), pivot=(0, 26.5, 6), rot=(6, 0, 16))
    # a pena
    quill = dict(pivot=(5, 28.5, -1), rot=(-38, 0, -5))
    m.put("head", "quill", (4.75, 5.25), (26.5, 29), (-1.25, -0.75), cloth(INK, 1, 3, 0), inflate=-0.05, **quill)
    m.put("head", "vane", (4.75, 5.25), (29, 33.5), (-1.5, 0), cloth(QUILL, 2, 5, 0), inflate=-0.05, **quill)
    m.put("head", "vane_tip", (4.75, 5.25), (33.5, 34.5), (-1, 0), cloth(QUILL, 3, 7, 0), inflate=-0.05, **quill)
    return m


GRID = ["....ddddd...............",
        "..ddcccccddd.......QQ...",
        ".dccbbcccccccdd...QQq...",
        ".dcb.bbccbcccccddQQqr...",
        ".dcb..bcccbcccccdQQqr...",
        ".ccb.dccccccccccQQqrc...",
        ".cba.dcccLLlLlLlQQqcb...",
        ".cb.ddccLxxxxxxxQqrLcb..",
        ".ba.dcccLxxxxxxxQrxLcb..",
        "....dcbclxxxxxxxqxxlcb..",
        "....dcbcLxxxxxxxkxxLcb..",
        "....dcccLxxxxxxkxxxLcb..",
        "....dcccclxxxxxxxxxlcb..",
        "....ddcbcLxxxxxxxxLccb..",
        ".....dcbccLxxxxxxLcccb..",
        ".....dcccccLlLlLlcccba..",
        "....ddcbcccbcccbccccba..",
        "...ddccbccccbccbccbcbba.",
        "..ddcccccbccbcccccbccbaa",
        "..dccbcccbcccccbcccccbba",
        "..LlLlLlLlLlLlLlLlLlLlLm",
        "...bbbaabbbbbaabbbbaaa.."]
INKS = {"d": (PLUM[4], "cloth"), "c": (PLUM[3], "cloth"), "b": (PLUM[2], "cloth"), "a": (PLUM[1], "cloth"), "x": (PLUM[0], "cloth"),
        "L": (LINEN[3], "cloth"), "l": (LINEN[1], "cloth"), "m": (LINEN[0], "cloth"), "Q": (QUILL[3], "quill"), "q": (QUILL[2], "quill"), "r": (QUILL[1], "quill"), "k": (INK[1], "cloth")}


def build():
    return C.icon("apprentice_hood", META, GRID, INKS, at=(4, 5), dark={"cloth": PLUM[0] * 0.7, "quill": PLUM[0]})
