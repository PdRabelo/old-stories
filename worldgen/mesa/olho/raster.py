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


def desenhar(malha, cam, noite=False, ssaa=2, fundo=None, filtro=None):
    """Imagem PIL RGB. filtro(quad) -> bool decide o que entra (corte por andar).

    O z-buffer guarda só quem ganhou cada pixel; a textura e a luz saem no fim, uma vez por pixel. No empate de
    profundidade (camada pintada por cima da outra no mesmo plano) vale o quad que vem depois na malha, como no jogo
    (LEQUAL). Os laços por pixel são os de mesa/compilado.py."""
    from ..compilado import rasterizar
    W, H = cam.tamanho
    c2 = cam.vezes(ssaa) if ssaa > 1 else cam
    ceu = (CEU_NOITE if noite else CEU_DIA) if fundo is None else fundo
    img = np.empty((H * ssaa, W * ssaa, 3), np.float32)
    img[:] = ceu
    v = _vetores(malha) if filtro is None else _Vetores([q for q in malha.quads if filtro(q)])
    if v.n:
        S, w = c2.projeta(v.P)
        S, w = S.reshape(-1, 4, 3), w.reshape(-1, 4)
        ve = np.flatnonzero((w >= 0).all(axis=1) & (S[:, :, :2].max(axis=1) >= 0).all(axis=1)
                            & (S[:, :, :2].min(axis=1) <= (W * ssaa, H * ssaa)).all(axis=1))
        if len(ve):
            tri = _Triangulos(S[ve], H * ssaa)
            transl = v.transl[ve]
            opacos = np.flatnonzero(~transl)
            opacos = opacos[np.argsort(-S[ve[opacos], :, 2].max(axis=1), kind="stable")]       # de perto para longe: o z corta cedo
            vidro = np.flatnonzero(transl)
            vidro = vidro[np.argsort(S[ve[vidro], :, 2].mean(axis=1), kind="stable")]
            rasterizar(img, tri.A, tri.B, tri.C, tri.z, tri.y0, tri.y1, w[ve], v.UV[ve], (v.noite if noite else v.luz)[ve],
                       v.tex[ve], v.vazada[ve], v.texels, tri.validos(opacos), tri.validos(vidro), 48)
    if ssaa > 1:
        img = img.reshape(H, ssaa, W, ssaa, 3).mean(axis=(1, 3))
    return Image.fromarray((np.clip(img, 0, 1) * 255 + 0.5).astype(np.uint8))


class _Vetores:
    """Os quads da malha em vetores: servem a todas as vistas dela."""

    def __init__(self, quads):
        self.n = len(quads)
        if not quads:
            return
        onde, texels, n = {}, [], 0
        for q in quads:
            if id(q.tex) not in onde:
                texels.append(q.tex.reshape(-1, 4))
                onde[id(q.tex)] = (n, *q.tex.shape[:2], bool((texels[-1][:, 3] <= 0.1).any()))
                n += len(texels[-1])
        tab = np.array([onde[id(q.tex)] for q in quads], np.int64)
        self.P = np.concatenate([q.P for q in quads])
        self.UV = np.array([q.UV for q in quads], float)
        self.luz, self.noite = (np.array([getattr(q, k) for q in quads], float) for k in ("cor", "cor_noite"))
        self.texels = np.concatenate(texels).astype(np.float64)
        self.tex, self.vazada = tab[:, :3], tab[:, 3].astype(bool)
        self.transl = np.array([bool(q.translucido) for q in quads])


def _vetores(malha) -> _Vetores:
    feito = malha.__dict__.get("_vetores")
    if feito is None or feito.n != len(malha.quads):
        feito = malha.__dict__["_vetores"] = _Vetores(malha.quads)
    return feito


class _Triangulos:
    """Os quads projetados (o triângulo t é a metade t % 2 do quad t // 2): l_k = A_k x + B_k y + C_k no centro do pixel."""

    def __init__(self, S, linhas):
        V = np.array([[0, 1, 2], [0, 2, 3]])
        a, b, c = (S[:, V[:, k]].reshape(-1, 3) for k in range(3))
        den = (b[:, 1] - c[:, 1]) * (a[:, 0] - c[:, 0]) + (c[:, 0] - b[:, 0]) * (a[:, 1] - c[:, 1])
        nulo = np.abs(den) < 1e-9
        den = np.where(nulo, 1, den)
        A = np.stack([b[:, 1] - c[:, 1], c[:, 1] - a[:, 1]], axis=1) / den[:, None]
        B = np.stack([c[:, 0] - b[:, 0], a[:, 0] - c[:, 0]], axis=1) / den[:, None]
        C = A * (0.5 - c[:, :1]) + B * (0.5 - c[:, 1:2])
        self.A, self.B, self.C = (np.c_[M, k - M.sum(axis=1)] for M, k in ((A, 0), (B, 0), (C, 1)))
        self.z = np.stack([a[:, 2], b[:, 2], c[:, 2]], axis=1)
        ys = np.stack([a[:, 1], b[:, 1], c[:, 1]], axis=1)
        self.y0 = np.maximum(np.floor(ys.min(axis=1)), 0).astype(np.int64)
        self.y1 = np.minimum(np.ceil(ys.max(axis=1)), linhas - 1).astype(np.int64)
        self.ok = ~nulo & (self.y0 <= self.y1)

    def validos(self, quads):
        t = (quads[:, None] * 2 + [0, 1]).ravel()
        return t[self.ok[t]]
