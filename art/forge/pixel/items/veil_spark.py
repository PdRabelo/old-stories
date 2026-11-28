"""Faísca do Véu (V3, lote A, folha de partícula, FORJA_ITENS_V3 7.1). 8 quadros 16x16: uma cruz de luz
ciano que acende, abre os raios e apaga, para a cintilância dos pontos de coleta e para a forja de efeitos
V2. Só exportada (out/pixel/particles/veil_spark/): nada no jogo usa ainda."""
import numpy as np

from forge.pixel.core import Sprite, Mask

META = dict(name="Faísca do Véu", name_en="Veil Spark", kind="particle", size=16,
            desc="Faísca ciano do Véu que acende e apaga.",
            animate=dict(frames=8, frametime=2, interpolate=False, flipbook=True))   # a faísca cresce e muda muito por quadro

LUME = [(22, 62, 78), (38, 112, 126), (70, 172, 176), (140, 228, 214), (226, 254, 248)]
C = 7.5


def _energy(t):
    """0 -> 1 -> 0 ao longo do ciclo: acende rápido (2 quadros) e apaga devagar; quadro 0 já tem um ponto
    aceso, para o ciclo emendar (a partícula se repete enquanto vive)."""
    k = t * 8
    return float(np.interp(k, [0, 1, 2, 3, 5, 7, 8], [0.15, 0.6, 1.0, 0.85, 0.5, 0.2, 0.15]))


def build(t=0.0):
    s = Sprite("veil_spark", size=16, color="free", outline=False, max_colors=8)
    c = s.c
    e = _energy(t)
    dx, dy = np.abs(c.X - C), np.abs(c.Y - C)
    arm = 1.0 + 6.0 * e                                  # raios em cruz: crescem com a energia
    diag = 0.6 + 3.0 * e                                 # raios diagonais, mais curtos
    cross = ((dx <= 0.5) & (dy <= arm)) | ((dy <= 0.5) & (dx <= arm))
    x = (np.abs(dx - dy) <= 0.5) & (dx <= diag)
    core = (dx <= 0.5 + (e > 0.5)) & (dy <= 0.5 + (e > 0.5))
    shape = Mask(cross | x | core)
    s.part("spark", shape, LUME, profile="flat", z=0, glow=True, normal=(0, 0, 1), cast=False)
    # brilho cai do centro para a ponta dos raios
    dist = np.hypot(c.X - C, c.Y - C)
    for step, r in ((2, 1.0 + 2.0 * e), (1, 1.0 + 4.0 * e)):
        s.parts[-1].mark(Mask((dist <= r) & shape.a), step)
    s.parts[-1].mark(Mask(core), LUME[-1])
    return s
