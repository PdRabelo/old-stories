"""Poço da Granja das Ervas: poço de pedra com telhadinho, roldana e bica para o tanque da horta.

Silhueta: anel de pedra de 3x3 (cantos cheios), dois esteios altos de tora com viga de roldana, telhadinho de uma
água em escada, corrente com balde (caldeirão com água). Uma bica de pedra (escada) leva ao tanque ao lado.
Coordenadas: x leste, z sul, y=0 = topo do anel. 3x3 (mais o tanque a leste).
"""

from __future__ import annotations

from mesa.obra import desgaste as dg
from mesa.obra.granja import folhagem_no_telhado, telha_viva
from mesa.obra.encaixe import fundacao
from mesa.obra.kit import Obra, S, mistura
from mesa.obra.lugar import no_lugar
from mesa.obra.modulos import pilar, viga
from mesa.obra.telhado import Telhado


def construir() -> Obra:
    o = Obra("poco_da_granja")
    L = no_lugar(o)
    L.assentar(0, 2, 0, 2, como="max")
    L.vestir(o, -8, 12, -8, 12)
    o.frente = "sul"
    pedra = mistura(o, {S("cobblestone"): 5, S("mossy_cobblestone"): 2, S("stone_bricks"): 2}, "pedra")
    fundacao(o, 0, 2, 0, 2, 0, pedra)
    for x in range(3):
        for z in range(3):
            if (x, z) == (1, 1):
                o.por(x, -1, z, S("water", level=0))                    # o espelho de água
                for y in (-2, -3):
                    o.por(x, y, z, S("water", level=0))
                continue
            o.por(x, 0, z, pedra(x, 0, z))
            o.por(x, 1, z, pedra(x, 1, z) if (x, z) in ((0, 0), (2, 0), (0, 2), (2, 2)) else
                  S("cobblestone_slab", type="bottom", waterlogged=False))
    for z in (0, 2):                                                    # esteios da roldana
        pilar(o, 0, z, 2, 4)
        pilar(o, 2, z, 2, 4)
    viga(o, "x", 0, 2, 5, 0); viga(o, "x", 0, 2, 5, 2)
    for z in (0, 1, 2):
        o.por(1, 5, z, S("stripped_dark_oak_log", axis="z"))             # a viga da roldana
    o.por(1, 4, 1, S("chain", axis="y"))
    o.por(1, 3, 1, S("chain", axis="y"))
    o.por(1, 2, 1, S("water_cauldron", level=3))                          # o balde
    tel = Telhado()
    tel.volume("teto", -1, 3, -1, 3, 5, forma="duas_aguas", eixo="z", perfil="reto", telha="spruce",
               forro=S("spruce_planks"), pontas=True)
    tel.assentar(o, contorno="stone_brick", onde=("empena", "cumeeira"),
                 troca=telha_viva(o, "spruce", [("dark_oak", 0.0, 0.35), ("mossy_cobblestone", 0.75, 1.01)], remendo=0.1))
    folhagem_no_telhado(o, tel, chance=0.12, musgo=0.2)
    # bica e tanque (a leste)
    o.por(3, 1, 1, S("stone_brick_stairs", facing="west", half="top", shape="straight", waterlogged=False))
    for z in (0, 1, 2):
        o.por(4, 0, z, pedra(4, 0, z))
        o.por(5, 0, z, pedra(5, 0, z))
    for x in (4, 5):
        for z in (0, 2):
            o.por(x, 1, z, pedra(x, 1, z))
    o.por(5, 1, 1, pedra(5, 1, 1))
    o.por(4, 1, 1, S("water", level=0))
    dg.musgo_na_base(o, ate_y=1, chance=0.5)
    o.aceitar("alvo:1,2,1", "o balde da roldana é enfeite pendurado sobre o poço, ninguém o alcança")
    return o
