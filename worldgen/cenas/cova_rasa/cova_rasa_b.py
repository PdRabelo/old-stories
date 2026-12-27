"""Cova rasa, versão b: três covas, a do meio pequena. O capim já cobriu a mais velha."""

from mesa.obra.kit import Obra, S

MURO = dict(up=True, north="none", south="none", east="none", west="none", waterlogged=False)


def construir() -> Obra:
    o = Obra("cova_rasa_b")
    for x, fundo in ((-2, "podzol"), (0, "coarse_dirt"), (2, "coarse_dirt")):
        for z in range(0, 2 if x == 0 else 3):
            o.por(x, -1, z, S(fundo, snowy=False) if fundo == "podzol" else S(fundo))
    o.por(-2, 0, -1, S("mossy_cobblestone_wall", **MURO))
    o.por(-2, 0, 1, S("fern"))
    o.por(-2, 0, 2, S("fern"))
    o.por(0, 0, -1, S("cobblestone_wall", **MURO))
    o.por(0, 0, 0, S("allium"))
    o.por(2, 0, -1, S("spruce_fence", north=False, south=False, east=False, west=False, waterlogged=False))
    o.por(2, 1, -1, S("spruce_fence", north=False, south=False, east=False, west=False, waterlogged=False))
    o.por(2, 0, 0, S("cornflower"))
    o.por(3, 0, 2, S("cobblestone_slab", type="bottom", waterlogged=False))
    return o
