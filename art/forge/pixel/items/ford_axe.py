"""Forquilha de cunha (família axe; ficha art/forge/fichas/item_armas_vau.md). Um galho em Y com uma cunha de rachar
lenha, de cerne escuro, enfiada na forca e amarrada com corda em X. A cunha abre para o gume tostado (+X) e sai curta
do outro lado; um braço da forca é mais comprido que o outro. O cabo é o galho, com o cotovelo que ele já tinha."""
import numpy as np

from forge.core import Model
from forge.elements import EDGE_DOWN
from forge.pixel.items import _oficio as O
from forge.pixel.items import _vau as V

META = dict(name="Forquilha de Cunha", name_en="Wedged Branch", kind="held3d", out="item/ford_axe.png",
            focus=(13, 8), compare=["wooden_axe", "iron_war_axe"],
            desc="A cunha de rachar lenha, presa onde o galho já tinha duas mãos.")

# a cunha em colunas (x0, x1, y0, y1, meia espessura): grossa na nuca, larga e fina no gume
WEDGE = [(-3.5, -2.5, 14.0, 16.5, 1.0), (-2.5, 1.5, 13.5, 17.0, 1.5), (1.5, 3.5, 13.0, 17.5, 1.25),
         (3.5, 4.5, 12.0, 18.0, 1.0), (4.5, 5.5, 11.0, 18.5, 0.75), (5.5, 6.5, 9.5, 19.0, 0.75),
         (6.5, 7.5, 8.5, 18.5, 0.5), (7.5, 8.0, 9.5, 17.5, 0.5)]
# o fio raspado, em arco: cada trecho encosta na frente da cunha
FIO = [(6.5, 7.0, 18.5, 19.0), (7.5, 8.0, 17.5, 18.5), (8.0, 8.5, 10.5, 17.0), (7.5, 8.0, 8.5, 9.5), (6.5, 7.0, 8.0, 8.5)]


def _wedge_char(X, Y, Z):
    return (X - 4.6) * 2


def _lash(X, Y, Z, c, out):
    """A corda em X por cima da cunha, no meio dela."""
    if c["face"] in ("north", "south"):
        u, v = X + 0.25, Y - 15.25
        k = np.floor((u + 9) * 2).astype(int) % 3
        for s in (1, -1):
            on = (np.abs(v - s * u) < 0.8) & (np.abs(u) < 2.0)
            out[on] = V.ROPE[np.choose(k, [1, 2, 3])][on]
    return out


def model3d():
    m = Model("ford_axe", texture=128, k=2, color="free")
    m.bone("root")
    for n, (x0, x1, y0, y1, hz) in enumerate(WEDGE):
        O.box(m, f"wedge{n}", (x0, x1), (y0, y1), (-hz, hz),
              V.wood(V.HEART, seed=21, char=_wedge_char, axis="x", post=_lash))
    for n, (x0, x1, y0, y1) in enumerate(FIO):
        O.box(m, f"fio{n}", (x0, x1), (y0, y1), (-0.25, 0.25), V.scraped(26))
    bark = V.wood(seed=22)
    # o galho: cotovelo no meio, engrossa até a forca
    V.pole(m, "haft", [(-11.0, -2.0, 0.75, 0.0), (-2.0, 5.0, 0.75, 0.5), (5.0, 10.0, 1.0, 0.0)], bark)
    O.octo(m, "crotch", 1.25, (10.0, 12.5), bark, inflate=0.01)
    # os braços da forca, abertos 22,5 graus, mais grossos que a cunha
    O.box(m, "arm_l", (-1.5, 0.0), (11.0, 22.0), (-1.0, 1.0), V.capped(V.wood(seed=23), "up"),
          pivot=(-0.5, 11.0, 0), rot=(0, 0, 22.5))
    O.box(m, "arm_r", (0.0, 1.5), (11.0, 19.5), (-1.0, 1.0), V.capped(V.wood(seed=24), "up"),
          pivot=(0.5, 11.0, 0), rot=(0, 0, -22.5))
    O.octo(m, "lash_b", 1.5, (9.5, 11.0), V.rope(), inflate=0.02)
    O.box(m, "tail", (-2.0, -1.5), (6.5, 10.0), (0.5, 1.0), V.rope(), pivot=(-1.5, 10.0, 0.75), rot=(0, 0, -22.5))
    O.box(m, "twig", (1.0, 2.5), (1.5, 2.5), (-0.5, 0.5), V.capped(V.wood(seed=25, axis="x"), "east"),
          pivot=(1.0, 2.0, 0), rot=(0, 0, 22.5))
    O.octo(m, "grip", 1.0, (-9.5, -4.0), V.rope(), inflate=0.02)
    return dict(model=m, hold="blade", grip=(0, -6.0, 0), display=EDGE_DOWN)


def build():
    ic = O.Icon((13, 19))
    V.strip(ic, -15, 13, -1, 1, seed=22)
    # braços da forca
    V.strip(ic, 12, 26, lambda a: 1 + (a - 12) * 0.42, lambda a: 4 + (a - 12) * 0.42, seed=23)
    V.strip(ic, 12, 24, lambda a: -4 - (a - 12) * 0.42, lambda a: -1 - (a - 12) * 0.42, seed=24)
    # cunha: colunas em b, abrindo para o gume
    for x, y, a, b in ic.each():
        t = -b
        if not -6 <= t <= 12:
            continue
        top = 3 if t < 3 else 4 if t < 6 else 5 if t < 8 else 6 if t < 11 else 4       # para a ponta
        low = 3 if t < 3 else 4 if t < 5 else 6 if t < 7 else 9 if t < 9 else 11 if t < 11 else 9   # a barba
        if not -low <= a - 17 <= top:
            continue
        d = t - 6 + (1 if a % 5 == 0 else 0)
        if d > 0:
            rgb, p = V.CHAR[4 if d == 1 else 3 if d == 2 else (2 if t == 12 or a > 20 else 1)], "char"
        else:
            rgb, p = V.HEART[3 + (1 if a - 17 >= top - 1 else -1 if a - 17 <= -low + 1 else 0)], "heart"
        if t == 12 and a not in (12, 13):
            rgb, p = V.CUT[1], "char"                                   # o fio raspado
        ic.put(x, y, rgb, p)
    for x, y, a, b in ic.each():                              # corda em X
        u = a - 17
        if abs(b) <= 4 and abs(u) <= 4 and (abs(u - b) <= 1 or abs(u + b) <= 1):
            ic.put(x, y, V.ROPE[3 if (a + b) % 4 else 2], "rope")
    V.rope_icon(ic, 9, 11, 2)
    V.rope_icon(ic, -13, -5, 2)
    V.strip(ic, 1, 3, 2, 3, seed=25)
    return V.draw("ford_axe", META, ic)
