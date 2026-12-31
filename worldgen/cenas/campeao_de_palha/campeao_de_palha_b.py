"""Versão b: já derrubado. A cabeça rolou, a coroa ficou, e alguém pôs uma flor no lugar."""

from mesa.obra.kit import Obra, S

AR = dict(waterlogged=False)
CERCA = dict(north=False, south=False, east=False, west=False, waterlogged=False)


def construir() -> Obra:
    o = Obra("campeao_de_palha_b")
    o.por(0, 0, 0, S("hay_block", axis="x"))
    o.por(1, 0, 0, S("hay_block", axis="x"))
    o.por(3, 0, 1, S("carved_pumpkin", facing="east"))
    o.por(-1, 0, 0, S("yellow_candle", candles=4, lit=False, **AR))
    o.por(0, 0, 2, S("spruce_trapdoor", facing="north", half="bottom", open=False, powered=False, **AR))    # o escudo de tampa
    o.por(2, 0, -1, S("lightning_rod", facing="up", powered=False, **AR))           # a espada, fincada
    o.por(1, 1, 0, S("potted_oxeye_daisy"))
    for x, z in ((-2, 2), (-3, 1), (4, -1)):
        o.por(x, 0, z, S("stone_button", face="floor", facing="north", powered=False))
    return o
