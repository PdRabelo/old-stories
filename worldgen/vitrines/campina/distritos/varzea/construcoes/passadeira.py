"""A passadeira: do mercado para a rua, a pé enxuto.

Ficha: quem comprava na folha voltava com o peixe na cabeça e a água no peito. Ninguém combinou de fazer ponte: cada um que se cansou amarrou um pedaço. Os dois
troncos são do mateiro, a grade é de um estrado de feira, e a porta foi Vaelis que pôs. Continua sendo porta: se o dono aparecer, leva.

Coordenadas: x leste, z sul; y=0 a tona (62), que é o piso. A folha acaba em x=-2 e a margem começa em x=3, um degrau acima.
"""

from __future__ import annotations

from mesa.obra import natureza as nt
from mesa.obra.encaixe import rejunte
from mesa.obra.kit import Obra, S, papel
from mesa.obra.lugar import no_lugar

VISTAS = {
    "folha": dict(olho=[-8, 2.7, 1], alvo=[3, 1.2, 0], fov=76),
    "rua": dict(olho=[8, "+1.7", 2], alvo=[-2, 1, 0], fov=76),
}


def construir() -> Obra:
    o = Obra("passadeira")
    L = no_lugar(o, piso=62)
    L.vestir(o, -10, 12, -10, 10)
    # balsa 1: o estrado de feira, por cima da beira da folha
    for x in (-2, -1, 0):
        for z in (-1, 0, 1):
            if (x, z) != (0, -1):
                o.por(x, 0, z, S("spruce_planks") if o.ruido("tabua", x * 0.4, z * 1.4, 1.2) < 0.55 else S("oldstories:archipelago_plank"))
            if x > -2 or not o.cheio(x, 1, z):
                o.ar(x, 1, z)
            o.passeio.add((x, 1, z))
    for z in (-2, 2):                                                                        # as boias: um toco de cada lado
        for x in (-1, 0):
            o.por(x, 0, z, S("oak_log" if z < 0 else "stripped_spruce_log", axis="x"))
    # balsa 2: a porta, deitada entre dois troncos
    for x in (1, 2):
        for z in (0, 1, 2):
            o.por(x, 0, z, S("dark_oak_log", axis="z") if z == 2 and x == 1 else S("warped_planks") if z < 2 else S("spruce_planks"))
            o.passeio.add((x, 1, z))
    o.por(2, 0, -1, S("oak_log", axis="x"))
    o.por(1, 0, -1, S("oak_log", axis="x"))
    # o degrau para a margem: sobe-se sem pular
    for z in (0, 1):
        o.por(2, 1, z, S("mud_brick_slab", type="bottom", waterlogged=False))
        if o.cheio(3, 2, z) or not o.g(3, z) >= 2:
            o.ar(3, 2, z)
        o.passeio.add((3, 2, z))
    # a amarração: uma estaca em cada ponta e o rolo que sobrou
    o.por(3, o.g(3, -1) + 1, -1, papel("estaca", part="single", waterlogged=False), so_vazio=True)
    o.por(-2, 0, 2, S("stripped_spruce_log", axis="y"))                                      # do lado da folha ela cresce de dentro da água
    o.por(-2, 1, 2, papel("estaca", part="single", waterlogged=False))
    o.por(0, 1, 2, papel("rolo_corda", face="floor", facing="south", look="dois"), so_vazio=True)
    o.por(-1, 1, 2, papel("barril", face="floor", facing="north"), so_vazio=True)
    o.por(1, 1, 2, papel("cesto", face="floor", look="peixe"), so_vazio=True)                # alguém pousou para amarrar o sapato
    o.por(-1, 1, -2, papel("rede_monte", face="floor", facing="north", look=1), so_vazio=True)
    rejunte(o)
    o.chegada(0, 1, 0)
    o.nota("a passadeira (na água): o caminho seco do mercado para a rua")
    return o
