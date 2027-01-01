"""Calça de Estrada (pernas; ficha item_manto_estrada.md): sarja grossa, joelho de couro, o canudo de mapas amarrado na coxa direita."""
from forge.pixel import armor as A
from forge.pixel.items import _veste as C
from forge.pixel.items._veste import FLAP, LINEN, TAN, cloth, cols, hide
from forge.pixel.items.apprentice_tunic import PAPER

META = dict(name="Calça de Estrada", name_en="Road Trousers", kind="armor", slot="legs", set="estrada", out="item/road_trousers.png",
            focus=(8, 13), compare=["leather_leggings", "iron_leggings"], desc="Mais remendo do que calça.",
            desc_en="More patch than trousers.")
TWILL = cols("231f1e", "39322f", "50473f", "685d52", "80746a")
TUBE = cols("3d2417", "613b24", "875738", "a8744d", "c49468")


def worn():
    m = A.suit("road_trousers", "legs")
    C.leg(m, "r", (3, 12), cloth(TWILL, 3, 3, 0.18))
    C.leg(m, "l", (3, 12), cloth(TWILL, 3, 9, 0.18))
    m.put("rleg", "knee_r", (0.5, 3.5), (5.5, 8), (-2.5, -2), hide(TAN, 2, 5, post=C.square(FLAP)), inflate=0.06)
    m.put("lleg", "knee_l", (-3.5, -0.5), (5, 8), (-2.5, -2), hide(FLAP, 4, 7, post=C.square(LINEN, 6, LINEN[2])), inflate=0.06, pivot=(-2, 6.5, -2), rot=(0, 0, 5))
    m.put("lleg", "patch", (-3.5, -1.5), (8.5, 10.5), (2, 2.5), cloth(LINEN, 2, 11, 0, C.square(TWILL)), inflate=0.02, pivot=(-2.5, 9.5, 2), rot=(0, 0, -8))
    # o canudo, inclinado na coxa, com a tampa e duas tiras
    lean = dict(pivot=(5, 9, 0), rot=(-9, 0, 0))
    m.put("rleg", "tube", (4.5, 5.5), (5.5, 10.5), (0, 1), hide(TUBE, 3, 13), inflate=0.08, **lean)
    m.put("rleg", "tube_cap", (4.5, 5.5), (10.5, 11.5), (0, 1), hide(FLAP, 4, 15), inflate=0.16, **lean)
    m.put("rleg", "tube_foot", (4.5, 5.5), (5, 5.5), (0, 1), hide(FLAP, 3, 17), inflate=0.14, **lean)
    for n, y in enumerate((7, 9.5)):
        C.leg(m, "r", (y, y + 0.5), hide(FLAP, 3, 19 + n), 0.38, f"tie{n}")
        m.put("rleg", f"loop{n}", (4.5, 5.5), (y, y + 0.5), (0, 1), hide(FLAP, 3, 23 + n), inflate=0.18, **lean)
    return m


TUBE_ICON = ["ffF.", "FfF.", "gffg", "TttT", "Tttu", "FffF", "gggg", "Tttu", "Tttu", "Tttu", "FffF", "gggg", "Tttu", "ffgg"]
KNEE_R = ["KkKkKk", "kKKKkk", "KKkkkK", "kKkkkk", "KkKkKk"]
KNEE_L = ["LfLfLf", "fFffgL", "LfffgF", "fffggL", "LfLfLf"]
INKS = {"F": (FLAP[5], "hide"), "f": (FLAP[4], "hide"), "g": (FLAP[2], "hide"), "T": (TUBE[4], "hide"), "t": (TUBE[3], "hide"), "u": (TUBE[2], "hide"),
        "K": (TAN[2], "hide"), "k": (TAN[1], "hide"), "L": (LINEN[3], "hide")}


def build():
    ic = C.trousers(TWILL, TWILL, seed=27)
    C.stamp(ic, KNEE_R, INKS, (8, 17))
    C.stamp(ic, KNEE_L, INKS, (19, 17))
    C.stamp(ic, TUBE_ICON, INKS, (4, 7))
    return C.finish("road_trousers", META, ic, dark={"cloth": TWILL[0], "hide": FLAP[0]})
