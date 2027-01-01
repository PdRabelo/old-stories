"""Chapéu de Estrada (cabeça; ficha item_manto_estrada.md): feltro mole de aba larga, a copa amassada para trás, uma passagem de barca enfiada na
fita e a aba caída de um lado."""
from forge.pixel import armor as A
from forge.pixel.items import _veste as C
from forge.pixel.items._veste import cloth, cols
from forge.pixel.items.apprentice_tunic import PAPER
from forge.pixel.items.road_coat import MUSTARD

META = dict(name="Chapéu de Estrada", name_en="Road Hat", kind="armor", slot="head", set="estrada", out="item/road_hat.png",
            focus=(20, 15), compare=["leather_helmet", "iron_helmet"], desc="A passagem ainda vale para a volta.",
            desc_en="The ticket is still good for the way back.")
FELT = cols("1e1a18", "322b27", "483f39", "5f544b", "776a5e", "8d7f71")


def worn():
    m = A.suit("road_hat", "head")
    tilt = dict(pivot=(0, 30, 0), rot=(4, 0, -3))
    m.put("head", "brim", (-6, 6), (29, 29.5), (-5.5, 6), cloth(FELT, 3, 3, 0.1), inflate=0.1, **tilt)
    m.put("head", "brim_f", (-4.5, 4.5), (29, 29.5), (-6.5, -5.5), cloth(FELT, 4, 5, 0), inflate=0.06, **tilt)
    m.put("head", "droop_l", (-7.5, -6), (28.5, 29), (-4, 5), cloth(FELT, 3, 7, 0), inflate=0.08, pivot=(-6, 29, 0), rot=(4, 0, 16))
    m.put("head", "droop_r", (6, 7), (29, 29.5), (-3.5, 4), cloth(FELT, 4, 9, 0), inflate=0.06, pivot=(6, 29, 0), rot=(4, 0, 6))
    m.put("head", "crown", (-4, 4), (29.5, 32), (-4, 4), cloth(FELT, 3, 11, 0.14), inflate=0.6, **tilt)
    m.put("head", "band", (-4, 4), (30, 31), (-4, 4), cloth(MUSTARD, 2, 13, 0.1), inflate=0.68, **tilt)
    m.put("head", "fold_a", (-3.5, 3.5), (32, 34), (-2.5, 4), cloth(FELT, 3, 15, 0.14), inflate=0.1, pivot=(0, 32, 1), rot=(-9, 0, 4))
    m.put("head", "fold_b", (-2, 2.5), (33.5, 35.5), (0, 4.5), cloth(FELT, 4, 17, 0.1), inflate=0.06, pivot=(0, 33.5, 2), rot=(-24, 0, 8))
    m.put("head", "tip", (-1, 1.5), (34.5, 36), (3, 5.5), cloth(FELT, 3, 19, 0), inflate=0.03, pivot=(0, 34.5, 4), rot=(-48, 0, 10))
    m.put("head", "ticket", (-3.5, -1.5), (30, 33), (-5.25, -4.75), cloth(PAPER, 2, 21, 0, C.square(PAPER, 4, PAPER[0])), pivot=(-2.5, 30.5, -5), rot=(6, 0, 12))
    return m


GRID = ["..eee...................",
        ".edddee.................",
        ".dcccddee...............",
        ".cb.bccddeee............",
        ".cb...bccddddee.........",
        ".b....bcdddddddee.......",
        "......cddcddddddde......",
        "......cddccddddddde.....",
        ".....cdddcddddddcdd.....",
        ".....cdddddddddPPcd.....",
        ".....YyYyyYyyYPpPPyz....",
        ".....yyyzyyyyzPPpPzz....",
        ".....zyzzyzzyyzPPpzz....",
        "..eedbbbbbbbbbbPbbbddd..",
        "eeddddddddddddddddddcccc",
        "ddccdddddcdddddcddddccbb",
        "cb.bccccccccccccccccbb..",
        "b....bbbbbbbbbbbbbb....."]
INKS = {**{k: (FELT[i + 1], "cloth") for i, k in enumerate("abcde")}, "Y": (MUSTARD[4], "scarf"), "y": (MUSTARD[3], "scarf"), "z": (MUSTARD[1], "scarf"),
        "P": (PAPER[3], "paper"), "p": (PAPER[0], "paper")}


def build():
    return C.icon("road_hat", META, GRID, INKS, at=(4, 7), dark={"cloth": FELT[0], "scarf": FELT[0], "paper": FELT[0]})
