"""Agulha de rede (família dagger; ficha art/forge/fichas/item_armas_vau.md). A agulha de remendar rede, em tamanho de
mão: lasca chata e pontuda, vazada no meio com a lingueta onde o fio se prende, e o calcanhar em forquilha. O fio que
sobrou ficou enrolado e virou cabo. A ponta foi tostada."""
from forge.core import Model
from forge.pixel.items import _oficio as O
from forge.pixel.items import _vau as V

META = dict(name="Agulha de Rede", name_en="Netting Needle", kind="held3d", out="item/ford_dagger.png",
            focus=(21, 10), compare=["wooden_sword", "iron_dagger"],
            desc="Fecha malha de rede. Abre quase todo o resto.")


def _char(X, Y, Z):
    return (Y - 9.0 + 0.4 * abs(X)) * 2


def model3d():
    m = Model("ford_dagger", texture=128, k=2, color="free")
    m.bone("root")
    p = V.wood(seed=61, base=4, char=_char)
    V.boards(m, "base", [(-0.5, 1.0, -2.0, 2.0), (1.0, 2.5, -2.5, 2.5)], 0.5, p)
    # os dois lados do vazado e a lingueta
    O.box(m, "rail_r", (1.5, 2.5), (2.5, 8.0), (-0.5, 0.5), p)
    O.box(m, "rail_l", (-2.5, -1.5), (2.5, 7.5), (-0.5, 0.5), p)
    O.box(m, "tongue", (-0.5, 0.5), (2.5, 6.0), (-0.25, 0.25), V.wood(seed=62, base=4))
    V.boards(m, "tip", [(7.5, 8.0, -2.5, 1.5), (8.0, 9.5, -2.0, 2.0), (9.5, 11.0, -1.5, 1.5), (11.0, 12.5, -1.0, 1.0),
                        (12.5, 13.5, -0.5, 0.5), (13.5, 14.5, 0.0, 0.5)], 0.5, p)
    # o fio enrolado, gordo e torto, e o calcanhar em forquilha
    O.sym(m, "core", 1.0, (-5.5, -0.5), 0.5, p)
    O.sym(m, "wrap_a", 1.5, (-4.5, -2.5), 1.0, V.rope())
    O.box(m, "wrap_b", (-1.5, 1.0), (-2.5, -1.0), (-0.75, 0.75), V.rope(), inflate=0.02)
    O.box(m, "heel_r", (0.5, 1.5), (-8.0, -5.0), (-0.5, 0.5), p, inflate=0.01)
    O.box(m, "heel_l", (-1.5, -0.5), (-7.0, -5.0), (-0.5, 0.5), p, inflate=0.01)
    O.box(m, "tail", (1.5, 2.0), (-5.5, -2.5), (0.0, 0.5), V.rope(), pivot=(1.5, -2.5, 0.25), rot=(0, 0, 22.5))
    return dict(model=m, hold="blade", grip=(0, -3.0, 0), display=None)


def build():
    ic = O.Icon((12, 19))

    def half(a):
        for lim, h in ((3, 4), (18, 6), (21, 5), (24, 4), (27, 3), (29, 2), (32, 1)):
            if a < lim:
                return h
        return 0
    V.strip(ic, -2, 32, lambda a: -half(a), half, seed=61, char=lambda a, b: a - 21 + abs(b) * 0.5)
    for x, y, a, b in ic.each():                            # o vazado, com a lingueta
        if 5 <= a <= 17 and abs(b) <= 3 and not (abs(b) <= 1 and a <= 12):
            ic.px.pop((x, y), None)
            ic.parts.pop((x, y), None)
    V.strip(ic, -15, -9, 1, 3, seed=63)
    V.strip(ic, -13, -9, -3, -1, seed=64)
    V.rope_icon(ic, -10, -2, 3)
    return V.draw("ford_dagger", META, ic)
