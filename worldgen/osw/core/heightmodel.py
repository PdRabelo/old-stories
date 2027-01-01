"""Altura final do terreno e bioma de cada coluna: A ESPECIFICAÇÃO. O Java
(com.oldstories.worldgen.TerrainModel) faz exatamente as mesmas contas, na mesma ordem. Mudou aqui,
muda lá, e o golden.json confere.

h(x, z) = altura do primeiro bloco de ar acima do chão (chão = h - 1). Bloco y é sólido se y < h - 0.5.
Amostra no centro da coluna: (x + 0.5, z + 0.5) = (cx, cz).

Ordem:
  1. base: Catmull-Rom no raster (pixel j = mundo min_x + j*16)
  2. detalhe: h += amp(cx, cz) * fbm(cx, cz), amp = bilinear do raster de detalhe / 8
  3. patches: h += (patch - h) * alfa/255
  3b. abismos (W7): dentro do polígono, e = distância à borda, t = smoothstep(e / edge),
       h += (min_y - 16 - h) * t   (despenca até abaixo do fundo do mundo: coluna sem nenhum bloco)
  4. lagos: dentro do polígono, h = min(h, level - prof + 1), prof = min(depth, 1 + borda/2)
  5. rios: segmento mais próximo; L = nível do ponto inicial do segmento
       d < w/2          -> h = min(h, L - depth*(1 - (d/(w/2))^2) + 1)
       d < w/2 + BANK   -> h = min(h, L + (d - w/2) + 1)
  6. pads: dentro -> y + 1; até blend -> mistura com smoothstep(1 - dist/blend)
  7. estradas (só trechos "ground"): ry = round(y interpolado) + 1
       d <= w/2         -> h = ry
       d < w/2 + SHOULDER -> mistura com smoothstep(1 - (d - w/2)/SHOULDER)

Bioma: raster de bioma amostrado em (x + dx, z + dz), com dx = amp * fbm_x(x, z), dz = amp * fbm_z(x, z)
(x, z inteiros do bloco; pixel = floor((x + dx - min_x) / 16)).
"""

from __future__ import annotations

import numpy as np

from .geom import (bbox_overlaps, point_in_polygon, polyline_nearest, sample_bicubic,
                   sample_bilinear, seg_dist, smoothstep)
from .items import WorldItems
from .noise import fbm
from .world import DETAIL_SCALE, RASTER_SCALE, Rasters, WorldConfig

ABYSS_BELOW = 16.0  # o fundo do abismo fica em min_y - 16 (nenhum bloco sólido na coluna)
RIVER_BANK = 6.0
ROAD_SHOULDER = 4.0
TILE = 256          # pontos por lado em cada bloco de avaliação (culling de itens por caixa)


def base_height(cfg: WorldConfig, rasters: Rasters, x, z):
    cx = np.asarray(x, dtype=np.float64) + 0.5
    cz = np.asarray(z, dtype=np.float64) + 0.5
    grid = rasters.height_f(cfg)
    gx = (cx - cfg.min_x) / RASTER_SCALE
    gz = (cz - cfg.min_z) / RASTER_SCALE
    return sample_bicubic(grid, gx, gz, outside=float(cfg.ocean_floor + 1))


def detail_amp(cfg: WorldConfig, rasters: Rasters, cx, cz):
    gx = (cx - cfg.min_x) / RASTER_SCALE
    gz = (cz - cfg.min_z) / RASTER_SCALE
    return sample_bilinear(rasters.detail, gx, gz, outside=0.0) / DETAIL_SCALE


def detail_noise(cfg: WorldConfig, cx, cz):
    p = cfg.detail
    if p.octaves <= 0:
        return np.zeros(np.broadcast(cx, cz).shape)
    return fbm(cx, cz, p.seed, p.wavelength, p.octaves, p.gain)


def _culled(items: WorldItems, box):
    def pick(lst, margin):
        return [i for i in lst if bbox_overlaps(i.bbox(margin), box)]
    return (pick(items.patches, 0.0), [l for l in items.lakes if bbox_overlaps(l.bbox(), box)],
            pick(items.rivers, RIVER_BANK + 1), pick(items.pads, 1.0), pick(items.roads, ROAD_SHOULDER + 1),
            pick(getattr(items, "abysses", []), 1.0))


def _abyss_segs(abyss):
    from ..terrain.shapes import _segments
    segs = abyss.__dict__.get("_segs")
    if segs is None:
        segs = _segments(abyss.polygon, closed=True)
        abyss.__dict__["_segs"] = segs
    return segs


def abyss_inside(abyss, cx, cz):
    """Ponto dentro do polígono (mesma regra do point_in_polygon; os lados que não cruzam a caixa dos pontos
    são pulados, o que não muda o resultado)."""
    from ..terrain.shapes import inside_polygon
    return inside_polygon(np.asarray(cx, dtype=np.float64), np.asarray(cz, dtype=np.float64), _abyss_segs(abyss))


def abyss_edge_dist(abyss, cx, cz):
    """Distância à borda do abismo, limitada a edge + 1 (só os lados perto entram: dá o mesmo t)."""
    from ..terrain.shapes import dist_to_segments
    return dist_to_segments(cx, cz, _abyss_segs(abyss), abyss.edge + 1.0)


def abyss_apply(cfg: WorldConfig, abysses, h, cx, cz):
    floor = cfg.min_y - ABYSS_BELOW
    for a in abysses:
        inside = abyss_inside(a, cx, cz)
        if not np.any(inside):
            continue
        e = abyss_edge_dist(a, cx, cz)
        t = np.where(inside, smoothstep(e / a.edge), 0.0)
        h = h + (floor - h) * t
    return h


def _ate_a_margem(px, pz, poly, teto: float):
    """Distância à margem, exata até `teto` (além dele, só se sabe que é maior). Lados fora do alcance nem são medidos."""
    from ..terrain.shapes import _segments, dist_to_segments
    lados = _segments(poly, closed=True)
    e = np.empty(len(px))
    ordem = np.lexsort((px, pz // 32, px // 32))            # de 32 em 32 blocos: cada lote só vê os lados perto dele
    corte = np.flatnonzero(np.diff(px[ordem] // 32) != 0) + 1
    corte = np.union1d(corte, np.flatnonzero(np.diff(pz[ordem] // 32) != 0) + 1)
    for lote in np.split(ordem, corte):
        e[lote] = dist_to_segments(px[lote], pz[lote], lados, teto)
    return e


def final_height(cfg: WorldConfig, rasters: Rasters, items: WorldItems, x, z, roads: bool = True):
    x = np.asarray(x, dtype=np.int64)
    z = np.asarray(z, dtype=np.int64)
    if x.size > TILE * TILE and x.ndim == 2:
        out = np.empty(x.shape, dtype=np.float64)
        for i in range(0, x.shape[0], TILE):
            for j in range(0, x.shape[1], TILE):
                out[i:i + TILE, j:j + TILE] = final_height(cfg, rasters, items, x[i:i + TILE, j:j + TILE],
                                                           z[i:i + TILE, j:j + TILE], roads)
        return out
    if x.size == 0:
        return np.zeros(x.shape)
    if x.ndim == 0:
        return final_height(cfg, rasters, items, x[None], z[None], roads)[0]
    cx = x + 0.5
    cz = z + 0.5
    box = (float(x.min()), float(z.min()), float(x.max()) + 1, float(z.max()) + 1)
    patches, lakes, rivers, pads, road_list, abysses = _culled(items, box)

    h = base_height(cfg, rasters, x, z)
    h = h + detail_amp(cfg, rasters, cx, cz) * detail_noise(cfg, cx, cz)

    for p in patches:
        lx = x - p.x0
        lz = z - p.z0
        ok = (lx >= 0) & (lx < p.w) & (lz >= 0) & (lz < p.d)
        if not ok.any():
            continue
        lxc = np.clip(lx, 0, p.w - 1)
        lzc = np.clip(lz, 0, p.d - 1)
        ph = p.heights[lzc, lxc]
        a = np.where(ok, p.alpha[lzc, lxc], 0) / 255.0
        h = h + (ph - h) * a

    if abysses:
        h = abyss_apply(cfg, abysses, h, cx, cz)

    for lake in lakes:
        # só os pontos da caixa do lago, e a distância só nos de dentro e até onde a fundura ainda muda
        bx0, bz0, bx1, bz1 = lake.bbox()
        perto = np.nonzero((cx >= bx0) & (cx <= bx1) & (cz >= bz0) & (cz <= bz1))
        px, pz = cx[perto], cz[perto]
        dentro = point_in_polygon(px, pz, lake.polygon)
        if not dentro.any():
            continue
        perto = tuple(i[dentro] for i in perto)
        e = _ate_a_margem(px[dentro], pz[dentro], lake.polygon, 2.0 * max(lake.depth - 1.0, 0.0) + 1.0)
        dep = np.minimum(lake.depth, 1.0 + e / 2.0)
        h[perto] = np.minimum(h[perto], lake.level - dep + 1.0)

    for river in rivers:
        d, seg, _ = polyline_nearest(cx, cz, river.xz())
        levels = np.array([p[1] for p in river.points], dtype=np.float64)
        L = levels[seg]
        hw = river.width / 2.0
        bed = L - river.depth * (1.0 - (d / hw) ** 2) + 1.0
        bank = L + (d - hw) + 1.0
        h = np.where(d < hw, np.minimum(h, bed), np.where(d < hw + RIVER_BANK, np.minimum(h, bank), h))

    for pad in pads:
        x0, z0, x1, z1 = pad.box
        dx = np.maximum(np.maximum(x0 - cx, 0.0), cx - (x1 + 1))
        dz = np.maximum(np.maximum(z0 - cz, 0.0), cz - (z1 + 1))
        dd = np.hypot(dx, dz)
        target = pad.y + 1.0
        t = np.where(dd <= 0.0, 1.0, smoothstep(1.0 - dd / max(pad.blend, 1e-9)))
        h = h + (target - h) * t

    if roads:
        for road in road_list:
            hw = road.width / 2.0
            reach = hw + ROAD_SHOULDER
            for i in range(len(road.points) - 1):
                if road.kinds[i] != "ground":
                    continue
                (ax, ay, az), (bx, by, bz) = road.points[i], road.points[i + 1]
                if (min(ax, bx) - reach > box[2] or max(ax, bx) + reach < box[0]
                        or min(az, bz) - reach > box[3] or max(az, bz) + reach < box[1]):
                    continue
                d, t = seg_dist(cx, cz, ax, az, bx, bz)
                y = ay + (by - ay) * t
                ry = np.floor(y + 0.5) + 1.0
                blend = np.where(d <= hw, 1.0, smoothstep(1.0 - (d - hw) / ROAD_SHOULDER))
                blend = np.where(d < reach, blend, 0.0)
                h = h + (ry - h) * blend

    return h


def biome_index(cfg: WorldConfig, rasters: Rasters, x, z):
    """Índice de bioma na coluna (x, z) inteiros, com a borda deslocada pelo ruído."""
    x = np.asarray(x, dtype=np.int64)
    z = np.asarray(z, dtype=np.int64)
    fx = x.astype(np.float64)
    fz = z.astype(np.float64)
    if cfg.warp_amp > 0 and cfg.warp.octaves > 0:
        w = cfg.warp
        dx = cfg.warp_amp * fbm(fx, fz, w.seed, w.wavelength, w.octaves, w.gain)
        dz = cfg.warp_amp * fbm(fx, fz, cfg.warp_z_seed(), w.wavelength, w.octaves, w.gain)
        fx = fx + dx
        fz = fz + dz
    px = np.floor((fx - cfg.min_x) / RASTER_SCALE).astype(np.int64)
    pz = np.floor((fz - cfg.min_z) / RASTER_SCALE).astype(np.int64)
    rows, cols = rasters.biome.shape
    ok = (px >= 0) & (pz >= 0) & (px < cols) & (pz < rows)
    return np.where(ok, rasters.biome[np.clip(pz, 0, rows - 1), np.clip(px, 0, cols - 1)].astype(np.int64), -1)


def slope(height_fn, x, z):
    """Inclinação em blocos por bloco: max(|h(x+1)-h(x-1)|, |h(z+1)-h(z-1)|) / 2. Mesma regra do Java."""
    x = np.asarray(x, dtype=np.int64)
    z = np.asarray(z, dtype=np.int64)
    sx = np.abs(height_fn(x + 1, z) - height_fn(x - 1, z))
    sz = np.abs(height_fn(x, z + 1) - height_fn(x, z - 1))
    return np.maximum(sx, sz) / 2.0
