"""O salgueiral podado: os tocos de cabeça grossa de onde sai a casca das cordas.

Ficha: salgueiro cortado na altura do ombro rebrota em varas retas, todo ano. Orren corta as daqui, descasca ali mesmo e leva os feixes de balsa para Sereveth:
é a casca de salgueiro da outra margem. Eles não se falam; o feixe fica na porta da cordoaria, sempre amarrado com o mesmo nó.

Coordenadas: x leste, z sul, y=0 o nível do remanso (62). A trilha passa em x 7..10.
"""

from __future__ import annotations

import math

from mesa.obra import natureza as nt
from mesa.obra.encaixe import rejunte
from mesa.obra.kit import Obra, S, papel
from mesa.obra.lugar import no_lugar

VISTAS = {
    "trilha": dict(olho=[8, "+1.7", -11], alvo=[1, "+2.4", 1], fov=78),
    "volta": dict(olho=[10, "+1.7", 11], alvo=[0, "+2.4", -1], fov=78),
    "dentro": dict(olho=[-3, "+1.8", 7], alvo=[5, "+1.4", -3], fov=78),
}
# x, z, altura do toco, anos desde o corte (0 acabou de cortar, 3 está no ponto)
TOCOS = ((4, -6, 3, 3), (-1, -3, 3, 2), (4, 2, 2, 0), (-2, 4, 3, 3), (3, 7, 3, 1), (-5, -1, 2, 3), (-6, 8, 3, 2))


def construir() -> Obra:
    o = Obra("salgueiral_podado")
    L = no_lugar(o, piso=62)
    L.vestir(o, -16, 18, -18, 18)
    casca = lambda x, z: S("dark_oak_wood" if o.acaso("sulco", x, z) < 0.42 else "spruce_wood", axis="y")            # cada coluna de uma madeira: o sulco corre do pé à cabeça
    for x, z, alto, anos in TOCOS:
        g = o.g(x, z)
        for i, j in nt.LADOS:                                                                # o pé alargado
            if o.acaso("pe", x + i, z + j) < 0.5 and o.g(x + i, z + j) <= g:
                o.por(x + i, o.g(x + i, z + j) + 1, z + j, casca(x + i, z + j))
        for y in range(g, g + alto + 1):
            o.por(x, y, z, casca(x, z))
        topo = g + alto
        cabeca = {(x, z)}
        for i in (-1, 0, 1):
            for j in (-1, 0, 1):
                if i or j:
                    if (abs(i) + abs(j) == 1 or o.acaso("quina", x, z, i, j) < 0.45):
                        o.por(x + i, topo + 1, z + j, casca(x + i, z + j))
                        cabeca.add((x + i, z + j))
        o.por(x, topo + 1, z, casca(x, z))
        for i, j in nt.LADOS:                                                                # o nó de tanto podar: incha um bloco antes, de um lado ou dois, e a cabeça não fica em T
            if alto > 2 and o.acaso("no", x + i, z + j) < 0.5:
                o.por(x + i, topo, z + j, casca(x + i, z + j))
        for i, j in sorted(cabeca):
            if anos == 0 and o.acaso("corte", i, j) < 0.6:
                o.por(i, topo + 1, j, S("stripped_spruce_log", axis="y"))
            if anos == 1:                                                                    # broto do ano: só a vara
                for k in range(1 + int(o.acaso("vara", i, j) * 3)):
                    o.por(i, topo + 2 + k, j, papel("vara", part="single", waterlogged=False))
        if anos < 2:
            continue
        # a vassoura: a folha sai fechada da cabeça e abre para cima, mais alta no meio, com a borda rasgada. Em galhos separados lia como um V espetado no toco
        folha = S("oak_leaves", distance=1, persistent=True, waterlogged=False)
        alta = anos + 3
        copa = set()
        for k in range(alta):
            for i in range(-4, 5):
                for j in range(-4, 5):
                    r = math.hypot(i, j)
                    abre = 1.3 + 0.55 * k + 1.1 * (o.ruido("copa", x + i, z + j, 1.6) - 0.5)
                    if r <= abre and k <= alta - 0.55 * r - 1.6 * o.acaso("ponta", x + i, z + j):
                        copa.add((x + i, topo + 2 + k, z + j))
        copa = {p for p in copa if p[1] > o.g(p[0], p[2]) + 2}
        for p in sorted(nt.ligadas(copa, {(i, topo + 2, j) for i, j in cabeca})):
            o.por(*p, folha, so_vazio=True)
        for p in sorted(copa):                                                               # a ponta mais comprida já pesa e cai
            if (p[0], p[1] - 1, p[2]) not in copa and math.hypot(p[0] - x, p[2] - z) > 1.9 and o.acaso("fio", p[0], p[2]) < 0.45 and o.cheio(*p):
                for k in range(1, 2 + int(3 * o.acaso("fio2", p[0], p[2]))):
                    if o.cheio(p[0], p[1] - k, p[2]) or o.g(p[0], p[2]) >= p[1] - k - 2:
                        break
                    o.por(p[0], p[1] - k, p[2], papel("cortina_salgueiro", part="single"))
    nt.chao(o, nt.faixa([(6, -5), (5, 1), (6, 6), (1, 3)], 4.0, o), [("coarse_dirt", 4), ("packed_mud", 2), ("grass_block", 3), ("moss_block", 1)], "pisado")
    por = lambda x, z, s, h=1: o.por(x, o.g(x, z) + h, z, s, so_vazio=True)
    # os feixes: verdes de um lado, descascados do outro
    for n, (x, z) in enumerate(((5, -3), (6, -3), (5, -2), (6, -2), (6, -1), (5, 0), (6, 0))):   # em pé, encostados uns nos outros
        for k in range(2 + (n * 5) % 3 // 2):
            o.por(x, o.g(x, z) + 1 + k, z, papel("vara", part="single", waterlogged=False))
    for z in (4, 5, 6):
        por(5, z, S("stripped_bamboo_block", axis="z"))
    por(5, 4, S("stripped_bamboo_block", axis="z"), 2)
    # o cavalete de descascar, a tina, a casca em meada
    for z in (1, 3):
        por(0, z, S("spruce_fence", waterlogged=False))
    yc = max(o.g(0, 1), o.g(0, 3)) + 2
    for z in (1, 3):
        for y in range(o.g(0, z) + 1, yc):
            o.por(0, y, z, S("spruce_fence", waterlogged=False))
    for z in range(0, 5):
        o.por(0, yc, z, papel("tora_redonda_viga", axis="z", part="single"))
    por(1, 5, papel("tempera", facing="east", medium="water"))
    por(2, 4, papel("rolo_corda", face="floor", facing="north", look="meada"))
    por(-2, 2, papel("cesto", face="floor", look="fundo"))
    por(1, 0, papel("banqueta", facing="west"))
    o.nota("o salgueiral (a céu aberto): os feixes esperam a balsa; são para a cordoaria")
    rejunte(o)
    return o
