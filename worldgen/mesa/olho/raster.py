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
    """Imagem PIL RGB. filtro(quad) -> bool decide o que entra (corte por andar)."""
    W, H = cam.tamanho
    c2 = cam.vezes(ssaa) if ssaa > 1 else cam
    img = np.empty((H * ssaa, W * ssaa, 3), np.float32)
    img[:] = (CEU_NOITE if noite else CEU_DIA) if fundo is None else fundo
    zb = np.full((H * ssaa, W * ssaa), -np.inf, np.float32)
    transl = []
    for q in malha.quads:
        if filtro is not None and not filtro(q):
            continue
        S, w = c2.projeta(q.P)
        if (w < 0).any():
            continue
        if S[:, 0].max() < 0 or S[:, 1].max() < 0 or S[:, 0].min() > W * ssaa or S[:, 1].min() > H * ssaa:
            continue
        cor = q.cor_noite if noite else q.cor
        if q.translucido:
            transl.append((S[:, 2].mean(), S, w, q, cor))
        else:
            _quad(img, zb, S, w, q.UV, q.tex, cor, False)
    transl.sort(key=lambda e: e[0])
    for _, S, w, q, cor in transl:
        _quad(img, zb, S, w, q.UV, q.tex, cor, True)
    if ssaa > 1:
        img = img.reshape(H, ssaa, W, ssaa, 3).mean(axis=(1, 3))
    return Image.fromarray((np.clip(img, 0, 1) * 255 + 0.5).astype(np.uint8))


def _quad(img, zb, S, w, UV, tex, cor, mistura):
    H2, W2 = zb.shape
    th, tw = tex.shape[:2]
    for tri in ((0, 1, 2), (0, 2, 3)):
        s = S[list(tri)]
        x0, x1 = max(0, math.floor(s[:, 0].min())), min(W2 - 1, math.ceil(s[:, 0].max()))
        y0, y1 = max(0, math.floor(s[:, 1].min())), min(H2 - 1, math.ceil(s[:, 1].max()))
        if x0 > x1 or y0 > y1:
            continue
        (ax, ay, _), (bx, by, _), (cx, cy, _) = s
        den = (by - cy) * (ax - cx) + (cx - bx) * (ay - cy)
        if abs(den) < 1e-9:
            continue
        xs = np.arange(x0, x1 + 1, dtype=np.float32) + 0.5
        ys = np.arange(y0, y1 + 1, dtype=np.float32)[:, None] + 0.5
        l0 = ((by - cy) * (xs - cx) + (cx - bx) * (ys - cy)) / den
        l1 = ((cy - ay) * (xs - cx) + (ax - cx) * (ys - cy)) / den
        l2 = 1 - l0 - l1
        m = (l0 >= -1e-5) & (l1 >= -1e-5) & (l2 >= -1e-5)
        if not m.any():
            continue
        z = l0 * s[0, 2] + l1 * s[1, 2] + l2 * s[2, 2]
        sub = zb[y0:y1 + 1, x0:x1 + 1]
        m &= z > sub
        if not m.any():
            continue
        ww = w[list(tri)]
        p0, p1, p2 = l0 * ww[0], l1 * ww[1], l2 * ww[2]
        soma = p0 + p1 + p2
        p0, p1, p2 = p0 / soma, p1 / soma, p2 / soma
        uv = UV[list(tri)]
        u = p0 * uv[0, 0] + p1 * uv[1, 0] + p2 * uv[2, 0]
        v = p0 * uv[0, 1] + p1 * uv[1, 1] + p2 * uv[2, 1]
        iu = np.clip(np.floor(u - 1e-4), 0, tw - 1).astype(np.int32)
        iv = np.clip(np.floor(v - 1e-4), 0, th - 1).astype(np.int32)
        t = tex[iv, iu]
        c = cor[list(tri)]
        luz = p0[..., None] * c[0] + p1[..., None] * c[1] + p2[..., None] * c[2]
        col = t[..., :3] * luz
        reg = img[y0:y1 + 1, x0:x1 + 1]
        al = t[..., 3]
        if mistura:
            m &= al > 0.004
            a = al[m][:, None]
            reg[m] = reg[m] * (1 - a) + col[m] * a
        else:
            m &= al > 0.1
            sub[m] = z[m]
            reg[m] = col[m]
