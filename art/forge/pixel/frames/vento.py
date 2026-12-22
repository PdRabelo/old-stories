"""Moldura "vento": aro fino de prata esverdeada, de cantos redondos, aberto em dois cantos opostos onde o fio se
solta e se enrola para dentro, sobre uma placa verde-petróleo funda com correntes diagonais quase apagadas (ar:
branco-acinzentado e musgo pálido, linhas que correm; referência aberta, não regra)."""
import numpy as np

from forge.pixel.core import Sprite, Mask
from forge.pixel.frames import side_facets

META = dict(name="Vento", desc="Prata esverdeada de cantos redondos, fios que se enrolam, placa verde funda.",
            window=(4, 4, 27, 27))

PRATA = [(36, 52, 50), (72, 98, 92), (122, 152, 142), (180, 206, 192), (232, 244, 232)]
FIO = [(64, 98, 88), (120, 166, 148), (186, 220, 202), (240, 252, 244)]
PLACA = [(9, 20, 22), (15, 32, 34), (24, 48, 48), (36, 66, 64)]


def _round(c, x0, y0, x1, y1, r):
    """Retângulo de cantos redondos de raio `r`."""
    dx = np.maximum(np.maximum(x0 + r - c.X, c.X - (x1 - r)), 0)
    dy = np.maximum(np.maximum(y0 + r - c.Y, c.Y - (y1 - r)), 0)
    return c.rect(x0, y0, x1, y1) & Mask(np.hypot(dx, dy) <= r + 0.3)


def build():
    back = Sprite("frame_vento_back", size=32, color="free", outline=False, light=(1.0, 1.0, 1.3), max_colors=8)
    c = back.c
    p = back.part("plate", _round(c, 2, 2, 29, 29, 5), PLACA, profile="round", depth=1.2, cast=False)
    for k in (-9, 1, 12):                                    # correntes: diagonais longas, quase apagadas
        p.mark(Mask(np.abs(c.X + c.Y * 0.8 - 28 - k - 1.4 * np.sin(c.Y / 4.0)) < 0.55), 0.6)

    ring = Sprite("frame_vento_ring", size=32, color="free", max_colors=16)
    c = ring.c
    band = _round(c, 1, 1, 30, 30, 6) - _round(c, 3, 3, 28, 28, 4)
    gaps = c.rect(23, 0, 27, 4) | c.rect(4, 27, 8, 31)       # onde o fio se solta
    ring.part("band", band - gaps, PRATA, facets=side_facets(c), cast=False)
    # o fio solto entra e se enrola, no alto à direita e embaixo à esquerda (o mesmo, girado meia volta)
    curl = [(21, 2), (24, 2), (26, 3), (27, 5), (26, 7), (24, 7), (24, 5)]
    for i, pts in enumerate((curl, [(31 - x, 31 - y) for x, y in curl])):
        ring.part(f"curl{i}", c.path(pts, 0.5), FIO, profile="flat", z=2, cast=False, bias=-0.1)
    return dict(back=back, ring=ring)
