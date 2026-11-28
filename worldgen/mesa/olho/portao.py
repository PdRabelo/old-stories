"""As cenas do portão do E1: casas vanilla conhecidas e uma casinha feita com as peças da forja.

O portão: o usuário olha a folha e reconhece "é assim que fica no jogo". A casinha da forja não é uma
construção do piloto (essas são do E2): só junta as peças instaladas para conferir modelo, textura conectada,
luz e escala. A fachada olha para o sul.
"""

from __future__ import annotations

from osw.build.template import State

VANILLA = {
    "casa_media_planicie": "village/plains/houses/plains_medium_house_1",
    "armeiro_planicie": "village/plains/houses/plains_armorer_house_1",
}


def S(nome, **props):
    if ":" not in nome:
        nome = "oldstories:" + nome
    return State.of(nome, **props)


def casinha_da_forja() -> dict:
    b = {}

    def put(x, y, z, s):
        b[(x, y, z)] = s

    tijolo, reboco, enxaimel = S("imperial_brick"), S("town_plaster"), S("half_timber")
    # paredes: 7 x 5, embasamento de tijolo, enxaimel na frente e nos lados, reboco atrás
    for x in range(0, 7):
        for z in range(0, 5):
            borda = x in (0, 6) or z in (0, 4)
            put(x, 0, z, tijolo)
            if borda:
                for y in (1, 2, 3):
                    put(x, y, z, reboco if z == 0 else enxaimel)
    for x, y in ((2, 2), (4, 2)):
        put(x, y, 4, S("clear_glass"))
    put(6, 2, 2, S("stained_glass"))
    put(3, 1, 4, State.of("minecraft:spruce_door", facing="north", half="lower", hinge="left", open="false",
                          powered="false"))
    put(3, 2, 4, State.of("minecraft:spruce_door", facing="north", half="upper", hinge="left", open="false",
                          powered="false"))
    # telhado de duas águas em tijolo, cumeeira ao longo de x, beiral de 1 bloco
    for x in range(-1, 8):
        put(x, 4, 5, S("imperial_brick_stairs", facing="north", half="bottom", shape="straight", waterlogged="false"))
        put(x, 4, -1, S("imperial_brick_stairs", facing="south", half="bottom", shape="straight", waterlogged="false"))
        put(x, 5, 4, S("imperial_brick_stairs", facing="north", half="bottom", shape="straight", waterlogged="false"))
        put(x, 5, 0, S("imperial_brick_stairs", facing="south", half="bottom", shape="straight", waterlogged="false"))
        put(x, 6, 3, S("imperial_brick_stairs", facing="north", half="bottom", shape="straight", waterlogged="false"))
        put(x, 6, 1, S("imperial_brick_stairs", facing="south", half="bottom", shape="straight", waterlogged="false"))
        put(x, 7, 2, S("imperial_brick_slab", type="bottom", waterlogged="false"))
    for x in range(0, 7):
        for z in range(0, 5):
            put(x, 4, z, tijolo if x in (0, 6) else b.get((x, 4, z), tijolo))
        for z in range(1, 4):
            if x in (0, 6):
                put(x, 5, z, reboco)
        if x in (0, 6):
            put(x, 6, 2, reboco)
    # toras na frente dos cantos e a viga por cima
    for x in (-1, 7):
        for y, parte in enumerate(("base", "middle", "middle", "top")):
            put(x, y, 5, S("dark_log_pillar", part=parte))
    partes = ["end_a"] + ["middle"] * 7 + ["end_b"]
    for i, x in enumerate(range(-1, 8)):
        if x in (-1, 7):
            continue
        put(x, 3, 5, S("dark_log_beam", axis="x", part=partes[i]))
    # placa do ferreiro e lanterna na parede da frente
    put(1, 2, 5, S("smith_sign", face="wall", facing="south"))
    put(5, 2, 5, S("wall_lantern", face="wall", facing="south"))
    # na frente: parapeito, mesa e banco, barril
    for i, parte in enumerate(("left", "middle", "right")):
        put(i, 0, 8, S("wooden_railing", facing="north", part=parte))
    for i, parte in enumerate(("left", "right")):
        put(4 + i, 0, 8, S("tavern_table", facing="north", part=parte))
        put(4 + i, 0, 9, S("tavern_bench", facing="north", part=parte))
    put(7, 0, 7, S("barrel", face="floor", facing="south"))
    # dentro: mesa de molde e barril deitado
    put(1, 1, 1, S("mold_table"))
    put(5, 1, 1, S("barrel", face="lying", facing="east"))
    put(3, 1, 2, S("wall_lantern", face="floor", facing="south"))
    return b
