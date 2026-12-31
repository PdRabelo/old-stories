"""Remo aparado (família greatsword; ficha art/forge/fichas/item_armas_vau.md). Um remo de balsa que se partiu: haste
longa e fina que só abre em pá no terço final, quebrada na diagonal. A quebra e os dois lados da pá foram tostados. A
gola de corda no meio é de onde o remo roçava no barco. O punho fica no mesmo lugar do espadão de ferro."""
import numpy as np

from forge.core import Model
from forge.pixel.items import _oficio as O
from forge.pixel.items import _vau as V

META = dict(name="Remo Aparado", name_en="Trimmed Oar", kind="held3d", out="item/ford_greatsword.png",
            focus=(23, 7), compare=["wooden_sword", "iron_greatsword"],
            desc="Partiu-se na cheia. O balseiro disse que ainda dava para bater em alguma coisa.")

# pá de remo: comprida e estreita, abre devagar, e a quebra é uma lasca comprida do lado do gume
ROWS = [(5.0, 7.5, -1.0, 1.0), (7.5, 9.5, -1.5, 1.5), (9.5, 11.0, -2.0, 2.5), (11.0, 13.0, -3.0, 3.0),
        (13.0, 19.5, -3.5, 3.5), (19.5, 20.5, -3.0, 3.5), (20.5, 21.0, -1.5, 3.5), (21.0, 22.5, -1.0, 3.5),
        (22.5, 23.0, 0.5, 3.5), (23.0, 24.5, 1.0, 3.5), (24.5, 25.5, 1.5, 3.0), (25.5, 27.0, 2.0, 3.0)]


def _char(X, Y, Z):
    tip = (Y - 18.5 - 1.0 * X) * 2                       # acompanha a quebra
    side = (X - 3.1 + (Y - 12.0) * 0.12) * 2             # e desce só pelo gume
    return np.maximum(tip, side)


def model3d():
    m = Model("ford_greatsword", texture=128, k=2, color="free")
    m.bone("root")
    V.boards(m, "blade", ROWS, 0.5, V.wood(seed=11, char=_char))
    V.pole(m, "shaft", [(-13.0, 1.5, 0.75, 0.0), (1.5, 5.5, 0.75, 0.0)], V.wood(seed=12))
    O.sym(m, "rib_a", 0.75, (5.5, 13.0), 0.75, V.wood(seed=13, base=4))         # a haste entra na pá e morre
    O.sym(m, "rib_b", 0.5, (13.0, 16.5), 0.75, V.wood(seed=13, base=4), inflate=-0.01)
    O.octo(m, "collar", 1.25, (2.0, 4.5), V.rope())
    O.octo(m, "wrap_t", 1.0, (-5.0, -1.0), V.rope(), inflate=0.02)
    O.octo(m, "wrap_b", 1.0, (-11.5, -8.5), V.rope(), inflate=0.02)
    O.box(m, "tail", (-2.0, -1.5), (0.0, 3.0), (0.5, 1.0), V.rope(), pivot=(-1.5, 3.0, 0.75), rot=(0, 0, -22.5))
    O.sym(m, "crutch", 2.0, (-14.5, -13.0), 0.75, V.wood(seed=14, axis="x"), inflate=0.01)
    return dict(model=m, hold="blade", grip=(0, -3.0, 0), display=O.display_scaled(third=0.95, first=0.75))


def build():
    ic = O.Icon((13, 18))

    def half(a):
        return 2 if a < 11 else 3 if a < 13 else 5

    def lo(a):
        return -half(a) + max(0, a - 28)

    def hi(a):
        return half(a) - max(0, a - 21) * 1.1 - (2 if a in (23, 24) else 0)

    def char(a, b):
        return max((a - 22 + b * 1.0) * 0.9, -b - 5 + (a - 14) * 0.2)
    V.strip(ic, -17, 16, -1, 1, seed=12)
    V.strip(ic, 8, 31, lo, hi, seed=11, char=char)
    for x, y, a, b in ic.each():                          # a haste dentro da pá
        if 8 <= a <= 18 and b in (0, 1):
            ic.put(x, y, V.WOOD[5 if b == 0 else 1], "wood")
    V.rope_icon(ic, 3, 6, 2, skew=-1)
    for x, y, a, b in ic.each():                          # o fio raspado na lasca
        if b == lo(a) and 16 <= a <= 27 and a not in (20, 21):
            ic.put(x, y, V.CUT[1], "char")
    V.rope_icon(ic, -6, -1, 2)
    V.rope_icon(ic, -14, -11, 2)
    V.strip(ic, -18, -17, -4, 4, seed=14)
    return V.draw("ford_greatsword", META, ic)
