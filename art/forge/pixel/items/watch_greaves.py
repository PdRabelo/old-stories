"""Coxotes de Vigia (pernas; ficha item_placas_vigia.md): chapa só na frente da coxa e no joelho, presa com correia sobre o acolchoado. O joelho
direito é de latão, do mesmo dono do ombro."""
from forge.pixel import armor as A
from forge.pixel.items import _veste as C
from forge.pixel.items._veste import FLAP, hide, quilt
from forge.pixel.items.watch_cuirass import BRASS, BRICK, PLATE, plate, rivets

META = dict(name="Coxotes de Vigia", name_en="Watchman's Cuisses", kind="armor", slot="legs", set="vigia", out="item/watch_greaves.png",
            focus=(9, 17), compare=["leather_leggings", "iron_leggings"], desc="Rangem na escada da torre.",
            desc_en="They creak on the tower stairs.")


def worn():
    m = A.suit("watch_greaves", "legs")
    for s, seed, knee, top in (("r", 3, BRASS, 11.5), ("l", 9, PLATE, 11)):
        x = lambda a, b: C.mirror(s, (a, b))
        C.leg(m, s, (3, 12), quilt(BRICK, 2, 4, seed), 0.3)
        m.put(s + "leg", f"cuisse_{s}", x(0.5, 4), (7.5, top), (-2.5, -2), plate(PLATE, 3, seed + 1, post=rivets(PLATE, 8)), inflate=0.1)
        m.put(s + "leg", f"cuisse_side_{s}", x(4, 4.5), (8, top - 0.5), (-2, 0.5), plate(PLATE, 2, seed + 2), inflate=0.06)
        m.put(s + "leg", f"knee_{s}", x(0.5, 3.5), (5.5, 7.5), (-3, -2), plate(knee, 4, seed + 3), inflate=0.06)
        m.put(s + "leg", f"wing_{s}", x(4, 4.5), (5.5, 7.5), (-2, -0.5), plate(knee, 3, seed + 4), inflate=0.14)
        C.leg(m, s, (9, 9.5), hide(FLAP, 3, seed + 5), 0.36, "strap")
        C.leg(m, s, (6, 6.5), hide(FLAP, 3, seed + 6), 0.36, "strap_low")
    return m


PL = ["kkkkkkj", "kjjjjji", "kjjjjji", "jjjjjii", "jjjjjii", "kmjjjmh", "hhhhhhh"]
KN = [".kkkkk.", "kjjjjji", "kjljjji", "jjjjjii", ".hhhhh."]
STRAP = ["ffffggggg"]
IRON = {"m": (PLATE[6], "iron"), "l": (PLATE[6], "iron"), "k": (PLATE[5], "iron"), "j": (PLATE[4], "iron"), "i": (PLATE[3], "iron"), "h": (PLATE[1], "iron"),
        "f": (FLAP[3], "hide"), "g": (FLAP[2], "hide")}
GOLD = {**IRON, "l": (BRASS[5], "brass"), "k": (BRASS[5], "brass"), "j": (BRASS[4], "brass"), "i": (BRASS[3], "brass"), "h": (BRASS[1], "brass")}


def build():
    ic = C.trousers(BRICK, BRICK, base=2, seed=17)
    for x, knee in ((7, GOLD), (18, IRON)):
        C.stamp(ic, STRAP, IRON, (x - (x > 10), 9))
        C.stamp(ic, PL, IRON, (x, 7))
        C.stamp(ic, STRAP, IRON, (x - 1 + (x > 10), 18))
        C.stamp(ic, KN, knee, (x - 1 + 2 * (x > 10), 15))
    return C.finish("watch_greaves", META, ic, dark={"cloth": BRICK[0], "iron": PLATE[0], "brass": BRASS[0]})
