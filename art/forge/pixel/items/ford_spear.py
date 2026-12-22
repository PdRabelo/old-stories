"""Fisga de vara (família spear; ficha art/forge/fichas/item_armas_vau.md). A vara com que se fisga peixe no raso:
torta, com nós, ponta comprida tostada e duas farpas amarradas, uma mais alta e mais longa que a outra. Uma boia de
rede ficou pendurada na amarração. Punho e comprimento os da lança de ferro."""
import numpy as np

from forge.core import Model
from forge.pixel.items import _oficio as O
from forge.pixel.items import _vau as V

META = dict(name="Fisga de vara", name_en="Fishing Gig", kind="held3d", out="item/ford_spear.png",
            focus=(24, 7), compare=["trident", "iron_spear"],
            desc="Serve para lúcio. Dizem que serve para o que vier.")


def _above(y):
    return lambda X, Y, Z: (Y - y) * 2


def _float(X, Y, Z, c):
    v = np.full(X.shape, 2) + {"east": 1, "up": 1, "west": -1, "down": -1}.get(c["face"], 0)
    v = np.where((Y > 8.5) & (Y < 9.0), 0, v)                                  # o vinco onde a linha passava
    worn = (np.floor(X * 2) + np.floor(Y * 2)) % 7 == 0
    return V.FLOAT[np.clip(v + worn, 0, 4).astype(int)]


def model3d():
    m = Model("ford_spear", texture=128, k=2, color="free")
    m.bone("root")
    V.pole(m, "pole", [(-17.0, -9.0, 0.5, 0.5), (-9.0, 4.5, 0.75, 0.0), (4.5, 13.0, 0.75, 0.5),
                       (13.0, 18.0, 0.75, 0.0)], V.wood(seed=51))
    for n, (y, cx) in enumerate(((-9.5, 0.0), (4.0, 0.0), (11.0, 0.5))):       # os nós da vara
        O.octo(m, f"node{n}", 1.0, (y, y + 1.0), V.wood(seed=52 + n, base=2), cx=cx, inflate=-0.02)
    tip = V.wood(seed=55, char=_above(20.5))
    O.octo(m, "tip_a", 1.0, (18.0, 23.0), tip, inflate=-0.01)
    O.octo(m, "tip_b", 0.75, (23.0, 26.5), tip, inflate=-0.02)
    O.sym(m, "tip_c", 0.5, (26.5, 29.0), 0.5, tip)
    O.sym(m, "tip_d", 0.25, (29.0, 30.0), 0.25, V.scraped(58))
    # farpas desencontradas, abertas para a frente
    pr, pl = V.wood(seed=56, char=_above(20.0)), V.wood(seed=57, char=_above(17.0))
    O.box(m, "prong_r", (0.5, 1.5), (15.0, 24.0), (-0.5, 0.5), pr, pivot=(1.0, 15.0, 0), rot=(0, 0, -22.5))
    O.box(m, "prong_r_t", (0.5, 1.0), (24.0, 25.5), (-0.25, 0.25), pr, pivot=(1.0, 15.0, 0), rot=(0, 0, -22.5))
    O.box(m, "prong_l", (-1.5, -0.5), (13.5, 19.5), (-0.5, 0.5), pl, pivot=(-1.0, 13.5, 0), rot=(0, 0, 22.5))
    O.box(m, "prong_l_t", (-1.0, -0.5), (19.5, 21.0), (-0.25, 0.25), pl, pivot=(-1.0, 13.5, 0), rot=(0, 0, 22.5))
    O.octo(m, "lash", 1.5, (13.5, 16.5), V.rope(), inflate=0.02)
    # a boia pendurada
    O.box(m, "line", (-2.0, -1.5), (10.0, 14.0), (0.0, 0.5), V.rope())
    O.box(m, "float_a", (-3.0, -1.0), (7.5, 10.0), (-0.75, 1.25), V.local(_float))
    O.box(m, "float_b", (-2.5, -1.5), (7.0, 10.5), (-0.25, 0.75), V.local(_float))
    O.octo(m, "wrap", 1.0, (-3.0, 3.0), V.rope(), inflate=0.03)
    return dict(model=m, hold="blade", grip=(0, 0.0, 0), display=O.display_scaled(third=1.0, first=0.7))


def build():
    ic = O.Icon((15, 16))
    V.strip(ic, -26, 12, -1, 1, seed=51)
    for a0 in (-15, 6):
        V.strip(ic, a0, a0 + 1, -2, 2, seed=52, base=2)
    # farpas
    V.strip(ic, 10, 23, lambda a: -3 - (a - 10) * 0.42, lambda a: -2 - (a - 10) * 0.42 + (a < 20), seed=56,
            char=lambda a, b: a - 16)
    V.strip(ic, 8, 17, lambda a: 2 + (a - 8) * 0.42 - (a < 15), lambda a: 3 + (a - 8) * 0.42, seed=57,
            char=lambda a, b: a - 12)

    def half(a):
        return 2 if a < 18 else 1 if a < 25 else 0
    V.strip(ic, 11, 27, lambda a: -half(a), half, seed=55, char=lambda a, b: a - 15 + (b % 2))
    V.rope_icon(ic, 7, 10, 2)
    for x, y, a, b in ic.each():                               # a boia
        if (a - 2) ** 2 + (b - 6) ** 2 <= 8:
            lit = (a - 2) - (b - 6)
            ic.put(x, y, V.FLOAT[0 if a == 2 and b != 4 else 4 if lit >= 2 else 3 if lit >= 0 else 2], "float")
    for a, b in ((6, 4), (5, 5)):
        ic.put_ab(a, b, V.ROPE[3], "rope")
    V.rope_icon(ic, -9, -2, 2)
    return V.draw("ford_spear", META, ic)
