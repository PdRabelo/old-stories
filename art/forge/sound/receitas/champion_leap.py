"""Receita `champion_leap`: o salto do Campeão visto de baixo (`champion_fall`).

Uma coisa só: a capa. Ela estala no ar, as batidas vão se juntando conforme ele desce, e o som **para antes do baque** (0,95 s), que é do
`champion_land`. O ouvido conta o tempo que falta sem precisar olhar para cima."""
from __future__ import annotations

from .. import material as m
from ..recipes import recipe
from .campeao import peaked, seg, steady, take

BEATS = (0.0, 0.2, 0.38, 0.53, 0.65, 0.75, 0.83, 0.9)


@recipe("champion_leap", {"fall": ("impact", 1.05, False)})
def champion_leap(ctx, kind="fall"):
    v, d = ctx.seed % 1000, m.Desk(ctx)
    for i, t in enumerate(BEATS):                           # batidas de pano, cada vez mais juntas e mais fortes
        one = (take("sopro_0089"), take("objeto_0034"), take("objeto_0033"))[(i + v) % 3]
        d.put(t, m.decay(peaked(one, 0.03, 0.24), 0.17, 0.02), -7 + 0.9 * i, (160, 3200), 0.12)
        if i % 2 == v % 2:                                  # a ponta que estala
            d.put(t + 0.02, m.decay(take(("sopro_0038", "sopro_0101")[i % 2]), 0.1, 0.004), -14 + i, (900, 5200), 0.1)
    fall = [(0, 0.2), (0.4, 0.45), (0.8, 1.0), (0.93, 0.95), (0.97, 0)]
    d.put(0, m.shape(steady(("vento_0075", "vento_0066")[v % 2], 1.0), fall), -5, (220, 2200))
    d.put(0, m.shape(seg("vento_0058", 0.6 + 1.7 * v, 1.0), fall), -4, (90, 900))
    return d.mix(0.25, 0.4, 120, glue=1.5, soften=3)
