"""Erosão simples e drenagem, numa grade grossa (célula de N blocos), só na ferramenta.

1. Reduz o raster de altura para a célula da erosão (média).
2. Roteamento: priority-flood (enche as depressões com uma rampa mínima) e cada célula escoa para a
   vizinha mais baixa (D8). Área de drenagem acumulada de montante para jusante.
3. Erosão fluvial (stream power): h -= K * A^m * S^n * dt, sem nunca ficar abaixo da célula de destino;
   o roteamento é refeito algumas vezes. Depois, erosão térmica (desmorona encostas acima do talude).
4. A diferença (erodido - original) volta para o raster de 16 blocos por interpolação bilinear.

Os rios automáticos saem do roteamento final: células com área acima do limite viram rio, traçado da
nascente até o mar, um lago ou outro rio.
"""

from __future__ import annotations

import heapq
from dataclasses import dataclass

import numpy as np

from ..core.geom import sample_bilinear

# vizinhos D8: (di, dj, distância)
_NB = [(-1, -1, 2 ** 0.5), (-1, 0, 1.0), (-1, 1, 2 ** 0.5), (0, -1, 1.0), (0, 1, 1.0),
       (1, -1, 2 ** 0.5), (1, 0, 1.0), (1, 1, 2 ** 0.5)]


@dataclass
class Drainage:
    cell: int                 # blocos por célula
    origin: tuple[float, float]   # mundo (x, z) do centro da célula (0, 0)
    filled: np.ndarray        # altura com depressões cheias (chão)
    recv: np.ndarray          # índice linear da célula de destino, -1 = saída (mar/borda)
    area: np.ndarray          # área drenada em blocos²
    order: np.ndarray         # índices de jusante para montante

    def world(self, idx):
        rows, cols = self.filled.shape
        i, j = np.divmod(idx, cols)
        return self.origin[0] + j * self.cell, self.origin[1] + i * self.cell


def downsample(h, f):
    rows, cols = h.shape
    r, c = rows // f, cols // f
    return h[:r * f, :c * f].reshape(r, f, c, f).mean(axis=(1, 3))


def route(h, sea_level):
    """Priority-flood com epsilon. Saídas: borda da grade e células abaixo do mar."""
    rows, cols = h.shape
    n = rows * cols
    flat = h.ravel()
    filled = flat.copy()
    recv = np.full(n, -1, dtype=np.int64)
    done = np.zeros(n, dtype=bool)
    heap = []
    border = np.zeros((rows, cols), dtype=bool)
    border[0, :] = border[-1, :] = border[:, 0] = border[:, -1] = True
    seeds = np.flatnonzero(border.ravel() | (flat < sea_level))
    for k in seeds:
        heapq.heappush(heap, (float(filled[k]), int(k)))
        done[k] = True
    eps = 1e-3
    order = []
    while heap:
        hv, k = heapq.heappop(heap)
        order.append(k)
        i, j = divmod(k, cols)
        for di, dj, _ in _NB:
            ii, jj = i + di, j + dj
            if ii < 0 or jj < 0 or ii >= rows or jj >= cols:
                continue
            q = ii * cols + jj
            if done[q]:
                continue
            done[q] = True
            if filled[q] <= hv:
                filled[q] = hv + eps
            recv[q] = k
            heapq.heappush(heap, (float(filled[q]), q))
    return filled.reshape(rows, cols), recv, np.array(order, dtype=np.int64)


def accumulate(recv, order, cell_area):
    a = np.full(len(recv), float(cell_area))
    r = recv
    for k in order[::-1]:
        t = r[k]
        if t >= 0:
            a[t] += a[k]
    return a


def _step_dist(recv, cols):
    idx = np.arange(len(recv))
    i, j = np.divmod(idx, cols)
    ri, rj = np.divmod(np.where(recv >= 0, recv, idx), cols)
    return np.where((ri != i) & (rj != j), 2 ** 0.5, 1.0)


def erode(h16, sea_level, params) -> tuple[np.ndarray, Drainage]:
    """h16: chão no raster de 16 blocos (float). Devolve o chão erodido e a drenagem final."""
    cell = int(params.get("cell", 32))
    f = max(cell // 16, 1)
    cell = f * 16
    H0 = downsample(h16, f)
    H = H0.copy()
    rows, cols = H.shape
    iters = int(params.get("iterations", 30))
    reroute = max(int(params.get("reroute", 3)), 1)
    K = float(params.get("k", 2e-4))
    m = float(params.get("m", 0.5))
    nexp = float(params.get("n", 1.0))
    dt = float(params.get("dt", 1.0))
    land = H0 > sea_level
    every = max(iters // reroute, 1)
    dist = None
    for it in range(iters):
        if it % every == 0:
            filled, recv, order = route(H, sea_level)
            area = accumulate(recv, order, cell * cell)
            dist = _step_dist(recv, cols) * cell
        flat = H.ravel()
        tgt = np.where(recv >= 0, flat[np.where(recv >= 0, recv, 0)], flat)
        s = np.clip((flat - tgt) / dist, 0.0, None)
        e = K * area ** m * s ** nexp * dt
        new = np.maximum(flat - e, np.minimum(flat, tgt + 1e-3))
        H = np.where(land, new.reshape(rows, cols), H)

    thermal = params.get("thermal", {})
    talus = float(thermal.get("talus", 1.2)) * cell   # desnível máximo entre células vizinhas
    for _ in range(int(thermal.get("iterations", 0))):
        for di, dj in ((0, 1), (1, 0)):
            a = H[: rows - di, : cols - dj]
            b = H[di:, dj:]
            diff = a - b
            move = np.where(np.abs(diff) > talus, (np.abs(diff) - talus) * 0.25 * np.sign(diff), 0.0)
            mask = land[: rows - di, : cols - dj] & land[di:, dj:]
            move = np.where(mask, move, 0.0)
            H[: rows - di, : cols - dj] -= move
            H[di:, dj:] += move

    filled, recv, order = route(H, sea_level)
    area = accumulate(recv, order, cell * cell)

    # volta para 16 blocos: interpolação da diferença (centro de célula grossa -> pixels)
    delta = H - H0
    r16, c16 = h16.shape
    jj = (np.arange(c16) + 0.5) / f - 0.5
    ii = (np.arange(r16) + 0.5) / f - 0.5
    GX, GZ = np.meshgrid(jj, ii)
    up = sample_bilinear(delta, np.clip(GX, 0, cols - 1), np.clip(GZ, 0, rows - 1), outside=0.0)
    out = h16 + np.where(h16 > sea_level, up, 0.0)
    return out, Drainage(cell=cell, origin=(0.0, 0.0), filled=filled, recv=recv, area=area, order=order)


def river_paths(dr: Drainage, min_area: float, max_rivers, min_cells: int = 6, group=None):
    """Caminhos de rio (listas de índices lineares, de montante para jusante), maiores primeiro.
    Um rio termina no mar, na borda ou ao encontrar um rio já traçado (afluente).

    max_rivers: número, ou {grupo: número, "*": número} com group(índice da nascente) -> grupo (W7: cota
    por terra, para os rios de uma terra nova não tirarem a vaga dos rios do núcleo)."""
    big = dr.area >= min_area
    rows, cols = dr.filled.shape
    has_big_parent = np.zeros(len(dr.recv), dtype=bool)
    valid = (dr.recv >= 0) & big
    has_big_parent[dr.recv[valid]] = True
    heads = np.flatnonzero(big & ~has_big_parent)
    # nascentes que produzem rios mais longos primeiro: ordena pela área no ponto onde o rio termina
    paths = []
    for hd in heads:
        path = [int(hd)]
        k = int(hd)
        while dr.recv[k] >= 0:
            k = int(dr.recv[k])
            path.append(k)
        paths.append(path)
    paths.sort(key=lambda p: -dr.area[p[-1]] * len(p))
    claimed = set()
    out = []
    budget = max_rivers if isinstance(max_rivers, dict) else None
    used: dict = {}
    for p in paths:
        key = None
        if budget is not None:
            key = group(p[0]) if group is not None else "*"
            cap = int(budget.get(key, budget.get("*", 0)))
            if used.get(key, 0) >= cap:
                continue
        cut = []
        for k in p:
            cut.append(k)
            if k in claimed:
                break
        if len(cut) < min_cells:
            continue
        claimed.update(cut[:-1] if cut[-1] in claimed else cut)
        out.append(cut)
        if budget is not None:
            used[key] = used.get(key, 0) + 1
        elif len(out) >= max_rivers:
            break
    return out
