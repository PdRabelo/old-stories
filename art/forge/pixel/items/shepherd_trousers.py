"""Calça de Pastor (pernas; ficha item_pelego_pastor.md): lã marrom grossa, arregaçada numa perna só, um remendo de outra cor atrás."""
from forge.pixel import armor as A
from forge.pixel.items import _veste as C
from forge.pixel.items._veste import LINEN, cloth, cols

META = dict(name="Calça de Pastor", name_en="Shepherd's Trousers", kind="armor", slot="legs", set="pastor", out="item/shepherd_trousers.png",
            focus=(21, 15), compare=["leather_leggings", "iron_leggings"], desc="Uma perna ainda está molhada do brejo.",
            desc_en="One leg is still wet from the marsh.")
FRIEZE = cols("231a14", "3a2c21", "534031", "6c5542", "876c55")
MOSS = cols("262b1f", "3c4430", "566045", "707b59", "8c9671")


def worn():
    m = A.suit("shepherd_trousers", "legs")
    C.leg(m, "r", (2, 12), cloth(FRIEZE, 3, 5, 0.2))
    C.leg(m, "l", (5, 12), cloth(FRIEZE, 3, 9, 0.2))
    C.leg(m, "l", (4.5, 6), cloth(FRIEZE, 4, 13, 0), 0.46, "roll")
    C.leg(m, "l", (1.5, 5), cloth(LINEN, 2, 3), 0.26, "sock")
    m.put("lleg", "patch", (-3, -0.5), (7.5, 10), (-2.25, -1.75), cloth(MOSS, 3, 17, 0, C.square(LINEN, rim=LINEN[3])), pivot=(-2, 9, -2), rot=(0, 0, 5),
          inflate=0.18)
    m.put("rleg", "seat", (0.5, 3), (8.5, 11), (1.75, 2.25), cloth(LINEN, 2, 19, 0, C.square(FRIEZE)), pivot=(2, 10, 2), rot=(0, 0, 8), inflate=0.18)
    return m


PATCH = ["LgLgLg", "gGGGgL", "LGggGg", "gGGggL", "LggGgg", "gLgLgL"]
ROLL = ["FFFFFFFF", "FfffffFe", "eeeeeeee"]
INKS = {"L": (LINEN[3], "cloth"), "G": (MOSS[4], "cloth"), "g": (MOSS[3], "cloth"), "F": (FRIEZE[4], "cloth"), "f": (FRIEZE[3], "cloth"),
        "e": (FRIEZE[1], "cloth")}


def build():
    ic = C.trousers(FRIEZE, FRIEZE, seed=9, short=7)
    C.stamp(ic, ROLL, INKS, (18, 19))
    C.stamp(ic, PATCH, INKS, (18, 11))
    return C.finish("shepherd_trousers", META, ic, dark={"cloth": FRIEZE[0]})
