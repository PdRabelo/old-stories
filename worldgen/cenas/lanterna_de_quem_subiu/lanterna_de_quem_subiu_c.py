"""A lanterna marca a escada do barranco e o pequeno embarcadouro."""

from mesa.obra.kit import Obra, S


def construir() -> Obra:
    o = Obra("lanterna_de_quem_subiu_c")
    o.nivel_agua = -7
    o.agua = {(x, z) for x in range(1, 11) for z in range(-1, 2)}
    o.chao_teste = {(x, z): -8 if (x, z) in o.agua else -1
                    for x in range(-2, 12) for z in range(-1, 2)}
    for z in (-1, 0, 1):
        for x in range(1, 7):
            y = -x
            o.por(x, y, z, S("spruce_stairs", facing="west", half="bottom", shape="straight", waterlogged=False))
            for suporte in range(-7, y):
                o.por(x, suporte, z, S("mossy_cobblestone" if x < 4 else "stripped_spruce_log",
                                        **({} if x < 4 else {"axis": "y"})))
        for x in range(7, 11):
            o.por(x, -7, z, S("spruce_planks"))
    for x, z in ((0, -1), (7, -1), (10, 1)):
        deck = -1 if x == 0 else -7
        for y in range(deck, deck + 2):
            o.por(x, y, z, S("stripped_spruce_log", axis="y"))
    o.por(0, 1, -1, S("lantern", hanging=False, waterlogged=False))
    o.por(8, -6, -1, S("barrel", facing="up", open=False))
    return o
