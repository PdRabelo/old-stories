"""Sítio do fazendeiro (E2, construção 3): o entorno conta quem mora ali.

Ficha: o fazendeiro cria gado de leite e faz queijo. A casa dele e o celeiro foram ligados por uma passagem
coberta: ele vai do fogão ao curral sem se molhar, e a carroça fica guardada ali, no meio. Assinatura: a
passagem coberta de tora redonda entre a casa e o celeiro, com a carroça carregada de feno parada embaixo, e o
braço do guincho do feno saindo da empena do celeiro.

Silhueta (de cima): um "H" deitado de três corpos em fila: o celeiro comprido de telhado mansarda (cumeeira em z),
a passagem baixa que o liga à casa (cumeeira em z também, mais baixa, empena aberta), e a casa de telhado
íngreme de barro (cumeeira em x, cruzando o celeiro). Um alpendre de uma água na frente da casa; chaminé na
empena leste; tendal de feno aberto atrás do celeiro (quatro toras redondas e um chapéu pirâmide).

Entorno: terreiro de terra batida na frente, poço de pedra com roldana, horta cercada com espantalho num terraço
abaixo, curral de cerca a oeste ligado à porta do celeiro, lenha empilhada sob o beiral norte, três macieiras.

A tora redonda (rounded_log) só entra em lugar aberto (passagem, alpendre, tendal, poço): ela deixa um pouco do
bloco aparecer por dentro e ainda não serve de parede de cômodo.

Coordenadas locais: x leste, y para cima, z sul; y=0 é o piso; a porta olha para o sul (rotação 0).
"""

from __future__ import annotations

import math

from mesa.obra import desgaste as dg
from mesa.obra.encaixe import escada_de_terreno, fundacao, patamar, terreno_de_teste
from mesa.obra.kit import Obra, S, mistura, papel
from mesa.obra.modulos import chamine, escada_reta, janela, parede_caixa, piso, porta, tora, viga
from mesa.obra.telhado import Telhado

# celeiro: x 0..9, z 0..12; térreo y1..4, piso do palheiro y5, palheiro y6..7, beiral y7
BX0, BX1, BZ0, BZ1 = 0, 9, 0, 12
# passagem coberta: x 10..15, z 0..7; pilares y1..3, vigas y4, beiral y5
PX0, PX1, PZ0, PZ1 = 10, 15, 0, 7
# casa: x 16..25, z 0..7; sala y1..3, piso de cima y4, quarto y5..6, beiral y6
HX0, HX1, HZ0, HZ1 = 16, 25, 0, 7
# alpendre da casa
AX0, AX1, AZ0, AZ1 = 20, 24, 8, 9
# tendal atrás do celeiro (chão em y=-1)
TX0, TX1, TZ0, TZ1 = 3, 7, -8, -4
# horta num terraço mais baixo
HCX, HCZ, HRX, HRZ, Y_HORTA = 28, 25, 10.5, 8.5, -2   # centro e raios da mancha da horta
# curral a oeste
KX0, KX1, KZ0, KZ1 = -10, -3, 2, 16


def terreno(o: Obra):
    """Quase plano até a casa; cai devagar para o sul (a horta fica no degrau de baixo)."""
    def altura(x, z):
        h = -1.0
        if z > 14:
            h -= (z - 14) * 0.13
        h += (o.ruido("terreno", x, z, 8) - 0.5) * 1.1
        return max(-5, min(-1, math.floor(h)))
    terreno_de_teste(o, altura, -16, 46, -14, 40)


# ---------------------------------------------------------------- peças de tora redonda (lugar aberto)
def tr_pilar(o: Obra, x, z, y0, y1):
    for y in range(y0, y1 + 1):
        o.por(x, y, z, papel("tora_redonda_pilar", part="single"))


def tr_viga(o: Obra, eixo, a0, a1, y, fixo):
    for a in range(min(a0, a1), max(a0, a1) + 1):
        x, z = (a, fixo) if eixo == "x" else (fixo, a)
        o.por(x, y, z, papel("tora_redonda_viga", axis=eixo, part="single"))


def cerca(o: Obra, x, z, y=None, madeira="spruce"):
    o.por(x, o.g(x, z) + 1 if y is None else y, z, S(f"{madeira}_fence", waterlogged=False))


def portao(o: Obra, x, z, facing, y=None, madeira="spruce"):
    o.por(x, o.g(x, z) + 1 if y is None else y, z,
          S(f"{madeira}_fence_gate", facing=facing, in_wall=False, open=False, powered=False))


def arvore(o: Obra, x, z, altura=4, raio=2.6, chave="arv"):
    """Macieira: tronco curto e copa redonda e irregular."""
    g = o.g(x, z)
    for y in range(g + 1, g + altura + 1):
        o.por(x, y, z, S("oak_log", axis="y"))
    cy = g + altura
    folha = S("oak_leaves", persistent=True, distance=1, waterlogged=False)
    r = math.ceil(raio) + 1
    for dx in range(-r, r + 1):
        for dy in range(-2, 3):
            for dz in range(-r, r + 1):
                d = math.sqrt(dx * dx + dz * dz + (dy * 1.35) ** 2)
                if d <= raio + (o.acaso(chave, x + dx, cy + dy, z + dz) - 0.5) * 1.3:
                    if (dx, dz) == (0, 0) and dy <= 0:
                        continue
                    o.por(x + dx, cy + dy, z + dz, folha, so_vazio=True)


def construir() -> Obra:
    o = Obra("sitio_fazendeiro")
    o.pisos = [1, 5]
    o.frente = "sul"
    terreno(o)
    # cômodos reservados: telhado, forro, chaminé e desgaste não entram neles
    o.comodo("celeiro", 1, 1, 1, 8, 4, 11)
    o.comodo("palheiro", 1, 6, 1, 8, 7, 11)
    o.comodo("sala", HX0 + 1, 1, 1, HX1 - 1, 3, 6)
    o.comodo("quarto", HX0 + 1, 5, 1, HX1 - 1, 6, 6)

    pedra = mistura(o, {S("cobblestone"): 4, S("stone_bricks"): 2, S("andesite"): 2, S("mossy_cobblestone"): 1},
                    "pedra")
    canto = mistura(o, {S("polished_andesite"): 2, S("stone_bricks"): 1}, "canto")
    arrimo = mistura(o, {S("cobblestone"): 4, S("mossy_cobblestone"): 3, S("andesite"): 1}, "arrimo")
    tabua = S("spruce_planks")
    tabua_clara = S("oak_planks")
    enx, reb = papel("enxaimel"), papel("reboco")

    # ================================================================ encaixe
    fundacao(o, BX0, BX1, BZ0, BZ1, 0, pedra)
    fundacao(o, HX0, HX1, HZ0, HZ1, 0, pedra)
    fundacao(o, PX0, PX1, PZ0, PZ1, 0, pedra)
    fundacao(o, AX0, AX1, AZ0, AZ1, 0, pedra)
    em_obra = lambda x, z: (BX0 <= x <= BX1 and BZ0 <= z <= BZ1) or (HX0 <= x <= HX1 and HZ0 <= z <= HZ1) \
        or (PX0 <= x <= PX1 and PZ0 <= z <= PZ1) or (AX0 <= x <= AX1 and AZ0 <= z <= AZ1)
    terreiro = [(x, z) for x in range(-2, 33) for z in range(8, 17) if not em_obra(x, z)]
    terreiro += [(x, z) for x in range(-2, 10) for z in range(13, 17)]
    terreiro = sorted(set(terreiro))
    patamar(o, terreiro, -1, topo=S("coarse_dirt"), arrimo=arrimo)
    def na_horta(x, z):
        if z < 17:
            return False
        r = 1.0 + (o.ruido("hb1", x, z, 7.0) - 0.5) * 0.6 + (o.ruido("hb2", x, z, 3.0) - 0.5) * 0.28
        e1 = ((x - 27) / 10.5) ** 2 + ((z - 26) / 8.5) ** 2
        e2 = ((x - 38) / 6.0) ** 2 + ((z - 25) / 5.5) ** 2
        return min(e1, e2) <= r * r
    horta = [(x, z) for x in range(14, 47) for z in range(17, 40) if na_horta(x, z)]

    # ================================================================ celeiro
    piso(o, BX0, BX1, BZ0, BZ1, 0, pedra)                         # a sapata: o piso interno cobre depois
    piso(o, BX0 + 1, BX1 - 1, BZ0 + 1, BZ1 - 1, 0, mistura(o, {S("coarse_dirt"): 4, S("gravel"): 2,
                                                              S("packed_mud"): 2}, "chao_celeiro"))

    def tabuado(x, y, z):
        return S("spruce_planks") if o.acaso("tabua", x, y, z) < 0.8 else S("oak_planks")
    parede_caixa(o, BX0, BX1, BZ0, BZ1, 1, 1, pedra, cantos=canto)
    parede_caixa(o, BX0, BX1, BZ0, BZ1, 2, 7, tabuado, cantos=tora("y"))
    for x in (BX0, BX1):                                          # pilares de tora a cada 4 nas paredes compridas
        for z in (4, 8):
            for y in range(2, 8):
                o.por(x, y, z, tora("y"))
    for z in (BZ0, BZ1):
        for x in (3, 6):
            for y in range(2, 8):
                o.por(x, y, z, tora("y"))
    viga(o, "x", BX0, BX1, 5, BZ0)                                # o cinturão do piso do palheiro
    viga(o, "x", BX0, BX1, 5, BZ1)
    viga(o, "z", BZ0 + 1, BZ1 - 1, 5, BX0)
    viga(o, "z", BZ0 + 1, BZ1 - 1, 5, BX1)
    piso(o, BX0 + 1, BX1 - 1, BZ0 + 1, BZ1 - 1, 5, tabua)
    o.esvaziar(BX0 + 1, 1, BZ0 + 1, BX1 - 1, 4, BZ1 - 1)
    o.esvaziar(BX0 + 1, 6, BZ0 + 1, BX1 - 1, 7, BZ1 - 1)

    # ================================================================ casa
    parede_caixa(o, HX0, HX1, HZ0, HZ1, 1, 1, pedra, cantos=canto)

    def painel(x, y, z):
        return enx if ((x - HX0) % 3 == 1 or (z - HZ0) % 3 == 1) else reb
    parede_caixa(o, HX0, HX1, HZ0, HZ1, 2, 3, painel, cantos=tora("y"))
    viga(o, "x", HX0, HX1, 4, HZ0)
    viga(o, "x", HX0, HX1, 4, HZ1)
    viga(o, "z", HZ0 + 1, HZ1 - 1, 4, HX0)
    viga(o, "z", HZ0 + 1, HZ1 - 1, 4, HX1)
    piso(o, HX0 + 1, HX1 - 1, HZ0 + 1, HZ1 - 1, 4, tabua)
    parede_caixa(o, HX0, HX1, HZ0, HZ1, 5, 6, lambda x, y, z: reb if (x + z) % 2 else enx, cantos=tora("y"))
    o.esvaziar(HX0 + 1, 1, HZ0 + 1, HX1 - 1, 3, HZ1 - 1)
    o.esvaziar(HX0 + 1, 5, HZ0 + 1, HX1 - 1, 6, HZ1 - 1)
    piso(o, HX0, HX1, HZ0, HZ1, 0, tabua)

    # ================================================================ passagem coberta (tora redonda)
    piso(o, PX0, PX1, PZ0, PZ1, 0, mistura(o, {S("cobblestone"): 3, S("gravel"): 3, S("coarse_dirt"): 2},
                                           "chao_passagem"))
    for x in (PX0 + 1, PX1 - 1):
        for z in (PZ0, PZ1):
            tr_pilar(o, x, z, 1, 3)
    tr_viga(o, "x", PX0, PX1, 4, PZ0)
    tr_viga(o, "x", PX0, PX1, 4, PZ1)
    tr_viga(o, "z", PZ0 + 1, PZ1 - 1, 4, PX0 + 1)                 # as travessas, de onde pendem as lanternas
    tr_viga(o, "z", PZ0 + 1, PZ1 - 1, 4, PX1 - 1)

    # ================================================================ alpendre da casa (tora redonda)
    piso(o, AX0, AX1, AZ0, AZ1, 0, tabua_clara)
    for x in (AX0, AX1):
        tr_pilar(o, x, AZ1, 1, 3)
    tr_viga(o, "x", AX0, AX1, 4, AZ1)
    tr_viga(o, "z", AZ0, AZ1 - 1, 4, AX0)
    tr_viga(o, "z", AZ0, AZ1 - 1, 4, AX1)

    # ================================================================ tendal de feno atrás do celeiro
    for x in (TX0, TX1):
        for z in (TZ0, TZ1):
            tr_pilar(o, x, z, o.g(x, z) + 1, 3)                   # desce até o chão, onde ele estiver
    tr_viga(o, "x", TX0, TX1, 4, TZ0)
    tr_viga(o, "x", TX0, TX1, 4, TZ1)
    tr_viga(o, "z", TZ0 + 1, TZ1 - 1, 4, TX0)
    tr_viga(o, "z", TZ0 + 1, TZ1 - 1, 4, TX1)

    # ================================================================ telhados
    troca = dg.telhas_remendadas(o, "mud_brick", "brick", 0.07)
    tel = Telhado()
    tel.volume("celeiro", BX0 - 1, BX1 + 1, BZ0 - 1, BZ1 + 1, 7, eixo="z", perfil=[2, 2, 1, 1, 1],
               telha="spruce", forro=tabua, pontas=True)
    tel.volume("casa", HX0 - 1, HX1 + 2, HZ0 - 2, HZ1 + 2, 6, eixo="x", perfil=[1, 2, 2, 3],
               telha="mud_brick", forro=tabua, pontas=True)
    tel.volume("passagem", PX0 + 1, PX1 - 1 + 1, PZ0 - 1, PZ1 + 1, 5, eixo="z", perfil=[1, 2],
               telha="oak", forro=tabua_clara)
    tel.volume("alpendre", AX0 - 1, AX1 + 1, AZ0, AZ1 + 1, 4, forma="uma_agua", sobe="north", perfil="baixo",
               telha="oak", forro=tabua_clara)
    tel.volume("tendal", TX0 - 1, TX1 + 1, TZ0 - 1, TZ1 + 1, 5, forma="piramide", perfil=[1, 2, 2],
               telha="mud_brick", forro=tabua)
    tel.assentar(o, contorno="cobblestone", onde=("empena", "cumeeira"), troca=troca)
    for z in (BZ0, BZ1):
        tel.empena(o, "z", z, BX0, BX1, 8, tabuado)
    for x in (HX0, HX1):
        tel.empena(o, "x", x, HZ0, HZ1, 7, reb)

    # ================================================================ aberturas
    porta(o, 4, 1, BZ1, "south", dobradica="left")                # o portão do celeiro (duas folhas)
    porta(o, 5, 1, BZ1, "south", dobradica="right")
    porta(o, BX1, 1, 4, "east")                                   # celeiro -> passagem
    porta(o, BX0, 1, 6, "west")                                   # celeiro -> curral
    porta(o, HX0, 1, 4, "west")                                   # passagem -> sala
    porta(o, 22, 1, HZ1, "south")                                 # entrada da casa, sob o alpendre
    for x in (3, 6):                                              # o celeiro respira por janelas de bandeira
        janela(o, x, 3, BZ0, "north", altura=1, persianas=False)
    janela(o, BX0, 3, 9, "west", altura=1, persianas=False)
    janela(o, BX1, 3, 10, "east", altura=1, persianas=False)
    for x in (4, 5):                                              # a porta de içar do palheiro, aberta sobre a empena
        o.por(x, 6, BZ1, S("spruce_trapdoor", facing="south", half="bottom", open=True, powered=False,
                           waterlogged=False))
        o.por(x, 7, BZ1, S("spruce_trapdoor", facing="south", half="bottom", open=True, powered=False,
                           waterlogged=False))
    janela(o, 24, 2, HZ1, "south", persianas=True, flores="potted_poppy")
    janela(o, 20, 2, HZ0, "north")
    janela(o, 23, 2, HZ0, "north")
    janela(o, 19, 6, HZ1, "south", altura=1, persianas=True)
    janela(o, 23, 6, HZ1, "south", altura=1, persianas=True)
    janela(o, 21, 6, HZ0, "north", altura=1, persianas=False)
    janela(o, HX1, 6, 2, "east", altura=1, persianas=False)
    # degraus de fora
    escada_de_terreno(o, 22, AZ1, "south", 0, material="cobblestone", largura=2, soleira=True)
    escada_de_terreno(o, 4, BZ1, "south", 0, material="cobblestone", largura=2, soleira=True)
    escada_de_terreno(o, BX0, 6, "west", 0, material="cobblestone", soleira=True)

    # ================================================================ chaminé da casa (empena leste)
    chamine(o, HX1 + 1, HX1 + 1, 3, 5, 0, 13, pedra, estreita=(HX1 + 1, HX1 + 1, 4, 4, 10))
    o.esvaziar(HX1, 1, 4, HX1, 2, 5)
    for z in (4, 5):
        o.por(HX1, 1, z, S("campfire", lit=True, facing="west", signal_fire=False, waterlogged=False))
        o.por(HX1, 3, z, S("stone_brick_stairs", facing="west", half="top", shape="straight", waterlogged=False))

    # ================================================================ celeiro por dentro
    with o.em("celeiro"):
        for z0 in (1, 9):                                         # duas baias a oeste, com cocho de feno
            o.por(1, 1, z0 + 1, S("hay_block", axis="z"))
            o.por(1, 2, z0 + 1, S("hay_block", axis="z"))
            o.por(2, 1, z0 + 2, S("water_cauldron", level=3))
        for z in (4, 8):                                          # divisórias das baias
            for x in (1, 2):
                o.por(x, 1, z, S("spruce_fence", waterlogged=False))
        for z in (2, 10):                                         # portinhola de cada baia, para o corredor
            portao(o, 3, z, "east", y=1)
        for z in (1, 3, 9, 11):
            o.por(3, 1, z, S("spruce_fence", waterlogged=False))
        # lado leste: bancada, ferramentas, grãos
        o.por(7, 1, 1, S("crafting_table"))
        o.por(8, 1, 1, papel("barril", face="floor", facing="south"))
        o.por(8, 1, 2, papel("barril", face="floor", facing="south"))
        o.por(8, 1, 3, papel("barril", face="floor", facing="south"))
        for x in (6, 7):
            o.por(x, 2, 1, papel("ferramentas", facing="south"))
        o.por(7, 1, 6, S("composter", level=3))
        for z in (8, 9, 10):
            o.por(8, 1, z, S("hay_block", axis="x"))
        o.por(8, 2, 9, S("hay_block", axis="x"))
        o.por(7, 1, 11, S("chest", facing="north", type="single", waterlogged=False))
        o.por(6, 1, 11, papel("barril", face="floor", facing="north"))
        o.por(7, 1, 10, papel("barril", face="lying", facing="east"))
        for x, z in ((5, 3), (5, 8), (7, 9)):
            o.por(x, 4, z, S("chain", axis="y", waterlogged=False))
            o.por(x, 3, z, S("lantern", hanging=True, waterlogged=False))
        # a escada de mão para o palheiro, na parede leste
        for y in range(1, 5):
            o.por(8, y, 5, S("ladder", facing="west", waterlogged=False))
    for y in (5,):
        o.por(8, y, 5, S("ladder", facing="west", waterlogged=False))
    with o.em("palheiro"):
        o.por(8, 6, 5, S("ladder", facing="west", waterlogged=False))
        for x in range(1, 9):                                     # o feno em montes, por ruído
            for z in range(1, 12):
                if x == 8 and z == 5:
                    continue
                n = o.ruido("feno", x, z, 3.0)
                if n > 0.55 and not (3 <= x <= 6 and z >= 9):
                    o.por(x, 6, z, S("hay_block", axis="x" if o.acaso("fa", x, z) < 0.5 else "z"))
                    if n > 0.72:
                        o.por(x, 7, z, S("hay_block", axis="y"))
        o.por(2, 6, 10, S("lantern", hanging=False, waterlogged=False))
        o.por(4, 6, 2, S("lantern", hanging=False, waterlogged=False))
        o.por(7, 6, 3, S("lantern", hanging=False, waterlogged=False))
    # o guincho do feno: braço que sai da empena, com corrente e gancho
    tr_viga(o, "z", BZ1, BZ1 + 3, 8, 4)
    o.por(4, 7, BZ1 + 3, S("chain", axis="y", waterlogged=False))
    o.por(4, 6, BZ1 + 3, S("chain", axis="y", waterlogged=False))
    o.por(4, 5, BZ1 + 3, S("hay_block", axis="z"))

    # ================================================================ casa por dentro
    with o.em("sala"):
        for x in range(21, 25):                                   # bancada da cozinha na parede norte
            o.por(x, 1, 1, papel("balcao", facing="south", part="single"))
        for x in (21, 23):
            o.por(x, 2, 1, papel("prateleira", facing="south", part="single"))
        o.por(24, 1, 2, S("smoker", facing="west", lit=False))
        o.por(17, 1, 1, S("water_cauldron", level=2))
        o.por(18, 1, 1, papel("barril", face="floor", facing="south"))
        o.por(19, 1, 1, papel("barril", face="floor", facing="south"))
        for x in (19, 20):                                        # a mesa comprida do almoço
            o.por(x, 1, 3, papel("mesa", facing="south", part="single"))
            o.por(x, 1, 2, papel("banco", facing="south", part="single"))
            o.por(x, 1, 4, papel("banco", facing="north", part="single"))
        for z in (3, 4):
            o.por(23, 1, z, S("brown_carpet"))
        o.por(23, 1, 5, S("spruce_stairs", facing="west", half="bottom", shape="straight", waterlogged=False))
        # queijos curando na prateleira da parede oeste
        o.por(17, 1, 2, papel("prateleira", facing="east", part="single"))
        o.por(17, 2, 2, papel("prateleira", facing="east", part="single"))
        o.por(17, 1, 3, papel("prateleira", facing="east", part="single"))
        escada_reta(o, 17, 1, 6, "east", andar=4)
        o.por(19, 3, 3, S("lantern", hanging=True, waterlogged=False))
        o.por(22, 3, 5, S("lantern", hanging=True, waterlogged=False))
        o.por(18, 1, 6, papel("barril", face="floor", facing="south"))        # sob o degrau baixo da escada
    with o.em("quarto"):
        o.por(24, 5, 1, S("red_bed", facing="south", part="head", occupied=False))
        o.por(24, 5, 2, S("red_bed", facing="south", part="foot", occupied=False))
        o.por(23, 5, 1, S("chest", facing="south", type="single", waterlogged=False))
        o.por(23, 6, 1, papel("lanterna_parede", face="wall", facing="south"))
        o.por(22, 5, 1, papel("barril", face="floor", facing="south"))
        o.por(22, 5, 3, papel("mesa", facing="south", part="single"))
        o.por(22, 5, 4, papel("banco", facing="north", part="single"))
        o.por(18, 5, 1, S("hay_block", axis="x"))
        o.por(19, 5, 1, S("hay_block", axis="x"))
        o.por(18, 6, 1, S("lantern", hanging=False, waterlogged=False))       # sobre o feno: luz para a escada

    # ================================================================ passagem por dentro: carroça e lanternas
    for x in range(PX0 + 1, PX1 - 1):                             # o fundo da carroça
        for z in (1, 2):
            o.por(x, 1, z, tabua)
    for x in (PX0 + 1, PX1 - 2):                                  # rodas
        o.por(x, 1, 3, S("dark_oak_trapdoor", facing="south", half="bottom", open=True, powered=False,
                         waterlogged=False))
        o.por(x, 1, 0, S("dark_oak_trapdoor", facing="north", half="bottom", open=True, powered=False,
                         waterlogged=False))
    o.por(PX0 + 1, 2, 1, S("hay_block", axis="x"))
    o.por(PX0 + 2, 2, 1, S("hay_block", axis="x"))
    o.por(PX0 + 2, 2, 2, S("hay_block", axis="x"))
    o.por(PX0 + 3, 2, 2, papel("barril", face="floor", facing="south"))
    o.por(PX0 + 1, 3, 1, S("hay_block", axis="z"))
    o.por(PX1 - 1, 1, 1, S("spruce_fence", waterlogged=False))   # o timão da carroça, caído
    o.por(PX0 + 1, 3, 3, S("lantern", hanging=True, waterlogged=False))
    o.por(PX1 - 1, 3, 5, S("lantern", hanging=True, waterlogged=False))
    o.por(PX0 + 1, 1, 6, papel("barril", face="floor", facing="south"))
    o.por(PX0 + 1, 1, 5, S("hay_block", axis="x"))

    # ================================================================ alpendre da casa por fora
    o.por(AX0, 1, AZ0, papel("banco", facing="south", part="single"))      # a porta (22) fica livre
    o.por(AX0 + 1, 1, AZ0, papel("banco", facing="south", part="single"))
    o.por(AX1 - 1, 1, AZ0, papel("barril", face="floor", facing="south"))
    o.por(AX1, 1, AZ0, S("water_cauldron", level=3))
    o.por(AX1, 1, AZ0 + 1, S("hay_block", axis="x"))
    o.por(AX0, 3, AZ1 + 0, S("lantern", hanging=True, waterlogged=False))
    o.por(AX1, 3, AZ1 + 0, S("spruce_hanging_sign", rotation=0, attached=False, waterlogged=False))
    # ================================================================ tendal por dentro: feno empilhado
    for x in range(TX0 + 1, TX1):
        for z in range(TZ0 + 1, TZ1):
            h = 1 + int(o.ruido("tendal", x, z, 2.0) * 3)
            base = o.g(x, z) + 1
            for y in range(base, base + h):
                o.por(x, y, z, S("hay_block", axis="y" if y == base else ("x" if (x + y) % 2 else "z")))

    # ================================================================ poço
    WX, WZ = 12, 13
    for dx in range(-1, 2):
        for dz in range(-1, 2):
            if (dx, dz) == (0, 0):
                o.por(WX, -1, WZ, S("water", level=0))
                continue
            o.por(WX + dx, 0, WZ + dz, pedra(WX + dx, 0, WZ + dz))
    for dx, dz in ((-1, -1), (1, -1)):
        tr_pilar(o, WX + dx, WZ + dz, 1, 3)
    tr_viga(o, "x", WX - 1, WX + 1, 4, WZ - 1)
    for dx in (-1, 1):
        o.por(WX + dx, 5, WZ - 1, S("spruce_slab", type="bottom", waterlogged=False))
    o.por(WX, 5, WZ - 1, S("spruce_slab", type="bottom", waterlogged=False))
    o.por(WX, 3, WZ - 1, S("chain", axis="y", waterlogged=False))
    o.por(WX, 2, WZ - 1, S("chain", axis="y", waterlogged=False))

    # ================================================================ horta: mancha irregular que acompanha o chão
    dentro = set(horta)
    viz = ((1, 0), (-1, 0), (0, 1), (0, -1))
    borda = {(x, z) for x, z in horta if any((x + dx, z + dz) not in dentro for dx, dz in viz)}

    def reta(c):                                                  # trecho de borda com vizinho dos dois lados
        x, z = c
        return ((x + 1, z) in borda and (x - 1, z) in borda) or ((x, z + 1) in borda and (x, z - 1) in borda)
    gn = min((c for c in borda if 22 <= c[0] <= 28 and reta(c)), key=lambda c: (c[1], c[0]))
    ge = max((c for c in borda if 21 <= c[1] <= 29 and reta(c)), key=lambda c: (c[0], -abs(c[1] - 25)))
    caminho = set()
    for z in range(gn[1], 38):                                    # desce da porteira norte, serpenteando
        cx = gn[0] + round(3 * math.sin((z - gn[1]) / 3.6))
        caminho |= {(cx, z), (cx + 1, z)}
    for x in range(gn[0] + 2, ge[0] + 1):                         # e um ramal para a porteira leste
        cz = 25 + round(2 * math.sin(x / 3.2))
        caminho |= {(x, cz), (x, cz + 1)}
    caminho = {c for c in caminho if c in dentro and c not in borda}
    ervas = [S("short_grass"), S("poppy"), S("dandelion"), S("cornflower"), S("short_grass"), S("azure_bluet")]
    grama = S("grass_block", snowy=False)

    def plano(c):                                                 # poça só onde o chão dos quatro lados não é mais baixo
        x, z = c
        return all(o.g(x + dx, z + dz) >= o.g(x, z) for dx, dz in viz)
    em_poca = set()
    for c in sorted(horta):
        if c in borda or c in caminho or not plano(c):
            continue
        if o.ruido("poca", c[0], c[1], 2.6) > 0.8 and not any((c[0] + dx, c[1] + dz) in em_poca for dx, dz in viz):
            em_poca.add(c)
    for x, z in horta:
        if (x, z) in borda:
            continue
        g = o.g(x, z)
        if (x, z) in caminho:
            o.por(x, g, z, S("dirt_path") if o.acaso("cam", x, z) > 0.18 else S("coarse_dirt"))
            continue
        if (x, z) in em_poca:
            o.por(x, g, z, S("water", level=0))
            continue
        perto_da_borda = any((x + dx, z + dz) in borda for dx, dz in viz)
        if perto_da_borda and o.acaso("dissolve", x, z) < 0.4:    # a lavoura se desfaz na beirada, não corta seco
            if o.acaso("erva2", x, z) < 0.5:
                o.por(x, g + 1, z, o.escolhe([(e, 1) for e in ervas], "erva", x, z))
            continue
        n = o.ruido("gleba", x, z, 4.6)
        d = o.acaso("dens", x, z)
        if n < 0.2 or n > 0.9:
            tipo, dens = "wheat", 0.9
        elif n < 0.36:
            tipo, dens = "carrots", 0.88
        elif n < 0.5:
            tipo, dens = "potatoes", 0.85
        elif n < 0.6:
            tipo, dens = "beetroots", 0.85
        elif n < 0.7:                                             # um pedaço sem plantio: pasto com flor
            if d < 0.55:
                o.por(x, g + 1, z, o.escolhe([(e, 1) for e in ervas], "erva", x, z))
            continue
        elif n < 0.8:                                             # melão e abóbora no chão, soltos
            o.por(x, g, z, S("farmland", moisture=7))
            if d < 0.32:
                o.por(x, g + 1, z, S("melon") if o.acaso("mp", x, z) < 0.5 else S("pumpkin"))
            continue
        else:
            o.por(x, g, z, S("farmland", moisture=7))              # terra arada, ainda vazia
            continue
        o.por(x, g, z, S("farmland", moisture=7))
        if d < dens:
            idade = 3 if tipo == "beetroots" else 7
            idade = max(2, idade - int(o.acaso("idade", x, z) * 4))
            o.por(x, g + 1, z, S(tipo, age=idade))
    # cerca irregular: estaca, muro baixo de pedra, trecho aberto, altura que muda
    portoes = (gn, ge)

    def perto(c, lista, r):
        return any(abs(c[0] - q[0]) <= r and abs(c[1] - q[1]) <= r for q in lista)
    for c in sorted(borda):
        x, z = c
        g = o.g(x, z)
        if c in portoes:
            ax = ((x + 1, z) in borda) and ((x - 1, z) in borda)
            portao(o, x, z, "south" if ax else "east")
            continue
        if perto(c, portoes, 1):
            cerca(o, x, z)                                        # os batentes da porteira: cerca firme
            continue
        n = o.ruido("cerca", x, z, 3.5)
        if n < 0.46:
            cerca(o, x, z)
        elif n < 0.68:
            o.por(x, g + 1, z, S("cobblestone_wall", up=True, north=False, south=False, east=False,
                                 west=False, waterlogged=False))
        elif n < 0.78:
            pass                                                  # um vão
        else:
            cerca(o, x, z)
            if o.acaso("alto", x, z) < 0.35:                      # estaca mais alta de vez em quando
                o.por(x, g + 2, z, S("spruce_fence", waterlogged=False))
    # dois espantalhos, feno empilhado, barril de chuva e cocho perto da porteira
    livres = [c for c in horta if c not in borda and c not in caminho and c not in em_poca]
    for alvo in ((24, 23), (35, 27)):
        sx, sz = min(livres, key=lambda c: (c[0] - alvo[0]) ** 2 + (c[1] - alvo[1]) ** 2)
        g = o.g(sx, sz)
        o.por(sx, g, sz, S("farmland", moisture=7))
        o.por(sx, g + 1, sz, S("spruce_fence", waterlogged=False))
        o.por(sx, g + 2, sz, S("spruce_fence", waterlogged=False))
        for dx in (-1, 1):
            if (sx + dx, sz) in dentro and (sx + dx, sz) not in borda:
                o.por(sx + dx, g + 2, sz, S("hay_block", axis="x"))
        o.por(sx, g + 3, sz, S("carved_pumpkin", facing="south"))
        o.por(sx, g + 4, sz, S("spruce_slab", type="bottom", waterlogged=False))
    hx, hz = min(livres, key=lambda c: (c[0] - 19) ** 2 + (c[1] - 28) ** 2)
    for dx, dz, alt in ((0, 0, 2), (1, 0, 1), (0, 1, 1), (-1, 0, 1)):
        q = (hx + dx, hz + dz)
        if q in dentro and q not in borda and q not in caminho and q not in em_poca:
            gq = o.g(*q)
            for y in range(alt):
                o.por(q[0], gq + 1 + y, q[1], S("hay_block", axis="y" if y == 0 else "x"))
    bx, bz = min(livres, key=lambda c: (c[0] - gn[0] - 3) ** 2 + (c[1] - gn[1] - 2) ** 2)
    o.por(bx, o.g(bx, bz) + 1, bz, papel("barril", face="floor", facing="south"))
    if (bx + 1, bz) in livres:
        o.por(bx + 1, o.g(bx + 1, bz) + 1, bz, S("water_cauldron", level=3))

    # ================================================================ curral
    for x in range(KX0, KX1 + 1):
        cerca(o, x, KZ0)
        cerca(o, x, KZ1)
    for z in range(KZ0, KZ1 + 1):
        cerca(o, KX0, z)
        if z != 6:
            cerca(o, KX1, z)
    portao(o, KX1, 6, "east")
    o.por(KX0 + 2, o.g(KX0 + 2, 4) + 1, 4, S("water_cauldron", level=3))
    o.por(KX0 + 1, o.g(KX0 + 1, 12) + 1, 12, S("hay_block", axis="z"))
    o.por(KX0 + 1, o.g(KX0 + 1, 13) + 1, 13, S("hay_block", axis="z"))
    o.por(KX0 + 2, o.g(KX0 + 2, 12) + 1, 12, S("hay_block", axis="x"))
    pasto = [(x, z) for x in range(KX0 + 1, KX1) for z in range(KZ0 + 1, KZ1)]
    dg.chao_gasto(o, pasto, [(0.22, S("coarse_dirt")), (0.3, S("dirt_path")), (1.01, S("grass_block", snowy=False))],
                  "pasto", escala=3.0, borda=lambda x, z: 0.9 if 5 <= z <= 7 else 0.35)

    # ================================================================ lenha sob o beiral norte
    for x in range(18, 24):
        o.por(x, 0, -1, S("oak_log", axis="x"))
    for x in range(19, 23):
        o.por(x, 1, -1, S("oak_log", axis="x"))
    for x in (20, 21):
        o.por(x, 2, -1, S("oak_log", axis="x"))
    o.por(24, 0, -1, S("stripped_oak_wood", axis="y"))
    o.por(24, 1, -1, S("stripped_oak_wood", axis="y"))

    # ================================================================ árvores
    arvore(o, 30, 3, altura=4, raio=2.7, chave="m1")
    arvore(o, 34, 8, altura=3, raio=2.4, chave="m2")
    arvore(o, 29, 11, altura=4, raio=2.6, chave="m3")
    arvore(o, -6, 10, altura=5, raio=3.0, chave="m4")           # sombra no curral

    # ================================================================ chão, caminhos, desgaste
    trilha = [(x, z) for x in range(21, 25) for z in range(11, 17)] + \
             [(x, z) for x in range(3, 7) for z in range(14, 17)] + \
             [(x, z) for x in range(10, 16) for z in range(8, 13) if (x, z) != (12, 13)] + \
             [(x, z) for x in range(23, 26) for z in range(14, 17)]
    dg.chao_gasto(o, [(x, z) for x, z in trilha if (x, z) in set(terreiro)],
                  [(0.3, S("coarse_dirt")), (1.01, S("dirt_path"))], "trilha",
                  borda=lambda x, z: 1.1 if x in (22, 23, 4, 5, 12, 13) else 0.55)
    dg.chao_gasto(o, terreiro, [(0.3, S("gravel")), (0.55, S("coarse_dirt")), (1.01, S("coarse_dirt"))],
                  "terreiro", escala=2.4, borda=lambda x, z: 0.35)
    dg.musgo_na_base(o, ate_y=1, chance=0.35)
    dg.rachaduras(o, 0.08)
    dg.fuligem(o, HX1 + 1, 4, 11, 14, raio=1.6, chance=0.6)
    dg.hera(o, "north", HX0, HX1, 0, 3, HZ0, densidade=0.3, sobe=3)
    pegadas = {(x, z) for x in range(BX0, BX1 + 1) for z in range(BZ0, BZ1 + 1)}
    pegadas |= {(x, z) for x in range(HX0, HX1 + 1) for z in range(HZ0, HZ1 + 1)}
    pegadas |= {(x, z) for x in range(PX0, PX1 + 1) for z in range(PZ0, PZ1 + 1)}
    pe = [(x, z) for x in range(-12, 36) for z in range(-12, 18) if (x, z) not in pegadas
          and any((x + dx, z + dz) in pegadas for dx, dz in ((1, 0), (-1, 0), (0, 1), (0, -1)))]
    dg.mato_no_pe(o, pe, chance=0.4)
    o.aceitar("caminho:18,1,-1", "topo da lenha empilhada sob o beiral norte: ninguém sobe, não é piso")
    o.aceitar("alvo:-8,-1,4", "cocho do curral: bicho bebe, o jogador não precisa chegar nele")
    o.aceitar("cabeca:palheiro:8,6,5", "topo da escada de mão: o jogador sai de lado para o piso, pé-direito do palheiro é 2")
    for x in (25, 26, 27):
        o.aceitar(f"degrau:{x},10,5", "ombro da chaminé acima do telhado, fora de qualquer caminho: não se anda ali")
    return o
