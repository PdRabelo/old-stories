"""Lança de Pedra (V3, repintura de 2026-12-22). A lança em diagonal montada de pedras encaixadas: ponta lascada, corpo em blocos e a
cauda ainda chegando, com as últimas pedras no ar. Mesma pedra do Tremor. Conteúdo; a moldura "terra" é outra camada."""
import numpy as np

from forge.pixel.core import Sprite, Canvas, Mask
from forge.pixel.items._mago import PEDRA, POEIRA

META = dict(name="Lança de Pedra", name_en="Stone Lance", kind="skill", frame="terra", out="item/skill_stone_lance.png",
            focus=(21, 9), silhouette="montando", desc="Ícone de skill (Mago, terra): a lança de pedra com as últimas pedras chegando.")

# em (a, b): a ao longo da lança a partir da ponta, b através dela (+ = embaixo à direita)
PONTA, K = (27.0, 4.4), 0.7071
PECAS = dict(ponta=[(0, 0), (5.0, -3.2), (9.8, -5.2), (8.6, -2.4), (9.4, 0.2), (8.4, 2.6), (10.0, 5.0), (5.4, 3.4)],
             corpo=[(10.4, -2.6), (15.4, -3.2), (16.2, 0.2), (15.2, 2.6), (10.6, 2.8), (10.0, 0.2)],
             meio=[(17.8, -2.6), (22.0, -2.2), (22.8, 0.6), (21.4, 2.6), (17.2, 2.2), (18.4, 0.2)])
SOLTAS = ([(25.0, -2.0), (28.4, -2.4), (29.6, 0.6), (27.4, 2.4), (24.8, 1.4)],
          [(16.4, -8.8), (19.6, -9.4), (20.6, -6.6), (18.4, -5.2), (16.0, -6.2)], [(16.6, 6.2), (19.6, 5.6), (21.0, 8.2), (18.6, 9.8), (16.2, 8.8)])


def _tela(pts):
    return [(PONTA[0] - a * K + b * K, PONTA[1] + a * K + b * K) for a, b in pts]


def _shape(c):
    return {k: c.poly(_tela(v)) for k, v in PECAS.items()}, [c.poly(_tela(v)) for v in SOLTAS]


def silhouettes():
    p, s = _shape(Canvas(32))
    m = Canvas(32).empty()
    for k in list(p.values()) + s:
        m = m | k
    return {"montando": m}


def build():
    s = Sprite("skill_stone_lance", size=32, color="free", focus=META["focus"], max_colors=26)
    c = s.c
    s.silhouette = silhouettes()["montando"]
    pecas, soltas = _shape(c)
    b = ((c.X - PONTA[0]) + (c.Y - PONTA[1])) * K
    lit = Mask(b < -0.2)
    for i, (nome, m) in enumerate(pecas.items()):
        p = s.part(nome, m, PEDRA, material="stone", clusters=0.12, z=3 - i * 0.1, sep="dark", bias=0.08, facets=[(lit, (-0.55, -0.35, 1.0)), (~lit, (0.3, 0.15, 1.0))])
        p.mark(m & Mask(np.abs(b + 0.5) < 0.5), 1)
    for i, m in enumerate(soltas):
        s.part(f"solta{i}", m, PEDRA, material="stone", clusters=0.1, profile="bevel", depth=1.4, z=2)
    for i, (p0, p1) in enumerate((((5.6, 12.4), (6.8, 13.6)), ((23.0, 24.4), (21.8, 23.2)))):
        s.part(f"poeira{i}", c.capsule(p0, p1, 0.5), POEIRA, profile="flat", z=1, cast=False, outer=None)
    return s
