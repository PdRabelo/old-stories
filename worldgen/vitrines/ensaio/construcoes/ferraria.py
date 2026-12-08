"""Ferraria do Reino (E2, construção 1), v2: prova de conceito do kit.

Ficha: o ferreiro mora em cima da loja; a oficina é uma ala de pedra que cruza a casa, um degrau abaixo, aberta
para um terreiro de onde se vê o braseiro aceso. A chaminé sobe da ala acima da cumeeira da casa.

Silhueta (vista de cima, que é a vista do mapa): uma cruz torta. A casa põe a empena para a rua, com telhado em
sino e as pontas levantadas; a ala da oficina entra pela água leste e forma o rincão; uma trapeira quebra a água
oeste; um telheiro de lenha encosta no lado oeste. Todas as bordas de telhado com contorno de pedra.

Encaixe: a encosta cai para o sul e para o leste. A casa corta o morro atrás (beco com arrimo) e mostra o soco na
frente; a oficina fica um degrau abaixo; o terreiro é um patamar com arrimo para a rua e escada.

Coordenadas locais: x leste, y para cima, z sul; y=0 é o piso da casa; a porta olha para o sul (rotação 0).
A v1 (caixa com telhado em V num platô) está em mesa/obra/provas/ferraria_v1.py.
"""

from __future__ import annotations

import math

from mesa.obra import desgaste as dg
from mesa.obra.encaixe import escada_de_terreno, fundacao, patamar, terreno_de_teste
from mesa.obra.kit import Obra, S, mistura, papel
from mesa.obra.modulos import chamine, escada_reta, janela, misulas, parede_caixa, pilar, piso, porta, viga
from mesa.obra.telhado import Telhado

# casa: x 0..8, z 0..9; o sobrado avança até z=10
CX0, CX1, CZ0, CZ1, BALANCO = 0, 8, 0, 9, 10
# ala da oficina: x 9..15 (a ponta oeste encosta na casa), z 2..8; piso um degrau abaixo
AX1, AZ0, AZ1, Y_OFICINA = 15, 2, 8, -1
Y_TERREIRO = -2


def encosta(o: Obra):
    """A encosta de teste: cai para o sul e para o leste, com ondulação."""
    def altura(x, z):
        h = 1.6 - 0.34 * (z - 2) - 0.2 * (x - 5) + (o.ruido("encosta", x, z, 6) - 0.5) * 1.4
        return max(-9, min(3, math.floor(h)))
    terreno_de_teste(o, altura, -16, 30, -12, 38)


def construir() -> Obra:
    o = Obra("ferraria")
    o.pisos = [1, 6]                         # térreo e sobrado (a oficina fica um degrau abaixo do térreo)
    encosta(o)
    # cômodos reservados (volume de ar, do piso ao teto): telhado, forro, chaminé e desgaste não entram; só o que
    # é do cômodo (with o.em(nome)) fica dentro. O sobrado é aberto até o telhado, o volume vai só até o beiral.
    o.comodo("loja", 1, 1, 1, 7, 4, 8)
    o.comodo("sobrado", 1, 6, 1, 7, 8, 9)
    o.comodo("oficina", 9, 0, 4, 14, 3, 7)

    pedra = mistura(o, {S("cobblestone"): 5, S("stone_bricks"): 3, S("andesite"): 2}, "pedra")
    canto = mistura(o, {S("stone_bricks"): 3, S("polished_andesite"): 1}, "canto")
    arrimo = mistura(o, {S("cobblestone"): 4, S("mossy_cobblestone"): 2, S("andesite"): 1}, "arrimo")
    tabua = S("spruce_planks")
    enx, reb = papel("enxaimel"), papel("reboco")

    def chao_oficina(x, y, z):
        n = o.ruido("oficina", x, z, 2.5)
        return S("gravel") if n < 0.28 else S("andesite") if n > 0.8 else S("cobblestone")

    # ================================================================ encaixe no morro
    beco_e_telheiro = [(x, z) for x in range(-5, CX1 + 2) for z in range(-2, 0)] + \
                      [(x, z) for x in range(-5, 0) for z in range(0, 9)]
    patamar(o, beco_e_telheiro, 0, topo=S("coarse_dirt"), arrimo=arrimo)
    fundacao(o, CX0, CX1, CZ0, CZ1, 0, pedra)
    fundacao(o, CX1 + 1, AX1, AZ0, AZ1, Y_OFICINA, pedra)
    terreiro = [(x, z) for x in range(CX1 + 1, AX1 + 3) for z in range(AZ1 + 1, AZ1 + 6)]
    patamar(o, terreiro, Y_TERREIRO, topo=S("coarse_dirt"), arrimo=arrimo)

    # ================================================================ casa: térreo de pedra
    piso(o, CX0, CX1, CZ0, CZ1, 0, tabua)
    parede_caixa(o, CX0, CX1, CZ0, CZ1, 0, 0, pedra)
    parede_caixa(o, CX0, CX1, CZ0, CZ1, 1, 3, pedra, cantos=canto)
    viga(o, "x", CX0, CX1, 4, CZ1)
    parede_caixa(o, CX0, CX1, CZ0, CZ1 - 1, 4, 4, pedra, cantos=canto, lados={"north", "west", "east"})
    o.por(CX0, 4, CZ1, canto(CX0, 4, CZ1))
    o.por(CX1, 4, CZ1, canto(CX1, 4, CZ1))
    o.esvaziar(CX0 + 1, 1, CZ0 + 1, CX1 - 1, 4, CZ1 - 1)

    # ================================================================ sobrado de enxaimel em balanço
    piso(o, CX0, CX1, CZ0, BALANCO, 5, tabua)
    viga(o, "x", CX0, CX1, 5, BALANCO)
    viga(o, "x", CX0, CX1, 5, CZ0)
    viga(o, "z", CZ0 + 1, BALANCO - 1, 5, CX0)
    viga(o, "z", CZ0 + 1, BALANCO - 1, 5, CX1)
    misulas(o, "south", [(x, BALANCO) for x in (0, 2, 4, 6, 8)], 4)
    parede_caixa(o, CX0, CX1, CZ0, BALANCO, 6, 8, lambda x, y, z: enx if z == BALANCO or x == CX0 else reb)
    for x, z in ((CX0, CZ0), (CX1, CZ0), (CX0, BALANCO), (CX1, BALANCO)):
        pilar(o, x, z, 6, 8)
    o.esvaziar(CX0 + 1, 6, CZ0 + 1, CX1 - 1, 8, BALANCO - 1)

    # ================================================================ ala da oficina (paredes)
    piso(o, CX1 + 1, AX1, AZ0, AZ1, Y_OFICINA, chao_oficina)
    parede_caixa(o, CX1 + 1, AX1, AZ0, AZ1, 0, 3, pedra, cantos=canto, lados={"north", "east"})
    for x in (11, AX1):
        pilar(o, x, AZ1, 0, 2)
    viga(o, "x", CX1 + 1, AX1, 3, AZ1)

    # ================================================================ telhados (por volumes)
    troca = dg.telhas_remendadas(o, "brick", "polished_granite", 0.06)
    tel = Telhado()
    tel.volume("casa", CX0 - 1, CX1 + 1, CZ0 - 1, BALANCO + 1, 9, perfil="sino", forro=tabua, pontas=True)
    tel.volume("trapeira", CX0 - 1, 3, 3, 7, 10, eixo="x", forro=tabua)
    tel.volume("oficina", 6, AX1 + 1, AZ0 - 1, AZ1 + 1, 4, eixo="x", perfil="ingreme", forro=tabua, pontas=True)
    tel.volume("telheiro", -5, CX0 - 1, 1, 8, 3, forma="uma_agua", sobe="east", perfil="reto", telha="spruce",
               forro=tabua)
    tel.assentar(o, contorno="stone_brick", onde=("empena", "cumeeira", "espigao", "beiral"), troca=troca)
    for z in range(1, 9):                                                          # o telheiro encosta na parede
        o.por(-1, 6, z, tabua)                                                     # (a coluna x=-1 é do beiral da casa)
        o.por(-1, 7, z, S("spruce_stairs", facing="east", half="bottom", shape="straight", waterlogged=False))
    tel.empena(o, "z", BALANCO, CX0, CX1, 9, enx)
    tel.empena(o, "z", CZ0, CX0, CX1, 9, reb)
    tel.empena(o, "x", CX0, 4, 6, 9, enx)                                          # a frente da trapeira
    tel.empena(o, "x", AX1, AZ0, AZ1, 4, enx)                                      # a empena leste da oficina
    for y in (9, 10):                                                              # janela da trapeira
        o.por(CX0, y, 5, S("glass_pane"))
        o.ar(CX0 + 1, y, 5)
    for z in (3, 7):                                                               # tirantes à vista no sótão:
        viga(o, "x", 1, 7, 9, z)                                                   # de forro a forro, sem fresta
    o.aceitar("caminho:3,10,3", "sótão acima dos tirantes: vão do telhado, ninguém sobe (não é cômodo)")
    o.aceitar("caminho:3,10,7", "sótão acima dos tirantes: vão do telhado, ninguém sobe (não é cômodo)")

    # ================================================================ aberturas da casa
    porta(o, 2, 1, CZ1, "south")
    escada_de_terreno(o, 2, CZ1, "south", 0, soleira=True)
    for x in (5, 6, 7):                                                            # balcão aberto para a rua
        o.por(x, 1, CZ1, S("stripped_spruce_log", axis="x"))
        o.ar(x, 2, CZ1)
        o.ar(x, 3, CZ1)
    o.por(5, 2, CZ1, papel("barras"))
    o.por(7, 2, CZ1, S("lantern", hanging=False, waterlogged=False))
    viga(o, "z", BALANCO + 1, BALANCO + 2, 5, CX1)                                 # braço da placa
    o.por(CX1, 4, BALANCO + 2, papel("placa_ferreiro", face="ceiling", facing="east"))
    o.por(3, 3, CZ1 + 1, papel("lanterna_parede", face="wall", facing="south"))
    for x in (0, 1):
        o.por(x, o.g(x, CZ1 + 1) + 1, CZ1 + 1, papel("banco", facing="south", part="single"))
    janela(o, CX0, 2, 3, "west")
    janela(o, CX0, 2, 6, "west")
    janela(o, 6, 2, CZ0, "north")
    janela(o, 2, 6, BALANCO, "south", flores="potted_red_tulip")
    janela(o, 6, 6, BALANCO, "south", flores="potted_azure_bluet")
    janela(o, 4, 10, BALANCO, "south", persianas=False)
    janela(o, CX0, 6, 2, "west")
    janela(o, CX0, 6, 8, "west", flores="potted_dandelion")
    janela(o, 4, 6, CZ0, "north")
    porta(o, CX1, 1, 5, "east")                                                    # da loja para a oficina
    with o.em("oficina"):                                                          # soleira de laje: 0,5 + 0,5
        o.por(CX1 + 1, 0, 5, S("spruce_slab", type="bottom", waterlogged=False))

    # ================================================================ a forja: lareira, coifa, chaminé
    with o.em("oficina"):
        o.encher(11, 0, 3, 14, 0, 4, S("stone_bricks"))
        o.por(12, 1, 3, papel("braseiro", facing="south"))
        o.por(13, 1, 3, papel("braseiro", facing="south"))
        o.por(14, 1, 3, papel("fole", facing="west"))
        o.por(11, 1, 3, papel("carvao"))
        for x in (11, 14):                                                         # ombreiras da coifa (seguram a
            o.por(x, 2, 4, pedra(x, 2, 4))                                         # verga e se apoiam na lareira)
        for x in (12, 13):                                                         # a verga: escada de cabeça para baixo
            o.por(x, 2, 4, S("stone_brick_stairs", facing="north", half="top", shape="straight",
                             waterlogged=False))
        for x in (11, 14):                                                         # carvão só nos cantos da borda: na
            o.por(x, 1, 4, papel("carvao"))                                        # frente esconderia o leito, que é baixo
        o.por(11, 2, 3, S("stone_brick_stairs", facing="east", half="top", shape="straight", waterlogged=False))
        o.por(14, 2, 3, S("stone_brick_stairs", facing="west", half="top", shape="straight", waterlogged=False))
    o.ar(12, 2, 3)
    o.ar(13, 2, 3)
    o.aceitar("cabeca:oficina:12,1,4", "borda da lareira sob a verga da coifa (y 2): 1 de altura, ninguém fica ali")
    o.aceitar("alvo:12,1,3", "o leito fica atrás da borda da lareira: a 2 blocos do piso, ao alcance, e não se usa")
    chamine(o, 11, 14, AZ0, AZ0 + 1, 3, 19, pedra, estreita=(12, 13, AZ0, AZ0 + 1, 9))

    # ================================================================ a oficina
    with o.em("oficina"):
        o.por(12, 0, 6, papel("bigorna", facing="south"))
        o.por(14, 0, 6, papel("tempera", facing="south"))
        o.por(10, 0, 7, papel("amolar", facing="south"))
        o.por(CX1 + 1, 0, 3, S("smithing_table"))
        o.por(CX1 + 1, 0, 4, papel("mesa_molde"))
        o.por(CX1 + 1, 0, 6, papel("barril", face="floor", facing="south"))
        for z in (6, 7):
            o.por(CX1 + 1, 2, z, papel("ferramentas", facing="east"))
        o.por(10, 0, 3, papel("carvao"))
        o.por(AX1 - 1, 0, 7, papel("barras"))
    o.por(11, 6, 6, S("lantern", hanging=True, waterlogged=False))
    for x in range(10, 15):                                                        # degrau para o terreiro
        o.por(x, Y_TERREIRO + 1, AZ1 + 1, S("cobblestone_stairs", facing="north", half="bottom", shape="straight",
                                            waterlogged=False))
    for z in range(AZ0 + 1, AZ1 + 1):                                              # lenha encostada na empena
        alto = 2 + (1 if o.acaso("lenha", z) < 0.6 else 0)
        base = o.g(AX1 + 1, z) + 1
        for y in range(base, base + alto):
            o.por(AX1 + 1, y, z, o.escolhe({S("spruce_log", axis="x"): 3, S("oak_log", axis="x"): 2,
                                             S("birch_log", axis="x"): 1}, "lenha", z, y))

    # ================================================================ telheiro de lenha (oeste)
    for x, z in ((-5, 1), (-5, 8)):
        pilar(o, x, z, 1, 2)
    for z in range(2, 8):                                                          # lenha em pilha
        alto = 1 + (2 if o.acaso("lenha_o", z) < 0.7 else 0)                       # 1 ou 3: o topo de 3 bate no forro
        for y in range(1, 1 + alto):
            o.por(-2, y, z, o.escolhe({S("spruce_log", axis="z"): 3, S("oak_log", axis="z"): 2}, "lenha_o", z, y))
    o.por(-4, 1, 3, S("stripped_oak_log", axis="y"))                               # cepo de rachar lenha
    o.por(-4, 1, 6, papel("barril", face="floor", facing="east"))
    o.por(-4, 1, 7, papel("carvao"))

    # ================================================================ loja (térreo)
    with o.em("loja"):
        escada_reta(o, 2, 1, 1, "east", andar=5)
        o.por(1, 1, 1, papel("barril", face="floor", facing="south"))
        o.por(3, 1, 1, papel("barril", face="floor", facing="south"))             # sob o degrau baixo da escada
        o.por(7, 1, 1, papel("barril", face="floor", facing="south"))
        o.por(7, 1, 2, S("chest", facing="west", type="single", waterlogged=False))
        o.por(1, 1, 8, papel("barril", face="lying", facing="south"))
        o.por(1, 1, 7, S("chest", facing="east", type="single", waterlogged=False))
        for x in (3, 4):
            o.por(x, 1, 5, papel("mesa", facing="south", part="single"))
            o.por(x, 1, 4, papel("banco", facing="south", part="single"))
        for z in range(5, 9):
            o.por(2, 1, z, S("brown_carpet"))
        o.por(4, 4, 6, S("lantern", hanging=True, waterlogged=False))
        o.por(6, 1, 8, S("spruce_stairs", facing="north", half="bottom", shape="straight", waterlogged=False))

    # ================================================================ quarto (sobrado)
    with o.em("sobrado"):
        for x in (3, 4, 5):                                                        # guarda do vão da escada
            o.por(x, 6, 2, papel("parapeito", facing="south", part="single"))
        o.por(1, 6, 7, S("red_bed", facing="north", part="head", occupied=False))
        o.por(1, 6, 8, S("red_bed", facing="north", part="foot", occupied=False))
        o.por(1, 6, 9, S("chest", facing="east", type="single", waterlogged=False))
        o.por(7, 6, 9, papel("barril", face="floor", facing="south"))
        for x in (5, 6):
            o.por(x, 6, 6, papel("mesa", facing="south", part="single"))
        o.por(5, 6, 7, S("spruce_stairs", facing="south", half="bottom", shape="straight", waterlogged=False))
        for x in range(2, 5):
            for z in range(4, 7):
                o.por(x, 6, z, S("red_carpet" if (x, z) == (3, 5) else "brown_carpet"))
        for z in (3, 7):                                                           # lanternas sob os tirantes
            o.por(4, 8, z, S("lantern", hanging=True, waterlogged=False))
        o.por(7, 6, 4, S("crafting_table"))

    # ================================================================ chão, escada para a rua, desgaste
    dg.chao_gasto(o, terreiro, [(0.3, S("gravel")), (0.55, S("coarse_dirt")), (0.7, S("rooted_dirt")),
                                (1.01, S("coarse_dirt"))], "terreiro", escala=2.0)
    escada_de_terreno(o, 12, AZ1 + 5, "south", Y_TERREIRO, material="cobblestone", largura=2)
    trilha = [(x, z) for x in (1, 2, 3) for z in range(CZ1 + 2, CZ1 + 9)]
    dg.chao_gasto(o, trilha, [(0.25, S("coarse_dirt")), (1.01, S("dirt_path"))], "trilha",
                  borda=lambda x, z: 1.1 if x == 2 else 0.45)
    dg.musgo_na_base(o, ate_y=2, chance=0.45)
    dg.rachaduras(o, 0.12)
    dg.fuligem(o, 12.5, 2.5, 16, 21, raio=2.0, chance=0.7)
    dg.fuligem(o, 12.5, 3.0, 0, 6, raio=2.6, chance=0.6)
    dg.hera(o, "north", CX0, CX1, 1, 6, CZ0, densidade=0.4, sobe=4)
    dg.hera(o, "east", AZ0, AZ1, -2, 3, AX1, densidade=0.35, sobe=3)
    pegadas = set()
    for x0, x1, z0, z1 in ((CX0, CX1, CZ0, CZ1), (CX1 + 1, AX1, AZ0, AZ1)):
        pegadas |= {(x, z) for x in range(x0, x1 + 1) for z in range(z0, z1 + 1)}
    pe = [(x, z) for x in range(-7, 20) for z in range(-4, 18) if (x, z) not in pegadas
          and any((x + dx, z + dz) in pegadas for dx, dz in ((1, 0), (-1, 0), (0, 1), (0, -1)))]
    dg.mato_no_pe(o, pe, chance=0.55)
    o.aceitar("caminho:16,0,6", "topo da pilha de lenha encostada na empena leste, sob o beiral: ninguém sobe, não é piso")
    o.por(AX1 + 2, o.g(AX1 + 2, AZ1 + 2) + 1, AZ1 + 2, S("water_cauldron", level=2))
    return o
