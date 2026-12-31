"""Rampas e formas comuns do lote da ferraria (ficha art/forge/fichas/item_lote_ferraria.md). Começa com "_": não é
item, o build e o install pulam."""
import numpy as np

from forge.elements import halo_brightness

# ferro de forja: o da Espada da Guilda, mais frio e mais fundo na sombra (peças que passam pelo fogo)
FERRO = [(36, 40, 54), (62, 68, 86), (100, 108, 126), (150, 158, 172), (205, 210, 218), (240, 242, 245)]
FERRO_FORJA = [(22, 24, 34), (42, 46, 60), (72, 78, 94), (112, 118, 134), (164, 170, 182), (214, 218, 226)]
CAREPA = (30, 32, 44)                    # mancha preta-azulada do fogo
GUARDA = [(30, 32, 44), (52, 56, 72), (84, 90, 108), (128, 134, 150), (176, 181, 192)]
FREIXO = dict(base="terra", chroma=0.85, light=0.04)
COURO = dict(base="terra", chroma=0.9, light=-0.02)
# aço (tier 2, O8-2): mais claro e mais frio que o ferro de forja, azulado de têmpera, com o fio quase branco
ACO = [(30, 38, 50), (50, 62, 78), (80, 96, 114), (122, 140, 158), (176, 192, 206), (230, 238, 244)]
# ferro velado (fora da forja desde a O8; arte guardada para o tier do Véu): ferro escuro puxado ao azul do Véu; os
# veios são o cristal do Véu dos cajados
FERRO_VELADO = [(18, 26, 38), (32, 46, 62), (56, 76, 94), (92, 116, 132), (146, 170, 182), (206, 224, 230)]
CRISTAL = [(22, 62, 78), (38, 112, 126), (70, 172, 176), (140, 228, 214), (226, 254, 248)]
BARRO = [(40, 30, 28), (86, 70, 60), (138, 120, 102), (182, 166, 144), (220, 208, 188)]

# pulso do Véu: a mesma curva do cristal do Véu dos cajados (3 respiros e uma onda mais forte por ciclo)
PULSE_FRAMES = 24
PULSE_ANIM = dict(frames=PULSE_FRAMES, frametime=5, interpolate=True)
_HALO = dict(pulse=0.18, flare=0.35)


def pulse(t):
    return (halo_brightness(t, _HALO["pulse"], _HALO["flare"]) / 0.72 - 1.0) / _HALO["flare"]


def union(*masks):
    m = masks[0]
    for x in masks[1:]:
        m = m | x
    return m


# ---------------------------------------------------------------- lâmina na diagonal (espadas e peça em obra)
D = np.array([0.707, -0.707])            # da mão para a ponta
P = np.array([0.707, 0.707])             # através da lâmina


def pt(v):
    return (float(v[0]), float(v[1]))


def leaf_blade(c, base, length, width, tip_len, belly=0.18):
    """Lâmina em folha: alarga um pouco até 60% (belly) e afina em ponta. Polígono pelos dois lados."""
    base = np.array(base)
    pts_l, pts_r = [], []
    n = 8
    for i in range(n + 1):
        s = i / n * (length - tip_len)
        w = width * (1.0 + belly * np.sin(np.pi * min(1.0, s / (length - tip_len) / 1.2)))
        pts_l.append(pt(base + s * D + w * P))
        pts_r.append(pt(base + s * D - w * P))
    tip = pt(base + length * D)
    return c.poly(pts_l + [tip] + pts_r[::-1])
