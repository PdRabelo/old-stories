"""Portão da Granja das Ervas (portao_leste): duas colunas redondas de pedra enfeitadas e folhas abertas de madeira.

Colunas de seção em cruz (redondas, não quadradas), com soco chanfrado, fuste de pedras alternadas, faixa lavrada,
capitel que se abre em mísulas e remate (lanterna). Verga em arco de escadas e tora. Os trechos de muro baixo nascem das
colunas e se perdem em pedra caída. Eixo da passagem: x. Coordenadas: x leste, z sul, y=0 piso do vão.
"""

from __future__ import annotations

from mesa.obra.granja import coluna, muro_baixo
from mesa.obra.kit import Obra, S, mistura
from mesa.obra.lugar import no_lugar

EIXO = "x"
ESTILO = "lanterna"
BR = dict(shape="straight", waterlogged=False)


def construir() -> Obra:
    o = Obra("portao_leste")
    L = no_lugar(o)
    L.assentar(0, 10, 0, 10, como="mediana", acima=0)
    L.vestir(o, -12, 24, -12, 24)
    o.frente = "oeste" if EIXO == "x" else "sul"
    pedra = mistura(o, {S("cobblestone"): 5, S("mossy_cobblestone"): 2, S("stone_bricks"): 3}, "pedra")
    c = [(1, 1), (1, 9)] if EIXO == "x" else [(1, 1), (9, 1)]
    for cx, cz in c:
        coluna(o, cx, cz, ESTILO, pedra)
    vao = [(1, z) for z in range(3, 8)] if EIXO == "x" else [(x, 1) for x in range(3, 8)]
    for (x, z) in vao:                                              # chão do vão: terra batida
        o.por(x, o.g(x, z), z, S("dirt_path") if (x + z) % 3 else S("coarse_dirt"))
    for (x, z) in vao:                                              # verga: tora no alto, escadas de arco nas pontas
        o.por(x, 5, z, S("stripped_dark_oak_log", axis="z" if EIXO == "x" else "x"))
    a, b = vao[0], vao[-1]
    f1, f2 = ("south", "north") if EIXO == "x" else ("east", "west")
    for (x, z), f in ((a, f1), (b, f2)):
        o.por(x, 4, z, S("dark_oak_stairs", facing=f, half="top", **BR))
    mx, mz = vao[len(vao) // 2]
    o.por(mx, 4, mz, S("lantern", hanging=True, waterlogged=False))
    if EIXO == "x":                                                 # folhas abertas de portão grande
        for z in (3, 7):                                            # as folhas, abertas para fora
            for x in range(2, 5):
                for y in range(1, 4):
                    o.por(x, y, z, S("stripped_dark_oak_log", axis="x") if (y in (1, 3) or x in (2, 4) and False)
                          else S("spruce_planks") if x != 3 else S("dark_oak_planks"))
                o.por(x, 2, z, S("stripped_dark_oak_log", axis="x") if x == 3 else S("spruce_planks"))
            o.por(2, 4, z, S("dark_oak_slab", type="bottom", waterlogged=False))
        muro_baixo(o, [(1, z) for z in range(-8, -1)][::-1] + [(1, z) for z in range(12, 20)], pedra, quebra=0.25)
    else:
        for x in (3, 4, 6, 7):
            o.por(x, 1, 1, S("spruce_fence_gate", facing="south", open=True, in_wall=False, powered=False))
        muro_baixo(o, [(x, 1) for x in range(-8, -1)][::-1] + [(x, 1) for x in range(12, 20)], pedra, quebra=0.25)
    return o
