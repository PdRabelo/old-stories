"""Cova rasa, versão a: uma cova só, com a pedra torta e uma vela ainda acesa."""

from mesa.obra.kit import Obra, S


def construir() -> Obra:
    o = Obra("cova_rasa_a")
    for z in (0, 1, 2):
        o.por(0, -1, z, S("coarse_dirt" if z != 1 else "rooted_dirt"))
    o.por(0, 0, -1, S("mossy_cobblestone_wall", up=True, north="none", south="none", east="none", west="none", waterlogged=False))
    o.por(0, 0, 0, S("candle", candles=1, lit=True, waterlogged=False))
    o.por(1, 0, 0, S("poppy"))
    o.por(-1, 0, 1, S("oxeye_daisy"))
    o.por(1, 0, 2, S("cobblestone_slab", type="bottom", waterlogged=False))
    return o
