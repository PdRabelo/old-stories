"""Elmo de Panela (cabeça; ficha item_ferragens_barqueiro.md): uma panela velha de cabeça para baixo, torta, com o cabo para trás, um amassado e
um pano por dentro para não machucar."""
import numpy as np

from forge.pixel import armor as A
from forge.pixel.items import _oficio as O
from forge.pixel.items import _veste as C
from forge.pixel.items._veste import LINEN, cloth, cols, hide

META = dict(name="Elmo de Panela", name_en="Pot Helm", kind="armor", slot="head", set="barqueiro", out="item/pot_helm.png",
            focus=(11, 12), compare=["leather_helmet", "iron_helmet"], desc="O feijão ficou sem casa.",
            desc_en="The beans are homeless now.")
POT = cols("15161a", "23252b", "343740", "484c57", "636873", "868b94")
SOOT = cols("0d0c0d", "191616", "29211f", "3b2d28")


def pot(base=3, seed=0, soot=False):
    """Ferro fundido: liso, com a fuligem subindo do fundo (que agora é o topo) em línguas desiguais."""
    def fn(c):
        rgb = O.iron_rgb(c, (c["h"], c["w"]), base, ramp=POT)
        jj, ii = C.grid(c)
        from forge.pixel.items import _vau as V
        if c["face"] == "up":
            r = np.maximum(np.abs(c["X"]), np.abs(c["Z"]))
            rgb = C.pick(SOOT, np.where(r > 3.4, 3, np.where(V._hash(ii // 3, jj // 3, seed) > 0.6, 2, 1)))
        elif soot and c["face"] != "down":
            deep = 1 + np.floor(V._hash(ii // 2, C.SIDE[c["face"]], seed) * 3)
            rgb = np.where((jj < deep)[..., None], SOOT[3], rgb)
        return rgb
    return C.face(fn)


def worn():
    m = A.suit("pot_helm", "head")
    tilt = dict(pivot=(0, 30, 0), rot=(6, 0, 4))
    m.put("head", "pot", (-4, 4), (29.5, 32.5), (-4, 4), pot(3, 3, True), inflate=0.64, **tilt)
    m.put("head", "rim", (-4.5, 4.5), (29, 29.5), (-4.5, 4.5), pot(5, 5), inflate=0.3, **tilt)
    m.put("head", "rag", (-4, 4), (28.5, 29.5), (-4, 4), cloth(LINEN, 2, 7, 0.3), inflate=0.56, **tilt)
    # o cabo, para trás e para baixo, com o furo de pendurar
    m.put("head", "handle", (-0.5, 1), (30, 31), (4.5, 8.5), pot(4, 7), pivot=(0, 30.5, 4.5), rot=(-24, 14, 5), inflate=0.02)
    m.put("head", "eye", (-0.75, 1.25), (30.25, 30.75), (8, 10), pot(4, 8), pivot=(0, 30.5, 4.5), rot=(-24, 14, 5))
    # o remendo rebitado do lado do amassado e a tira do queixo, só de um lado
    m.put("head", "patch", (-5, -4.5), (29.5, 32), (-2.5, 0), C.iron(3, O.IRON), inflate=0.06, pivot=(-4.75, 30, 0), rot=(0, 0, 5))
    m.put("head", "strap", (4.25, 4.75), (24.5, 28.5), (-1, 0), hide(C.FLAP, 3, 11), pivot=(4.5, 28.5, 0), rot=(0, 0, 4))
    return m


GRID = ["......ssttttss..........",
        "...sstttstttttss........",
        "..sttttttttsttttss......",
        "..ssssttttttttssss......",
        ".dssbsssssssssbscbb.....",
        ".ddbcbsbbsbcsbbbbba.....",
        ".deccbbcbbbbcbbbbba.....",
        ".decccbbbbbbbbjjjjj.....",
        ".decccbbbbbbbbjkjkja....",
        ".decccbbaabbbbjjjjjab...",
        ".ddccbbaaabbbbjkjkjabb..",
        ".ddccbbbaacbbbjjjjjaabb.",
        ".dccccbbbbcbbbbbbaa.abb.",
        "eeeeeedddddddddddcb..abb",
        "dddddddcccccccccbbb..abb",
        ".LLmLLLlmlLLllmlln..b.b.",
        ".mlllmlllmlllmllln..bb..",
        "..nn.nnnn..nnnn.nn......",
        "..fg....................",
        "..fg....................",
        "..gf....................",
        "...g...................."]
INKS = {"s": (SOOT[2], "pot"), "t": (SOOT[3], "pot"), "a": (POT[1], "pot"), "b": (POT[2], "pot"), "c": (POT[3], "pot"), "d": (POT[4], "pot"),
        "e": (POT[5], "pot"), "j": (O.IRON[4], "iron"), "k": (O.IRON[1], "iron"), "L": (LINEN[3], "cloth"), "l": (LINEN[2], "cloth"),
        "m": (LINEN[1], "cloth"), "n": (LINEN[0], "cloth"), "f": (C.FLAP[4], "flap"), "g": (C.FLAP[3], "flap")}


def build():
    return C.icon("pot_helm", META, GRID, INKS, at=(4, 5), dark={"pot": SOOT[0], "cloth": LINEN[0] * 0.5})
