"""Tijolo do Antigo Império: a pedra cortada que aparece nas ruínas de todo o mapa.

V3 (FORJA_ITENS_V3, passo 7, lote C): cor livre, tijolo fino e comprido (16x4, como o tijolo romano, que
lê "império antigo" e não repete a pedra lavrada do vanilla), junta funda em dois tons, cada tijolo com
seu tom, lascas e rachaduras sorteadas por tijolo, aglomerados de pedra em vez de grão e 3 variantes que o
blockstate sorteia por posição.
"""
from forge.block.core import Tile

META = dict(name="Tijolo imperial", name_en="Imperial brick", kind="cube_all", sound="stone",
            desc="Pedra cortada do Antigo Império. Base das ruínas em qualquer região.",
            variants=3, family=["slab", "stairs", "vertical_slab", "wall"])


def build(variant=0):
    t = Tile("imperial_brick", color="free", material="brick", hue_shift=(-10, 6))
    # Ferro da casa, um pouco mais claro e menos saturado: pedra cinza-azulada gasta, não metal.
    t.rs.ramp("pedra_imperial", "ferro", chroma=0.8, light=0.05)
    c = t.c
    labels, _ = c.bricks(bw=16, bh=4, offset=0.5)
    s = 11 + 13 * variant
    # Cada tijolo com seu tom; bisel claro em cima/esquerda e escuro embaixo/direita; junta funda
    # (horizontal na sombra do tijolo de cima, vertical um pouco mais clara).
    t.patches(labels, "pedra_imperial", level=0.62, bevel=0.3, bevel_dark=0.35, tone=0.35, grain=0.0,
              seed=s, gap_level=0.30, joint="deep", deep=0.45, inner=0.2,
              chips=0.5, cracks=0.35, notch=0.6)
    # Aglomerados: manchas de 3+ texels de tons vizinhos dentro do tijolo (o "pedregulho" do vanilla).
    body = labels > 0
    t.vary(c.clusters(period=4, seed=31 + variant, levels=4, min_size=3), 0.14, mask=body)
    # Mica rara: um ou outro texel claro, só no tijolo.
    t.speckle(0.02, +0.5, seed=21 + variant, mask=c.where(body))
    return {"all": t}
