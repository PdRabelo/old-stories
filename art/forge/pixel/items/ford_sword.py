"""Pá de bater roupa (família sword; ficha art/forge/fichas/item_armas_vau.md). A tábua com que a vila bate a roupa
na pedra do rio: larga e de lados retos, três sulcos atravessados, ponta cortada de viés. Um dos lados foi afinado e
tostado; o outro continua tábua, com um canto lascado. Corda no cabo e uma ponta solta."""
from forge.core import Model
from forge.pixel.items import _oficio as O
from forge.pixel.items import _vau as V

META = dict(name="Pá de Bater Roupa", name_en="Washing Bat", kind="held3d", out="item/ford_sword.png",
            focus=(18, 10), compare=["wooden_sword", "short_sword"],
            desc="Bateu roupa na pedra do rio por vinte anos. Afiaram um lado e o fogo fez o resto.")

GROOVES = (6.0, 9.0, 12.0)
# (y0, y1, x0, x1): ombros caídos, tábua com a lasca no lado de trás, ponta de viés (mais alta no lado do gume)
ROWS = [(-1.0, 0.0, -1.0, 1.0), (0.0, 1.0, -1.5, 1.5), (1.0, 2.0, -2.5, 2.0), (2.0, 15.5, -3.0, 2.5),
        (15.5, 16.5, -2.0, 2.5), (16.5, 17.0, -2.5, 2.5), (17.0, 19.5, -3.0, 2.5), (19.5, 20.0, -2.0, 2.5),
        (20.0, 20.5, -1.0, 2.5), (20.5, 21.0, 0.0, 2.5), (21.0, 21.5, 1.0, 2.5)]


def _char(X, Y, Z):
    """O tostado entra pelo gume (+X) e se alarga para a ponta."""
    return ((X - 1.6) + 0.12 * (Y - 9.0).clip(0, 20)) * 2 + 1


def _grooves(X, Y, Z, c, out):
    if c["face"] in ("north", "south"):
        on = (X > -2.5) & (X < 1.0)
        for g in GROOVES:
            out[on & (Y > g) & (Y < g + 0.5)] = V.WOOD[1]
            out[on & (Y > g - 0.5) & (Y < g)] = V.WOOD[5]
    return out


def model3d():
    m = Model("ford_sword", texture=128, k=2, color="free")
    m.bone("root")
    p = V.wood(seed=4, char=_char, post=_grooves)
    V.boards(m, "board", ROWS, 0.75, p)
    O.box(m, "edge_a", (2.5, 3.0), (2.0, 11.0), (-0.5, 0.5), p)
    O.box(m, "edge_b", (2.5, 3.0), (12.0, 21.5), (-0.5, 0.5), p)              # a mossa no gume
    fio = V.scraped(6)
    O.box(m, "edge_c", (3.0, 3.5), (3.0, 10.5), (-0.25, 0.25), fio)
    O.box(m, "edge_d", (3.0, 3.5), (12.5, 21.0), (-0.25, 0.25), fio)
    V.pole(m, "haft", [(-7.5, -1.0, 0.75, 0.0)], V.wood(seed=8, base=4))
    O.octo(m, "wrap", 1.0, (-5.5, -1.5), V.rope(), inflate=0.02)
    O.octo(m, "knob", 1.25, (-8.5, -7.0), V.wood(seed=9), inflate=-0.01)
    O.box(m, "tail", (-1.5, -1.0), (-4.5, -2.0), (0.5, 1.0), V.rope(), pivot=(-1.0, -2.0, 0.75), rot=(0, 0, -22.5))
    return dict(model=m, hold="blade", grip=(0, -3.5, 0), display=None)


def build():
    ic = O.Icon((12, 19))

    def char(a, b):
        return (-b - 3) + max(0, a - 9) * 0.18

    def lo(a):
        return -2 if a < 1 else -3 if a < 3 else -5

    def hi(a):
        return (2 if a < 1 else 3 if a < 3 else 5) - (2 if a in (18, 19, 20) else 0) - max(0, a - 24) * 2
    V.strip(ic, -13, 2, -1, 1, seed=8, base=4)
    V.strip(ic, 0, 29, lo, hi, char=char, seed=2)
    for x, y, a, b in ic.each():
        if -3 <= b <= 3 and char(a, b) <= 0:
            if a in (6, 11, 16):
                ic.put(x, y, V.WOOD[1], "wood")
            elif a in (5, 10, 15):
                ic.put(x, y, V.WOOD[5], "wood")
        if b == lo(a) and 4 <= a <= 27 and a not in (13, 14, 22):          # o fio raspado
            ic.put(x, y, V.CUT[1], "char")
    V.rope_icon(ic, -9, -2, 2)
    V.strip(ic, -15, -12, -2, 2, seed=9)
    return V.draw("ford_sword", META, ic)
