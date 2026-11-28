"""A água cristalina do Arquipélago: parada e escorrendo.

O visual é feito em duas partes, e é essa separação que dá "água limpa" em vez de "leite":

* **corpo** — ruído lento de duas escalas, arrastado na diagonal, achatado em poucos degraus
  numa faixa estreita e escura. É quase chapado de propósito: água limpa quase não tem corpo.
* **cáusticas** — as cristas de um ruído miúdo, elevadas a uma potência alta para sobrar só o
  fio fino, pintadas em dois tons bem claros por cima do corpo. São a única coisa clara na
  textura, e é por isso que elas leem como luz na superfície.

A da enxurrada (`water_flow`) é a mesma coisa com o arrasto todo para baixo, um pixel por quadro
(32 quadros = a textura inteira), mais fios verticais: queda tem direção, superfície parada não.

A cor **não** está aqui: o jogo multiplica isto pela `water_color` do bioma. O Arquipélago fica
com a cor do Véu pelo YAML do worldgen; os outros biomas continuam azuis.
"""
import numpy as np

from forge.fluid import core

META = {
    "name": "Água cristalina",
    "note": "sobrepõe a água do jogo inteiro; a cor de cada bioma vem do worldgen",
    #  cores de bioma usadas só na prévia (o jogo multiplica a textura por elas)
    "tints": {"Arquipélago (Véu)": "#4fb0b3", "oceano vanilla": "#3f76e4", "pântano vanilla": "#617b64"},
}

ALPHA = 165               # vanilla é 180; menos alfa = dá para ver mais fundo
BODY_LEVELS = 8
BODY_LO, BODY_HI = 164, 200
GLINT, SPARK = 210, 236   # os dois tons de cáustica
GLINT_AT, SPARK_AT = 0.55, 0.85


def _grid(w, h, frames):
    return np.meshgrid(np.arange(w), np.arange(h), np.arange(frames), indexing="ij")


def _paint(body, caustic):
    """Corpo em degraus + as duas cáusticas por cima."""
    grey = core.quantize(body, BODY_LEVELS) * (BODY_HI - BODY_LO) + BODY_LO
    grey = np.where(caustic > GLINT_AT, GLINT, grey)
    grey = np.where(caustic > SPARK_AT, SPARK, grey)
    return grey


def still():
    size, frames = core.STILL_SIZE, core.FRAMES
    X, Y, T = _grid(size, size, frames)
    swell = 0.5 + 0.5 * np.sin(2 * np.pi * (X / size + 2 * Y / size + T / frames))
    #  o corpo só morfa (sem arrasto): água parada não corre para lado nenhum
    wide = core.fbm3((size, size, frames), (8, 8, 16), seed=11, octaves=2)
    fine = core.fbm3((size, size, frames), (4, 4, 16), seed=29, octaves=2)
    body = 0.45 * wide + 0.35 * fine + 0.20 * swell
    #  as cáusticas deslizam, em vez de morfar: vein que pisca faz a água ferver
    caustic = core.ridge(core.fbm3((size, size, frames), (4, 4, frames), seed=47,
                                   octaves=1, drift=(0.5, 0.0))) ** 8
    return core.to_strip_values(_paint(body, caustic), ALPHA)


def flow():
    size, frames = core.FLOW_SIZE, core.FRAMES
    X, Y, _ = _grid(size, size, frames)
    down = (0.0, 1.0)     # um pixel por quadro: a textura inteira num ciclo
    wide = core.fbm3((size, size, frames), (16, 16, frames), seed=7, octaves=2, drift=down)
    fine = core.fbm3((size, size, frames), (4, 4, frames), seed=23, octaves=2, drift=down)
    #  fios verticais parados na textura: quem os move é o arrasto
    streak = 0.5 + 0.5 * np.sin(2 * np.pi * (4 * X / size))
    body = 0.35 * wide + 0.45 * fine + 0.20 * streak
    #  a rede é estreita em x e comprida em y: cáustica de queda é fio vertical, não cobrinha
    caustic = core.ridge(core.fbm3((size, size, frames), (4, 32, frames), seed=51,
                                   octaves=1, drift=down)) ** 5
    return core.to_strip_values(_paint(body, caustic), ALPHA)


def build():
    """{nome do arquivo: (tira RGBA, .mcmeta)}."""
    return {
        "water_still": (still(), {"animation": {"frametime": 2}}),
        "water_flow": (flow(), {"animation": {}}),
    }
