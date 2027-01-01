"""Botas de Vigia (pés; ficha item_placas_vigia.md): couro de ronda com canela e biqueira de aço fosco, e uma tira de pano no cano."""
from forge.pixel import armor as A
from forge.pixel.items import _veste as C
from forge.pixel.items._veste import FLAP, cloth, hide
from forge.pixel.items.watch_cuirass import BRICK, PLATE, plate, rivets

META = dict(name="Botas de Vigia", name_en="Watchman's Boots", kind="armor", slot="feet", set="vigia", out="item/watch_boots.png",
            focus=(12, 22), compare=["leather_boots", "iron_boots"], desc="Conhecem cada degrau.",
            desc_en="They know every step.")


def worn():
    m = A.suit("watch_boots", "feet")
    for s, top, seed in (("r", 6, 3), ("l", 5.5, 9)):
        x = lambda a, b: C.mirror(s, (a, b))
        C.boot(m, s, (0, top), hide(FLAP, 3, seed), 0.42)
        C.boot(m, s, (top - 0.5, top), cloth(BRICK, 3, seed, 0), 0.5, "band")
        C.boot(m, s, (0, 0.5), hide(FLAP, 1, seed + 1), 0.48, "sole")
        m.put(s + "boot", f"shin_{s}", x(0.5, 3.5), (2, top + 0.5), (-3, -2.5), plate(PLATE, 3, seed + 2, post=rivets(PLATE, top - 0.25)), inflate=0.06)
        m.put(s + "boot", f"toe_{s}", x(0.5, 3.5), (0, 1.5), (-3.5, -2.5), plate(PLATE, 3, seed + 3), inflate=0.08)
        m.put(s + "boot", f"instep_{s}", x(0.5, 3.5), (1.5, 2), (-3, -2.5), plate(PLATE, 4, seed + 4), inflate=0.14)
        C.boot(m, s, (3, 3.5), hide(FLAP, 4, seed + 5), 0.5, "strap")
    return m


SHIN = ["kkkj", "kmji", "jjji", "jjji", "jjji", "jjih", "jjih", "iihh"]
TOE = ["..kkj..", "kkjjji.", "kjjjjih", "jjjiihh"]
BAND = ["ssssssss", "rsrrsrrr"]
STRAP = ["FFFFF"]
INKS = {"m": (PLATE[6], "iron"), "k": (PLATE[5], "iron"), "j": (PLATE[4], "iron"), "i": (PLATE[3], "iron"), "h": (PLATE[2], "iron"),
        "s": (BRICK[4], "cloth"), "r": (BRICK[2], "cloth"), "F": (FLAP[5], "flap")}


def build():
    ic, _ = C.boots(FLAP, 3, shaft=12, seed=8, part="flap")
    for ox, oy in ((13, 2), (4, 9)):
        C.stamp(ic, BAND, INKS, (ox, oy + 5))
        C.stamp(ic, SHIN, INKS, (ox + 4, oy + 5))
        C.stamp(ic, STRAP, INKS, (ox, oy + 9))
        C.stamp(ic, TOE, INKS, (ox + 7, oy + 13))
    return C.finish("watch_boots", META, ic, dark={"iron": PLATE[0], "cloth": BRICK[0]})
