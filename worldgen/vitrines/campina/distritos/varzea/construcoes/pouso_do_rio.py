"""O pouso do rio: onde a corrente entrega quem ela traz.

Ficha: o salgueiro tombou na água há muito tempo e segura tudo o que desce o rio. Maerwen vem aqui toda manhã. Para cada pessoa que o rio trouxe ela finca uma
pedra na margem; as que têm flor ao pé são dos que não acordaram. A última está limpa, com a terra ainda mexida: é a de quem acabou de chegar.

Coordenadas: x leste, z sul, y=0 o nível do rio (62). A trilha em volta do remanso passa em x -4..0.
"""

from __future__ import annotations

from mesa.obra import formacao, natureza as nt
from mesa.obra.encaixe import rejunte
from mesa.obra.kit import Obra, S, papel
from mesa.obra.lugar import no_lugar

VISTAS = {
    "trilha": dict(olho=[-5, "+1.7", -13], alvo=[0, "+1", -1], fov=80),
    "margem": dict(olho=[-2, "+1.7", 15], alvo=[1, "+0.5", -6], fov=72),
    "agua": dict(olho=[13, 3.6, 2], alvo=[-3, 2.8, -3], fov=74),
}


def construir() -> Obra:
    o = Obra("pouso_do_rio")
    L = no_lugar(o, piso=62)
    L.vestir(o, -16, 22, -18, 18)

    # o salgueiro: a raiz na margem, o tronco descendo para a água, dois galhos que ainda seguram coisa
    nt.tronco(o, [(1, 2.6, -9), (5, 1.9, -8.6), (11, -0.6, -7)], [1.9, 1.6, 1.0])
    nt.tronco(o, [(4, 2.6, -8.6), (5.4, 5.4, -10.4), (6.4, 6.6, -12)], [1.0, 0.9, 0.7], chave="g1")
    nt.tronco(o, [(7, 1.4, -8), (8.6, 3.6, -6.6), (9.4, 4.2, -5.2)], [1.0, 0.9, 0.7], chave="g2")
    nt.prato_de_raiz(o, (0.4, 2.8, -9.2), (1, 0.15), 2.9)
    for x, z, k in ((2, -7, 2), (6, -7, 1), (8, -10, 3)):
        if o.cheio(x, 1, z - 1) or o.cheio(x, 1, z + 1):
            o.por(x, 1, z, papel("galho", face="floor", facing="east", look=k), so_vazio=True)
    for x, z, f in ((3, -7, "south"), (5, -7, "south"), (4, -11, "north")):
        y = next((y for y in (2, 1, 3) if o.cheio(x, y, z + (1 if f == "north" else -1)) and not o.cheio(x, y, z)), None)
        if y:
            o.por(x, y, z, papel("cogumelo_tronco", face="wall", facing=f, look=(x + z) % 4))
    for x in range(1, 8):                                                                    # musgo por cima, aos pedaços
        for z in range(-11, -6):
            y = max((y for y in range(0, 7) if o.cheio(x, y, z)), default=None)
            if y and o.get(x, y, z).name.endswith(("_wood", "_log")) and o.ruido("musgo", x, z, 1.8) > 0.5 and not o.cheio(x, y + 1, z):
                o.por(x, y + 1, z, S("moss_carpet"))
    vao = [x for x in (4, 5, 6) if any(o.cheio(x, y, -8) and not o.cheio(x, y, -7) for y in (1, 2))]
    for x in vao if len(vao) > 1 else ():                                                    # a rede que Kaelor diz que o Bocudo rasgou, presa no tronco
        y = next((y for y in (1, 2) if o.cheio(x, y, -7 - 1) and not o.cheio(x, y, -7)), None)
        if y and not o.cheio(x, y, -7):
            o.por(x, y, -7, papel("rede", facing="south", part="single"))

    # a margem de seixo, e o rastro de quem foi arrastado até a trilha
    nt.chao(o, [c for c in nt.faixa([(0, -6), (1, 0), (2, 6)], 4.4, o) if o.g(*c) <= 2], [("gravel", 5), ("andesite", 1), ("mossy_cobblestone", 1)], "seixo", 2.6)
    arrasto = nt.faixa([(3, -2), (0, -1), (-3, 2), (-6, 2.6)], 2.1)                          # a faixa de lama de quem veio arrastado, do rio até as pedras
    nt.chao(o, [c for c in arrasto if c not in o.agua_real], [("packed_mud", 5), ("coarse_dirt", 3)], "arrasto", 3.4)          # lama é quase preta, e no meio da trilha lia como buraco

    # a maca largada, a trouxa de roupa molhada
    o.por(-1, o.g(-1, 3) + 1, 3, papel("enxerga", face="floor", facing="north", look="desfeita"))
    o.ar(-1, o.g(-1, 3) + 1, 2)
    o.por(1, o.g(1, 3) + 1, 3, papel("cesto", face="floor", look="roupa"))
    x, z = nt.seco(o, 2, 1)
    o.por(x, o.g(x, z) + 1, z, papel("galho", face="floor", facing="south", look=0))

    # uma pedra por pessoa, do lado de cima da trilha
    FILA = ((-6, -7, "mossy_cobblestone_wall", 1, 1), (-5, -4, "andesite_wall", 1, 0), (-6, -2, "mossy_cobblestone_wall", 2, 1), (-7, 4, "cobblestone_wall", 1, 0), (-6, 6, "mossy_stone_brick_wall", 2, 0),
            (-8, 7, "cobblestone_wall", 1, 1), (-9, 1, "andesite_wall", 1, 0), (-6, 9, "diorite_wall", 2, 2))
    for x, z, pau, alto, flor in FILA:
        g = o.g(x, z)
        for y in range(1, alto + 1):
            o.por(x, g + y, z, S(pau))
        if flor == 1:                                                                        # os que não acordaram
            for i, j in ((1, 0), (0, 1), (-1, 0)):
                if o.acaso("flor", x, z, i, j) < 0.75:
                    nt.planta(o, x + i, z + j, S("lily_of_the_valley"))
        if flor == 2:                                                                        # a de agora: terra mexida em volta
            nt.chao(o, [c for c in nt.roda(x, z, 1.6, o) if c != (x, z)], [("coarse_dirt", 3)], "nova")
            o.por(x + 1, o.g(x + 1, z - 1) + 1, z - 1, papel("cesto", face="floor", look="ervas"))
        else:
            o.por(x, g, z, S("moss_block"))
    o.nota("o pouso (a céu aberto): ninguém mora; Maerwen passa de manhã. Uma pedra para cada pessoa que o rio trouxe")
    for x, z in ((-1, -12), (-1, -11), (1, -7)):                                             # a toca debaixo da raiz, onde o pé entrava e não saía
        for y in range(o.g(x, z) + 1, 4):
            o.por(x, y, z, S("muddy_mangrove_roots", axis="y"), so_vazio=True)
    rejunte(o)
    formacao.sem_terra_nua(o, lambda x, y, z: S("muddy_mangrove_roots", axis="y"))
    return o
