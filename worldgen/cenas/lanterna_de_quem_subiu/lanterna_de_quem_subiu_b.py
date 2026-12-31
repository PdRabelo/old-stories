"""Versão b: sem canoa. Só o poste onde ela ficava amarrada, a corda solta, a lanterna e uma marca por noite."""

from mesa.obra.kit import Obra, S

AR = dict(waterlogged=False)
CERCA = dict(north=False, south=False, east=False, west=False, waterlogged=False)


def construir() -> Obra:
    o = Obra("lanterna_de_quem_subiu_b")
    for y in range(3):
        o.por(0, y, 0, S("stripped_spruce_log", axis="y"))
    o.por(1, 2, 0, S("spruce_fence", **{**CERCA, "west": True}))
    o.por(1, 1, 0, S("lantern", hanging=True, **AR))
    o.por(0, 1, 1, S("tripwire_hook", facing="south", attached=False, powered=False))
    o.por(-1, 2, 0, S("spruce_fence", **{**CERCA, "east": True}))
    o.por(-1, 1, 0, S("oldstories:willow_rope", part="single"))                     # a amarra, cortada
    for x, z, n in ((-1, 0, 4), (-1, 1, 3), (0, 1, 2)):                             # velas gastas: uma por noite de espera
        o.por(x, 0, z, S("candle", candles=n, lit=False, **AR))
    o.por(2, 0, 1, S("spruce_stairs", facing="east", half="bottom", shape="straight", **AR))
    return o
