"""Botas de Batedor (pés; ficha item_couro_batedor.md): cano mole dobrado, cada um numa altura, e uma espora só. A outra ficou pelo caminho."""
from forge.pixel import armor as A
from forge.pixel.items import _oficio as O
from forge.pixel.items import _veste as C
from forge.pixel.items._veste import FLAP, SADDLE, TAN, hide

META = dict(name="Botas de Batedor", name_en="Scout's Boots", kind="armor", slot="feet", set="batedor", out="item/scout_boots.png",
            focus=(8, 22), compare=["leather_boots", "iron_boots"], desc="Uma espora só.",
            desc_en="Just the one spur.")


def worn():
    m = A.suit("scout_boots", "feet")
    for s, top, fold, seed in (("r", 6, 1.5, 3), ("l", 5, 1, 11)):
        x = lambda a, b: C.mirror(s, (a, b))
        C.boot(m, s, (0, top), hide(SADDLE, 2, seed), 0.42)
        C.boot(m, s, (top - fold, top), hide(SADDLE, 4, seed + 2, stitch=("down",)), 0.58, "cuff")
        C.boot(m, s, (0, 0.5), hide(FLAP, 1, seed), 0.5, "sole")
        m.put(s + "boot", f"toe_{s}", x(0.5, 3.5), (0, 1.5), (-3, -2), hide(SADDLE, 3, seed + 5), inflate=0.04)
        m.put(s + "boot", f"toe_sole_{s}", x(0.5, 3.5), (-0.5, 0), (-3, -2), hide(FLAP, 1, seed), inflate=0.06)
        C.boot(m, s, (2, 2.5), hide(FLAP, 3, seed + 7), 0.52, "strap")
    # a espora, na direita
    m.put("rboot", "spur_r", (1.5, 2.5), (2, 2.5), (2.5, 3.5), C.iron(4))
    m.put("rboot", "rowel", (1.75, 2.25), (1.5, 3), (3.25, 4.75), C.iron(5), pivot=(2, 2.25, 4), rot=(22, 0, 0))
    m.put("rboot", "buckle", (4.25, 4.75), (1.75, 2.75), (-0.5, 0.5), C.iron(4), inflate=0.1)
    return m


CUFF = ["SSSSSSSS", "SsssssdD", "TsTsTsTD", "DDDDDDDD"]
STRAP = ["ffgfffggg", "xxIixxxxx"]
SPUR = [".I", "Ii", "Ij", ".j"]
INKS = {"S": (SADDLE[5], "hide"), "s": (SADDLE[4], "hide"), "d": (SADDLE[3], "hide"), "D": (SADDLE[2], "hide"), "T": (TAN[2], "hide"),
        "f": (FLAP[4], "flap"), "g": (FLAP[3], "flap"), "x": (FLAP[1], "flap"), "I": (O.IRON[5], "iron"), "i": (O.IRON[4], "iron"),
        "j": (O.IRON[3], "iron")}


def build():
    ic, (x, y) = C.boots(SADDLE, 3, seed=4)
    C.stamp(ic, CUFF, INKS, (13, 6))
    C.stamp(ic, CUFF, INKS, (x - 1, y - 1))
    C.stamp(ic, STRAP, INKS, (x, 21))
    C.stamp(ic, SPUR, INKS, (x - 2, 20))
    return C.finish("scout_boots", META, ic)
