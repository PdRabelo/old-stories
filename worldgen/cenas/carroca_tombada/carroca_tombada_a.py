"""Carroça tombada, versão a: caiu de lado, a roda solta no chão e a carga de abóbora espalhada para o lado da estrada."""

from mesa.obra.kit import Obra, S, papel

ALC = dict(powered=False, waterlogged=False)


def construir() -> Obra:
    o = Obra("carroca_tombada_a")
    # o fundo da carroça virou parede (olha para o sul); as laterais viraram chão e teto
    for x in range(-2, 3):
        o.por(x, 0, 0, S("spruce_planks"))
        o.por(x, 1, 0, S("spruce_planks") if x != 1 else S("stripped_spruce_log", axis="x"))
        o.por(x, 0, 1, S("spruce_slab", type="bottom", waterlogged=False))
        if x < 2:
            o.por(x, 1, 1, S("spruce_trapdoor", facing="south", half="top", open=False, **ALC))
    # as rodas: uma para o ar, a outra largada adiante
    o.por(-1, 1, -1, S("dark_oak_trapdoor", facing="north", half="top", open=True, **ALC))
    o.por(1, 0, -1, S("dark_oak_trapdoor", facing="north", half="bottom", open=True, **ALC))
    o.por(4, 0, 2, S("dark_oak_trapdoor", facing="north", half="bottom", open=False, **ALC))
    # o varal, partido
    o.por(-3, 0, 0, S("stripped_spruce_log", axis="x"))
    o.por(-5, 0, 1, S("stripped_spruce_log", axis="z"))
    # a carga
    o.por(0, 0, 3, S("pumpkin"))
    o.por(2, 0, 4, S("pumpkin"))
    o.por(-2, 0, 3, S("hay_block", axis="x"))
    o.por(-3, 0, 3, papel("barril", face="lying", facing="west"))
    o.por(-3, 0, 2, S("lantern", hanging=False, waterlogged=False))
    return o
