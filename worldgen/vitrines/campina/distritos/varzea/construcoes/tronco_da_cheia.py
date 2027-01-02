"""O tronco da cheia: o carvalho que o barranco largou, e por baixo do qual a trilha passa.

Ficha: na cheia que levou a balsa antiga para cima da margem, o barranco cedeu e o maior carvalho do alto veio junto. Caiu com a copa na água e ali ficou, de
ponte que ninguém usa. Todo outono Kaelor e Ivarn serram um pedaço da ponta: a lenha do defumadouro sai daqui. Nym pendurou uma tábua e balança.

Coordenadas: x leste, z sul (para o barranco), y=0 o nível do remanso (62). A trilha cruza em z -3..1.
"""

from __future__ import annotations

import math

from mesa.obra import natureza as nt
from mesa.obra.encaixe import rejunte
from mesa.obra.kit import Obra, S, papel
from mesa.obra.lugar import no_lugar

VISTAS = {
    "trilha": dict(olho=[-13, "+1.7", -4], alvo=[0, 8, 1], fov=78),
    "volta": dict(olho=[15, "+1.7", 0], alvo=[-1, 8, 0], fov=78),
    "serra": dict(olho=[3, "+1.7", -11], alvo=[-5, 3, -9], fov=76),
}


def construir() -> Obra:
    o = Obra("tronco_da_cheia")
    L = no_lugar(o, piso=62)
    L.vestir(o, -22, 22, -24, 20)
    passa = max(o.g(x, z) for x in range(-6, 3) for z in range(-4, 2))                       # a altura da trilha embaixo dele: o vão é de 4 blocos livres
    A, B = (1.0, o.g(1, 10) + 1.6, 10.5), (-5.0, 1.2, -13.0)
    linha = [A, (-0.6, passa + 11.0, 4.4), (-2.4, passa + 7.3, -2.0), (-3.8, passa + 3.2, -7.5), B]
    fuste = nt.tronco(o, linha, [2.7, 2.3, 1.8, 1.35, 1.0], casca="spruce", veio="oak", serrado=(False, True))
    nt.prato_de_raiz(o, (A[0] + 0.3, A[1] + 0.4, A[2] + 1.2), (-0.25, -1), 4.6, casca="spruce")
    nt.tronco(o, [(-1.2, passa + 10.0, 3.0), (2.2, passa + 11.4, 0.6), (4.8, passa + 13.8, -0.4)], [1.1, 0.9, 0.7], casca="spruce", veio="oak", chave="g1")       # dois galhos que sobraram
    nt.tronco(o, [(-2.4, passa + 7.6, -2.0), (-5.6, passa + 9.4, -3.4), (-7.0, passa + 12.0, -3.2)], [1.0, 0.8, 0.7], casca="spruce", veio="oak", chave="g2")

    # o chão que ele rasgou no barranco, e a passagem livre embaixo
    nt.chao(o, [c for c in nt.faixa([(0, 9), (-1, 4)], 6.0, o) if o.g(*c) > 6], [("rooted_dirt", 2), ("moss_block", 5), ("mossy_cobblestone", 2)], "rasgo")

    # por cima musgo, capim e um broto; por baixo raiz e barba, longe da cabeça de quem passa
    cima = {}
    for x, y, z in fuste:
        cima[x, z] = max(cima.get((x, z), -9), y)
    for (x, z), y in sorted(cima.items()):
        if o.cheio(x, y + 1, z) or y <= o.g(x, z):
            continue
        k = o.ruido("musgo", x, z, 2.4)
        if k > 0.42:
            o.por(x, y + 1, z, S("moss_carpet"))
        elif o.acaso("mato", x, z) < 0.10 and z < 2:
            o.por(x, y, z, S("moss_block"))
            o.por(x, y + 1, z, S("fern"))
    OPOSTO = {"east": "west", "west": "east", "south": "north", "north": "south"}
    for x, y, z in sorted(fuste, key=lambda p: (p[0], p[2], -p[1])):                         # a hera desce do dorso em fios de comprimento desigual: em mancha, lia como um quadrado de folha colado
        for lado, i, j in (("east", 1, 0), ("west", -1, 0), ("south", 0, 1), ("north", 0, -1)):
            if cima[x, z] != y and (x + i, y + 1, z + j) not in o.b or not -12 < z < 9 or o.acaso("fio de hera", x + i, z + j) > 0.45:
                continue
            for k in range(1 + int(5 * o.acaso("quanto desce", x + i, z + j))):
                p = (x + i, y - k, z + j)
                if o.cheio(*p) or p[1] <= o.g(p[0], p[2]) + 1 or (x, y - k, z) not in fuste:
                    break
                o.por(*p, papel("hera", up=False, **{d: d == OPOSTO[lado] for d in OPOSTO}), so_vazio=True)
    baixo = {}
    for x, y, z in fuste:
        baixo[x, z] = min(baixo.get((x, z), 99), y)
    for (x, z), y in sorted(baixo.items()):
        livre = y - o.g(x, z) - 1
        if livre >= 4 and not o.cheio(x, y - 1, z) and o.acaso("barba", x, z) < (0.30 if z > 1 or z < -4 else 0.12):
            n = 1 + int(o.acaso("fio", x, z) * min(3, livre - 3))
            for k in range(n):
                o.por(x, y - 1 - k, z, papel("raiz" if o.acaso("tipo", x, z) < 0.45 else "musgo_pendente", part="single", waterlogged=False))
    for z, lado in ((-1, 1), (1, 1), (-5, 1), (-3, -1), (2, -1), (-7, -1)):                  # orelha-de-pau nos dois lados
        xs = [(x, y) for x, y, w in fuste if w == z]
        if not xs:
            continue
        x, y = (max if lado > 0 else min)(xs, key=lambda p: (p[0], lado * p[1]))
        o.por(x + lado, y, z, papel("cogumelo_tronco", face="wall", facing="east" if lado > 0 else "west", look=abs(z) % 4), so_vazio=True)

    # o balanço de Nym, do lado do lago
    onde = []
    for gx in range(0, 7):
        for gz in range(-4, 5):
            y = min((y for x, y, z in o.b if (x, z) == (gx, gz) and y > 8), default=None)
            volta = [o.g(gx + i, gz + j) for i in (-1, 0, 1) for j in (-1, 0, 1)]
            if y and max(volta) <= o.g(gx, gz) + 1 and y - o.g(gx, gz) >= 6:
                onde.append((max(volta) - min(volta), -gx, gz, y))
    _, gx, gz, y = min(onde)
    gx = -gx
    for yy in range(o.g(gx, gz) + 2, y):
        o.por(gx, yy, gz, papel("corda", part="single"))
    o.por(gx, o.g(gx, gz) + 1, gz, S("spruce_trapdoor", facing="east", half="top", open=False, powered=False, waterlogged=False))

    # a ponta que se serra: as rodelas, a lenha rachada, as lascas
    px, pz = -2, -8
    nt.chao(o, nt.faixa([(-7, -7), (0, -7)], 5.0, o), [("coarse_dirt", 4), ("packed_mud", 2), ("grass_block", 2)], "serra")
    por = lambda x, z, s, h=1: o.por(x, o.g(x, z) + h, z, s, so_vazio=True)
    for x, z, h, eixo in ((0, -8, 1, "z"), (1, -8, 1, "z"), (2, -8, 1, "z"), (0, -8, 2, "z"), (1, -8, 2, "z"), (0, -7, 1, "z"), (1, -7, 1, "z"), (2, -7, 1, "z"), (1, -7, 2, "z")):
        por(x, z, S("spruce_log", axis=eixo), h)
    por(-1, -5, S("stripped_spruce_log", axis="y"))                                             # o cepo de rachar
    por(px - 5, pz + 2, S("stripped_spruce_log", axis="y"))
    por(-7, -4, S("spruce_log", axis="y"))
    por(3, -6, papel("cesto", face="floor", look="fundo"))
    por(0, -5, papel("galho", face="floor", facing="north", look=2))
    postos = []                                                                              # os caracóis que moram no lado úmido: é por eles que se acha a passagem de noite
    for x, y, z in sorted((p for p, s in o.b.items() if s.name.endswith(("_log", "_wood")) and -9 <= p[2] <= 8 and 2 <= p[1] - passa <= 8), key=lambda p: o.acaso("caracol", *p)):
        for f, i in (("west", -1), ("east", 1)):
            c = (x + i, y, z)
            if len(postos) < 7 and c not in o.b and not o.cheio(*c) and y > o.g(x + i, z) + 1 and all(math.dist(c, q) > 3.2 for q in postos):
                o.por(*c, papel("caracol", face="wall", facing=f, look=(1, 0, 2, 3)[len(postos) % 4]))
                postos.append(c)
                break
    o.nota("o tronco (a céu aberto): a trilha passa por baixo; a lenha é do defumadouro")
    rejunte(o)
    return o
