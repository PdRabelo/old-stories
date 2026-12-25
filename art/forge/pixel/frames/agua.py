"""Moldura "agua": aro de pedra lisa de fundo de rio, de cantos redondos, com a lâmina de água escorrendo do lado de cima e
pingando, sobre uma placa funda com a luz entrando pelo alto (água: verde funda; referência aberta, não regra)."""
import numpy as np

from forge.pixel.core import Sprite, Mask
from forge.pixel.frames import side_facets
from forge.pixel.frames.vento import _round

META = dict(name="Água", desc="Pedra de rio molhada, água escorrendo do aro, placa funda com luz de cima.",
            window=(4, 4, 27, 27))

SEIXO = [(14, 22, 34), (28, 42, 58), (46, 66, 84), (72, 96, 114), (112, 138, 152)]
AGUA = [(22, 92, 96), (48, 146, 138), (120, 206, 186), (226, 252, 238)]
PLACA = [(4, 9, 18), (6, 15, 27), (9, 24, 38), (14, 38, 54)]


def build():
    back = Sprite("frame_agua_back", size=32, color="free", outline=False, light=(0.0, -1.0, 1.3), max_colors=8)
    c = back.c
    p = back.part("plate", _round(c, 2, 2, 29, 29, 4), PLACA, profile="flat", cast=False, bias=-0.1)
    p.mark(Mask(c.Y < 12 + 1.2 * np.sin(c.X / 2.6)), 0.7)            # a luz só alcança o alto
    p.mark(Mask(c.Y > 22 + 1.2 * np.sin(c.X / 3.1 + 2)), -0.7)

    ring = Sprite("frame_agua_ring", size=32, color="free", max_colors=16)
    c = ring.c
    band = _round(c, 1, 1, 30, 30, 5) - _round(c, 3, 3, 28, 28, 3)
    ring.part("band", band, SEIXO, facets=side_facets(c), cast=False)
    film = band & Mask(c.Y < 3) & Mask((c.X > 4) & (c.X < 22))
    drips = c.capsule((7, 1), (7, 5), 0.5) | c.capsule((19, 1), (19, 4), 0.5) | c.rect(1, 10, 1, 17) | c.rect(30, 20, 30, 24)
    ring.part("film", film | drips, AGUA, profile="flat", z=2, cast=False, bias=-0.1)
    ring.touch(c.at((7, 5), (19, 4), (5, 1), (6, 1), (12, 1), (13, 1)), AGUA[3])
    ring.part("pool", c.rect(20, 29, 26, 30) & band, AGUA, profile="flat", z=2, cast=False, bias=-0.25)
    return dict(back=back, ring=ring)
