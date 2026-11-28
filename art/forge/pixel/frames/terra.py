"""Moldura "terra": aro de pedra ocre com as quinas cortadas, blocos de canto em camadas e um fio de
musgo, sobre uma placa de terra escura com estratos (terra: ocre e musgo, camadas, quinas cortadas;
referência aberta, não regra). A placa é côncava, como a do arcano."""
import numpy as np

from forge.pixel.core import Sprite, Mask
from forge.pixel.frames import side_facets

META = dict(name="Terra", desc="Pedra ocre de quinas cortadas, musgo, placa de terra em estratos.",
            window=(4, 4, 27, 27))

PEDRA = [(40, 32, 26), (74, 60, 46), (116, 98, 74), (162, 142, 108), (206, 190, 150)]
PEDRA_ESCURA = [(30, 24, 22), (56, 46, 38), (92, 78, 62), (134, 116, 90)]
MUSGO = [(34, 52, 26), (62, 88, 40), (104, 128, 58)]
TERRA = [(16, 13, 10), (28, 23, 17), (42, 35, 26), (58, 48, 35)]


def _cut(c, x0, y0, x1, y1, k):
    """Rectangle with its four corners cut at 45 degrees (k texels)."""
    m = c.rect(x0, y0, x1, y1)
    X, Y = c.X, c.Y
    cut = ((X - x0) + (Y - y0) < k) | ((x1 - X) + (Y - y0) < k) | ((X - x0) + (y1 - Y) < k) | \
          ((x1 - X) + (y1 - Y) < k)
    return m - Mask(cut)


def build():
    back = Sprite("frame_terra_back", size=32, color="free", outline=False, light=(1.0, 1.0, 1.3),
                  max_colors=8)
    c = back.c
    p = back.part("plate", _cut(c, 2, 2, 29, 29, 3), TERRA, profile="round", depth=1.2, cast=False)
    for y in (11, 19, 24):                                   # estratos: linhas quase apagadas
        wave = np.rint(0.6 * np.sin(c.X / 4.0 + y))
        p.mark(Mask(c.Y == y + wave), 0.5)

    ring = Sprite("frame_terra_ring", size=32, color="free", max_colors=16)
    c = ring.c
    band = _cut(c, 1, 1, 30, 30, 3) - _cut(c, 3, 3, 28, 28, 3)
    ring.part("band", band, PEDRA, material="stone", clusters=0.25, facets=side_facets(c), cast=False)
    # blocos de canto em camada, também de quina cortada, um degrau acima do aro
    for i, (x, y) in enumerate(((2, 2), (25, 2), (2, 25), (25, 25))):
        ring.part(f"block{i}", _cut(c, x, y, x + 4, y + 4, 2), PEDRA_ESCURA, material="stone", clusters=0.2,
                  profile="round", depth=2.0, z=2, sep="dark")
    # musgo: um fio que desce pelo canto de baixo à esquerda e corre um pouco pela base
    moss = c.at((1, 20), (1, 21), (2, 21), (1, 22), (2, 23), (8, 30), (9, 30), (10, 30), (9, 29), (13, 30))
    ring.part("moss", moss & band, MUSGO, profile="flat", z=1, cast=False, bias=0.1)
    return dict(back=back, ring=ring)
