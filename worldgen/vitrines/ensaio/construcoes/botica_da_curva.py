"""A Botica da Curva: uma casa comprida que dobra junto com a rua e abraça o canteiro de ervas.

Ficha: quando alargaram a estrada, ninguém quis derrubar a botica; a casa foi crescendo para o lado que sobrava. A ponta da frente, com a
empena em proa, é a mais velha; o telhado cedeu no meio e ninguém acertou; a ponta redonda é a estufa, e de noite são as plantas que a
iluminam. A escada não cabia dentro: está na torre, com o chapéu que o vento entortou.

Silhueta: uma lombada que afunda no meio e sobe nas duas pontas, espetada por uma agulha torta.
Planta: um arco de três larguras de porta a porta; só a frente é reta.

Coordenadas locais: a frente velha olha para o sul, em z=8, centrada em x=-8; a porta da loja fica no alpendre, em (2, 1). y=0 é o piso.
"""

from __future__ import annotations

import math

from mesa.obra import desgaste as dg
from mesa.obra.arremate import arrematar
from mesa.obra.encaixe import terreno_de_teste
from mesa.obra.forma import Cobertura, Espinha, Fatias, Planta, beirada, costela, firmar, proa, quilha
from mesa.obra.kit import F, Obra, S, mistura, papel
from mesa.obra.modulos import porta
from mesa.obra.telhado import Telhado, cheio

ALTO = 5                                            # o pé do andar de cima
PORTA = (2, 1)
TORRE = (-3, 3)
FRENTE = range(-11, -4)                             # os x da empena

# Duas paletas, para o usuário escolher. A pedra, a telha e a linha são escolhidas pela cor medida (mesa/obra/paleta.py), não pelo nome.
PALETAS = {
    # tudo puxado para o verde: a pedra (tufo) e a telha são do mesmo matiz, e a madeira escura desenha
    "verde": dict(telha="dark_prismarine", risco="dark_oak", borda="dark_oak", pedra="tuff", base="tuff_bricks", fino="polished_tuff", tora="dark_oak_log"),
    # a mesma casa com a tabuinha da forja no lugar do bloco do jogo. Com o beiral de carvalho escuro ela sumia (9 de distância): quem risca é a pedra da parede
    "tabuinha": dict(telha="oldstories:wet_shingle", risco="tuff_brick", borda="tuff_brick", pedra="tuff", base="tuff_bricks", fino="polished_tuff", tora="dark_oak_log"),
    # a telha escura de Detlas: madeira quente no campo, a linha clara de pedra
    "escura": dict(telha="dark_oak", risco="stone_brick", borda="stone_brick", pedra="stone", base="stone_bricks", fino="stone_brick", tora="stripped_dark_oak_log"),
}
PALETA = "tabuinha"

VISTAS = {
    "telha": dict(olho=[10, 5.2, 13], alvo=[0, 7.5, 0], fov=66),
    "rua": dict(olho=[7, 1.7, 27], alvo=[-1.5, 6.4, 1], fov=64),
    "estrada": dict(olho=[-23, 1.9, 19], alvo=[-3, 6.2, 1], fov=62),
    "fundos": dict(olho=[10, 2.6, -24], alvo=[-1, 6, -1], fov=62),
    "alto": dict(olho=[20, 24, 25], alvo=[-1, 5, 0], fov=50),
    "dentro": dict(olho=[4.6, 2.7, 0.4], alvo=[-3, 2.2, -3.4], fov=86),
    "estufa": dict(olho=[4.2, 2.7, -1.2], alvo=[9.5, 2.9, 2.5], fov=86),
    "quarto": dict(olho=[-7.4, 6.7, 1.2], alvo=[-8.2, 6.3, 8], fov=86),
    "noite": dict(olho=[11, 1.7, 22], alvo=[0, 5.6, 1], fov=68, noite=True),
}

janela_ = lambda a, b, t: min(1.0, max(0.0, (t - a) / (b - a)))          # 0 antes de a, 1 depois de b
macio = lambda k: k * k * (3 - 2 * k)


def _alpendre(t):
    """Onde o telhado do lado de dentro desce por cima do alpendre."""
    return macio(janela_(0.52, 0.60, t)) * (1 - macio(janela_(0.82, 0.90, t)))


def _base(t, lado):
    geral = 7.1 - 1.7 * macio(janela_(0.70, 1.0, t))
    return geral - (3.5 * _alpendre(t) if lado > 0 else 0)


def _crista(t, lado):
    """Afunda no meio, levanta nas pontas."""
    return 11.1 + 2.6 * max(0.0, (0.48 - t) / 0.48) ** 1.5 + 1.5 * max(0.0, (t - 0.62) / 0.38) ** 1.6


def construir() -> Obra:
    o = Obra("botica_da_curva")
    o.frente = "sul"
    o.pisos = [1, ALTO]
    terreno_de_teste(o, lambda x, z: -1 + (round(1.4 * o.ruido("morro", x, z, 8)) if z < -14 or x > 20 else 0), -26, 24, -26, 30)
    caminho = lambda x, z: z > 4 and abs(x - 2 - 2.6 * math.sin((z - 4) * 0.17)) < 1.4 + 0.9 * o.ruido("trilha", x, z, 3)
    estrada = lambda x, z: abs(z - 19 - 0.022 * (x - 2) ** 2) < 2.3 + o.ruido("estrada", x, z, 4)
    for (x, z), g in list(o.chao.items()):
        if caminho(x, z) or estrada(x, z):
            o.por(x, g, z, S("dirt_path") if o.ruido("pisado", x, z, 2.2) < 0.66 else S("gravel"))

    cor = PALETAS[PALETA]
    pedra = mistura(o, {S(cor["base"]): 5, S(cor["pedra"]): 2}, "pedra")                             # duas texturas da mesma cor
    escura = lambda eixo: S(cor["tora"], axis=eixo)
    enx, reb = papel("enxaimel"), papel("reboco")

    linha = Espinha([(-8, 8), (-8, 6.5), (-8, 4), (-5.5, 0), (0, -2), (5, -1), (8, 2)], 3.4, pontas=("reta", "redonda"))
    casa = Planta(linha.colunas(0))
    tx, tz = TORRE
    torre = {(x, z) for x in range(tx - 2, tx + 3) for z in range(tz - 2, tz + 3) if math.hypot(x - tx, z - tz) <= 2.5}
    poco = {(x, z) for x, z in torre if max(abs(x - tx), abs(z - tz)) <= 1}                         # o miolo, onde a escada sobe
    estufa = {c for c in casa.colunas if linha.local(*c).t > 0.86}
    o.comodo("botica", 0, 1, -3, 4, 3, 0)
    o.comodo("preparo", -9, 1, 1, -7, 3, 6)
    o.comodo("quarto", -9, ALTO, 2, -7, ALTO + 2, 7)
    o.comodo("doente", -4, ALTO, -2, 4, ALTO + 1, -1)

    # ================================================================ chão
    for x, z in sorted(casa.colunas | torre):
        for y in range(o.g(x, z), 1):
            o.por(x, y, z, pedra(x, y, z))
    casa.piso(o, 0, lambda x, y, z: S("moss_block") if (x, z) in estufa and o.ruido("limo", x, z, 2) > 0.5 else S(cor["base"]) if (x, z) in estufa
              else S("spruce_planks") if o.ruido("taboa", z, x * 5, 2.2) < 0.6 else S("dark_oak_planks"), so_dentro=True)

    # ================================================================ o telhado
    def assentada(x, z, p, u):
        """A telha velha varia no relevo, não na cor: fiadas que se sobrepõem, e uma ou outra que cedeu ou foi trocada mais alta."""
        k = (p.meia + 1.0 - p.d) / 2.0
        return 0.42 * (1 - k % 1) * (u < 0.8) + (0.5 if o.ruido("solta", x * 1.3, z, 1.5) > 0.80 else 0.0)
    cob = Cobertura("lombada", linha, _base, _crista, perfil="sino", aba=lambda t, lado: 1.0 + (2.1 * _alpendre(t) if lado > 0 else 0),
                    aba_fim=lambda u: 2.0 + 2.0 * u ** 1.5, telha=cor["telha"], forro=S("dark_oak_planks"), soma=assentada)
    costelas = [costela(a * linha.comprimento, cor["risco"], 1.0, 1) for a in (0.30, 0.52, 0.70, 0.86)]       # onde a casa foi emendada
    cob.faixas = [*costelas, quilha(cor["risco"], 0.55, 1), beirada(cob, cor["borda"], 0, 0.8), proa(cob, cor["borda"], 1)]
    tel = Telhado()
    tel.juntar(cob)
    tel.excluir(torre)
    tel.assentar(o)
    firmar(o, tel)

    # ================================================================ as paredes: pedra embaixo, reboco entre esteios em cima
    frente = {(x, 8) for x in FRENTE}
    esteios = {casa.mais_perto(*linha.em(t, l, 3.4)) for t in (0.0, 0.14, 0.30, 0.44, 0.58, 0.72, 0.84) for l in (-1, 1)}

    def parede(x, y, z):
        if (x, z) in estufa:
            return pedra(x, y, z) if y == 1 else escura("y") if (x + 2 * z) % 4 == 0 else papel("vidro")
        if y <= 3:
            return pedra(x, y, z)
        if y == 4 or (x, z) in esteios:
            return escura("x" if y == 4 and (x + 1, z) in casa.parede else "z" if y == 4 else "y")
        return enx
    casa.ate_o_telhado(o, tel, 1, parede, colunas=casa.parede - frente - torre)

    # ================================================================ a empena: o andar avança um bloco sobre a rua
    for x in FRENTE:
        canto = x in (FRENTE[0], FRENTE[-1])
        for y in range(1, 4):
            o.por(x, y, 8, pedra(x, y, 8))
        for z in (8, 9):
            o.por(x, 4, z, escura("z" if z == 9 and x % 3 == 1 else "x"))
        if canto:
            for y in range(ALTO, tel.fundo[x, 8]):
                o.por(x, y, 8, reb)
        for y in range(ALTO, tel.fundo[x, 9]):
            viga = y == 8 or y == 11
            o.por(x, y, 9, escura("x") if viga else escura("y") if canto or (x == -8 and y > 8) else enx if x in (-10, -6) or y > 8 else reb)
        if x in (-11, -8, -5):
            o.por(x, 3, 9, S("dark_oak_stairs", facing="north", half="top", shape="straight", waterlogged=False))
    for x in (-9, -8, -7):                                                         # o vitral do quarto, a vitrine de baixo
        for y in (6, 7):
            o.por(x, y, 9, papel("vitral"))
        o.por(x, 5, 10, S("dark_oak_trapdoor", facing="south", half="top", open=False, powered=False, waterlogged=False))
        o.por(x, 6, 10, S({-9: "potted_allium", -8: "potted_fern", -7: "potted_blue_orchid"}[x]))
        o.por(x, 2, 8, S("glass_pane"))
        o.por(x, 3, 8, S("glass_pane"))
    bico = max(z for (x, z) in tel.peca if x == -8)
    o.por(-8, tel.fundo[-8, bico] - 1, bico, S("chain", axis="y", waterlogged=False))
    o.por(-8, tel.fundo[-8, bico] - 2, bico, S("lantern", hanging=True, waterlogged=False))

    # ================================================================ a torre da escada, e o chapéu que o vento entortou
    for x, z in sorted(torre - poco):
        quina = abs(x - tx) + abs(z - tz) == 3
        for y in range(1, 13):
            o.por(x, y, z, escura("y") if y > 9 and quina else pedra(x, y, z) if y <= 8 else escura("x" if abs(z - tz) == 2 else "z") if y in (9, 12) else reb)
    for x, z in poco:
        o.por(x, 0, z, S(cor["base"]))
        for y in range(1, 12):
            o.ar(x, y, z)
        o.por(x, 12, z, S("dark_oak_planks"))
    o.encher(tx, 1, tz, tx, 4, tz, escura("y"))
    volta = [(-1, 0), (-1, -1), (0, -1), (1, -1), (1, 0), (1, 1), (0, 1), (-1, 1)]
    for k, (dx, dz) in enumerate(volta):                                            # meio bloco por passo, uma volta certa
        h = 3 + k                                                                   # meias alturas: 1.5, 2.0 ... 5.0
        o.por(tx + dx, (h - 1) // 2, tz + dz, S("spruce_slab", type="bottom" if h % 2 else "top", waterlogged=False))
    for z, y, alto in ((tz, 1, 3), (tz + 1, ALTO, 2)):                               # as passagens para a casa; a de baixo é alta porque já sobe
        for k in range(alto):
            o.ar(tx - 2, y + k, z)
    for (x, z), y in (((tx, tz + 2), 3), ((tx + 2, tz), 4), ((tx, tz + 2), 7), ((tx + 2, tz), 10), ((tx, tz + 2), 10), ((tx - 2, tz), 10)):
        o.por(x, y, z, papel("vitral") if y == 10 else S("glass_pane"))
    o.por(tx, 11, tz, S("lantern", hanging=True, waterlogged=False))
    agulha = Fatias(lambda y: (tx + 2.4 * max(0.0, (y - 14) / 9) ** 2, tz + 0.5 * max(0.0, (y - 14) / 9)),
                    lambda y: 0.6 + 3.2 * max(0.0, 1 - (y - 12.5) / 9.5) ** 1.55, 13.0, 22.5)
    cels = agulha.erguer(o, lambda x, y, z: cor["risco"] if y in (13, 17) else cor["telha"])
    topo = max(y for _, y, _ in cels)
    px, py, pz = max(c for c in cels if c[1] == topo)
    o.por(px, py, pz, S(cheio(cor["telha"])))
    o.por(px, py + 1, pz, S("lightning_rod", facing="up", powered=False, waterlogged=False))

    # ================================================================ o alpendre e a porta da loja
    x, z = PORTA
    porta(o, x, 1, z, "south", madeira="dark_oak", dobradica="left")
    for k in (-1, 1):
        o.por(x + k, 1, z, escura("y"))
        o.por(x + k, 2, z, escura("y"))
    for k in (-1, 0, 1):
        o.por(x + k, 3, z, escura("x"))
    alpendre = {c for c in tel.T if c not in casa.colunas | torre and linha.local(*c).lado > 0 and 0.55 < linha.local(*c).t < 0.86 and linha.local(*c).beira < 2.6}
    for x0, z0 in sorted(alpendre):
        for y in range(o.g(x0, z0) + 1, 1):
            o.por(x0, y, z0, pedra(x0, y, z0))
    borda = sorted(c for c in alpendre if any((c[0] + i, c[1] + j) not in alpendre | casa.colunas | torre for i, j in ((1, 0), (-1, 0), (0, 1))))
    for x0, z0 in borda:
        if (x0 + 1) % 4 == 0:
            for y in range(1, tel.fundo[x0, z0]):
                o.por(x0, y, z0, S("dark_oak_fence", waterlogged=False))
        if (x0, z0 + 1) not in alpendre:
            o.por(x0, 0, z0 + 1, S(f"{cor['fino']}_slab", type="bottom", waterlogged=False), so_vazio=True)
    for tr in casa.trechos(3):                                                       # a luz do norte: uma janela por trecho reto
        a = (tr.a0 + tr.a1) // 2
        x0, z0 = tr.coluna(a)
        if tr.lado in ("north", "west") and (x0, z0) not in estufa and z0 < 8:
            o.por(x0, 5, z0, S("glass_pane"))
            o.por(x0, 2, z0, S("glass_pane"))
    o.por(tx, 4, tz + 3, F("apothecary_sign", face="wall", facing="south"))
    o.por(x - 1, 2, z + 1, papel("lanterna_parede", face="wall", facing="south"))

    # ================================================================ o soalho de cima
    for x0, z0 in sorted(casa.dentro - estufa - torre):
        if tel.fundo.get((x0, z0), 0) > 4:
            o.por(x0, 4, z0, S("dark_oak_log", axis="x") if z0 % 4 == 0 else S("spruce_planks"))

    # ================================================================ a loja
    with o.em("botica"):
        for x0 in (-1, 0, 1, 2):
            for y in (1, 2):
                o.por(x0, y, -4, papel("prateleira_garrafas", facing="south", part="single"))
        for x0 in (0, 1, 2):
            o.por(x0, 1, -2, papel("balcao", facing="south", part="single"))
        o.por(0, 2, -2, S("potted_fern"))
        o.por(2, 2, -2, S("lantern", hanging=False, waterlogged=False))
        o.por(4, 1, -3, papel("barril", face="floor", facing="south"))
        o.por(-2, 1, 0, papel("barril", face="floor", facing="south"))
        o.por(3, 1, -2, papel("cesto", look="ervas"))
        o.por(-4, 1, -3, papel("banco", facing="south", part="single"))
        o.por(-3, 1, -3, papel("banco", facing="south", part="single"))
        o.vida("a loja", 3, 1, -1, "vender", "o boticário", "o cesto de ervas que a menina do canteiro largou no pé do balcão, sem pesar", prova=(3, 1, -2))
        o.posto("boticario", 1, 1, -3, "south")
    with o.em("preparo"):
        o.por(-10, 1, 3, S("cauldron"))
        o.por(-10, 1, 4, papel("mesa", facing="east", part="single"))
        o.por(-10, 2, 4, S("brewing_stand", has_bottle_0=True, has_bottle_1=True, has_bottle_2=False))
        o.por(-10, 1, 5, papel("barril", face="lying", facing="east"))
        o.por(-10, 1, 6, papel("cesto", look="ervas"))
        o.por(-8, 2, 7, S("potted_fern"))
        o.por(-7, 1, 7, papel("banqueta", facing="west"))
        o.vida("o preparo", -8, 1, 4, "trabalhar", "o boticário", "dois frascos cheios no alambique, e o terceiro que falta", prova=(-10, 2, 4))
        o.por(-8, 1, 7, papel("mesa", facing="south", part="single"))
        o.por(-6, 1, 6, papel("prateleira_garrafas", facing="west", part="single"))
        o.por(-6, 1, 5, S("composter", level=4))
        o.por(-8, 3, 2, S("lantern", hanging=True, waterlogged=False))
        o.por(-3, 3, -2, S("lantern", hanging=True, waterlogged=False))
        for x0, z0 in ((-9, 5), (-7, 4), (-5, 0), (-4, -1), (-9, 3)):                 # os maços secando na viga
            if not o.cheio(x0, 3, z0):
                o.por(x0, 3, z0, S("hanging_roots", waterlogged=False))
    with o.em("quarto"):
        o.por(-10, ALTO, 5, S("red_bed", facing="north", part="head", occupied=False))
        o.por(-10, ALTO, 6, S("red_bed", facing="north", part="foot", occupied=False))
        o.por(-7, ALTO, 7, S("lectern", facing="north", has_book=True, powered=False))
        o.por(-10, ALTO, 7, papel("mesa", facing="north", part="single"))
        o.por(-6, ALTO, 7, S("chest", facing="west", type="single", waterlogged=False))
        o.por(-9, ALTO, 3, papel("cesto", look="roupa"))
        o.por(-7, ALTO, 6, papel("banqueta", facing="south"))
        o.vida("o quarto do boticário", -8, ALTO, 4, "dormir", "o boticário", "o livro aberto contra o vitral, com a banqueta puxada", prova=(-7, ALTO, 7))
        o.por(-10, ALTO + 1, 7, S("lantern", hanging=False, waterlogged=False))
        for x0 in (-9, -8, -7):
            o.por(x0, ALTO, 5, S("green_carpet"))
            o.por(x0, ALTO, 6, S("green_carpet"))
    # em cima da loja, com a ponta aberta para a estufa: onde fica quem chegou doente pela estrada
    for x0, z0, s in ((0, -4, S("white_bed", facing="west", part="head", occupied=False)), (1, -4, S("white_bed", facing="west", part="foot", occupied=False)),
                      (2, -4, papel("mesa", facing="south", part="single")), (3, -4, S("chest", facing="south", type="single", waterlogged=False)),
                      (1, -3, papel("banqueta", facing="north")), (4, -3, S("water_cauldron", level=2)), (5, -3, papel("cesto", look="roupa")),
                      (-3, -3, papel("enxerga", face="floor", look="enrolada", facing="south")), (-2, -3, papel("cesto", look="fundo")),
                      (5, -1, papel("banco", facing="east", part="single")), (-6, -1, papel("mesa", facing="south", part="single"))):
        o.por(x0, ALTO, z0, s, comodo="doente")
    for x0, z0, s in ((2, -4, S("candle", candles=2, lit=True, waterlogged=False)), (-6, -1, S("potted_allium"))):
        o.por(x0, ALTO + 1, z0, s, comodo="doente")
    for x0 in (-1, 0, 1, 2):
        for z0 in (-2, -1):
            o.por(x0, ALTO, z0, S("white_carpet" if x0 in (-1, 2) else "green_carpet"), comodo="doente")
    o.vida("o leito de quem chega doente", 3, ALTO, -2, "dormir", "os viajantes da estrada", "a banqueta de quem velou a noite, ainda virada para a cama", prova=(1, ALTO, -3))
    alto = tel.fundo[-7, 2] - 1
    o.por(-7, alto, 2, S("lantern", hanging=True, waterlogged=False), comodo="quarto")

    # ================================================================ a estufa: a ponta redonda, acesa pelas próprias plantas
    canteiro = [c for c in sorted(casa.dentro & estufa) if linha.local(*c).t > 0.90
                and any((c[0] + a, c[1] + b) in casa.parede for a, b in ((1, 0), (-1, 0), (0, 1), (0, -1)))]
    for i, (x0, z0) in enumerate(canteiro):
        o.por(x0, 1, z0, S("rooted_dirt") if i % 4 else S("moss_block"))
        o.por(x0, 2, z0, (papel("nepente_chao", face="floor", facing="south", look=i % 8 // 2), papel("erva", face="floor", facing="south", stage=2), S("fern"),
                          papel("erva_curandeira", face="floor", facing="south", stage=1))[i % 4])
    for x0, z0 in ((8, 0), (9, 3), (7, 2), (6, -1), (9, 1)):
        if (x0, z0) in tel.fundo:
            topo_ = tel.fundo[x0, z0] - 1
            pe = max(5, topo_ - 3)
            for y in range(topo_, pe, -1):
                o.por(x0, y, z0, S("chain", axis="y", waterlogged=False))
            o.por(x0, pe, z0, papel("nepente", face="ceiling", facing="south", look=0) if pe == topo_ else S("lantern", hanging=True, waterlogged=False))

    # ================================================================ o canteiro que a casa abraça
    for x0 in range(5, 12):
        for z0 in range(7, 13):
            k = math.hypot((x0 - 8.2) / 3.1, (z0 - 9.6) / 2.2)
            if k <= 1.0 and not caminho(x0, z0):
                g = o.g(x0, z0)
                if k > 0.68:
                    o.por(x0, g + 1, z0, S(f"{cor['fino']}_slab", type="bottom", waterlogged=False))
                else:
                    o.por(x0, g, z0, S("rooted_dirt"))
                    n = (x0 * 3 + z0 * 5) % 6
                    o.por(x0, g + 1, z0, papel("erva", face="floor", facing="south", stage=2) if n < 3 else S("allium") if n == 3 else S("fern") if n == 4 else S("azure_bluet"))
    fumo = Fatias(lambda y: (-9.0 + 0.5 * math.sin(y * 0.33), -3.0), lambda y: 2.0 - 0.72 * min(1.0, max(0.0, (y - 3) / 5)), float(o.g(-9, -3)), 14.0)
    corpo = fumo.erguer(o, lambda x, y, z: cor["fino"] if y in (7, 8, 13) else cor["base"].removesuffix("s"))
    cx, cz = (round(v) for v in fumo.centro(13.5))
    o.por(cx, 13, cz, S("campfire", lit=True, facing="south", signal_fire=True, waterlogged=False))
    for x0, y0, z0 in corpo:
        if y0 == 13 and (x0, z0) != (cx, cz):
            o.por(x0, 14, z0, S(f"{cor['fino']}_wall"))
    dg.musgo_na_base(o)
    arrematar(o, guarda="dark_oak_fence")
    dg.mato_no_pe(o, [(x0 + i, z0 + j) for x0, z0 in casa.parede | torre for i, j in ((1, 0), (-1, 0), (0, -1), (0, 1))
                      if (x0 + i, z0 + j) not in casa.colunas | torre | alpendre], chance=0.4)
    return o
