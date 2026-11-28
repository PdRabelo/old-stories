"""Tábua do Arquipélago: madeira clara das palafitas e dos cascos, gasta pelo sal.

V3 (FORJA_ITENS_V3, passo 7, lote C): cor livre, quatro tábuas de 4 px e 16 de comprimento, cada uma com
um corte em lugar sorteado (a medida que o jogador reconhece como "tábua"), cada tábua com seu tom, veio
contínuo com ondulação ao longo dela, junta funda mas não preta, cavilha perto de alguns cortes (casco
de barco) e 3 variantes; o nó aparece só numa delas, para não virar grade na parede.
"""
from forge.block.core import Tile

META = dict(name="Tábua do Arquipélago", name_en="Archipelago plank", kind="cube_all", sound="wood",
            desc="Madeira clara das vilas em palafitas. Veio longo, cavilhas e junta escura.",
            variants=3, family=["slab", "stairs", "fence", "fence_gate"])


def build(variant=0):
    t = Tile("archipelago_plank", color="free", material="plank", hue_shift=(-8, 6))
    # Couro → Pergaminho velho com menos croma: madeira clara desbotada pelo sol e pelo sal.
    t.rs.ramp("madeira_sal", ["b", "c", "d", "e"], chroma=0.72, light=0.02)
    c = t.c
    labels, _ = c.planks(height=4, seed=4 + 5 * variant, cuts=0)
    body = labels > 0
    s = 6 + 7 * variant
    t.patches(labels, "madeira_sal", level=0.62, bevel=0.25, bevel_dark=0.35, tone=0.30, grain=0.0,
              seed=s, gap_level=0.20, joint="deep", deep=0.25, inner=0.0,
              cracks=0.3, notch=0.4)
    # Veio: linhas escuras contínuas ao longo da tábua, com uma onda por tile; fase sorteada por tábua.
    g = c.grain_lines(labels, spacing=3.0, wave=0.9, waves=1, seed=8 + variant)
    t.vary(g, 0.32, mask=body)
    t.vary(c.clusters(period=8, seed=40 + variant, levels=3, min_size=3), 0.08, mask=body)
    # Cavilhas: um ponto escuro logo depois do corte, em metade das tábuas.
    for row in range(4):
        if (row * 7 + variant * 3) % 2:
            continue
        y = row * 4 + 2
        xs = [x for x in range(16) if labels[y, x] == 0]
        if xs:
            x = (xs[0] + 2) % 16
            t.mark(c.rect(x, y, x, y), -1.1)
    # Nó: só na variante 2, um olho escuro esticado ao longo do veio.
    if variant == 2:
        knot = c.ellipse((10.5, 9.5), (1.5, 0.8))
        t.blob(knot, "madeira_sal", level=0.30, profile="round", depth=1.2, relief=0.6)
    return {"all": t}
