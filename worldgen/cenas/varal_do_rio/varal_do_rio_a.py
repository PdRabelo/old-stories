"""Versão A: um varal comprido com roupas variadas e uma tina cheia na beira da estrada."""

from mesa.obra.kit import Obra, S, papel


def construir() -> Obra:
    o = Obra("varal_do_rio_a")
    for x in (-4, 4):
        for y in range(3):
            o.por(x, y, 0, S("stripped_spruce_log", axis="y"))
    for x, look in enumerate((1, 0, 2, 0, 4, 0, 3), start=-3):
        o.por(x, 2, 0, S("oldstories:river_laundry", face="ceiling", facing="north", look=look))
    o.por(-2, 0, 3, S("water_cauldron", level=2))
    o.por(-1, 0, 3, papel("barril", face="floor", facing="north"))
    o.por(2, 0, 3, papel("cesto", face="floor", look="tombado"))                             # a roupa que o vento derrubou
    return o
