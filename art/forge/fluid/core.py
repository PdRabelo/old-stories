"""Forja de fluidos: as texturas animadas da água, em código.

A água do jogo é uma tira de quadros em tons de cinza: o jogo multiplica cada pixel pela
`water_color` do bioma. Por isso **a textura não tem cor** — quem dá a cor do Arquipélago é o
bioma (campo `water_color` do YAML, em `worldgen/`). O que se decide aqui é o desenho: o tamanho
das ondas, o brilho das cáusticas e quanto a água deixa ver o fundo (o alfa).

Formato lido do próprio jogo (1.21.1, `assets/minecraft/textures/block/`):

    water_still.png   16 x 512   = 32 quadros de 16x16   .mcmeta {"animation": {"frametime": 2}}
    water_flow.png    32 x 1024  = 32 quadros de 32x32   .mcmeta {"animation": {}}
    os dois em escala de cinza, alfa constante 180, valores de 157 a 255

Tudo aqui é **periódico nos três eixos** (x, y e tempo): a textura repete lado a lado e o último
quadro emenda no primeiro, senão a animação pisca.
"""
from __future__ import annotations

import numpy as np

#  o que o jogo espera (não mexer sem olhar os arquivos do jogo de novo)
STILL_SIZE = 16
FLOW_SIZE = 32
FRAMES = 32
VANILLA_ALPHA = 180
VANILLA_MEAN = 177.1          # média do water_still do jogo, para comparar o brilho


# ----------------------------------------------------------------------------- ruído periódico 3D

def _hash3(x, y, z, seed):
    h = (x * 374761393 + y * 668265263 + z * 2147483647 + seed * 981039061) & 0xFFFFFFFF
    h = (h ^ (h >> 13)) * 1274126177 & 0xFFFFFFFF
    return ((h ^ (h >> 16)) & 0xFFFFFF) / 0xFFFFFF


def value_noise3(shape, period, seed=1, drift=(0.0, 0.0)):
    """Ruído de valor periódico em [0, 1), com a rede dada por `period` em (x, y, t).

    `drift` arrasta o campo ao longo do tempo, em pixels por quadro. Para continuar periódico, o
    arrasto de um ciclo inteiro tem que ser um número inteiro de **texturas** (não de células da
    rede: a rede é menor, e meia textura de arrasto já faz o último quadro não emendar no
    primeiro). O motor checa.
    """
    w, h, frames = shape
    px, py, pt = period
    lat = (max(w // px, 1), max(h // py, 1), max(frames // pt, 1))
    for value, name in ((drift[0] * frames / w, "x"), (drift[1] * frames / h, "y")):
        assert abs(value - round(value)) < 1e-6, (
            f"drift em {name}: o ciclo tem de arrastar um número inteiro de texturas")
    gi = np.indices(lat)
    grid = _hash3(gi[0], gi[1], gi[2], seed)

    X, Y, T = np.meshgrid(np.arange(w), np.arange(h), np.arange(frames), indexing="ij")
    fx = (X + drift[0] * T) / px
    fy = (Y + drift[1] * T) / py
    ft = T / pt
    x0, y0, t0 = (np.floor(fx).astype(int) % lat[0], np.floor(fy).astype(int) % lat[1],
                  np.floor(ft).astype(int) % lat[2])
    x1, y1, t1 = (x0 + 1) % lat[0], (y0 + 1) % lat[1], (t0 + 1) % lat[2]
    sx, sy, st = (_smooth(fx - np.floor(fx)), _smooth(fy - np.floor(fy)), _smooth(ft - np.floor(ft)))
    c00 = grid[x0, y0, t0] * (1 - sx) + grid[x1, y0, t0] * sx
    c10 = grid[x0, y1, t0] * (1 - sx) + grid[x1, y1, t0] * sx
    c01 = grid[x0, y0, t1] * (1 - sx) + grid[x1, y0, t1] * sx
    c11 = grid[x0, y1, t1] * (1 - sx) + grid[x1, y1, t1] * sx
    c0 = c00 * (1 - sy) + c10 * sy
    c1 = c01 * (1 - sy) + c11 * sy
    out = c0 * (1 - st) + c1 * st
    return out


def _smooth(t):
    return t * t * (3 - 2 * t)


def fbm3(shape, period, seed=1, octaves=2, drift=(0.0, 0.0)):
    """Soma de oitavas do ruído periódico. Cada oitava dobra a frequência e some pela metade."""
    out, amp, total = np.zeros(shape), 1.0, 0.0
    for o in range(octaves):
        p = tuple(max(1, v // (2 ** o)) for v in period)
        out = out + amp * value_noise3(shape, p, seed + o * 31, drift)
        total += amp
        amp *= 0.5
    return out / max(total, 1e-9)


def ridge(field):
    """Dobra o ruído no meio: [0,1] -> cristas finas em 1. É daqui que saem as cáusticas."""
    return 1.0 - np.abs(field * 2.0 - 1.0)


def quantize(field, levels):
    """Achata o campo em `levels` degraus, para o resultado ter cara de pixel art."""
    lo, hi = field.min(), field.max()
    norm = (field - lo) / max(hi - lo, 1e-9)
    return np.floor(np.clip(norm, 0, 0.999999) * levels) / (levels - 1)


def to_strip_values(grey, alpha):
    """(w, h, quadros) já em 0..255 -> tira RGBA de cima para baixo, em cinza."""
    w, h, frames = grey.shape
    grey = np.clip(np.round(grey), 0, 255).astype(np.uint8)
    out = np.zeros((h * frames, w, 4), np.uint8)
    for t in range(frames):
        frame = grey[:, :, t].T
        for c in range(3):
            out[t * h:(t + 1) * h, :, c] = frame
        out[t * h:(t + 1) * h, :, 3] = alpha
    return out


def to_strip(field, lo, hi, alpha):
    """(w, h, quadros) em [0,1] -> tira RGBA de cima para baixo, em cinza, como o jogo quer."""
    w, h, frames = field.shape
    grey = np.clip(np.round(lo + (hi - lo) * field), 0, 255).astype(np.uint8)
    out = np.zeros((h * frames, w, 4), np.uint8)
    for t in range(frames):
        frame = grey[:, :, t].T                  # (h, w)
        out[t * h:(t + 1) * h, :, 0] = frame
        out[t * h:(t + 1) * h, :, 1] = frame
        out[t * h:(t + 1) * h, :, 2] = frame
        out[t * h:(t + 1) * h, :, 3] = alpha
    return out
