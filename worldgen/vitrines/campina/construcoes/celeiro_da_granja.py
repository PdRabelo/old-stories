"""Celeiro da Granja das Ervas (lote u0012): o volume mais alto do lote, no patamar y75.

Ficha: celeiro ISOLADO (não ligado à casa), diferente do sítio do E2. Silhueta: corpo comprido de cumeeira leste-oeste
com a grande empena do palheiro voltada ao pátio (leste), guincho de feno saindo da empena; uma torre redonda de
pedra no canto noroeste (o silo de grão) com telhado cônico, que se lê de longe; e um anexo baixo de uma água para
as ovelhas encostado ao sul da torre.
Coordenadas: x leste, z sul, y=0 piso. A porta grande olha para leste (rotação do lote 0 de propósito).
"""

from __future__ import annotations

from mesa.obra import desgaste as dg
from mesa.obra.granja import folhagem_no_telhado, telha_viva
from mesa.obra.encaixe import escada_de_terreno, fundacao, patamar
from mesa.obra.kit import Obra, S, mistura, papel
from mesa.obra.lugar import no_lugar
from mesa.obra.modulos import janela, parede_caixa, pilar, piso, porta, viga
from mesa.obra.telhado import Telhado

BX0, BX1, BZ0, BZ1 = 5, 14, 0, 9      # corpo
TX0, TX1, TZ0, TZ1 = 0, 4, 0, 4       # torre (silo) 5x5
SX0, SX1, SZ0, SZ1 = 0, 4, 5, 9       # anexo das ovelhas


def construir() -> Obra:
    o = Obra("celeiro_da_granja")
    L = no_lugar(o)
    L.assentar(0, 14, 0, 9, como="mediana")
    L.vestir(o, -12, 28, -10, 22)
    o.frente = "leste"
    o.pisos = [1]
    o.comodo("palheiro", BX0 + 1, 1, BZ0 + 1, BX1 - 1, 5, BZ1 - 1)
    o.comodo("silo", TX0 + 1, 1, TZ0 + 1, TX1 - 1, 7, TZ1 - 1)
    o.comodo("curral", SX0 + 1, 1, SZ0 + 1, SX1 - 1, 3, SZ1 - 1)

    pedra = mistura(o, {S("cobblestone"): 5, S("stone_bricks"): 3, S("andesite"): 2, S("mossy_cobblestone"): 1}, "pedra")
    canto = mistura(o, {S("stone_bricks"): 3, S("polished_andesite"): 1}, "canto")
    arrimo = mistura(o, {S("cobblestone"): 4, S("mossy_cobblestone"): 2}, "arrimo")
    tabua = mistura(o, {S("spruce_planks"): 5, S("dark_oak_planks"): 2, S("oak_planks"): 1}, "tabua")
    feno = S("hay_block", axis="y")

    for (x0, x1, z0, z1) in ((BX0, BX1, BZ0, BZ1), (TX0, TX1, TZ0, TZ1), (SX0, SX1, SZ0, SZ1)):
        fundacao(o, x0, x1, z0, z1, 0, pedra)
        piso(o, x0, x1, z0, z1, 0, S("coarse_dirt") if x0 == SX0 and z0 == SZ0 else tabua)

    # ---- corpo: pedra até 1, tábua e vigas aparentes acima, empenas altas
    parede_caixa(o, BX0, BX1, BZ0, BZ1, 0, 1, pedra, cantos=canto)
    parede_caixa(o, BX0, BX1, BZ0, BZ1, 2, 5, lambda x, y, z: S("spruce_planks") if (x + z) % 3 else tabua(x, y, z),
                 cantos=lambda x, y, z: S("stripped_dark_oak_log", axis="y"))
    for z in (BZ0, BZ1):
        viga(o, "x", BX0, BX1, 5, z)
    for x in (BX0, BX1):
        viga(o, "z", BZ0, BZ1, 5, x)
    o.esvaziar(BX0 + 1, 1, BZ0 + 1, BX1 - 1, 5, BZ1 - 1)

    # ---- torre redonda (silo) de pedra, 5x5 com os cantos cortados
    def redondo(x, z):
        return (x in (TX0, TX1) or z in (TZ0, TZ1)) and not ((x in (TX0, TX1)) and (z in (TZ0, TZ1)))
    for y in range(0, 8):
        for x in range(TX0, TX1 + 1):
            for z in range(TZ0, TZ1 + 1):
                if redondo(x, z):
                    o.por(x, y, z, pedra(x, y, z) if y else canto(x, y, z))
    o.esvaziar(TX0 + 1, 1, TZ0 + 1, TX1 - 1, 7, TZ1 - 1)
    for y in (0,):
        o.por(TX0 + 1, y, TZ0 + 1, canto(0, 0, 0))
    # ---- anexo das ovelhas: três paredes e frente aberta ao sul (uma água)
    parede_caixa(o, SX0, SX1, SZ0, SZ1, 0, 2, pedra, cantos=canto, lados={"west", "south", "east"})
    o.esvaziar(SX0 + 1, 1, SZ0 + 1, SX1 - 1, 3, SZ1 - 1)
    for x in (SX0 + 1, SX1 - 1):
        o.ar(x, 1, SZ1); o.ar(x, 2, SZ1)                       # a boca do curral, entre as ombreiras
    o.ar(SX0 + 2, 1, SZ1); o.ar(SX0 + 2, 2, SZ1)

    # ---- aberturas: porta grande leste (vão de 3, lintel de tora), passagem do silo, saída oeste do silo
    for z in (3, 4, 5):
        for y in (1, 2):
            o.ar(BX1, y, z)
        o.por(BX1, 3, z, S("stripped_dark_oak_log", axis="z"))
    o.por(BX1, 1, 3, S("spruce_fence_gate", facing="east", open=True, in_wall=False, powered=False))
    o.por(BX1, 1, 5, S("spruce_fence_gate", facing="east", open=True, in_wall=False, powered=False))
    escada_de_terreno(o, BX1, 3, "east", 0, soleira=True, largura=3)
    for y in (1, 2):                                              # passagem em arco do palheiro para o silo
        o.ar(BX0, y, 2); o.ar(TX1, y, 2)
    porta(o, TX0, 1, 2, "west", dobradica="right")
    escada_de_terreno(o, TX0, 2, "west", 0, soleira=True)
    janela(o, TX1, 3, 3, "east", altura=1, persianas=False)
    janela(o, BX0 + 4, 2, BZ0, "north")
    janela(o, BX0 + 4, 2, BZ1, "south")
    # a escotilha do palheiro na empena (leste), com viga do guincho
    # ---- telhados por volumes
    troca = telha_viva(o, "spruce", [("dark_oak", 0.0, 0.24), ("mossy_cobblestone", 0.24, 0.36), ("oak", 0.74, 1.01)],
                       remendo=0.08)
    troca_silo = telha_viva(o, "deepslate_tile", [("mossy_cobblestone", 0.0, 0.3), ("stone_brick", 0.7, 1.01)], remendo=0.06)
    tel = Telhado()
    tel.volume("corpo", BX0 - 1, BX1 + 2, BZ0 - 1, BZ1 + 1, 6, eixo="x", perfil=[2, 3, 2, 4], telha="spruce",
               forro=S("spruce_planks"), pontas=True)
    tel.volume("silo", TX0 - 1, TX1 + 1, TZ0 - 1, TZ1 + 1, 8, forma="cone", perfil="torre", telha="deepslate_tile",
               forro=S("stone_bricks"))
    tel.volume("anexo", SX0 - 1, SX1 + 1, SZ0, SZ1 + 2, 3, forma="uma_agua", sobe="north", perfil="baixo",
               telha="spruce", forro=S("spruce_planks"))
    # o telheiro das carroças encostado ao sul do corpo: mais baixo e de uma água
    tel.volume("carroca", BX0 + 1, BX1 + 1, BZ1 + 1, BZ1 + 6, 3, forma="uma_agua", sobe="north", perfil=[1, 2],
               telha="spruce", forro=S("spruce_planks"))
    tel.assentar(o, contorno="stone_brick", onde=("empena", "cumeeira", "espigao"),
                 troca=lambda x, y, z, s: troca_silo(x, y, z, s) if tel.dono.get((x, z)).nome == "silo" else troca(x, y, z, s))
    folhagem_no_telhado(o, tel, chance=0.09, musgo=0.14)
    for x in (BX0 + 1, BX0 + 5, BX1):
        pilar(o, x, BZ1 + 5, o.g(x, BZ1 + 5) + 1, 2)
    for x, z in ((BX0 + 3, BZ1 + 3), (BX0 + 4, BZ1 + 3)):                 # a carroça de feno, no chão de fora
        o.por(x, o.g(x, z) + 1, z, S("hay_block", axis="x"))
    o.por(BX0 + 3, o.g(BX0 + 3, BZ1 + 4) + 1, BZ1 + 4, S("spruce_slab", type="bottom", waterlogged=False))
    tel.empena(o, "x", BX1, BZ0, BZ1, 6, tabua)
    viga(o, "x", BX1, BX1 + 3, 10, 4)                                # braço do guincho sob a ponta da cumeeira
    o.por(BX1 + 3, 9, 4, S("chain", axis="y"))
    o.por(BX1 + 3, 8, 4, S("hay_block", axis="y"))
    for y in (6, 7):
        o.ar(BX1, y, 4)
    o.por(BX1, 6, 4, S("stripped_dark_oak_log", axis="y"))
    o.por(BX1, 7, 4, S("glass_pane"))
    o.por(BX1, 8, 4, S("glass_pane"))

    # ---- interior
    with o.em("palheiro"):
        for x in range(BX0 + 1, BX0 + 4):
            for z in range(BZ0 + 1, BZ0 + 4):
                for y in range(1, 1 + 1 + int(o.acaso("feno", x, z) * 2.5)):
                    o.por(x, y, z, feno)
        o.por(BX1 - 1, 1, 1, S("chest", facing="south", type="single", waterlogged=False))
        o.por(BX1 - 1, 1, 8, papel("barril", face="floor", facing="north"))
        o.por(BX1 - 2, 1, 8, papel("barril", face="floor", facing="north"))
        o.por(BX0 + 1, 1, 8, S("hay_block", axis="y"))
        o.por(BX0 + 1, 2, 8, S("lantern", hanging=False, waterlogged=False))
        viga(o, "z", BZ0 + 1, BZ1 - 1, 5, 9)
        o.por(9, 4, 4, S("lantern", hanging=True, waterlogged=False))
    with o.em("silo"):
        for x in range(TX0 + 1, TX1):
            for z in (3,):
                o.por(x, 1, z, S("hay_block", axis="y") if x % 2 else papel("barril", face="floor", facing="south"))
    with o.em("curral"):
        for x in range(SX0 + 1, SX1):
            o.por(x, 1, SZ0 + 1, S("hay_block", axis="y"))
        o.por(SX1 - 1, 1, SZ1 - 1, S("water_cauldron", level=3))
    dg.chao_gasto(o, [(x, z) for x in range(15, 22) for z in range(2, 8)],
                  [(0.3, S("coarse_dirt")), (0.6, S("dirt_path")), (1.01, S("coarse_dirt"))], "terreiro", escala=2.0)
    dg.musgo_na_base(o, ate_y=2, chance=0.4)
    dg.rachaduras(o, 0.1)
    for k in ("caminho:6,1,4", "caminho:1,1,9", "comodo:palheiro", "comodo:curral", "alvo:12,1,8", "alvo:13,1,1",
              "alvo:3,1,8"):
        o.aceitar(k, "borda do chão na encosta natural (1 bloco por ~5): sobe-se pulando; o resto do alcance descende daí")
    for k in ("caminho:5,6,1", "caminho:9,6,2", "caminho:4,3,5"):
        o.aceitar(k, "topo de viga ou de parede sob o telhado: vão do telhado, ninguém sobe (não é cômodo)")
    return o
