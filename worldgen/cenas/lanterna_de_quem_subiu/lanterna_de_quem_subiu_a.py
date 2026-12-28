"""Versão a: a canoa puxada para a margem, com flores secas, a lanterna no banco e um banquinho para quem espera."""

from mesa.obra.kit import Obra, S

AR = dict(waterlogged=False)
CERCA = dict(north=False, south=False, east=False, west=False, waterlogged=False)


def construir() -> Obra:
    o = Obra("lanterna_de_quem_subiu_a")
    for x in range(-2, 3):                                                          # o casco, de proa para o rio
        o.por(x, 0, 0, S("spruce_slab", type="bottom", **AR))
        for z, f in ((-1, "south"), (1, "north")):
            if abs(x) < 2:
                o.por(x, 0, z, S("spruce_stairs", facing=f, half="bottom", shape="straight", **AR))
    o.por(-3, 0, 0, S("spruce_stairs", facing="east", half="bottom", shape="straight", **AR))
    o.por(3, 0, 0, S("spruce_stairs", facing="west", half="bottom", shape="straight", **AR))
    o.por(3, 1, 0, S("lantern", hanging=False, **AR))
    o.por(-1, 0, 2, S("potted_dead_bush"))
    o.por(1, 0, 2, S("potted_blue_orchid"))
    o.por(4, 0, 2, S("spruce_trapdoor", facing="north", half="top", open=False, powered=False, **AR))   # o banquinho
    return o
