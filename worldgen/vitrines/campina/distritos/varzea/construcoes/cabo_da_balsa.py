"""O cabo da balsa: a outra margem. Um estrado no junco, o mourão com as rodas por onde a corda passa, e o sino de chamar.

Ficha: quem vem da Abadia ou da vila mineira chega por aqui e espera. A corda é a de Sereveth, e leva um fio vermelho no meio. O banco tem uma tábua nova
e uma velha: Orren só trocou o lado em que os outros sentam.

Coordenadas: x leste, z sul, y=0 o chão da margem (62). O rio começa em z=3; a corda corre em x=0, a y=2, até a balsa (z 28).
"""

from __future__ import annotations

from mesa.obra.encaixe import rejunte
from mesa.obra.kit import Obra, S, mistura, papel
from mesa.obra.lugar import no_lugar

VISTAS = {
    "chega": dict(olho=[-5, "+1.8", -5], alvo=[1.5, 2.2, 5], fov=78),
    "tabuado": dict(olho=[2.5, 2.7, 6.3], alvo=[-0.5, 2.2, 0], fov=78),
    "rio": dict(olho=[-5, 2.4, 9], alvo=[1, 2, 1], fov=78),
}


def construir() -> Obra:
    o = Obra("cabo_da_balsa")
    L = no_lugar(o, piso=62)
    L.vestir(o, -12, 14, -16, 30)
    taboa = mistura(o, {S("spruce_planks"): 5, S("oldstories:archipelago_plank"): 3}, "estrado")
    tora = lambda eixo="y": S("dark_oak_log", axis=eixo)

    # o estrado, com a beirada comida
    for x in range(-1, 6):
        for z in range(-1, 7):
            if (x, z) in ((5, 6), (5, -1), (4, 6)):
                continue
            o.por(x, 0, z, tora("x") if z in (1, 5) else taboa(x, 0, z))
            o.ar(x, 1, z)                                                                    # nem junco nem flor em cima da tábua
    for x, z in ((-1, 1), (5, 1), (-1, 4), (5, 5), (2, 6)):
        for y in range(o.g(x, z) + 1, 0):
            o.por(x, y, z, tora())
    for x in (5,):
        for y in range(1, 3):
            o.por(x, y, 5, papel("estaca", part="bottom" if y == 1 else "top"))

    for k in range(25):                                                                      # o caminho pisado, da estrada do norte até o estrado
        t = k / 24
        cx, cz = -7 + 9 * t + 1.2 * (4 * t * (1 - t)), -13 + 11.4 * t
        for x in range(round(cx) - 1, round(cx) + 2):
            if o.ruido("pisado", x, round(cz), 1.7) < 0.78:
                o.por(x, o.g(x, round(cz)), round(cz), S("dirt_path") if o.ruido("pisado", x, round(cz), 1.7) < 0.46 else S("coarse_dirt"))

    # o mourão, as rodas e a corda
    for y in range(0, 5):
        o.por(0, y, 1, tora())
    o.por(0, 1, 0, S("dark_oak_stairs", facing="south", half="bottom", shape="straight", waterlogged=False))
    o.por(-1, 2, 1, papel("roda", face="wall", facing="west", look=0))
    o.por(1, 2, 1, papel("roda", face="wall", facing="east", look=1))
    MEIO = 15
    for z in range(2, 29):
        if z == MEIO:
            continue
        o.por(0, 2, z, S("dark_oak_fence", waterlogged=False, north=True, south=True) if z in (8, 22) else papel("corda_balsa", axis="z", part="single"))
    for y in range(o.g(0, MEIO) + 1, 4):                                                     # a estaca do meio do rio, com a luz de quem atravessa de noite
        o.por(0, y, MEIO, tora())
    o.por(0, 4, MEIO, S("lantern", hanging=False, waterlogged=False))
    o.por(-1, 1, MEIO, papel("cogumelo_tronco", face="wall", facing="west", look=1))

    # o sino, o banco e o que espera a balsa
    for y in range(1, 5):
        o.por(4, y, 0, papel("tora_redonda_pilar", part="single"))
    for x in (2, 3):                                                                         # o braço do sino é fino: o que se lê de longe é o sino
        o.por(x, 4, 0, papel("tora_redonda_viga", axis="x", part="single"))
    o.por(2, 3, 0, S("bell", attachment="ceiling", facing="north", powered=False))
    o.por(4, 3, 1, papel("lanterna_parede", face="wall", facing="south"))
    for z in (2, 3):
        o.por(5, 1, z, papel("banco", facing="west", part="single"))
    o.por(3, 1, 5, papel("barril", face="floor", facing="north"))
    o.por(4, 1, 5, papel("barril", face="lying", facing="west"))
    o.por(4, 1, 4, S("hay_block", axis="x"))
    o.por(2, 1, 5, papel("rolo_corda", face="floor", facing="west", look="rolo"))
    o.por(4, 2, 4, papel("cesto", face="floor", look="fundo"))
    o.nota("o embarque do norte (a céu aberto): o sino de chamar, o banco, e a carga que veio de fora esperando a balsa")
    rejunte(o)
    for x in (4, 5):                                                                         # a margem chega até a tábua
        for y in range(o.g(x, 6) + 1, 1):
            o.por(x, y, 6, S("grass_block", snowy=False) if y == 0 else S("dirt"))
    return o
