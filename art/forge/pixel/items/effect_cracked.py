"""Rachado (V3). Ícone de efeito 36x36: uma placa de armadura gasta partida ao meio, a metade de baixo escorregando e lascas soltas.
Metal quente e fosco para não se confundir com a couraça de aço do Aprumado."""
from forge.pixel.core import Sprite, Canvas, Mask

META = dict(name="Rachado", name_en="Cracked", kind="effect", out="mob_effect/cracked.png",
            focus=(17, 17), silhouette="placa", desc="Ícone do efeito Rachado (36x36; o jogo desenha em 18x18 de GUI).")

PLACA = [(48, 38, 34), (86, 70, 60), (132, 112, 94), (178, 158, 134), (220, 206, 182)]


def _shape(c):
    inteira = c.poly([(6, 5.4), (12, 3.6), (24, 3.6), (30, 5.4), (30.4, 18), (27, 26), (18, 31.2), (9, 26), (5.6, 18)])
    corte = [(32, 3.0), (24.4, 7.6), (19.0, 12.0), (20.8, 15.6), (13.4, 19.0), (15.0, 22.8), (4.0, 27.0)]
    alto = inteira & c.poly([(-2, -2), (34, -2)] + corte + [(-2, 28)])
    baixo = (inteira - c.poly([(-2, -2), (34, -2)] + corte + [(-2, 28)])).shift(2, 3)
    return alto - baixo.grow(), baixo, [c.poly([(5.6, 28.4), (8.8, 28.0), (7.6, 31.4)]), c.poly([(29.0, 2.6), (32.4, 4.0), (30.4, 5.8)])]


def silhouettes():
    a, b, l = _shape(Canvas(36))
    return {"placa": a | b | l[0] | l[1]}


def build():
    s = Sprite("effect_cracked", size=36, color="free", focus=META["focus"], max_colors=20)
    c = s.c
    s.silhouette = silhouettes()["placa"]
    alto, baixo, lascas = _shape(c)
    a = s.part("alto", alto, PLACA, profile="bevel", depth=1.6, material="metal", band=0.42, z=1, bias=0.1)
    b = s.part("baixo", baixo, PLACA, profile="bevel", depth=1.6, material="metal", band=0.42, z=2, bias=-0.1)
    for p, m in ((a, alto), (b, baixo)):                                       # rebaixo da chapa: um filete escuro a 3 da beirada
        i1 = m - m.edge(); i2 = i1 - i1.edge()
        p.mark(i2.edge() & Mask((c.X < 10) | (c.X > 26) | (c.Y < 8) | (c.Y > 27)), -1.2)
    a.mark(c.path([(19.0, 12.0), (14.4, 11.0), (12.6, 7.4)], 0.5), (30, 22, 22))
    b.mark(c.path([(21.6, 19.0), (24.0, 22.6), (22.8, 26.4)], 0.5), (30, 22, 22))
    for i, m in enumerate(lascas):
        s.part(f"lasca{i}", m, PLACA, profile="bevel", z=3)
    for i, p in enumerate(((9.6, 8.2), (27.6, 12.6))):
        s.part(f"rebite{i}", c.ellipse(p, 1.3), PLACA, profile="round", depth=1.4, z=4, bias=0.3)
    return s
