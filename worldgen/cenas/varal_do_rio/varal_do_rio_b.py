"""Versão b: a roupa estendida numa cerca baixa, dobrada em pilhas por tamanho, com as botas em fila."""

from mesa.obra.kit import Obra, S

AR = dict(waterlogged=False)
CERCA = dict(north=False, south=False, east=False, west=False, waterlogged=False)


def construir() -> Obra:
    o = Obra("varal_do_rio_b")
    for x in range(-3, 4):
        o.por(x, 0, 0, S("spruce_fence", north=False, south=False, east=x < 3, west=x > -3, **AR))
    for x, cor in ((-3, "white_carpet"), (-2, "light_gray_carpet"), (0, "white_carpet"), (1, "brown_carpet"), (3, "light_blue_carpet")):
        o.por(x, 1, 0, S(cor))
    for x, alto in ((-2, 2), (0, 1)):                                               # as pilhas, por tamanho
        for y in range(alto):
            o.por(x, y, 2, S("white_wool" if y == 0 else "light_gray_carpet"))
    o.por(2, 0, 2, S("composter", level=0))                                         # o cesto
    o.por(-3, 0, 1, S("dark_oak_button", face="floor", facing="north", powered=False))
    o.por(-1, 0, 1, S("dark_oak_button", face="floor", facing="north", powered=False))
    return o
