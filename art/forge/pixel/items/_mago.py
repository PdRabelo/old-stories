"""Rampas e formas dos ícones do Mago (lote de 2026-12-22). Arcano = branco e violeta pálido, sem azul; terra = a pedra do
Tremor; água = funda e esverdeada; ar = quase branco com poeira do chão."""
import numpy as np

from forge.pixel.core import Mask
from forge.pixel.items._guerreiro import fita, tudo  # noqa: F401  (usadas pelos ícones do lote)

VIOLETA = [(52, 36, 78), (98, 72, 138), (154, 124, 196), (206, 184, 236), (240, 230, 252)]
ALVO = [(120, 100, 150), (176, 158, 204), (220, 208, 236), (244, 238, 250), (255, 253, 255)]
RUNA = [(112, 78, 160), (164, 126, 214), (208, 180, 246), (240, 228, 255)]
FUNDO = [(24, 17, 40), (40, 29, 62), (62, 46, 92)]
CLARO = (255, 252, 255)

PEDRA = [(40, 36, 40), (70, 64, 64), (110, 102, 92), (150, 140, 120), (192, 182, 156)]
SOLO = [(40, 26, 18), (70, 46, 28), (108, 74, 44), (146, 106, 64)]
POEIRA = [(120, 92, 52), (170, 134, 80), (214, 182, 120)]

AGUA = [(8, 40, 44), (16, 74, 76), (36, 118, 110), (96, 178, 158), (206, 244, 224)]
VULTO = [(6, 14, 20), (12, 24, 32), (24, 42, 50)]
CORPO = [(34, 38, 52), (58, 64, 82), (92, 100, 120), (136, 146, 164)]      # o alvo, fora da água

AR = [(74, 112, 104), (120, 164, 150), (176, 212, 196), (222, 240, 230), (252, 255, 252)]
FOLHA = [(58, 84, 28), (104, 138, 44), (168, 192, 84)]


def losango(c, p, r):
    return Mask((np.abs(c.X - p[0]) + np.abs(c.Y - p[1])) <= r + 1e-6)


def disco(c, p, r):
    return Mask(np.hypot(c.X - p[0], c.Y - p[1]) <= r)


def anel(c, p, r, w):
    return Mask(np.abs(np.hypot(c.X - p[0], c.Y - p[1]) - r) <= w)


CORRENDO = """
.......###...
......#####..
.....######..
...########..
.....#####...
....#####....
..########...
.##########..
.####.####.#.
.###..#######
###..#####.#.
##...#####...
.....######..
....#######..
...####.###..
..####...##..
.###.....###.
###......##..
##.......##..
.........###.
"""


def mago_correndo(c, x, y):
    """O Mago de lado, passo largo para a direita, capuz com a ponta para trás (13x20, canto em x, y). Devolve (corpo, vão do capuz)."""
    return c.stencil(CORRENDO, origin=(x, y)), c.at((x + 9, y + 2), (x + 10, y + 2), (x + 9, y + 3), (x + 10, y + 3))


def suspenso(c, o=(0.0, 0.0), k=1.0, giro=16.0):
    """Um corpo largado no ar: tombado `giro` graus, cabeça caída no ombro, braços que boiam, pernas moles. Centro em `o`. Deitado de
    costas (tentado antes) lê como mesa ou bicho de quatro patas: a silhueta de gente precisa dos braços e das pernas separados."""
    from forge.pixel.items._guerreiro import gira
    P = lambda *pts: gira([(o[0] + x * k, o[1] + y * k) for x, y in pts], giro, o)
    r = 0.95 * k
    return (c.ellipse(P((-1.4, -5.6))[0], (2.3 * k, 2.3 * k)) | c.poly(P((-3.0, -3.4), (3.0, -3.4), (2.2, 2.4), (-2.0, 2.4)))
            | c.path(P((-2.4, -2.6), (-5.0, -1.4), (-7.0, -3.2)), r) | c.path(P((2.4, -2.6), (5.0, -1.0), (6.6, 1.4)), r)
            | c.path(P((-1.2, 2.0), (-2.6, 4.8), (-1.6, 7.6)), r) | c.path(P((1.2, 2.0), (2.8, 4.4), (4.8, 6.6)), r))
