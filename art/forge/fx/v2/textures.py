"""Sprites e texturas comuns do motor V2 (instalados por qualquer `install`).

`fx_glow`: o sprite padrão da camada `particle` (32x32, branco, alfa radial). O perfil é o do
`textures/fx/soft_glow.png` dos halos, medido: alfa = (1 - d/16)^2,2 com d a distância ao centro em texels.
Branco para a cor da camada mandar sozinha.

`textures/fx/light_glow.png` (passo 7): a textura padrão da camada `light`. Soma `ONE, ONE`: o que conta é o RGB
(preto = nada), então o brilho está no RGB, com núcleo quente e cauda longa (o clarão "estoura" no meio e se
espalha). `textures/fx/screen_vignette.png`: a vinheta da camada `screen` (alfa zero no meio, cheio nos cantos).
"""
from __future__ import annotations

import math

import numpy as np
from PIL import Image


def glow(size=32, power=2.2):
    c = size / 2
    i = np.arange(size) + 0.5
    d = np.hypot(i[None, :] - c, i[:, None] - c) / c
    a = np.clip(1 - d, 0, 1) ** power
    rgba = np.zeros((size, size, 4), np.uint8)
    rgba[..., :3] = 255
    rgba[..., 3] = np.round(a * 255).astype(np.uint8)
    return Image.fromarray(rgba, "RGBA")


def common():
    """nome -> Image (avulso) ou lista (folha). Vai para `textures/particle/`."""
    return {"fx_glow": glow()}


def light_glow(size=64):
    """Luz somada: núcleo forte e cauda longa no RGB (alfa cheio; a soma ignora o alfa). Borda exatamente preta."""
    c = size / 2
    i = np.arange(size) + 0.5
    d = np.hypot(i[None, :] - c, i[:, None] - c) / c
    core = np.clip(1 - d / 0.22, 0, 1) ** 1.5
    halo = np.clip(1 - d, 0, 1) ** 2.6
    v = np.clip(0.75 * halo + 0.6 * core, 0, 1)
    v = np.where(d >= 1, 0, v)
    rgba = np.zeros((size, size, 4), np.uint8)
    rgba[..., :3] = np.round(v * 255).astype(np.uint8)[..., None]
    rgba[..., 3] = 255
    return Image.fromarray(rgba, "RGBA")


def screen_vignette(w=128, h=72):
    """Vinheta: branca, alfa 0 no meio subindo para as bordas (elipse da proporção da tela)."""
    y, x = np.mgrid[0:h, 0:w] + 0.5
    d = np.hypot((x - w / 2) / (w / 2), (y - h / 2) / (h / 2)) / math.sqrt(2)
    a = np.clip((d - 0.35) / 0.65, 0, 1) ** 1.6
    rgba = np.zeros((h, w, 4), np.uint8)
    rgba[..., :3] = 255
    rgba[..., 3] = np.round(a * 255).astype(np.uint8)
    return Image.fromarray(rgba, "RGBA")


def common_world():
    """caminho -> Image, fora do atlas de partículas (`textures/<caminho>.png`)."""
    return {"fx/light_glow": light_glow(), "fx/screen_vignette": screen_vignette()}
