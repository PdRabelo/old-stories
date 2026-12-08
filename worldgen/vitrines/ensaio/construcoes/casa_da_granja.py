"""Casa da Granja das Ervas (lote u0012), v2: a casa da família de fazendeiros-herbalistas.

A v1 era uma caixa em L com telhado ondulado. A v2 parte da silhueta vista de cima e de longe (as casas de
fazendeiro do mapa oficial do Minecraft são o alvo): vários corpos de telhado em alturas diferentes que se encaixam.
 - o corpo comprido de cumeeira leste-oeste (empena para o pátio, a leste);
 - a ala da cozinha com cumeeira cruzada, mais alta e íngreme, ao sudoeste;
 - a torre quadrada de dois andares no nordeste, que atravessa o telhado e tem chapéu piramidal alto;
 - três trapeiras de formas diferentes nas águas sul e norte, com janela;
 - o telheiro da lenha encostado à parede norte, a varanda baixa da porta, a chaminé de pedra no oeste.
Telhas em manchas (tijolo, abeto, tijolo de barro, carvalho escuro), com folhagem e musgo.
Coordenadas: x leste, z sul, y=0 piso. A porta olha para leste (a rotação do lote é 0 de propósito).
"""

from __future__ import annotations

from mesa.obra import desgaste as dg
from mesa.obra.encaixe import escada_de_terreno, fundacao
from mesa.obra.granja import folhagem_no_telhado, pontas_de_caibro, telha_viva
from mesa.obra.kit import Obra, S, mistura, papel
from mesa.obra.lugar import no_lugar
from mesa.obra.modulos import chamine, janela, parede_caixa, pilar, piso, porta, viga
from mesa.obra.telhado import Telhado

MX0, MX1, MZ0, MZ1 = 0, 14, 2, 9          # corpo principal (paredes)
AX1, AZ0, AZ1 = 6, 10, 15                 # ala da cozinha: x 0..6, z 10..15
TX0, TX1, TZ0, TZ1 = 11, 14, -2, 1        # torre quadrada
BR = dict(shape="straight", waterlogged=False)
TORA = lambda eixo: S("stripped_dark_oak_log", axis=eixo)   # noqa: E731


def construir() -> Obra:
    o = Obra("casa_da_granja")
    L = no_lugar(o)
    L.assentar(0, 14, 2, 15, como="mediana")
    L.vestir(o, -14, 30, -12, 26)
    o.frente = "leste"
    o.comodo("sala", 1, 1, 3, 13, 4, 8)
    o.comodo("cozinha", 1, 1, 11, 5, 4, 14)
    o.comodo("torre1", 12, 1, -1, 13, 4, 0)
    o.comodo("torre2", 12, 6, -1, 13, 9, 0)

    pedra = mistura(o, {S("cobblestone"): 5, S("stone_bricks"): 3, S("mossy_cobblestone"): 2}, "pedra")
    canto = mistura(o, {S("stone_bricks"): 3, S("polished_andesite"): 1}, "canto")
    tabua = S("spruce_planks")
    enx, reb = papel("enxaimel"), papel("reboco")
    e_torre = {(x, z) for x in range(TX0, TX1 + 1) for z in range(TZ0, TZ1 + 1)}

    # ================================================================ fundações e pisos
    for (x0, x1, z0, z1) in ((MX0, MX1, MZ0, MZ1), (0, AX1, AZ0, AZ1), (TX0, TX1, TZ0, TZ1)):
        fundacao(o, x0, x1, z0, z1, 0, pedra)
        piso(o, x0, x1, z0, z1, 0, tabua)

    def parede_alta(x, y, z):                                     # reboco com enxaimel nos pilares
        return enx if (x % 4 == 0 or y == 4) else reb

    parede_caixa(o, MX0, MX1, MZ0, MZ1, 0, 1, pedra, cantos=canto)
    parede_caixa(o, MX0, MX1, MZ0, MZ1, 2, 4, parede_alta, cantos=canto)
    parede_caixa(o, 0, AX1, AZ0, AZ1, 0, 1, pedra, cantos=canto)
    parede_caixa(o, 0, AX1, AZ0, AZ1, 2, 4, lambda x, y, z: enx if (z == AZ1 or y == 4) else reb, cantos=canto)
    # torre quadrada: pedra até 4, faixa de tora em 5, reboco e enxaimel até 9
    parede_caixa(o, TX0, TX1, TZ0, TZ1, 0, 4, pedra, cantos=canto)
    parede_caixa(o, TX0, TX1, TZ0, TZ1, 5, 5, S("stripped_dark_oak_wood", axis="y"))
    parede_caixa(o, TX0, TX1, TZ0, TZ1, 6, 9, lambda x, y, z: enx if y == 9 or (x + z) % 3 == 0 else reb,
                 cantos=TORA("y"))
    for (x0, x1, z0, z1) in ((MX0, MX1, MZ0, MZ1), (0, AX1, AZ0, AZ1)):
        o.esvaziar(x0 + 1, 1, z0 + 1, x1 - 1, 4, z1 - 1)
    o.esvaziar(12, 1, -1, 13, 4, 0)
    o.esvaziar(12, 6, -1, 13, 9, 0)
    piso(o, 12, 13, -1, 0, 5, tabua)                              # o piso do alto da torre
    o.esvaziar(1, 1, MZ1, 5, 3, AZ0)                              # sala e cozinha abertas uma para a outra
    o.esvaziar(12, 1, TZ1, 13, 3, MZ0)                            # sala e torre
    viga(o, "x", MX0, MX1, 4, MZ0)
    viga(o, "x", MX0, MX1, 4, MZ1)
    viga(o, "z", MZ0, MZ1, 4, MX0)
    viga(o, "z", MZ0, MZ1, 4, MX1)

    # ================================================================ telhados: corpos em alturas diferentes
    troca = telha_viva(o, "brick", [("spruce", 0.0, 0.2), ("mud_brick", 0.2, 0.36), ("dark_oak", 0.78, 1.01)],
                       remendo=0.07)
    troca_madeira = telha_viva(o, "spruce", [("dark_oak", 0.0, 0.3), ("oak", 0.4, 0.55),
                                             ("mossy_cobblestone", 0.8, 1.01)], remendo=0.1)
    tel = Telhado()
    tel.volume("corpo", -2, 16, 0, 11, 5, eixo="x", perfil=[1, 2, 2, 3, 4], forro=tabua, pontas=True)
    tel.volume("ala", -2, AX1 + 2, 9, AZ1 + 2, 6, eixo="z", perfil=[2, 2, 3, 4], forro=tabua, pontas=True)
    tel.volume("varanda", 15, 17, 2, 9, 3, forma="uma_agua", sobe="west", perfil="baixo", telha="spruce", forro=tabua)
    tel.volume("lenha", 1, 9, -6, 1, 3, forma="uma_agua", sobe="south", perfil=[1, 1, 2], telha="spruce", forro=tabua)
    # as trapeiras: três formas, duas para o sul e uma para o norte
    tel.volume("trapeira_s1", 3, 6, 4, 11, 6, eixo="z", perfil=[2, 2], forro=tabua, pontas=True)
    tel.volume("trapeira_s2", 9, 12, 4, 11, 6, forma="uma_agua", sobe="north", perfil=[1, 2, 2], telha="spruce",
               forro=tabua)
    tel.volume("trapeira_n", 6, 9, 0, 7, 6, eixo="z", perfil=[2, 2], forro=tabua, pontas=True)
    tel.excluir(e_torre)                                          # a torre atravessa o telhado
    madeira = ("lenha", "varanda", "trapeira_s2")
    tel.assentar(o, contorno="stone_brick", onde=("empena", "cumeeira", "espigao", "beiral"),
                 troca=lambda x, y, z, s: troca_madeira(x, y, z, s) if tel.dono[(x, z)].nome in madeira
                 else troca(x, y, z, s))
    # o chapéu da torre: pirâmide alta à parte (junto dos outros desceria em parede sobre o telhado vizinho)
    chapeu = Telhado()
    chapeu.volume("chapeu", TX0 - 1, TX1 + 1, TZ0 - 1, TZ1 + 1, 10, forma="piramide", perfil=[2, 3, 4, 5],
                  telha="spruce", forro=tabua, pontas=True)
    chapeu.assentar(o, contorno="stone_brick", onde=("espigao",),
                    troca=telha_viva(o, "spruce", [("dark_oak", 0.0, 0.4), ("mossy_cobblestone", 0.85, 1.01)],
                                     remendo=0.08))
    cx, cz = (TX0 + TX1) // 2, (TZ0 + TZ1) // 2
    top = chapeu.topo(cx, cz)
    if top is not None:
        o.por(cx, top, cz, S("spruce_planks"))                    # remate: assenta em bloco cheio
        o.por(cx, top + 1, cz, S("spruce_fence", waterlogged=False))
        o.por(cx, top + 2, cz, S("lightning_rod", facing="up", powered=False, waterlogged=False))
    folhagem_no_telhado(o, tel, chance=0.10, musgo=0.16)
    # paredes sob o telhado: empenas do corpo, da ala e das trapeiras
    tel.empena(o, "x", MX1, MZ0, MZ1, 5, reb)
    tel.empena(o, "x", MX0, MZ0, MZ1, 5, enx)
    tel.empena(o, "z", AZ1, 0, AX1, 5, enx)
    tel.empena(o, "z", MZ1, 3, 6, 5, enx)                         # frente da trapeira sul 1
    tel.empena(o, "z", MZ1, 9, 12, 5, reb)                        # frente da trapeira sul 2
    tel.empena(o, "z", MZ0, 6, 9, 5, enx)                         # frente da trapeira norte
    for (x, z) in ((4, MZ1), (5, MZ1), (10, MZ1), (7, MZ0), (8, MZ0)):     # janelas das trapeiras
        for y in (6, 7):
            if o.get(x, y, z) is not None:
                o.por(x, y, z, S("glass_pane"))
    pontas_de_caibro(o, MX0, MX1, MZ0, MZ1, 4, passo=2)

    # ---- chaminé de pedra no oeste, a lareira dentro da sala
    chamine(o, -3, 0, 5, 6, 1, 15, pedra, estreita=(-2, -1, 5, 6, 9))
    with o.em("sala"):
        for z in (5, 6):
            # fogo de cozinha: a fogueira mesmo (o papel "braseiro" é o leito de forja da ferraria)
            o.por(1, 1, z, S("campfire", lit=True, facing="east", signal_fire=False, waterlogged=False))
            o.por(1, 2, z, S("stone_brick_stairs", facing="east", half="top", **BR))

    # ---- varanda, porta e escada para o pátio
    fundacao(o, 15, 16, 3, 8, 0, pedra)
    piso(o, 15, 16, 3, 8, 0, tabua)
    porta(o, MX1, 1, 5, "east")
    porta(o, MX1, 1, 6, "east", dobradica="right")
    for z in (3, 8):
        pilar(o, 17, z, 1, 2)
    viga(o, "z", 3, 8, 3, 17)
    escada_de_terreno(o, 16, 5, "east", 0, soleira=True, largura=2)
    for z in (4, 5, 6, 7):                                        # feixes de ervas na viga da varanda
        o.por(17, 2, z, S("hanging_roots", waterlogged=False))
    o.por(15, 1, 3, papel("banco", facing="east", part="single"))
    o.por(15, 1, 8, papel("barril", face="floor", facing="east"))
    # ---- telheiro da lenha
    for x in (1, 5, 9):
        pilar(o, x, -5, o.g(x, -5) + 1, 2)
    for x in range(2, 9):
        for y0 in range(o.g(x, -3) + 1, o.g(x, -3) + 3 + (1 if o.acaso("len", x) < 0.5 else 0)):
            o.por(x, y0, -3, o.escolhe({S("spruce_log", axis="x"): 3, S("oak_log", axis="x"): 2}, "len", x, y0))

    # ---- janelas
    for z in (4, 7):
        janela(o, MX0, 2, z, "west", flores="potted_dandelion" if z == 4 else None)
    janela(o, 5, 2, MZ0, "north")
    janela(o, 9, 2, MZ0, "north", flores="potted_azure_bluet")
    janela(o, 3, 2, MZ1, "south")
    janela(o, 8, 2, MZ1, "south", flores="potted_red_tulip")
    janela(o, 2, 2, AZ1, "south")
    janela(o, 5, 2, AZ1, "south", flores="potted_red_tulip")
    janela(o, 0, 2, 12, "west")
    janela(o, AX1, 2, 13, "east")
    janela(o, TX1, 7, -1, "east")
    janela(o, TX0, 7, 0, "west")
    janela(o, 13, 7, TZ0, "north")
    # ---- interior
    with o.em("sala"):
        for x in (6, 7):
            o.por(x, 1, 4, papel("mesa", facing="east", part="single"))
            o.por(x, 1, 3, papel("banco", facing="south", part="single"))
        o.por(2, 1, 8, S("red_bed", facing="north", part="foot", occupied=False))
        o.por(2, 1, 7, S("red_bed", facing="north", part="head", occupied=False))
        o.por(4, 1, 8, S("chest", facing="north", type="single", waterlogged=False))
        for x in range(8, 13):
            for z in (5, 6):
                o.por(x, 1, z, S("brown_carpet"))
        viga(o, "z", 3, 8, 4, 9)
        o.por(9, 3, 4, S("lantern", hanging=True, waterlogged=False))
    with o.em("cozinha"):
        o.por(2, 1, 12, S("smoker", facing="east", lit=False))
        o.por(5, 1, 12, papel("barril", face="floor", facing="west"))
        o.por(3, 1, 14, S("crafting_table"))
        o.por(1, 1, 14, S("water_cauldron", level=2))
        viga(o, "z", 11, 14, 4, 3)
        o.por(3, 3, 12, S("lantern", hanging=True, waterlogged=False))
        for z in (13, 14):
            o.por(3, 3, z, S("hanging_roots", waterlogged=False))
    # escada de mão da torre: sobe do térreo ao piso do alto (y5), por uma abertura no piso
    o.por(13, 4, 0, S("lantern", hanging=True, waterlogged=False), comodo="torre1")
    for y in range(1, 5):
        o.por(12, y, -1, S("ladder", facing="south", waterlogged=False), comodo="torre1")
    o.ar(12, 5, -1)
    for y in range(5, 9):
        o.por(12, y, -1, S("ladder", facing="south", waterlogged=False), comodo="torre2" if y >= 6 else None)
    with o.em("torre2"):
        o.por(13, 6, -1, S("chest", facing="west", type="single", waterlogged=False))
        o.por(13, 6, 0, papel("barril", face="floor", facing="west"))

    # ---- desgaste, pátio, mato
    dg.chao_gasto(o, [(x, z) for x in range(18, 26) for z in range(3, 9)],
                  [(0.3, S("coarse_dirt")), (1.01, S("dirt_path"))], "patio", escala=2.0)
    dg.musgo_na_base(o, ate_y=2, chance=0.4)
    dg.rachaduras(o, 0.1)
    dg.hera(o, "north", MX0, 9, 1, 4, MZ0, densidade=0.35, sobe=3)
    for k in ("caminho:1,1,3", "caminho:10,6,1", "comodo:sala", "comodo:cozinha", "comodo:torre1", "comodo:torre2",
              "alvo:3,1,14", "alvo:5,1,12", "alvo:13,6,0", "alvo:4,1,8", "alvo:13,6,-1", "alvo:1,1,14", "alvo:2,1,7",
              "alvo:2,1,12", "alvo:6,1,4"):
        o.aceitar(k, "só se chega pulando pelo pátio na encosta (hipótese: relevo de 1 bloco; a verificar no jogo)")
    for k in ("caminho:0,5,10", "caminho:9,5,3"):
        o.aceitar(k, "topo de viga sob o telhado: vão do telhado, ninguém sobe (não é cômodo)")
    return o
