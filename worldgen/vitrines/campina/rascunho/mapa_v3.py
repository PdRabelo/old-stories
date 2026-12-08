"""M0 da escultura da Campina (docs/CAMPINA_ESCULTURA.md): o rascunho v2 (docs/CAMPINA_MAPA.md, 2560 x 2048)
redistribuído na Campina de 3072 x 3072, mais os pontos novos das faixas norte, sul e leste.

Rodar de worldgen/:  python vitrines/campina/rascunho/mapa_v3.py [--seco]

Escreve, na vitrine campina:
- marcas.json: tudo como proposta da IA (autor ia, estado proposta), para o usuário arrumar na Mesa. Pontos =
  alfinetes com `poi: {n, tipo}`; costa, escarpas e o contorno da Mesa = linhas `costa`/`escarpa`; rios e
  estradas = linhas `rio`/`estrada`; lagos = áreas `lago`. Ids ia0001...
- terreno/formas.yaml: o FUNDO PROVISÓRIO da página (planície, mar, degraus lisos, cratera em bacia). Serve só
  para ver os degraus por baixo das marcas; o relevo de verdade é a M1.

Regravar apaga o que estiver nos dois arquivos: depois que o usuário mexer na Mesa, não rode de novo.

A transformação (seção 2 de CAMPINA_ESCULTURA.md):
- a planície (fora do anel da 1ª escarpa) só desce 512 blocos (a faixa norte nova fica em cima);
- dentro do anel, cada ponto conserva o ângulo em volta da cratera e a distância é esticada por faixa:
  cratera 0-400 igual; terras altas 400-600 -> 400-850; planalto 600-1000 -> 850-1450.
  O centro da cratera vai de (2150, 800) para (2600, 1312): a 1ª escarpa continua em x ~1150 no oeste.
"""

from __future__ import annotations

import json
import math
import sys
from pathlib import Path

AQUI = Path(__file__).resolve().parent
VITRINE = AQUI.parent
LADO = 3072

C0 = (2150.0, 800.0)                # centro da cratera no rascunho v2
C1 = (2600.0, 1312.0)               # centro da cratera na Campina nova
DESCE = 512                         # a planície desce isto (faixa norte nova)
FAIXAS = [(0, 400, 0, 400), (400, 600, 400, 850), (600, 1000, 850, 1450)]   # r velho -> r novo
R_RIM, R2, R1 = 400, 850, 1450      # raios na Campina nova: borda, 2ª escarpa, 1ª escarpa


def transformar(x: float, y: float) -> tuple[int, int]:
    dx, dy = x - C0[0], y - C0[1]
    r = math.hypot(dx, dy)
    if r > 1000:
        return round(x), round(y + DESCE)
    for a, b, a2, b2 in FAIXAS:
        if r <= b:
            r2 = a2 + (r - a) * (b2 - a2) / (b - a)
            break
    k = r2 / r if r else 0
    return round(C1[0] + dx * k), round(C1[1] + dy * k)


def denso(pts, passo=40):
    out = []
    for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
        n = max(1, int(math.hypot(x1 - x0, y1 - y0) // passo))
        out += [(x0 + (x1 - x0) * i / n, y0 + (y1 - y0) * i / n) for i in range(n)]
    return out + [pts[-1]]


def ralo(pts, d=70):
    """Tira pontos a menos de d blocos do último guardado (a linha fica leve na página)."""
    out = [pts[0]]
    for p in pts[1:-1]:
        if math.hypot(p[0] - out[-1][0], p[1] - out[-1][1]) >= d:
            out.append(p)
    out.append(pts[-1])
    return out


def linha_transformada(pts, d=70):
    return ralo([transformar(x, y) for x, y in denso(pts)], d)


def anel(cx, cy, raio, amp, semente, n=120):
    """O contorno torto do rascunho (mesma conta), já na Campina nova."""
    pts = []
    for i in range(n + 1):
        a = i / n * math.pi * 2
        r = raio * (1 + amp * (math.sin(3 * a + semente) * .55 + math.sin(7 * a + semente * 2.1) * .3
                               + math.sin(13 * a + semente * .7) * .15))
        pts.append((round(cx + r * math.cos(a)), round(cy + r * math.sin(a))))
    return pts


def dentro(p):
    return 0 <= p[0] < LADO and 0 <= p[1] < LADO


def pedacos_dentro(pts):
    """Os trechos da linha que ficam dentro da vitrine (a 1ª escarpa sai pelo norte e pelo sul)."""
    out, cur = [], []
    for p in pts:
        if dentro(p):
            cur.append(p)
        elif cur:
            out.append(cur)
            cur = []
    if cur:
        out.append(cur)
    if len(out) > 1 and pts[0] == pts[-1] and dentro(pts[0]):      # anel: emenda o fim no começo
        out[0] = out.pop()[:-1] + out[0]
    return [c for c in out if len(c) >= 2]


# ------------------------------------------------------------------ os 50 pontos do rascunho v2 (coordenada velha)
# [n, tipo, nome, x, y, gancho]   tipo: G lugar grande, Q side quest, E exploração, C covil/caverna, M maravilha
V2 = [
    [1, "G", "Vila do vau", 520, 1120, "O início. Vila agrícola no último trecho raso do rio: moinho d'água, pasto, curtume, balsa, a curandeira e um posto da Guilda. Entre as duas cidades."],
    [2, "G", "Porto", 220, 1215, "A cidade da foz, a segunda do Reino. Cais, estaleiro, bairro do Arquipélago, casa da Liga, mercado de peixe. O navio para o Arquipélago (Ato 2). Por baixo, o contrabando."],
    [3, "G", "Cidade da Chama", 880, 990, "A capital, dos dois lados do rio. A catedral numa ilha do rio. Castelo do rei, a Santa, Inquisição, salão da Guilda, Colegiado, casas nobres, a estátua do campeão."],
    [4, "G", "Solar da Casa do Solar", 700, 640, "Sede da casa do norte, num morro baixo que olha a capital: intriga, casamento arranjado, criados com segredos."],
    [5, "G", "Abadia", 960, 360, "No topo da Mesa. Monges, peregrinos, a biblioteca e o copista. Só se sobe pela escadaria dos peregrinos."],
    [6, "G", "Socalcos", 980, 590, "A face sul da Mesa em terraços, com moinhos de vento. Lavradores da Casa do Solar; a festa da colheita."],
    [7, "G", "Encruzilhada", 640, 1480, "Estalagem onde a estrada do Porto cruza a do sul (Deserto). A cartógrafa."],
    [8, "G", "Bosque do Círculo", 360, 260, "A primeira árvore colossal, na fronteira fechada das Florestas, e a nascente do afluente. A classe Druida."],
    [9, "G", "Torre afogada", 1000, 1350, "Um pedaço menor da capital imperial caiu aqui; a cratera virou lago e uma torre inclinada sai da água. Mergulhar dá as primeiras inscrições."],
    [10, "G", "Ponte do pedágio e Pouso", 1160, 900, "Torre da Casa da Ponte no alto da cachoeira onde o rio desce a 1ª escarpa. Única subida oficial: por isso cobra."],
    [11, "G", "Vila mineira", 1180, 1480, "No pé da 1ª escarpa, ao sul. Ferreiro e mineiro. A mina entra na escarpa e foi fundo demais, para baixo do planalto."],
    [12, "G", "Vila do moinho parado", 1400, 850, "No planalto, sobre o rio. Covil maior dos saqueadores, com o Capitão. O moinho parou."],
    [13, "G", "Aldeia vazia", 1450, 600, "No planalto norte. Os diários contam a noite em que todos saíram."],
    [14, "G", "Granja queimada", 1650, 1000, "Nas terras altas. Queimaram a granja para a mancha não passar. Não adiantou."],
    [15, "G", "Desertores", 1700, 1150, "Abrigados sob a borda, de onde veem o castelo sem chegar perto."],
    [16, "G", "A cratera: o Fragmento e o castelo", 2150, 800, "O fechamento do ato. Desce-se da borda pela estrada antiga."],
    [17, "Q", "Farol", 135, 520, "A faroleira vê luzes no mar: contrabandistas do Porto usam o farol."],
    [18, "E", "Os Dedos", 60, 640, "Rochedos no mar e um arco de pedra; mirante."],
    [19, "C", "Gruta da maré", 225, 1420, "Só abre na maré baixa; esconderijo dos contrabandistas."],
    [20, "Q", "Sítio do pastor", 360, 930, "As ovelhas somem. Uma volta, e \"não tem cheiro\"."],
    [21, "Q", "Cabana da apicultora", 400, 1330, "Vespões atacam as colmeias de uma viúva."],
    [22, "Q", "Sítio do lavrador", 680, 1230, "As crianças juram que o espantalho se mexe. Ele se mexe mesmo."],
    [23, "Q", "Torre caída", 520, 620, "Uma criança foi tocar a porta de uma ruína e não voltou."],
    [24, "Q", "Cabana do lenhador", 260, 400, "Na beira das árvores colossais, uma árvore que sangra seiva vermelha."],
    [25, "E", "Menires", 520, 180, "Círculo de pedras num alto perto da costa; mirante."],
    [26, "Q", "Lagoa dos sapos", 430, 1600, "A herbalista precisa de ovas do sapo-boi."],
    [27, "Q", "Agulha do eremita", 800, 1720, "No topo de uma agulha de pedra, um eremita que esqueceu o próprio nome: um tocado antigo."],
    [28, "Q", "Pomar velho", 820, 1250, "Um corvo levou o anel de noivado; o ninho fica num pilar de pedra ao lado."],
    [29, "Q", "Fogueira da Inquisição", 720, 880, "Uma mulher acusada de carregar a Mácula espera o julgamento na beira da estrada."],
    [30, "E", "Ponte de pedra imperial", 1010, 900, "Uma ponte do Império ainda de pé, com inscrições."],
    [31, "E", "Arco de pedra", 760, 500, "Arco natural ao pé da Mesa; mirante para a capital."],
    [32, "M", "Morro do Raio", 1050, 1750, "Um morro alto no sul com o raio parado no topo."],
    [33, "M", "A Onda parada", 90, 1200, "Uma onda congelada na boca do Porto, servindo de quebra-mar. A Igreja diz que a Santa a parou."],
    [34, "M", "Cachoeira parada", 800, 420, "O córrego da Mesa cai pela face oeste e ficou parado no ar. Sem som."],
    [35, "M", "Campo que nunca morre", 1020, 300, "No topo da Mesa, ao lado da Abadia: um trigal dourado que nunca morre, e nada cresce em volta."],
    [36, "Q", "Sítio das cabras", 1180, 420, "A pastora e o bode que fugiu pela trilha das cabras, a subida escondida da 1ª escarpa."],
    [37, "E", "Torre de vigia", 1620, 450, "Ruína da casa extinta na crista da 2ª escarpa."],
    [38, "C", "Pedreira dos saqueadores", 1300, 1300, "Cavada na face da 1ª escarpa; contratos da Guilda."],
    [39, "Q", "Sítio do cão", 1420, 1000, "A família fugiu; o cachorro ficou guardando a casa."],
    [40, "Q", "Acampamento de refugiados", 1380, 1180, "Gente que fugiu do leste. Abrigar quem pode estar doente?"],
    [41, "C", "Mina velha", 1500, 300, "Abandonada pela Fortaleza quando o veio secou; besouros-bigorna."],
    [42, "C", "Covil dos lobos", 1600, 1350, "A alcateia corrompida e o alfa."],
    [43, "E", "A primeira mancha", 1650, 620, "Terra esquecida: chão liso e cinza, árvores que viraram silhueta, som abafado."],
    [44, "Q", "Capela selada", 1800, 480, "A Inquisição selou a capela e quer alguém que entre sem perguntar."],
    [45, "E", "Cemitério dos nobres", 1850, 1060, "Na crista da borda: os túmulos da casa extinta, virados para o castelo."],
    [46, "E", "Garganta", 1760, 830, "O cânion por onde o rio sai da cratera: ponte imperial quebrada e o caminho dos contrabandistas."],
    [47, "E", "Veio de cristal", 2350, 1150, "Cristais do Véu rompendo a borda."],
    [48, "E", "Lago negro", 2150, 960, "O rio parado no fundo da cratera. Os Esquecidos bebem aqui (o rito)."],
    [49, "E", "Posto da estrada leste", 2500, 1000, "Na brecha leste da borda, a estrada segue para o Pântano: o último posto, abandonado."],
    [50, "M", "Os Pairantes", 2330, 620, "Rochas paradas no ar dentro da cratera."],
]

# Ajustes à mão depois da transformação (coordenada nova): onde a conta pôs o ponto num lugar sem sentido.
AJUSTE = {
    16: (2600, 1250),     # o Fragmento um pouco ao norte do centro, o lago negro ao sul
    45: (2268, 1600),     # cemitério: "na crista da borda" (a conta o pôs 3 blocos dentro da cratera)
    46: (2185, 1345),     # Garganta: atravessa a borda a oeste, onde o rio sai da cratera
}

# ------------------------------------------------------------------ os pontos novos (coordenada nova, 3072 x 3072)
NOVOS = [
    # Faixa norte: a borda das Florestas (oeste) e o sopé das montanhas da Fortaleza (níveis 2 a 9)
    [51, "G", "Aldeia dos carvoeiros", 1000, 250, "No sopé, faz o carvão das forjas da Fortaleza. Fumaça o dia inteiro; o chefe deve à Fortaleza mais do que o carvão paga."],
    [52, "Q", "Posto da Fortaleza", 1450, 90, "A aduana dos mineiros no pé do passo: tudo o que desce das montanhas paga aqui. Um fiscal vende salvo-conduto falso."],
    [53, "E", "Lago do degelo", 660, 190, "Lago gelado no sopé; no fundo, uma carroça imperial com a carga intacta."],
    [54, "C", "Fenda do sopé", 1260, 360, "Uma fenda funda na encosta, onde algo grande hiberna."],
    [55, "Q", "Marco da fronteira", 250, 330, "Os arqueiros das Florestas não deixam ninguém passar. Uma família de refugiados quer atravessar; alguém tem de negociar."],
    [56, "E", "Tronco colossal caído", 520, 470, "Uma árvore colossal tombada faz ponte sobre o afluente; dentro do tronco oco, uma casa abandonada."],
    [57, "E", "Enseada dos naufrágios", 330, 110, "Cascos de navios do Arquipélago que a corrente traz e deixa aqui."],
    [58, "Q", "Pastagem de verão", 1750, 300, "Vaqueiros da Casa da Ponte e mineiros da Fortaleza brigam pelo pasto. Quem mudou o marco de pedra?"],
    [59, "E", "Passo dos clãs", 2150, 90, "O passo velho para os Clãs do norte: ponte de corda, gelo e um altar dos clãs."],
    # Faixa sul: a transição para o Deserto de cinzas, onde o capim vira cinza (níveis 3 a 12)
    [60, "G", "Vila da cinza", 850, 2800, "A última vila do Reino antes do Deserto. Capim cinza, poços fundos, as caravanas param. Vive de água e de guia."],
    [61, "Q", "Poço das caravanas", 1350, 2900, "Um poço imperial no capim cinza. Alguém envenenou a água, e as caravanas culpam a vila."],
    [62, "Q", "Caravana atacada", 560, 2960, "Carroças queimadas na estrada. Um sobrevivente escondido diz que os atacantes eram do Porto, não do deserto."],
    [63, "E", "Marcos das léguas", 1720, 2700, "A estrada imperial antiga, com marcos de pedra que contam as léguas até a capital imperial. O último foi arrancado."],
    [64, "C", "Ninho dos abutres de cinza", 1150, 3010, "Num pilar de pedra no capim cinza; os ossos em volta não são só de bicho."],
    [65, "E", "Praia de cinza", 350, 2760, "A areia fica cinza para o sul; um navio encalhado meio coberto."],
    [66, "G", "Forte da fronteira sul", 1100, 2620, "O forte da Coroa que vigia a estrada do Deserto. Meia guarnição, o resto foi mandado ao leste; o capitão vende o silêncio."],
    [67, "C", "Toca dos escorpiões de cinza", 2000, 2950, "Onde os contratos da Guilda mandam caçar os escorpiões de cinza."],
    [68, "Q", "A leitora das caravanas", 1500, 2560, "Uma leitora de sorte que segue as caravanas. Ela soube da Mácula antes de todo mundo."],
    [69, "E", "Costelas de pedra", 680, 2640, "Costelas de pedra de algo enorme saindo do capim cinza; arcos naturais e mirante."],
    # Planalto alargado (níveis 5 a 10)
    [70, "G", "Castelo da Ponte", 1380, 1700, "A sede da Casa da Ponte, na beira do planalto: a família que cobra a única subida e quer a Marca vazia."],
    [71, "Q", "Forca da Ponte", 1640, 1520, "A Ponte enforca contrabandistas na encruzilhada do planalto. Um dos enforcados ainda fala: o Véu é fino aqui."],
    [72, "Q", "Feira do gado", 1560, 2080, "O mercado do planalto, onde se vende de tudo, até o que veio da Marca."],
    [73, "C", "Sumidouro", 1700, 2300, "O rio do planalto some num buraco e corre por baixo, até a mina funda da vila mineira."],
    [74, "E", "Santuário afundado", 1300, 2330, "Um templo imperial que afundou no capim (transplante do ensaio, se encaixar)."],
    [75, "E", "Labirinto de fendas", 2050, 2400, "Platô rachado em labirinto; no centro, a clareira com a ruína (transplante do ensaio, se encaixar)."],
    [76, "E", "Torre do sinal", 1900, 640, "A torre de fogo da Casa da Ponte, que acende quando a mancha avança. Faz um mês que ninguém acende."],
    [77, "Q", "Carroça do ferreiro andarilho", 1330, 1000, "Conserta armas em troca de notícias do leste."],
    # Terras altas alargadas (níveis 10 a 15)
    [78, "E", "Mirante da queda", 1770, 1330, "O primeiro lugar de onde se vê o Fragmento inteiro: a vista que explica o mapa."],
    [79, "G", "Acampamento da Inquisição", 2050, 1900, "A Igreja quer a cratera selada; aqui prepara o selo, com fiéis e prisioneiros."],
    [80, "E", "Campo de destroços", 2150, 760, "Pedaços da cidade imperial espalhados pelas terras altas: colunas, uma fonte inteira, uma porta de pé sozinha."],
    [81, "Q", "A velha da mancha", 2330, 2050, "Mora dentro da mancha e não esquece. Ela diz por quê."],
    [82, "C", "Ninho na borda", 3000, 880, "Algo faz ninho no alto da borda leste e caça dentro da cratera."],
    [83, "E", "Escada dos gigantes", 2700, 520, "Degraus naturais de basalto que sobem a 2ª escarpa: a subida norte para a borda."],
    [84, "E", "Sino da casa extinta", 2950, 1900, "A torre do sino da casa extinta, inclinada. O sino toca sozinho quando a mancha cresce."],
    # Cratera (níveis 13 a 15)
    [85, "E", "Bairro caído", 2400, 1150, "Um bairro que se soltou do Fragmento na queda: ruas de lado, poços de pé."],
    [86, "C", "Cripta imperial", 2760, 1230, "A entrada fica sob o Fragmento: a dungeon do fim do ato. Veio junto com o pedaço que caiu."],
    # Mar
    [87, "C", "Ilhota dos contrabandistas", 110, 2330, "No mar, ao sul do Porto: o depósito de cristais antes de entrarem na cidade."],
]

# ------------------------------------------------------------------ traçados do rascunho v2 (coordenada velha)
COSTA_V2 = [[250, 0], [210, 150], [150, 300], [110, 470], [150, 560], [95, 700], [130, 850], [170, 1000],
            [150, 1120], [175, 1200], [160, 1300], [205, 1450], [250, 1600], [235, 1800], [290, 2048]]
COSTA_NORTE = [(300, 0), (330, 130), (290, 330)]          # coordenada nova, antes do primeiro ponto velho
COSTA_SUL = [(330, 2760), (390, 2950), (430, 3071)]        # coordenada nova, depois do último

RIO_V2 = [[2150, 930], [2010, 880], [1900, 860], [1760, 830], [1600, 860], [1480, 860], [1400, 850], [1250, 890],
          [1160, 900], [1010, 900], [930, 960], [880, 990], [800, 1040], [700, 1080], [600, 1100], [520, 1120],
          [420, 1150], [330, 1180], [220, 1215], [160, 1225]]
AFLUENTE_V2 = [[360, 280], [390, 450], [430, 620], [450, 800], [470, 960], [510, 1110]]
CORREGO_MESA_V2 = [[800, 430], [760, 520], [700, 600], [640, 720], [600, 860], [620, 1000], [600, 1100]]

ESTRADAS_V2 = {
    "estrada do rio (a main quest)": [[220, 1215], [360, 1160], [520, 1120], [700, 1060], [880, 990], [1010, 900],
                                      [1160, 900], [1300, 880], [1400, 850], [1560, 880], [1650, 1000], [1820, 960],
                                      [1960, 880], [2150, 800]],
    "estrada do norte: capital, Solar, Socalcos, escadaria da Abadia": [[880, 990], [780, 820], [700, 640], [860, 600],
                                                                         [980, 590], [960, 360]],
    "estrada do sul: vau, Encruzilhada, Deserto": [[520, 1120], [600, 1300], [640, 1480], [620, 1700], [600, 2048]],
    "estrada da costa: Encruzilhada ao Porto": [[640, 1480], [420, 1500], [250, 1450], [220, 1215]],
    "estrada da costa norte: Porto, Farol, Bosque": [[220, 1215], [170, 1000], [140, 700], [135, 520], [260, 400],
                                                     [360, 260]],
    "estrada da mina: capital, Torre afogada, vila mineira": [[880, 990], [960, 1200], [1000, 1350], [1180, 1480]],
    "estrada leste: cratera ao Pântano": [[2150, 800], [2350, 900], [2500, 1000], [2559, 1010]],
}
# Estradas novas, em coordenada nova
ESTRADAS_NOVAS = {
    "estrada do sul até a Vila da cinza e o Deserto": [(600, 2560), (700, 2700), (850, 2800), (900, 3071)],
    "estrada do forte": [(640, 2440), (900, 2560), (1100, 2620), (1500, 2560), (1720, 2700), (2000, 3071)],
    "estrada da Fortaleza: Abadia, carvoeiros, posto": [(960, 900), (1000, 600), (1000, 250), (1450, 90), (1500, 0)],
    "estrada do castelo: pedágio ao Castelo da Ponte e à feira": [(1230, 1460), (1380, 1700), (1560, 2080),
                                                                   (1700, 2300)],
}

LAGOS = {
    "lago da Torre afogada": ((1000, 1862), 70, 60),
    "lagoa dos sapos": ((430, 2112), 55, 32),
    "lago negro (no fundo da cratera)": ((2600, 1500), 140, 75),
    "lago do degelo": ((660, 190), 80, 45),
}

# ------------------------------------------------------------------ montar


def pontos():
    pts = []
    for n, t, nome, x, y, g in V2:
        p = AJUSTE.get(n) or transformar(x, y)
        pts.append((n, t, nome, p, g))
    for n, t, nome, x, y, g in NOVOS:
        pts.append((n, t, nome, (x, y), g))
    return pts


def elipse(c, rx, rz, n=16):
    return [[round(c[0] + rx * math.cos(i / n * math.pi * 2)), round(c[1] + rz * math.sin(i / n * math.pi * 2))]
            for i in range(n)]


def marcas():
    ms = []

    def nova(**m):
        ms.append({"id": f"ia{len(ms) + 1:04d}", "autor": "ia", "estado": "proposta", **m})

    for n, t, nome, p, g in pontos():
        nova(tipo="alfinete", pontos=[list(p)], texto=f"{n}. {nome}: {g}", poi={"n": n, "tipo": t})
    costa = COSTA_NORTE + [transformar(x, y) for x, y in COSTA_V2] + COSTA_SUL
    nova(tipo="linha", classe="costa", pontos=[list(p) for p in costa],
         texto="Costa oeste: o mar fica a oeste da linha.")
    for raio, amp, sem, nome in ((R1, .05, 1.3, "1ª escarpa: da planície (y 62-75) ao planalto (110-125)"),
                                 (R2, .06, 2.7, "2ª escarpa: do planalto às terras altas (150-165)"),
                                 (R_RIM, .05, .4, "Borda da cratera (~180); dentro, o fundo em ~120")):
        for i, ped in enumerate(pedacos_dentro(anel(*C1, raio, amp, sem))):
            nova(tipo="linha", classe="escarpa", pontos=[list(p) for p in ralo(ped, 90)],
                 texto=nome + (f" (trecho {i + 1})" if i else ""))
    mesa = [(round(960 + 190 * (1 + .08 * math.sin(4 * a + 1) + .05 * math.sin(9 * a)) * math.cos(a)),
             round(922 + 190 * (1 + .08 * math.sin(4 * a + 1) + .05 * math.sin(9 * a)) * math.sin(a)))
            for a in (i / 24 * math.pi * 2 for i in range(25))]
    nova(tipo="linha", classe="escarpa", pontos=[list(p) for p in mesa],
         texto="A Mesa da Abadia: platô isolado de paredes de pedra (topo ~140); os Socalcos na face sul.")
    nova(tipo="linha", classe="rio", pontos=[list(p) for p in linha_transformada(RIO_V2)],
         texto="Rio principal: do lago negro, pela Garganta e pelo planalto, desce a 1ª escarpa no pedágio, "
               "passa pela ilha da catedral e pelo vau e chega à foz no Porto.")
    nova(tipo="linha", classe="rio", pontos=[list(p) for p in linha_transformada(AFLUENTE_V2)],
         texto="Afluente: nasce no Bosque do Círculo e encontra o principal no vau.")
    nova(tipo="linha", classe="rio", pontos=[list(p) for p in linha_transformada(CORREGO_MESA_V2)],
         texto="Córrego da Mesa: cai pela face oeste (a cachoeira parada) e desce ao rio.")
    for nome, pts in ESTRADAS_V2.items():
        pts = [p if dentro(p) else (min(p[0], LADO - 1), min(p[1], LADO - 1)) for p in linha_transformada(pts, 90)]
        nova(tipo="linha", classe="estrada", pontos=[list(p) for p in pts], texto=nome[0].upper() + nome[1:] + ".")
    for nome, pts in ESTRADAS_NOVAS.items():
        nova(tipo="linha", classe="estrada", pontos=[list(p) for p in pts], texto=nome[0].upper() + nome[1:] + ".")
    for nome, (c, rx, rz) in LAGOS.items():
        nova(tipo="area", classe="lago", pontos=elipse(c, rx, rz), texto=nome[0].upper() + nome[1:] + ".")
    return ms


def formas() -> str:
    """O fundo provisório: só para a página mostrar os degraus. O relevo de verdade é a M1."""
    costa = COSTA_NORTE + [transformar(x, y) for x, y in COSTA_V2] + COSTA_SUL
    mar = [[-900, -900]] + [[x, y] for x, y in [(costa[0][0], -900)] + costa + [(costa[-1][0], 3900)]] + [[-900, 3900]]

    def fl(pts):
        return "[" + ", ".join(f"[{x}, {y}]" for x, y in pts) + "]"
    r1 = anel(*C1, R1, .05, 1.3, 64)[:-1]
    r2 = anel(*C1, R2, .06, 2.7, 64)[:-1]
    rim = anel(*C1, R_RIM, .05, .4, 48)[:-1]
    fundo = anel(*C1, R_RIM - 45, .05, .4, 48)[:-1]
    mesa = [(round(960 + 190 * math.cos(i / 24 * math.pi * 2)), round(922 + 190 * math.sin(i / 24 * math.pi * 2)))
            for i in range(24)]
    return f"""# FUNDO PROVISÓRIO da Campina nova (M0 de docs/CAMPINA_ESCULTURA.md), gerado por rascunho/mapa_v3.py.
# Só para a Mesa mostrar os degraus por baixo das marcas: degraus lisos, sem escarpa de verdade, sem água.
# O relevo de verdade é a M1 (escarpas quebradas, regra 0 da carta). Não esculpir em cima disto.
itens:
  - id: planicie
    pincel: base
    altura: 70
    ondulacao: 6
    comprimento: 420
    miudo: 1.0

  # o sopé das montanhas da Fortaleza, ao norte (fora da vitrine): a faixa norte sobe para ele
  - id: sope_do_norte
    pincel: serra
    pontos: [[-900, -260], [600, -200], [1500, -280], [2400, -220], [3900, -260]]
    largura: 520
    altura: 150

  - id: mar_do_oeste
    pincel: mar
    pontos: {fl(mar)}
    profundidade: 18
    praia: 12

  - id: planalto
    pincel: planalto
    pontos: {fl(r1)}
    topo: 116
    borda: penhasco
    patamar: false

  - id: terras_altas
    pincel: planalto
    pontos: {fl(r2)}
    topo: 156
    borda: penhasco
    patamar: false

  - id: borda_da_cratera
    pincel: planalto
    pontos: {fl(rim)}
    topo: 180
    borda: suave

  - id: cratera
    pincel: colina
    pontos: {fl(fundo)}
    altura: -58

  - id: mesa_da_abadia
    pincel: planalto
    pontos: {fl(mesa)}
    topo: 140
    borda: penhasco
    patamar: false
"""


def main(seco: bool) -> int:
    ms = marcas()
    tipos = {}
    for n, t, nome, p, g in pontos():
        tipos[t] = tipos.get(t, 0) + 1
        if not dentro(p):
            print(f"FORA: {n} {nome} {p}")
    # pontos muito perto um do outro
    ps = pontos()
    for i, a in enumerate(ps):
        for b in ps[i + 1:]:
            d = math.hypot(a[3][0] - b[3][0], a[3][1] - b[3][1])
            if d < 90:
                print(f"perto: {a[0]} {a[2]} e {b[0]} {b[2]} ({d:.0f} blocos)")
    print(f"{len(ps)} pontos {tipos}; {len(ms)} marcas")
    for n, t, nome, p, g in ps:
        r = math.hypot(p[0] - C1[0], p[1] - C1[1])
        faixa = ("cratera" if r < R_RIM else "terras altas" if r < R2 else "planalto" if r < R1
                 else "norte" if p[1] < 450 else "sul" if p[1] > 2560 else "planície")
        print(f"  {n:3d} {t} {nome:40s} {p}  {faixa}")
    if not seco:
        (VITRINE / "marcas.json").write_text(
            '{"formato": 1, "marcas": [\n' + ",\n".join(json.dumps(m, ensure_ascii=False) for m in ms) + "\n]}\n",
            encoding="utf-8")
        (VITRINE / "terreno" / "formas.yaml").write_text(formas(), encoding="utf-8")
        print("gravado: marcas.json e terreno/formas.yaml")
    return 0


if __name__ == "__main__":
    sys.exit(main("--seco" in sys.argv))
