"""Vão abaixo da superfície (câmaras, túneis, cavernas naturais): A ESPECIFICAÇÃO. O Java
(com.oldstories.worldgen.CaveModel) faz exatamente as mesmas contas, na mesma ordem. Mudou aqui, muda lá,
e o golden.json confere (seção "caves").

O bloco (x, y, z) que a superfície deixa sólido (y < h - 0.5) vira ar se cair em qualquer um destes:

  1. câmara (elipsoide com piso plano): q = ((x+.5-cx)/rx)^2 + ((z+.5-cz)/rz)^2, q < 1, s = sqrt(1 - q)
       fundo = cy - ry*s; teto = cy + ry*s + rough * fbm(x+.5, z+.5)  (ruído do teto: chamber_rough)
       ar se y > floor e fundo < y+.5 < teto
  2. túnel: segmento mais próximo do eixo (empate: o primeiro), distância d < w/2, q = d/(w/2)
       piso = floor(y_eixo + 0.5) (y interpolado no segmento, a mesma conta do RoadFeature)
       teto = side + (height - side) * sqrt(1 - q^2)  (altura livre acima do chão; parede reta de `side`)
       ar se y > piso e (y - piso) - 0.5 < teto  (o centro do bloco fica abaixo do arco)
  3. caverna natural: I = intensidade (bilinear do raster de caverna, pixel no canto) / 255, só se I > 0
       topo = h - roof; só entre min_y e topo
       f = min(1, (topo - y)/fade, (y - min_y)/fade); e = I * f; só se e > 0
       queijo:   n = fbm3(x+.5, (y+.5)*y_scale, z+.5)          ar se n > 1 - (1 - threshold)*e
       espaguete: a, b = dois fbm3 (seeds a e b), r = width*e  ar se a*a + b*b < r*r

A água: o gerador põe água em todo ar abaixo do nível do mar; o CaveFluidsFeature troca a que caiu no vão
por ar (ou lava abaixo de lava_below). Isso não é altura: o golden das alturas não muda.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np

from .geom import polyline_nearest, sample_bilinear
from .items import WorldItems
from .noise import fbm, fbm3, to_signed
from .world import RASTER_SCALE, NoiseParams, Rasters, WorldConfig


@dataclass
class CaveParams:
    roof: int = 14
    min_y: int = -56
    fade: float = 8.0
    lava_below: int = -10000
    cheese: NoiseParams = None
    cheese_threshold: float = 0.42
    cheese_y_scale: float = 2.0
    spag_a: NoiseParams = None
    spag_b: NoiseParams = None
    spag_width: float = 0.07
    spag_y_scale: float = 1.6
    rough: NoiseParams = None      # teto das câmaras

    def to_json(self):
        return {"roof": self.roof, "min_y": self.min_y, "fade": self.fade, "lava_below": self.lava_below,
                "cheese": dict(self.cheese.to_json(), threshold=self.cheese_threshold, y_scale=self.cheese_y_scale),
                "spaghetti": {"a": self.spag_a.to_json(), "b": self.spag_b.to_json(), "width": self.spag_width,
                              "y_scale": self.spag_y_scale},
                "chamber_rough": self.rough.to_json()}


def cave_intensity(cfg: WorldConfig, rasters: Rasters, cx, cz):
    gx = (np.asarray(cx, dtype=np.float64) - cfg.min_x) / RASTER_SCALE
    gz = (np.asarray(cz, dtype=np.float64) - cfg.min_z) / RASTER_SCALE
    return sample_bilinear(rasters.cave, gx, gz, outside=0.0) / 255.0


def _noise3(p: NoiseParams, x, y, z):
    if p is None or p.octaves <= 0:
        return np.zeros(np.broadcast(x, y, z).shape)
    return fbm3(x, y, z, p.seed, p.wavelength, p.octaves, p.gain)


def chamber_air(c, rough: NoiseParams, x, y, z):
    """Ar da câmara c nos blocos (x, y, z) (arrays inteiros)."""
    cxx = x + 0.5
    czz = z + 0.5
    ex = (cxx - c.center[0]) / c.radius[0]
    ez = (czz - c.center[2]) / c.radius[2]
    q = ex * ex + ez * ez
    inside = q < 1.0
    s = np.sqrt(np.where(inside, 1.0 - q, 0.0))
    bottom = c.center[1] - c.radius[1] * s
    top = c.center[1] + c.radius[1] * s
    if c.rough != 0.0 and rough is not None and rough.octaves > 0:
        top = top + c.rough * fbm(cxx, czz, rough.seed, rough.wavelength, rough.octaves, rough.gain)
    yc = y + 0.5
    return inside & (y > c.floor) & (yc > bottom) & (yc < top)


def tunnel_air(t, x, y, z):
    cxx = x + 0.5
    czz = z + 0.5
    d, seg, tt = polyline_nearest(cxx, czz, [(p[0], p[2]) for p in t.points])
    ys = np.array([p[1] for p in t.points], dtype=np.float64)
    yf = ys[seg] + (ys[np.minimum(seg + 1, len(ys) - 1)] - ys[seg]) * tt
    piso = np.floor(yf + 0.5)
    hw = t.width / 2.0
    qq = d / hw
    inside = d < hw
    arch = t.side + (t.height - t.side) * np.sqrt(np.where(inside, 1.0 - qq * qq, 0.0))
    return inside & (y > piso) & ((y - piso) - 0.5 < arch)


def noise_air(cfg: WorldConfig, rasters: Rasters, cave: CaveParams, h, x, y, z):
    cxx = x + 0.5
    czz = z + 0.5
    inten = cave_intensity(cfg, rasters, cxx, czz)
    top = h - cave.roof
    band = (inten > 0.0) & (y <= top) & (y >= cave.min_y)
    f = np.minimum(1.0, np.minimum((top - y) / cave.fade, (y - cave.min_y) / cave.fade))
    e = inten * f
    band &= e > 0.0
    out = np.zeros(np.shape(band), dtype=bool)
    if not band.any():
        return out
    yc = y + 0.5
    xs, ys, zs, es = cxx[band], yc[band], czz[band], e[band]
    n = _noise3(cave.cheese, xs, ys * cave.cheese_y_scale, zs)
    air = n > 1.0 - (1.0 - cave.cheese_threshold) * es
    a = _noise3(cave.spag_a, xs, ys * cave.spag_y_scale, zs)
    b = _noise3(cave.spag_b, xs, ys * cave.spag_y_scale, zs)
    r = cave.spag_width * es
    air |= a * a + b * b < r * r
    out[band] = air
    return out


def carved(cfg: WorldConfig, rasters: Rasters, items: WorldItems, cave: CaveParams | None, x, y, z, h):
    """Bloco (x, y, z) virou ar pelo vão? h = altura da superfície na coluna (heightmodel.final_height).
    Só faz sentido abaixo da superfície; acima dela o bloco já é ar."""
    x = np.asarray(x, dtype=np.int64)
    y = np.asarray(y, dtype=np.int64)
    z = np.asarray(z, dtype=np.int64)
    h = np.asarray(h, dtype=np.float64)
    out = np.zeros(np.broadcast(x, y, z).shape, dtype=bool)
    rough = cave.rough if cave is not None else None
    for c in items.chambers:
        out |= chamber_air(c, rough, x, y, z)
    for t in items.tunnels:
        out |= tunnel_air(t, x, y, z)
    if cave is not None:
        out |= noise_air(cfg, rasters, cave, h, x, y, z)
    return out


def solid(cfg, rasters, items, cave, x, y, z, h):
    """Bloco sólido no mundo final (superfície menos o vão)."""
    y = np.asarray(y, dtype=np.int64)
    return (y < np.asarray(h) - 0.5) & ~carved(cfg, rasters, items, cave, x, y, z, h)


def chamber_ceiling(c, rough: NoiseParams, x, z):
    """y (float) do teto da câmara na coluna (x, z) inteiros; -inf fora da elipse."""
    cxx = np.asarray(x, dtype=np.float64) + 0.5
    czz = np.asarray(z, dtype=np.float64) + 0.5
    ex = (cxx - c.center[0]) / c.radius[0]
    ez = (czz - c.center[2]) / c.radius[2]
    q = ex * ex + ez * ez
    s = np.sqrt(np.clip(1.0 - q, 0.0, None))
    top = c.center[1] + c.radius[1] * s
    if c.rough != 0.0 and rough is not None and rough.octaves > 0:
        top = top + c.rough * fbm(cxx, czz, rough.seed, rough.wavelength, rough.octaves, rough.gain)
    return np.where(q < 1.0, top, -np.inf)


def chamber_floor_radius(c):
    """Fator (0..1) do raio da elipse em que o piso é plano (fora disso a câmara vira tigela)."""
    k = (c.center[1] - (c.floor + 0.5)) / c.radius[1]
    return float(np.sqrt(max(0.0, 1.0 - k * k))) if abs(k) < 1 else 0.0


def top_air(ceiling):
    """Bloco de ar mais alto abaixo de um teto float (y + .5 < teto)."""
    return np.ceil(np.asarray(ceiling) - 0.5).astype(np.int64) - 1


__all__ = ["CaveParams", "carved", "solid", "chamber_air", "tunnel_air", "noise_air", "cave_intensity",
           "chamber_ceiling", "chamber_floor_radius", "top_air", "to_signed"]
