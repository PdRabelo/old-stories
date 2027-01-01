"""Os fios dos achados: da empena da casa até a retranca do barco, por cima da rua d'água, em quatro lances que descem.

Ficha: a casa encheu, e o que o rio trouxe passou para o barco. O caminho entre os dois virou varal. Cada poste foi fincado num ano em que não coube mais, e
nenhum tem a altura do outro. Em cima da folha os objetos descem até a altura dos olhos de quem atravessa.

Coordenadas: x leste, z sul, y=0 a água do remanso (62). O fio corre em z=0, da casa (x 18) ao barco (x -25).
"""

from __future__ import annotations

from mesa.obra.encaixe import rejunte
from mesa.obra.kit import Obra, S, papel
from mesa.obra.lugar import no_lugar

POSTES = ((11, 13), (1, 10), (-16, 9))              # x, topo: o da margem, o do meio, o de perto do barco
LANCES = ((18, 12, 12), (10, 2, 9), (0, -15, 8), (-17, -25, 6))                # de x, até x, a altura do fio
VISTAS = {
    "rua": dict(olho=[22, 6, -9], alvo=[-6, 8, 0], fov=70),
    "folha": dict(olho=[-4, 2.7, -7], alvo=[-7, 6, 1], fov=84),
    "barco": dict(olho=[-22, 6.2, 9], alvo=[6, 9, 0], fov=72),
    "lado": dict(olho=[-3, 7, 30], alvo=[-3, 8, 0], fov=78),
}
# o que pende de cada nó: x, objeto, quantas braças de corda
NOS = ((16, 2, 0), (13, 5, 1), (8, 0, 0), (5, 3, 1), (3, 7, 0), (-2, 1, 2), (-5, 6, 3), (-8, 4, 2), (-11, 2, 3), (-13, 0, 1), (-19, 3, 0), (-22, 5, 1))
ROUPA = {7: 1, 6: 3, -3: 0, -9: 4, -10: 1, -20: 3, -21: 0}
LUZES = {15, 4, -7, -14, -23}


def construir() -> Obra:
    o = Obra("fios_dos_achados")
    L = no_lugar(o, piso=62)
    L.vestir(o, -28, 22, -10, 10)
    pau = lambda eixo="y": S("stripped_spruce_log", axis=eixo)
    for k, (x, topo) in enumerate(POSTES):
        g = o.g(x, 0)
        for y in range(g + 1, topo + 1):
            o.por(x, y, 0, S("spruce_log", axis="y") if y <= 1 else pau() if (y + k) % 7 else S("oldstories:archipelago_plank"))
        for d, f in ((-1, "south"), (1, "north")):                                           # a mão-francesa na linha d'água, e a cabeça do poste
            o.por(x, 1 if g < 0 else g + 1, d, S("spruce_stairs", facing=f, half="bottom", shape="straight", waterlogged=False))
        o.por(x, topo + 1, 0, S("lantern", hanging=False, waterlogged=False))
        d = (-1, 1, 1)[k]                                                                    # um braço só, com a escora por baixo: dos dois lados viraria cruz
        for j in (1, 2):
            o.por(x, topo - 1, d * j, pau("z"))
        o.por(x, topo - 2, d, S("spruce_stairs", facing="south" if d < 0 else "north", half="top", shape="straight", waterlogged=False))
        o.por(x, topo - 2, 2 * d, papel("achado", face="ceiling", facing="west", look=(6, 3, 0)[k]) if k else S("lantern", hanging=True, waterlogged=False))
    nos = {x: (l, c) for x, l, c in NOS}
    for a, b, y in LANCES:
        for x in range(b, a + 1):
            if x in nos:
                look, corda = nos[x]
                o.por(x, y, 0, S("spruce_fence", waterlogged=False, east=True, west=True))
                for j in range(corda):
                    o.por(x, y - 1 - j, 0, papel("corda", part="single"))
                o.por(x, y - 1 - corda, 0, papel("achado", face="ceiling", facing="south" if x % 2 else "north", look=look))
            elif x in LUZES:
                o.por(x, y, 0, S("spruce_fence", waterlogged=False, east=True, west=True))
                o.por(x, y - 1, 0, S("lantern", hanging=True, waterlogged=False))
            elif x in ROUPA:
                o.por(x, y, 0, papel("varal", face="ceiling", facing="south", look=ROUPA[x]))
            else:
                o.por(x, y, 0, papel("corda_esticada", axis="x", part="single"))
    o.nota("os fios (a céu aberto): ninguém sobe aqui; a amarra de cá é a viga da empena da casa, e a de lá é a retranca do barco")
    rejunte(o)
    return o
