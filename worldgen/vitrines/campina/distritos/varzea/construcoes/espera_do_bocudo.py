"""A espera do Bocudo: a folha tem uma mordida, e alguém pôs isca em cima dela.

Ficha: Kaelor conta que o Bocudo rasgou a rede dele. Ninguém acreditava, até a folha amanhecer assim. Ele fincou aqui uma vara de pesca do
tamanho de um mastro e vem esperar de madrugada. Quem olhar direito vê duas coisas: a mordida da folha é redonda e serrilhada, e o corte da rede, lá no pouso, é reto.

Coordenadas: x leste, z sul, y=1 a folha (63). O meio dela é (0, 0); o passo de quem atravessa vai de (-11, 0) a (11, 5).
"""

from __future__ import annotations

import math

from mesa.obra import natureza as nt
from mesa.obra.encaixe import rejunte
from mesa.obra.kit import Obra, S, mistura, papel
from mesa.obra.lugar import no_lugar

VISTAS = {
    "chega": dict(olho=[-8, 2.7, 1], alvo=[4, 2.6, -6], fov=76),
    "isca": dict(olho=[1.5, 2.7, 1.5], alvo=[7, 1.6, -6], fov=76),
    "fora": dict(olho=[15, 3.4, -12], alvo=[1, 2, -3], fov=70),
}
MORDE = (8.2, -6.2)


def construir() -> Obra:
    o = Obra("espera_do_bocudo")
    L = no_lugar(o, piso=62)
    L.vestir(o, -16, 18, -18, 14)
    for x in range(1, 15):                                                                   # a mordida: meia-lua com a marca dos dentes
        for z in range(-14, 2):
            dx, dz = x - MORDE[0], z - MORDE[1]
            r = 4.9 - 0.95 * abs(math.sin(4.5 * math.atan2(dz, dx)))
            if math.hypot(dx, dz) <= r:
                o.ar(x, 1, z)
    taboa = mistura(o, {S("spruce_planks"): 3, S("oldstories:archipelago_plank"): 4}, "estrado")
    for x in range(-2, 4):                                                                   # o estrado, no nível da folha
        for z in range(-7, -3):
            if (x, z) in ((-2, -7), (3, -4), (-2, -4)):
                continue
            o.por(x, 0, z, taboa(x, 0, z))
            o.ar(x, 1, z)
            o.passeio.add((x, 1, z))
    # a vara: um tronco fino que enverga para cima da mordida, com a linha, a boia e a isca. Já foi um guindaste com contrapeso, igual ao da balança do mercado
    # e, de tronco grosso, parecia árvore seca: vara de pescar é bambu, comprida, fina e vergada na ponta
    arco = [(1, 1), (1, 2), (1, 3), (2, 3), (2, 4), (2, 5), (3, 5), (3, 6), (3, 7), (4, 7), (4, 8), (5, 8), (5, 9), (6, 9), (6, 10), (7, 10), (8, 10), (8, 11), (9, 11), (10, 11), (11, 11), (11, 10), (12, 10)]
    for (x, y), ant in zip(arco, [(1, 0), *arco]):
        eixo = "y" if x == ant[0] else "x"
        o.por(x, y, -6, S("bamboo_block" if y > 3 else "stripped_spruce_log", axis=eixo))
    px, py, pz = 12, 10, -6
    for y in range(2, py):
        o.por(px, y, pz, papel("corda", part="single"))
    o.por(px, 1, pz, S("mangrove_planks"))                                                   # a boia, metade de cada madeira: de lã vermelha, destoava do lugar inteiro
    o.por(px, 0, pz, S("stripped_birch_log", axis="y"))
    o.por(1, 2, -5, papel("roda", face="wall", facing="south", look=0))                      # o carretel
    for x in (0,):                                                                         # as duas estacas que seguram o pé
        o.por(x, 1, -6, papel("estaca", part="single", waterlogged=False), so_vazio=True)
    # quem espera
    o.por(0, 1, -5, papel("banqueta", facing="east"))
    o.por(-1, 1, -6, papel("barril", face="floor", facing="south"))
    o.por(0, 1, -4, papel("cesto", face="floor", look="peixe"))
    o.por(0, 1, -7, papel("rolo_corda", face="floor", facing="south", look="dois"))
    o.por(1, 1, -7, papel("rede_monte", face="floor", facing="south", look=2))
    for k, look in enumerate((6, 2, 4, 1, 5)):                                               # a canoa que voltou sem proa: a frente acaba na mordida, com os dentes que ficaram
        o.por(-11, 1, -7 + k, papel("canoa", face="floor", facing="south" if look == 5 else "north", look=look))
    o.posto("kaelor_espera", 1, 1, -5, "east")
    o.chegada(1, 1, -4)                                                                      # a folha encosta no estrado, no mesmo nível
    o.nota("a espera (a céu aberto): em cima da folha da curandeira; a canoa ao lado do passo voltou mordida, com dois dentes cravados")
    rejunte(o)
    return o
