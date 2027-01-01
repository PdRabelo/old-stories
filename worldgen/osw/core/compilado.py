"""As buscas em grade do osw (A* da estrada, escoamento da água), compiladas pelo Numba.

São laços de fila de prioridade, célula a célula: o numpy não ajuda e o Python puro gastava um minuto do continente. As contas são as
mesmas, na mesma ordem, e o resultado é igual bit a bit (o pacote não muda). Os laços por pixel do olho ficam em mesa/compilado.py.
"""

from __future__ import annotations

import heapq
import math

import numpy as np

try:
    from numba import njit
except ImportError as exc:
    raise ImportError("falta o numba: rode 'pip install -e .' dentro de worldgen/") from exc


@njit(cache=True)
def astar(g, custo, fechado, mult, rio, passos, comprimento, cel, max_slope, ponte, minimo, de, ate):
    """Pai de cada célula (índice corrido, −1 sem pai). `passos` é (dj, di); `comprimento`, o tamanho de cada passo em blocos."""
    nz, nx = g.shape
    best = np.full(nz * nx, 1e30)
    pai = np.full(nz * nx, -1, np.int64)
    visto = np.zeros(nz * nx, np.bool_)
    best[de] = 0.0
    gi, gj = ate // nx, ate % nx
    heap = [(0.0, de)]
    while heap:
        _, cur = heapq.heappop(heap)
        if cur == ate:
            break
        if visto[cur]:
            continue
        visto[cur] = True
        ci, cj = cur // nx, cur % nx
        bc = best[cur]
        for k in range(len(passos)):
            ni, nj = ci + passos[k, 1], cj + passos[k, 0]
            if ni < 0 or nj < 0 or ni >= nz or nj >= nx or fechado[ni, nj]:
                continue
            dist = comprimento[k]
            slope = abs(g[ni, nj] - g[ci, cj]) / dist
            r = slope / max_slope
            pen = 1.0 + 6.0 * (r * r)
            if slope > 2.5 * max_slope:
                pen *= 12.0
            step = dist * 0.5 * (custo[ci, cj] + custo[ni, nj]) * pen * mult[ni, nj]
            if rio[ni, nj] and not rio[ci, cj]:
                step += ponte * cel
            nb = bc + step
            n = ni * nx + nj
            if nb < best[n]:
                best[n] = nb
                pai[n] = cur
                h = math.sqrt(float((ni - gi) ** 2 + (nj - gj) ** 2)) * cel * minimo
                heapq.heappush(heap, (nb + h, n))
    return pai


@njit(cache=True)
def escoar(flat, sementes, rows, cols, viz, eps):
    """Priority-flood com epsilon: (chão preenchido, para onde cada célula escoa, ordem de visita)."""
    n = rows * cols
    filled = flat.copy()
    recv = np.full(n, -1, np.int64)
    done = np.zeros(n, np.bool_)
    order = np.empty(n, np.int64)
    m = 0
    heap = [(0.0, np.int64(0))]
    heap.pop()
    for k in sementes:
        heapq.heappush(heap, (filled[k], k))
        done[k] = True
    while heap:
        hv, k = heapq.heappop(heap)
        order[m] = k
        m += 1
        i, j = k // cols, k % cols
        for a in range(len(viz)):
            ii, jj = i + viz[a, 0], j + viz[a, 1]
            if ii < 0 or jj < 0 or ii >= rows or jj >= cols:
                continue
            q = ii * cols + jj
            if done[q]:
                continue
            done[q] = True
            if filled[q] <= hv:
                filled[q] = hv + eps
            recv[q] = k
            heapq.heappush(heap, (filled[q], q))
    return filled, recv, order[:m]


@njit(cache=True)
def somar_rio_abaixo(recv, order, area):
    a = np.full(len(recv), area)
    for i in range(len(order) - 1, -1, -1):
        k = order[i]
        if recv[k] >= 0:
            a[recv[k]] += a[k]
    return a
