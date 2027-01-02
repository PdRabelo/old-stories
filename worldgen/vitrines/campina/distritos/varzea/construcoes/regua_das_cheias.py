"""A régua das cheias: um poste alto demais, com uma canoa encalhada na ponta.

Ficha: a cada cheia a vila prega uma tábua na altura em que a água parou. A maior não precisou de tábua: quando o rio baixou, a canoa tinha ficado lá em cima,
na mesma altura do casco da taverna, e ninguém a desceu. Numa das marcas só restam os pregos. Pergunte de que ano era, e mudam de assunto.

Coordenadas: x leste, z sul, y=0 o nível do remanso (62); o poste é (0, 0). A trilha passa ao norte, em z -6..-2.
"""

from __future__ import annotations

import math

from mesa.obra import natureza as nt
from mesa.obra.encaixe import rejunte
from mesa.obra.kit import Obra, S, papel
from mesa.obra.lugar import no_lugar

VISTAS = {
    "trilha": dict(olho=[-9, "+1.7", -2], alvo=[0, 8, 0], fov=80),
    "volta": dict(olho=[8, "+1.7", -7], alvo=[0, 8, 0], fov=80),
    "pe": dict(olho=[3, "+1.7", -5], alvo=[-0.4, 7, 0], fov=78),
}
CHEIA = 13                                          # y da canoa: a cumeeira da taverna (75)


def construir() -> Obra:
    o = Obra("regua_das_cheias")
    L = no_lugar(o, piso=62)
    L.vestir(o, -16, 16, -16, 14)
    g = o.g(0, 0)
    nt.chao(o, [c for c in nt.faixa([(-3, -4), (0, -1), (3, -4)], 4.6, o)], [("packed_mud", 3), ("coarse_dirt", 3), ("grass_block", 2), ("moss_block", 1)], "pe")
    rocha = lambda x, y, z: S("mossy_cobblestone" if o.ruido("limo", x + y, z, 1.8) > 0.55 else "cobblestone" if o.ruido("seixo", x, z + y, 1.5) > 0.5 else "andesite")
    for c, r in (((0.2, g + 0.6, 0.4), (1.9, 1.3, 1.6)), ((-2.0, g + 0.2, 1.4), (1.2, 1.0, 1.0)), ((2.1, g + 0.1, 1.2), (1.0, 0.9, 1.3))):          # as pedras que o calçam
        nt.pedra(o, c, r, rocha, f"calco{c[0]}", 0.4)
    for y in range(g, CHEIA - 1):
        o.por(0, y, 0, S("stripped_spruce_log", axis="y") if o.ruido("casca", 0, y, 2.0) < 0.62 else S("spruce_log", axis="y"))
    o.por(0, CHEIA - 1, 0, S("spruce_fence", waterlogged=False))

    # as tábuas: cada uma numa altura, numa face e numa madeira
    lado = {"north": (0, -1), "south": (0, 1), "east": (1, 0), "west": (-1, 0)}
    for y, f, pau in ((g + 3, "north", "birch"), (g + 4, "west", "spruce"), (g + 4, "north", "oak"), (g + 6, "north", "spruce"), (g + 6, "east", "oak"), (g + 7, "west", "birch")):
        if y >= CHEIA - 1:
            continue
        i, j = lado[f]
        if not o.cheio(i, y, j):
            o.por(i, y, j, S(f"{pau}_trapdoor", facing=f, half="bottom", open=True, powered=False, waterlogged=False))
    o.por(0, g + 5, -1, S("oak_button", face="wall", facing="north", powered=False))         # os pregos da que arrancaram

    # a canoa que o rio deixou, atravessada, com a proa um pouco para a água
    for k, x in enumerate(range(-3, 3)):
        o.por(x, CHEIA, 0, papel("canoa", face="floor", facing="east" if k == 5 else "west", look=k))

    # embaixo: onde se senta para contar, e o que a última deixou
    por = lambda x, z, s, h=1: o.por(x, o.g(x, z) + h, z, s, so_vazio=True)
    for x in (-3, -2):
        por(x, -1, papel("banco", facing="north", part="single"))
    por(3, -2, papel("galho", face="floor", facing="north", look=2))
    for x, z, k in ((1, -3, 0), (2, -1, 3), (-1, -3, 2), (-4, -2, 4)):
        por(x, z, papel("seixo", face="floor", facing="north", look=k))
    for x, z in ((-3, 3), (3, 3), (4, 1), (-5, 0), (1, 3)):
        nt.planta(o, x, z, papel("moita", face="floor", facing="south") if math.hypot(x, z) > 4 else S("fern"))
    o.nota("a régua das cheias (a céu aberto): a marca mais alta é a própria canoa, na altura do telhado da taverna")
    rejunte(o)
    return o
