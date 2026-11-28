"""Campos sobre uma grade regular: distância a linha e a polígono, dentro de polígono, janelas.

Sem scipy: cada segmento só olha a janela de amostras ao alcance dele, então o custo é proporcional ao
comprimento da linha vezes o alcance, não ao tamanho da grade.

Grade = duas listas 1-D de coordenadas locais (xs crescente, zs crescente); os campos são [z, x].
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np

from osw.core.noise import fbm as _fbm

# fbm do osw fica em ~[-0.3, 0.3] com 4 oitavas: este fator leva o desvio típico para ~0.33
FBM_NORM = 3.0


@dataclass(frozen=True)
class Grade:
    xs: np.ndarray       # coordenadas locais das amostras em x (crescente)
    zs: np.ndarray       # idem em z

    @staticmethod
    def blocos(x0: int, z0: int, w: int, d: int) -> "Grade":
        """Centros das colunas (x + 0.5) de um retângulo em blocos."""
        return Grade(np.arange(x0, x0 + w, dtype=np.float64) + 0.5,
                     np.arange(z0, z0 + d, dtype=np.float64) + 0.5)

    @staticmethod
    def pixels(x0: float, z0: float, passo: float, nx: int, nz: int) -> "Grade":
        return Grade(x0 + np.arange(nx) * passo, z0 + np.arange(nz) * passo)

    @property
    def forma(self):
        return len(self.zs), len(self.xs)

    @property
    def passo(self) -> float:
        return float(self.xs[1] - self.xs[0]) if len(self.xs) > 1 else 1.0

    def janela(self, x0, z0, x1, z1):
        """Fatias (sz, sx) das amostras dentro da caixa [x0, x1] x [z0, z1]; None se vazia."""
        i0, i1 = np.searchsorted(self.xs, x0, "left"), np.searchsorted(self.xs, x1, "right")
        j0, j1 = np.searchsorted(self.zs, z0, "left"), np.searchsorted(self.zs, z1, "right")
        if i0 >= i1 or j0 >= j1:
            return None
        return slice(j0, j1), slice(i0, i1)

    def malha(self, sl=None):
        if sl is None:
            return np.meshgrid(self.xs, self.zs)
        return np.meshgrid(self.xs[sl[1]], self.zs[sl[0]])


def fbm(X, Z, semente: int, comprimento: float, oitavas: int = 4, ganho: float = 0.5):
    """fbm normalizado: desvio típico ~0.33, quase sempre em [-1, 1]."""
    return np.clip(_fbm(X, Z, semente, comprimento, oitavas, ganho) * FBM_NORM, -1.5, 1.5)


def dist_linha(g: Grade, pts, alcance: float, fechada: bool = False):
    """Distância de cada amostra à polilinha, até `alcance` (além: inf), e a posição s = i + t do ponto
    mais próximo na linha (índice do segmento + fração). Empate: o primeiro segmento."""
    pts = np.asarray(pts, dtype=np.float64)
    if fechada:
        pts = np.vstack([pts, pts[:1]])
    d = np.full(g.forma, np.inf)
    s = np.zeros(g.forma)
    # segmentos agrupados de 8 em 8: uma janela por grupo (menos chamadas numpy)
    n = len(pts) - 1
    for k0 in range(0, n, 8):
        grupo = pts[k0:min(k0 + 9, n + 1)]
        bx0, bz0 = grupo[:, 0].min() - alcance, grupo[:, 1].min() - alcance
        bx1, bz1 = grupo[:, 0].max() + alcance, grupo[:, 1].max() + alcance
        sl = g.janela(bx0, bz0, bx1, bz1)
        if sl is None:
            continue
        X, Z = g.malha(sl)
        dw, sw = d[sl], s[sl]
        for k in range(len(grupo) - 1):
            ax, az = grupo[k]
            cx, cz = grupo[k + 1]
            dx, dz = cx - ax, cz - az
            ll = dx * dx + dz * dz
            t = np.zeros_like(X) if ll == 0 else np.clip(((X - ax) * dx + (Z - az) * dz) / ll, 0.0, 1.0)
            dd = np.hypot(X - (ax + t * dx), Z - (az + t * dz))
            m = (dd < dw) & (dd <= alcance)
            dw[m] = dd[m]
            sw[m] = (k0 + k) + t[m]
        d[sl], s[sl] = dw, sw
    return d, s


def dentro(g: Grade, poli) -> np.ndarray:
    """Amostras dentro do polígono (par-ímpar, mesma regra do Geom.pointInPolygon do Java)."""
    poli = np.asarray(poli, dtype=np.float64)
    out = np.zeros(g.forma, dtype=bool)
    n = len(poli)
    for k in range(n):
        x1, z1 = poli[k]
        x2, z2 = poli[(k + 1) % n]
        if z1 == z2:
            continue
        j0 = np.searchsorted(g.zs, min(z1, z2), "left")
        j1 = np.searchsorted(g.zs, max(z1, z2), "right")
        if j0 >= j1:
            continue
        zz = g.zs[j0:j1]
        cond = (z1 > zz) != (z2 > zz)
        xc = x1 + (zz - z1) * (x2 - x1) / (z2 - z1)
        hit = cond[:, None] & (g.xs[None, :] < xc[:, None])
        out[j0:j1] ^= hit
    return out


def dist_poligono(g: Grade, poli, alcance: float):
    """Distância com sinal à borda do polígono: positiva dentro, negativa fora; |d| limitado a `alcance`."""
    d, _ = dist_linha(g, poli, alcance, fechada=True)
    d = np.minimum(d, alcance)
    return np.where(dentro(g, poli), d, -d)


def suavizar_linha(pts, passo: float = 1.0, fechada: bool = False) -> np.ndarray:
    """Catmull-Rom centrípeta pelos pontos de controle, reamostrada a ~`passo` blocos."""
    p = np.asarray(pts, dtype=np.float64)
    if len(p) < 2:
        return p
    if fechada:
        ext = np.vstack([p[-1:], p, p[:2]])
    else:
        ext = np.vstack([2 * p[0] - p[1], p, 2 * p[-1] - p[-2]])
    out = []
    segs = len(ext) - 3
    for i in range(segs):
        p0, p1, p2, p3 = ext[i], ext[i + 1], ext[i + 2], ext[i + 3]
        n = max(int(np.ceil(np.hypot(*(p2 - p1)) / passo)), 1)
        t = np.arange(n) / n
        t2, t3 = t * t, t * t * t
        c = (0.5 * ((2 * p1)[None, :] + (-p0 + p2)[None, :] * t[:, None]
                    + (2 * p0 - 5 * p1 + 4 * p2 - p3)[None, :] * t2[:, None]
                    + (-p0 + 3 * p1 - 3 * p2 + p3)[None, :] * t3[:, None]))
        out.append(c)
    if not fechada:
        out.append(p[-1:])
    return np.vstack(out)


def reamostrar(pts, passo: float = 1.0) -> np.ndarray:
    """Pontos a distância ~constante ao longo da polilinha."""
    p = np.asarray(pts, dtype=np.float64)
    seg = np.hypot(*np.diff(p, axis=0).T)
    acc = np.concatenate([[0.0], np.cumsum(seg)])
    alvo = np.arange(0.0, acc[-1], passo)
    if len(alvo) == 0 or alvo[-1] < acc[-1]:
        alvo = np.append(alvo, acc[-1])
    return np.column_stack([np.interp(alvo, acc, p[:, 0]), np.interp(alvo, acc, p[:, 1])])


def normais(pts) -> np.ndarray:
    """Normal unitária (esquerda da direção) em cada ponto da polilinha."""
    p = np.asarray(pts, dtype=np.float64)
    t = np.gradient(p, axis=0)
    t /= np.maximum(np.hypot(t[:, 0], t[:, 1]), 1e-9)[:, None]
    return np.column_stack([t[:, 1], -t[:, 0]])


def blur(a: np.ndarray, r: int) -> np.ndarray:
    """Média móvel separável (2 passadas), borda replicada."""
    from osw.biomes import box_blur
    return box_blur(a, int(r))


def suave(t):
    t = np.clip(t, 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)
