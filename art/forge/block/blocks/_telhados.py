"""O que os três telhados do Vau (musgo, palha, tabuinha) têm em comum.

A fiada tem 8 px (a altura da laje): o lado da laje de baixo e o degrau de baixo da escada usam as linhas 8 a 16 da
textura, a de cima as linhas 0 a 8. Por isso cada bloco é desenhado como DUAS fiadas independentes, e cada uma
termina na própria borda (linha 7 da fiada). Quem encosta na coluna 15 de um bloco é a coluna 0 de outra variante,
sorteada: cada bloco segura nas quatro o que atravessa ou ocupa a emenda (palha: os fios; tabuinha: a lasca ou o
vão; musgo: a almofada de trás).
"""
import numpy as np

from forge.block.core import Tile

BANDA = 8


def tile(name, ramps, level, ramp_of, max_colors=10, material="plank"):
    """Tile de cor livre a partir de dois arrays 16x16: a posição na rampa e o índice da rampa."""
    t = Tile(name, color="free", material=material, max_colors=max_colors, hue_shift=(0, 0))
    t.fill(ramps[0], level=0.0)
    for i, ramp in enumerate(ramps[1:], 1):
        if (ramp_of == i).any():
            t.fill(ramp, level=0.0, mask=t.c.where(ramp_of == i))
    lim = np.array([len(ramps[i]) - 1 for i in range(len(ramps))], float)[ramp_of]
    t.vary(np.clip(level, 0.0, lim))
    return t
