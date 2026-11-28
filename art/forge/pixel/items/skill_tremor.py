"""Tremor (V3, lote D). Skill do Elementalista, terra: o chão se parte em duas placas e uma lança de
pedra irrompe da fenda, levantando lascas e poeira ocre. Conteúdo do ícone (layer do meio); a moldura
"terra" é outra camada (pixel/frames/terra.py), então aqui não se pinta fundo nem borda."""
import numpy as np

from forge.pixel.core import Sprite, Canvas, Mask

META = dict(name="Tremor", name_en="Tremor", kind="skill", frame="terra", out="item/skill_tremor.png",
            focus=(17, 11), silhouette="lança",
            desc="Ícone de skill (Elementalista, terra): o chão racha e uma lança de pedra irrompe.")

PEDRA = [(40, 36, 40), (70, 64, 64), (110, 102, 92), (150, 140, 120), (192, 182, 156)]
SOLO = [(40, 26, 18), (70, 46, 28), (108, 74, 44), (146, 106, 64)]
GRAMA = [(42, 64, 30), (74, 104, 42), (120, 150, 62)]
POEIRA = [(120, 92, 52), (170, 134, 80), (214, 182, 120)]


def _spike(c, pts, tip, foot):
    """Shard from the crack: a jagged polygon split into a lit (left) and a shadow facet by the ridge
    that runs from the tip to the foot."""
    m = c.poly(pts)
    lit = c.halfplane(tip, foot)
    return m, lit


def _shape(c, kind="lança"):
    # as placas ficam fora dos blocos de canto da moldura "terra" (x 2..6 e 25..29 embaixo)
    left = c.poly([(6, 21.5), (13.5, 19.5), (13.5, 25.5), (7, 25.5), (6, 24.5)])
    right = c.poly([(18.5, 19.0), (25.5, 21.0), (25.5, 23.5), (24, 25.5), (18.5, 25.5)])
    # lança larga e quebrada, inclinada para a direita (a força vem de baixo à esquerda)
    spikes = [_spike(c, [(10.5, 25.5), (11.8, 18.0), (14.0, 13.5), (19.6, 4.0), (21.2, 10.5),
                         (20.4, 13.0), (22.6, 19.0), (21.6, 25.5)], (19.6, 4.0), (15.6, 25.5)),
              _spike(c, [(7.5, 22.5), (8.6, 15.0), (11.6, 20.0), (11.8, 22.5)], (8.6, 15.0), (9.6, 22.5))]
    if kind == "três":
        spikes = [_spike(c, [(12.6, 24.5), (16.2, 7.0), (19.4, 24.5)], (16.2, 7.0), (16.0, 24.5)),
                  _spike(c, [(7.0, 21.0), (7.6, 12.0), (11.6, 21.0)], (7.6, 12.0), (9.3, 21.0)),
                  _spike(c, [(20.6, 21.0), (23.8, 11.0), (25.0, 21.0)], (23.8, 11.0), (22.8, 21.0))]
    return left, right, spikes


def silhouettes():
    c = Canvas(32)
    out = {}
    for k in ("lança", "três"):
        left, right, spikes = _shape(c, k)
        m = left | right
        for sp, _ in spikes:
            m = m | sp
        out[k] = m
    return out


def build():
    s = Sprite("skill_tremor", size=32, color="free", focus=META["focus"], max_colors=26)
    c = s.c
    s.silhouette = silhouettes()[META["silhouette"]]
    left, right, spikes = _shape(c, META["silhouette"])
    # placas de chão: terra com a borda de grama em cima, inclinadas para fora da fenda
    for name, slab in (("slab_l", left), ("slab_r", right)):
        p = s.part(name, slab, SOLO, material="stone", clusters=0.3, profile="bevel", depth=1.2, z=0)
        top = slab & ~slab.shift(0, 1)
        s.part(name + "_grass", top | (top.shift(0, 1) & slab), GRAMA, profile="flat", z=1, cast=False,
               bias=0.15)
    # a lança, por cima das placas, com duas faces (luz à esquerda, sombra à direita)
    for i, (sp, lit) in enumerate(spikes):
        s.part(f"spike{i}", sp, PEDRA, material="stone", clusters=0.12, z=3, sep="dark",
               facets=[(lit, (-0.55, -0.25, 1.0)), (~lit, (0.45, 0.0, 1.0))])
        # fio de luz na aresta central: lê como pedra lascada, não como cone liso
        ridge = sp & lit & ~lit.shift(1, 0)
        s.parts[-1].mark(ridge & Mask(c.Y < 20), 1)
        s.parts[-1].mark(sp & ~lit & Mask(c.Y > 20), -1)        # pé na sombra da fenda
    # poeira ocre na base, levantada pela fenda (atrás da lança, na frente das placas)
    dust = c.ellipse((10.0, 22.5), (2.4, 1.6)) | c.ellipse((22.0, 22.0), (2.6, 1.6)) | c.ellipse((16.0, 25.2), (5.5, 1.5))
    s.part("dust", dust, POEIRA, profile="round", depth=0.8, z=2, cast=False)
    # lascas voando
    for i, (p, r) in enumerate((((7.5, 11.0), 1.2), ((25.0, 9.0), 1.0), ((23.0, 15.0), 0.8), ((9.0, 16.5), 0.7))):
        s.part(f"chip{i}", c.ellipse(p, r), PEDRA, profile="round", depth=1.0, z=4)
    return s
