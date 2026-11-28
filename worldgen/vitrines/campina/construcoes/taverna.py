"""Taverna do Reino (E2, construção 2): a segunda casa não pode sair com a cara da primeira.

Ficha: a taverneira serve no salão comprido e aluga os quartos de cima; o filho faz a cerveja na ala da
cervejaria, que tem chaminé própria. A adega fica sob o salão e abre para os fundos, onde o terreno cai.
Assinatura: o caramanchão de lúpulo no pátio, com mesas debaixo, e a torre redonda da escada com chapéu de bruxa,
que se vê da estrada.

Silhueta (de cima): um L deitado abraçando o pátio, com um círculo na dobra. O salão corre ao longo da estrada
(o lado comprido para a rua, ao contrário da ferraria, que põe a empena), coberto por quatro águas de beiral
comprido e cantos levantados; a ala da cervejaria desce para a estrada com a empena de enxaimel; a torre redonda
fica no cotovelo, com cone escuro e alto; um alpendre de uma água abraça a frente do salão até o pátio.

Telhado: quatro águas em madeira escura com espigões e beirais de pedra rústica (a ferraria é tijolo em sino com
contorno de pedra lavrada em toda borda); cone de ardósia; alpendre de carvalho claro.

Encaixe: a frente (estrada, pátio) é plana; os fundos caem para o norte. A adega aproveita a queda: soco de pedra
à mostra atrás e porta da adega num patamar cortado no barranco.

Coordenadas locais: x leste, y para cima, z sul; y=0 é o piso do salão; a porta olha para o sul (rotação 0).
"""

from __future__ import annotations

import math

from mesa.obra import desgaste as dg
from mesa.obra.encaixe import escada_de_terreno, fundacao, patamar, terreno_de_teste
from mesa.obra.kit import Obra, S, mistura, papel
from mesa.obra.modulos import chamine, escada_reta, janela, misulas, parede_caixa, pilar, piso, porta, tora, viga
from mesa.obra.telhado import Telhado

# salão: x 0..16, z 0..8; térreo y1..4, quartos no piso y5 (paredes y6..7), beiral y8
HX0, HX1, HZ0, HZ1 = 0, 16, 0, 8
# adega sob o salão: piso y=-4
Y_ADEGA = -4
# ala da cervejaria: x 0..6, z 8..15 (divide a parede z=8 com o salão)
AX0, AX1, AZ0, AZ1 = 0, 6, 8, 15
# torre redonda no cotovelo
TX, TZ = 8, 10
# alpendre e pátio
PX0, PX1, PZ0, PZ1 = 11, 17, 9, 12


def terreno(o: Obra):
    """Plano na frente; cai para o norte (fundos) com ondulação."""
    def altura(x, z):
        h = -1.0
        if z < 6:
            h -= (6 - z) * 0.5
        h += (o.ruido("terreno", x, z, 7) - 0.5) * 1.2 + (x - 8) * 0.03
        return max(-9, min(-1 if z >= 6 else 0, math.floor(h)))
    terreno_de_teste(o, altura, -14, 32, -16, 34)


def anel(r_fora=2.6, r_dentro=1.5):
    fora, dentro = [], []
    for dx in range(-3, 4):
        for dz in range(-3, 4):
            d = dx * dx + dz * dz
            if d <= r_fora ** 2:
                (dentro if d <= r_dentro ** 2 else fora).append((TX + dx, TZ + dz))
    return fora, dentro


def construir() -> Obra:
    o = Obra("taverna")
    o.pisos = [1, 6]
    o.frente = "sul"
    terreno(o)
    # cômodos reservados (volume de ar, do piso ao teto). Telhado, forro, chaminé e desgaste não entram; o que é do
    # cômodo entra com `with o.em(nome)`. O andar de cima é corredor + três quartos, cada um fechado até o telhado.
    o.comodo("adega", 1, -3, 1, 15, -1, 7)
    o.comodo("salao", 1, 1, 1, 15, 4, 7)
    o.comodo("cervejaria", 1, 1, 9, 5, 4, 14)
    o.comodo("torre1", TX - 1, 1, TZ - 1, TX + 1, 4, TZ + 1)
    o.comodo("torre2", TX - 1, 6, TZ - 1, TX + 1, 9, TZ + 1)
    o.comodo("torre3", TX - 1, 11, TZ - 1, TX + 1, 14, TZ + 1)
    o.comodo("quarto_a", 1, 6, 1, 4, 7, 3)
    o.comodo("quarto_b", 6, 6, 1, 9, 7, 3)
    o.comodo("quarto_c", 11, 6, 1, 15, 7, 3)
    o.comodo("corredor", 1, 6, 5, 15, 7, 7)

    pedra = mistura(o, {S("cobblestone"): 4, S("stone_bricks"): 2, S("andesite"): 2, S("tuff"): 1}, "pedra")
    canto = mistura(o, {S("polished_andesite"): 2, S("stone_bricks"): 1}, "canto")
    arrimo = mistura(o, {S("cobblestone"): 4, S("mossy_cobblestone"): 3, S("andesite"): 1}, "arrimo")
    tabua = S("spruce_planks")
    tabua_clara = S("oak_planks")
    enx, reb = papel("enxaimel"), papel("reboco")
    anel_fora, anel_dentro = anel()
    e_torre = set(anel_fora) | set(anel_dentro)

    # ================================================================ encaixe: fundações, adega, terreiros
    fundacao(o, HX0, HX1, HZ0, HZ1, 0, pedra)
    fundacao(o, AX0, AX1, AZ0 + 1, AZ1, 0, pedra)
    for x, z in anel_fora + anel_dentro:
        fundacao(o, x, x, z, z, 0, pedra)
    fundacao(o, PX0, PX1, PZ0, PZ1, 0, pedra)
    # adega
    parede_caixa(o, HX0, HX1, HZ0, HZ1, Y_ADEGA, -1, pedra, cantos=canto)
    o.esvaziar(HX0 + 1, Y_ADEGA + 1, HZ0 + 1, HX1 - 1, -1, HZ1 - 1)
    piso(o, HX0 + 1, HX1 - 1, HZ0 + 1, HZ1 - 1, Y_ADEGA, S("packed_mud"))
    # patamar da porta da adega, cortado no barranco dos fundos
    fundos = [(x, z) for x in range(4, 13) for z in range(-4, 0)]
    patamar(o, fundos, Y_ADEGA, topo=S("coarse_dirt"), arrimo=arrimo)
    # pátio na frente
    patio = [(x, z) for x in range(9, 22) for z in range(13, 21)] + [(x, z) for x in range(18, 22)
                                                                     for z in range(9, 13)]
    patamar(o, patio, -1, topo=S("coarse_dirt"), arrimo=arrimo)

    # ================================================================ salão: térreo de pedra, quartos de enxaimel
    piso(o, HX0, HX1, HZ0, HZ1, 0, tabua)
    parede_caixa(o, HX0, HX1, HZ0, HZ1, 1, 4, pedra, cantos=canto)
    viga(o, "x", HX0, HX1, 5, HZ0)
    viga(o, "x", HX0, HX1, 5, HZ1)
    viga(o, "z", HZ0 + 1, HZ1 - 1, 5, HX0)
    viga(o, "z", HZ0 + 1, HZ1 - 1, 5, HX1)
    piso(o, HX0 + 1, HX1 - 1, HZ0 + 1, HZ1 - 1, 5, tabua)

    def parede_quartos(x, y, z):
        # enxaimel nos painéis entre os pilares, reboco no resto
        if x in (HX0, HX1) and z in (HZ0, HZ1):
            return tora("y")
        return enx if (x % 4 in (1, 2)) or (z % 4 in (1, 2) and x in (HX0, HX1)) else reb
    parede_caixa(o, HX0, HX1, HZ0, HZ1, 6, 7, parede_quartos)
    o.esvaziar(HX0 + 1, 1, HZ0 + 1, HX1 - 1, 4, HZ1 - 1)
    o.esvaziar(HX0 + 1, 6, HZ0 + 1, HX1 - 1, 7, HZ1 - 1)

    # ================================================================ ala da cervejaria
    piso(o, AX0, AX1, AZ0 + 1, AZ1, 0, S("stone_bricks"))
    parede_caixa(o, AX0, AX1, AZ0, AZ1, 1, 2, pedra, cantos=canto, lados={"west", "east", "south"})
    parede_caixa(o, AX0, AX1, AZ0, AZ1, 3, 4, lambda x, y, z: enx if z == AZ1 else reb,
                 cantos=tora("y"), lados={"west", "east", "south"})
    viga(o, "x", AX0, AX1, 3, AZ1)
    o.esvaziar(AX0 + 1, 1, AZ0 + 1, AX1 - 1, 4, AZ1 - 1)

    # ================================================================ alpendre
    piso(o, PX0, PX1, PZ0, PZ1, 0, tabua_clara)
    for x in (PX0, 14, PX1):
        o.por(x, 0, PZ1, S("stripped_spruce_log", axis="y"))
        pilar(o, x, PZ1, 1, 3)
    viga(o, "x", PX0, PX1, 4, PZ1)
    viga(o, "z", PZ0, PZ1 - 1, 4, PX1)

    # ================================================================ torre redonda (três andares)
    for x, z in anel_fora:
        o.por(x, 0, z, pedra(x, 0, z))                            # o pé do anel: a porta de fora tem chão embaixo
        for y in range(1, 15):
            if y <= 4:
                s = pedra(x, y, z)
            elif y in (5, 10):
                s = S("stripped_spruce_wood", axis="y")
            else:
                s = reb
            o.por(x, y, z, s)
    for x, z in anel_dentro:
        for y in range(1, 15):
            o.ar(x, y, z)
        o.por(x, 0, z, tabua)
        o.por(x, 5, z, tabua)
        o.por(x, 10, z, tabua)
    for y in range(1, 11):                                    # escada de mão no sul da torre, de parede cheia atrás
        nivel = "torre1" if y <= 4 else "torre2" if 6 <= y <= 9 else None
        o.por(TX, y, TZ + 1, S("ladder", facing="north", waterlogged=False), comodo=nivel)
    # mísulas sob o beiral do cone
    for (dx, dz), lado in (((0, 3), "south"), ((0, -3), "north"), ((3, 0), "east"), ((-3, 0), "west")):
        misulas(o, lado, [(TX + dx, TZ + dz)], 14)

    # ================================================================ telhados (por volumes)
    troca = dg.telhas_remendadas(o, "spruce", "dark_oak", 0.08)
    tel = Telhado()
    tel.volume("salao", HX0 - 2, 14, HZ0 - 2, HZ1 + 1, 7, forma="quatro_aguas",
               perfil=[1, 1, 2, 2, 3], telha="spruce", forro=tabua, pontas=True)
    # a ponta leste do salão vira uma cumeeira cruzada: empena para a estrada (sobre o alpendre) e para os fundos
    tel.volume("cruz", 9, HX1 + 2, HZ0 - 2, HZ1 + 2, 8, eixo="z", perfil=[1, 2, 2, 3], telha="spruce",
               forro=tabua, pontas=True)
    tel.volume("cervejaria", AX0 - 1, AX1 + 1, AZ0, AZ1 + 1, 4, eixo="z", perfil=[1, 2, 2, 3], telha="spruce",
               forro=tabua, pontas=True)
    tel.volume("alpendre", PX0, PX1 + 1, PZ0, PZ1 + 1, 4, forma="uma_agua", sobe="north", perfil="baixo",
               telha="oak")
    tel.excluir(e_torre)                                          # a torre atravessa os telhados, não os divide
    tel.assentar(o, contorno="cobblestone", onde=("beiral", "empena"), troca=troca)
    # o cone é um telhado à parte: junto dos outros, ele desceria em parede de ardósia até o telhado vizinho
    cone = Telhado()
    cone.volume("torre", TX - 3, TX + 3, TZ - 3, TZ + 3, 15, forma="cone", perfil=[2, 3, 4, 6],
                telha="deepslate_tile", forro=tabua)
    cone.assentar(o)
    for linha, a0, a1 in ((HZ0, HX0, HX1), (HZ1, HX0, HX1)):
        tel.empena(o, "z", linha, a0, a1, 8, reb)
    for linha in (HX0, HX1):
        tel.empena(o, "x", linha, HZ0, HZ1, 8, reb)
    tel.empena(o, "z", HZ0, 10, 15, 8, enx)                    # as empenas da cumeeira cruzada
    tel.empena(o, "z", HZ1, 10, 15, 8, enx)
    tel.empena(o, "z", AZ1, AX0, AX1, 5, enx)                   # a empena da cervejaria para a estrada
    top = cone.topo(TX, TZ)
    if top is not None:                                         # remate do cone: assenta em bloco cheio
        o.por(TX, top, TZ, S("deepslate_tiles"))
        o.por(TX, top + 1, TZ, S("spruce_fence", waterlogged=False))
        o.por(TX, top + 2, TZ, S("lightning_rod", facing="up", powered=False, waterlogged=False))

    # ================================================================ andar de cima: corredor e três quartos
    # corredor z 5..7 ao sul, quartos z 1..3 ao norte; as paredes sobem até o forro do telhado (sem tabique que para
    # no meio) e cada quarto tem a sua porta para o corredor.
    tel.empena(o, "z", 4, HX0 + 1, HX1 - 1, 6, tabua)
    for xp in (5, 10):
        tel.empena(o, "x", xp, HZ0 + 1, 3, 6, tabua)

    # ================================================================ aberturas
    porta(o, 13, 1, HZ1, "south")                               # entrada do salão, sob o alpendre
    porta(o, TX, 1, TZ - 2, "north")                            # salão -> torre
    porta(o, TX - 2, 1, TZ, "west")                             # torre -> cervejaria
    porta(o, TX + 2, 1, TZ, "east")                             # torre -> alpendre
    porta(o, TX, 6, TZ - 2, "north")                            # corredor -> torre (2º andar)
    for xq in (3, 8, 13):                                       # cada quarto abre para o corredor
        porta(o, xq, 6, 4, "south")
    porta(o, 3, 1, AZ1, "south", dobradica="left")              # cervejaria: porta de carga para a estrada
    porta(o, 4, 1, AZ1, "south", dobradica="right")
    porta(o, 8, Y_ADEGA + 1, HZ0, "north")                      # adega -> fundos
    janela(o, 11, 2, HZ1, "south", persianas=False)
    janela(o, 15, 2, HZ1, "south", persianas=False)
    for x in (2, 6, 12):
        janela(o, x, 2, HZ0, "north")
    janela(o, HX0, 2, 3, "west")
    janela(o, HX1, 2, 2, "east")
    janela(o, HX1, 2, 7, "east")
    for x in (3, 8, 13):                                        # um janelão em cada quarto
        janela(o, x, 6, HZ0, "north", altura=2, persianas=True)
    janela(o, 3, 6, HZ1, "south", altura=2, persianas=False)    # luz no corredor
    janela(o, 13, 9, HZ0, "north", persianas=False)
    janela(o, 13, 9, HZ1, "south", persianas=False, flores="potted_red_tulip")
    janela(o, 1, 2, AZ1, "south", flores="potted_dandelion")
    janela(o, 5, 2, AZ1, "south")
    janela(o, AX0, 2, 13, "west", persianas=False)
    janela(o, HX1, 6, 6, "east", altura=2, persianas=False)     # o fim do corredor
    for (x, z) in ((TX, TZ + 2), (TX + 2, TZ), (TX - 2, TZ)):
        o.por(x, 12, z, S("glass_pane"))                        # janelas altas da torre (3º andar)
        o.por(x, 13, z, S("glass_pane"))
    o.por(TX + 2, 7, TZ, S("glass_pane"))                       # 2º andar: uma seteira para o alpendre
    o.por(TX + 2, 8, TZ, S("glass_pane"))
    # escadas até o chão (as portas de fora ficam em soleira de laje: 0,5 + 0,5, nunca 1 bloco)
    escada_de_terreno(o, 3, AZ1, "south", 0, material="cobblestone", largura=2, soleira=True)
    for x in (15, 16):
        o.por(x, 0, PZ1 + 1, S("cobblestone_stairs", facing="north", half="bottom", shape="straight",
                               waterlogged=False))

    # ================================================================ chaminés
    chamine(o, HX1 + 1, HX1 + 1, 3, 5, 0, 11, pedra, estreita=(HX1 + 1, HX1 + 1, 4, 4, 9))
    o.esvaziar(HX1, 1, 4, HX1, 2, 5)                            # a boca da lareira no salão
    for z in (4, 5):
        o.por(HX1, 1, z, S("campfire", lit=True, facing="west", signal_fire=False, waterlogged=False))
        o.por(HX1, 3, z, S("stone_brick_stairs", facing="west", half="top", shape="straight", waterlogged=False))
    with o.em("cervejaria"):                                    # a chaminé da caldeira nasce da fornalha
        chamine(o, 3, 3, 12, 12, 3, 10, pedra)                  # e sai pela cumeeira da ala

    # ================================================================ torre por dentro
    with o.em("torre1"):
        o.por(TX - 1, 1, TZ + 1, S("lantern", hanging=False, waterlogged=False))
    with o.em("torre2"):
        o.por(TX + 1, 6, TZ + 1, S("lantern", hanging=False, waterlogged=False))
    with o.em("torre3"):
        o.por(TX - 1, 11, TZ + 1, S("lantern", hanging=False, waterlogged=False))

    # ================================================================ salão por dentro
    with o.em("salao"):
        for x in range(5, 11):                                  # o balcão
            o.por(x, 1, 3, papel("balcao", facing="south", part="single"))
            o.por(x, 2, 1, papel("prateleira_garrafas", facing="south", part="single"))
        for x in (5, 6):
            o.por(x, 1, 1, papel("barril_cerveja", facing="south"))
        for x in (9, 10):
            o.por(x, 1, 1, papel("barril", face="lying", facing="east"))
        o.por(7, 1, 1, S("chest", facing="south", type="single", waterlogged=False))
        for x in (5, 7, 9):
            o.por(x, 1, 4, papel("banqueta", facing="north"))
        o.por(8, 1, 1, papel("barril", face="floor", facing="south"))           # sob a prateleira (sem teto baixo)
        o.por(2, 1, 7, papel("barril", face="floor", facing="south"))           # sob o degrau baixo da escada
        for x0, z in ((2, 4), (11, 6)):                         # as duas mesas compridas
            for x in (x0, x0 + 1):
                o.por(x, 1, z, papel("mesa", facing="south", part="single"))
                o.por(x, 1, z - 1, papel("banco", facing="south", part="single"))
                o.por(x, 1, z + 1, papel("banco", facing="north", part="single"))
        escada_reta(o, 1, 1, 7, "east", andar=5)                # para o andar de cima, pelo canto sudoeste
        escada_reta(o, 15, Y_ADEGA + 1, 7, "north", andar=0, comodo="adega")   # para a adega, pelo canto leste
        for z in (5, 6, 7):                                     # guarda do vão da escada da adega
            o.por(14, 1, z, papel("parapeito", facing="east", part="single"))
        for x, z in ((7, 5), (12, 4), (3, 4)):
            o.por(x, 4, z, S("chain", axis="y", waterlogged=False))
            o.por(x, 3, z, S("lantern", hanging=True, waterlogged=False))
        o.por(14, 1, 1, S("crafting_table"))
        o.por(13, 1, 1, papel("barril", face="floor", facing="south"))
    o.posto("balcao", 8, 1, 2, "south")                         # o taverneiro, atrás do balcão, de frente ao salão

    # ================================================================ adega
    with o.em("adega"):
        for z in range(1, 8):                                   # barris deitados ao longo da parede oeste
            o.por(1, Y_ADEGA + 1, z, papel("barril", face="lying", facing="east"))
            if z % 2:
                o.por(1, Y_ADEGA + 2, z, papel("barril", face="lying", facing="east"))
        o.por(15, Y_ADEGA + 1, 6, papel("barril", face="floor", facing="south"))   # sob o degrau baixo da escada
        for x in range(4, 13, 2):                               # e em pé encostados na parede sul
            o.por(x, Y_ADEGA + 1, 7, papel("barril", face="floor", facing="south"))
        for x, z in ((10, 4), (5, 3), (13, 2)):
            o.por(x, -1, z, S("lantern", hanging=True, waterlogged=False))

    # ================================================================ quartos e corredor
    with o.em("quarto_a"):
        o.por(1, 6, 1, S("red_bed", facing="south", part="head", occupied=False))
        o.por(1, 6, 2, S("red_bed", facing="south", part="foot", occupied=False))
        o.por(4, 6, 1, S("chest", facing="south", type="single", waterlogged=False))
        o.por(4, 7, 1, papel("lanterna_parede", face="wall", facing="west"))           # sobre o baú
        o.por(4, 6, 3, papel("mesa", facing="south", part="single"))
    with o.em("quarto_b"):
        o.por(6, 6, 1, S("green_bed", facing="south", part="head", occupied=False))
        o.por(6, 6, 2, S("green_bed", facing="south", part="foot", occupied=False))
        o.por(9, 6, 1, S("chest", facing="south", type="single", waterlogged=False))
        o.por(9, 7, 1, papel("lanterna_parede", face="wall", facing="west"))           # sobre o baú
        o.por(9, 6, 3, papel("mesa", facing="south", part="single"))
    with o.em("quarto_c"):
        o.por(11, 6, 1, S("blue_bed", facing="south", part="head", occupied=False))
        o.por(11, 6, 2, S("blue_bed", facing="south", part="foot", occupied=False))
        o.por(15, 6, 1, S("chest", facing="south", type="single", waterlogged=False))
        o.por(15, 7, 1, papel("lanterna_parede", face="wall", facing="west"))           # sobre o baú
        o.por(14, 6, 1, papel("barril", face="floor", facing="south"))
        o.por(15, 6, 3, papel("mesa", facing="south", part="single"))
    with o.em("corredor"):
        for x in range(2, 6):                                   # a guarda do vão da escada de cima
            o.por(x, 6, 6, papel("parapeito", facing="south", part="single"))
        for x in range(7, 16):
            o.por(x, 6, 6, S("brown_carpet"))
        for x in (7, 12):                                       # luz do corredor: barril sob a lanterna de parede,
            o.por(x, 6, 5, papel("barril", face="floor", facing="south"))   # longe do patamar da escada (6,6,7)
            o.por(x, 7, 5, papel("lanterna_parede", face="wall", facing="south"))

    # ================================================================ cervejaria por dentro
    with o.em("cervejaria"):
        o.encher(2, 1, 12, 4, 1, 12, S("bricks"))               # a fornalha da caldeira, sob a chaminé
        o.por(3, 1, 13, S("campfire", lit=True, facing="south", signal_fire=False, waterlogged=False))
        for x in (2, 4):                                        # o fogão sobe até o teto: nada para pisar em cima
            o.por(x, 3, 12, S("bricks"))
        o.por(3, 2, 12, S("water_cauldron", level=3))
        for x in (2, 4):
            o.por(x, 2, 12, S("brick_stairs", facing="north", half="bottom", shape="straight", waterlogged=False))
        o.por(1, 1, 12, S("water_cauldron", level=2))
        for x in (1, 2):                                        # o feno fica longe da porta da torre
            o.por(x, 1, 9, S("hay_block", axis="x"))
        o.por(1, 2, 9, S("hay_block", axis="z"))
        for z in (12, 13, 14):
            o.por(5, 1, z, papel("barril", face="lying", facing="east"))
        o.por(5, 2, 13, papel("barril", face="lying", facing="east"))
        o.por(3, 1, 9, S("composter", level=4))
        o.por(1, 1, 14, papel("barril", face="floor", facing="south"))
        o.por(5, 4, 11, S("lantern", hanging=True, waterlogged=False))

    # ================================================================ alpendre por dentro e por fora
    for x in range(PX0 + 1, PX1):
        if x in (15, 16):
            continue
        o.por(x, 1, PZ1, papel("parapeito", facing="south", part="single"))
    for x in (15, 16):
        o.por(x, 1, 10, papel("mesa", facing="south", part="single"))
        o.por(x, 1, 9, papel("banco", facing="south", part="single"))
    o.por(PX1, 1, 9, papel("barril", face="floor", facing="south"))
    o.por(12, 2, 9, papel("quadro", facing="south"))
    o.por(PX0, 3, PZ1 + 1, papel("lanterna_parede", face="wall", facing="south"))
    viga(o, "z", PZ1 + 1, PZ1 + 2, 4, PX0)                       # braço da tabuleta, para a estrada
    o.por(PX0, 3, PZ1 + 2, S("spruce_hanging_sign", rotation=0, attached=False, waterlogged=False))

    # ================================================================ o caramanchão de lúpulo (assinatura)
    # estrutura de tora vanilla (anel, viga do meio) com ripas de cerca; a folha é esparsa e o cipó só pende da folha.
    CX0, CX1, CZ0, CZ1 = 13, 19, 14, 18
    for x, z in ((CX0, CZ0), (CX1, CZ0), (CX0, CZ1), (CX1, CZ1), (16, CZ1)):
        pilar(o, x, z, 0, 3)
    viga(o, "x", CX0, CX1, 4, CZ0)
    viga(o, "x", CX0, CX1, 4, CZ1)
    viga(o, "z", CZ0, CZ1, 4, CX0)
    viga(o, "z", CZ0, CZ1, 4, CX1)
    viga(o, "x", CX0, CX1, 4, 16)                                # a viga do meio, de onde pende a lanterna
    for x in (15, 17):
        for z in (15, 17):
            o.por(x, 4, z, S("spruce_fence", waterlogged=False))
    folha = S("oak_leaves", persistent=True, distance=1, waterlogged=False)
    na_folha = set()
    for x in range(CX0, CX1 + 1):                                # a folha sobe pela estrutura (ripa e viga)
        for z in range(CZ0, CZ1 + 1):
            if o.cheio(x, 4, z) and o.ruido("lupulo", x, z, 2.2) < 0.62:
                na_folha.add((x, z))
    for x in range(CX0 - 1, CX1 + 2):                            # e solta uma moita de lado, presa na folha
        for z in range(CZ0 - 1, CZ1 + 2):
            if (x, z) not in na_folha and any((x + dx, z + dz) in na_folha for dx, dz in ((1, 0), (-1, 0), (0, 1),
                                                                                     (0, -1)))                     and o.acaso("moita", x, z) < 0.45 and not o.cheio(x, 4, z):
                na_folha.add((x, z))
                o.por(x, 4, z, S("vine", up=True, north=False, south=False, east=False, west=False))                     if o.acaso("cipo", x, z) < 0.6 else None
    for x, z in na_folha:
        o.por(x, 5, z, folha)
    for x in (15, 16, 17):
        o.por(x, 0, 16, papel("mesa", facing="south", part="single"))
        if x != 16:                                                # o vão no banco do meio é por onde se chega à mesa
            o.por(x, 0, 15, papel("banco", facing="south", part="single"))
        o.por(x, 0, 17, papel("banco", facing="north", part="single"))
    o.por(16, 3, 16, S("chain", axis="y", waterlogged=False))
    o.por(16, 2, 16, S("lantern", hanging=True, waterlogged=False))
    for x, z in ((20, 14), (20, 15), (12, 18)):
        o.por(x, 0, z, papel("barril", face="floor", facing="west"))

    # ================================================================ chão, caminhos, desgaste
    dg.chao_gasto(o, patio, [(0.3, S("gravel")), (0.5, S("coarse_dirt")), (0.65, S("dirt_path")),
                             (1.01, S("coarse_dirt"))], "patio", escala=2.2)
    trilha = [(x, z) for x in range(13, 18) for z in range(21, 30)] + \
             [(x, z) for x in range(2, 6) for z in range(AZ1 + 2, 30)]
    dg.chao_gasto(o, trilha, [(0.3, S("coarse_dirt")), (1.01, S("dirt_path"))], "trilha",
                  borda=lambda x, z: 1.1 if x in (3, 4, 15) else 0.5)
    dg.chao_gasto(o, fundos, [(0.4, S("gravel")), (1.01, S("coarse_dirt"))], "fundos", y=Y_ADEGA)
    for x, z in ((5, -3), (6, -3), (11, -2)):
        o.por(x, Y_ADEGA + 1, z, papel("barril", face="floor", facing="north"))
    o.por(10, Y_ADEGA + 1, -3, papel("barril", face="lying", facing="east"))
    dg.musgo_na_base(o, ate_y=1, chance=0.4)
    dg.rachaduras(o, 0.1)
    dg.fuligem(o, HX1 + 1, 4, 11, 14, raio=1.6, chance=0.6)
    dg.hera(o, "north", HX0, HX1, -3, 5, HZ0, densidade=0.35, sobe=4)
    dg.hera(o, "west", AZ0, AZ1, 0, 4, AX0, densidade=0.3, sobe=3)
    pegadas = {(x, z) for x in range(HX0, HX1 + 1) for z in range(HZ0, HZ1 + 1)}
    pegadas |= {(x, z) for x in range(AX0, AX1 + 1) for z in range(AZ0, AZ1 + 1)}
    pegadas |= e_torre
    pe = [(x, z) for x in range(-4, 22) for z in range(-4, 20) if (x, z) not in pegadas
          and any((x + dx, z + dz) in pegadas for dx, dz in ((1, 0), (-1, 0), (0, 1), (0, -1)))]
    dg.mato_no_pe(o, pe, chance=0.5)
    return o
