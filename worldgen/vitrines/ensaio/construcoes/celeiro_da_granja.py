"""Celeiro da Granja das Ervas (lote u0012), v2: o volume mais alto do lote, no patamar y75.

A v1 era um corpo com telhado ondulado e um silo. A v2 parte da silhueta de longe (o alvo é o celeiro de fazendeiro
do mapa oficial do Minecraft): camadas e corpos de alturas diferentes.
 - o corpo do palheiro com telhado de MANSARDA (água íngreme embaixo, rasa em cima), empena grande para o pátio, a leste;
 - o alpendre do guincho: um segundo telhado de duas águas, mais baixo, que sai da empena sobre a porta grande, com o
   braço do guincho e um fardo pendurado acima dele;
 - o silo redondo de pedra no noroeste, com chapéu cônico alto e escuro, que atravessa os outros telhados;
 - o anexo de uma água das ovelhas ao sudoeste, o depósito fechado ao norte (outra altura, outra telha) e o telheiro
   aberto das carroças ao sul.
Telhas em manchas (abeto, carvalho escuro, carvalho, pedra musgosa), folhagem e musgo.
Celeiro isolado (não ligado à casa), ao contrário do sítio do E2. Porta grande para leste (rotação do lote 0).
"""

from __future__ import annotations

from mesa.obra import desgaste as dg
from mesa.obra.encaixe import escada_de_terreno, fundacao
from mesa.obra.granja import folhagem_no_telhado, pontas_de_caibro, telha_viva
from mesa.obra.kit import Obra, S, mistura, papel
from mesa.obra.lugar import no_lugar
from mesa.obra.modulos import janela, parede_caixa, pilar, piso, porta, viga
from mesa.obra.telhado import Telhado

BX0, BX1, BZ0, BZ1 = 5, 14, 0, 9      # corpo
TX0, TX1, TZ0, TZ1 = 0, 4, 0, 4       # silo 5x5 com os cantos cortados
SX0, SX1, SZ0, SZ1 = 0, 4, 5, 9       # anexo das ovelhas
NX0, NX1, NZ0, NZ1 = 6, 12, -4, 0     # depósito ao norte
TORA = lambda eixo: S("stripped_dark_oak_log", axis=eixo)   # noqa: E731


def redondo(x, z):
    return (x in (TX0, TX1) or z in (TZ0, TZ1)) and not ((x in (TX0, TX1)) and (z in (TZ0, TZ1)))


def construir() -> Obra:
    o = Obra("celeiro_da_granja")
    L = no_lugar(o)
    L.assentar(0, 14, -4, 9, como="mediana")
    L.vestir(o, -12, 30, -14, 24)
    o.frente = "leste"
    o.comodo("palheiro", BX0 + 1, 1, BZ0 + 1, BX1 - 1, 5, BZ1 - 1)
    o.comodo("silo", TX0 + 1, 1, TZ0 + 1, TX1 - 1, 7, TZ1 - 1)
    o.comodo("curral", SX0 + 1, 1, SZ0 + 1, SX1 - 1, 3, SZ1 - 1)
    o.comodo("deposito", NX0 + 1, 1, NZ0 + 1, NX1 - 1, 3, NZ1 - 1)

    pedra = mistura(o, {S("cobblestone"): 5, S("stone_bricks"): 3, S("andesite"): 2, S("mossy_cobblestone"): 1}, "pedra")
    canto = mistura(o, {S("stone_bricks"): 3, S("polished_andesite"): 1}, "canto")
    tabua = mistura(o, {S("spruce_planks"): 5, S("dark_oak_planks"): 2, S("oak_planks"): 1}, "tabua")
    feno = S("hay_block", axis="y")

    for (x0, x1, z0, z1) in ((BX0, BX1, BZ0, BZ1), (TX0, TX1, TZ0, TZ1), (SX0, SX1, SZ0, SZ1), (NX0, NX1, NZ0, NZ1)):
        fundacao(o, x0, x1, z0, z1, 0, pedra)
        piso(o, x0, x1, z0, z1, 0, S("coarse_dirt") if (x0, z0) == (SX0, SZ0) else tabua)

    # ---- corpo: pedra até 1, tábua e vigas aparentes acima
    parede_caixa(o, BX0, BX1, BZ0, BZ1, 0, 1, pedra, cantos=canto)
    parede_caixa(o, BX0, BX1, BZ0, BZ1, 2, 5, lambda x, y, z: S("spruce_planks") if (x + z) % 3 else tabua(x, y, z),
                 cantos=lambda x, y, z: TORA("y"))
    for z in (BZ0, BZ1):
        viga(o, "x", BX0, BX1, 5, z)
    for x in (BX0, BX1):
        viga(o, "z", BZ0, BZ1, 5, x)
    o.esvaziar(BX0 + 1, 1, BZ0 + 1, BX1 - 1, 5, BZ1 - 1)

    # ---- silo redondo
    for y in range(0, 8):
        for x in range(TX0, TX1 + 1):
            for z in range(TZ0, TZ1 + 1):
                if redondo(x, z):
                    o.por(x, y, z, canto(x, y, z) if y in (0, 4) else pedra(x, y, z))
    o.esvaziar(TX0 + 1, 1, TZ0 + 1, TX1 - 1, 7, TZ1 - 1)
    # ---- anexo das ovelhas (frente aberta ao sul)
    parede_caixa(o, SX0, SX1, SZ0, SZ1, 0, 2, pedra, cantos=canto, lados={"west", "south", "east"})
    o.esvaziar(SX0 + 1, 1, SZ0 + 1, SX1 - 1, 3, SZ1 - 1)
    for x in (SX0 + 1, SX0 + 2, SX1 - 1):
        o.ar(x, 1, SZ1)
        o.ar(x, 2, SZ1)
    # ---- depósito fechado ao norte
    parede_caixa(o, NX0, NX1, NZ0, NZ1, 0, 1, pedra, cantos=canto)
    parede_caixa(o, NX0, NX1, NZ0, NZ1, 2, 3, lambda x, y, z: tabua(x, y, z), cantos=lambda x, y, z: TORA("y"))
    o.esvaziar(NX0 + 1, 1, NZ0 + 1, NX1 - 1, 3, NZ1 - 1)

    # ---- aberturas
    for z in (3, 4, 5):                                            # porta grande leste, lintel de tora
        for y in (1, 2):
            o.ar(BX1, y, z)
        o.por(BX1, 3, z, TORA("z"))
    o.por(BX1, 1, 3, S("spruce_fence_gate", facing="east", open=True, in_wall=False, powered=False))
    o.por(BX1, 1, 5, S("spruce_fence_gate", facing="east", open=True, in_wall=False, powered=False))
    for y in (6, 7, 8):                                            # a porta do palheiro, na empena
        for z in (4, 5):
            o.ar(BX1, y, z)
    for z in (3, 6):
        for y in (6, 7, 8):
            o.por(BX1, y, z, TORA("y"))
    for z in (4, 5):
        o.por(BX1, 9, z, TORA("z"))
    for y in (1, 2):                                               # passagem em arco do palheiro para o silo
        o.ar(BX0, y, 2)
        o.ar(TX1, y, 2)
    porta(o, TX0, 1, 2, "west", dobradica="right")
    escada_de_terreno(o, TX0, 2, "west", 0, soleira=True)
    porta(o, 9, 1, NZ0, "north")                                   # depósito
    escada_de_terreno(o, 9, NZ0, "north", 0, soleira=True)
    for y in (1, 2):
        o.ar(9, y, BZ0)                                            # e passagem do palheiro para o depósito
    janela(o, TX1, 3, 3, "east", altura=1, persianas=False)
    janela(o, BX0 + 4, 2, BZ1, "south")
    janela(o, 7, 2, NZ0, "north", altura=1, persianas=False)

    # ---- alpendre do guincho: deck, postes e escada
    fundacao(o, 15, 16, 2, 7, 0, pedra)
    piso(o, 15, 16, 2, 7, 0, tabua)
    for z in (1, 8):
        pilar(o, 17, z, o.g(17, z) + 1, 3)
    viga(o, "z", 1, 8, 4, 17)
    escada_de_terreno(o, 16, 3, "east", 0, soleira=True, largura=3)
    # ---- telheiro das carroças ao sul
    for x in (BX0 + 1, BX0 + 5, BX1):
        pilar(o, x, BZ1 + 5, o.g(x, BZ1 + 5) + 1, 2)

    # ================================================================ telhados
    troca = telha_viva(o, "spruce", [("dark_oak", 0.0, 0.24), ("mossy_cobblestone", 0.24, 0.36), ("oak", 0.74, 1.01)],
                       remendo=0.08)
    troca_silo = telha_viva(o, "deepslate_tile", [("mossy_cobblestone", 0.0, 0.3), ("stone_brick", 0.7, 1.01)],
                            remendo=0.06)
    tel = Telhado()
    # mansarda: duas águas íngremes embaixo e rasas em cima
    tel.volume("corpo", BX0 - 1, BX1 + 2, BZ0 - 1, BZ1 + 1, 6, eixo="x", perfil=[4, 4, 1, 1, 1], telha="spruce",
               forro=S("spruce_planks"), pontas=True)
    # o alpendre do guincho: outro telhado, mais baixo, saindo da empena
    tel.volume("alpendre", BX1, 18, BZ0, BZ1 + 0, 4, eixo="x", perfil=[2, 2, 2], telha="oak", forro=S("oak_planks"),
               pontas=True)
    tel.volume("anexo", SX0 - 1, SX1 + 1, SZ0, SZ1 + 2, 3, forma="uma_agua", sobe="north", perfil="baixo",
               telha="spruce", forro=S("spruce_planks"))
    tel.volume("deposito", NX0 - 1, NX1 + 1, NZ0 - 2, NZ1 + 1, 4, forma="uma_agua", sobe="south", perfil=[1, 2],
               telha="dark_oak", forro=S("dark_oak_planks"))
    tel.volume("carroca", BX0 + 1, BX1 + 1, BZ1 + 1, BZ1 + 6, 3, forma="uma_agua", sobe="north", perfil=[1, 2],
               telha="spruce", forro=S("spruce_planks"))
    tel.excluir({(x, z) for x in range(TX0, TX1 + 1) for z in range(TZ0, TZ1 + 1)})
    outro = ("alpendre", "deposito")
    tel.assentar(o, contorno="stone_brick", onde=("empena", "cumeeira", "espigao"),
                 troca=lambda x, y, z, s: troca(x, y, z, s) if tel.dono[(x, z)].nome not in outro else s)
    cone = Telhado()
    cone.volume("silo", TX0 - 1, TX1 + 1, TZ0 - 1, TZ1 + 1, 8, forma="cone", perfil=[2, 3, 4, 6], telha="deepslate_tile",
                forro=S("stone_bricks"))
    cone.assentar(o, troca=troca_silo)
    top = cone.topo(2, 2)
    if top is not None:
        o.por(2, top, 2, S("deepslate_tiles"))
        o.por(2, top + 1, 2, S("spruce_fence", waterlogged=False))
        o.por(2, top + 2, 2, S("lightning_rod", facing="up", powered=False, waterlogged=False))
    folhagem_no_telhado(o, tel, chance=0.09, musgo=0.14)
    tel.empena(o, "x", BX1, BZ0, BZ1, 6, tabua)
    tel.empena(o, "x", BX0, BZ0, BZ1, 6, tabua)
    pontas_de_caibro(o, BX0, BX1, BZ0, BZ1, 5, passo=3)
    # o braço do guincho acima do alpendre, com a corrente e o fardo
    viga(o, "x", BX1, BX1 + 4, 10, 4)
    o.por(BX1 + 4, 9, 4, S("chain", axis="y"))
    o.por(BX1 + 4, 8, 4, S("hay_block", axis="y"))

    # ---- interior
    with o.em("palheiro"):
        for x in range(BX0 + 1, BX0 + 4):
            for z in range(BZ0 + 1, BZ0 + 4):
                for y in range(1, 2 + int(o.acaso("feno", x, z) * 2.5)):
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
            o.por(x, 1, 3, S("hay_block", axis="y") if x % 2 else papel("barril", face="floor", facing="south"))
    with o.em("curral"):
        for x in range(SX0 + 1, SX1):
            o.por(x, 1, SZ0 + 1, S("hay_block", axis="y"))
        o.por(SX1 - 1, 1, SZ1 - 1, S("water_cauldron", level=3))
    with o.em("deposito"):
        for x in (NX0 + 1, NX0 + 2, NX1 - 2, NX1 - 1):
            o.por(x, 1, NZ0 + 1, papel("barril", face="floor", facing="south"))
        o.por(NX0 + 1, 1, NZ1 - 1, S("chest", facing="south", type="single", waterlogged=False))
        o.por(NX1 - 1, 1, NZ1 - 1, S("composter", level=4))
    for x, z in ((BX0 + 3, BZ1 + 3), (BX0 + 4, BZ1 + 3)):          # a carroça de feno, no chão de fora
        o.por(x, o.g(x, z) + 1, z, S("hay_block", axis="x"))
    dg.chao_gasto(o, [(x, z) for x in range(18, 26) for z in range(2, 8)],
                  [(0.3, S("coarse_dirt")), (0.6, S("dirt_path")), (1.01, S("coarse_dirt"))], "terreiro", escala=2.0)
    dg.musgo_na_base(o, ate_y=2, chance=0.4)
    dg.rachaduras(o, 0.1)
    for k in ("caminho:6,6,0", "caminho:4,3,5", "caminho:6,4,-3", "caminho:12,4,-3"):
        o.aceitar(k, "topo de viga ou de parede sob o telhado: vão do telhado, ninguém sobe (não é cômodo)")
    for k in ("caminho:1,1,9", "comodo:curral", "alvo:3,1,8"):
        o.aceitar(k, "só se chega pulando pela borda do chão na encosta (hipótese: relevo de 1 bloco; a verificar no jogo)")
    return o
