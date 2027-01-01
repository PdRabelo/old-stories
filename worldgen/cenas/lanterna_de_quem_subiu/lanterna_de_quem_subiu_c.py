"""A passagem vira ao longo da margem. Um lampião no banco guarda o lugar de quem subiu o rio."""

from mesa.obra.kit import Obra, S, papel


def construir() -> Obra:
    o = Obra("lanterna_de_quem_subiu_c")
    o.nivel_agua = -7
    o.agua = {(x, z) for x in range(1, 14) for z in range(-3, 7)}
    o.chao_teste = {(x, z): -8 if (x, z) in o.agua else -1
                    for x in range(-2, 14) for z in range(-3, 7)}
    # O inspetor usa o.terreno. A bancada plana padrão passaria pelo alto da escada.
    for x in range(-3, 17):
        for z in range(-4, 10):
            if x <= 0:
                o.terreno[x, -1, z] = S("stone")
            else:
                o.terreno[x, o.nivel_agua, z] = S("water", level=0)

    def escada(lado):
        return S("spruce_stairs", facing=lado, half="bottom", shape="straight", waterlogged=False)

    def estaca(x, z, topo):
        for y in range(-10, topo + 1):
            o.por(x, y, z, S("stripped_spruce_log", axis="y"))

    # Da trilha até a curva, mureta de pedra lavada e patamar de madeira.
    # A espera no alto deixou uma clareira pisada olhando para o vão da ilha.
    for x, z in ((-3,5), (-2,5), (-1,5), (-3,6), (-2,6), (-2,7)):
        o.por(x, -1, z, "packed_mud" if x < -1 else "mossy_cobblestone")
    # O lampião do alto diz de longe onde a margem desce. Em volta dele o chão é pisado, sem moita na frente.
    for x, z in ((0,-2), (-1,-2), (-1,-1), (-1,0), (-2,-1), (0,-1)):
        o.por(x, -1, z, "packed_mud" if x < 0 else "mossy_cobblestone")
    o.por(0, 0, -2, S("stripped_spruce_log", axis="y"))
    o.por(0, 1, -2, S("lantern", hanging=False, waterlogged=False))
    for z in range(-1, 2):
        for x in (1, 2):
            for y in range(-8, -x):
                o.por(x, y, z, "mossy_cobblestone")
            o.por(x, -x, z, escada("west"))
        for x in range(3, 6):
            o.por(x, -3, z, "spruce_planks")
    for x in range(3, 6):
        for z in (2, 3, 4):
            o.por(x, -z-1, z, escada("north"))
            o.por(x, -z-2, z, S("spruce_log", axis="x"))
        for z in (5, 6):
            o.por(x, -6, z, "spruce_planks")
    # Duas faixas de circulação. O tablado fica um bloco acima da água.
    for x in range(6, 11):
        for z in range(-1 if x >= 7 else 3, 7):
            o.por(x, -6, z, "spruce_planks")
    for x, z, topo in ((3,-1,-2), (5,-1,-2), (5,1,-3), (3,1,-3), (3,6,-5),
                        (7,6,-6), (10,6,-5), (7,-1,-5), (10,-1,-5)):
        estaca(x, z, topo)
    o.por(4, -2, -1, S("spruce_fence", north=False, south=False, east=True, west=True, waterlogged=False))
    o.por(5, -1, -1, S("lantern", hanging=False, waterlogged=False))
    # Entre os dois pilaretes do norte o tablado fica aberto: dali se passa à folha e, por baixo do arco, à ilha.
    o.por(6, -5, 6, papel("barril", face="floor", facing="north"))
    o.por(10, -5, 5, "potted_blue_orchid")
    # Casco de fundo chato amarrado ao último pilarete, junto à face leste.
    for z in range(0, 5):
        o.por(12, -7, z, S("dark_oak_planks"))
        for x, lado in ((11, "west"), (13, "east")):
            o.por(x, -7, z, escada(lado))
    for z, lado in ((-1, "north"), (5, "south")):
        o.por(12, -7, z, escada(lado))
        o.por(12, -6, z, S("spruce_slab", type="bottom", waterlogged=False))
    o.por(12, -6, 1, S("spruce_slab", type="top", waterlogged=False))
    o.por(12, -5, 1, S("lantern", hanging=False, waterlogged=False))
    return o
