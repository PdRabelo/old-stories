"""Os dois laços por pixel do olho, compilados pelo Numba: o pintor da região e o rasterizador das fotos.

Só entra aqui o que foi medido como gargalo e é laço por pixel. O resto da mesa é numpy: lá o ganho veio de mudar a conta, não
a linguagem (docs/LUGAR_METODO.md, seção do tempo). O primeiro uso numa máquina compila (alguns segundos) e guarda em __pycache__.
"""

from __future__ import annotations

import numpy as np

try:
    from numba import njit, prange
except ImportError as exc:
    raise ImportError("falta o numba: rode 'pip install -e .' dentro de worldgen/") from exc


@njit(parallel=True, cache=True)
def pintar_faixa(img, zb, u, v, sp, mult, chave, cor, alfa, tiras):
    """Sprites na faixa `img`. Ganha o pixel a maior `chave`; no empate, o pixel de sprite mais abaixo e à direita; depois, o
    último da lista. Cada tira vertical é de uma linha de execução, então não há disputa."""
    H, W = zb.shape
    SH, SW = alfa.shape[1], alfa.shape[2]
    for t in prange(tiras):
        x0, x1 = W * t // tiras, W * (t + 1) // tiras
        for i in range(len(u)):
            ui = u[i]
            if ui + SW <= x0 or ui >= x1:
                continue
            s, m, base = sp[i], mult[i], np.int64(chave[i]) * 1024
            for dy in range(max(0, -v[i]), min(SH, H - v[i])):
                y = v[i] + dy
                for dx in range(max(0, x0 - ui), min(SW, x1 - ui)):
                    if not alfa[s, dy, dx]:
                        continue
                    k, x = base + dy * SW + dx, ui + dx
                    if k < zb[y, x]:
                        continue
                    zb[y, x] = k
                    for c in range(3):
                        if m == 1.0:
                            img[y, x, c] = cor[s, dy, dx, c]
                        else:
                            img[y, x, c] = np.uint8(min(max(np.float32(cor[s, dy, dx, c]) * m, np.float32(0)), np.float32(255)))


@njit(inline="always")
def _trecho(A, B, C, t, y, W):
    """Os x da linha y que caem dentro do triângulo t."""
    lo, hi = 0.0, W - 1.0
    for k in range(3):
        a, r = A[t, k], -1e-5 - B[t, k] * y - C[t, k]
        if abs(a) < 1e-12:
            if r > 0:
                hi = -1.0
        elif a > 0:
            lo = max(lo, np.ceil(r / a))
        else:
            hi = min(hi, np.floor(r / a))
    return int(lo), int(hi)


@njit(inline="always")
def _texel(A, B, C, w, UV, tex, t, x, y):
    """(pesos dos 3 cantos corrigidos pela perspectiva, índice do texel)."""
    q = t // 2
    i1, i2 = (1, 2) if t % 2 == 0 else (2, 3)
    p0 = (A[t, 0] * x + B[t, 0] * y + C[t, 0]) * w[q, 0]
    p1 = (A[t, 1] * x + B[t, 1] * y + C[t, 1]) * w[q, i1]
    p2 = (A[t, 2] * x + B[t, 2] * y + C[t, 2]) * w[q, i2]
    s = p0 + p1 + p2
    p0, p1, p2 = p0 / s, p1 / s, p2 / s
    u = p0 * UV[q, 0, 0] + p1 * UV[q, i1, 0] + p2 * UV[q, i2, 0]
    v = p0 * UV[q, 0, 1] + p1 * UV[q, i1, 1] + p2 * UV[q, i2, 1]
    th, tw = tex[q, 1], tex[q, 2]
    iu = int(min(max(np.floor(u - 1e-4), 0), tw - 1))
    iv = int(min(max(np.floor(v - 1e-4), 0), th - 1))
    return p0, p1, p2, tex[q, 0] + iv * tw + iu


@njit(parallel=True, cache=True)
def rasterizar(img, A, B, C, z, y0, y1, w, UV, luz, tex, vazada, texels, opacos, transl, faixas):
    """Pinta `img` [H, W, 3]. `opacos` e `transl` são triângulos: os primeiros em qualquer ordem (o z decide; empate, o de
    número maior, como no jogo), os segundos de trás para a frente. Cada faixa de linhas é de uma linha de execução."""
    H, W = img.shape[0], img.shape[1]
    for f in prange(faixas):
        l0, l1 = H * f // faixas, H * (f + 1) // faixas
        zb = np.full((l1 - l0, W), np.float32(-np.inf), np.float32)
        dono = np.full((l1 - l0, W), -1, np.int32)
        for t in opacos:
            for y in range(max(y0[t], l0), min(y1[t] + 1, l1)):
                lo, hi = _trecho(A, B, C, t, y, W)
                for x in range(lo, hi + 1):
                    d = np.float32((A[t, 0] * x + B[t, 0] * y + C[t, 0]) * z[t, 0] + (A[t, 1] * x + B[t, 1] * y + C[t, 1]) * z[t, 1]
                                   + (A[t, 2] * x + B[t, 2] * y + C[t, 2]) * z[t, 2])
                    a = zb[y - l0, x]
                    if d < a or (d == a and t < dono[y - l0, x]):
                        continue
                    if vazada[t // 2] and not texels[_texel(A, B, C, w, UV, tex, t, x, y)[3], 3] > 0.1:
                        continue
                    zb[y - l0, x], dono[y - l0, x] = d, t
        for y in range(l0, l1):
            for x in range(W):
                t = dono[y - l0, x]
                if t >= 0:
                    p0, p1, p2, k = _texel(A, B, C, w, UV, tex, t, x, y)
                    q, i1, i2 = t // 2, 1 + t % 2, 2 + t % 2
                    for c in range(3):
                        img[y, x, c] = texels[k, c] * (p0 * luz[q, 0, c] + p1 * luz[q, i1, c] + p2 * luz[q, i2, c])
        for t in transl:
            for y in range(max(y0[t], l0), min(y1[t] + 1, l1)):
                lo, hi = _trecho(A, B, C, t, y, W)
                for x in range(lo, hi + 1):
                    d = np.float32((A[t, 0] * x + B[t, 0] * y + C[t, 0]) * z[t, 0] + (A[t, 1] * x + B[t, 1] * y + C[t, 1]) * z[t, 1]
                                   + (A[t, 2] * x + B[t, 2] * y + C[t, 2]) * z[t, 2])
                    if not d > zb[y - l0, x]:
                        continue
                    p0, p1, p2, k = _texel(A, B, C, w, UV, tex, t, x, y)
                    alfa = texels[k, 3]
                    if not alfa > 0.004:
                        continue
                    q, i1, i2 = t // 2, 1 + t % 2, 2 + t % 2
                    for c in range(3):
                        tom = texels[k, c] * (p0 * luz[q, 0, c] + p1 * luz[q, i1, c] + p2 * luz[q, i2, c])
                        img[y, x, c] = img[y, x, c] * (1 - alfa) + tom * alfa
