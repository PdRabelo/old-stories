"""Versão a: um varal comprido, três lençóis e, na ponta, uma peça pequena. A tina ainda cheia embaixo."""

from mesa.obra.kit import Obra, S

AR = dict(waterlogged=False)
CERCA = dict(north=False, south=False, east=False, west=False, waterlogged=False)


def construir() -> Obra:
    o = Obra("varal_do_rio_a")
    for x in (-4, 4):
        for y in range(3):
            o.por(x, y, 0, S("spruce_fence", **CERCA))
    for x in range(-3, 4):
        o.por(x, 2, 0, S("chain", axis="x", **AR))
    for x, cor in ((-3, "white"), (-1, "light_gray"), (1, "white")):
        o.por(x, 2, 1, S(f"{cor}_wall_banner", facing="south"))            # por cima da corda
    o.por(3, 2, 1, S("light_blue_wall_banner", facing="south"))                     # a de criança
    o.por(-2, 0, 3, S("water_cauldron", level=2))
    o.por(-1, 0, 3, S("barrel", facing="up", open=True))
    o.por(2, 0, 3, S("white_carpet"))                                               # a que o vento levou
    return o
