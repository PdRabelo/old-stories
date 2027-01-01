"""A Ponte do Pedágio: um dorso de pedra sobre o rio, com uma torre montada em cima. Quem passa, paga.

Ficha: a Casa da Ponte cobra passagem (docs/ATO_1.md). De longe se leem duas coisas: o lombo comprido que curva, e a torre fora do centro,
com o telhado de cobre velho. Os arcos são desiguais, o maior no meio do rio. Cada pé corta a água em bico e sobe até virar um refúgio no
parapeito. As casinhas de quem vive do pedágio cresceram para fora do tabuleiro, em mãos-francesas.

Referência de porte: a represa real e a torre de tambor do Wynncraft (o método, em mesa/obra/porte.py), não a forma.

Coordenadas locais: a ponte corre de oeste (x=-48) a leste (x=48); o lado do sul é o de jusante, o das casinhas. y=0 é o chão das margens.
"""

from __future__ import annotations

import math

from mesa.obra.arremate import arrematar
from mesa.obra.encaixe import agua_de_teste, terreno_de_teste
from mesa.obra.forma import Espinha, Fatias
from mesa.obra.feicao import parede_de_nichos, piso_em_faixas
from mesa.obra.kit import DIRS, Obra, S, papel
from mesa.obra.mobilia import (Canto, bancada, cama, deposito, enxergas, estandarte, estante, leitura, lustre, mercadoria, mesa_posta, pousar, roda, tapete, vela)
from mesa.obra.porte import Lados, Quadra, Tambor, arco, caracol, chanfrar, degrade, manchas, na_beira, patamar, remate, vestir
from mesa.obra.telhado import Telhado, cheio

AGUA, LEITO = -9, -14
MEIA = 4.6                                         # meia largura do tabuleiro
PILARES = ((6, 4.0), (19, 2.0), (34, 2.5), (62, 6.5), (81, 2.0), (93, 4.0))      # (onde, meia largura): arcos de 7, 10,5, 19, 10,5 e 6
TORRE = 3                                          # o pilar que carrega a torre

PALETAS = {
    # tufo esverdeado, ardósia no fundo, cobre velho no alto
    "cobre": dict(pedra="tuff_brick", escura="deepslate_brick", clara="stone_brick", vivo="waxed_oxidized_cut_copper", telha="waxed_oxidized_cut_copper",
                  risco="dark_oak", madeira="dark_oak", piso={"tuff_brick": 5, "polished_tuff": 4, "tuff": 2}),
    # barro quente, madeira escura, cobre novo
    "barro": dict(pedra="mud_brick", escura="deepslate_tile", clara="polished_granite", vivo="waxed_cut_copper", telha="dark_oak",
                  risco="waxed_cut_copper", madeira="spruce", piso={"mud_brick": 5, "packed_mud": 4, "granite": 1}),
}
PALETA = "cobre"

VISTAS = {
    "rua": dict(olho=[-58, 3.5, 34], alvo=[2, 6, -2], fov=66),
    "margem": dict(olho=[-30, -6.5, 30], alvo=[4, 4, 0], fov=72),
    "lado": dict(olho=[0, 4, 74], alvo=[0, 7, 0], fov=66),
    "arco": dict(olho=[-9, -7.2, 21], alvo=[6, 2, 0], fov=76),
    "tabuleiro": dict(olho=[-22, 7.6, -1.4], alvo=[13, 14, 0.5], fov=74),
    "portao": dict(olho=[1, 9.4, 1.6], alvo=[14, 14, -0.5], fov=84),
    "casinhas": dict(olho=[-20, 7, 27], alvo=[-2, 7, 4], fov=62),
    "alto": dict(olho=[-50, 44, 58], alvo=[4, 6, 0], fov=54),
    "noite": dict(olho=[-58, 3.5, 34], alvo=[2, 6, -2], fov=66, noite=True),
}


def construir() -> Obra:
    o = Obra("ponte_do_pedagio")
    o.frente = "sul"
    o.leva_terreno = True
    cor = PALETAS[PALETA]
    bloco = lambda fam: S(cheio(fam))
    escada = lambda fam, f, half="bottom": S(f"{fam}_stairs", facing=f, half=half, shape="straight", waterlogged=False)
    eixo = Espinha([(-50, 7), (-26, 1), (-2, -1.5), (14, -1), (30, 0), (50, 6)], MEIA)
    L = eixo.comprimento
    lados = Lados(eixo, [a for a, _ in PILARES])

    # a superfície por onde se anda: o lombo, mais alto sobre o arco grande, e chato debaixo da torre
    tabuleiro = patamar(lambda a: 8.5 * max(0.0, math.sin(math.pi * min(1, max(0, a / L)))) ** 1.15, PILARES[TORRE][0], 9, 8.0)

    # ================================================================ o vale de teste
    def chao(x, z):
        """Um remanso: fecha em curva nas duas pontas do campo de teste, e a beira é recortada (menos onde a ponte encosta)."""
        d = math.hypot(x + 0.10 * z + 3 * math.sin(z / 17) - 1, 1.4 * max(0.0, abs(z - 7) - 22))
        d += min(1.0, max(0.0, abs(z) - 9) / 8) * 13 * (o.ruido("recorte", x, z, 10) - 0.5)
        g = LEITO + 1.5 * o.ruido("leito", x, z, 9) if d < 30 else LEITO + (d - 30) / 12 * 14
        if d > 32 and abs(z) > 9 and o.ruido("lasca", x, z, 6) > 0.5:                # aqui o barranco quebra em laje, ali ele escorre
            g = 3 * round(g / 3)
        return round(min(-1 + 0.8 * o.ruido("margem", x, z, 8) * (d > 46), g))
    terreno_de_teste(o, chao, -62, 62, -44, 58, fundo=LEITO - 3)
    agua_de_teste(o, AGUA)
    for (x, z), g in o.chao.items():                                                # o barranco é de pedra, com capim só no alto
        if (x, z) not in o.agua and min(o.g(x + i, z + j) for i, j in DIRS.values()) < g < -1 and o.terreno:
            o.terreno[x, g, z] = S("stone" if o.ruido("barranco", x, z, 4) < 0.5 else "andesite" if o.ruido("barranco", x, z, 4) < 0.68 else "tuff")

    # ================================================================ os arcos
    vaos = []
    for (a0, m0), (a1, m1) in zip(PILARES, PILARES[1:]):
        meia = (a1 - m1 - a0 - m0) / 2
        c = a0 + m0 + meia
        alto = tabuleiro(c) - 3.2                                                    # a chave fica 3 abaixo de quem passa
        flecha = min(alto - AGUA - 1, meia * 1.12)
        vaos.append((c, meia, arco(alto - flecha, flecha, meia, pontudo=0.18), alto - flecha))

    def no_vao(a, y):
        """Quantos blocos falta para a borda do arco mais próximo (negativo: dentro do vão)."""
        return min(f(a - c, y) for c, m, f, _ in vaos)

    def na_aduela(a, y):
        """O anel de pedra clara em volta do arco (não a ombreira reta que desce até a água)."""
        return any(0 <= f(a - c, y) < 1.8 and y >= nasce for c, _, f, nasce in vaos)

    def topo(v):
        return round(2 * tabuleiro(v.s)) / 2

    def relevo(v, y):
        h, w = topo(v), PILARES[v.i][1]
        k = y - math.ceil(h)                                                         # 0: a fiada logo acima do piso (o parapeito)
        if k > 0 or no_vao(v.s, y) < 0:
            return None
        bico = max(0.0, w + 2.4 - v.u) if v.i not in (0, len(PILARES) - 1) else 0.0
        if y <= AGUA + 1:
            return 0.9 + bico + (1.0 if y <= AGUA - 1 else 0.0)
        if y <= AGUA + 4:                                                            # o bico recua em degraus até virar pilar
            return max(0.0, 0.9 + bico - 1.1 * (y - AGUA - 1)) if v.u < w + 2.4 else 0.0
        refugio = 2.1 * max(0.0, 1 - (v.u / 2.7) ** 2)
        if k >= -1:
            return 1.5 + refugio
        if k == -2:
            return 0.9 + 0.8 * refugio
        if v.u <= 1.5:
            return 1.5
        return 0.9 if na_aduela(v.s, y) else 0.0                                     # o anel do arco salta do pano

    def na_borda(x, z):
        """A última coluna antes do vazio, dos dois lados da pista (nas pontas a pista fica aberta)."""
        def fora(p):
            u = min(abs(p.a - a) for a, _ in PILARES)
            return p.beira > 1.5 + 2.1 * max(0.0, 1 - (u / 2.7) ** 2)
        return any(fora(eixo.local(x + i, z + j)) for i, j in DIRS.values())

    pano = degrade(o, "pano", [(LEITO, cor["escura"]), (AGUA + 3, cor["escura"]), (AGUA + 5, cor["pedra"])], 1.4)

    def material(v, y, r):
        k = y - math.ceil(topo(v))
        if k == -1 and na_borda(v.x, v.z):
            return cor["vivo"]
        if k >= -2:
            return cor["pedra"]
        q = no_vao(v.s, y)
        if v.n > 0 and na_aduela(v.s, y):
            return cor["clara"]
        if v.u <= 1.5 and v.n > 0 or y <= AGUA + 4:
            return pano(v.x, y, v.z)
        return cor["escura"] if v.n > -1 and q >= 1.5 and k < -3 else cor["pedra"]
    colunas = [(x, z) for x, z in lados.colunas(7.5)]
    corpo = {}
    for x, z in colunas:                                                            # o topo do corpo segue o lombo; o parapeito só na beira
        v = lados.ler(x, z)
        cima = math.ceil(topo(v)) - 1
        corpo |= vestir(o, lados, [(x, z)], max(o.g(x, z) - 1, LEITO - 1), cima, relevo, material)
        if relevo(v, cima + 1) is not None and v.n <= relevo(v, cima + 1) and na_borda(x, z) and 2 < v.s < L - 2:
            o.por(x, cima + 1, z, bloco(cor["pedra"]))
    chanfrar(o, corpo, onde=lambda x, y, z: lados.ler(x, z).n > 0.3, cima=False, familia=lambda x, y, z, f: cor["pedra"] if f == cor["vivo"] else f)
    chanfrar(o, corpo, onde=lambda x, y, z: lados.ler(x, z).n > 0.3 and y <= AGUA + 6, baixo=False)

    # ================================================================ o piso: placas largas, e meia laje onde o lombo sobe
    lajota = manchas(o, "lajota", cor["piso"], 5.0)
    o.pisos = []
    o.passeio |= {(x, math.ceil(topo(lados.ler(x, z))), z) for x, z in colunas}
    tem_laje = lambda f: f not in ("packed_mud",)
    for x, z in colunas:
        v = lados.ler(x, z)
        h, y = topo(v), math.ceil(topo(v)) - 1
        if (x, y, z) not in corpo or o.cheio(x, y + 1, z) or corpo[x, y, z] == cor["vivo"]:
            continue
        fam = cor["pedra"] if v.n > -1.2 else lajota(x, z)
        if h < y + 1:
            o.por(x, y, z, S(f"{fam if tem_laje(fam) else cor['pedra']}_slab", type="bottom", waterlogged=False))
        else:
            o.por(x, y, z, bloco(fam))

    # ================================================================ os pináculos dos refúgios, com a luz
    for i, (a, w) in enumerate(PILARES):
        for lado in (-1, 1):
            if i == TORRE:
                continue
            x, z = (round(q) for q in eixo.em(a / L, lado, MEIA + 2.4))
            y = max((yy for yy in range(-4, 16) if o.cheio(x, yy, z)), default=None)
            if y is None:
                continue
            for dx in (-1, 0, 1):
                for dz in (-1, 0, 1):
                    if o.cheio(x + dx, y - 1, z + dz) and lados.ler(x + dx, z + dz).n > 0.4:
                        o.por(x + dx, y, z + dz, bloco(cor["pedra"]))
            remate(o, x, y + 1, z, cor["vivo"], alto=1, ponta=S("lantern", hanging=False, waterlogged=False))
    _torre(o, cor, eixo)
    for x in range(-50, 50, 4):                                                     # por baixo da pista, acompanhando o lombo
        alto = min(tabuleiro(eixo.local(x + k, 0).a) for k in range(4)) - 3
        if alto > -4:
            o.so_de_ver(x, LEITO - 2, -30, x + 3, math.floor(alto), 40, "os degraus dos pés da ponte e a margem debaixo dos arcos")
    for k in (dict(x0=-14, x1=-8, fundo=6, lado=1, alto=5, perfil=[2, 3, 3, 2]), dict(x0=-3, x1=1, fundo=5, lado=1, alto=3, perfil=[2, 2, 3]),
              dict(x0=-13, x1=-8, fundo=5, lado=-1, alto=3, perfil=[2, 3, 3]), dict(x0=22, x1=27, fundo=5, lado=1, alto=4, perfil=[3, 3, 2])):
        _casinha(o, cor, eixo, tabuleiro, **k)
    _tabuleiro(o, eixo, tabuleiro)
    arrematar(o, guarda=f"{cor['madeira']}_fence", mourao=S("stripped_dark_oak_log", axis="y"))
    return o


def _torre(o: Obra, cor, eixo):
    """A torre do pedágio, montada no pé mais largo: portão embaixo, pano calmo no meio, salão de madeira que salta em cima, telhado de sino.
    Na quina do noroeste, a torrinha da escada, mais alta que tudo."""
    bloco = lambda fam: S(cheio(fam))
    escada = lambda fam, f, half="bottom": S(f"{fam}_stairs", facing=f, half=half, shape="straight", waterlogged=False)
    cx, cz = (round(q) for q in eixo.em(PILARES[TORRE][0] / eixo.comprimento))
    H, MEIO, SALA = 8, 8 + 12, 8 + 23                                               # o piso da pista, o da guarda e o do salão (superfícies)
    BEIRAL = SALA + 6
    Q = Quadra(cx, cz, 5, 7, em_z=(0,))
    esc = (cx - 6, cz - 7)                                                          # o eixo da torrinha
    E = Tambor(*esc, 3.5, 6, giro=15)
    o.pisos = sorted({*o.pisos, H, MEIO, SALA})
    portao = arco(H + 4, 3.4, 2.7, pontudo=0.25)

    def relevo(v, y):
        if y < H - 2:
            return 1.0
        if abs(v.lado) == 1 and y >= H and portao(v.s, y) < 0:
            return None
        if y >= SALA - 4:                                                           # o salão avança sobre cachorros
            k = y - (SALA - 4)
            return (0.0 if k == 0 and v.u > 1.1 else 1.0 if k <= 1 and v.u > 1.1 else 2.0) if k < 3 else 2.0
        if v.u <= 1.5:
            return 1.0
        if abs(v.lado) == 1 and y < H + 9:                                          # em volta do portão a parede é cheia
            return 1.0 if portao(v.s, y) < 1.6 else 0.0
        return 0.0 if y in (H + 9, H + 10) else -1.0                                # o pano recuado

    def material(v, y, r):
        if y == SALA - 1 and na_beira(Q, relevo, v.x, v.z, y):
            return cor["vivo"]
        if abs(v.lado) == 1 and H <= y < H + 9 and 0 <= portao(v.s, y) < 1.6 and v.n > 0 and y >= H + 3:
            return cor["clara"]
        if r < 0:
            return cor["escura"]
        return cor["pedra"]
    corpo = vestir(o, Q, Q.colunas(3), AGUA + 3, SALA - 1, relevo, material, oco=None)
    dentro = [(x, z) for x, z in Q.colunas(0) if abs(x - cx) <= 3 and abs(z - cz) <= 5]
    for x, z in dentro:                                                             # o oco: a sala da guarda
        for y in range(MEIO, SALA - 3):
            o.ar(x, y, z)
            corpo.pop((x, y, z), None)
        o.por(x, MEIO - 1, z, bloco(cor["madeira"]))
    for x, z in Q.colunas(2):                                                       # o piso do salão
        if Q.ler(x, z).n <= 1:
            o.por(x, SALA - 1, z, bloco(cor["madeira"]))
    chanfrar(o, corpo, onde=lambda x, y, z: Q.ler(x, z).n > -0.5 and y > H + 8, cima=False,
             familia=lambda x, y, z, f: cor["pedra"] if f == cor["vivo"] else f)
    for x in range(cx - 7, cx + 8):                                                 # o teto do túnel e a grade erguida
        if x in (cx - 4, cx + 4):
            for z in range(cz - 2, cz + 3):
                for y in range(H + 5, H + 8):
                    if not o.cheio(x, y, z) and portao(z - cz, y) < 0:
                        o.por(x, y, z, S("iron_bars"))
    for x in (cx - 1, cx + 2):
        o.por(x, H + 6, cz, S("lantern", hanging=True, waterlogged=False)) if o.cheio(x, H + 7, cz) else None

    # ---------------------------------------------------------------- as seteiras do pano, altas e finas
    for lado, (dx, dz) in DIRS.items():
        for s in ((-3, 3) if dx else (-2, 3)):
            x, z = (cx + dx * 4, cz + s) if dx else (cx + s, cz + dz * 6)
            for y in range(MEIO + 1, MEIO + 5):
                o.por(x, y, z, S("glass_pane"))
                for k in (1, 2):
                    if (x - dx * k, z - dz * k) not in dentro:
                        o.ar(x - dx * k, y, z - dz * k)

    # ---------------------------------------------------------------- o salão: madeira e reboco, janela em toda a volta
    parede = [(x, z) for x, z in Q.colunas(2) if Q.ler(x, z).n == 1]
    for x, z in parede:
        v = Q.ler(x, z)
        s = round(v.s)
        poste = s % 3 == 0 or abs(v.s) >= (7 if abs(v.lado) == 1 else 5) + 1
        for y in range(SALA, BEIRAL + 1):
            k = y - SALA
            o.por(x, y, z, S("stripped_dark_oak_log", axis="y") if poste else S(f"{cor['madeira']}_planks") if k in (0, 5, 6) else S("glass_pane") if k in (1, 2, 3)
                  else papel("reboco"))
    o.comodo("salao", cx - 5, SALA, cz - 2, cx + 5, BEIRAL, cz + 7)

    # ---------------------------------------------------------------- o telhado de sino, com a linha escura, e as trapeiras
    tel = Telhado()
    tel.volume("torre", cx - 8, cx + 8, cz - 10, cz + 10, BEIRAL, forma="quatro_aguas", perfil=[1, 2, 2, 3, 4, 5, 6, 6, 4], telha=cor["telha"],
               forro=S("spruce_planks"), pontas=True)
    furo = {c for c in E.colunas(3.6)}
    tel.excluir(furo)
    tel.assentar(o, contorno=cor["risco"], onde=("espigao", "cumeeira"))
    for z in (cz - 2, cz + 2):                                                      # os remates da cumeeira
        y = tel.topo(cx, z)
        o.por(cx, y, z, bloco(cor["risco"]))
        for k in range(1, 3):
            o.por(cx, y + k, z, bloco(cor["risco"]))
        o.por(cx, y + 3, z, S("dark_oak_fence", waterlogged=False))
        o.por(cx, y + 4, z, S("lightning_rod", facing="up", powered=False, waterlogged=False))

    # ---------------------------------------------------------------- a torrinha da escada
    ALTO = BEIRAL + 9

    def relevo_e(v, y):
        if y >= ALTO - 2:
            return [0.9, 1.5, 1.5][y - ALTO + 2]
        return 0.4 if y < H - 3 else 0.0

    def material_e(v, y, r):
        if y == ALTO - 1:
            return cor["vivo"]
        return cor["clara"] if y in (MEIO - 2, SALA - 2) and v.n > -1 else cor["pedra"]
    col = E.colunas(5.2)
    for x, z in E.colunas(2.45):                                                    # o vazio da escada vem antes: fura a torre
        for y in range(H, ALTO + 1):
            o.ar(x, y, z)
    torrinha = vestir(o, E, col, AGUA + 3, ALTO, relevo_e, material_e, oco=1.05)
    for x, z in E.colunas(2.45):
        for y in range(AGUA + 3, H):
            o.por(x, y, z, bloco(cor["pedra"]))
    chanfrar(o, torrinha, cima=False, familia=lambda x, y, z, f: cor["pedra"])
    a0 = math.radians(98)                                                            # começa na porta da pista e sobe no sentido da torre
    PASSO = 5.5
    for y in range(H, ALTO - 1):
        o.por(*esc[:1], y, esc[1], S("stripped_dark_oak_log", axis="y"))
    MIRANTE = SALA + 11
    o.pisos.append(MIRANTE)
    degraus = caracol(o, *esc, 0.8, 2.45, H, MIRANTE, cor["madeira"], passo=PASSO, giro=a0, sentido=-1)
    for x, z in E.colunas(2.45):                                                    # em cima, o mirante da agulha: uma abertura para cada lado
        if (x, z) != esc and not MIRANTE - 3.1 < max(degraus.get((x, z), [99])) <= MIRANTE:
            o.por(x, MIRANTE - 1, z, bloco(cor["madeira"]))
    for dx, dz in DIRS.values():
        for y in (MIRANTE + 1, MIRANTE + 2):
            o.por(esc[0] + 3 * dx, y, esc[1] + 3 * dz, S("glass_pane") if y > MIRANTE + 2 else None)
            o.ar(esc[0] + 3 * dx, y, esc[1] + 3 * dz)
    for dx, dz, f in ((1, 0, "east"), (-1, 0, "west"), (0, 1, "south"), (0, -1, "north")):                                       # a luz presa no mastro, acima de quem sobe
        for k in range(7):
            y = math.floor(H + ((a0 - math.atan2(dz, dx)) / (2 * math.pi) % 1 + k) * PASSO) + 3
            if y < MIRANTE + 2 and not o.cheio(esc[0] + dx, y, esc[1] + dz):
                o.por(esc[0] + dx, y, esc[1] + dz, papel("lanterna_parede", face="wall", facing=f))
    topo_t = lambda y: 4.7 * max(0.0, 1 - (y - ALTO - 1) / 16) ** 1.5 + 0.35
    Fatias(lambda y: (esc[0] - 0.9 * max(0, (y - ALTO - 6) / 8) ** 2, esc[1] + 0.4 * max(0, (y - ALTO - 6) / 8) ** 2), topo_t, ALTO + 1, ALTO + 17.5).erguer(
        o, lambda x, y, z: cor["risco"] if y == ALTO + 1 else cor["telha"], oco=1.3)
    for k, y in enumerate((H + 5, H + 10, H + 16, H + 21)):                         # a janelinha acompanha quem sobe
        ang = a0 - 2 * math.pi * ((y - 1 - H) / PASSO % 1)
        x, z = E.em(ang, 3.1)
        if Q.ler(x, z).n > 1:
            o.por(x, y, z, S("glass_pane"))
            o.por(x, y + 1, z, S("glass_pane"))
    x, z = esc[0] - 1, esc[1] + 3                                                   # a porta que dá na pista
    for y in (H, H + 1):
        for zz in (z, z + 1):
            o.ar(x, y, zz)
    for y, half in ((H, "lower"), (H + 1, "upper")):
        o.por(x, y, z, S(f"{cor['madeira']}_door", facing="north", half=half, hinge="left", open=False, powered=False))
    for piso in (MEIO, SALA):                                                       # e as que dão nas salas: um vão de dois por três, com verga, na quina
        for dx, dz in ((2, 1), (3, 1), (2, 2), (3, 2)):
            o.por(esc[0] + dx, piso - 1, esc[1] + dz, bloco(cor["madeira"]))
            for y in range(piso, piso + 3):
                o.ar(esc[0] + dx, y, esc[1] + dz)
        for dx, dz in ((3, 1), (2, 2)):
            o.por(esc[0] + dx, piso + 3, esc[1] + dz, S("stripped_dark_oak_log", axis="x"))
        for dx, dz in ((3, 0), (1, 3)):                                             # as ombreiras
            for y in range(piso, piso + 4):
                o.por(esc[0] + dx, y, esc[1] + dz, S("stripped_dark_oak_log", axis="y"))

    # ---------------------------------------------------------------- o que há dentro
    _salao(o, cx, cz, SALA)
    _guarda(o, cx, cz, MEIO)
    _tunel(o, cor, cx, cz, H)
    o.posto("cobrador", cx + 3, SALA, cz + 2, "west")
    fora = "os ressaltos da torre e o telhado, por fora"
    o.so_de_ver(cx - 7, H + 7, cz - 3, cx - 5, H + 12, cz + 7, fora)
    o.so_de_ver(cx + 5, H + 7, cz - 7, cx + 7, H + 12, cz + 7, fora)
    for a, b, c, d in ((cx - 7, cz - 3, cx - 7, cz + 9), (cx + 7, cz - 9, cx + 7, cz + 9), (cx - 7, cz + 9, cx + 7, cz + 9), (cx - 2, cz - 9, cx + 7, cz - 9)):
        o.so_de_ver(a, SALA, b, c, SALA + 1, d, fora)
    o.so_de_ver(cx - 4, MIRANTE, cz - 4, cx - 3, MIRANTE + 3, cz - 3, fora)
    for z in (cz - 8, cz + 7):
        o.so_de_ver(cx - 5, H - 3, z - 1, cx + 5, H - 2, z + 1, fora)
    o.so_de_ver(cx - 9, BEIRAL + 2, cz - 2, cx + 9, BEIRAL + 20, cz + 11, fora)
    o.so_de_ver(cx - 2, BEIRAL + 2, cz - 11, cx + 9, BEIRAL + 20, cz + 11, fora)
    o.posto("guarda", cx - 7, H, cz - 3, "west")


def _salao(o: Obra, cx, cz, y):
    """A casa das contas. Quem sobe dá de frente com o balcão; do lado de cá, o banco de quem espera; no fundo, a mesa onde comem os da casa; na quina, a
    gaiola do que ficou preso por falta de paga."""
    with o.em("salao"):
        for z in range(cz - 7, cz - 1):                                             # o balcão, com a passagem na ponta
            o.por(cx + 1, y, z, papel("balcao", facing="west", part="single"))
        o.por(cx + 1, y + 1, cz - 4, S("candle", candles=3, lit=True, waterlogged=False))
        o.por(cx + 1, y + 1, cz - 6, S("decorated_pot", facing="west", cracked=False, waterlogged=False))
        estante(Canto(o, cx + 3, y, cz - 7, "south"), larg=2, alto=3)               # os livros de quem já passou
        c = Canto(o, cx + 5, y, cz - 6, "west")
        leitura(c)
        for k in (4, 5):
            c.bloco(k, 0, 0, "chest", "frente", type="single", waterlogged=False)
        o.por(cx + 2, y, cz - 5, papel("banqueta", facing="west"))
        mesa_posta(Canto(o, cx + 2, y, cz + 6, "north"), larg=3, n=1)
        lustre(o, cx + 1, y + 4, cz + 4, braco=1)
        lustre(o, cx - 2, y + 4, cz - 2, braco=1)
        for k, z in enumerate((cz - 2, cz - 1, cz)):                                # o banco de quem espera a vez
            o.por(cx - 5, y, z, papel("banco", facing="east", part="single"))
        o.por(cx - 5, y, cz + 1, papel("cesto", face="floor", facing="east", look=2))
        tapete(o, cx - 3, cz - 3, cx - 1, cz, y, "green", "brown")
        cama(Canto(o, cx + 5, y, cz + 5, "west"), "orange", tapete="brown")
        for x in range(cx - 5, cx - 1):                                             # a gaiola, de grade de madeira, com o portãozinho
            for yy in range(y, y + 3):
                o.por(x, yy, cz + 3, S("dark_oak_fence_gate", facing="north", open=False, in_wall=False, powered=False) if x == cx - 3 and yy == y else
                      None if x == cx - 3 and yy == y + 1 else S("dark_oak_fence", waterlogged=False))
        for z in range(cz + 4, cz + 8):
            for yy in range(y, y + 3):
                o.por(cx - 2, yy, z, S("dark_oak_fence", waterlogged=False))
        g = Canto(o, cx - 3, y, cz + 7, "north")
        g.papel(2, 0, 0, "barril", face="floor")
        g.papel(1, 0, 0, "cesto", face="floor", look=1)
        g.papel(2, 0, 3, "cesto", face="floor", look=5)
        o.por(cx - 4, y, cz + 5, papel("roda", face="lying", facing="north", look=1))
    o.vida("a casa das contas", cx - 1, y, cz - 1, "contas", "o cobrador do pedágio, que dorme em cima do cofre",
           "a roda de carroça presa na gaiola: alguém não teve como pagar e seguiu a pé", (cx - 4, y, cz + 5))
    o.falta("cofre de ferro", cx + 5, y, cz - 1, "o cofre do pedágio, atrás do balcão")


def _guarda(o: Obra, cx, cz, y):
    """A sala da guarda: dois dormem, dois jogam. Um banco em cada seteira."""
    enxergas(Canto(o, cx + 3, y, cz - 4, "west"), quantas=3, passo=2)
    mesa_posta(Canto(o, cx - 1, y, cz + 1, "south"), larg=2, n=1, bancos=("tras",), posta=())
    o.por(cx - 1, y, cz + 3, papel("banqueta", facing="north"))
    o.por(cx + 1, y, cz + 3, papel("banqueta", facing="west"))                       # a que foi empurrada na hora da briga
    vela(Canto(o, cx - 1, y, cz + 2, "south"), 0, 1, 0, 4)
    deposito(Canto(o, cx + 3, y, cz + 5, "north"), larg=3, fundo=2, alto=2)
    for z in (cz - 2, cz - 1):
        o.por(cx - 3, y, z, papel("banco", facing="east", part="single"))
    bancada(Canto(o, cx + 1, y, cz - 5, "south"), ("barril", "chest"))
    o.por(cx - 3, y, cz, papel("cesto", face="floor", facing="east", look=1))
    for z, f, x in ((cz, "east", cx - 3), (cz - 1, "west", cx + 3), (cz + 4, "west", cx + 3)):
        o.por(x, y + 2, z, papel("lanterna_parede", face="wall", facing=f))
    estandarte(Canto(o, cx - 3, y, cz + 1, "east"), 0, 2, "orange")
    for x in range(cx - 3, cx + 4):                                                  # as vigas do piso de cima, à vista
        for z in (cz - 3, cz + 1, cz + 4):
            o.por(x, y + 7, z, S("stripped_dark_oak_log", axis="x"), so_vazio=False)
    o.vida("a sala da guarda", cx, y, cz - 1, "vigiar", "três guardas em turno, dois sempre dormindo", "a banqueta longe da mesa: o jogo acabou em briga", (cx + 1, y, cz + 3))
    o.falta("cabide de armas", cx - 3, y, cz + 3, "as lanças da guarda (weapon_rack: o papel existe, o bloco não)")


def _tunel(o: Obra, cor, cx, cz, y):
    """Debaixo da torre: nichos com a luz e o pote das moedas perdidas, e a faixa gasta de quem passa."""
    def no_nicho(c, u, k):
        if k % 2 == 0:
            c.papel(u, 2, -1, "lanterna_parede", face="wall")
        else:
            c.bloco(u, 2, -1, "decorated_pot", "frente", cracked=False, waterlogged=False)
    for c in (Canto(o, cx - 5, y, cz - 2, "south"), Canto(o, cx + 5, y, cz + 2, "north")):
        parede_de_nichos(c, 11, 5, cor["pedra"], cor["clara"] if cor["clara"].endswith("brick") else cor["pedra"], cor["escura"], passo=3, dentro=no_nicho)
    campo, faixa = manchas(o, "tunel", cor["piso"], 3.0), manchas(o, "gasto", {"packed_mud": 3, "mud_brick": 2} if "packed_mud" in cor["piso"] else {"tuff": 1}, 2.0)
    piso_em_faixas(o, {(x, z) for x in range(cx - 7, cx + 8) for z in range(cz - 2, cz + 3)}, y - 1, campo, cor["escura"], faixa, lambda x, z: abs(z - cz) <= 1)


def _tabuleiro(o: Obra, eixo, tabuleiro):
    """A vida em cima da ponte: bancos nos refúgios, a fila de quem paga com a carga no chão, a grade do pedágio."""
    L = eixo.comprimento
    for i, (a, _) in enumerate(PILARES):
        if i in (0, TORRE, len(PILARES) - 1):
            continue
        for lado in (-1, 1):
            x, z = (round(q) for q in eixo.em(a / L, lado, MEIA - 0.2))
            y = math.ceil(round(2 * tabuleiro(a)) / 2)
            f = "north" if lado > 0 else "south"
            if (i + (lado > 0)) % 2:
                for k in (0, 1):
                    pousar(o, x + k, y, z, papel("banco", facing=f, part="single"))
                pousar(o, x - 1, y, z, S("potted_fern"))
            else:
                deposito(Canto(o, x, y, z, f), larg=3, fundo=1, alto=1)
    for a, z_, s in ((46, -2, papel("barril", face="lying", facing="east")), (45, -3, papel("cesto", face="floor", facing="north", look=3)), (44, -2, S("hay_block", axis="x")),
                     (43, -3, papel("barril", face="floor", facing="north")), (49, -2, papel("roda", face="lying", facing="north", look=0)), (28, 2, papel("barril", face="floor", facing="north")),
                     (29, 3, papel("cesto", face="floor", facing="north", look=0)), (74, -2, S("hay_block", axis="x")), (75, -3, S("hay_block", axis="y")),
                     (77, -3, papel("barril", face="floor", facing="north")), (47, 3, papel("cesto", face="floor", facing="north", look=1)), (99, 2, papel("banco", facing="north", part="single")),
                     (100, 3, papel("barril", face="floor", facing="north")), (101, 3, papel("cesto", face="floor", facing="north", look=3)), (76, -2, papel("cesto", face="floor", facing="north", look=5))):
        x, z = (round(q) for q in eixo.em(a / L, 0, 0))
        pousar(o, x, math.ceil(round(2 * tabuleiro(a)) / 2), z + z_, s)
    for a, lado in ((53, -1), (70, 1)):                                              # a banca de quem confere a carga, uma de cada lado da torre
        x, z = (round(q) for q in eixo.em(a / L, 0, 0))
        y, f = math.ceil(round(2 * tabuleiro(a)) / 2), "south" if lado < 0 else "north"
        c = Canto(o, x, y, z + 3 * lado, f)
        for u in (0, 1):
            c.papel(u, 0, 1, "mesa", part="single")
        vela(c, 0, 1, 1, 2)
        c.papel(0, 0, 0, "banqueta")
        c.papel(2, 0, 0, "barril", face="floor")
        c.papel(-1, 0, 0, "cesto", face="floor", look=2)
    x, z = (round(q) for q in eixo.em(45 / L, 0, 0))
    o.vida("o tabuleiro", x, math.ceil(round(2 * tabuleiro(45)) / 2), z, "passar", "quem vai ao Império com carga, e para na fila",
           "um fardo de feno e um barril tombado no chão: a carga de quem desistiu de pagar", (x - 1, math.ceil(round(2 * tabuleiro(44)) / 2), z - 2))


def _casinha(o: Obra, cor, eixo, tabuleiro, x0, x1, fundo, lado, alto, perfil):
    """A casa de quem vive do pedágio: a porta na pista, o corpo inteiro para fora do parapeito, em mãos-francesas. lado: +1 sul, -1 norte."""
    mad, escura = S("spruce_planks"), cor["madeira"]
    xm = (x0 + x1) // 2
    beira = {x: max((z * lado for z in range(-14, 15) if eixo.local(x, z).beira <= 1.5)) * lado for x in range(x0 - 1, x1 + 2)}
    z0 = max(b * lado for b in beira.values()) * lado                               # a linha da frente: a borda mais de fora
    z1 = z0 + fundo * lado
    piso = math.ceil(round(2 * tabuleiro(eixo.local(xm, z0 - 2 * lado).a)) / 2) - 1
    fora, dentro = ("south", "north") if lado > 0 else ("north", "south")
    zs = range(z0, z1 + lado, lado)
    nome = f"casinha_{x0}"
    o.comodo(nome, x0 + 1, piso + 1, z0 + lado, x1 - 1, piso + 3, z1 - lado)
    o.pisos = sorted({*o.pisos, piso + 1})
    for x in range(x0, x1 + 1):
        for z in zs:
            o.por(x, piso, z, mad)
            if x in (x0, x1) or z in (z0, z1):
                canto = x in (x0, x1) and z in (z0, z1)
                for y in range(piso + 1, piso + alto + 1):
                    o.por(x, y, z, S("stripped_dark_oak_log", axis="y") if canto else mad if y == piso + 1 else S("dark_oak_log", axis="x" if z in (z0, z1) else "z")
                          if y == piso + 4 and alto > 3 else papel("reboco"))
    for x in (x0, xm, x1):                                                          # a mão-francesa: desce da ponta do piso até o pano da ponte
        for k in range(fundo):
            z, y = z1 - (k + 1) * lado, piso - 1 - k
            if k and eixo.local(x, z).beira <= 0.5:
                break
            o.por(x, y, z, S(f"{escura}_stairs", facing=dentro, half="top", shape="straight", waterlogged=False), so_vazio=True)
            for yy in range(y + 1, min(y + 2, piso)):
                o.por(x, yy, z, S(cheio(escura)), so_vazio=True)
        for z in zs:
            o.por(x, piso - 1, z, S(cheio(escura)), so_vazio=True) if z != z1 else None
    tel = Telhado()
    a, b = sorted((z0 - lado, z1 + 2 * lado))
    tel.volume(nome, x0 - 2, x1 + 2, a, b, piso + alto, eixo="z", perfil=perfil, telha=cor["telha"], forro=mad, pontas=True)
    tel.assentar(o, contorno=cor["risco"], onde=("empena", "cumeeira"))
    for z in (z0, z1):
        tel.empena(o, "z", z, x0, x1, piso + alto + 1, lambda *_: papel("reboco"))
    for x in range(x0 + 1, x1):                                                     # as janelas: o rio, e a empena
        if x != xm or (x1 - x0) % 2:
            for y in (piso + 2, piso + 3):
                o.por(x, y, z1, S("glass_pane"))
        o.por(x, piso + 1, z1 + lado, S("potted_red_tulip" if x % 2 else "potted_fern") if x != xm else None)
        o.por(x, piso, z1 + lado, S(f"{escura}_stairs", facing=dentro, half="top", shape="straight", waterlogged=False))
    for z in (z0 + 2 * lado, z0 + 3 * lado):
        for x in (x0, x1):
            o.por(x, piso + 2, z, S("glass_pane"))
    for z in (z0 - lado, z0):                                                       # a porta, no lugar do parapeito
        for y in (piso + 1, piso + 2):
            o.ar(xm, y, z)
    for y, half in ((piso + 1, "lower"), (piso + 2, "upper")):
        o.por(xm, y, z0, S("spruce_door", facing=fora, half=half, hinge="left", open=False, powered=False))
    o.por(xm + 1, piso + 2, z0 - lado, papel("lanterna_parede", face="wall", facing=dentro), so_vazio=True)
    y, f_rio = piso + 1, Canto(o, x0 + 1 if lado < 0 else x1 - 1, piso + 1, z1 - lado, dentro)      # encostado na parede do rio, olhando para a pista
    larg = x1 - x0 - 1
    with o.em(nome):
        if x0 == -14:                                                               # a venda: a janela dá para a pista
            for x in range(x0 + 1, x1 - 1):
                o.por(x, y, z0 + 3 * lado, papel("balcao", facing=dentro, part="single"))
            mercadoria(f_rio, larg)
            o.por(x0 + 1, y + 1, z0 + 3 * lado, S("potted_red_tulip"))
            o.por(x0 + 1, y, z0 + lado, papel("cesto", face="floor", facing=dentro, look=0))
            o.por(x0 + 2, y, z0 + lado, papel("cesto", face="floor", facing=dentro, look=5))
            o.por(x0 + 3, y + 1, z0 + 3 * lado, S("candle", candles=3, lit=True, waterlogged=False))
            o.vida("a venda da ponte", xm, y, z0 + 2 * lado, "vender", "a viúva do primeiro cobrador, que vende o que ele confiscava",
                   "o cesto de peixe do lado de cá do balcão, que o freguês largou quando soube o preço", (x0 + 2, y, z0 + lado))
        elif x0 == -3:                                                              # o barqueiro que perdeu o ofício quando a ponte abriu
            o.por(x0 + 1, y + 1, z1 - lado, papel("rede", facing=dentro, part="single"))
            f_rio.papel(0, 0, 1, "enxerga", face="floor", look=0)
            o.por(x1 - 1, y, z0 + lado, papel("barril", face="floor", facing=dentro))
            o.por(x0 + 1, y, z0 + lado, papel("enxerga", face="floor", facing=fora, look=1))
            o.vida("o quarto do balseiro", xm, y, z0 + 2 * lado, "dormir", "o balseiro que a ponte deixou sem ofício", "a rede de pesca pendurada seca na parede, que ele não usa mais",
                   (x0 + 1, y + 1, z1 - lado))
        elif lado < 0:                                                              # a oficina do norte: conserta roda de carroça
            bancada(f_rio, ("crafting_table", "barril", "cesto"))
            roda(f_rio, 2, 2)
            o.por(x0 + 1, y, z0 + lado, papel("amolar", facing=dentro))
            o.vida("a oficina das rodas", xm, y, z0 + 2 * lado, "trabalhar", "o carpinteiro que conserta as carroças da fila", "uma roda no chão com um raio faltando", f_rio.em(2, 0, 2))
        else:                                                                       # o depósito de leste
            deposito(f_rio, larg=larg, fundo=2, alto=2)
            o.por(x1 - 1, y, z0 + lado, S("hay_block", axis="y"))
            o.por(x1 - 1, y + 1, z0 + lado, papel("cesto", face="floor", facing=dentro, look=1))
            o.por(x0 + 1, y, z0 + lado, papel("barril", face="floor", facing=dentro))
            o.vida("o depósito do pedágio", xm, y, z0 + 2 * lado, "guardar", "a guarda, que cobra em mercadoria quando não há moeda", "o cesto de peixe que já devia ter saído", (x1 - 1, y + 1, z0 + lado))
