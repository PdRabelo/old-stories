"""Geometria vetorizada (numpy). Mesmas fórmulas do Java em com.oldstories.worldgen.Geom."""

from __future__ import annotations

import numpy as np


def smoothstep(t):
    t = np.clip(t, 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)


def seg_dist(px, pz, ax, az, bx, bz):
    """Distância de cada ponto ao segmento AB e o parâmetro t (0..1) da projeção."""
    dx, dz = bx - ax, bz - az
    ll = dx * dx + dz * dz
    if ll == 0:
        t = np.zeros_like(px, dtype=np.float64)
    else:
        t = np.clip(((px - ax) * dx + (pz - az) * dz) / ll, 0.0, 1.0)
    qx, qz = ax + t * dx, az + t * dz
    return np.hypot(px - qx, pz - qz), t


def polyline_nearest(px, pz, pts):
    """Para cada ponto: menor distância à polilinha, índice do segmento e t.

    Empate: vence o primeiro segmento (mesma regra do Java)."""
    best = np.full(np.shape(px), np.inf)
    seg = np.zeros(np.shape(px), dtype=np.int64)
    tt = np.zeros(np.shape(px))
    for i in range(len(pts) - 1):
        d, t = seg_dist(px, pz, pts[i][0], pts[i][1], pts[i + 1][0], pts[i + 1][1])
        better = d < best
        best = np.where(better, d, best)
        seg = np.where(better, i, seg)
        tt = np.where(better, t, tt)
    return best, seg, tt


def point_in_polygon(px, pz, poly):
    inside = np.zeros(np.shape(px), dtype=bool)
    n = len(poly)
    for i in range(n):
        x1, z1 = poly[i]
        x2, z2 = poly[(i + 1) % n]
        if z1 == z2:
            continue
        cond = (z1 > pz) != (z2 > pz)
        xcross = x1 + (pz - z1) * (x2 - x1) / (z2 - z1)
        inside ^= cond & (px < xcross)
    return inside


def polygon_edge_dist(px, pz, poly):
    closed = list(poly) + [poly[0]]
    d, _, _ = polyline_nearest(px, pz, closed)
    return d


def catmull_rom(p0, p1, p2, p3, t):
    return 0.5 * ((2.0 * p1) + (-p0 + p2) * t + (2.0 * p0 - 5.0 * p1 + 4.0 * p2 - p3) * t * t
                  + (-p0 + 3.0 * p1 - 3.0 * p2 + p3) * t * t * t)


def sample_bicubic(grid, gx, gz, outside):
    """Catmull-Rom 2D. grid[z, x] (float); gx, gz em pixels. Fora da grade vale `outside`."""
    gx = np.asarray(gx, dtype=np.float64)
    gz = np.asarray(gz, dtype=np.float64)
    ix = np.floor(gx).astype(np.int64)
    iz = np.floor(gz).astype(np.int64)
    tx = gx - ix
    tz = gz - iz
    h, w = grid.shape

    def at(zz, xx):
        ok = (zz >= 0) & (zz < h) & (xx >= 0) & (xx < w)
        v = grid[np.clip(zz, 0, h - 1), np.clip(xx, 0, w - 1)]
        return np.where(ok, v, outside)

    rows = []
    for dz in (-1, 0, 1, 2):
        z = iz + dz
        rows.append(catmull_rom(at(z, ix - 1), at(z, ix), at(z, ix + 1), at(z, ix + 2), tx))
    return catmull_rom(rows[0], rows[1], rows[2], rows[3], tz)


def sample_bilinear(grid, gx, gz, outside):
    """Bilinear com pixel j no canto (mesma convenção do raster de altura). Fora da grade vale `outside`.
    Mesma ordem de contas do Java (TerrainModel.bilinear)."""
    h, w = grid.shape
    gx = np.asarray(gx, dtype=np.float64)
    gz = np.asarray(gz, dtype=np.float64)
    fx0 = np.floor(gx)
    fz0 = np.floor(gz)
    ix = fx0.astype(np.int64)
    iz = fz0.astype(np.int64)
    tx = gx - fx0
    tz = gz - fz0

    def at(zz, xx):                 # converte só o que leu: a grade do mundo inteiro é grande
        ok = (zz >= 0) & (zz < h) & (xx >= 0) & (xx < w)
        return np.where(ok, grid[np.clip(zz, 0, h - 1), np.clip(xx, 0, w - 1)].astype(np.float64), outside)

    a00, a10 = at(iz, ix), at(iz, ix + 1)
    a01, a11 = at(iz + 1, ix), at(iz + 1, ix + 1)
    a = a00 + (a10 - a00) * tx
    b = a01 + (a11 - a01) * tx
    return a + (b - a) * tz


def bbox_overlaps(a, b):
    """Caixas (x0, z0, x1, z1) com x1/z1 exclusivos ou inclusivos, tanto faz para culling com margem."""
    return a[2] >= b[0] and a[0] <= b[2] and a[3] >= b[1] and a[1] <= b[3]
