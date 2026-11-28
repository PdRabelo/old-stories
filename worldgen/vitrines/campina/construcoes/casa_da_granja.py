"""Casa da Granja das Ervas (lote u0012): a casa da família de fazendeiros-herbalistas.

Silhueta (de cima): um L. O corpo grande corre leste-oeste no degrau y72; a ala da cozinha sai para o sul, do lado
do rio, e faz o rincão. Telhado em sino de telha vermelha, a ala com cumeeira cruzada; uma varanda baixa cobre a
porta, que olha para LESTE (o pátio e o portão leste). Feixes de ervas secando no beiral da varanda.
Encaixe: a casa fica na beira do degrau: soco de pedra alto do lado leste (onde o chão cai), rente no oeste.
Coordenadas: x leste, z sul, y=0 piso. Aqui a porta olha para leste (a rotação do lote é 0 de propósito).
"""

from __future__ import annotations

from mesa.obra import desgaste as dg
from mesa.obra.granja import folhagem_no_telhado, pontas_de_caibro, telha_viva
from mesa.obra.encaixe import escada_de_terreno, fundacao, patamar
from mesa.obra.kit import Obra, S, mistura, papel
from mesa.obra.lugar import no_lugar
from mesa.obra.modulos import chamine, janela, parede_caixa, pilar, piso, porta, viga
from mesa.obra.telhado import Telhado

AX1, AZ1 = 15, 7           # corpo: x 0..15, z 0..7
BX1, BZ0, BZ1 = 7, 8, 11   # ala da cozinha: x 0..7, z 8..11


def construir() -> Obra:
    o = Obra("casa_da_granja")
    L = no_lugar(o)
    L.assentar(0, 15, 0, 11, como="mediana")
    L.vestir(o, -12, 28, -10, 24)
    o.frente = "leste"
    o.pisos = [1]
    o.comodo("sala", 1, 1, 1, 14, 4, 6)
    o.comodo("cozinha", 1, 1, 9, 6, 4, 10)

    pedra = mistura(o, {S("cobblestone"): 5, S("stone_bricks"): 3, S("mossy_cobblestone"): 2}, "pedra")
    canto = mistura(o, {S("stone_bricks"): 3, S("polished_andesite"): 1}, "canto")
    arrimo = mistura(o, {S("cobblestone"): 4, S("mossy_cobblestone"): 2, S("andesite"): 1}, "arrimo")
    tabua = S("spruce_planks")
    enx, reb = papel("enxaimel"), papel("reboco")

    # ---- encaixe: soco, corte do degrau, patamar da frente
    fundacao(o, 0, AX1, 0, AZ1, 0, pedra)
    fundacao(o, 0, BX1, BZ0, BZ1, 0, pedra)
    fundacao(o, 16, 17, 1, 6, 0, pedra)
    piso(o, 16, 17, 1, 6, 0, tabua)                       # o deck da varanda

    # ---- paredes: pedra até y1, reboco com enxaimel acima
    for (x0, x1, z0, z1) in ((0, AX1, 0, AZ1), (0, BX1, BZ0, BZ1)):
        piso(o, x0, x1, z0, z1, 0, tabua)
        parede_caixa(o, x0, x1, z0, z1, 0, 1, pedra, cantos=canto)
        parede_caixa(o, x0, x1, z0, z1, 2, 4, lambda x, y, z: enx if (x % 4 == 0 or y == 4) else reb,
                     cantos=canto)
        o.esvaziar(x0 + 1, 1, z0 + 1, x1 - 1, 4, z1 - 1)
    o.esvaziar(1, 1, AZ1, 6, 3, BZ0)                      # a cozinha se abre para a sala (as duas paredes entre elas)
    viga(o, "x", 0, AX1, 4, 0); viga(o, "x", 0, AX1, 4, AZ1); viga(o, "z", 0, AZ1, 4, 0); viga(o, "z", 0, AZ1, 4, AX1)

    # ---- telhado por volumes: corpo em sino, ala em cumeeira cruzada
    troca = telha_viva(o, "brick", [("spruce", 0.0, 0.2), ("mud_brick", 0.2, 0.36), ("dark_oak", 0.78, 1.01)], remendo=0.07)
    tel = Telhado()
    # água ondulada (passos de alturas diferentes), não um plano: o corpo sobe aos saltos, a ala é mais alta e mais íngreme
    tel.volume("corpo", -2, AX1 + 2, -2, AZ1 + 1, 5, eixo="x", perfil=[1, 2, 1, 3, 2, 4], forro=tabua, pontas=True)
    tel.volume("ala", -2, BX1 + 2, AZ1, BZ1 + 2, 6, eixo="z", perfil=[2, 1, 3, 4], forro=tabua, pontas=True)
    tel.volume("varanda", AX1 + 1, AX1 + 3, 0, 7, 3, forma="uma_agua", sobe="west", perfil="baixo", telha="spruce",
               forro=tabua)
    # telheiro da lenha encostado na parede norte: outra altura, outra telha
    tel.volume("lenha", 2, 13, -6, -1, 3, forma="uma_agua", sobe="south", perfil=[1, 1, 2], telha="spruce", forro=tabua)
    troca_lenha = telha_viva(o, "spruce", [("dark_oak", 0.0, 0.3), ("oak", 0.4, 0.55), ("mossy_cobblestone", 0.8, 1.01)],
                             remendo=0.1)
    tel.assentar(o, contorno="stone_brick", onde=("empena", "cumeeira", "espigao", "beiral"),
                 troca=lambda x, y, z, s: troca_lenha(x, y, z, s) if tel.dono.get((x, z)).nome in ("lenha", "varanda")
                 else troca(x, y, z, s))
    folhagem_no_telhado(o, tel, chance=0.10, musgo=0.16)
    for x in (2, 7, 13):
        pilar(o, x, -5, o.g(x, -5) + 1, 2)
    for x in range(3, 13):                                       # lenha sob o telheiro
        for y0 in range(o.g(x, -3) + 1, o.g(x, -3) + 1 + 2 + (1 if o.acaso("len", x) < 0.5 else 0)):
            o.por(x, y0, -3, o.escolhe({S("spruce_log", axis="x"): 3, S("oak_log", axis="x"): 2}, "len", x, y0))
    pontas_de_caibro(o, 0, AX1, 0, AZ1, 4, passo=2)
    tel.empena(o, "z", BZ1, 0, BX1, 5, enx)
    tel.empena(o, "x", 0, 0, AZ1, 5, enx)
    tel.empena(o, "x", AX1, 0, AZ1, 5, reb)

    # ---- chaminé de pedra no oeste (a cozinha e a sala dividem a lareira)
    chamine(o, -3, 0, 3, 4, 1, 13, pedra, estreita=(-2, -1, 3, 4, 8))
    with o.em("sala"):
        for z in (3, 4):
            o.por(1, 1, z, papel("braseiro", facing="east"))
        o.por(1, 2, 3, S("stone_brick_stairs", facing="east", half="top", shape="straight", waterlogged=False))
        o.por(1, 2, 4, S("stone_brick_stairs", facing="east", half="top", shape="straight", waterlogged=False))

    # ---- porta leste, varanda e escada para o pátio
    porta(o, AX1, 1, 3, "east")
    porta(o, AX1, 1, 4, "east", dobradica="right")
    for z in (1, 6):
        pilar(o, AX1 + 2, z, 1, 2)
    escada_de_terreno(o, AX1 + 2, 3, "east", 0, soleira=True, largura=2)
    viga(o, "z", 1, 6, 3, AX1 + 2)
    for z in (2, 3, 4, 5):                                   # feixes de ervas na viga da varanda
        o.por(AX1 + 2, 2, z, S("hanging_roots", waterlogged=False))
    o.por(AX1 + 1, 1, 1, papel("banco", facing="east", part="single"))
    o.por(AX1 + 1, 1, 6, papel("barril", face="floor", facing="east"))
    
    # ---- janelas
    for z in (2, 5):
        janela(o, 0, 2, z, "west", flores="potted_dandelion" if z == 2 else None)
    janela(o, 6, 2, 0, "north"); janela(o, 11, 2, 0, "north", flores="potted_azure_bluet")
    janela(o, 2, 2, BZ1, "south"); janela(o, 5, 2, BZ1, "south", flores="potted_red_tulip")
    janela(o, 0, 2, 9, "west"); janela(o, BX1, 2, 10, "east")

    # ---- interior
    with o.em("sala"):
        for x in (4, 5):
            o.por(x, 1, 3, papel("mesa", facing="east", part="single"))
            o.por(x, 1, 2, papel("banco", facing="south", part="single"))
        o.por(13, 1, 1, S("red_bed", facing="south", part="foot", occupied=False))
        o.por(13, 1, 2, S("red_bed", facing="south", part="head", occupied=False))
        o.por(12, 1, 1, S("chest", facing="east", type="single", waterlogged=False))
        for x in range(8, 13):
            for z in (3, 4):
                o.por(x, 1, z, S("brown_carpet"))
        viga(o, "z", 1, 6, 4, 9)
        o.por(9, 3, 3, S("lantern", hanging=True, waterlogged=False))
    with o.em("cozinha"):
        o.por(2, 1, 9, S("smoker", facing="east", lit=False))
        o.por(6, 1, 9, papel("barril", face="floor", facing="west"))
        o.por(4, 1, 10, S("crafting_table"))
        o.por(2, 1, 10, S("water_cauldron", level=2))
        viga(o, "z", 9, 10, 4, 4)
        o.por(4, 3, 9, S("lantern", hanging=True, waterlogged=False))
        for x in (3, 4, 5):
            o.por(x, 3, 10, S("hanging_roots", waterlogged=False))

    # ---- desgaste, trilha e mato
    dg.chao_gasto(o, [(x, z) for x in range(AX1 + 5, AX1 + 12) for z in range(2, 6)],
                  [(0.3, S("coarse_dirt")), (1.01, S("dirt_path"))], "patio", escala=2.0)
    dg.musgo_na_base(o, ate_y=2, chance=0.4)
    dg.rachaduras(o, 0.1)
    dg.hera(o, "north", 0, AX1, 1, 4, 0, densidade=0.35, sobe=3)
    # a encosta natural cai 1 bloco a cada ~5: a borda do chão vira o pátio só pulando, como em qualquer relevo do jogo;
    # o resto dos avisos de alcance descende daí
    for k in ("caminho:1,1,1", "comodo:sala", "comodo:cozinha", "alvo:4,1,10", "alvo:6,1,9", "alvo:16,1,6",
              "alvo:12,1,1", "alvo:2,1,10", "alvo:13,1,2", "alvo:2,1,9", "alvo:4,1,3"):
        o.aceitar(k, "pátio na encosta natural (1 bloco por ~5): sobe-se pulando como em qualquer relevo do jogo")
    for k in ("caminho:0,5,8", "caminho:9,5,2"):
        o.aceitar(k, "topo da viga sob o telhado: vão do telhado, ninguém sobe (não é cômodo)")
    return o
