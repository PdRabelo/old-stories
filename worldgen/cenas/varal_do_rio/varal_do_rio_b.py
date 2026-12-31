"""Versão b: varal curto, com roupas já dobradas e botas embaixo."""

from mesa.obra.kit import Obra, S

def construir() -> Obra:
    o = Obra("varal_do_rio_b")
    for x in (-3, 3):
        for y in range(2):
            o.por(x, y, 0, S("stripped_spruce_log", axis="y"))
    for x, look in enumerate((0, 4, 3, 2, 0), start=-2):
        o.por(x, 1, 0, S("oldstories:river_laundry", face="ceiling", facing="north", look=look))
    for x, alto in ((-2, 2), (0, 1)):                                               # as pilhas, por tamanho
        for y in range(alto):
            o.por(x, y, 2, S("white_wool" if y == 0 else "light_gray_carpet"))
    o.por(2, 0, 2, S("composter", level=0))                                         # o cesto
    o.por(-3, 0, 1, S("dark_oak_button", face="floor", facing="north", powered=False))
    o.por(-1, 0, 1, S("dark_oak_button", face="floor", facing="north", powered=False))
    return o
