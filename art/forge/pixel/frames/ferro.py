"""Moldura "ferro" (Guerreiro): aro de ferro batido, cantos cortados com um rebite em cada um e um talho de golpe
no lado de cima, sobre uma placa de couro escuro cor de sangue seco. Nada de magia: aço, couro e uso."""
import numpy as np

from forge.pixel.core import Sprite, Mask
from forge.pixel.frames import side_facets

META = dict(name="Ferro", desc="Ferro batido de cantos cortados, rebites, placa de couro sangue seco.",
            window=(4, 4, 27, 27))

FERRO = [(20, 20, 26), (42, 44, 52), (70, 73, 84), (104, 108, 120), (150, 154, 164)]
REBITE = [(48, 42, 40), (104, 94, 86), (170, 160, 146), (226, 218, 202)]
COURO = [(22, 10, 10), (36, 16, 15), (54, 24, 21), (74, 34, 28)]


def _cut(c, a, b, k):
    """Quadrado de a até b com os cantos cortados em diagonal."""
    return c.rect(a, a, b, b) & Mask((np.minimum(c.X - a, b + 1 - c.X) + np.minimum(c.Y - a, b + 1 - c.Y)) >= k)


def build():
    back = Sprite("frame_ferro_back", size=32, color="free", outline=False, light=(1.0, 1.0, 1.3), max_colors=8)
    c = back.c
    p = back.part("plate", _cut(c, 2, 29, 4), COURO, profile="round", depth=1.1, cast=False)
    rng = np.random.default_rng(3)                           # grão do couro: vincos curtos e desencontrados
    for _ in range(9):
        x, y = rng.uniform(6, 25, 2)
        p.mark(c.path([(x, y), (x + rng.uniform(-3, 3), y + rng.uniform(1, 3))], 0.4), float(rng.choice([-0.7, 0.5])))

    ring = Sprite("frame_ferro_ring", size=32, color="free", max_colors=16)
    c = ring.c
    band = _cut(c, 1, 30, 5) - _cut(c, 3, 28, 4)
    talho = c.path([(18.5, 0.5), (20.2, 3.0)], 0.5)
    ring.part("band", band - talho, FERRO, facets=side_facets(c), cast=False)
    ring.parts[-1].mark(c.path([(9, 2.5), (12, 2.5)], 0.4) | c.path([(28.5, 18), (28.5, 21)], 0.4), -0.8)
    for x, y in ((4.5, 4.5), (27.5, 4.5), (4.5, 27.5), (27.5, 27.5)):
        ring.part(f"rebite{x}{y}", c.ellipse((x, y), 1.15), REBITE, profile="round", depth=1.0, z=2)
    return dict(back=back, ring=ring)
