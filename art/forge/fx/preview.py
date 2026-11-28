"""Câmera e cenário comuns da prévia da forja de efeitos (usados por `fx/v2/preview.py`).

Recriado em 2026-11-27 depois que o V1 da forja foi apagado (este arquivo morava junto dele e a prévia do V2 o
importava): câmera ortográfica isométrica (`Cam`), chão em xadrez, e as caixas de referência do conjurador (`FIGURE`)
e do mob (`MOB`). Só desenho de conferência: nada daqui vai para o jogo.

Eixos do mundo (os do `FxInstance`): x = frente, y = cima, z = lado. Na tela o x cresce para a direita e um pouco
para baixo, o z para baixo (para perto da câmera).
"""
from __future__ import annotations

import math

import numpy as np
from PIL import ImageFont


def font(size=13):
    """A fonte embutida do PIL é só ASCII e come os acentos; aqui se usa uma do sistema."""
    for name in ("C:/Windows/Fonts/segoeui.ttf", "C:/Windows/Fonts/arial.ttf",
                 "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"):
        try:
            return ImageFont.truetype(name, size)
        except OSError:
            continue
    return ImageFont.load_default()


FONT = font(13)
FONT_BIG = font(16)

SKY = (22, 24, 38)
FIGURE = (170, 190, 205)        # conjurador
MOB = (150, 120, 85)            # mob de referência
TILE_A = (38, 66, 38)
TILE_B = (44, 76, 42)


class Cam:
    """Câmera ortográfica: `R` tem as linhas (direita, cima, para a câmera); `project` devolve (x, y, profundidade) em
    pixels, com profundidade maior = mais perto. O ponto `center` fica no meio da largura e a 72% da altura."""

    def __init__(self, yaw, pitch, ppb, center, size):
        y, p = math.radians(yaw), math.radians(pitch)
        right = (math.cos(y), 0.0, -math.sin(y))
        up = (-math.sin(y) * math.sin(p), math.cos(p), -math.cos(y) * math.sin(p))
        back = (math.sin(y) * math.cos(p), math.sin(p), math.cos(y) * math.cos(p))
        self.R = np.array([right, up, back], np.float64)
        self.ppb = float(ppb)
        self.center = tuple(float(c) for c in center)
        self.size = size

    def project(self, pts):
        v = (np.asarray(pts, np.float64).reshape(-1, 3) - np.asarray(self.center)) @ self.R.T
        w, h = self.size
        out = np.empty((len(v), 3), np.float64)
        out[:, 0] = w / 2 + v[:, 0] * self.ppb
        out[:, 1] = h * 0.72 - v[:, 1] * self.ppb
        out[:, 2] = v[:, 2]
        return out


def _ground(d, cam, size):
    """Chão em xadrez de 1 bloco, em volta do centro da câmera."""
    w, h = size
    reach = int(max(w, h) / cam.ppb) + 6
    cx, cz = int(round(cam.center[0])), int(round(cam.center[2]))
    for i in range(cx - reach, cx + reach):
        for j in range(cz - reach, cz + reach):
            quad = cam.project([(i, 0, j), (i + 1, 0, j), (i + 1, 0, j + 1), (i, 0, j + 1)])
            xs, ys = quad[:, 0], quad[:, 1]
            if xs.max() < 0 or xs.min() > w or ys.max() < 0 or ys.min() > h:
                continue
            d.polygon([(float(x), float(y)) for x, y in quad[:, :2]], fill=TILE_A if (i + j) % 2 else TILE_B)


def _box(d, cam, base, dims, color, alpha=120):
    """Caixa de referência (translúcida) de `dims` = (largura em x, altura, largura em z), com a base centrada em
    `base`. Desenha só as faces viradas para a câmera: topo claro, lados mais escuros."""
    bx, by, bz = base
    sx, sy, sz = dims
    x0, x1, z0, z1, y0, y1 = bx - sx / 2, bx + sx / 2, bz - sz / 2, bz + sz / 2, by, by + sy
    faces = (
        ((0, 1, 0), 1.0, [(x0, y1, z0), (x1, y1, z0), (x1, y1, z1), (x0, y1, z1)]),
        ((1, 0, 0), 0.8, [(x1, y0, z0), (x1, y0, z1), (x1, y1, z1), (x1, y1, z0)]),
        ((-1, 0, 0), 0.6, [(x0, y0, z0), (x0, y0, z1), (x0, y1, z1), (x0, y1, z0)]),
        ((0, 0, 1), 0.7, [(x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)]),
        ((0, 0, -1), 0.65, [(x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0)]),
    )
    for normal, shade, corners in faces:
        if float(np.dot(normal, cam.R[2])) <= 0:
            continue
        pts = cam.project(corners)
        fill = tuple(int(c * shade) for c in color) + (alpha,)
        d.polygon([(float(x), float(y)) for x, y in pts[:, :2]], fill=fill)
