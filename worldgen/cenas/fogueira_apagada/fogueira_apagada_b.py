"""Fogueira apagada, versão b: o acampamento de três. Um abrigo de lona num galho, lenha cortada e um lugar vazio."""

from mesa.obra.kit import Obra, S

ESC = dict(half="bottom", shape="straight", waterlogged=False)


def construir() -> Obra:
    o = Obra("fogueira_apagada_b")
    o.por(0, 0, 0, S("campfire", lit=False, facing="east", signal_fire=False, waterlogged=False))
    for x, z in ((-1, -1), (1, -1), (-1, 1)):
        o.por(x, 0, z, S("cobblestone_slab", type="bottom", waterlogged=False))
    # o abrigo: dois paus e a lona inclinada, de costas para o vento (norte)
    for x in (-2, 2):
        o.por(x, 0, -3, S("spruce_fence", north=False, south=False, east=False, west=False, waterlogged=False))
        o.por(x, 1, -3, S("spruce_fence", north=False, south=False, east=False, west=False, waterlogged=False))
    for x in range(-2, 3):
        o.por(x, 2, -3, S("white_wool" if x != 1 else "light_gray_wool"))
        o.por(x, 1, -4, S("white_wool"))
        o.por(x, 0, -5, S("white_wool" if x != -1 else "light_gray_wool"))
    for x, cor in ((-1, "green_carpet"), (1, "gray_carpet")):                       # duas camas; a terceira, levaram
        o.por(x, 0, -4, S(cor))
        o.por(x, 0, -3, S(cor))
    for x, z in ((3, 0), (3, 1)):                                                   # a lenha que sobrou
        o.por(x, 0, z, S("spruce_log", axis="x"))
    o.por(3, 1, 0, S("spruce_slab", type="bottom", waterlogged=False))
    o.por(-3, 0, 0, S("spruce_stairs", facing="west", **ESC))
    return o
