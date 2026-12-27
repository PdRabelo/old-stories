"""Fogueira apagada, versão a: o acampamento de um só. A manta ainda estendida e a panela virada: saiu correndo."""

from mesa.obra.kit import Obra, S


def construir() -> Obra:
    o = Obra("fogueira_apagada_a")
    o.por(0, 0, 0, S("campfire", lit=False, facing="south", signal_fire=False, waterlogged=False))
    for x, z, s in ((-1, 0, "stone_button"), (1, 1, "stone_button")):              # as pedras do fogo que rolaram
        o.por(x, 0, z, S(s, face="floor", facing="north", powered=False))
    for x in (0, 1, 2):                                                             # o tronco de sentar
        o.por(x - 1, 0, -2, S("stripped_spruce_log" if x == 1 else "spruce_log", axis="x"))
    o.por(3, 0, 0, S("brown_carpet"))                                               # a manta
    o.por(3, 0, 1, S("brown_carpet"))
    o.por(3, 0, 2, S("white_carpet"))
    o.por(1, 0, 2, S("cauldron"))                                                   # a panela, longe do fogo
    o.por(-2, 0, 1, S("oak_trapdoor", facing="north", half="bottom", open=False, powered=False, waterlogged=False))
    o.por(-2, 0, 2, S("dead_bush"))
    return o
