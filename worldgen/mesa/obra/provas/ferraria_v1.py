"""Ferraria do Reino (E2, construção 1).

Ficha: o ferreiro mora em cima da loja e trabalha num alpendre aberto ao lado, de frente para a rua. Quem passa
vê o braseiro aceso e o fole pela boca do alpendre; a chaminé de pedra, larga embaixo e estreita em cima, sobe
acima da cumeeira da casa e é o que se vê de longe.

Silhueta: dois volumes. A casa (9 x 10, dois andares) põe a empena para a rua, com o andar de cima de enxaimel em
balanço sobre mísulas. O alpendre (7 x 10) encosta no lado leste, com telhado de uma água em lajes de abeto que
desce da casa até os esteios. A chaminé atravessa o telhado do alpendre no fundo.

Coordenadas locais: x leste, y para cima, z sul; y=0 é o piso; a porta olha para o sul (rotação 0).
"""

from __future__ import annotations

from mesa.obra import desgaste as dg
from mesa.obra.kit import Obra, S, mistura, papel
from mesa.obra.modulos import (chamine, cornija, empena, escada_reta, janela, meia_agua, misulas, parede_caixa,
                               pilar, piso, porta, telhado_duas_aguas, trapeira, viga)

# casa: x 0..8, z 0..9 no térreo; o andar de cima avança até z=10 (balanço de 1 na rua)
CX0, CX1, CZ0, CZ1 = 0, 8, 0, 9
BALANCO = 10
# alpendre da oficina: x 9..15, z 0..9; esteios na linha x=15
AX0, AX1 = 9, 15
Y_TERREO, Y_SOBRADO, Y_BEIRAL = 0, 5, 9


def construir() -> Obra:
    o = Obra("ferraria")

    pedra = mistura(o, {S("cobblestone"): 5, S("stone_bricks"): 3, S("andesite"): 2}, "pedra")
    soco = mistura(o, {S("cobblestone"): 4, S("andesite"): 2, S("stone_bricks"): 1}, "soco")
    canto = mistura(o, {S("stone_bricks"): 3, S("polished_andesite"): 1}, "canto")

    def chao_oficina(x, y, z):                                                    # pedra gasta, cascalho em manchas
        n = o.ruido("oficina", x, z, 2.5)
        return S("gravel") if n < 0.28 else S("andesite") if n > 0.8 else S("cobblestone")

    tabua = S("spruce_planks")

    # ---------------------------------------------------------------- casa: térreo de pedra
    piso(o, CX0, CX1, CZ0, CZ1, Y_TERREO, tabua)
    parede_caixa(o, CX0, CX1, CZ0, CZ1, Y_TERREO, Y_TERREO, soco)                 # soco
    parede_caixa(o, CX0, CX1, CZ0, CZ1, 1, 3, pedra, cantos=canto)
    viga(o, "x", CX0, CX1, 4, CZ1)                                               # frechal da rua
    parede_caixa(o, CX0, CX1, CZ0, CZ1 - 1, 4, 4, pedra, cantos=canto, lados={"north", "west", "east"})
    o.por(CX0, 4, CZ1, canto(CX0, 4, CZ1))
    o.por(CX1, 4, CZ1, canto(CX1, 4, CZ1))
    o.esvaziar(CX0 + 1, 1, CZ0 + 1, CX1 - 1, 4, CZ1 - 1)

    # ---------------------------------------------------------------- casa: sobrado de enxaimel em balanço
    piso(o, CX0, CX1, CZ0, BALANCO, Y_SOBRADO, tabua)
    viga(o, "x", CX0, CX1, Y_SOBRADO, BALANCO)                                    # testa das tábuas na rua
    viga(o, "x", CX0, CX1, Y_SOBRADO, CZ0)
    viga(o, "z", CZ0 + 1, BALANCO - 1, Y_SOBRADO, CX0)
    viga(o, "z", CZ0 + 1, BALANCO - 1, Y_SOBRADO, CX1)
    misulas(o, "south", [(x, BALANCO) for x in (0, 2, 4, 6, 8)], 4)
    enx, reb = papel("enxaimel"), papel("reboco")
    parede_caixa(o, CX0, CX1, CZ0, BALANCO, 6, 8, lambda x, y, z: enx if z == BALANCO or x == CX0 else reb)
    for x, z in ((CX0, CZ0), (CX1, CZ0), (CX0, BALANCO), (CX1, BALANCO)):
        pilar(o, x, z, 6, 8)
    o.esvaziar(CX0 + 1, 6, CZ0 + 1, CX1 - 1, 8, BALANCO - 1)

    # ---------------------------------------------------------------- telhado da casa: duas águas, empena na rua
    troca = dg.telhas_remendadas(o, "brick", "polished_granite", 0.06)
    topo = telhado_duas_aguas(o, CX0 - 1, CX1 + 1, CZ0 - 1, BALANCO + 1, Y_BEIRAL, "brick", tabua, troca=troca)
    empena(o, CX0, CX1, BALANCO, Y_BEIRAL, topo, enx)
    empena(o, CX0, CX1, CZ0, Y_BEIRAL, topo, reb)
    for z in (2, 5, 8):                                                           # linhas (tirantes)
        viga(o, "x", CX0 + 1, CX1 - 1, Y_BEIRAL, z)
    trapeira(o, "west", CX0, 4, 6, Y_BEIRAL, "brick", tabua, enx, troca=troca)
    cornija(o, "west", CX0 - 1, CZ0, BALANCO, 8)

    # ---------------------------------------------------------------- aberturas da casa
    porta(o, 2, 1, CZ1, "south")
    o.por(2, 0, CZ1 + 1, S("stone_brick_stairs", facing="north", half="bottom", shape="straight", waterlogged=False))
    # balcão da loja aberto para a rua: peitoril de tora, vão de 2, verga na viga
    for x in (5, 6, 7):
        o.por(x, 1, CZ1, S("stripped_spruce_log", axis="x"))
        o.ar(x, 2, CZ1)
        o.ar(x, 3, CZ1)
    o.por(5, 2, CZ1, papel("barras"))
    o.por(7, 2, CZ1, S("lantern", hanging=False, waterlogged=False))
    # o letreiro pendurado num braço de viga na quina da rua, de lado para quem vem pela rua; a lanterna e um
    # banco sob o balanço
    viga(o, "z", BALANCO + 1, BALANCO + 2, Y_SOBRADO, CX1)
    o.por(CX1, Y_SOBRADO - 1, BALANCO + 2, papel("placa_ferreiro", face="ceiling", facing="east"))
    o.por(3, 3, CZ1 + 1, papel("lanterna_parede", face="wall", facing="south"))
    for x in (0, 1):
        o.por(x, 0, CZ1 + 1, papel("banco", facing="south", part="single"))
    # janelas
    janela(o, CX0, 2, 3, "west")
    janela(o, CX0, 2, 6, "west")
    janela(o, 6, 2, CZ0, "north")
    janela(o, 2, 6, BALANCO, "south", flores="potted_red_tulip")
    janela(o, 6, 6, BALANCO, "south", flores="potted_azure_bluet")
    janela(o, 4, 10, BALANCO, "south", persianas=False)
    janela(o, CX0, 6, 3, "west")
    janela(o, CX0, 6, 7, "west", flores="potted_dandelion")
    janela(o, 4, 6, CZ0, "north")
    janela(o, 4, 10, CZ0, "north", persianas=False, peitoril=False)
    porta(o, CX1, 1, 6, "east")                                                  # da loja para a oficina

    # ---------------------------------------------------------------- alpendre da oficina
    piso(o, AX0, AX1, CZ0, CZ1, Y_TERREO, chao_oficina)
    alturas = meia_agua(o, AX0, AX1 + 1, CZ0 - 1, CZ1 + 1, 18, "spruce", eixo="x",
                        varia=lambda x, y, z: "dark_oak" if o.ruido("ripas", x, z, 2.0) > 0.7 else "spruce")
    for x, h in alturas.items():                                                  # fecha o fundo e o tímpano
        y_laje = h // 2 - 1 if h % 2 == 0 else (h - 1) // 2
        for z in (CZ0, CZ1):
            if h % 2 == 0 and x <= AX1:
                o.por(x, y_laje, z, S("spruce_slab", type="double", waterlogged=False))
            for y in range(1 if z == CZ0 else 5, y_laje):
                if x > AX1:
                    continue
                o.por(x, y, z, pedra(x, y, z) if z == CZ0 else tabua)
    for z in (4, CZ1):
        pilar(o, AX1, z, 1, 3)
    viga(o, "x", AX0, AX1, 4, CZ1)
    viga(o, "z", CZ0 + 1, CZ1 - 1, 4, AX1)
    o.por(AX1, 4, CZ0, canto(AX1, 4, CZ0))
    for x in range(AX0, AX1 + 1):                                                 # degrau de laje na frente
        o.por(x, 0, CZ1 + 1, S("cobblestone_slab", type="bottom", waterlogged=False))

    # ---------------------------------------------------------------- a forja: lareira, coifa, chaminé
    o.encher(11, 1, 1, 14, 1, 2, S("stone_bricks"))
    o.por(12, 2, 1, papel("braseiro", facing="south"))
    o.por(13, 2, 1, papel("braseiro", facing="south"))
    o.por(14, 2, 1, papel("fole", facing="west"))
    o.por(11, 2, 1, papel("carvao"))
    for x in (12, 13):
        o.por(x, 3, 2, S("stone_brick_stairs", facing="north", half="top", shape="straight", waterlogged=False))
    o.por(11, 3, 1, S("stone_brick_stairs", facing="east", half="top", shape="straight", waterlogged=False))
    o.por(14, 3, 1, S("stone_brick_stairs", facing="west", half="top", shape="straight", waterlogged=False))
    o.ar(12, 3, 1)
    o.ar(13, 3, 1)
    o.encher(11, 2, 0, 14, 3, 0, S("stone_bricks"))
    chamine(o, 11, 14, CZ0, CZ0 + 1, 4, 17, pedra, estreita=(12, 13, CZ0, CZ0 + 1, 9))

    # ---------------------------------------------------------------- a oficina
    o.por(12, 1, 5, papel("bigorna", facing="south"))
    o.por(14, 1, 4, papel("tempera", facing="south"))
    o.por(10, 1, 7, papel("amolar", facing="south"))
    o.por(AX0, 1, 1, S("smithing_table"))
    o.por(AX0, 1, 2, papel("mesa_molde"))
    o.por(AX0, 1, 3, papel("barril", face="floor", facing="south"))
    for z in (3, 4):
        o.por(AX0, 3, z, papel("ferramentas", facing="east"))
    o.por(15, 1, 1, papel("carvao"))
    o.por(15, 1, 2, papel("carvao"))
    o.por(15, 2, 1, S("coal_block"))
    o.por(AX1, 1, 3, papel("barras"))
    o.por(11, 6, 5, S("lantern", hanging=True, waterlogged=False))                # pendurada na laje do telhado
    # lenha empilhada por fora, sob o beiral
    for z in range(2, 8):
        alto = 2 + (1 if o.acaso("lenha", z) < 0.6 else 0)
        for y in range(0, alto):
            o.por(AX1 + 1, y, z, o.escolhe({S("spruce_log", axis="x"): 3, S("oak_log", axis="x"): 2,
                                            S("birch_log", axis="x"): 1}, "lenha", z, y))

    # ---------------------------------------------------------------- loja (térreo)
    escada_reta(o, 2, 1, 1, "east", 4)
    for x in (1, 7):
        o.por(x, 1, 1, papel("barril", face="floor", facing="south"))
    o.por(7, 2, 1, papel("barril", face="floor", facing="south"))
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

    # ---------------------------------------------------------------- quarto (sobrado)
    for x in (3, 4, 5):
        o.por(x, 6, 2, papel("parapeito", facing="south", part="single"))
    o.por(1, 6, 7, S("red_bed", facing="north", part="head", occupied=False))
    o.por(1, 6, 8, S("red_bed", facing="north", part="foot", occupied=False))
    o.por(1, 6, 9, S("chest", facing="east", type="single", waterlogged=False))
    o.por(7, 6, 9, papel("barril", face="floor", facing="south"))
    o.por(7, 7, 9, papel("barril", face="floor", facing="south"))
    for x in (5, 6):
        o.por(x, 6, 6, papel("mesa", facing="south", part="single"))
    o.por(5, 6, 7, S("spruce_stairs", facing="south", half="bottom", shape="straight", waterlogged=False))
    for x in range(2, 5):
        for z in range(4, 7):
            o.por(x, 6, z, S("red_carpet" if (x, z) == (3, 5) else "brown_carpet"))
    o.por(4, 8, 5, S("lantern", hanging=True, waterlogged=False))
    o.por(7, 6, 4, S("crafting_table"))
    o.por(7, 6, 3, papel("lanterna_parede", face="floor", facing="west"))

    # ---------------------------------------------------------------- chão de fora e desgaste
    fora = [(x, z) for x in range(-2, 18) for z in range(-2, 14)]
    # terreiro da oficina: pisado na boca do alpendre, a grama volta para longe
    dg.chao_gasto(o, [(x, z) for x in range(AX0 - 2, AX1 + 3) for z in range(CZ1 + 1, CZ1 + 6)],
                  [(0.3, S("gravel")), (0.55, S("coarse_dirt")), (0.7, S("rooted_dirt")), (1.01, S("coarse_dirt"))],
                  "terreiro", escala=2.0,
                  borda=lambda x, z: 1.3 - (z - CZ1 - 1) * 0.2 - max(0, AX0 - x, x - AX1 - 1) * 0.35)
    # trilha da porta até a rua
    dg.chao_gasto(o, [(x, z) for x in (1, 2, 3) for z in range(CZ1 + 1, CZ1 + 6)],
                  [(0.25, S("coarse_dirt")), (1.01, S("dirt_path"))], "trilha",
                  borda=lambda x, z: 1.1 if x == 2 else 0.45)
    dg.musgo_na_base(o, ate_y=2, chance=0.45)
    dg.rachaduras(o, 0.12)
    dg.fuligem(o, 12.5, 0.5, 13, 18, raio=2.0, chance=0.7)
    dg.fuligem(o, 12.5, 1.0, 1, 7, raio=2.6, chance=0.6)
    dg.hera(o, "west", CZ0, CZ1, 0, 7, CX0 - 0, densidade=0.5, sobe=5)
    dg.hera(o, "north", CX0, CX1, 0, 6, CZ0, densidade=0.35, sobe=4)
    pe = [(x, z) for x, z in fora if not o.cheio(x, 0, z) and any(o.cheio(x + dx, 0, z + dz)
          for dx, dz in ((1, 0), (-1, 0), (0, 1), (0, -1)))]
    dg.mato_no_pe(o, [(x, z) for x, z in pe if z <= CZ1 or x < 0], chance=0.55)
    o.por(-1, 0, 8, papel("barril", face="floor", facing="south"))
    o.por(-1, 1, 8, S("oak_trapdoor", facing="east", half="bottom", open=False, powered=False, waterlogged=False))
    o.por(AX1 + 1, 0, CZ1, S("water_cauldron", level=2))
    for x, z in fora:                                                             # o resto do chão é grama
        o.por(x, -1, z, S("grass_block", snowy=False), so_vazio=True)
    return o
