"""Estacas de punho (família katar; ficha art/forge/fichas/item_armas_vau.md). Duas estacas de cerca, uma mais
comprida que a outra, amarradas a duas travessas: a de trás é a pega, a da frente segura os nós dos dedos. As pontas
foram tostadas. Medidas da pega as da katar de ferro."""
from forge.core import Model
from forge.pixel.items import _oficio as O
from forge.pixel.items import _vau as V

META = dict(name="Estacas de punho", name_en="Fist Stakes", kind="held3d", out="item/ford_katar.png",
            focus=(20, 6), compare=["wooden_sword", "iron_katar"],
            desc="Duas estacas da cerca de baixo. Ninguém deu falta ainda.")


def _above(y):
    return lambda X, Y, Z: (Y - y) * 2


def model3d():
    m = Model("ford_katar", texture=128, k=2, color="free")
    m.bone("root")
    a, b = V.wood(seed=71, char=_above(8.0)), V.wood(seed=72, char=_above(5.5))
    V.pole(m, "st_r", [(-4.5, 5.0, 1.0, 2.0), (5.0, 9.0, 1.0, 2.5), (9.0, 11.0, 0.75, 2.5)], a)
    O.box(m, "st_r_t", (2.0, 3.0), (11.0, 12.5), (-0.5, 0.5), a)
    O.box(m, "st_r_p", (2.0, 2.5), (12.5, 13.5), (-0.25, 0.25), a)
    V.pole(m, "st_l", [(-5.0, 6.5, 1.0, -2.0), (6.5, 8.0, 0.75, -2.0)], b)
    O.box(m, "st_l_t", (-2.5, -1.5), (8.0, 9.0), (-0.5, 0.5), b)
    O.box(m, "st_l_p", (-2.5, -2.0), (9.0, 10.0), (-0.25, 0.25), b)
    O.box(m, "bar", (-4.0, 4.5), (0.0, 1.5), (-0.75, 0.75), V.wood(seed=73, axis="x", base=2), inflate=0.01)
    O.box(m, "grip", (-3.5, 3.5), (-3.0, -1.5), (-0.75, 0.75), V.wood(seed=74, axis="x"), inflate=-0.01)
    O.box(m, "grip_w", (-1.0, 1.0), (-3.0, -1.5), (-0.75, 0.75), V.rope("x"), inflate=0.12)
    # as amarrações, onde estaca e travessa se cruzam
    O.octo(m, "lash_r", 1.25, (-0.5, 2.0), V.rope(), cx=2.0, inflate=0.03)
    O.octo(m, "lash_l", 1.25, (0.0, 2.5), V.rope(), cx=-2.0, inflate=0.03)
    O.box(m, "tail", (-3.5, -3.0), (-3.0, 0.5), (0.5, 1.0), V.rope(), pivot=(-3.0, 0.5, 0.75), rot=(0, 0, -22.5))
    return dict(model=m, hold="blade", grip=(0, -2.25, 0), display=None)


def build():
    ic = O.Icon((12, 19))

    def stake(cb, a0, a1, burn, seed):
        def half(a):
            return 2 if a < a1 - 7 else 1 if a < a1 - 2 else 0
        V.strip(ic, a0, a1, lambda a: cb - half(a), lambda a: cb + half(a), seed=seed,
                char=lambda a, b: a - burn + (b % 2))
    stake(-5, -10, 25, 13, 71)
    stake(5, -11, 17, 7, 72)
    for x, y, a, b in ic.each():
        if -1 <= a <= 1 and abs(b) <= 9:
            ic.put(x, y, V.WOOD[4 if a == 1 else 3 if a == 0 else 2], "wood")
        if -8 <= a <= -6 and abs(b) <= 3:
            ic.put(x, y, V.ROPE[[1, 3, 2][(b + 9) % 3]], "rope")
    V.rope_icon(ic, -2, 3, 3, cb=-5)
    V.rope_icon(ic, -2, 3, 3, cb=5, skew=-1)
    return V.draw("ford_katar", META, ic)
