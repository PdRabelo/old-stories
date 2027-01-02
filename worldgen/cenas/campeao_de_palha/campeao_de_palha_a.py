"""Versão a: o campeão no meio da roda de pedrinhas. Cada pedra é uma criança que já foi pega."""

from mesa.obra.kit import Obra, S, papel

AR = dict(waterlogged=False)
CERCA = dict(north=False, south=False, east=False, west=False, waterlogged=False)


def construir() -> Obra:
    o = Obra("campeao_de_palha_a")
    o.por(0, 0, 0, S("spruce_fence", **CERCA))                                      # uma perna só: é boneco, não é torre de feno
    o.por(0, 1, 0, S("hay_block", axis="y"))
    o.por(0, 1, -1, S("red_wall_banner", facing="north"))                           # a capa
    o.por(0, 2, 0, S("carved_pumpkin", facing="south"))
    o.por(0, 3, 0, S("yellow_candle", candles=4, lit=False, **AR))                  # a coroa
    o.por(1, 1, 0, S("spruce_fence", **{**CERCA, "west": True}))
    o.por(-1, 1, 0, S("spruce_fence", **{**CERCA, "east": True, "west": True}))
    o.por(-2, 1, 0, S("lightning_rod", facing="west", powered=False, **AR))         # a espada de pau, em riste
    for x, z in ((-3, 0), (-2, 3), (0, 3), (2, 2), (3, 0), (2, -2), (-2, -2)):
        o.por(x, 0, z, papel("seixo", face="floor", facing="north", look=(x * 3 + z) % 5))
    return o
