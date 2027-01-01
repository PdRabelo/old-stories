"""A Torre do Sinal: uma tocha de pedra, que ninguém acende há um mês.

Ficha: o posto de aviso do planalto (docs/CAMPINA_ESCULTURA.md, 76). De longe se lê numa palavra: tocha. O fuste é escuro e calmo; em cima
ele se abre numa varanda, estreita na sala de vigia, e termina num cesto de garras em volta da lenha apagada. O faroleiro morava numa
casinha de madeira pendurada no meio da altura, e içava a lenha pelo guincho. Uma das garras partiu.

Referência de porte: a torre de tambor e a da amnésia do Wynncraft (o método, em mesa/obra/porte.py), não a forma.

Coordenadas locais: o eixo em (0, 0); y=0 é o piso de baixo; a porta olha para o sul. O chão em volta fica em y=-5: a torre nasce da rocha.
"""

from __future__ import annotations

import math

from mesa.obra import desgaste as dg
from mesa.obra.arremate import arrematar
from mesa.obra.encaixe import terreno_de_teste
from mesa.obra.kit import DIRS, Obra, S, mistura, papel
from mesa.obra.porte import Tambor, caracol, chanfrar, manchas, na_beira, remate, rocha, vestir
from mesa.obra.telhado import Telhado, cheio

CHAO = -5
VARANDA = 37                                       # o piso da varanda e da sala de vigia
CESTO = 53                                         # o piso do cesto
CABANA = 21                                        # o piso da casinha pendurada
RAIO = 9.5
GIRO = 110                                         # graus: deixa um vão no sul (a porta) e outro a oeste (a casinha)

PALETAS = {
    # barro quente e madeira escura; o cobre novo risca o lábio
    "barro": dict(pilar="mud_brick", fundo="dark_oak_log", banda="deepslate_tile", labio="waxed_cut_copper", garra="polished_blackstone_brick", pe="mud_brick",
                  telha="waxed_cut_copper", madeira="spruce"),
    # pedra e ardósia; o cobre velho risca o lábio
    "pedra": dict(pilar="stone_brick", fundo="polished_basalt", banda="deepslate_tile", labio="waxed_oxidized_cut_copper", garra="deepslate_tile", pe="stone_brick",
                  telha="waxed_oxidized_cut_copper", madeira="dark_oak", acesa=True),            # acesa: o outro estado dela, para comparar de noite
}
PALETA = "barro"

VISTAS = {
    "rua": dict(olho=[-26, -2.3, 44], alvo=[0, 25, 0], fov=72),
    "pe": dict(olho=[-9, -2.4, 25], alvo=[-1, 7, 5], fov=72),
    "longe": dict(olho=[-62, 6, 66], alvo=[0, 27, 0], fov=50),
    "cabana": dict(olho=[-32, 21, 20], alvo=[-9, 23, 2], fov=62),
    "coroa": dict(olho=[-30, 56, 34], alvo=[0, 50, 0], fov=62),
    "varanda": dict(olho=[-10.4, 39.7, 1.6], alvo=[2, 41, 10], fov=84),
    "dentro": dict(olho=[4.7, 2.62, 5.79], alvo=[1.0, 2.6, 0.5], fov=92),
    "noite": dict(olho=[-26, -2.3, 44], alvo=[0, 25, 0], fov=72, noite=True),
    "farol": dict(olho=[-38, 34, 50], alvo=[0, 46, 0], fov=60, noite=True),
}


def construir() -> Obra:
    o = Obra("torre_do_sinal")
    o.frente = "sul"
    o.campo = CHAO
    o.pisos = [1, CABANA + 1, VARANDA + 1, CESTO + 1]
    cor = PALETAS[PALETA]
    m, mad = cor["madeira"], S(cheio(cor["madeira"]))
    terreno_de_teste(o, lambda x, z: CHAO + round(1.6 * o.ruido("morro", x, z, 11) - 0.6), -34, 34, -34, 38)
    T = Tambor(0, 0, RAIO, 9, giro=GIRO)
    OCO = RAIO - 3.0                                                                # o raio do vazio de dentro
    fundo = S(cor["fundo"], axis="y")

    # ================================================================ a rocha
    pedra = manchas(o, "pedra", {"stone": 5, "andesite": 4, "tuff": 3, "mossy_cobblestone": 2}, 3.4)
    rocha(o, 0, 0, RAIO + 9, -1, lambda x, y, z: S(pedra(x + 0.6 * y, z - 0.4 * y)), plano=lambda x, z: math.hypot(x, z) <= RAIO + 3.6)

    # ================================================================ o fuste: pilar claro, vão escuro
    def sapata(y):
        return 2.9 if y <= 1 else 2.3 if y <= 3 else 1.9 if y <= 6 else 1.5
    onda = lambda u, k: k * max(0.0, 1 - (u / 3.2) ** 2)                             # a cornija incha em volta de cada pilar

    def relevo(v, y):
        if y <= VARANDA - 4:
            return 50 if v.u <= sapata(y) else 2.2 if y <= 0 else 1.2 if y <= 2 else 0.0
        if y <= VARANDA - 2:
            return 50 if v.u <= 2.1 + 0.3 * (y - VARANDA + 3) else 0.9 + 0.8 * (y - VARANDA + 3)
        return (2.3 if y == VARANDA - 1 else 3.0) + onda(v.u, 1.9)

    def material(v, y, r):
        if y >= VARANDA - 1:
            return cor["labio"] if y == VARANDA and na_beira(T, relevo, v.x, v.z, y) else cor["pilar"]
        if v.u <= sapata(y) or y >= VARANDA - 3:
            return cor["banda"] if y in (11, 13) else cor["pilar"]
        return cor["banda"] if y <= 2 else fundo
    fuste = vestir(o, T, T.colunas(RAIO + 6), 0, VARANDA, relevo, material, oco=3.0)
    for x, z in T.colunas(OCO + 0.01):
        o.por(x, 0, z, mad)
    for (x, y, z), s in list(fuste.items()):                                         # por dentro, um anel de barro a cada volta de tábua
        if y in (5, 10, 16, 21, 27, 32) and math.hypot(x, z) <= OCO + 1.3 and o.cheio(x, y, z):
            o.por(x, y, z, S(cheio(cor["banda"])))
    for x, z in T.colunas(RAIO + 6):                                                 # o piso da varanda: um raio escuro em cada pilar, e o anel que os junta
        if (x, VARANDA, z) in fuste and not na_beira(T, relevo, x, z, VARANDA):
            v, d = T.ler(x, z), math.hypot(x, z)
            if v.u <= 0.7 and d > OCO or abs(d - RAIO + 0.2) <= 0.55:
                o.por(x, VARANDA, z, S(cheio(cor["banda"])))
    for x, z in T.colunas(2.3):                                                      # o pilar do meio, que segura o caracol
        for y in range(1, VARANDA + 1):                                              # cintado na altura dos anéis da parede: quem sobe conta as voltas por eles
            o.por(x, y, z, S(cheio(cor["banda"] if y in (4, 5, 10, 16, 21, 27, 32) else cor["pilar"])))

    # ================================================================ o caracol, e as janelas na altura de quem sobe
    PASSO, g0 = 10.0, math.radians(112)
    degraus = caracol(o, 0, 0, 2.4, OCO + 0.01, 1, VARANDA + 1, m, passo=PASSO, giro=g0)
    for x, z in T.colunas(OCO + 0.01):                                               # o piso da vigia, com o furo da escada
        if not VARANDA - 2.4 < max(degraus.get((x, z), [99])) <= VARANDA + 1:
            o.por(x, VARANDA, z, mad, so_vazio=True)
    altura = lambda ang, k: 1 + ((ang - g0) / (2 * math.pi) % 1.0 + k) * PASSO
    for i in range(T.n):
        ang = T.vao(i)
        for k in range(4):
            h = altura(ang, k)
            if not 5 < h < VARANDA - 7 or abs(h - CABANA) < 5 and 150 < math.degrees(ang) % 360 < 200:
                continue
            ys = range(math.floor(h) + 1, math.floor(h) + 5)
            for r in [OCO - 0.4 + 0.25 * j for j in range(17)]:
                x, z = T.em(ang, r)
                for y in ys:
                    if (x, y, z) in fuste:
                        o.ar(x, y, z)
            x, z = T.em(ang, RAIO - 1.4)
            for y in ys:
                o.por(x, y, z, S("glass_pane"))

    # ================================================================ a varanda: o parapeito segue a onda do lábio
    labio = sorted((x, z) for x, z in T.colunas(RAIO + 6) if (x, VARANDA, z) in fuste and na_beira(T, relevo, x, z, VARANDA))
    for x, z in labio:
        o.por(x, VARANDA + 1, z, S(cheio(cor["pilar"])))
    for a in T.angulos:                                                             # o pináculo de cada pilar
        x, z = next(c for c in (T.em(a, RAIO + 4.5 - 0.25 * k) for k in range(20)) if all(o.cheio(c[0] + i, VARANDA, c[1] + j) for i, j in DIRS.values()))
        for dx in (-1, 0, 1):
            for dz in (-1, 0, 1):
                if o.cheio(x + dx, VARANDA, z + dz):
                    o.por(x + dx, VARANDA + 1, z + dz, S(cheio(cor["pilar"])))
        remate(o, x, VARANDA + 2, z, cor["labio"], alto=1)

    # ================================================================ a sala de vigia: nove colunas finas, e o escuro atrás
    V = Tambor(0, 0, 6.6, 9, giro=GIRO, fora=0.0)
    TETO = VARANDA + 12

    def relevo_v(v, y):
        k = y - VARANDA
        if k >= 11:
            return 0.6 + 1.0 * (k - 11) + onda(v.u, 0.8)
        if v.u <= (1.5 if k == 10 else 0.8):
            return 50
        return 0.5 if k == 10 or k == 9 and v.u <= 1.6 else None
    vigia = vestir(o, V, V.colunas(10), VARANDA + 1, TETO, relevo_v,
                   lambda v, y, r: (cor["labio"] if y == TETO and na_beira(V, relevo_v, v.x, v.z, y) else cor["garra"] if y >= TETO - 1 else cor["pilar"]), oco=1.4)
    for x, z in V.colunas(8.2):                                                     # a base da coluna é meia laje: não atrapalha quem anda
        if V.ler(x, z).u <= 1.5 and o.cheio(x, VARANDA, z) and not o.b[x, VARANDA, z].name.endswith("_slab"):
            o.por(x, VARANDA + 1, z, S(f"{cor['pilar']}_slab", type="bottom", waterlogged=False), so_vazio=True)
    for x, z in V.colunas(6.6):
        o.por(x, TETO, z, mad, so_vazio=True)

    # ================================================================ o cesto: a chapa escura que se abre, e as garras
    boca = {TETO + 1: 6.0, TETO + 2: 6.3, TETO + 3: 6.9, CESTO: 7.8, CESTO + 1: 8.9, CESTO + 2: 9.9}
    cesto = {}
    for y, r in boca.items():
        for x, z in V.colunas(r + 0.2):
            d = math.hypot(x, z)
            if y <= CESTO or d > r - 1.6:
                if cor.get("acesa") and TETO + 1 < y < CESTO + 2 and V.ler(x, z).u > 1.45 and d > r - 1.7:
                    o.por(x, y, z, S("shroomlight") if o.acaso("grelha", x, y, z) < 0.6 else S("magma_block"))
                    continue                                                         # entre garra e garra a chapa é vazada: de baixo se vê a brasa
                fam = cor["labio"] if y == CESTO + 2 and any(math.hypot(x + i, z + j) > r + 0.2 for i, j in DIRS.values()) else cor["garra"]
                o.por(x, y, z, S(cheio(fam)))
                cesto[x, y, z] = fam
    alturas = (18, 10.5, 16, 10, 18.5, 11, 4.5, 17, 10)                              # a sétima partiu
    for a, H in zip(T.angulos, alturas):
        for k in range(0, int(H * 4) + 1):
            t = k / 72                                                               # todas são a mesma garra, cortada em alturas diferentes
            r = 8.6 + 3.0 * math.sin(min(t * 2.2, 1) * math.pi / 2) - 8.5 * max(0.0, t - 0.34) ** 1.35
            y = round(CESTO + t * 18)
            g = 1.3 * (1 - (k / (H * 4)) ** 2.0) + 0.2
            px, pz = r * math.cos(a), r * math.sin(a)
            for x in range(math.floor(px - g), math.ceil(px + g) + 1):
                for z in range(math.floor(pz - g), math.ceil(pz + g) + 1):
                    if math.hypot(x - px, z - pz) <= g + 0.15 or (x, z) == (round(px), round(pz)):
                        o.por(x, y, z, S(cheio(cor["garra"])), so_vazio=True)
                        cesto.setdefault((x, y, z), cor["garra"])
    for x, z in V.colunas(3.4):                                                     # a lenha: um monte em ponta, apagado
        d = math.hypot(x, z)
        for y in range(CESTO + 1, CESTO + 1 + max(1, round(6.4 * (1 - d / 3.9)))):
            eixo = "xyz"[int(o.acaso("lenha", x, y // 2, z) * 3)] if d > 1 else "y"
            o.por(x, y, z, S("coal_block") if y == CESTO + 1 and o.acaso("cinza", x, z) < 0.5
                  else S("spruce_log" if o.acaso("seca", x, y, z) < 0.7 else "stripped_spruce_log", axis=eixo))
    if cor.get("acesa"):
        for x, z in V.colunas(3.4):                                                 # a lenha vira um cone de brasa, alto o bastante para se ver do chão
            y = max(yy for yy in range(CESTO, CESTO + 9) if o.cheio(x, yy, z))
            alto = y + round(5.5 * max(0.0, 1 - math.hypot(x, z) / 3.0) + 1.5 * o.acaso("lingua", x, z))
            for yy in range(y, alto + 1):
                o.por(x, yy, z, S("magma_block") if o.acaso("brasa", x, yy, z) < 0.45 else S("shroomlight"))
            o.por(x, alto + 1, z, S("campfire", lit=True, facing="south", signal_fire=True, waterlogged=False))
        for a in T.angulos:                                                         # o clarão na face de dentro das garras
            for y in (CESTO + 3, CESTO + 8, CESTO + 13):
                o.por(round(6 * math.cos(a)), y, round(6 * math.sin(a)), S("light", level=15, waterlogged=False), so_vazio=True)

    # ================================================================ chanfros: a mísula sob a cornija, a água que escorre no pé
    sombra = lambda x, y, z, fam: cor["pilar"] if fam == cor["labio"] else fam       # a linha viva tem um bloco só: a mísula dela é de pedra
    chanfrar(o, fuste, onde=lambda x, y, z: math.hypot(x, z) > RAIO - 0.5 and y < VARANDA, familia=sombra)
    chanfrar(o, vigia, onde=lambda x, y, z: y > VARANDA + 1 and math.hypot(x, z) > 5.2, cima=False,
             familia=lambda x, y, z, fam: cor["garra"] if fam == cor["labio"] else fam)
    chanfrar(o, cesto, cima=False, familia=lambda x, y, z, fam: cor["garra"])

    # ================================================================ a porta: um portal claro no vão do sul
    zf = round(RAIO + 2)
    for z in range(round(OCO) - 1, zf + 1):
        for x in range(-2, 3):
            for y in range(1, 8):
                if abs(x) < 2 and y <= 4 or x == 0 and y == 5:
                    o.ar(x, y, z)
                elif z >= zf - 2 and y < 7:
                    o.por(x, y, z, S(cheio(cor["pilar"])))
    for k, z in enumerate((zf, zf - 1, zf - 2)):                                    # a água do portal: três degraus até a parede do fundo
        for x in range(-2, 3):
            for y in range(7, 7 + k):
                o.por(x, y, z, S(cheio(cor["pilar"])))
            o.por(x, 7 + k, z, S(f"{cor['telha']}_stairs", facing="north", half="bottom", shape="straight", waterlogged=False))
    for z in range(zf - 2, zf + 2):
        for x in (-1, 0, 1):
            o.por(x, 0, z, S(cheio(cor["pilar"])))
    for z in (zf - 2, zf - 1, zf):
        for x, f in ((-1, "west"), (1, "east")):
            o.por(x, 5, z, S(f"{cor['pilar']}_stairs", facing=f, half="top", shape="straight", waterlogged=False))
    zp = zf - 3                                                                     # o pano de madeira recuado, com a porta no meio
    for x in (-1, 0, 1):
        for y in range(1, 6):
            o.por(x, y, zp, S("glass_pane") if (abs(x), y) in ((1, 2), (1, 3), (0, 4)) else mad)
    for y, half in ((1, "lower"), (2, "upper")):
        o.por(0, y, zp, S(f"{m}_door", facing="north", half=half, hinge="left", open=False, powered=False))
    for x in (-2, 2):
        o.por(x, 4, zf + 1, papel("lanterna_parede", face="wall", facing="south"))
    for k in range(0, 18):                                                          # a escadaria na rocha, que desce torcendo
        z, y, dx = zf + 2 + k, -max(0, k), round(-0.035 * k * k)
        for x in range(-1 + dx, 2 + dx):
            g = o.chao_teste.get((x, z), CHAO)
            for yy in range(max(y, g) + 1, max(y + 4, o.g(x, z) + 1)):
                o.tirar(x, yy, z)
            if y <= g:                                                               # já no chão: a trilha sai por entre as pedras
                o.por(x, g, z, S("dirt_path") if o.ruido("pisado", x, z, 2.2) < 0.6 else S("coarse_dirt"))
                o.chao[x, z] = g
                continue
            o.por(x, y, z, S(f"{cor['pilar']}_stairs", facing="north", half="bottom", shape="straight", waterlogged=False))
            o.chao[x, z] = y
            for yy in range(y - 1, g - 1, -1):
                o.por(x, yy, z, S(pedra(x, z)))

    # ================================================================ a casinha do faroleiro, pendurada a oeste
    c, zc = -round(RAIO + 1), 2                                                     # encosta no fuste em x=c; a porta na linha z=zc
    o.comodo("cabana", c - 5, CABANA + 1, zc - 2, c - 1, CABANA + 3, zc + 2)
    for x in range(c - 6, c + 2):
        for z in range(zc - 3, zc + 4):
            o.por(x, CABANA, z, mad, so_vazio=True)
            for y in range(CABANA + 1, CABANA + 4):
                if x == c - 6 or z in (zc - 3, zc + 3):
                    canto = x == c - 6 and z in (zc - 3, zc + 3)
                    o.por(x, y, z, S("stripped_dark_oak_log", axis="y") if canto else papel("reboco") if y > CABANA + 1 else mad, so_vazio=True)
    for z in (zc - 3, zc, zc + 3):                                                  # as mãos-francesas
        for k, x in enumerate((c - 1, c - 2, c - 3, c - 4)):                        # um degrau por bloco, da parede até a ponta
            y = CABANA - 4 + k
            o.por(x, y, z, S("dark_oak_stairs", facing="east", half="top", shape="straight", waterlogged=False), so_vazio=True)
            for yy in range(y + 1, CABANA):
                if yy - y <= 1:
                    o.por(x, yy, z, S("dark_oak_planks"), so_vazio=True)
        o.por(c - 5, CABANA - 1, z, S("dark_oak_stairs", facing="east", half="top", shape="straight", waterlogged=False), so_vazio=True)
        for y in range(CABANA - 5, CABANA):
            o.por(c, y, z, S("dark_oak_planks"), so_vazio=True)
    tel = Telhado()
    tel.volume("cabana", c - 7, c + 1, zc - 5, zc + 5, CABANA + 3, eixo="x", perfil=[2, 2, 3, 3, 2], telha=cor["telha"], forro=mad, pontas=True)
    tel.excluir({(x, z) for x, z in T.colunas(RAIO + 6) if T.ler(x, z).u <= 1.5 or T.ler(x, z).n <= 0})
    tel.assentar(o, contorno="dark_oak", onde=("empena", "cumeeira"))
    tel.empena(o, "x", c - 6, zc - 3, zc + 3, CABANA + 4, lambda *_: papel("reboco"))
    for z in (zc - 1, zc + 1):                                                      # as janelas olham o vale
        for y in (CABANA + 2, CABANA + 3):
            o.por(c - 6, y, z, S("glass_pane"))
    o.por(c - 6, CABANA + 5, zc, S("glass_pane"))
    for z in range(zc - 2, zc + 3):
        o.por(c - 7, CABANA + 1, z, S("potted_fern") if z == zc + 1 else None)
        o.por(c - 7, CABANA, z, S("dark_oak_stairs", facing="east", half="top", shape="straight", waterlogged=False))
    for x in range(c, -round(OCO) + 1):                                             # a passagem pela parede da torre
        for y in (CABANA + 1, CABANA + 2):
            o.ar(x, y, zc)
        o.por(x, CABANA, zc, mad)
    for y, half in ((CABANA + 1, "lower"), (CABANA + 2, "upper")):
        o.por(c + 1, y, zc, S(f"{m}_door", facing="west", half=half, hinge="left", open=False, powered=False))
    with o.em("cabana"):
        o.por(c - 5, CABANA + 1, zc - 2, S("red_bed", facing="west", part="head", occupied=False))
        o.por(c - 4, CABANA + 1, zc - 2, S("red_bed", facing="west", part="foot", occupied=False))
        o.por(c - 5, CABANA + 1, zc + 2, S("crafting_table"))
        o.por(c - 4, CABANA + 1, zc + 2, papel("mesa", facing="north", part="single"))
        o.por(c - 4, CABANA + 1, zc + 1, papel("banqueta", facing="south"))
        o.por(c - 3, CABANA + 1, zc + 2, papel("barril", face="floor", facing="north"))
        o.por(c - 3, CABANA + 1, zc - 2, S("chest", facing="south", type="single", waterlogged=False))
        o.por(c - 2, CABANA + 1, zc - 2, papel("cesto", look="roupa"))
        for z in (zc - 1, zc):
            for x in (c - 3, c - 2):
                o.por(x, CABANA + 1, z, S("orange_carpet"))
        o.vida("a casinha do faroleiro", c - 2, CABANA + 1, zc, "dormir", "o faroleiro, que não voltou", "a cama feita e a lanterna acesa na mesa: saiu para voltar logo",
               prova=(c - 4, CABANA + 2, zc + 2))
        o.por(c - 4, CABANA + 2, zc + 2, S("lantern", hanging=False, waterlogged=False))
        o.posto("faroleiro", c - 3, CABANA + 1, zc, "west")

    # ================================================================ o guincho: a lenha sobe por fora
    yg, zg = VARANDA + 7, round(RAIO + 9)
    for z in range(5, zg + 1):
        o.por(0, yg, z, S("dark_oak_log", axis="z"))
    for x in range(-2, 3):                                                          # preso de coluna a coluna
        o.por(x, yg, 6, S("dark_oak_log", axis="x"))
    for y in range(yg - 1, yg - 17, -1):
        o.por(0, y, zg, S("chain", axis="y", waterlogged=False))
    for x in (-1, 0, 1):
        for y in (yg - 17, yg - 18):
            for z in (zg - 1, zg):
                o.por(x, y, z, S("spruce_log", axis="z"))
    for x in range(6, 10):                                                          # a pilha que espera embaixo
        for z in range(zg - 2, zg + 2):
            for k in range(3 - (x in (6, 9))):
                o.por(x, o.g(x, z) + 1 + k, z, S("spruce_log", axis="z"), so_vazio=True)

    # ================================================================ dentro
    for x, z, f in ((3, 0, "east"), (0, 3, "south"), (-3, 0, "west"), (0, -3, "north"), (2, 2, "south"), (-2, -2, "north"), (-2, 2, "south"), (2, -2, "north")):    # a luz no pilar do meio, na altura de quem sobe
        for k in range(4):
            y = math.floor(altura(math.atan2(z, x), k)) + 2
            if y < VARANDA - 1:
                o.por(x, y, z, papel("lanterna_parede", face="wall", facing=f), so_vazio=True)
    for x, z, f in ((6, 0, "west"), (0, -6, "south"), (-4, 5, "north"), (3, 5, "north")):
        o.por(x, 3, z, papel("lanterna_parede", face="wall", facing=f), so_vazio=True)
    for x, z in ((2, -4), (4, 3), (5, 5)):                                          # sob o piso da vigia, no fim da subida
        if o.cheio(x, VARANDA, z):
            o.por(x, VARANDA - 1, z, S("lantern", hanging=True, waterlogged=False), so_vazio=True)
    o.por(0, VARANDA, -6, papel("lanterna_parede", face="wall", facing="south"))
    o.por(-5, 3, -4, papel("lanterna_parede", face="wall", facing="east"), so_vazio=True)
    o.por(-4, 1, -4, S("lantern", hanging=False, waterlogged=False))
    o.por(0, VARANDA + 1, 0, S("lantern", hanging=False, waterlogged=False))
    for x, y, z, p in (                                                             # a leste, a lenha que não subiu; ao norte, a guarda da porta
            *((x, y, z, S("stripped_spruce_log" if o.acaso("seca", x, y, z) < 0.3 else "spruce_log", axis="z")) for x, z in ((6, -2), (6, -1), (6, 0), (5, -3), (5, -2), (5, -1)) for y in (1, 2)),
            (5, 1, 2, papel("barril", face="floor", facing="west")),
            (5, 1, 1, papel("barril", face="lying", facing="west")), (4, 1, 4, S("hay_block", axis="x")), (4, 1, 3, papel("cesto", look="tombado")), (3, 1, 5, papel("cesto", look="fundo")), (2, 1, 5, S("hay_block", axis="z")), (-2, 1, 4, papel("barril", face="floor", facing="north")),
            (-1, 1, -5, papel("mesa", facing="south", part="single")), (0, 1, -5, papel("mesa", facing="south", part="single")), (-1, 2, -5, S("candle", candles=1, lit=True, waterlogged=False)),
            (0, 2, -5, S("flower_pot")), (1, 1, -5, papel("banqueta", facing="west")), (-1, 1, -4, papel("banqueta", facing="north")), (2, 1, -6, papel("barril", face="floor", facing="south")),
            (3, 1, -5, S("hay_block", axis="y")), (-2, 1, -6, papel("barril", face="lying", facing="south"))):
        o.por(x, y, z, p, so_vazio=True)
    o.vida("a lenha que não subiu", 4, 1, 0, "guardar", "o faroleiro", "a última carga já amarrada, e o cesto de gravetos que tombou na pressa", prova=(4, 1, 3),
           area=lambda x, z: -3 < z <= 5)
    o.vida("a guarda da porta", 2, 1, -4, "vigiar", "os dois guardas do posto", "a vela no toco e as duas banquetas ainda viradas para a mesa", prova=(-1, 2, -5),
           area=lambda x, z: z <= -3)
    for x, y, z, p in ((2, 1, 3, S("lectern", facing="north", has_book=True, powered=False)), (1, 1, 4, papel("banco", facing="south", part="single")), (0, 1, 4, papel("banco", facing="south", part="single")),
                       (-1, 1, 4, papel("banco", facing="south", part="single")), (-4, 1, 2, papel("barril", face="floor", facing="east")), (-3, 1, 2, papel("barril", face="lying", facing="east")),
                       (3, 1, 3, papel("cesto", look="fundo")), (-3, 1, 3, S("spruce_log", axis="x")), (-4, 1, 3, S("spruce_log", axis="x"))):
        o.por(x, VARANDA + y, z, p, so_vazio=True)
    o.vida("a vigia", 1, VARANDA + 1, 2, "vigiar", "o faroleiro", "o livro de sinais aberto na noite do último fogo", prova=(2, VARANDA + 1, 3), area=lambda x, z: math.hypot(x, z) <= 6)
    for x, z in ((0, 3), (3, -1), (-2, -3)):
        o.por(x, TETO - 1, z, S("lantern", hanging=True, waterlogged=False))
    for y in range(VARANDA + 1, CESTO + 1):                                          # a escada de mão que leva ao cesto
        o.por(-5, y, 0, S(cheio(cor["pilar"])))
        o.por(-4, y, 0, S("ladder", facing="east", waterlogged=False))
    o.posto("vigia", 2, VARANDA + 1, round(RAIO + 1), "south")
    o.aceitar("caminho:-17,-3,-3", "é a rocha embaixo da casinha pendurada, do lado de fora")
    for k in ("-8,50,-2", "-5,50,6"):
        o.aceitar(f"caminho:{k}", "é o beiral por baixo do cesto, do lado de fora: ninguém anda ali")
    o.aceitar("caminho:-2,8,12", "é o telhadinho do portal, do lado de fora")
    for k in ("-10,5,7", "6,4,8", "-6,0,-11", "4,0,-11", "12,0,1"):
        o.aceitar(f"caminho:{k}", "são os degraus do pé dos pilares e da rocha, do lado de fora, à sombra da varanda")
    o.aceitar("caminho:-9,57,-1", "é o toco da garra que partiu")
    o.aceitar("caminho:0,45,8", "é o lombo da viga do guincho")
    arrematar(o, guarda=f"{cor['pilar']}_wall")
    dg.mato_no_pe(o, [q for q in o.chao if RAIO + 5 < math.hypot(*q) < RAIO + 14], chance=0.16)
    return o
