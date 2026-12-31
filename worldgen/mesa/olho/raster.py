"""Câmeras e rasterizador do olho (numpy, por quad): z-buffer, recorte por alfa (cutout), translúcido de trás
para a frente, interpolação correta em perspectiva e superamostragem por média de caixa (local, então
ladrilhos emendam sem costura)."""

from __future__ import annotations

import math

import numpy as np
from PIL import Image

CEU_DIA = np.array([0.62, 0.74, 0.88])
CEU_NOITE = np.array([0.04, 0.05, 0.09])


class Orto:
    """Ortográfica. yaw 0 = câmera ao sul olhando para o norte; 45 = sudeste. pitch = ângulo acima do horizonte.
    `escala` = px de tela por bloco. `ancora` = ponto do mundo no px (0, 0) da imagem (ladrilhos)."""

    def __init__(self, yaw=45.0, pitch=30.0, escala=16.0, tamanho=(512, 512), ancora=None, centro=(0, 0, 0)):
        self.yaw, self.pitch, self.escala, self.tamanho = yaw, pitch, escala, tamanho
        a, p = math.radians(yaw), math.radians(pitch)
        cam = np.array([math.sin(a) * math.cos(p), math.sin(p), math.cos(a) * math.cos(p)])
        f = -cam
        r = np.cross(f, [0.0, 1.0, 0.0])
        r /= np.linalg.norm(r)
        u = np.cross(r, f)
        self.R = np.stack([r, u, cam])
        self.centro = np.asarray(centro, float)
        self.desloc = None
        if ancora is not None:                      # px (0, 0) fixo num ponto do mundo
            self.desloc = np.asarray(ancora, float)

    def projeta(self, P):
        q = P @ self.R.T
        if self.desloc is not None:
            sx = q[:, 0] * self.escala - self.desloc[0]
            sy = -q[:, 1] * self.escala - self.desloc[1]
        else:
            c = self.centro @ self.R.T
            W, H = self.tamanho
            sx = W / 2 + (q[:, 0] - c[0]) * self.escala
            sy = H / 2 - (q[:, 1] - c[1]) * self.escala
        return np.c_[sx, sy, q[:, 2]], np.ones(len(P))

    def tela(self, P):
        """px de tela sem âncora (para achar o retângulo de um ladrilho)."""
        q = P @ self.R.T
        return np.c_[q[:, 0] * self.escala, -q[:, 1] * self.escala]

    def vezes(self, k):
        c = Orto(self.yaw, self.pitch, self.escala * k, (self.tamanho[0] * k, self.tamanho[1] * k),
                 None, self.centro)
        if self.desloc is not None:
            c.desloc = self.desloc * k
        return c


class Persp:
    """Perspectiva do jogo: olho e alvo em blocos, FOV vertical (o padrão do jogo é 70)."""

    def __init__(self, olho, alvo, fov=70.0, tamanho=(640, 400)):
        self.olho, self.alvo = np.asarray(olho, float), np.asarray(alvo, float)
        self.fov, self.tamanho = fov, tamanho
        f = self.alvo - self.olho
        f /= np.linalg.norm(f)
        r = np.cross(f, [0.0, 1.0, 0.0])
        r /= np.linalg.norm(r)
        u = np.cross(r, f)
        self.R = np.stack([r, u, f])
        self.fpx = (tamanho[1] / 2) / math.tan(math.radians(fov) / 2)

    def projeta(self, P):
        q = (P - self.olho) @ self.R.T
        z = q[:, 2]
        W, H = self.tamanho
        zs = np.maximum(z, 1e-4)
        w = 1.0 / zs
        S = np.c_[W / 2 + self.fpx * q[:, 0] * w, H / 2 - self.fpx * q[:, 1] * w, w]
        return S, np.where(z < 0.05, -1.0, w)

    def vezes(self, k):
        return Persp(self.olho, self.alvo, self.fov, (self.tamanho[0] * k, self.tamanho[1] * k))


LOTE = 2_000_000                      # fragmentos por vez: ~200 MB no pico


def desenhar(malha, cam, noite=False, ssaa=2, fundo=None, filtro=None):
    """Imagem PIL RGB. filtro(quad) -> bool decide o que entra (corte por andar).

    Os triângulos viram fragmentos em lotes, do mais perto para o mais longe, e o z-buffer guarda só quem ganhou cada
    pixel; a textura e a luz saem no fim, uma vez por pixel. No empate de profundidade (camada pintada por cima da
    outra no mesmo plano) vale o quad que vem depois na malha, como no jogo (LEQUAL)."""
    return pintar(*preparar(malha, cam, noite, ssaa, fundo, filtro))


def preparar(malha, cam, noite=False, ssaa=2, fundo=None, filtro=None):
    """O que `pintar` precisa para uma vista, em vetores: dá para mandar a outro processo (várias vistas de uma vez)."""
    W, H = cam.tamanho
    c2 = cam.vezes(ssaa) if ssaa > 1 else cam
    ceu = (CEU_NOITE if noite else CEU_DIA) if fundo is None else fundo
    quads = malha.quads if filtro is None else [q for q in malha.quads if filtro(q)]
    if quads:
        S, w = c2.projeta(np.concatenate([q.P for q in quads]))
        S, w = S.reshape(-1, 4, 3), w.reshape(-1, 4)
        ve = np.flatnonzero((w >= 0).all(axis=1) & (S[:, :, :2].max(axis=1) >= 0).all(axis=1)
                            & (S[:, :, :2].min(axis=1) <= (W * ssaa, H * ssaa)).all(axis=1))
        quads = [quads[i] for i in ve]
    if not quads:
        return None, ceu, (W, H), ssaa
    onde, texels, n = {}, [], 0
    for q in quads:
        if id(q.tex) not in onde:
            texels.append(q.tex.reshape(-1, 4))
            onde[id(q.tex)] = (n, *q.tex.shape[:2], bool((texels[-1][:, 3] <= 0.1).any()))
            n += len(texels[-1])
    return dict(S=S[ve], w=w[ve], UV=np.array([q.UV for q in quads], float),
                luz=np.array([q.cor_noite if noite else q.cor for q in quads], float),
                texels=np.concatenate(texels), tab=np.array([onde[id(q.tex)] for q in quads]),
                transl=np.array([q.translucido for q in quads])), ceu, (W, H), ssaa


def pintar(vetores, ceu, tamanho, ssaa):
    W, H = tamanho
    W2, H2 = W * ssaa, H * ssaa
    img = np.empty((H2 * W2, 3), np.float32)
    img[:] = ceu
    if vetores is not None:
        cena, transl = _Cena(vetores, (H2, W2)), vetores["transl"]
        zb, dono = np.full(H2 * W2, -np.inf, np.float32), np.full(H2 * W2, -1, np.int32)
        # os de textura cheia primeiro: tapam o que está atrás sem consultar a textura
        for vazada in (False, True):
            quais = np.flatnonzero(~transl & (cena.vazada == vazada))
            quais = quais[np.argsort(-cena.S[quais, :, 2].max(axis=1), kind="stable")]
            for px, z, t in cena.fragmentos(quais):
                m = np.flatnonzero((z > zb[px]) | ((z == zb[px]) & (t > dono[px])))
                px, z, t = px[m], z[m], t[m]
                if vazada and len(px):
                    m = cena.texel(px, t)[1][:, 3] > 0.1
                    px, z, t = px[m], z[m], t[m]
                np.maximum.at(zb, px, z)
                m = z == zb[px]
                px, t = px[m], t[m]
                dono[px] = -1
                np.maximum.at(dono, px, t)
        px = np.flatnonzero(dono >= 0)
        for k in range(0, len(px), LOTE):
            q = px[k:k + LOTE]
            img[q] = cena.cor(q, dono[q])[0]
        quais = np.flatnonzero(transl)
        quais = quais[np.argsort(cena.S[quais, :, 2].mean(axis=1), kind="stable")]
        partes = []
        for px, z, t in cena.fragmentos(quais):
            m = np.flatnonzero(z > zb[px])
            if len(m):
                partes.append((px[m], *cena.cor(px[m], t[m])))
        if partes:
            _misturar(img, *(np.concatenate(c) for c in zip(*partes)))
    img = img.reshape(H2, W2, 3)
    if ssaa > 1:
        img = img.reshape(H, ssaa, W, ssaa, 3).mean(axis=(1, 3))
    return Image.fromarray((np.clip(img, 0, 1) * 255 + 0.5).astype(np.uint8))


class _Cena:
    """Os quads projetados em vetores (o triângulo t é a metade t % 2 do quad t // 2) e as texturas num vetor só."""

    def __init__(self, v, tela):
        S = v["S"]
        self.S, self.w, self.UV, self.luz, self.texels, self.tela = S, v["w"], v["UV"], v["luz"], v["texels"], tela
        self.tex, self.vazada = v["tab"][:, :3], v["tab"][:, 3].astype(bool)
        V = np.array([[0, 1, 2], [0, 2, 3]])
        a, b, c = (S[:, V[:, k]].reshape(-1, 3) for k in range(3))
        den = (b[:, 1] - c[:, 1]) * (a[:, 0] - c[:, 0]) + (c[:, 0] - b[:, 0]) * (a[:, 1] - c[:, 1])
        self.nulo = np.abs(den) < 1e-9
        den = np.where(self.nulo, 1, den)
        # l_k = A_k x + B_k y + C_k no centro do pixel (x, y inteiros)
        A = np.stack([b[:, 1] - c[:, 1], c[:, 1] - a[:, 1]], axis=1) / den[:, None]
        B = np.stack([c[:, 0] - b[:, 0], a[:, 0] - c[:, 0]], axis=1) / den[:, None]
        C = A * (0.5 - c[:, :1]) + B * (0.5 - c[:, 1:2])
        self.A, self.B, self.C = (np.c_[M, k - M.sum(axis=1)] for M, k in ((A, 0), (B, 0), (C, 1)))
        self.z = np.stack([a[:, 2], b[:, 2], c[:, 2]], axis=1)
        ys = np.stack([a[:, 1], b[:, 1], c[:, 1]], axis=1)
        self.y0 = np.maximum(np.floor(ys.min(axis=1)), 0).astype(np.int64)
        self.y1 = np.minimum(np.ceil(ys.max(axis=1)), tela[0] - 1).astype(np.int64)

    def fragmentos(self, quais):
        """(pixel, z, triângulo) em lotes, na ordem dos quads. Cada linha do triângulo já nasce com o trecho certo."""
        W2 = self.tela[1]
        t = (quais[:, None] * 2 + [0, 1]).ravel()
        t = t[~self.nulo[t] & (self.y0[t] <= self.y1[t])]
        n = self.y1[t] - self.y0[t] + 1
        corte = np.r_[0, np.flatnonzero(np.diff(np.cumsum(n) // (LOTE // 8))) + 1, len(t)]
        for i, j in zip(corte[:-1], corte[1:]):
            ti, ni = t[i:j], n[i:j]
            tl = np.repeat(ti, ni)
            y = np.arange(len(tl)) - np.repeat(np.cumsum(ni) - ni, ni) + self.y0[tl]
            lo, hi = np.zeros(len(tl)), np.full(len(tl), W2 - 1.0)
            for k in range(3):                              # onde l_k >= -1e-5 naquela linha
                a, r = self.A[tl, k], -1e-5 - self.B[tl, k] * y - self.C[tl, k]
                reto = np.abs(a) < 1e-12
                x = r / np.where(reto, 1, a)
                lo = np.where(~reto & (a > 0), np.maximum(lo, np.ceil(x)), lo)
                hi = np.where(reto, np.where(r <= 0, hi, -1), np.where(a < 0, np.minimum(hi, np.floor(x)), hi))
            m = np.flatnonzero(lo <= hi)
            tl, y, lo = tl[m], y[m], lo[m].astype(np.int64)
            larg = hi[m].astype(np.int64) - lo + 1
            soma = np.cumsum(larg)
            f = 0
            while f < len(tl):
                g = max(f + 1, int(np.searchsorted(soma, (soma[f - 1] if f else 0) + LOTE, side="right")))
                nl = larg[f:g]
                k = np.repeat(np.arange(f, g), nl)
                x = np.arange(len(k)) - np.repeat(np.cumsum(nl) - nl, nl) + lo[k]
                tt, yy = tl[k], y[k]
                f = g
                yield yy * W2 + x, (self._l(tt, x, yy) * self.z[tt]).sum(axis=1).astype(np.float32), tt.astype(np.int32)

    def _l(self, t, x, y):
        return self.A[t] * x[:, None] + self.B[t] * y[:, None] + self.C[t]

    def texel(self, px, t):
        """(pesos dos 3 cantos corrigidos pela perspectiva, RGBA da textura) de cada fragmento."""
        q = t // 2
        v = np.array([[0, 1, 2], [0, 2, 3]])[t % 2]
        y, x = np.divmod(px, self.tela[1])
        p = self._l(t, x, y) * self.w[q[:, None], v]
        p /= p.sum(axis=1, keepdims=True)
        uv = np.einsum("nk,nkc->nc", p, self.UV[q[:, None], v])
        ini, th, tw = self.tex[q].T
        iu = np.clip(np.floor(uv[:, 0] - 1e-4), 0, tw - 1).astype(np.int64)
        iv = np.clip(np.floor(uv[:, 1] - 1e-4), 0, th - 1).astype(np.int64)
        return p, self.texels[ini + iv * tw + iu]

    def cor(self, px, t):
        p, rgba = self.texel(px, t)
        q = t // 2
        v = np.array([[0, 1, 2], [0, 2, 3]])[t % 2]
        return rgba[:, :3] * np.einsum("nk,nkc->nc", p, self.luz[q[:, None], v]), rgba[:, 3]


def _misturar(img, px, cor, alfa):
    """Translúcidos de trás para a frente. Os fragmentos já vêm em ordem: a camada n de cada pixel entra na volta n."""
    m = alfa > 0.004
    px, cor, alfa = px[m], cor[m], alfa[m][:, None]
    ordem = np.argsort(px, kind="stable")
    px, cor, alfa = px[ordem], cor[ordem], alfa[ordem]
    if not len(px):
        return
    ini = np.flatnonzero(np.r_[True, px[1:] != px[:-1]])
    camada = np.arange(len(px)) - np.repeat(ini, np.diff(np.r_[ini, len(px)]))
    for n in range(camada.max() + 1):
        k = np.flatnonzero(camada == n)
        img[px[k]] = img[px[k]] * (1 - alfa[k]) + cor[k] * alfa[k]
