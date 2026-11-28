"""Telha de barro do Reino (Projeto Mesa, lote 1): o bloco mais visto do mapa de cima, define a cor do Reino.

Capa-canal "assentada à mão": duas fiadas de 8 px; em cada fiada, três telhas de capa (crista clara, flancos,
canal escuro entre elas) que terminam num lábio claro e numa boca em meia-lua. As fiadas não alinham (cada uma
tem sua ordem e sua fase), então o telhado não vira grade. Textura com fiadas na horizontal e o beiral na borda
de baixo (`roof=True`: a escada gira o topo para a água, a cumeeira corre ao longo do eixo).

4 variantes (família inteira varia): 0 limpa, 1 telhas de reparo (uma nova e clara, uma velha e cinza),
2 telha rachada, 3 musgo só na junta e na boca.
"""
import numpy as np

from forge.block.core import Tile, hash1

META = dict(name="Telha de barro", name_en="Clay roof tile", kind="cube_all", sound="stone",
            desc="Telhado de capa e canal das casas do Reino: barro de muitas fornadas, remendado ao longo dos anos.",
            variants=4, variant_weights=[8, 4, 3, 2], roof=True, family=["slab", "stairs"])

# Rampas explícitas (escuro -> claro), 7 âncoras cada, para o mesmo número de passos em todas.
TERRA = [(52, 26, 26), (88, 40, 34), (124, 56, 40), (156, 74, 46), (184, 96, 58), (206, 122, 78), (226, 150, 104)]
OCRE = [(64, 32, 28), (100, 50, 36), (138, 70, 44), (170, 90, 54), (196, 112, 68), (216, 136, 88), (234, 162, 116)]
CINZA = [(44, 28, 30), (74, 44, 42), (102, 62, 54), (128, 80, 68), (152, 100, 84), (174, 120, 102), (196, 142, 122)]
MUSGO = [(34, 40, 24), (56, 64, 34), (80, 90, 46), (104, 114, 60), (126, 136, 78), (146, 156, 98), (164, 172, 116)]

# Largura de cada unidade (canal 1 px + capa) por fiada e variante; cada linha soma 16.
WIDTHS = {0: [(5, 6, 5), (6, 5, 5)], 1: [(6, 5, 5), (5, 5, 6)], 2: [(5, 5, 6), (5, 6, 5)], 3: [(6, 5, 5), (5, 6, 5)]}
PHASE = {0: (0, 3), 1: (2, 6), 2: (1, 4), 3: (3, 7)}          # deslocamento de cada fiada


def _layout(variant):
    """Para cada pixel: fiada, unidade, posição na unidade (0 = canal), largura da unidade."""
    n = 16
    band = np.zeros((n, n), int)
    unit = np.zeros((n, n), int)
    u = np.zeros((n, n), int)
    w = np.zeros((n, n), int)
    for b in range(2):
        widths = WIDTHS[variant][b]
        starts = np.cumsum((0,) + widths[:-1])
        for y in range(8 * b, 8 * b + 8):
            for x in range(n):
                xs = (x - PHASE[variant][b]) % n
                k = max(i for i, s in enumerate(starts) if s <= xs)
                band[y, x], unit[y, x], u[y, x], w[y, x] = b, k, xs - starts[k], widths[k]
    return band, unit, u, w


def build(variant=0):
    n = 16
    t = Tile("kingdom_roof_tile", color="free", material="brick", hue_shift=(-8, 6), max_colors=10)
    band, unit, u, w = _layout(variant)
    Y, X = np.mgrid[0:n, 0:n]
    ly = Y % 8
    canal = u == 0
    capa = ~canal
    t_across = np.where(capa, (u - 0.5) / np.maximum(w - 1, 1), 0.0)       # 0..1 ao longo da capa
    edge = capa & ((u == 1) | (u == w - 1))                                # primeiro e último px da capa
    inner = capa & ~edge

    # --- volume: meio-cilindro (crista no meio), luz de cima e da esquerda
    prof = np.sin(np.pi * t_across)
    v = np.where(capa, 2.9 + 1.9 * prof + 0.5 * (0.5 - t_across), 1.9)
    # --- sombra da fiada de cima sobre o começo desta; lábio claro; boca em meia-lua
    v = v - np.where(ly == 0, 1.0, np.where(ly == 1, 0.35, 0.0))
    v = np.where(canal & (ly <= 1), np.minimum(v, 1.2), v)
    v = v + np.where(capa & (ly == 5), 0.8 + 0.4 * prof, 0.0)
    v = np.where(inner & (ly == 6), 2.0, v)
    v = np.where(inner & (ly == 7), 1.3, v)
    v = np.where(edge & (ly >= 6), v - 0.1, v)
    v = np.where(canal & (ly >= 6), 1.4, v)

    # --- cada telha com seu tom (fornadas diferentes)
    piece = band * 10 + unit
    tone = np.zeros((n, n))
    for p in np.unique(piece):
        tone[piece == p] = (hash1(int(p) * 7 + variant, 5) - 0.5) * 1.0
    v = v + np.where(capa, tone, tone * 0.4)
        

    ramp_of = np.zeros((n, n), int)               # 0 terra, 1 ocre, 2 cinza, 3 musgo
    if variant == 1:
        # reparo: uma telha nova e clara (ocre) e uma velha e escura (cinza), longe uma da outra
        ramp_of[(band == 0) & (unit == 0)] = 1
        ramp_of[(band == 1) & (unit == 2)] = 2
        v = np.where(ramp_of == 1, v + 0.2, v)
    if variant == 2:
        # telha rachada: o risco desce em zigue-zague pela crista; o pedaço de baixo afunda um tanto
        m = (band == 1) & (unit == 1) & capa
        ys = np.argwhere(m)
        y0 = ys[:, 0].min() + 1
        xc = int(np.argwhere(m & (Y == y0) & inner)[len(np.argwhere(m & (Y == y0) & inner)) // 2][1])
        cr = np.zeros((n, n), bool)
        for i, (dx) in enumerate((0, 0, 1, 1, 2)):
            cr[(y0 + i) % n, (xc + dx) % n] = True
        v = np.where(cr, 0.6, v)
        right = m & (X > xc) & (Y >= y0 + 2)
        v = np.where(right, v - 0.6, v)
        # lasca no lábio de outra telha
        ch = (band == 0) & (unit == 2) & capa & (ly == 5) & (u == w - 1)
        v = np.where(ch, 0.8, v)
    if variant == 3:
        # musgo: só no canal da metade de baixo da fiada, na boca, e uns texels subindo no flanco
        m = np.zeros((n, n), bool)
        for b, k in ((0, 1), (1, 0), (1, 2)):
            sel = (band == b) & (unit == k)
            m |= sel & canal & (ly >= 2)
            m |= sel & inner & (ly >= 6)
        m |= (band == 0) & (unit == 1) & (u == 1) & ((ly == 4) | (ly == 5))
        ramp_of[m] = 3
        v = np.where(m, v * 0.9 + 0.6, v)

    t.fill(TERRA, level=0.0)
    for rid, ramp in ((1, OCRE), (2, CINZA), (3, MUSGO)):
        if (ramp_of == rid).any():
            t.fill(ramp, level=0.0, mask=t.c.where(ramp_of == rid))
    t.vary(np.clip(v, 0.0, 6.0))
    return {"all": t}
