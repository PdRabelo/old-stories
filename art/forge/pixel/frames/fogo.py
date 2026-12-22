"""Moldura "fogo": aro de ferro queimado, de quinas chanfradas, com rachaduras em brasa em dois cantos opostos e duas
pontas de chama baixas no alto, sobre uma placa vinho-escura com o calor subindo do pé (fogo: metal enegrecido que ainda
está quente; referência aberta, não regra)."""
import numpy as np

from forge.pixel.core import Sprite, Mask
from forge.pixel.frames import side_facets

META = dict(name="Fogo", desc="Ferro queimado de quinas chanfradas, rachaduras em brasa, placa vinho-escura.",
            window=(4, 4, 27, 27))

FERRO = [(18, 13, 17), (34, 25, 29), (54, 41, 43), (80, 62, 60), (116, 92, 82)]
BRASA = [(150, 40, 18), (226, 92, 28), (252, 164, 62), (255, 226, 140)]
PLACA = [(20, 9, 13), (33, 13, 17), (52, 20, 20), (76, 30, 22)]


def _cham(c, x0, y0, x1, y1, k):
    """Retângulo de quinas cortadas em `k`."""
    dx = np.minimum(c.X - x0, x1 - c.X)
    dy = np.minimum(c.Y - y0, y1 - c.Y)
    return c.rect(x0, y0, x1, y1) & Mask(dx + dy >= k)


def build():
    back = Sprite("frame_fogo_back", size=32, color="free", outline=False, light=(1.0, 1.0, 1.3), max_colors=8)
    c = back.c
    plate = _cham(c, 2, 2, 29, 29, 4)
    p = back.part("plate", plate, PLACA, profile="round", depth=1.2, cast=False)
    heat = 23.5 + 1.8 * np.sin(c.X / 2.6) + 1.2 * np.sin(c.X / 1.3 + 1)
    p.mark(plate & Mask(c.Y > heat), 0.8)

    ring = Sprite("frame_fogo_ring", size=32, color="free", max_colors=16)
    c = ring.c
    band = _cham(c, 1, 1, 30, 30, 5) - _cham(c, 3, 3, 28, 28, 4)
    ring.part("band", band, FERRO, facets=side_facets(c), cast=False)
    #  a brasa aparece por dentro do ferro, no alto à esquerda e embaixo à direita (o mesmo, girado meia volta)
    crack = [(1.5, 11), (2.5, 9), (2, 7), (3.6, 4.6), (6, 2.6), (8, 2.2), (10, 1.6)]
    for i, pts in enumerate((crack, [(31 - x, 31 - y) for x, y in crack])):
        ring.part(f"crack{i}", c.path(pts, 0.5) & band, BRASA, profile="flat", z=2, cast=False, bias=0.1, outer=None)
    return dict(back=back, ring=ring)
