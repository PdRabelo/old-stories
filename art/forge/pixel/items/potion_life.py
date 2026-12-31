"""Poção de vida (V3, lote A). Investimento: cuidado. Frasco redondo de vidro frio, gargalo longo, rolha
de cortiça amarrada; sangue vivo com sombra violeta. 2D por decisão (consumível). A ondulação do
líquido é textura animada (passo 5): uma onda de 1 px que corre pela superfície,
só enquanto quem segura a poção anda (parada, o líquido fica quieto)."""
import numpy as np

from forge.pixel.core import Sprite, Canvas, Mask

META = dict(name="Poção de Vida", name_en="Potion of Life", kind="item", out="item/potion_life.png", stack=64,
            **{"class": "healing_potion"},
            focus=(12, 17), silhouette="redonda", compare=["potion", "honey_bottle"],
            desc="Recupera vida aos poucos depois de beber.",
            animate=dict(frames=4, frametime=4, interpolate=False, when="moving"))   # só balança andando

LEVEL = 15          # primeira linha do líquido
WAVE = 8.0          # comprimento da onda na superfície (px); o ciclo anda uma onda inteira


def _level(c, t):
    """Superfície do líquido no quadro t: LEVEL +- 1 px, uma onda que anda para a direita e fecha o ciclo
    em t = 1 (fase 2*pi*t)."""
    wave = np.rint(0.7 * np.sin(2 * np.pi * (c.X / WAVE - t)))
    return Mask(c.Y >= LEVEL + wave)


def _shape(c, kind="redonda"):
    if kind == "redonda":
        body = c.ellipse((15.5, 20.5), (9.8, 8.8))
    elif kind == "gota":
        body = c.ellipse((15.5, 21.5), (8.6, 7.6)) | c.poly([(10.5, 17), (20.5, 17), (17.5, 12), (13.5, 12)])
    else:
        body = c.rect(8, 13, 23, 28) - c.at((8, 13), (23, 13), (8, 28), (23, 28))
    neck = c.rect(13, 7, 18, 13)
    lip = c.rect(12, 6, 19, 7)
    cork = c.rect(13, 2, 18, 5) - c.at((13, 2), (18, 2))
    return body, neck, lip, cork


def silhouettes():
    c = Canvas(32)
    return {k: _union(_shape(c, k)) for k in ("redonda", "gota", "quadrada")}


def _union(parts):
    m = parts[0]
    for p in parts[1:]:
        m = m | p
    return m


def build(t=0.0):
    s = Sprite("potion_life", size=32, color="free", focus=META["focus"], max_colors=28)
    c = s.c
    body, neck, lip, cork = _shape(c, META["silhouette"])
    s.silhouette = silhouettes()[META["silhouette"]]
    vidro = [(34, 42, 66), (62, 78, 106), (118, 140, 170), (190, 208, 226), (242, 248, 252)]
    sangue = [(46, 14, 44), (98, 22, 50), (160, 34, 46), (212, 78, 70), (244, 150, 120)]
    s.ramp("cortica", ["b", "c", "d", "e"], chroma=0.9)
    s.ramp("barbante", ["b", "c", "d"], chroma=0.7)
    s.part("glass", body | neck, vidro, material="glass", z=0, profile="round", depth=2.0)
    inner = body - body.edge()
    s.part("liquid", body, sangue, material="liquid", bubbles=2, clip=inner & _level(c, t),
           z=1, cast=False, depth=2.2)
    s.part("lip", lip, vidro, material="glass", reflection=False, z=2, profile="bevel", depth=0.8)
    s.part("cork", cork, "cortica", material="crust", toast=0.0, pores=0.12, z=3, profile="bevel", depth=1.0)
    s.part("string", c.rect(12, 8, 19, 8), "barbante", z=4, profile="flat", cast=True)
    # reflexo do vidro: arco claro no alto à esquerda do bojo, por cima do líquido
    s.touch(c.at((9, 18), (9, 19), (10, 16), (11, 15)), (236, 244, 252))
    s.touch(c.at((9, 20), (12, 14)), (176, 196, 220))
    return s
