"""Carroça tombada, versão b: ainda de pé, com o canto afundado onde a roda saiu. A lona segurou a carga; falta um saco."""

from mesa.obra.kit import Obra, S, papel

ALC = dict(powered=False, waterlogged=False)


def construir() -> Obra:
    o = Obra("carroca_tombada_b")
    for x in range(-2, 3):
        for z in (-1, 0, 1):
            baixo = x == 2                                                          # a ponta que cedeu
            o.por(x, 0, z, S("spruce_slab", type="bottom" if baixo else "top", waterlogged=False))
    for x in range(-2, 2):                                                          # as laterais
        o.por(x, 1, -1, S("spruce_trapdoor", facing="south", half="bottom", open=True, **ALC))
        o.por(x, 1, 1, S("spruce_trapdoor", facing="north", half="bottom", open=True, **ALC))
    for x, z in ((-2, 2), (-2, -2), (1, -2)):                                       # três rodas no lugar
        o.por(x, 0, z, S("dark_oak_trapdoor", facing="south" if z > 0 else "north", half="bottom", open=True, **ALC))
    o.por(4, 0, 2, S("dark_oak_trapdoor", facing="east", half="bottom", open=False, **ALC))      # e a quarta, no chão
    o.por(-1, 1, 0, papel("barril", face="floor", facing="north"))
    o.por(0, 1, 0, S("hay_block", axis="y"))
    o.por(-2, 1, 0, S("brown_wool"))
    o.por(1, 1, 0, S("brown_carpet"))
    o.por(3, 0, 0, S("composter", level=4))                                         # o cesto que caiu
    o.por(-3, 0, 0, S("stripped_spruce_log", axis="x"))
    o.por(-4, 0, 0, S("stripped_spruce_log", axis="x"))
    o.por(-4, 0, 1, S("lantern", hanging=False, waterlogged=False))
    return o
