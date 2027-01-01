"""A Abadia da Gota: uma torre que segura uma gota d'água do tamanho de uma casa.

Ficha: a Abadia do topo da Mesa (docs/CAMPINA_PEDIDO.md, 3.2: a água sobe a Mesa pelo ar). É aqui que ela para. A coroa de cobre segura a
gota; do fundo dela cai um fio que atravessa a torre inteira até o tanque da nave, e o que transborda desce pelo telhado e dá a volta no
corpo, ao lado da rampa por onde sobe o peregrino. Embaixo, no lago, a água move a roda do moinho e segue para os socalcos.

Referência de porte: Cinfras e a torre da represa, do Wynncraft (a pilha de camadas, em mesa/obra/coroa.py), não a forma.

Coordenadas locais: o eixo em (0, 0); y=0 é o piso da nave; a porta olha para o sul. O chão em volta fica em y=-6, e o lago em y=-7.
Ângulos em graus: 0 é leste, 90 sul, 180 oeste, 270 norte.
"""

from __future__ import annotations

import math
from pathlib import Path

from mesa.obra import desgaste as dg
from mesa.obra.coroa import (RampaEmVolta, Redondo, carimbar, dentes, frentes, gaiola, nervurar, obra_pronta, para_dentro, perfil, queda, torreao, trapeiras)
from mesa.obra.arremate import arrematar
from mesa.obra.cais import passarela as passarela_de_tabua
from mesa.obra.encaixe import agua_de_teste, terreno_de_teste
from mesa.obra import agua
from mesa.obra.kit import DIRS, HORARIO, OPOSTO, Obra, S, papel
from mesa.obra.lugar import girar, girar_estado
from mesa.obra.feicao import parede_de_nichos, piso_em_faixas, portao
from mesa.obra.mobilia import (Canto, bancada, cama, deposito, em_roda, enxergas, estandarte, lareira, leitura, lustre, mesa_posta, pousar, tapete, vela)
from mesa.obra.porte import Tambor, arco, caracol, chanfrar, corrimao, manchas, na_beira, rocha, vestir
from mesa.obra.telhado import Telhado, cheio

CHAO, LAGO = -6, -7
GALERIA = 33                                        # o piso da galeria, em cima da cornija do corpo
BEIRAL = 46                                         # a beirada do telhado grande
TAMBOR = 72                                         # o piso do claustro alto
BACIA = 92                                          # o piso da bacia, sob a gota
GAIOLA, FECHO = BACIA + 3, BACIA + 42
RAIO = 24
CASCATA = 157.5                                     # a nervura do telhado por onde a água desce
FRENTE = 32                                         # a linha da fachada das quatro casas da galeria
MOINHO, HOSPEDARIA = (31, 37), (-47, -5)
OCULO, TANQUE = 4.7, 4.6                            # o furo no piso do salão, e o tanque da nave que recebe o que cai por ele

PALETAS = {
    # pedra clara, tabuinha castanha, cobre: o novo na linha e na gaiola, o velho nas cúpulas
    "tabuinha": dict(claro="smooth_sandstone", fino="quartz", escuro="dark_oak", fundo="stripped_dark_oak_log", labio="waxed_cut_copper",
                     telha="oldstories:wet_shingle", nervura="deepslate_tile", cupula="waxed_oxidized_cut_copper", viga="stripped_mangrove_log", viga_f="mangrove",
                     pano="oldstories:town_plaster", piso="sandstone", trapeira="sandstone"),
}
PALETA = "tabuinha"

VISTAS = {
    "rua": dict(olho=[1, -3.3, 113], alvo=[-2, 40, 0], fov=86, hora="tarde", visao=18),
    "arraial": dict(olho=[4, -2.0, 112], alvo=[-8, 0.5, 84], fov=84),
    "longe": dict(olho=[-96, 4, 112], alvo=[0, 52, 0], fov=62, hora=10800, visao=18),
    "noite": dict(olho=[-62, 2, 92], alvo=[0, 54, 0], fov=72, noite=True),
    "noite_chegada": dict(olho=[3, -3.3, 78], alvo=[0, 46, 0], fov=86, noite=True),
    "pe": dict(olho=[-2.5, 1.7, 42], alvo=[-6, 30, 10], fov=86),
    "passarela": dict(olho=[-24, -3.5, 66], alvo=[0, -3, 52], fov=70),
    "chegada": dict(olho=[0, -3.3, 70], alvo=[0, 34, 0], fov=86, hora="tarde"),
    "tras": dict(olho=[70, 2, -74], alvo=[0, 50, 0], fov=78),
    "galeria": dict(olho=[28.5, 35.7, 3.5], alvo=[20.9, 37.4, -14.1], fov=82),
    "claustro": dict(olho=[7.8, 76.6, -3.7], alvo=[-1, 77.6, 4], fov=92),
    "livros": dict(olho=[-16.6, 16.6, -5.8], alvo=[-14.2, 18.5, 4], fov=90),
    "coroa": dict(olho=[-52, 104, 62], alvo=[0, 100, 0], fov=62, hora=10800, visao=18),
    "rampa": dict(olho=[31.5, 20.2, -6.5], alvo=[17.4, 23.4, -22.9], fov=80),
    "moinho": dict(olho=[12, -1, 50], alvo=[26, 3, 35], fov=82),
    "hospedaria": dict(olho=[-35, 1.7, 9], alvo=[-48, 2, -5], fov=82),
    "nave": dict(olho=[6.5, 2.7, 10.5], alvo=[-3, 13, -5], fov=96),
    "biblioteca": dict(olho=[-15.6, 16.7, 0], alvo=[2, 16, -10], fov=92),
    "salao": dict(olho=[14, 35.7, 8], alvo=[-2, 48, -2], fov=92),
    "bacia": dict(olho=[11, 95.7, 7.5], alvo=[-2, 104, -3], fov=92),
}


def construir() -> Obra:
    o = Obra("abadia_da_gota")
    o.frente, o.campo, o.leva_terreno = "sul", CHAO, True
    o.pisos = [1, 15, GALERIA + 1, TAMBOR + 1, BACIA + 1]
    cor = PALETAS[PALETA]
    claro, fino, escuro, labio = cor["claro"], cor["fino"], cor["escuro"], cor["labio"]
    C, TABUA = S(cheio(claro)), S(cheio(escuro))
    fundo = S(cor["fundo"], axis="y")
    viga = lambda eixo: S(cor["viga"], axis=eixo)
    escada = lambda fam, f, half="bottom": S(f"{fam}_stairs", facing=f, half=half, shape="straight", waterlogged=False)
    laje = lambda fam, tipo="bottom": S(f"{fam}_slab", type=tipo, waterlogged=False)
    ang = lambda x, z: math.degrees(math.atan2(z, x)) % 360
    perto = lambda a, b: abs((a - b + 180) % 360 - 180)
    so_claro = lambda x, y, z, fam: claro if fam == labio else fam
    onda = lambda u, k, larg=2.6: k * max(0.0, 1 - (u / larg) ** 2)

    terreno(o)

    # ================================================================ o corpo: 24 pilares claros, e o escuro atrás
    T = Tambor(0, 0, RAIO, 24, giro=7.5, fora=1.0)
    meio_vao = math.pi * RAIO / T.n
    vao = arco(25.0, 3.4, meio_vao - 1.1)

    def relevo(v, y):
        if y < GALERIA - 3:
            pe = 2.6 if y <= 1 else 2.1 if y <= 3 else 1.3
            if v.u <= pe:
                return 3.0 if y <= 1 else 2.5 if y <= 3 else 1.9
            if y >= 22 and vao(max(0.0, meio_vao - v.u), y) >= 0:
                return 1.0
            return 0.4 if y <= 2 else -1.6
        return 1.6 + 1.1 * (y - GALERIA + 3) + onda(v.u, 1.5)

    def material(v, y, r):
        if y >= GALERIA - 3:
            return labio if y == GALERIA and na_beira(T, relevo, v.x, v.z, y) else claro
        return fundo if r <= -1 else claro
    corpo = vestir(o, T, T.colunas(RAIO + 8), 0, GALERIA, relevo, material, oco=4.5)
    chanfrar(o, corpo, onde=lambda x, y, z: math.hypot(x, z) > RAIO - 2, familia=so_claro)
    for i in range(T.n):                                                             # o vitral estreito no fundo de cada vão
        a = T.vao(i)
        if perto(math.degrees(a), 90) < 4:
            continue
        for y in range(7, 21):
            for r in (22.0, 21.0, 20.0):
                x, z = T.em(a, r)
                o.por(x, y, z, S("cyan_stained_glass" if y % 5 == 2 else "light_blue_stained_glass") if r == 21.0 else S("air"))

    # ================================================================ a galeria: a parede recua, as colunas vão na frente
    G = Tambor(0, 0, 21.0, 24, giro=7.5, fora=3.0)
    vao_g = arco(GALERIA + 8, 2.6, 1.9)

    def relevo_g(v, y):
        k = y - GALERIA
        if v.u <= (1.35 if k <= 1 or k >= 9 else 0.7):
            return 4.2
        if k >= 11:
            return 4.0
        if v.n >= 2.2 and k >= 8 and vao_g(max(0.0, 3.2 - v.u), y) >= 0:
            return 3.6
        return 0.0
    galeria = vestir(o, G, G.colunas(26), GALERIA + 1, BEIRAL, relevo_g,
                     lambda v, y, r: (fundo if v.n <= 0.5 and GALERIA + 2 < y < BEIRAL - 2 and v.u > 1.0 else fino if r > 4.1 and v.n > 1.5 else claro), oco=2.0)
    chanfrar(o, galeria, cima=False)

    # ================================================================ o telhado grande, com as quatro casas da galeria
    sobe = perfil((13.0, 73.5), (14.2, 67), (17.0, 59.5), (20.5, 53), (24.0, 49.0), (28.2, 46.6))
    tel, forro = Telhado(), TABUA
    grande = tel.juntar(Redondo("grande", 0, 0, 28.0, sobe, cor["telha"], lados=8, giro=22.5, furo=11.6, forro=forro))
    casas = {}
    for nome, rot in (("sul", 0), ("oeste", 90), ("norte", 180), ("leste", 270)):
        (x0, z0), (x1, z1) = girar(-7, 15, rot), girar(7, FRENTE + 2, rot)
        casas[nome] = (rot, tel.volume(nome, min(x0, x1), max(x0, x1), min(z0, z1), max(z0, z1), GALERIA + 11, eixo="z" if rot % 180 == 0 else "x",
                                       perfil=[2, 3, 3, 4, 4, 5, 4], telha=cor["telha"], forro=forro, pontas=True))
    lista = trapeiras(tel, grande, [45 * k + s * 9.5 for k in range(8) for s in (-1, 1)], 17.8, cor["trapeira"], meia=1, alto=2, perfil=[3])
    tel.assentar(o)
    frentes(o, tel, grande, lista, claro, peitoril=claro)
    nervurar(o, tel, grande, [22.5 + 45 * k for k in range(8) if 22.5 + 45 * k != CASCATA], cor["nervura"])
    for nome, (rot, v) in casas.items():
        casa_da_galeria(o, tel, v, rot, nome, cor)

    # ================================================================ os quatro torreões
    def sino(o, cx, y, cz, h):
        for i in range(-2, 3):
            o.por(cx + i, y + h - 1, cz, S("stripped_dark_oak_log", axis="x"), so_vazio=True)
        o.por(cx, y + h - 2, cz, S("bell", attachment="ceiling", facing="south", powered=False))

    def luz(o, cx, y, cz, h):
        o.por(cx, y, cz, S("lantern", hanging=False, waterlogged=False))
    for g, alto in ((45, 1), (135, 9), (225, 0), (315, 4)):
        x, z = round(22 * math.cos(math.radians(g))), round(22 * math.sin(math.radians(g)))
        torreao(o, x, z, BEIRAL + 1, 3.4, [
            dict(tipo="fuste", h=7, fam=claro),
            dict(tipo="anel", h=1, mais=0.9, fam=claro, labio=labio),
            dict(tipo="fuste", h=4 + alto, fam=claro, raio=3.3, janela="light_blue_stained_glass"),
            dict(tipo="misula", h=2, mais=1.2, fam=claro),
            dict(tipo="anel", h=1, mais=0.4, fam=claro, labio=labio),
            dict(tipo="vao", h=7, fam=fino, raio=3.4, dentro=sino if g == 135 else luz),
            dict(tipo="anel", h=2, mais=1.3, fam=claro),
            dict(tipo="cupula", h=13, raio=4.6, fam=cor["cupula"], nervura=labio, curva=[(0, .8), (.16, 1.0), (.34, .96), (.56, .56), (.78, .24), (1, .1)]),
            dict(tipo="anel", h=1, raio=1.0, mais=0.6, fam=fino),
            dict(tipo="agulha", h=6, fam=labio),
        ])

    # ================================================================ o claustro alto
    D = Tambor(0, 0, 12.5, 16, giro=11.25, fora=0.0)
    vao_d = arco(TAMBOR + 12, 2.8, 1.6)

    def relevo_d(v, y):
        k = y - TAMBOR
        if k <= 2:
            return 1.0 if k < 2 else 0.4
        if k >= 16:
            return 0.9 + 1.05 * (k - 15) + onda(v.u, 0.9)
        if v.u <= (1.5 if k == 3 or k == 12 else 0.85):
            return 0.9
        if k >= 12 and vao_d(max(0.0, math.pi * 12.5 / 16 - v.u), y) >= 0:
            return 0.3
        return -2.2
    alto = vestir(o, D, D.colunas(20), TAMBOR, BACIA, relevo_d,
                  lambda v, y, r: (labio if y == BACIA and na_beira(D, relevo_d, v.x, v.z, y) else
                                   ("light_blue_stained_glass" if r > relevo_d(v, y) - 1.1 else "sea_lantern" if r > relevo_d(v, y) - 2.2 else claro)
                                   if TAMBOR + 16 <= y < BACIA and v.u > 1.25 else fundo if r < -2 else fino if TAMBOR + 2 < y < TAMBOR + 16 else claro), oco=4.0)
    chanfrar(o, alto, cima=False, familia=so_claro)

    # ================================================================ a bacia e a gaiola
    B = Tambor(0, 0, 15.6, 16, giro=11.25, fora=0.0)
    relevo_b = lambda v, y: 0.9 * (y - BACIA - 1) + onda(v.u, 0.8)
    bacia = vestir(o, B, B.colunas(21), BACIA + 1, GAIOLA, relevo_b,
                   lambda v, y, r: labio if y == GAIOLA and na_beira(B, relevo_b, v.x, v.z, y) else claro, oco=2.0)
    chanfrar(o, bacia, cima=False, familia=so_claro)
    bojo = perfil((GAIOLA, 15.6), (GAIOLA + 8, 17.0), (GAIOLA + 18, 14.0), (GAIOLA + 28, 7.2), (GAIOLA + 34, 3.0), (FECHO, 1.6))
    gaiola(o, 0, 0, bojo, GAIOLA, FECHO, [45 * k for k in range(8)], labio, grossura=1.15, aros=(GAIOLA + 8, GAIOLA + 24), fam_aro=labio)
    postes = []

    def dente(x, y, z, f):                                                           # um dente sim, um não, leva lanterna: é o colar aceso da bacia
        o.por(x, y, z, S(cheio(fino)), so_vazio=True)
        postes.append((x, y + 1, z))
    dentes(o, 0, 0, 16.4, GAIOLA + 1, 3.2, dente)
    for x, y, z in postes[::2]:
        o.por(x, y, z, S("lantern", hanging=False, waterlogged=False), so_vazio=True)
    for y, r in ((FECHO, 2.6), (FECHO + 1, 2.0), (FECHO + 2, 1.2), (FECHO + 3, 1.2), (FECHO + 4, 2.0), (FECHO + 5, 1.2)):
        for x in range(-3, 4):
            for z in range(-3, 4):
                if math.hypot(x, z) <= r:
                    o.por(x, y, z, S(cheio(cor["cupula"] if y in (FECHO, FECHO + 4) else fino)))
    for y in range(FECHO + 6, FECHO + 13):
        o.por(0, y, 0, S(cheio(labio)) if y < FECHO + 9 else S("lightning_rod", facing="up", powered=False, waterlogged=False))

    # ================================================================ a gota
    gota = perfil((GAIOLA + 3, 0.6), (GAIOLA + 5, 5.8), (GAIOLA + 11, 10.2), (GAIOLA + 18, 8.2), (GAIOLA + 26, 3.6), (GAIOLA + 32, 1.0), (GAIOLA + 35, 0.3))
    for y in range(GAIOLA + 3, GAIOLA + 35):
        r = gota(y + 0.5)
        for x in range(-11, 12):
            for z in range(-11, 12):
                d = math.hypot(x, z)
                if d <= r and (x or z or y > GAIOLA + 4):
                    o.por(x, y, z, S("light_blue_stained_glass" if y > GAIOLA + 7 else "cyan_stained_glass") if d > r - 1.25 or y < GAIOLA + 5
                          else S("sea_lantern") if d < r - 2.2 else S("light_blue_stained_glass"))

    # ================================================================ a rampa e o canal
    rampa = RampaEmVolta(T, 26.0, 30.2, 32.4, 0, GALERIA + 1, 117, 400)
    feita = rampa.erguer(o, cor["piso"], claro, labio, forro=escuro, chao=-2, solido=5, sem_misula=lambda x, z: z > 0 and abs(x) < 9)
    chanfrar(o, feita, onde=lambda x, y, z: math.hypot(x, z) > RAIO + 1, cima=False, familia=so_claro)
    cascata(o, cor, sobe, rampa)

    # ================================================================ o pé
    portal(o, cor)
    passarela(o, cor)
    moinho(o, cor, rampa)
    hospedaria(o, cor)
    saida_do_canal(o, cor)
    terraco(o, cor)
    for g in (146, 338):
        fio_solto(o, cor, rampa, g)
    arraial(o)
    verde(o)
    embarcadouro(o)
    margem(o)

    # ================================================================ dentro
    forrar(o, cor, 3, GALERIA - 1, 18.6, 21.4, 24, (13, 14, 26))
    forrar(o, cor, GALERIA + 1, BEIRAL, 17.6, 20.6, 16, (GALERIA + 6,))
    nave(o, cor)
    abobada(o, cor, perfil((BEIRAL, 19.4), (BEIRAL + 4, 17.4), (BEIRAL + 8, 15.0), (BEIRAL + 14, 12.0), (BEIRAL + 20, 9.8), (TAMBOR, 8.8)), BEIRAL, TAMBOR)
    salao(o, cor)
    alto_da_torre(o, cor)
    for x in range(-1, 2):                                                           # a coluna que cai da gota ao tanque: a fonte fica presa no vidro
        for z in range(-1, 2):
            for y in range(1, GAIOLA + 5):
                o.por(x, y, z, S("water", level=8))
            o.por(x, GAIOLA + 5, z, S("water", level=0))
    y, passo = GAIOLA + 4, 1                                                         # a luz desce com ela, forte em cima e rala embaixo, sem lâmpada à vista
    while y > 2:
        o.por(0, y, 0, S("light", level=15, waterlogged=False))
        passo = 1 + (GAIOLA + 4 - y) / 26
        y -= max(1, round(passo + 1.6 * (o.acaso("conta", y) - 0.5)))
    lajeado(o, rampa, claro)
    calcadinha(o)
    pavimento(o, cor)
    piso_do_salao(o, cor)
    for vida in (vida_da_nave, vida_da_biblioteca, vida_do_salao, vida_das_varandas, vida_do_alto, vida_do_pe):
        vida(o, cor)
    parapeito(o, T, relevo, cor)
    luzes(o, T, rampa)
    agua.cavar(o, LAGO)
    agua.assentar(o)
    declarar(o)
    fio = {(x, z) for x in range(-1, 2) for z in range(-1, 2)}
    corrimao(o, 0, 0, o.graus_do_salao, S(cheio(escuro)), "dark_oak_fence", livre=fio)
    pedra = lambda x, y, z: S(f"{claro}_wall" if False else "sandstone_wall", up=True, north="none", south="none", east="none", west="none", waterlogged=False)
    arrematar(o, guarda=lambda x, y, z: S("dark_oak_fence", waterlogged=False) if math.hypot(x, z) < 20 else pedra(x, y, z))
    return o


def lajeado(o: Obra, rampa, claro):
    """O pé da torre por baixo da rampa é calçado: ali a rocha da ilha vira chão de casa. E o chanfro do pilar que a rampa corta volta a ser pedra inteira:
    na altura do pé ele se lê como banco."""
    placas = calcada(o)
    for x in range(-37, 38):
        for z in range(-37, 38):
            r = math.hypot(x, z)
            if not 21.5 < r < 37:
                continue
            g = o.g(x, z)
            if g in (-2, -1) and ((x, g, z) in o.rochedo or (x, g, z) in o.terreno) and not o.cheio(x, g + 2, z) and (not o.cheio(x, g + 1, z) or o.b[x, g + 1, z].name == "minecraft:water") and any(o.cheio(x, y, z) for y in range(g + 3, 42)):
                o.por(x, g, z, S(cheio(placas(x, z))))
            if 30 < r and x < 0:                                                     # a fiada lavrada no soco da rampa, na altura da mão
                s = o.b.get((x, 2, z))
                if s is not None and s.name == "minecraft:" + cheio(claro):
                    o.por(x, 2, z, S("cut_sandstone"))
            if x < 0 and abs(z) <= 8 and 32.6 < r < 34.6 and o.cheio(x, -1, z) and not o.cheio(x, 0, z):      # a beira do soco, a quatro blocos do quintal
                o.por(x, 0, z, S("sandstone_wall", up=True, north="none", south="none", east="none", west="none", waterlogged=False))
            if x < -20 and 4 <= z <= 9 and r < 27:                                   # o bolsão entre o pilar e o soco da rampa
                for y in range(0, 5):
                    o.por(x, y, z, S(cheio(claro)), so_vazio=True)
            if r < 27:
                for h in rampa.alturas(x, z):
                    for y in (math.floor(h), math.floor(h) + 1):
                        s = o.b.get((x, y, z))
                        if s is not None and s.name.endswith("_stairs") and s.get("half") == "bottom":
                            o.por(x, y, z, S(cheio(claro)))


def calcadinha(o: Obra):
    """Atrás do moinho, debaixo do beiral: o pingo da palha não deixa crescer capim."""
    for x in range(26, 38):
        for z in (28, 29, 30):
            g = o.g(x, z)
            if g <= -2 and o.cheio(x, g, z) and not o.cheio(x, g + 1, z) and "water" not in o.b[x, g, z].name:
                o.por(x, g, z, S("gravel" if o.ruido("atras_do_moinho", x, z, 1.8) > 0.5 else "cobblestone"))


def pavimento(o: Obra, cor: dict):
    """Do eixo de cada pilar sai uma fiada branca, que divide o chão em quartéis; e a faixa vermelha de quem peregrina não acaba na porta: dá a volta no
    pé e dá a volta na galeria."""
    placas, faixa = calcada(o), manchas(o, "faixa", {"polished_granite": 7, "granite": 2, "mud_brick": 1}, 2.2)
    alvo = "minecraft:" + cheio(cor["claro"])
    for x in range(-40, 41):
        for z in range(-40, 41):
            r = math.hypot(x, z)
            for y in (-1, 0, 1, 2, 3, GALERIA):
                s = o.b.get((x, y, z))
                if s is None or s.name not in (alvo, "minecraft:sandstone", "minecraft:cut_sandstone") or any(o.cheio(x, y + n, z) for n in (1, 2)):
                    continue
                if 0 <= y <= 3 and r > 20 and (abs(x) < 10 or r < 25) or 1 <= y <= 3 and r <= 25 or y == GALERIA and r < 20.5:                   # na cota 0 o chão é o da nave
                    continue
                torto = 0.9 * (o.ruido("faixa_torta", x, z, 3.0) - 0.5)
                vermelho = y == -1 and 28.2 < r + torto < 30.0 and r < 31 or y == GALERIA and 23.0 < r <= 24.1
                fiada = abs((math.degrees(math.atan2(z, x)) - 7.5 + 7.5) % 15 - 7.5) * math.pi / 180 * r < 0.5 and not (z > 30 and abs(x) < 6)
                o.por(x, y, z, S(cheio(faixa(x, z) if vermelho else cor["fino"] if fiada else placas(x, z))))


def piso_do_salao(o: Obra, cor: dict):
    """A roda do assoalho: dois anéis e dezesseis raios de madeira clara, que levam da escada às portas."""
    base = "minecraft:" + cheio(cor["escuro"])
    for x in range(-20, 21):
        for z in range(-20, 21):
            r, a = math.hypot(x, z), math.degrees(math.atan2(z, x)) % 22.5
            s = o.b.get((x, GALERIA, z))
            mez = o.b.get((x, 14, z))
            if mez is not None and mez.name == base and 12.2 < r < 20 and (17.0 < r <= 17.9 or abs(math.degrees(math.atan2(z, x)) % 30 - 15) * math.pi / 180 * r < 0.6):
                o.por(x, 14, z, S("spruce_planks"))                                  # o mezanino: a faixa por onde se anda, e uma tábua clara saindo de cada coluna
            if s is None or s.name != base or r < 6.2 or r > 20.2:
                continue
            raio_ = abs(a - 11.25) * math.pi / 180 * r < 0.6 and r > 8
            if 7.4 < r <= 8.4 or 13.4 < r <= 14.3 or raio_:
                o.por(x, GALERIA, z, S("spruce_planks"))


def parapeito(o: Obra, T, relevo, cor):
    """A beira da galeria, a 33 blocos da água: mureta de meia laje, com um dado em cada pilar. Abre onde a rampa chega e onde o canal passa."""
    G = GALERIA
    for x, z in T.colunas(RAIO + 8):
        if not (na_beira(T, relevo, x, z, G) and o.cheio(x, G, z)) or any(o.cheio(x, G + n, z) for n in (1, 2)) or (x, G + 1, z) in o.b and o.b[x, G + 1, z].name != "minecraft:air":
            continue
        v, r = T.ler(x, z), math.hypot(x, z)
        fora = [(round(x * (r + d) / r), round(z * (r + d) / r)) for d in (1, 2)]
        if any(o.cheio(a, y, b) or (a, y, b) in o.b and "water" in o.b[a, y, b].name for a, b in fora for y in (G - 1, G, G + 1)):
            continue
        if v.u < 0.7:
            o.por(x, G + 1, z, S(cheio(cor["fino"])))
            o.por(x, G + 2, z, S("lantern", hanging=False, waterlogged=False))
        else:
            o.por(x, G + 1, z, S(f"{cor['claro']}_slab", type="bottom", waterlogged=False) if v.u >= 1.6 else S(cheio(cor["claro"])))


def luzes(o: Obra, T, rampa):
    """A torre de noite: um lampião em cada pilar da rampa (a espiral inteira se lê de longe), um em cada arco da galeria, e a água acesa no
    fundo de cada vão do corpo."""
    for a in T.angulos:
        x, z = round(33 * math.cos(a)), round(33 * math.sin(a))
        for h in rampa.alturas(x, z):
            y = math.floor(h) + 1
            if o.cheio(x, y - 1, z) and not any(o.cheio(x, y + n, z) for n in (0, 1)):
                o.por(x, y, z, S("lantern", hanging=False, waterlogged=False))
    for k in range(24):
        a = math.radians(15 * k)
        x, z = round(23 * math.cos(a)), round(23 * math.sin(a))
        y = next((y for y in range(GALERIA + 6, GALERIA + 14) if o.cheio(x, y, z)), None)
        if y and not any(o.cheio(x, yy, z) for yy in range(GALERIA + 2, y)):
            o.por(x, y - 1, z, S("chain", axis="y", waterlogged=False))
            o.por(x, y - 2, z, S("lantern", hanging=True, waterlogged=False))
    for k in range(16):                                                              # os brincos da bacia: o anel de luz da coroa, que se vê de baixo
        a = math.radians(22.5 * k)
        for r in (18.4, 17.6, 16.8):
            x, z = round(r * math.cos(a)), round(r * math.sin(a))
            y = next((y for y in range(TAMBOR + 14, GAIOLA + 1) if o.cheio(x, y, z)), None)
            if y and y >= BACIA - 1 and not any((x, yy, z) in o.b and o.b[x, yy, z].name != "minecraft:air" for yy in range(y - 4, y)):
                fio = 1 + k % 2
                for yy in range(y - fio, y):
                    o.por(x, yy, z, S("chain", axis="y", waterlogged=False))
                o.por(x, y - fio - 1, z, S("lantern", hanging=True, waterlogged=False))
                break
    for i in range(T.n):
        x, z = T.em(T.vao(i), 23.4)
        if not (z > 0 and abs(x) < 9) and o.cheio(x, 2, z) and not o.cheio(x, 3, z):
            o.por(x, 2, z, S("sea_lantern"))


def declarar(o: Obra):
    """O que numa torre deste porte ninguém pisa, com o motivo de cada um."""
    o.so_de_ver(-8, GAIOLA + 6, -8, 8, GAIOLA + 36, 8, "o miolo da gota, fechado em vidro")
    vao = "o vão morto entre a abóbada pintada e o telhado"
    for x0, x1, z0, z1 in ((-28, -9, -28, 28), (9, 28, -28, 28), (-9, 9, -28, -9), (-9, 9, 9, 28)):
        o.so_de_ver(x0, BEIRAL + 1, z0, x1, TAMBOR - 1, z1, vao)
    o.so_de_ver(-18, GAIOLA, -18, 18, GAIOLA + 3, 18, "o parapeito dentado da bacia")
    anel = lambda r0, r1: lambda x, z: r0 <= math.hypot(x, z) <= r1
    o.so_de_ver(-28, 2, -28, 28, 32, 28, "o degrau do pé dos pilares, atrás da rampa", anel(19.9, 25.7))
    o.so_de_ver(-24, GALERIA + 4, -24, 24, GALERIA + 6, 24, "a verga das portas do salão", anel(18.0, 24.0))
    o.so_de_ver(-17, GAIOLA + 2, -17, 17, FECHO, 17, "os aros da gaiola", anel(9.0, 17.5))
    o.so_de_ver(-16, TAMBOR, -16, 16, TAMBOR + 6, 16, "a cornija do lado de fora da mureta do claustro", anel(12.0, 16.0))
    o.so_de_ver(-7, 13, 22, 7, 21, 37, "o vão do telhadinho do portal, por cima da ogiva")
    o.so_de_ver(20, LAGO, 27, 24, 11, 46, "a roda do moinho e o rego dela")
    for g in (45, 135, 225, 315):
        x, z = round(22 * math.cos(math.radians(g))), round(22 * math.sin(math.radians(g)))
        o.so_de_ver(x - 6, BEIRAL + 1, z - 6, x + 6, BACIA + 8, z + 6, "os torreões são maciços até o campanário: só se veem")


def terreno(o: Obra):
    """O lago redondo e torto, e a ilha de pedra de onde a torre nasce."""
    def chao(x, z):
        a, r = math.atan2(z, x), math.hypot(x, z)
        margem = 62 + 9 * (o.ruido("margem", 9 * math.cos(a) + 20, 9 * math.sin(a) + 20, 3.5) - 0.5)
        if r < margem:
            return LAGO - min(4, 1 + int((margem - r) / 3))
        if z > 56 and -50 < x < 42:                                                  # o arraial pede chão firme
            return CHAO
        return CHAO + round(1.6 * max(0.0, o.ruido("morro", x, z, 13) - 0.35) * min(1.0, (r - margem) / 6))
    terreno_de_teste(o, chao, -78, 78, -78, 116, fundo=LAGO - 7)
    agua_de_teste(o, LAGO)
    pedra = manchas(o, "pedra", {"stone": 5, "andesite": 4, "tuff": 3, "mossy_cobblestone": 2}, 3.4)
    massa = lambda x, y, z: S(pedra(x + 0.6 * y, z - 0.4 * y))
    o.verde = {}
    for cx, cz, raio, topo, plano in ((MOINHO[0], MOINHO[1], 14, -3, lambda x, z: 24 <= x <= 39 and 28 <= z <= 45), (HOSPEDARIA[0], HOSPEDARIA[1], 15, -3, lambda x, z: -57 <= x <= -38 and -16 <= z <= 6),
                                      (-27, 41, 9, -4, None), (30, -38, 11, -3, None), (0, 0, 43, -1, lambda x, z: math.hypot(x, z) <= 34.5)):
        feito = rocha(o, cx, cz, raio, topo, massa, nome=f"rocha_{cx}", plano=plano)
        o.verde.update(feito)
    for x, z in list(o.verde):                                                       # cova de um bloco só não é relevo, é buraco
        g = o.g(x, z)
        borda = min(o.g(x + i, z + j) for i, j in DIRS.values())
        if g < borda and g > LAGO:
            for y in range(g + 1, borda + 1):
                o.por(x, y, z, massa(x, y, z))
            o.chao[x, z] = o.verde[x, z] = borda


def capim(o: Obra, x, y, z):
    """Terra e grama no alto da rocha, com a planta que couber."""
    o.por(x, y, z, S("grass_block", snowy=False))
    k = o.acaso("planta", x, z)
    if k < 0.16:
        o.por(x, y + 1, z, S("short_grass" if k < 0.1 else "fern" if k < 0.13 else "azure_bluet" if k < 0.145 else "pink_tulip"), so_vazio=True)


def cipreste(o: Obra, x, y, z, alto: int):
    for k in range(alto):
        r = 1.9 * math.sin(math.pi * min(1.0, (k + 1.2) / alto) ** 0.62) + 0.25
        for i in range(-2, 3):
            for j in range(-2, 3):
                if math.hypot(i, j) <= r + 0.35 * (o.acaso("folha", x + i, k, z + j) - 0.5):
                    o.por(x + i, y + k, z + j, S("spruce_leaves", persistent=True, distance=1, waterlogged=False), so_vazio=True)
        if r > 1.1:
            o.por(x, y + k, z, S("spruce_log", axis="y"))


def cerejeira(o: Obra, x, y, z, alto: int, raio: float, pende=(1, 0)):
    """Tronco que entorta para um lado, três ou quatro galhos, e um guarda-sol de flor em cada ponta, com a barra que cai."""
    dx, dz = pende
    px, pz = float(x), float(z)
    antes = (round(px), round(pz))
    for k in range(alto):
        aqui = (round(px), round(pz))
        if k and aqui != antes:                                                      # o cotovelo: a tora passa por cima da anterior antes de sair
            o.por(antes[0], y + k, antes[1], S("cherry_wood", axis="y"))
            o.por(aqui[0], y + k, antes[1], S("cherry_wood", axis="y"))
        o.por(*aqui[:1], y + k, aqui[1], S("cherry_log", axis="y"))
        antes = aqui
        if k == 0:
            for i, j in DIRS.values():
                if o.acaso("raiz", x + i, z + j) < 0.5 and o.cheio(x + i, y - 1, z + j):
                    o.por(x + i, y, z + j, S("cherry_wood", axis="y"), so_vazio=True)
        px, pz = px + 0.34 * dx * (k > 0), pz + 0.34 * dz * (k > 0)
    topo = y + alto - 1
    base = math.atan2(dz, dx)
    for n, (giro, sai, sobe, r) in enumerate(((0.3, 0.75, 1, 0.8), (2.5, 0.8, 0, 0.72), (4.3, 0.7, 1, 0.7), (0.0, 0.0, 2, 0.85))):
        a = base + giro
        gx, gz = px + sai * raio * math.cos(a), pz + sai * raio * math.sin(a)
        for k in range(8):
            f = k / 7
            o.por(round(px + f * (gx - px)), round(topo + f * sobe), round(pz + f * (gz - pz)), S("cherry_log", axis="x" if abs(math.cos(a)) > 0.7 else "z"))
        R = math.ceil(r * raio) + 1
        for i in range(-R, R + 1):
            for j in range(-R, R + 1):
                d = math.hypot(i, j) / (r * raio) + 0.5 * (o.ruido(f"flor_{x}_{n}", gx + i, gz + j, 2.0) - 0.5)
                if d > 1:
                    continue
                cima = round(topo + sobe + 1 + 1.9 * math.sqrt(1 - d * d))
                baixo = topo + sobe + (1 if d < 0.55 else 0) - (1 + int(2.2 * o.acaso("barra", i, j, x + n)) if d > 0.8 and o.ruido(f"cai_{x}_{n}", gx + i, gz + j, 1.8) > 0.5 else 0)
                for yy in range(baixo, cima + 1):
                    o.por(round(gx) + i, yy, round(gz) + j, S("cherry_leaves", persistent=True, distance=1, waterlogged=False), so_vazio=True)


def verde(o: Obra):
    """A ilha não é só pedra: grama nos patamares, ciprestes em volta do pé e duas copas em flor."""
    livre = lambda x, z: not any(o.cheio(x, o.g(x, z) + k, z) for k in (1, 2, 3)) and not (abs(x) < 8 and z > 20)
    for (x, z), y in sorted(o.verde.items()):
        r = math.hypot(x, z)
        if r > 35.2 and y == o.g(x, z) and y > LAGO and (x, y, z) in o.rochedo and o.b[x, y, z].name != "minecraft:spruce_planks" and livre(x, z) and o.ruido("gramado", x, z, 5) > 0.42:
            capim(o, x, y, z)
    for x, z, h in ((-37, 10, 9), (-34, 20, 12), (-39, 19, 7), (34, -18, 11), (38, -12, 8), (12, 38, 7), (-12, 39, 10), (-16, -37, 12), (24, -36, 9), (35, 13, 10), (-38, -24, 9), (40, 2, 7), (-56, -40, 13), (-60, -35, 10), (-52, -46, 11), (57, -38, 12), (61, -33, 9), (-52, 52, 10), (-55, 47, 13), (-50, 58, 8)):
        y = o.g(x, z)
        if y > LAGO:
            cipreste(o, x, y + 1, z, h)
    for x, z, h, r, pende in ((-27, 41, 6, 5.0, (-1, 1)), (30, -40, 7, 5.4, (1, -1)), (-52, 11, 5, 4.0, (0, 1)), (17, 70, 8, 6.2, (-1, -1)), (27, 66, 5, 4.2, (1, -1)), (-63, 30, 8, 6.2, (1, -1)), (-70, 23, 5, 4.4, (1, 1)),
                              (61, 41, 7, 5.6, (-1, -1))):
        y = o.g(x, z)
        if y > LAGO:
            cerejeira(o, x, y + 1, z, h, r, pende)


def solo(nome, o: Obra, x, z, look=None, **k):
    """Uma peça de chão da forja, virada para um lado sorteado pela posição."""
    f = ("north", "east", "south", "west")[int(4 * o.acaso("vira", x, z))]
    return S(f"oldstories:{nome}", face="floor", facing=f, **({} if look is None else {"look": look}), **k)


def margem(o: Obra):
    """A beira do lago: capim de brejo em moita, seixo e galho na praia, alga acesa no fundo, pétala onde a água para."""
    agua = lambda x, z: (x, LAGO, z) in o.terreno and "water" in o.terreno[x, LAGO, z].name and (x, LAGO, z) not in o.b or (x, LAGO, z) in o.b and "water" in o.b[x, LAGO, z].name
    for x in range(-76, 77):
        for z in range(-76, 115):
            if abs(x) < 7 and z > 40:
                continue
            g, k, moita = o.g(x, z), o.acaso("margem", x, z), o.ruido("moita", x, z, 4.5)
            if agua(x, z):
                fundo = LAGO - 1
                while fundo > LAGO - 7 and not o.cheio(x, fundo, z):
                    fundo -= 1
                perto = any(o.cheio(x + i, LAGO, z + j) for i, j in DIRS.values())
                livre_ = not o.cheio(x, LAGO + 1, z) and (x, LAGO + 1, z) not in o.b
                if moita > 0.60 and k < 0.20 and LAGO - fundo >= 3 and livre_:
                    alto = 1 + int((LAGO - fundo - 1) * o.acaso("alga", x, z))
                    for n in range(alto):
                        parte = "single" if alto == 1 else "base" if n == 0 else "top" if n == alto - 1 else "middle"
                        o.por(x, fundo + 1 + n, z, S("oldstories:glowing_waterweed", part=parte, waterlogged=True))
                elif livre_ and (0.66 < moita and 0.3 < k < 0.52 or perto and 0.5 < k < 0.6):
                    o.por(x, LAGO + 1, z, solo("floating_petals", o, x, z, int(6 * o.acaso("petala", x, z))))
                elif livre_ and moita < 0.36 and k < 0.10:
                    o.por(x, LAGO + 1, z, S("lily_pad"))
            elif LAGO <= g <= CHAO + 1 and (x, g + 1, z) not in o.b and not o.cheio(x, g + 1, z):
                d = min((math.hypot(i, j) for i in range(-3, 4) for j in range(-3, 4) if agua(x + i, z + j)), default=9)
                if d <= 2.3 and moita > 0.47 and k < 0.46:
                    o.por(x, g + 1, z, solo("marsh_tussock", o, x, z))
                elif d <= 1.5 and k > 0.86:
                    o.por(x, g + 1, z, solo("river_pebbles", o, x, z, int(5 * o.acaso("seixo", x, z))))
                elif d <= 1.5 and 0.835 < k:
                    o.por(x, g + 1, z, solo("driftwood", o, x, z, int(4 * o.acaso("galho", x, z))))


def terraco(o: Obra, cor: dict):
    """Por onde se anda no pé: da passarela para o começo da rampa, para o moinho e para a hospedaria."""
    claro = cor["claro"]
    placas = calcada(o)
    for lado, xs in ((-1, range(-11, -5)), (1, range(6, 12))):                       # dois terraços, um de cada lado da passarela
        for x in xs:
            for z in range(27, 43):
                if (x, 1, z) in o.b and o.cheio(x, 1, z) and z < 38 or z < 34 and math.hypot(x, z) < 31:
                    continue
                torto = z > 40 and o.ruido("beira_terraco", x, z, 2.5) > 0.55
                if torto:
                    continue
                for y in range(min(o.g(x, z), -1), -1):
                    o.por(x, y, z, S(cheio(claro)), so_vazio=True)
                o.por(x, -1, z, S(cheio(placas(x, z))))
                for y in range(0, 4):
                    o.tirar(x, y, z)
                o.chao[x, z] = max(o.g(x, z), -1)
        for z in (39, 40, 41):                                                       # a abertura no parapeito
            for y in range(0, 3):
                o.tirar(5 * lado, y, z)
            o.por(5 * lado, -1, z, S(cheio(placas(5 * lado, z))))
    pisos = {(x, z) for (x, y, z) in o.b if y == -1 and 6 <= abs(x) <= 11 and 27 <= z <= 43 and o.g(x, z) == -1 and not o.cheio(x, 0, z)}
    for x, z in sorted(pisos):                                                       # a beira do terraço sobre a água: pedra clara em cima, contraforte embaixo
        for i, j in DIRS.values():
            c = (x + i, z + j)
            if c in pisos or o.cheio(*(c[0], -1, c[1])) or o.g(*c) > LAGO + 1:
                continue
            o.por(x, -1, z, S(cheio(cor["fino"])))
            if (x + z) % 4 == 0:
                for y in range(o.g(*c), -3):
                    o.por(c[0], y, c[1], S(cheio(claro)))
                o.por(c[0], -3, c[1], S(f"{claro}_stairs", facing={(1, 0): "west", (-1, 0): "east", (0, 1): "north", (0, -1): "south"}[i, j], half="bottom",
                                        shape="straight", waterlogged=False))
    pe_de_pedra(o, [(x, z) for x in (*range(-14, -5), *range(6, 15)) for z in range(25, 47)], claro)
    a = math.radians(114)                                                            # a ponte de lajes sobre o rego do canal
    for x in range(-20, -8):
        for z in range(26, 36):
            r, t = x * math.cos(a) + z * math.sin(a), x * math.sin(a) - z * math.cos(a)
            if 33.0 <= r <= 34.8 and abs(t) <= 2.6:
                o.por(x, 0, z, S("sandstone_slab", type="bottom", waterlogged=False))
                for y in range(1, 4):
                    o.tirar(x, y, z)
    passarela_de_tabua(o, [(5, 54), (25, 54), (31, 50), (31, 44)], -3, corta=no_caminho(o))      # as tábuas que levam ao moinho
    for z in (53, 54, 55):
        for y in range(-2, 2):
            o.tirar(5, y, z)
    passarela_de_tabua(o, [(-69, 0), (-54, 0)], -3, corta=no_caminho(o))             # e as da margem de oeste para a hospedaria
    for h, x in ((1, "left"), ):
        for y, half in ((-2, "lower"), (-1, "upper")):
            o.por(-52, y, 0, S("spruce_door", facing="east", half=half, hinge=x, open=False, powered=False))
    for x in range(-39, -33):                                                        # a rampinha entre a hospedaria e o pé da torre
        alto = -2 + (x + 39) * 0.5
        for z in range(-10, -6):
            y = math.ceil(alto) - 1
            for yy in range(min(o.g(x, z), y), y):
                o.por(x, yy, z, S("andesite"), so_vazio=True)
            o.por(x, y, z, S("sandstone_slab", type="bottom" if alto % 1 else "double", waterlogged=False))
            for yy in range(y + 1, y + 4):
                o.tirar(x, yy, z)
            o.chao[x, z] = y


def no_caminho(o: Obra):
    """O que pode ser aparado quando uma passarela passa: a rocha da ilha e o capim dela."""
    def corta(x, y, z):
        nome = o.b[x, y, z].name
        return (x, y, z) in o.rochedo or "grass" in nome or nome.endswith(("fern", "bluet", "tulip", "tussock"))
    return corta


def embarcadouro(o: Obra):
    """O cais de quem vem de barco: o tabuado, uma rede a secar, outra largada no chão, e a canoa de quem subiu e não voltou."""
    y = LAGO + 1
    passarela_de_tabua(o, [(-34, 46), (-46, 46)], y, corta=no_caminho(o), vao=4)
    for x, z, s in ((-45, 45, solo("net_heap", o, -44, 45, 1)), (-42, 47, papel("barril", face="floor", facing="north")), (-41, 47, papel("cesto", face="floor", facing="north", look=3)),
                    (-38, 45, papel("banco", facing="south", part="single")), (-37, 45, papel("banco", facing="south", part="single"))):
        pousar(o, x, y + 1, z, s)
    o.vida("o cais", -43, y + 1, 46, "passar", "quem chega de barco", "uma rede largada de qualquer jeito: o dono ouviu o sino e subiu correndo", (-45, y + 1, 45))


def arraial(o: Obra):
    """Na cabeça da ponte, quem vive da abadia: a oleira queima os potes que sobem vazios e descem cheios, o calafate conserta o barco de quem veio pela água, e o
    poço é de água comum, para quem não pode subir. As casas são as de estudo, inteiras, com quem mora nelas."""
    aqui = Path(__file__).parent
    carimbar(o, obra_pronta(aqui / "olaria_do_gargalo.py", "palha"), 90, (30, CHAO + 1, 93))
    carimbar(o, obra_pronta(aqui / "casa_do_calafate.py", "breu"), 180, (-32, CHAO + 1, 93))
    carimbar(o, obra_pronta(aqui / "poco_da_granja.py"), 0, (-13, CHAO + 1, 88))
    for x in range(-18, 0):                                                          # o largo do poço, pisado
        for z in range(82, 98):
            d = math.hypot((x + 9) / 1.25, z - 90) + 1.6 * (o.ruido("largo", x, z, 3) - 0.5)
            if d < 6.2 and o.g(x, z) == CHAO and not o.cheio(x, CHAO + 1, z) and (x, CHAO, z) not in o.b:
                k = o.ruido("trilha_tom", x, z, 2.6)
                o.por(x, CHAO, z, S("dirt_path" if k < 0.55 else "coarse_dirt" if k < 0.72 else "gravel"))
    for x, z in ((-5, 78), (6, 88), (-6, 99), (5, 109)):                             # os postes da estrada
        if not o.cheio(x, CHAO + 1, z):
            o.por(x, CHAO + 1, z, S("cobblestone_wall"))
            for y in (2, 3):
                o.por(x, CHAO + y, z, S("dark_oak_fence", waterlogged=False))
            o.por(x, CHAO + 4, z, S("lantern", hanging=False, waterlogged=False))


def fio_solto(o: Obra, cor: dict, rampa, graus: float):
    """O canal transborda por uma bica e o fio cai por fora da rampa até uma poça no pé da torre, que escorre para o lago."""
    a = math.radians(graus)
    ux, uz = math.cos(a), math.sin(a)
    rt = lambda x, z: (x * ux + z * uz, x * uz - z * ux)
    canal = [(abs(rt(x, z)[1]), -y, x, z) for x, z, y in rampa.canal if rt(x, z)[0] > 0 and abs(rt(x, z)[1]) < 1.2]
    yc = max(-c[1] for c in canal)
    volta = lambda r0, r1, larg: [(x, z) for x in range(-50, 51) for z in range(-50, 51) if r0 <= rt(x, z)[0] <= r1 and abs(rt(x, z)[1]) <= larg]
    dentro, lados = set(volta(30.0, 34.6, 0.75)), set(volta(31.6, 34.6, 1.9))
    for x, z in lados - dentro:
        o.por(x, yc, z, S(cheio(cor["claro"])))
        o.por(x, yc - 1, z, S(cheio(cor["claro"])), so_vazio=True)
    for x, z in dentro:
        if rt(x, z)[0] > 31.2:
            o.por(x, yc - 1, z, S(cheio(cor["claro"])))
            for y in range(yc, yc + 3):
                o.tirar(x, y, z)
            o.por(x, yc, z, S("water", level=0))
    cai = {(x + i, z + j) for x, z in dentro for i, j in DIRS.values() if (x + i, z + j) not in dentro | lados and rt(x + i, z + j)[0] > 34.2}
    for x, z in cai:
        queda(o, x, z, yc, 0)
    cx, cz = 36.4 * ux, 36.4 * uz                                                    # a poça
    for x in range(-50, 51):
        for z in range(-50, 51):
            d = math.hypot(x - cx, z - cz) + 0.9 * (o.ruido("poca", x, z, 2.5) - 0.5)
            r, t = rt(x, z)
            if r < 33.2 or d > 4.4 and not (36 < r < 48 and abs(t) <= 1.0):
                continue
            g = o.g(x, z)
            if d <= 3.0:
                for y in range(min(g, -3), -1):
                    o.por(x, y, z, S("stone"), so_vazio=True)
                for y in range(0, 3):
                    if (x, z) not in cai:
                        o.tirar(x, y, z)
                o.por(x, -1, z, S("water", level=0))
                o.chao[x, z] = -2
            elif d <= 4.4 and not (abs(t) <= 1.0 and r > 36):
                alto = -1 if o.acaso("beira", x, z) < 0.55 else 0
                for y in range(min(g, -3), alto + 1):
                    o.por(x, y, z, S("mossy_cobblestone" if o.acaso("limo", x, y, z) < 0.4 else "andesite"), so_vazio=True)
                o.chao[x, z] = max(g, alto)
            elif g > LAGO:
                yy = min(-1, g)
                for y in range(yy + 1, yy + 4):
                    o.tirar(x, y, z)
                o.por(x, yy, z, S("water", level=0))
                o.chao[x, z] = yy - 1


def casa_da_galeria(o: Obra, tel: Telhado, v, rot: int, nome: str, cor: dict):
    """Uma das quatro casas que saem da galeria e se debruçam sobre o vazio. Feita olhando para o sul e girada."""
    G, F = GALERIA, FRENTE
    m, pano, claro = cor["viga_f"], S(cor["pano"]), S(cheio(cor["claro"]))

    def por(x, y, z, s, so_vazio=False):
        a, b = girar(x, z, rot)
        o.por(a, y, b, girar_estado(s, rot), so_vazio=so_vazio)
    viga = lambda eixo: S(cor["viga"], axis=eixo)
    topo = lambda x, z: tel.fundo.get(girar(x, z, rot), 0)
    for z in range(20, F + 1):                                                       # o assoalho que passa da cornija
        for x in range(-5, 6):
            por(x, G, z, S("stripped_dark_oak_log", axis="z") if x in (-4, 0, 4) else S("spruce_planks") if (z - x // 2) % 5 == 0 else S(cheio(cor["escuro"])))
    for x in (-5, -2, 2, 5):                                                         # as mãos-francesas
        por(x, G - 1, F, S(f"{m}_stairs", facing="north", half="top", shape="straight", waterlogged=False))
        por(x, G - 1, F - 1, viga("z"))
        if nome in ("oeste", "norte"):
            por(x, G - 2, F - 1, S(f"{m}_stairs", facing="north", half="top", shape="straight", waterlogged=False))
            por(x, G - 2, F - 2, viga("z"))
            por(x, G - 3, F - 2, S(f"{m}_stairs", facing="north", half="top", shape="straight", waterlogged=False))
            por(x, G - 1, F - 2, viga("z"))
    esteios = {(-5, F), (5, F), (-2, F), (2, F), (-5, 27), (5, 27), (-5, 22), (5, 22)}
    for z in range(20, F + 1):
        for x in range(-5, 6):
            borda = abs(x) == 5 or z == F
            if not borda:
                continue
            for y in range(G + 1, topo(x, z)):
                k = y - G
                if (x, z) in esteios:
                    s = viga("y")
                elif k in (6, 11):
                    s = viga("x" if z == F else "z")
                elif abs(x) == 5 and z in (24, 25) and k <= 3:                       # a passagem da galeria
                    s = S("air")
                elif k == 1 or k == 2 and z != F:
                    s = claro
                elif z == F and 2 <= k <= 4 and abs(x) in (0, 1, 3, 4) or z == F and k in (8, 9) and abs(x) in (0, 1, 3, 4) or z == 29 and k in (3, 4, 8, 9) or z == 30 and k in (3, 4, 8, 9):
                    s = S("glass_pane")
                elif z == F and 13 <= k and math.hypot(x, k - 14.0) <= 2.3:            # o olho da empena
                    s = S("orange_stained_glass" if math.hypot(x, k - 14.0) > 1.2 else "yellow_stained_glass")
                elif z == F and 12 <= k and math.hypot(x, k - 14.0) <= 3.3:
                    s = S(cheio(cor["fino"]))
                else:
                    s = pano
                por(x, y, z, s)
    por(0, G + 14, F - 1, S("light", level=15, waterlogged=False), so_vazio=True)
    for x in (-3, 3):                                                                # a casa acesa: um castiçal atrás de cada janela, e um lampião no alto
        por(x, G + 1, F - 1, S("dark_oak_fence", waterlogged=False), so_vazio=True)
        por(x, G + 2, F - 1, S("lantern", hanging=False, waterlogged=False), so_vazio=True)
    alto_ = topo(0, F - 2)
    for y in range(G + 9, alto_):
        por(0, y, F - 2, S("chain", axis="y", waterlogged=False), so_vazio=True)
    por(0, G + 8, F - 2, S("lantern", hanging=True, waterlogged=False), so_vazio=True)
    for x in (-3, 3):                                                                # a floreira debaixo da janela
        por(x, G + 7, F + 1, S(f"{m}_stairs", facing="north", half="top", shape="straight", waterlogged=False))
    for x in (-4, 4, -1, 1):
        por(x, G + 1, F + 1, S(f"{m}_stairs", facing="north", half="top", shape="straight", waterlogged=False))


def cascata(o: Obra, cor: dict, sobe, rampa):
    """O que transborda da bacia cai no telhado, corre por uma calha de pedra no lugar da nervura e despenca no canal da rampa."""
    a = math.radians(CASCATA)
    ux, uz = math.cos(a), math.sin(a)
    claro, fino = cor["claro"], cor["fino"]
    calha, muro = {}, {}
    for x in range(-34, 1):
        for z in range(0, 34):
            r, t = x * ux + z * uz, x * uz - z * ux
            if 18.0 <= r <= 28.6 and abs(t) <= 2.6:
                y = math.floor(sobe(max(r, 19.0)) + 0.3)
                (calha if abs(t) <= 1.5 else muro)[x, z] = y
    for x, z in muro:                                                                # a mureta acompanha o degrau de cima da calha: senão a água pula por ela
        muro[x, z] = max([muro[x, z]] + [calha[c] for i in (-1, 0, 1) for j in (-1, 0, 1) if (c := (x + i, z + j)) in calha])
    for (x, z), y in {**calha, **muro}.items():
        for yy in range(y - 4, y + 1):
            o.por(x, yy, z, S(cheio(claro)))
        for yy in range(y + 1, y + 5):
            o.tirar(x, yy, z)
    for (x, z), y in muro.items():
        o.por(x, y + 1, z, S(cheio(claro)))
        o.por(x, y + 2, z, S(f"{fino}_slab", type="bottom", waterlogged=False))
    for (x, z), y in calha.items():
        o.por(x, y + 1, z, S("water", level=0))
    boca = [c for c in calha if any((c[0] + i, c[1] + j) not in calha and (c[0] + i, c[1] + j) not in muro and math.hypot(c[0] + i, c[1] + j) > 28 for i, j in DIRS.values())]
    fios = {(x + i, z + j) for x, z in boca for i, j in DIRS.values() if (x + i, z + j) not in calha and (x + i, z + j) not in muro and math.hypot(x + i, z + j) > 28}
    for x, z in fios:
        o.por(x, calha[boca[0]] + 1, z, S("water", level=1))
        queda(o, x, z, calha[boca[0]], GALERIA + 1)
    for x in range(-34, 1):                                                          # a concha que recebe a queda e enche a cabeça do canal
        for z in range(0, 34):
            r, t = x * ux + z * uz, x * uz - z * ux
            if 27.0 <= r <= 33.2 and abs(t) <= 4.2:
                beira = r > 32.2 or abs(t) > 3.2 or r < 28.2
                o.por(x, GALERIA, z, S(cheio(claro)))
                if beira and not (t > 3.2 and r > 30):
                    o.por(x, GALERIA + 1, z, S(cheio(fino)))
                elif not beira:
                    o.por(x, GALERIA, z, S("water", level=0))
                    o.por(x, GALERIA - 1, z, S(cheio(claro)))
    for x in range(-24, 1):                                                          # a bica na borda da bacia, e a queda dela até o telhado
        for z in range(0, 24):
            r, t = x * ux + z * uz, x * uz - z * ux
            if 12.6 <= r <= 19.4 and abs(t) <= 2.4:
                o.por(x, BACIA, z, S(cheio(claro)))
                for y in range(BACIA + 1, BACIA + 6):
                    o.tirar(x, y, z)
                if abs(t) > 1.4:
                    o.por(x, BACIA + 1, z, S(cheio(cor["labio"])))
                    o.por(x, BACIA + 2, z, S(f"{cor['labio']}_slab", type="bottom", waterlogged=False))
                else:
                    o.por(x, BACIA + 1, z, S("water", level=0))
            elif 19.4 < r <= 20.5 and abs(t) <= 1.4:
                for y in range(BACIA - 3, BACIA + 2):
                    if o.cheio(x, y, z):
                        o.tirar(x, y, z)
                queda(o, x, z, BACIA + 1, calha.get((x, z), 52) + 2)


# ================================================================== o pé

def telhadinho(o: Obra, nome, x0, x1, z0, z1, beiral, eixo, perfil_, telha, forro, contorno, fora=()):
    tel = Telhado()
    tel.volume(nome, x0, x1, z0, z1, beiral, eixo=eixo, perfil=perfil_, telha=telha, forro=forro, pontas=True)
    if fora:
        tel.excluir(fora)
    tel.assentar(o, contorno=contorno, onde=("empena", "cumeeira"))
    return tel


def portal(o: Obra, cor: dict):
    """A porta dos peregrinos: um corpo de pedra com empena alta, e a gota em vitral no meio dela."""
    claro, fino, escuro = cor["claro"], cor["fino"], cor["escuro"]
    C, N, zf = S(cheio(claro)), S(cheio(fino)), 36
    vao = arco(6.0, 6.0, 4.4, 0.35)
    for z in range(23, zf + 1):
        for x in range(-7, 8):
            for y in range(0, 15):
                dentro = y > 0 and vao(x, y) < 0
                if abs(x) > 6 and not (z >= zf - 2 or z in (29, 30)) or math.hypot(x, z) < RAIO - 1.6:
                    continue
                if dentro:
                    o.tirar(x, y, z)
                elif y == 0 and abs(x) <= 5 or abs(x) >= 5 or y > 6 or z == zf:
                    o.por(x, y, z, N if z == zf and 0 <= vao(x, y) < 1.1 and y > 0 else C)
    fora = {(x, z) for x in range(-9, 10) for z in range(20, 40) if math.hypot(x, z) < RAIO + 0.4}
    tel = telhadinho(o, "portal", -8, 8, 25, zf + 2, 13, "z", [2, 3, 3, 4, 3], cor["telha"], S(cheio(escuro)), None, fora)
    gota = {0: 0.6, 1: 1.6, 2: 1.9, 3: 1.5, 4: 0.8, 5: 0.3}
    tel.empena(o, "z", zf, -6, 6, 14, lambda x, y, z: S("light_blue_stained_glass") if 0 <= y - 15 <= 5 and abs(x) <= gota[y - 15]
               else N if -1 <= y - 15 <= 6 and abs(x) <= gota.get(y - 15, 0.4) + 1.1 else C)
    o.por(0, 17, zf - 1, S("light", level=15, waterlogged=False), so_vazio=True)
    for x in (-7, 7):                                                                # os dois contrafortes da frente, com pináculo
        for z in (zf - 1, zf, zf + 1):
            fora_ = x + (1 if x > 0 else -1)
            for y in range(0, 17):
                o.por(x, y, z, S(cheio(cor["labio"])) if y == 9 else C)
                if y < 9:
                    o.por(fora_, y, z, C)
            o.por(fora_, 9, z, S(f"{claro}_stairs", facing="west" if x > 0 else "east", half="bottom", shape="straight", waterlogged=False))
        for z in (zf - 1, zf, zf + 1):
            o.por(x, 17, z, S(f"{cor['labio']}_slab", type="bottom", waterlogged=False))
        for y in range(17, 20):
            o.por(x, y, zf, N)
        o.por(x, 20, zf, S("lightning_rod", facing="up", powered=False, waterlogged=False))
        dx = x + (-2 if x > 0 else 2)                                                # a coluna da ogiva, com a lanterna na frente
        o.por(dx, 0, zf + 1, C)
        for y in range(1, 8):
            o.por(dx, y, zf + 1, S("quartz_pillar", axis="y") if 1 < y < 7 else N)
        o.por(dx, 8, zf + 1, S("quartz_stairs", facing="north", half="top", shape="straight", waterlogged=False))
        o.por(dx, 5, zf + 2, papel("lanterna_parede", face="wall", facing="south"))
    for x in range(-6, 7):                                                           # a cornija debaixo da empena, em dentes
        o.por(x, 12, zf + 1, S(cheio(cor["labio"])) if x % 2 == 0 else S(f"{claro}_stairs", facing="north", half="top", shape="straight", waterlogged=False))
    for z in range(18, 27):                                                          # a passagem pela parede da torre
        for x in range(-2, 3):
            o.por(x, 0, z, C)
            for y in range(1, 10):
                if abs(x) <= 2 and y <= 7 or abs(x) <= 1 and y == 8 or x == 0:
                    o.tirar(x, y, z)
                elif o.cheio(x, y, z):
                    o.por(x, y, z, C)
    portao(Canto(o, 0, 1, 23, "south"), 2, 6, 6, fino, cor["labio"], madeira=escuro)
    corredor(o, cor, vao, zf)
    for x in range(-4, 5):
        for z, y in ((zf + 1, 0),):
            o.por(x, y, z, S(f"{claro}_stairs", facing="north", half="bottom", shape="straight", waterlogged=False))
            o.por(x, -1, z, C)
    for z in (26, 33):
        for y in range(7, 12):
            o.por(0, y, z, S("chain", axis="y", waterlogged=False), so_vazio=True)
        o.por(0, 6, z, S("lantern", hanging=True, waterlogged=False), so_vazio=True)


def corredor(o: Obra, cor: dict, vao, zf):
    """Por dentro do portal: nichos com o que os peregrinos deixaram, costelas na ogiva, e a faixa vermelha no piso."""
    claro, fino = cor["claro"], cor["fino"]

    def no_nicho(c, u, k):
        if k % 2 == 0:
            vela(c, u, 2, -1, 1 + k % 4)
        else:
            c.bloco(u, 2, -1, "decorated_pot", "frente", cracked=False, waterlogged=False)
    eixos = set()
    for c in (Canto(o, -4, 1, zf - 1, "east"), Canto(o, 4, 1, zf - 11, "west")):
        for u in parede_de_nichos(c, 11, 5, claro, fino, cor["escuro"], friso=cor["labio"], passo=3, dentro=no_nicho, arco_de=claro):
            eixos.add(c.em(u)[2])
    for z in sorted(eixos):                                                          # a costela acompanha a ogiva de parede a parede
        for x in range(-5, 6):
            for y in range(5, 13):
                if -1.05 < vao(x, y) < 0:
                    o.por(x, y, z, S(cheio(fino)))
    campo, faixa = manchas(o, "corredor", {"smooth_sandstone": 3, "cut_sandstone": 3, "sandstone": 2}, 2.4), manchas(o, "faixa", {"polished_granite": 7, "granite": 2, "mud_brick": 1}, 2.2)
    piso_em_faixas(o, {(x, z) for x in range(-4, 5) for z in range(24, zf + 1)} | {(x, z) for x in range(-2, 3) for z in range(19, 24)}, 0, campo, fino, faixa, lambda x, z: abs(x) <= 1)
    for z in (28, 32):
        c = Canto(o, -4, 1, z, "east")
        c.papel(0, 0, 0, "banco", part="single")
        c.papel(1, 0, 0, "banco", part="single")
    for c in (Canto(o, 4, 1, 31, "west"), Canto(o, 4, 1, 27, "west")):
        c.papel(0, 0, 0, "cesto", face="floor", look="fundo")
        c.bloco(1, 0, 0, "decorated_pot", "frente", cracked=False, waterlogged=False)
    o.vida("o portal dos peregrinos", 0, 1, 30, "passar", "quem chega, e lava o pé antes de entrar", "os potes dos nichos: cada um veio cheio da água do rio de alguém", (4, 1, 28))


def calcada(o: Obra):
    """O piso de fora: pedra clara dos lados, e a faixa vermelha da nave, que sai pela porta e vai até a margem."""
    clara = manchas(o, "placas", {"sandstone": 5, "smooth_sandstone": 4, "cut_sandstone": 2}, 3.2)
    faixa = manchas(o, "faixa", {"polished_granite": 7, "granite": 2, "mud_brick": 1}, 2.2)
    return lambda x, z: faixa(x, z) if abs(x) <= 1 and z > 30 else clara(x, z)


def passarela(o: Obra, cor: dict):
    """A chegada por cima do lago: arcos baixos, piso de placas grandes, e um poste de luz em cada pilar."""
    claro, fino = cor["claro"], cor["fino"]
    placas = calcada(o)
    pilares = (44, 52, 60, 68)
    alto = lambda z: 0.0 if z < 46 else max(-5.0, -round(2 * (z - 46) * 5 / 21) / 2)
    for z in range(38, 72):
        h = alto(z)
        for x in range(-5, 6):
            topo = math.ceil(h) - 1
            u = min(abs(z - p) for p in pilares)
            leito = o.chao_teste.get((x, z), CHAO)
            baixo = leito if u <= 1 or z < 44 else topo - 1 - round(1.5 * (u / 4) ** 2 * -1 + 1.5)
            if z > 66 and abs(x) == 5:
                continue
            for y in range(min(baixo, topo), topo + 1):
                o.por(x, y, z, S(cheio(placas(x, z) if y == topo and abs(x) < 5 else claro)))
            o.chao[x, z] = max(o.g(x, z), topo) if topo >= leito else o.g(x, z)
            if abs(x) < 5:
                if h % 1:
                    o.por(x, topo, z, S(f"{placas(x, z)}_slab", type="bottom", waterlogged=False))
                for y in range(topo + 1, topo + 4):
                    o.tirar(x, y, z)
            else:
                o.por(x, topo + 1, z, S(cheio(claro)) if u <= 1 else S(f"{fino}_slab", type="bottom", waterlogged=False))
                if u == 0:
                    for y in range(topo + 2, topo + 4):
                        o.por(x, y, z, S(cheio(fino)))
                    o.por(x, topo + 4, z, S("lantern", hanging=False, waterlogged=False))
                if z < 67:
                    lado = 1 if x > 0 else -1
                    o.por(x, topo, z, S(cheio(cor["labio"])))                        # a beira de cobre, que continua a da cornija da torre
                    if u > 1 and baixo > leito:
                        o.por(x, baixo, z, S(cheio(fino)))                           # a aduela clara do arco
                    if u <= 1 and z >= 44:                                           # o talha-mar: o pilar sai da parede e afina para cima
                        for fora, alto_ in ((1, topo - 1), (2, min(topo - 1, LAGO + 2)))[:2 if u == 0 else 1]:
                            for y in range(leito, alto_):
                                o.por(x + lado * fora, y, z, S(cheio(claro)))
                            o.por(x + lado * fora, alto_, z, S(f"{claro}_stairs", facing="west" if lado > 0 else "east", half="bottom", shape="straight", waterlogged=False))
    for z in range(60, 114):                                                         # a trilha de quem chega: nasce na grama e vira calçada
        meio, larga = 1.6 * math.sin((z - 72) / 6.5) * min(1.0, max(0.0, (z - 72) / 8)), 4.4 if z < 72 else max(1.9, 2.9 - 0.08 * (z - 72))
        for x in range(-7, 8):
            d = abs(x - meio) + (2.0 * (o.ruido("trilha", x, z, 1.7) - 0.5) if z >= 72 else 0)
            if d > larga + 1.5 or z < 72 and abs(x) > 4:
                continue
            piso = max(-6, math.ceil(alto(min(z, 71))) - 1)
            for y in range(piso + 1, max(o.g(x, z), piso) + 1):                      # o morrinho que ficava no meio do caminho
                o.terreno.pop((x, y, z), None)
                o.tirar(x, y, z)
            if o.g(x, z) > piso:
                o.chao[x, z] = piso
            if z >= 72 and d <= larga:
                k = o.ruido("trilha_tom", x, z, 2.6)
                o.por(x, piso, z, S("dirt_path" if k < 0.55 else "coarse_dirt" if k < 0.72 else "gravel"))
            elif not o.cheio(x, piso, z) or (x, piso, z) not in o.b:
                o.por(x, piso, z, S("grass_block", snowy=False) if z >= 72 else S(cheio(placas(x, z))))
    pe_de_pedra(o, [(x, z) for x in range(-8, 9) for z in range(38, 70)], claro)


def pe_de_pedra(o: Obra, cols, claro):
    """A cantaria não nasce lisa da água: as primeiras fiadas são a pedra da ilha, até uma altura que varia."""
    pedra = manchas(o, "pe_de_pedra", {"stone": 4, "andesite": 4, "mossy_cobblestone": 3, "tuff": 2}, 2.6)
    for x, z in cols:
        for y in range(LAGO - 4, LAGO + 1 + round(3.2 * o.ruido("fiada", x, z, 3.0))):
            s = o.b.get((x, y, z))
            if s is not None and s.name == S(cheio(claro)).name and o.cheio(x, y + 1, z):   # o degrau e o piso ficam lisos
                o.por(x, y, z, S(pedra(x + 0.5 * y, z)))


def casinha(o: Obra, x0, x1, z0, z1, y, alto, telha, cor, eixo, porta, passo=3, perfil_=(3,), vidro="glass_pane"):
    """Casa pequena de esteio e reboco: pé de pedra, janelas entre os esteios, empena cheia. porta: (x, z, lado)."""
    escuro, pano = cor["escuro"], papel("reboco")
    viga = lambda e: S("stripped_spruce_log", axis=e)
    tel = telhadinho(o, f"casa_{x0}", x0 - 2, x1 + 2, z0 - 2, z1 + 2, y + alto, eixo, list(perfil_), telha, S(cheio(escuro)), None)
    for x in range(x0, x1 + 1):
        for z in range(z0, z1 + 1):
            o.por(x, y, z, S("spruce_planks"))
            b = (x in (x0, x1)) + (z in (z0, z1))
            if not b:
                for yy in range(y + 1, y + alto):                                     # a ilha não entra em casa
                    o.terreno.pop((x, yy, z), None)
                    o.tirar(x, yy, z)
                o.chao[x, z] = y
                continue
            k = (z - z0) if x in (x0, x1) else (x - x0)
            comp = (z1 - z0) if x in (x0, x1) else (x1 - x0)
            for yy in range(y + 1, max(tel.fundo.get((x, z), 0), y + 2)):
                h = yy - y
                if b == 2 or k % passo == 0 and comp - k >= passo or k == comp:
                    s = viga("y")
                elif h == alto or h > alto and (h - alto) % 4 == 0:
                    s = viga("z" if x in (x0, x1) else "x")
                elif h == 1:
                    s = S("cobblestone" if o.ruido("pe_casa", x, z, 2.5) > 0.4 else "mossy_cobblestone")
                elif h in (2, 3) and 0 < k % passo or h in (alto + 2, alto + 3) and abs(k - comp / 2) <= 1:
                    s = S(vidro)
                else:
                    s = pano
                o.por(x, yy, z, s)
    px, pz, lado = porta
    for h, half in ((1, "lower"), (2, "upper")):
        o.por(px, y + h, pz, S("spruce_door", facing=OPOSTO[lado], half=half, hinge="left", open=False, powered=False))
    o.por(px, y + 3, pz, viga("z" if lado in ("east", "west") else "x"))
    dx, dz = {"north": (0, -1), "south": (0, 1), "west": (-1, 0), "east": (1, 0)}[lado]
    for s in (1, -1):
        atras = o.b.get((px + s * dz, y + 3, pz + s * dx))
        if atras is not None and "glass" not in atras.name:
            o.por(px + dx + s * dz, y + 3, pz + dz + s * dx, papel("lanterna_parede", face="wall", facing=lado), so_vazio=True)
            break
    cx, cz = (x0 + x1) // 2, (z0 + z1) // 2
    for x, z in ((cx - 2, cz), (cx + 2, cz)):
        o.por(x, y + alto + 1, z, S("lantern", hanging=True, waterlogged=False)) if o.cheio(x, y + alto + 2, z) else None
    return tel


def moinho(o: Obra, cor: dict, rampa):
    """O canal solta uma bica no ar; ela passa rente à roda e a faz girar. A casa do moleiro é de palha."""
    claro = cor["claro"]
    xs = (21, 22, 23)
    z0 = max(z for x, z, y in rampa.canal if x == 22 and z > 15)
    yw = max(y for x, z, y in rampa.canal if (x, z) == (22, z0))
    for z in range(z0, 27):                                                          # a calha
        for x in (20, *xs, 24):
            o.por(x, yw - 1, z, S(cheio(cor["escuro"])))
            if x in xs:
                for y in (yw + 1, yw + 2):
                    o.tirar(x, y, z)
                o.por(x, yw, z, S("water", level=0))
            elif math.hypot(x, z) > 32.6:
                o.por(x, yw, z, S(cheio(cor["escuro"])))
    for x in xs:
        queda(o, x, 27, yw, LAGO + 1)
    for x in (20, 24):                                                               # os esteios da calha
        for y in range(o.g(x, 26), yw - 1):
            o.por(x, y, 26, S("stripped_spruce_log", axis="y"))
    for x in range(19, 26):                                                          # o rego onde a roda gira
        for z in range(25, 50):
            dentro = 20 <= x <= 24 and z > 25
            for y in range(LAGO + 1, 1):
                if dentro and (x, y, z) in o.b and o.b[x, y, z].name != "minecraft:water" and not (x in (20, 24) and z == 26):
                    o.tirar(x, y, z)
            if dentro and not (x in (20, 24) and z == 26):
                for y in range(LAGO - 2, LAGO + 1):
                    o.por(x, y, z, S("water", level=0))
                o.por(x, LAGO - 3, z, S("gravel"))
                o.chao[x, z] = LAGO - 3
    cy, cz = 1, 36
    for y in range(cy - 9, cy + 10):
        for z in range(cz - 9, cz + 10):
            r, a = math.hypot(y - cy, z - cz), math.atan2(y - cy, z - cz)
            k = (a / (math.pi / 8)) % 1.0
            no_raio = min(k, 1 - k) * r * math.pi / 8
            oitavo = math.pi / 4                                                      # o raio em diagonal anda em degrau: a tábua tem de tocar na de cima
            do_raio = abs(math.sin(a - round(a / oitavo) * oitavo)) * r <= 0.72
            for x in xs:
                if abs(r - 6.6) <= 0.62 and x != 22 or r <= 1.4:
                    o.por(x, y, z, S("spruce_planks"))
                elif r < 6.6 and do_raio and x != 22:
                    o.por(x, y, z, S("stripped_spruce_log", axis="x"))
                elif 5.9 < r <= 8.0 and no_raio <= 0.5:
                    o.por(x, y, z, S("dark_oak_planks"))
    for x in range(20, 28):
        o.por(x, cy, cz, S("stripped_dark_oak_log", axis="x"))
    casinha(o, 26, 36, 31, 42, -3, 6, "oldstories:kingdom_thatch", cor, "z", (31, 42, "south"))
    for y in range(-3, 1):                                                           # o mancal da ponta de fora do eixo
        o.por(20, y, cz, S("stripped_spruce_log", axis="y"))
    for y in range(LAGO - 2, -3):
        o.por(20, y, cz, S("stripped_spruce_log", axis="y"))
    with o.em("moinho"):
        deposito(Canto(o, 35, -2, 32, "west"), larg=4, fundo=3, alto=2)               # o trigo que espera a vez
        bancada(Canto(o, 27, -2, 41, "east"), ("crafting_table", "barril", "cesto"))
        pousar(o, 28, -2, 36, papel("amolar", facing="east"))                          # a mó, na ponta do eixo da roda
        mesa_posta(Canto(o, 35, -2, 41, "north"), larg=2, n=1, bancos=("frente",))
        cama_dele = enxergas(Canto(o, 27, -2, 34, "east"), quantas=1, rolo=False)
        pousar(o, 31, -2, 39, papel("cesto", face="floor", facing="north", look="ervas"))
        lustre(o, 31, 1, 37, braco=1)
    o.vida("o moinho da gota", 31, -2, 37, "trabalhar", "o moleiro, que mora em cima do próprio barulho", "a enxerga ao lado da mó: ele só dorme quando a roda para", (28, -2, 34))
    o.falta("mó de moinho", 30, -2, 36, "a pedra de moer do moinho: o rebolo faz as vezes dela")


def hospedaria(o: Obra, cor: dict):
    """Onde dorme quem chegou tarde: telhado de musgo, chaminé acesa, a porta para a torre."""
    casinha(o, -54, -41, -13, -4, -3, 5, "oldstories:moss_roof", cor, "x", (-41, -8, "east"))
    casinha(o, -52, -45, -3, 4, -3, 4, "oldstories:moss_roof", cor, "z", (-45, 1, "east"))
    for y in range(-2, 2):                                                           # as duas casas se falam
        for x in (-49, -48):
            for z in (-4, -3):
                o.por(x, y, z, S("air") if y < 1 else S("stripped_spruce_log", axis="x"))
    for x in (-51, -50):                                                             # a chaminé
        for z in (-14, -15):
            for y in range(o.g(x, z) + 1, 13):
                o.por(x, y, z, S("cobblestone" if o.acaso("chamine", x, y, z) < 0.7 else "mossy_cobblestone"))
            o.por(x, 13, z, S("campfire", lit=True, facing="south", signal_fire=False, waterlogged=False))
    with o.em("hospedaria"):
        lareira(Canto(o, -52, -2, -12, "south"), pedra="cobblestone", alto=5)
        cama(Canto(o, -53, -2, -6, "east"), "red", tapete="brown")
        cama(Canto(o, -53, -2, -9, "east"), "red", arca=False, luz=False)
        mesa_posta(Canto(o, -47, -2, -12, "south"), larg=4, n=1)
        deposito(Canto(o, -42, -2, -5, "north"), larg=3, fundo=2, alto=1)
        pousar(o, -49, -2, -10, papel("banqueta", facing="north"))
        tapete(o, -50, -9, -47, -7, -2, "red", "brown")
        lustre(o, -46, 1, -8, braco=1)
        # o quarto de quem cuida da casa
        cama(Canto(o, -51, -2, 3, "north"), "green")
        bancada(Canto(o, -46, -2, -1, "west"), ("barril", "cesto"))
        pousar(o, -51, -2, -1, S("bookshelf"))
        pousar(o, -50, -2, -2, papel("barril", face="floor", facing="east"))
        pousar(o, -48, -2, 2, papel("banqueta", facing="east"))
        pousar(o, -47, -2, 3, papel("mesa", facing="north", part="single"))
        vela(Canto(o, -47, -2, 3, "north"), 0, 1, 0, 1)
    o.vida("a hospedaria", -47, -2, -8, "dormir", "quem chegou tarde demais para subir", "a banqueta virada para o fogo, e nenhuma bota do lado: o último hóspede subiu descalço", (-49, -2, -10))
    o.vida("o quarto do hospedeiro", -49, -2, 1, "dormir", "o hospedeiro, que nunca subiu a rampa", "a vela na mesa, acesa de dia: daqui não se vê a torre", (-47, -1, 3))
    for x in range(-44, -38):                                                        # o quintal entre as duas casas, calçado
        for z in range(-16, 4):
            g = o.g(x, z)
            if g <= -3 and not o.cheio(x, g + 1, z) and (x, g, z) in o.rochedo:
                o.por(x, g, z, S("cobblestone" if o.ruido("quintal", x, z, 2.2) > 0.45 else "mossy_cobblestone"))
    for z in range(-10, -5):                                                         # o caminho até a torre
        for x in range(-40, -32):
            g = o.g(x, z)
            o.por(x, g, z, S("sandstone" if o.ruido("caminho", x, z, 2.5) > 0.4 else "gravel"))
            for y in (g + 1, g + 2, g + 3):
                if math.hypot(x, z) > 33.6:
                    o.tirar(x, y, z)


def saida_do_canal(o: Obra, cor: dict):
    """No pé da rampa o canal acaba num rego aberto na pedra, e a água cai no lago."""
    a = math.radians(114)
    ux, uz = math.cos(a), math.sin(a)
    caiu = False
    cels = {}
    for x in range(-30, 1):
        for z in range(20, 52):
            r, t = x * ux + z * uz, x * uz - z * ux
            if 29.8 <= r <= 47 and abs(t) <= 2.4:
                cels[x, z] = (r, t)
    for (x, z), (r, t) in cels.items():
        g = o.g(x, z)
        for y in range(0, 3):
            if r > 33.5 or abs(t) <= 1.4:
                o.tirar(x, y, z)
        if abs(t) > 1.4:
            if g >= -2:
                o.por(x, 0, z, S(cheio(cor["claro"])))
                o.por(x, -1, z, S(cheio(cor["claro"])))
        elif g >= -1:
            o.por(x, -1, z, S("water", level=0))
            o.por(x, -2, z, S(cheio(cor["claro"])))
        elif g > LAGO:
            for y in range(LAGO + 1, g + 1):
                o.tirar(x, y, z)
            o.por(x, LAGO, z, S("water", level=0))
            o.chao[x, z] = LAGO - 1


# ================================================================== dentro

def forrar(o: Obra, cor: dict, y0: int, y1: int, r0: float, r1: float, esteios: int, travessas=()):
    """Por dentro a parede é de reboco claro entre esteios: só troca a madeira escura que o ar de dentro toca."""
    fundo, pano, meio = S(cor["fundo"], axis="y"), S(cor["pano"]), 2 * math.pi / esteios
    for x in range(-math.ceil(r1), math.ceil(r1) + 1):
        for z in range(-math.ceil(r1), math.ceil(r1) + 1):
            r = math.hypot(x, z)
            if not r0 <= r <= r1:
                continue
            dentro = [(x + i, z + j) for i, j in DIRS.values() if math.hypot(x + i, z + j) < r]
            k = (math.atan2(z, x) / meio) % 1.0
            for y in range(y0, y1 + 1):
                if o.b.get((x, y, z)) == fundo and any(not o.cheio(a, y, b) for a, b in dentro):
                    if min(k, 1 - k) * meio * r > 0.8 and y not in travessas:
                        o.por(x, y, z, pano)


def abobada(o: Obra, cor: dict, curva, y0: int, y1: int, n: int = 8):
    """O céu do salão: uma casca por baixo do madeiramento. O reboco sobe, vira água, e lá em cima tem luz."""
    dentro = lambda x, y, z: y < y1 and math.hypot(x, z) < curva(y)
    R = math.ceil(curva(y0)) + 2
    for y in range(y0, y1 + 1):
        for x in range(-R, R + 1):
            for z in range(-R, R + 1):
                if dentro(x, y, z):
                    o.tirar(x, y, z)
                elif (y == y1 and math.hypot(x, z) < 6.6) or math.hypot(x, z) > curva(y) + 4:
                    continue                                                          # o poço da escada fica aberto
                elif any(dentro(x + i, y + j, z + k) for i in (-1, 0, 1) for j in (-1, 0, 1) for k in (-1, 0, 1) if y + j >= y0):
                    a = (math.atan2(z, x) / (2 * math.pi / n)) % 1.0
                    sobe = (y - y0) / (y1 - y0) + 0.34 * (o.ruido("ceu", x + 0.7 * y, z - 0.7 * y, 3.2) - 0.5)
                    if min(a, 1 - a) * 2 * math.pi / n * math.hypot(x, z) < 0.8:
                        s = S("stripped_dark_oak_log", axis="y")
                    elif y == y0:
                        s = S(cheio(cor["labio"]))
                    elif sobe > 0.3 and o.acaso("estrela", x, y, z) < 0.035:
                        s = S("sea_lantern")
                    else:
                        s = S(cor["pano"] if sobe < 0.24 else "prismarine_bricks" if sobe < 0.58 else "dark_prismarine")
                    o.por(x, y, z, s)


def nave(o: Obra, cor: dict):
    """O térreo: o tanque no eixo, doze colunas, a subida colada na parede e a biblioteca no mezanino."""
    claro, fino, escuro = cor["claro"], cor["fino"], cor["escuro"]
    C, N, E = S(cheio(claro)), S(cheio(fino)), S(cheio(escuro))
    R, MEZ = 19.5, 14
    colunas = [(round(13 * math.cos(math.radians(15 + 30 * k))), round(13 * math.sin(math.radians(15 + 30 * k)))) for k in range(12)]
    teto = GALERIA
    passo, giro = GALERIA * 1.0, math.radians(104)
    sub = lambda x, z: 1 + ((math.atan2(z, x) - giro) / (2 * math.pi) % 1.0) * passo       # a altura da escada naquela coluna
    for x in range(-20, 21):
        for z in range(-20, 21):
            r = math.hypot(x, z)
            if r > R:
                continue
            a = math.degrees(math.atan2(z, x)) % 30
            raia = min(a, 30 - a) * math.pi / 180 * r < 0.6
            o.por(x, -1, z, S("stone"))
            o.por(x, 0, z, S("water", level=0) if r <= TANQUE else N if r <= TANQUE + 1.2 or 11.2 < r <= 12.0 else S("polished_granite") if raia and r > TANQUE + 1.2 else C)
            if TANQUE < r <= TANQUE + 1.2:
                o.por(x, 1, z, S(f"{fino}_slab", type="bottom", waterlogged=False))
            if r > OCULO:                                                            # o teto da nave é o piso do salão; a escada sai por ele
                if not (r > 15.9 and sub(x, z) > teto - 3.5):
                    o.por(x, teto, z, E)
            escada = r >= 16.3
            if 12.2 <= r and not (escada and MEZ - 3.8 < sub(x, z) < MEZ + 1.6):
                o.por(x, MEZ, z, E)
    for cx, cz in colunas:
        for y in range(1, teto):
            larg = 1.5 if y <= 2 or y >= teto - 2 or y in (MEZ - 1, MEZ) else 1.0
            for i in range(-1, 2):
                for j in range(-1, 2):
                    if math.hypot(i, j) <= larg:
                        o.por(cx + i, y, cz + j, N)
    for x in range(-15, 16):                                                         # a viga que amarra as colunas, e o parapeito do mezanino
        for z in range(-15, 16):
            r = math.hypot(x, z)
            if 12.3 <= r <= 13.6:
                for y in (MEZ - 1, teto - 1):
                    o.por(x, y, z, E, so_vazio=True)
            if 12.2 <= r <= 13.0:
                None if o.cheio(x, MEZ + 1, z) else o.por(x, MEZ + 1, z, S("dark_oak_fence", waterlogged=False))
            if OCULO < r <= OCULO + 0.9:
                o.por(x, teto + 1, z, S("dark_oak_fence", waterlogged=False), so_vazio=True)
    for x in range(-5, 6):                                                           # a beira do óculo é uma calha: transborda por seis bicas no tanque
        for z in range(-5, 6):
            r, a = math.hypot(x, z), math.degrees(math.atan2(z, x)) % 60
            if OCULO - 2 < r <= OCULO:
                bica = r <= OCULO - 1 and abs(a - 30) < 11
                o.por(x, teto - 1, z, None if bica else E)
                o.por(x, teto, z, None if bica else N if r <= OCULO - 1 else S("water", level=0))
    graus = caracol(o, 0, 0, 16.5, R, 1, teto + 1, escuro, passo=passo, giro=giro)
    corrimao(o, 0, 0, graus, S("dark_oak_log", axis="y"), "dark_oak_fence", lados=("dentro",))
    for x in range(-16, 17):                                                         # o forro: painel de reboco entre as vigas, da calha do óculo até a escada
        for z in range(-16, 17):
            r = math.hypot(x, z)
            if OCULO + 1.2 < r <= 15.9:
                a = math.degrees(math.atan2(z, x)) % 30
                viga_ = min(abs(a - 15), 99) * math.pi / 180 * r < 0.6 or 9.0 < r <= 9.9
                o.por(x, teto - 1, z, S("dark_oak_log", axis="x" if abs(x) > abs(z) else "z") if viga_ else S(cor["pano"]), so_vazio=True)
    for k in range(24):                                                              # a biblioteca: estante entre uma janela e outra
        a = math.radians(7.5 + 15 * k)
        for r in (18.6, 19.3):
            x, z = round(r * math.cos(a)), round(r * math.sin(a))
            if o.cheio(x, MEZ, z) and not MEZ - 4 < sub(x, z) < MEZ + 8 and not o.cheio(x, MEZ + 1, z) and math.hypot(x, z) > 18:
                for y in range(MEZ + 1, MEZ + 5):
                    o.por(x, y, z, S("bookshelf"))
    for k in range(12):                                                              # a luz do corredor: um castiçal atrás de cada coluna; e a da escada, na parede
        a = math.radians(15 + 30 * k)
        for y0, r0 in ((1, 11.0), (MEZ + 1, 15.0)):
            x, z = round(r0 * math.cos(a)), round(r0 * math.sin(a))
            if not any(o.cheio(x, y0 + n, z) for n in range(3)):
                o.por(x, y0, z, N)
                o.por(x, y0 + 1, z, S("lantern", hanging=False, waterlogged=False))
        for f in (0, 15):
            b = math.radians(7.5 + 30 * k + f)
            x, z = round(19.4 * math.cos(b)), round(19.4 * math.sin(b))
            y = math.ceil(sub(x, z)) + 3
            lado = ("west" if x > 0 else "east") if abs(x) > abs(z) else ("north" if z > 0 else "south")
            i, j = DIRS[OPOSTO[lado]]
            if y < teto - 1 and not o.cheio(x, y, z) and o.cheio(x + i, y, z + j):
                o.por(x, y, z, papel("lanterna_parede", face="wall", facing=lado))
    for k in range(24):                                                              # a arandela do corredor de fora, entre uma janela e outra
        a = math.radians(7.5 + 15 * k)
        for y in (4, MEZ + 6):
            r = 16.5
            while r < 21 and not o.cheio(round(r * math.cos(a)), y, round(r * math.sin(a))):
                r += 0.25
            x, z = round(r * math.cos(a)), round(r * math.sin(a))
            lado = ("west" if x > 0 else "east") if abs(x) > abs(z) else ("north" if z > 0 else "south")
            i, j = DIRS[lado]
            livre = all((x + i, yy, z + j) not in o.b or o.b[x + i, yy, z + j].name == "minecraft:air" for yy in (y - 2, y - 1, y, y + 1))
            if r < 21 and livre and abs(sub(x, z) - y) > 3.5 and "glass" not in o.b[x, y, z].name:
                o.por(x + i, y, z + j, papel("lanterna_parede", face="wall", facing=lado))
    for x in range(-5, 6):                                                           # o tanque aceso por baixo
        for z in range(-5, 6):
            if 1 < math.hypot(x, z) <= TANQUE and (x + 2 * z) % 3 == 0:
                o.por(x, -1, z, S("sea_lantern"))
    for k in range(12):                                                              # um lampião entre colunas, e outro embaixo do mezanino
        a = math.radians(30 * k)
        for r, y, fio in ((9.0, 7, teto - 1), (15.0, 6, MEZ - 1), (15.0, MEZ + 9, teto - 1), (18.0, 6, 0)):
            x, z = round(r * math.cos(a)), round(r * math.sin(a))
            if r == 18.0:
                continue
            if any(o.cheio(x, yy, z) for yy in range(y, fio + 1)) and fio != MEZ - 1:
                continue
            for yy in range(y + 1, fio + 1):
                o.por(x, yy, z, S("chain", axis="y", waterlogged=False), so_vazio=True)
            o.por(x, y, z, S("lantern", hanging=True, waterlogged=False), so_vazio=True)


def salao(o: Obra, cor: dict):
    """O salão da galeria, debaixo do madeiramento do telhado: a escada em volta do fio d'água, e oito portas para fora."""
    escuro, fino = cor["escuro"], cor["fino"]
    G = GALERIA
    for k in range(8):
        a = math.radians(45 * k)
        for r in [17.8 + 0.25 * i for i in range(18)]:
            for t in (-1, -0.5, 0, 0.5, 1):
                x, z = round(r * math.cos(a) - t * math.sin(a)), round(r * math.sin(a) + t * math.cos(a))
                for y in (G + 1, G + 2, G + 3):
                    if math.hypot(x, z) < 22.4:
                        o.tirar(x, y, z)
                        o.por(x, G, z, S(cheio(escuro)))
                if math.hypot(x, z) >= 18.9:
                    o.por(x, G + 4, z, S(cheio(fino)))
    graus = caracol(o, 0, 0, 2.6, 5.5, G + 1, BACIA + 1, escuro, passo=9.5, giro=math.radians(20))
    o.graus_do_salao = graus                                                         # o corrimão vem no fim, quando os andares em que ela chega já existem
    mastros = {(round(6.4 * math.cos(math.radians(45 + 90 * k))), round(6.4 * math.sin(math.radians(45 + 90 * k)))) for k in range(4)}
    for x in range(-6, 7):                                                           # a viga em hélice por baixo da beira de fora dos degraus, até os mastros
        for z in range(-6, 7):
            r = math.hypot(x, z)
            if 4.6 <= r <= 5.5 or 5.5 < r < 6.6 and any(max(abs(x - a), abs(z - b)) == 1 for a, b in mastros):
                f = ((math.atan2(z, x) - math.radians(20)) / (2 * math.pi)) % 1.0
                for n in range(7):
                    y = math.ceil(round(2 * (G + 1 + (f + n) * 9.5)) / 2) - 2
                    if G + 1 <= y < BACIA - 1:
                        o.por(x, y, z, S(cheio(escuro)), so_vazio=True)
    for x, z in mastros:                                                             # os quatro mastros que seguram a escada
        for y in range(G + 1, BACIA):
            o.por(x, y, z, S("stripped_dark_oak_log", axis="y"))
    for x in range(-19, 20):                                                         # dois anéis de tesoura no vão do telhado
        for z in range(-19, 20):
            r = math.hypot(x, z)
            for y, r1 in ((BEIRAL + 1, 18.6), (BEIRAL + 13, 12.4)):
                if r <= r1 and min(abs(x), abs(z)) == 0 and r > 5.6:
                    o.por(x, y, z, S("dark_oak_log", axis="x" if z == 0 else "z"), so_vazio=True)
                    if r < 8:                                                        # o anteparo na ponta da viga: dela para fora é o vazio
                        o.por(x, y + 1, z, S("dark_oak_fence", waterlogged=False), so_vazio=True)
    for k in range(4):
        a = math.radians(90 * k)
        for r, y in ((12.0, BEIRAL - 3), (9.0, BEIRAL + 10)):
            x, z = round(r * math.cos(a)), round(r * math.sin(a))
            topo = BEIRAL + 1 if y < BEIRAL else BEIRAL + 13
            for yy in range(y + 1, topo):
                o.por(x, yy, z, S("chain", axis="y", waterlogged=False), so_vazio=True)
            o.por(x, y, z, S("lantern", hanging=True, waterlogged=False), so_vazio=True)
    for k in range(16):                                                              # a luz rente à parede e na escada
        a = math.radians(11.25 + 22.5 * k)
        x, z = round(18.2 * math.cos(a)), round(18.2 * math.sin(a))
        if o.cheio(x, G, z) and not o.cheio(x, G + 1, z):
            o.por(x, G + 1, z, S("lantern", hanging=False, waterlogged=False))
    for y in range(G + 4, BACIA - 2, 3):
        if TAMBOR + 2 < y < TAMBOR + 6:                                              # ali o mastro passa pelas portas do claustro
            continue
        a = math.radians(45 + 90 * ((y // 3) % 4))
        x, z = round(6.4 * math.cos(a)), round(6.4 * math.sin(a))
        o.por(x + (1 if x > 0 else -1), y, z, papel("lanterna_parede", face="wall", facing="east" if x > 0 else "west"), so_vazio=True)
        if G + 4 < y < TAMBOR - 2:                                                   # e uma luz pequena do lado de dentro, para o degrau
            o.por(x, y, z + (1 if z > 0 else -1), papel("lanterna_parede", face="wall", facing="south" if z > 0 else "north"), so_vazio=True)


# ================================================================== quem mora ali

def vida_da_nave(o: Obra, cor: dict):
    """Bancos dos dois lados do tanque, o altar ao norte, e na volta das colunas o que cada peregrino trouxe: um pote com a água do rio dele."""
    for lado, olha in ((-1, "east"), (1, "west")):
        for x in (7, 9, 11):
            for z in (-4, -3, -2, 2, 3, 4):
                pousar(o, lado * x, 1, z, papel("banco", facing=olha, part="single"))
    for x in (-1, 0, 1):
        o.por(x, 1, -9, S("chiseled_quartz_block"))
    for x, n in ((-1, 4), (1, 2)):
        o.por(x, 2, -9, S("candle", candles=n, lit=True, waterlogged=False))
    o.por(0, 2, -9, S("decorated_pot", facing="south", cracked=False, waterlogged=False))
    o.falta("altar de pedra", 0, 1, -9, "o altar da nave: por ora três blocos lavrados em fila")
    pousar(o, 0, 1, -7, S("lectern", facing="south", has_book=True, powered=False))
    for x in (-3, 3):
        for k in (0, 1, 2):
            pousar(o, x + (k if x > 0 else -k), 1, -9 + (k > 0), S("decorated_pot", facing="south", cracked=False, waterlogged=False) if k != 1 else S("potted_fern"))
    for k, g, c in em_roda(o, 0, 0, 15, 12, 1, pular=lambda g, x, z: abs(g - 90) < 20):
        if k % 4 == 0:
            for u, n in ((-1, 0), (0, 0), (1, 0), (0, 1)):
                c.bloco(u, 0, n, "decorated_pot", "frente", cracked=False, waterlogged=False) if (u + n) % 2 == 0 else vela(c, u, 0, n, 3)
        elif k % 4 == 1:
            c.papel(0, 0, 0, "banco", part="single")
            c.papel(1, 0, 0, "banco", part="single")
            c.bloco(-1, 0, 0, "potted_fern")
        elif k % 4 == 2:
            c.papel(0, 0, 0, "barril", face="floor")
            c.papel(1, 0, 0, "cesto", face="floor", look=("dois", "ervas", "fundo")[k % 3])
        else:
            c.bloco(0, 0, 0, "decorated_pot", "frente", cracked=False, waterlogged=False)
            c.papel(1, 0, 0, "cesto", face="floor", look="ervas")
    for k in range(12):                                                              # um estandarte na face de cada coluna, virado para o tanque
        cx, cz = round(13 * math.cos(math.radians(15 + 30 * k))), round(13 * math.sin(math.radians(15 + 30 * k)))
        lado = ("west" if cx > 0 else "east") if abs(cx) > abs(cz) else ("north" if cz > 0 else "south")
        dx, dz = DIRS[lado]
        o.por(cx + 2 * dx, 5, cz + 2 * dz, S(f"{'light_blue' if k % 2 else 'white'}_wall_banner", facing=lado), so_vazio=True)
    for k in range(6):                                                               # os lustres entre o tanque e as colunas: a nave se lê até o teto
        a = math.radians(60 * k)
        x, z = round(9 * math.cos(a)), round(9 * math.sin(a))
        for y in range(6, GALERIA):
            s = o.b.get((x, y, z))
            if s is not None and s.name in ("minecraft:chain", "minecraft:lantern"):
                o.tirar(x, y, z)
        lustre(o, x, 21 if k % 2 else 16, z, braco=1)
    o.por(6, 1, 9, S("decorated_pot", facing="west", cracked=False, waterlogged=False))
    o.vida("a nave do tanque", 7, 1, 0, "rezar", "os peregrinos, que despejam no tanque a água que trouxeram", "um pote sozinho no meio do chão: o dono ainda não teve coragem de esvaziar", (6, 1, 9))


def vida_da_biblioteca(o: Obra, cor: dict):
    """O mezanino: quem copia senta de costas para a estante, com a luz da janela por cima do ombro."""
    y, achados = 15, {}
    for k, g, c in em_roda(o, 0, 0, 15, 30, y, giro=6, pular=lambda g, x, z: not o.cheio(round(17.5 * math.cos(math.radians(g))), y - 1, round(17.5 * math.sin(math.radians(g))))):
        quina = "leste" if g < 50 or g > 310 else "sul" if g < 130 else "oeste" if g < 235 else "norte"
        n = len(achados.setdefault(quina, []))
        if quina == "norte":                                                         # ali a escada passa por trás: sem estante, é onde ele se senta para vigiar a porta
            p = c.papel(0, 0, 0, "banqueta") if n % 3 == 0 else c.bloco(0, 0, 0, "potted_fern") if n % 3 == 1 else c.papel(0, 0, 0, "cesto", face="floor", look=("dois", "fundo")[k % 2])
            c.papel(1, 0, 0, *(("banco",) if n % 3 else ("cesto",)), **({"part": "single"} if n % 3 else {"face": "floor", "look": "fundo"}))
        elif n % 4 == 0:
            p = leitura(c)
        elif n % 4 == 1:
            p = c.papel(0, 0, 0, "cesto", face="floor", look=("dois", "fundo")[k % 2])
            c.papel(1, 0, 0, "banco", part="single")
        elif n % 4 == 2:
            c.bloco(0, 0, 0, "cartography_table")
            p = c.papel(0, 0, 1, "banqueta", "tras")
        else:
            p = c.bloco(0, 0, 0, "decorated_pot", "frente", cracked=False, waterlogged=False)
            c.papel(1, 0, 0, "barril", face="floor")
        achados[quina].append(p)
    quem = {"leste": ("o scriptorium", "dois copistas que não se falam", "a vela queimada até o fim em cima da mesa: alguém virou a noite num livro só"),
            "sul": ("a sala dos mapas", "quem desenha os rios que a gota alimenta", "um cesto de rolos ao lado da mesa, com o rio do sul por terminar"),
            "oeste": ("a sala dos livros molhados", "o monge que seca o que a goteira estraga", "a estante de leitura aberta, com o livro posto para secar"),
            "norte": ("o canto do bibliotecário", "o bibliotecário, que quase não desce", "a banqueta puxada para perto da grade, de onde se vê a porta")}
    for quina, ps in achados.items():
        nome, dono, vest = quem[quina]
        o.vida(nome, ps[0][0], y, ps[0][2], "olhar" if quina == "norte" else "ler", dono, vest, ps[0], {"leste": (9, -12, 20, 12), "oeste": (-20, -12, -9, 12), "sul": (-12, 9, 12, 20), "norte": (-12, -20, 12, -9)}[quina])


def biombo(o: Obra, x0, z0, x1, z1, y, cor: dict, alto=3):
    """Uma divisória de esteio e reboco entre dois usos do mesmo salão: mais alta que os olhos, e longe de chegar ao teto."""
    n = max(abs(x1 - x0), abs(z1 - z0))
    for k in range(n + 1):
        x, z = round(x0 + (x1 - x0) * k / n), round(z0 + (z1 - z0) * k / n)
        for v in range(alto):
            o.por(x, y + v, z, S("stripped_dark_oak_log", axis="y") if k % 3 == 0 or v == 0 and False else S(cor["pano"]), so_vazio=True)
        o.por(x, y + alto, z, S("dark_oak_slab", type="bottom", waterlogged=False), so_vazio=True)


def vida_do_salao(o: Obra, cor: dict):
    """O salão tem quatro quartos, um para cada lado da escada: come-se ao norte, cozinha-se a leste, decide-se ao sul e dorme-se a oeste."""
    y = GALERIA + 1
    for x0, z0, x1, z1 in ((-15, -8, -8, -8), (-15, 8, -8, 8), (8, -8, 13, -8)):
        biombo(o, x0, z0, x1, z1, y, cor)
    # o refeitório
    mesa_posta(Canto(o, -5, y, -11, "south"), larg=10, n=1)
    p = mesa_posta(Canto(o, -4, y, -15, "south"), larg=8, n=1)
    c = Canto(o, -9, y, -12, "south")
    c.papel(0, 0, 0, "barril_cerveja")
    c.papel(1, 0, 0, "barril", face="floor")
    o.vida("o refeitório", 0, y, -9, "comer", "trinta monges, no tempo em que eram trinta", "a mesa do fundo posta, com uma banqueta longe dela: só um ainda senta ali", p, (-10, -18, 10, -7))
    # a cozinha
    c = Canto(o, 15, y, -7, "west")
    bancada(c, ("smoker", "smoker", "barril", "cesto"))
    c = Canto(o, 15, y, 3, "west")
    bancada(c, ("crafting_table", "barril", "hay_block", "barril", "cesto"))
    deposito(Canto(o, 12, y, 8, "north"), larg=3, fundo=2, alto=2)
    for z in (-5, -4, -3, 3, 4, 5):
        o.por(10, y, z, papel("mesa", facing="west", part="single"), so_vazio=True)
    o.por(10, y + 1, -4, S("candle", candles=2, lit=True, waterlogged=False))
    o.por(10, y + 1, 4, S("decorated_pot", facing="west", cracked=False, waterlogged=False))
    o.por(11, y, 4, papel("banqueta", facing="west"), so_vazio=True)
    o.por(12, y, -3, S("water_cauldron", level=2), so_vazio=True)
    o.vida("a cozinha", 12, y, 0, "cozinhar", "a cozinheira do vilarejo, que sobe a rampa antes do sol", "o caldeirão pela metade no meio do chão, debaixo de uma goteira", (12, y, -3), (8, -8, 18, 8))
    # a sala do capítulo
    tapete(o, -2, 9, 2, 15, y, "light_blue", "white")
    for x, olha in ((-4, "east"), (4, "west"), (-6, "east"), (6, "west")):
        for z in range(9, 15 if abs(x) == 4 else 14):
            pousar(o, x, y, z, papel("banco", facing=olha, part="single"))
    pousar(o, 0, y, 8, S("lectern", facing="south", has_book=True, powered=False))
    pousar(o, 1, y, 8, S("candle", candles=3, lit=True, waterlogged=False))
    for x in (-5, 5):
        pousar(o, x, y, 15, S("decorated_pot", facing="north", cracked=False, waterlogged=False))
        pousar(o, x, y, 8, S("potted_fern"))
    for x in (-3, 3):                                                                # a luz de chão que clareia os bancos da frente
        o.por(x, y, 8, S("lantern", hanging=False, waterlogged=False), so_vazio=True)
    o.vida("a sala do capítulo", 0, y, 12, "receber", "o abade e quem ele manda chamar", "a estante aberta na regra que proíbe beber da gota", (0, y, 8), (-7, 7, 7, 18))
    # o dormitório
    enxergas(Canto(o, -15, y, 6, "east"), quantas=2, passo=2)
    enxergas(Canto(o, -15, y, -3, "east"), quantas=2, passo=2, rolo=False)
    cama(Canto(o, -10, y, 5, "west"), "light_blue", tapete="white")
    cama(Canto(o, -10, y, 2, "west"), "white", arca=False, luz=False)
    for z in (-6, -2, 3):
        pousar(o, -13, y, z, papel("banqueta", facing="east"))
    for z, k in ((-7, "barril"), (7, "barril"), (-1, "cesto"), (0, "cesto"), (-6, "barril")):
        pousar(o, -11, y, z, papel(k, face="floor", facing="east", **({"look": "roupa"} if k == "cesto" else {})))
    c = Canto(o, -10, y, -4, "west")
    c.papel(0, 0, 0, "enxerga", face="floor", look=1)
    c.papel(1, 0, 0, "enxerga", face="floor", look=1)
    c.bloco(2, 0, 0, "chest", "frente", type="single", waterlogged=False)
    o.vida("o dormitório", -12, y, 0, "dormir", "os seis que ficaram", "as enxergas enroladas no canto, de quem não volta", (-10, y, -4), (-18, -8, -8, 8))
    # a roda de fora, por onde se passa de porta em porta
    roda_ = []
    for k, g, c in em_roda(o, 0, 0, 18.4, 16, y, giro=11.25, recua=2):
        roda_.append(c.papel(0, 0, 0, "banco", part="single"))
        c.bloco(1, 0, 0, "decorated_pot" if k % 2 else "potted_fern", **({"facing": "south", "cracked": "false", "waterlogged": "false"} if k % 2 else {}))
    for meio in range(8):                                                            # a galeria de fora, entre uma casa e outra: tudo encostado na parede
        for g, k in ((-12, "pote"), (-5, "banco"), (3, "banco"), (11, "planta")):
            a = math.radians(22.5 + 45 * meio + g)
            r = next((r / 4 for r in range(86, 100) if not o.cheio(round(r / 4 * math.cos(a)), y, round(r / 4 * math.sin(a))) and o.cheio(round(r / 4 * math.cos(a)), y - 1, round(r / 4 * math.sin(a)))), None)
            if r is None:
                continue
            x, z = round(r * math.cos(a)), round(r * math.sin(a))
            if any(o.cheio(x, y + n, z) for n in (0, 1)):
                continue
            fora = ("east" if x > 0 else "west") if abs(x) >= abs(z) else ("south" if z > 0 else "north")
            if k == "banco":
                pousar(o, x, y, z, papel("banco", facing=fora, part="single"))
            elif k == "pote":
                pote = pousar(o, x, y, z, S("decorated_pot", facing=fora, cracked=False, waterlogged=False))
            else:
                pousar(o, x, y, z, S("potted_fern"))
                o.vida("a galeria", x, y, z, "olhar", "quem dá a volta para ver o lago dos quatro lados", "o pote esquecido no canto, virado para o rio de onde veio", pote)
    for x, z in ((12, 0), (-12, 0), (0, 12), (0, -12)):                              # os lustres da viga, no lugar da lanterna sozinha
        for yy in range(y + 2, BEIRAL + 1):
            s = o.b.get((x, yy, z))
            if s is not None and s.name in ("minecraft:chain", "minecraft:lantern"):
                o.tirar(x, yy, z)
        lustre(o, x, y + 6, z, braco=1)
    o.vida("a roda do salão", *roda_[0], "passar", "os trinta de antes, que tinham lugar marcado na roda", "bancos demais para quem sobrou, e só um deles gasto", roda_[0], lambda x, z: math.hypot(x, z) < 20.2)


def vida_das_varandas(o: Obra, cor: dict):
    """As quatro casas que se debruçam da galeria: cada uma tem um ofício e uma vista."""
    y = GALERIA + 1

    def lugar(rot, x, z, olha="north"):
        a, b = girar(x, z, rot)
        for _ in range(rot // 90):
            olha = HORARIO[olha]
        return Canto(o, a, y, b, olha)
    for rot in (0, 90, 180, 270):                                                    # o banco da janela, comum às quatro
        for x in (-1, 0, 1):
            lugar(rot, x, 31).papel(0, 0, 0, "banco", part="single")
    dentro = lambda rot, x, z: lugar(rot, x, z).em(0)
    # sul: o porteiro
    mesa_posta(lugar(0, 3, 28), larg=2, n=0, bancos=("frente",))
    deposito(lugar(0, -4, 28, "east"), larg=3, fundo=2, alto=2)
    lugar(0, -3, 22, "south").papel(0, 0, 0, "barril", face="floor")
    lugar(0, 3, 22, "south").bloco(0, 0, 0, "chest", "frente", type="single", waterlogged=False)
    c = lugar(0, 3, 23, "west")
    for u in (0, 1):
        c.papel(0, 0, 1 + u, "cesto", face="floor", look=("fundo", "ervas")[u])
    o.vida("a guarita do porteiro", *dentro(0, 0, 27), "vigiar", "o porteiro, que conta quem sobe e quem desce", "os dois cestos que ele confiscou de quem tentou levar água da gota", dentro(0, 2, 23), (-5, 20, 5, 32))
    # oeste: a tecelagem
    bancada(lugar(90, 4, 29, "west"), ("loom", "loom", "cesto", "crafting_table"))
    for x, z, k in ((-4, 29, "white_wool"), (-4, 28, "light_blue_wool"), (-3, 29, "white_wool")):
        lugar(90, x, z).bloco(0, 0, 0, k)
    lugar(90, -4, 28).bloco(0, 1, 0, "white_carpet")
    lugar(90, -3, 23, "south").papel(0, 0, 0, "barril", face="floor")
    lugar(90, 2, 28, "west").papel(0, 0, 0, "banqueta", "tras")
    for x, k in ((1, "barril"), (2, "cesto")):
        lugar(90, x, 23, "south").papel(0, 0, 0, k, face="floor")
    for x, k in ((-1, "light_blue"), (0, "light_blue"), (1, "white")):
        for z in (25, 26, 27):
            lugar(90, x, z).bloco(0, 0, 0, f"{k}_carpet")
    o.vida("a tecelagem", *dentro(90, 0, 24), "trabalhar", "duas irmãs, que fazem os estandartes da nave", "a passadeira no chão com a beira por acabar", dentro(90, 1, 27), (-32, -5, -20, 5))
    # norte: a enfermaria
    for k, z in enumerate((29, 27, 23)):
        cama(lugar(180, -4, z, "east"), "white", arca=k == 0, luz=False)
    c = lugar(180, 4, 28, "west")
    bancada(c, ("barril", "cesto"))
    c.papel(2, 0, 0, "mesa", part="single")
    c.papel(3, 0, 0, "mesa", part="single")
    c.bloco(2, 1, 0, "potted_fern")
    vela(c, 3, 1, 0, 2)
    lugar(180, 3, 23, "west").papel(0, 0, 0, "banqueta")
    for x in (-1, 0):                                                                # a passadeira entre as camas
        for z in (25, 26, 27, 28):
            lugar(180, x, z).bloco(0, 0, 0, "light_blue_carpet" if x else "white_carpet")
    lugar(180, 0, 22, "south").bloco(0, 0, 0, "potted_azure_bluet")
    lugar(180, 1, 22, "south").bloco(0, 0, 0, "potted_fern")
    o.vida("a enfermaria", *dentro(180, 0, 26), "dormir", "quem subiu doente atrás de cura", "a samambaia na mesa: o remédio que sobrou quando a cura não veio", lugar(180, 4, 28, "west").em(2, 1, 0), (-5, -32, 5, -20))
    # leste: as contas
    c = lugar(270, 4, 29, "west")
    for u in (0, 1, 2):
        c.bloco(u, 0, 0, "bookshelf")
        c.bloco(u, 1, 0, "bookshelf")
    c = lugar(270, -4, 28, "east")
    for u in (0, 1):
        c.bloco(u, 0, 0, "chest", "frente", type="single", waterlogged=False)
    leitura(lugar(270, -1, 23, "south"))
    for x in (-1, 0, 1):
        lugar(270, x, 27).papel(0, 0, 0, "mesa", part="single")
    vela(lugar(270, 1, 27), 0, 1, 0, 4)
    lugar(270, 0, 28).papel(0, 0, 0, "banqueta")
    lugar(270, 3, 24, "west").papel(0, 0, 0, "cesto", face="floor", look="fundo")
    o.vida("a casa das contas", *dentro(270, 2, 25), "contas", "o ecônomo, que anota a altura da gota todo dia", "as velas gastas ao lado do livro: a gota está baixando, e ele refez a conta", lugar(270, 1, 27).em(0, 1, 0), (20, -5, 32, 5))


def vida_do_pe(o: Obra, cor: dict):
    """A volta coberta debaixo da rampa: a leste dorme quem espera a vez, ao norte fica a lenha e o que o barco trouxe, e a oeste o canteiro, que há anos refaz
    a mesma cornija."""
    pegada, pedra, lenha = None, None, None
    for k, g, c in em_roda(o, 0, 0, 24.5, 46, 0, giro=4, olha="fora", recua=-4):
        t = (g + 180) % 360 - 180                                                    # 0 = leste, -90 = norte
        if -58 < t < 62:                                                             # o pouso
            m = k % 5
            if m == 0:
                p = c.papel(0, 0, 1, "enxerga", face="floor", look=k % 2)
                pegada = pegada or p
                c.papel(1, 0, 0, "cesto", face="floor", look=("roupa", "fundo", "dois")[k % 3])
            elif m == 1:
                c.papel(0, 0, 0, "banco", part="single")
                c.papel(1, 0, 0, "banco", part="single")
                c.bloco(-1, 0, 0, "decorated_pot", "frente", cracked=False, waterlogged=False)
            elif m == 2:
                c.papel(0, 0, 0, "barril", face="floor")
            elif m == 3:
                c.papel(0, 0, 1, "enxerga", face="floor", look=(k + 1) % 2)
                vela(c, 1, 0, 0, 1 + k % 3)
            else:
                c.bloco(0, 0, 0, "potted_fern")
        elif -128 < t <= -58:                                                        # a lenha e o que o barco trouxe
            m = k % 4
            if m % 2 == 0:                                                           # e a pilha solta no meio do caminho, que é como se descarrega
                c.bloco(0, 0, 4, "stripped_spruce_log", axis=c.eixo("u"))
                c.bloco(1, 0, 4, "stripped_spruce_log", axis=c.eixo("u"))
            for u, v in {0: ((0, 0), (1, 0), (0, 1)), 1: ((0, 0), (1, 0)), 2: ((0, 0), (1, 0)), 3: ((0, 0), (0, 1), (1, 0), (2, 0))}[m]:
                if m in (0, 3):
                    p = c.bloco(u, v, 0, "stripped_spruce_log", axis=c.eixo("n")) if o.cheio(*c.em(u, v - 1, 0)) else None
                    lenha = lenha or p
                elif m == 1:
                    c.bloco(u, v, 0, "hay_block", axis="y")
                else:
                    c.papel(u, v, 0, "barril" if u else "cesto", face="floor", **({} if u else {"look": "tombado"}))
        elif t <= -128 or t > 170:                                                   # o canteiro
            m = k % 4
            if m == 0:
                c.bloco(0, 0, 0, "stonecutter", "frente")
                p = c.bloco(1, 0, 0, "cut_sandstone")
                pedra = pedra or p
            elif m == 1:
                c.papel(0, 0, 1, "banqueta")
                c.papel(1, 0, 0, "barril", face="floor")
                c.papel(0, 0, 0, "mesa", part="single")
                vela(c, 0, 1, 0, 1)
            elif m == 2:
                c.bloco(0, 0, 0, "waxed_cut_copper")
                c.bloco(1, 0, 0, "waxed_cut_copper_slab", type="bottom", waterlogged=False)
            else:
                c.papel(0, 0, 0, "cesto", face="floor", look="dois")
                c.papel(1, 0, 0, "barril", face="floor")
                c.papel(-1, 0, 0, "banco", part="single")
    o.vida("o pouso debaixo da rampa", *pegada, "dormir", "quem espera a vez de subir, às vezes por dias", "as enxergas enroladas de manhã e as velas de ontem", pegada, (7, -28, 37, 34))
    c = Canto(o, -8, 0, 25, "west")                                                  # o vão atrás do portal
    for u, n, k in ((0, 0, "barril"), (0, 1, "cesto"), (0, 3, "barril"), (1, 4, "banqueta")):
        c.papel(u, 0, n, k, **({} if k == "banqueta" else {"face": "floor", **({"look": "fundo"} if k == "cesto" else {})}))
    agua_dele = c.bloco(0, 0, 2, "water_cauldron", level=3)
    o.vida("o vão do aguadeiro", *agua_dele, "passar", "o menino que vende água do lago a quem chega sem pote", "o tacho cheio até a boca: água comum, e ele não esconde", agua_dele, (-15, 22, -6, 29))
    o.vida("a lenha da abadia", *lenha, "guardar", "o moleiro, que traz a lenha quando a roda para", "a pilha mais baixa do que devia, para esta altura do ano", lenha, (-16, -37, 16, -23))
    o.vida("o canteiro da cornija", *pedra, "trabalhar", "um canteiro só, que refaz a mesma cornija desde menino", "a pedra lavrada pela metade ao lado da serra", pedra, (-37, -30, -14, 0))


def vida_do_alto(o: Obra, cor: dict):
    """O claustro, onde se anda em roda, e a bacia, onde se para."""
    P, B = TAMBOR + 3, BACIA + 1
    bancos = []
    for k, g, c in em_roda(o, 0, 0, 8.8, 24, P, giro=7.5, recua=2, pular=lambda g, x, z: abs(g % 90 - 45) < 14):
        if k % 3 == 1:
            c.papel(0, 0, 0, "banco", part="single")
            bancos.append(c.em(0))
        elif k % 3 == 0:
            c.bloco(0, 0, 0, "potted_fern" if k % 2 else "decorated_pot", **({} if k % 2 else {"facing": "south", "cracked": False, "waterlogged": False}))
        else:
            c.papel(0, 0, 0, "cesto", face="floor", look=("fundo", "ervas", "dois")[k % 3])
    for k, g, c in em_roda(o, 0, 0, 10.6, 20, P, giro=9, olha="fora", pular=lambda g, x, z: min(abs((g - q + 180) % 360 - 180) for q in (45, 135, 225, 315)) < 14):
        if k % 3 == 1:
            c.bloco(0, 0, 0, "potted_fern")
        elif k % 3 == 2:
            c.bloco(0, 0, 0, "decorated_pot", "frente", cracked=False, waterlogged=False)
        else:
            c.papel(0, 0, 0, "banco", part="single")
    pote = None
    for k, g, c in em_roda(o, 0, 0, 8.8, 20, B, giro=9, olha="fora", recua=1, pular=lambda g, x, z: min(g % 45, 45 - g % 45) < 7):
        if k % 4 == 0:
            c.papel(0, 0, 0, "banco", part="single")
        elif k % 4 == 1:
            pote = c.bloco(0, 0, 0, "decorated_pot", "frente", cracked=False, waterlogged=False)
        elif k % 4 == 2:
            c.papel(0, 0, 0, "cesto", face="floor", look=("fundo", "ervas", "dois")[k % 3])
        else:
            vela(c, 0, 0, 0, 3)
    o.vida("a roda da bacia", 7, B, 0, "olhar", "o último degrau da peregrinação", "os potes vazios na beira, à espera do que transborda", pote, (-9, -9, 9, 9))
    o.vida("o claustro", bancos[0][0], P, bancos[0][2], "olhar", "quem caminha em roda para pensar", "o banco virado para a água, e não para a vista", bancos[0], (-14, -14, 14, 14))


def alto_da_torre(o: Obra, cor: dict):
    """O claustro alto, aberto para os quatro cantos, e a bacia debaixo da gota."""
    escuro, fino, claro = cor["escuro"], cor["fino"], cor["claro"]
    E, N, C = S(cheio(escuro)), S(cheio(fino)), S(cheio(claro))
    P = TAMBOR + 2
    for x in range(-15, 16):
        for z in range(-15, 16):
            r = math.hypot(x, z)
            if 5.5 < r <= 8.8:
                o.por(x, P, z, E)
                o.por(x, BACIA, z, C)
            if 12.0 <= r < 13.0:
                o.por(x, P + 1, z, N, so_vazio=True)
            if 8.8 < r <= 9.8:                                                       # a bacia: a lâmina em anel, com luz no fundo
                o.por(x, BACIA + 1, z, N, so_vazio=True)                             # bloco inteiro: laje ao lado da água enche e deixa passar
            elif 9.8 < r <= 13.7 and not o.cheio(x, BACIA + 1, z):
                o.por(x, BACIA, z, S("sea_lantern") if (x + 2 * z) % 7 == 0 else C)
                o.por(x, BACIA + 1, z, S("water", level=0))
    for k in range(4):                                                               # as portas do claustro
        a = math.radians(45 + 90 * k)
        for r in [7.4 + 0.25 * i for i in range(14)]:
            x, z = round(r * math.cos(a)), round(r * math.sin(a))
            for y in (P + 1, P + 2, P + 3):
                for i, j in ((0, 0), (1, 0), (0, 1)):
                    if math.hypot(x + i, z + j) < 11.2:
                        o.tirar(x + i, y, z + j)
    for x in range(-11, 12):                                                         # a soleira e o passeio de fora, no mesmo nível do piso de dentro
        for z in range(-11, 12):
            if 8.8 < math.hypot(x, z) < 12.0 and o.cheio(x, P - 1, z) and not o.cheio(x, P + 2, z):
                o.tirar(x, P + 1, z)
                o.por(x, P, z, C)
    for x in range(-11, 12):                                                         # a parede do claustro por dentro: pilastra clara de 30 em 30 graus, e a cinta que as junta
        for z in range(-11, 12):
            if 8.4 < math.hypot(x, z) < 10.9:
                g = math.degrees(math.atan2(z, x)) % 30
                for y in range(P + 1, BACIA):
                    s = o.b.get((x, y, z))
                    if s is not None and s.name.endswith("stripped_dark_oak_log"):
                        if min(g, 30 - g) < 3.4:
                            o.por(x, y, z, N)
                        elif y == P + 4:
                            o.por(x, y, z, S(cheio(cor["labio"])))
    for k in range(8):
        a = math.radians(45 * k)
        x, z = round(11.0 * math.cos(a)), round(11.0 * math.sin(a))
        o.por(x, P + 1, z, S("lantern", hanging=False, waterlogged=False), so_vazio=True)
        x, z = round(8.3 * math.cos(a)), round(8.3 * math.sin(a))
        for y in (P + 1, BACIA + 1):                                                 # e a luz do patamar, na escada e em volta da bacia
            if not o.cheio(x, y, z) and (y > P + 1 or k % 2 == 0):                   # em diagonal ficam as portas do claustro
                o.por(x, y, z, S("lantern", hanging=False, waterlogged=False))
