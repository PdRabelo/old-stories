"""Ilhas voadoras (W7): A ESPECIFICAÇÃO. O Java (com.oldstories.worldgen.SkyModel) faz exatamente as mesmas
contas, na mesma ordem. Mudou aqui, muda lá, e o golden_sky.json confere.

Uma ilha é sólida ACIMA da superfície (o terreno embaixo não muda). Para a coluna (x, z), centro
(cx, cz) = (x + .5, z + .5):

  q = ((cx - X)/rx)^2 + ((cz - Z)/rz)^2;  só se q < 1
  r = sqrt(q);  t = 1 - r (cone);  s = 1 - q (domo)
  topo  = top + dome*s + rough * fbm_top(cx, cz) * t
  fundo = top - depth * t * (1 + under * fbm_under(cx, cz))
  sólido se fundo < y + .5 < topo

Na borda (t -> 0) topo e fundo se encontram em `top`: o relevo do topo deixa a borda recortada.
O ruído (sky.top, sky.under em world.json) é o fbm 2D de noise.py. Só soma, produto, sqrt e floor.
A densidade INICIAL do jogo não tem as ilhas (a superfície preliminar fica no chão); a final tem.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np

from .noise import fbm
from .world import NoiseParams


@dataclass
class SkyParams:
    top: NoiseParams
    under: NoiseParams

    def to_json(self):
        return {"top": self.top.to_json(), "under": self.under.to_json()}


def _n(p: NoiseParams, cx, cz):
    if p is None or p.octaves <= 0:
        return np.zeros(np.broadcast(cx, cz).shape)
    return fbm(cx, cz, p.seed, p.wavelength, p.octaves, p.gain)


def island_span(isl, sky: SkyParams, x, z):
    """(fundo, topo, dentro) da ilha na coluna (x, z) inteiros. Fora da elipse: dentro = False."""
    cx = np.asarray(x, dtype=np.float64) + 0.5
    cz = np.asarray(z, dtype=np.float64) + 0.5
    ex = (cx - isl.center[0]) / isl.radius[0]
    ez = (cz - isl.center[1]) / isl.radius[1]
    q = ex * ex + ez * ez
    inside = q < 1.0
    qc = np.where(inside, q, 0.0)
    r = np.sqrt(qc)
    t = 1.0 - r
    s = 1.0 - qc
    top = isl.top + isl.dome * s
    if isl.rough != 0.0:
        top = top + isl.rough * _n(sky.top, cx, cz) * t
    depth = isl.depth * t
    if isl.under != 0.0:
        depth = depth * (1.0 + isl.under * _n(sky.under, cx, cz))
    bottom = isl.top - depth
    return bottom, top, inside


def island_solid(isl, sky: SkyParams, x, y, z):
    bottom, top, inside = island_span(isl, sky, x, z)
    yc = np.asarray(y, dtype=np.float64) + 0.5
    return inside & (yc > bottom) & (yc < top)


def sky_solid(items, sky: SkyParams | None, x, y, z):
    """Bloco (x, y, z) é de alguma ilha voadora?"""
    x = np.asarray(x, dtype=np.int64)
    y = np.asarray(y, dtype=np.int64)
    z = np.asarray(z, dtype=np.int64)
    out = np.zeros(np.broadcast(x, y, z).shape, dtype=bool)
    if sky is None:
        return out
    for isl in getattr(items, "islands", []):
        x0, z0, x1, z1 = isl.bbox(1)
        near = (x >= x0) & (x <= x1) & (z >= z0) & (z <= z1)
        if not near.any():
            continue
        out |= island_solid(isl, sky, x, y, z)
    return out


def island_top(isl, sky: SkyParams, x, z):
    """Primeiro ar acima da ilha (topo arredondado como o jogo: maior y com y + .5 < topo, mais 1)."""
    bottom, top, inside = island_span(isl, sky, x, z)
    yt = np.ceil(top - 0.5) - 1.0
    ok = inside & (yt + 0.5 > bottom)
    return np.where(ok, yt + 1.0, np.nan)
