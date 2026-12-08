"""Santuário da Lembrança afundado, o coração do labirinto (lote ia0032, 2ª ficha).

Silhueta: um poço de 24 blocos que toma a clareira, com uma borda inteira ligando as três fendas; costelas da cúpula
partida subindo das paredes (a mestra, ao sul, quase no topo dos paredões) e o Coração do Véu suspenso sobre uma
ilha-arena. A descida: plataforma do norte -> escada pela parede oeste -> terraço de cima -> sul -> o desabamento a
sudeste -> terraço de baixo -> ponte norte -> arena. Os terraços têm larguras desiguais e somem em trechos.

Coordenadas: x leste, z sul, y=0 = em pé na clareira (o chão é y=-1). Origem no centro do poço.
Ângulos em graus de bússola: 0 norte, 90 leste, 180 sul.
"""

from __future__ import annotations

import math

from mesa.obra.kit import DIRS, OPOSTO, Obra, S, papel
from mesa.obra.lugar import no_lugar

CLAREIRA, T1, T2, ARENA, FOSSO = -1, -9, -17, -21, -25       # o y do bloco de cima de cada nível

# o contorno da boca, de 6 em 6 graus: sai do chão real, a 6 ou mais dos paredões (out/lotes/ia0032/croqui.py)
BOCA = [27, 26.2, 27.6, 25.4, 27.2, 26.4, 27.3, 24.7, 25, 22.0, 24.4, 23.4, 23, 21.4, 21.6, 18.4, 18.2, 17.6, 17.9,
        15.9, 17, 16.0, 20.2, 20.8, 23, 23.6, 26.2, 24.8, 27.0, 26.4, 27.3, 24.9, 25, 22.8, 24.4, 23.8, 23, 24.8,
        26.8, 25.4, 25.8, 23.4, 20.9, 16.9, 17, 16.0, 18.4, 19.8, 21, 22.2, 24.8, 23.4, 26.0, 25.6, 27.5, 25.7, 27,
        25.0, 27.4, 26.8]
# larguras dos terraços por azimute (desiguais de propósito; 0 = o terraço some)
LARG1 = [(0, 3), (30, 2), (58, 4.5), (78, 0), (104, 0), (120, 4), (160, 6), (200, 7.5), (232, 9), (262, 5.5),
         (285, 5), (322, 3.5), (360, 3)]
LARG2 = [(0, 5), (34, 8), (58, 4), (86, 7.5), (112, 5), (150, 3), (182, 1.5), (212, 4), (236, 0), (268, 1),
         (296, 0), (330, 4), (360, 5)]

TIJOLO = S("oldstories:imperial_brick")
VEIO = S("oldstories:veil_vein_rock", lit=False)
ACESO = S("oldstories:veil_vein_rock", lit=True)


def na_lista(tab, az):
    az %= 360
    for (a0, v0), (a1, v1) in zip(tab, tab[1:]):
        if a0 <= az <= a1:
            return v0 + (v1 - v0) * (az - a0) / (a1 - a0)
    return tab[-1][1]


def boca(az):
    az %= 360
    i, f = int(az // 6), (az % 6) / 6
    return BOCA[i] * (1 - f) + BOCA[(i + 1) % 60] * f


def azimute(x, z):
    return math.degrees(math.atan2(x, -z)) % 360


def polar(az, r):
    a = math.radians(az)
    return r * math.sin(a), -r * math.cos(a)


def ponto(az, r):
    x, z = polar(az, r)
    return int(round(x)), int(round(z))


def cardeal(dx, dz):
    if abs(dx) >= abs(dz):
        return "east" if dx > 0 else "west"
    return "south" if dz > 0 else "north"


def laje(nome="imperial", tipo="bottom"):
    n = "oldstories:imperial_brick_slab" if nome == "imperial" else f"{nome}_slab"
    return S(n, type=tipo, waterlogged=False)


def degrau(face, nome="imperial", meia="bottom"):
    n = "oldstories:imperial_brick_stairs" if nome == "imperial" else f"{nome}_stairs"
    return S(n, facing=face, half=meia, shape="straight", waterlogged=False)


def fuste(parte):
    return S("oldstories:imperial_column", part=parte)


def construir() -> Obra:
    o = Obra("santuario_afundado")
    L = no_lugar(o)
    L.assentar(-12, 12, -12, 12, como="mediana")
    L.vestir(o, -34, 34, -36, 34, fundo=-29)
    o.frente = "norte"

    h, zona = alturas(o)
    esculpir(o, h, zona)
    degraus(o, h, zona)
    cornijas(o, h, zona)
    colunatas(o, h)
    nichos(o, h)
    arena(o, h)
    fosso(o, h)
    ponte(o)
    plataforma(o)
    costelas(o, h)
    coracao(o)
    borda(o, h)
    achados(o, h)
    mato(o, h, zona)
    luzes(o, h)
    aceitar(o)
    return o


# ================================================================== o relevo do poço
def alturas(o):
    """O y do bloco de cima de cada coluna, e a zona dela."""
    h, zona = {}, {}
    for x in range(-34, 35):
        for z in range(-36, 35):
            if o.g(x, z) != CLAREIRA:                        # o paredão não é mexido
                h[(x, z)], zona[(x, z)] = o.g(x, z), "paredao"
                continue
            r, az = math.hypot(x, z), azimute(x, z)
            R = boca(az) + (o.ruido("boca", x, z, 3.0) - 0.5) * 1.6
            if r > R:
                h[(x, z)], zona[(x, z)] = CLAREIRA, "borda"
                continue
            torto = (o.ruido("terraco", x, z, 4.0) - 0.5) * 2.0
            e2 = max(11.3, R - na_lista(LARG1, az) - na_lista(LARG2, az) + torto)
            e1 = max(e2, R - na_lista(LARG1, az) + torto * 0.7)
            arena_r = 8.6 + (o.ruido("arena", x, z, 3.0) - 0.5) * 1.4
            if r <= arena_r:
                y, zn = ARENA, "arena"
            elif r <= e2:
                y, zn = FOSSO, "fosso"
            elif r <= e1:
                y, zn = T2, "t2"
            else:
                y, zn = T1, "t1"
            # o desabamento a sudeste: corta os dois terraços e desce de -9 a -17
            if 106 <= az <= 160 and r > e2:
                y, zn = T1 - int(round(8 * (160 - az) / 54)), "queda"
                if r > e2 + 4.2:                             # o entulho amontoado fora da trilha
                    y = min(T1 + 3, y + int(max(0.0, o.ruido("entulho", x, z, 2.2) - 0.35) * 8))
                    zn = "monte"
            # a escada da parede oeste: da plataforma (az 345) ao terraço de cima (az 276)
            if 276 <= az <= 346 and r > R - 3.4:
                t = (346 - az) / 70
                t = t if t < 0.45 else 0.45 if t < 0.57 else t - 0.12       # um patamar no meio
                y, zn = CLAREIRA - int(round(8 * min(1.0, t / 0.88))), "escada"
            # a saída do fosso: uma rampa de entulho que sobe para a arena a oeste
            if zn == "fosso" and 270 <= az <= 322 and r <= arena_r + 2.6:
                y, zn = FOSSO + int(round(4 * min(1.0, (az - 270) / 44))), "rampa"
            h[(x, z)], zona[(x, z)] = y, zn
    return h, zona


def rocha(o, x, y, z):
    """A parede: manchas de alvenaria imperial no meio da rocha viva, com terra e raiz no alto."""
    if y >= -3 and o.ruido("terra", x + y, z - y, 2.6) > 0.46:
        return S("rooted_dirt") if o.acaso("rz", x, y, z) < 0.3 else S("dirt")
    alvenaria = o.ruido("alvenaria", x + y * 0.4, z - y * 0.6, 8.0)
    if alvenaria > 0.58:
        return o.escolhe({TIJOLO: 16, S("deepslate_bricks"): 2, S("cracked_deepslate_bricks"): 1}, "alv", x, y, z)
    faixa = o.ruido("estrato", (x + z) * 0.25, y * 1.9, 2.4)         # estratos deitados
    if o.ruido("musgo_parede", x - y, z + y, 2.8) > 0.72 and y > -19:
        return S("mossy_cobblestone")
    if y <= -19 and o.ruido("veio_fundo", x + y * 1.3, z - y, 2.2) > 0.70:
        return ACESO if o.acaso("vfa", x, y, z) < 0.3 else VEIO
    if faixa < 0.40:
        return S("tuff")
    if faixa < 0.58:
        return S("andesite")
    return S("stone")


def piso_de(o, x, z, zn, y):
    n = o.ruido("piso", x, z, 5.0)
    g = o.ruido("piso_musgo", x, z, 3.1) + (0.12 if x > 6 else 0.0)  # o leste é o mais tomado
    if zn in ("t1", "t2", "escada"):
        if g > 0.74 and zn != "escada":
            return S("moss_block")
        if g > 0.64:
            return S("mossy_cobblestone")
        if n < 0.36:
            return S("polished_andesite")
        if n < 0.54:
            return S("stone_bricks")
        return TIJOLO
    if zn in ("queda", "monte"):
        return o.escolhe({S("cobblestone"): 4, S("gravel"): 2, S("andesite"): 3, TIJOLO: 2, S("mossy_cobblestone"): 2,
                          S("coarse_dirt"): 1}, "queda", x, z)
    if zn in ("fosso", "rampa"):
        if g > 0.68:
            return S("moss_block")
        if n > 0.7:
            return S("gravel")
        return S("tuff") if n < 0.35 else S("deepslate") if n < 0.55 else S("cobbled_deepslate")
    return S("stone")


def esculpir(o, h, zona):
    """Abre o poço (ar até a clareira), põe o piso de cada coluna e forra toda face que fica à vista."""
    for (x, z), y in h.items():
        zn = zona[(x, z)]
        if zn == "paredao":
            continue
        if zn != "borda":
            for yy in range(y + 1, 2):
                o.terreno.pop((x, yy, z), None)
                o.ar(x, yy, z)
            if zn != "arena":
                o.por(x, y, z, piso_de(o, x, z, zn, y))
                o.terreno.pop((x, y, z), None)
            o.por(x, y - 1, z, S("stone"), so_vazio=True)
            o.chao[(x, z)] = y
        viz = [h.get((x + a, z + b), CLAREIRA) for a in (-1, 0, 1) for b in (-1, 0, 1)]
        for yy in range(min(viz) + 1, y):
            o.por(x, yy, z, rocha(o, x, yy, z))
            o.terreno.pop((x, yy, z), None)
    # saliências: a parede não é um corte reto
    for (x, z), y in list(h.items()):
        if zona[(x, z)] not in ("fosso", "t2", "t1"):
            continue
        for d, (dx, dz) in DIRS.items():
            alto = h.get((x + dx, z + dz), y)
            if alto - y < 5 or zona.get((x + dx, z + dz)) == "paredao":
                continue
            for yy in range(y + 1, alto):
                n = o.ruido("saliencia", x * 1.1 + yy * 0.9, z * 1.1 - yy * 0.7, 2.1)
                baixa = yy - y <= 2 and n > 0.66                   # o pé: entulho encostado
                alta = yy - y >= 4 and n > 0.82                    # a rocha que avança lá em cima
                if baixa or alta:
                    s = rocha(o, x, yy, z)
                    if o.acaso("sal_forma", x, yy, z) < 0.35 and s.name.endswith(("cobblestone", "andesite", "stone")):
                        base = s.name.split(":")[1]
                        s = degrau(d, base) if base in ("cobblestone", "andesite", "stone", "mossy_cobblestone") else s
                    o.por(x, yy, z, s)


def degraus(o, h, zona):
    """Escada onde a trilha sobe 1 bloco: a coluna de cima vira degrau voltado para a de baixo."""
    for (x, z), y in h.items():
        zn = zona[(x, z)]
        if zn not in ("escada", "queda", "rampa"):
            continue
        for d, (dx, dz) in DIRS.items():
            q = (x + dx, z + dz)
            if h.get(q) == y - 1 and zona.get(q) in ("escada", "queda", "rampa", "t1", "t2", "arena", "fosso"):
                if zn == "escada":
                    nome = "imperial" if o.acaso("deg", x, z) < 0.65 else "cobblestone"
                else:
                    nome = o.escolhe([("cobblestone", 4), ("andesite", 3), ("imperial", 2), ("mossy_cobblestone", 2)],
                                     "deg_q", x, z)
                o.por(x, y, z, degrau(OPOSTO[d], nome))
                break


def cornijas(o, h, zona):
    """Nos lábios dos terraços: beiral de lajes em trechos, com a sombra embaixo (nunca contínuo)."""
    for (x, z), y in h.items():
        if zona[(x, z)] not in ("borda", "t1", "t2", "arena"):
            continue
        for d, (dx, dz) in DIRS.items():
            q = (x + dx, z + dz)
            if h.get(q, y) > y - 5 or o.cheio(q[0], y, q[1]):
                continue
            if o.ruido("cornija", x, z, 3.4) > 0.47:
                o.por(q[0], y, q[1], degrau(OPOSTO[d], "imperial", "top") if o.acaso("cf", x, z) < 0.6
                      else laje("imperial", "top"))
                o.por(x, y, z, TIJOLO)


# ================================================================== as colunatas e os nichos
def pe_da_parede(h, az, nivel_alto, nivel_baixo):
    """A primeira coluna do nível baixo encostada na parede que sobe até o alto, no azimute (indo de dentro para
    fora). Devolve ((x, z), direção da parede) ou None."""
    ant = None
    for i in range(18, 70):
        q = ponto(az, i * 0.45)
        if h.get(q) is None:
            break
        if ant is not None and h[ant] == nivel_baixo and h[q] >= nivel_alto and q != ant:
            return ant, cardeal(q[0] - ant[0], q[1] - ant[1])
        ant = q
    return None


def colunata(o, h, azs, alto, baixo, quebra):
    """Colunas na frente da parede, com capitel e a verga que ainda resta entre vizinhas."""
    ant = None
    for i, az in enumerate(azs):
        p = pe_da_parede(h, az, alto, baixo)
        if p is None:
            ant = None
            continue
        (x, z), d = p
        cheia = alto - baixo - 1
        alt = quebra.get(az, cheia)
        o.por(x, baixo, z, TIJOLO)
        for k in range(1, alt + 1):
            y = baixo + k
            parte = "single" if alt == 1 else "base" if k == 1 else "top" if k == alt else "middle"
            o.por(x, y, z, fuste(parte))
        if alt == cheia:                                     # o capitel e o ábaco sob o lábio
            o.por(x, alto, z, TIJOLO)
            for dd, (a, b) in DIRS.items():
                if dd != d and not o.cheio(x + a, alto, z + b) and o.acaso("abaco", x, alto, z, dd) < 0.8:
                    o.por(x + a, alto, z + b, degrau(OPOSTO[dd], "imperial", "top"))
            if ant is not None and abs(x - ant[0]) + abs(z - ant[1]) <= 8:
                n = max(abs(x - ant[0]), abs(z - ant[1]))
                for k in range(n + 1):
                    q = (int(round(ant[0] + (x - ant[0]) * k / n)), int(round(ant[1] + (z - ant[1]) * k / n)))
                    o.por(q[0], alto, q[1], TIJOLO)
                    o.por(q[0], alto - 1, q[1], laje("imperial", "top"), so_vazio=True)
            ant = (x, z)
        else:
            ant = None
            if alt >= 2 and o.acaso("lasca", x, z) < 0.7:
                o.por(x, baixo + alt + 1, z, S("oldstories:imperial_brick_wall"))


def colunatas(o, h):
    # a parede da borda, vista do terraço de cima (sul e sudoeste: em frente a quem chega)
    colunata(o, h, (168, 177, 186, 207, 216, 226, 246, 255), CLAREIRA, T1, {207: 3, 246: 5})
    colunata(o, h, (18, 30, 44, 55), CLAREIRA, T1, {30: 2, 55: 4})
    # a parede do terraço de cima, vista do de baixo (norte e leste)
    colunata(o, h, (10, 22, 34, 43, 66, 80, 90, 99), T1, T2, {22: 4, 80: 2, 99: 5})
    colunata(o, h, (190, 204, 218, 330, 342), T1, T2, {204: 1, 330: 3})
    # a parede do fosso
    colunata(o, h, (24, 52, 76, 122, 150, 202, 226, 250, 292, 338), T2, FOSSO, {52: 3, 150: 4, 250: 2, 338: 5})


def nichos(o, h):
    """Nichos escavados na parede: vão em arco, 3 de largura e 4 de altura, com o fundo escuro e uma luz."""
    for az, alto, baixo, o_que in ((184, CLAREIRA, T1, "altar"), (212, CLAREIRA, T1, "bau"),
                                   (38, CLAREIRA, T1, "vazio"), (50, T1, T2, "altar"), (72, T1, T2, "druza"),
                                   (4, T1, T2, "vazio"), (214, T2, FOSSO, "druza"), (62, T2, FOSSO, "vazio")):
        p = pe_da_parede(h, az, alto, baixo)
        if p is None:
            continue
        (x, z), d = p
        dx, dz = DIRS[d]
        px, pz = -dz, dx
        for prof in (1, 2, 3):
            for lado in (-2, -1, 0, 1, 2):
                cx, cz = x + dx * prof + px * lado, z + dz * prof + pz * lado
                for k in range(0, 6):
                    y = baixo + k
                    if y > alto - 1:
                        continue
                    dentro = prof < 3 and abs(lado) <= 1 and 1 <= k <= 4
                    if dentro:
                        o.terreno.pop((cx, y, cz), None)
                        if k == 4 and abs(lado) == 1:
                            o.por(cx, y, cz, degrau(cardeal(px * lado, pz * lado), "imperial", "top"))
                        else:
                            o.ar(cx, y, cz)
                    elif prof == 3:
                        o.por(cx, y, cz, VEIO if o.acaso("nf", cx, y, cz) < 0.25 else S("deepslate_tiles"))
                    elif prof == 1 and abs(lado) == 2:
                        o.por(cx, y, cz, TIJOLO)
                    elif k == 0 or k == 5 or abs(lado) == 2:
                        o.por(cx, y, cz, TIJOLO)
        fx, fz = x + dx * 2, z + dz * 2
        if o_que == "altar":
            o.por(fx, baixo + 1, fz, S("chiseled_deepslate"))
            o.por(fx, baixo + 2, fz, S("candle", candles=3, lit=True, waterlogged=False))
        elif o_que == "bau":
            o.por(fx, baixo + 1, fz, S("chest", facing=OPOSTO[d], type="single", waterlogged=False))
            o.por(fx + px, baixo + 1, fz + pz, S("candle", candles=2, lit=True, waterlogged=False))
        elif o_que == "druza":
            o.por(fx, baixo + 1, fz, papel_druza("veil_druse", OPOSTO[d]))
            o.por(fx + px, baixo + 1, fz + pz, S("soul_lantern", hanging=False, waterlogged=False))
        else:
            o.por(fx, baixo + 1, fz, laje("cobblestone"))
            o.por(fx - px, baixo + 1, fz - pz, S("cobweb"))


def papel_druza(nome, face_para="north"):
    return S(f"oldstories:{nome}", face="floor", facing=face_para, stage=0)


# ================================================================== a arena, o fosso e a ponte
def arena(o, h):
    """O piso da ilha: pedra clara com veios do Véu que saem do altar e se partem (a luz que se lê de cima)."""
    veios = set()
    for k, az0 in enumerate((14, 83, 151, 205, 262, 322)):
        az, r = az0, 2.5
        while r < 9.2:
            az += (o.acaso("veio_a", k, int(r * 3)) - 0.5) * 30
            veios.add(ponto(az, r))
            if r > 5 and o.acaso("veio_b", k, int(r * 3)) < 0.18:
                veios.add(ponto(az + 14, r + 0.7))
            r += 0.5
    for (x, z), y in h.items():
        if y != ARENA or math.hypot(x, z) > 11:
            continue
        r = math.hypot(x, z)
        if (x, z) in veios:
            s = ACESO if o.acaso("va", x, z) < 0.7 else VEIO
        elif 5.4 < r < 6.5:
            s = TIJOLO
        elif r > 7.7:
            s = S("deepslate_tiles") if o.ruido("aro", x, z, 2.0) < 0.6 else S("cracked_deepslate_tiles")
        else:
            n = o.ruido("arena_p", x, z, 2.4)
            s = S("calcite") if n < 0.36 else S("polished_diorite") if n < 0.6 else S("diorite") if n < 0.78 \
                else S("polished_andesite")
        o.por(x, y, z, s)
        o.terreno.pop((x, y, z), None)
    # o altar baixo sob o Coração: dois degraus, o centro livre para a luta
    for x in range(-2, 3):
        for z in range(-2, 3):
            r = math.hypot(x, z)
            if r <= 1.5:
                o.por(x, ARENA + 1, z, S("chiseled_deepslate") if (x, z) != (0, 0) else ACESO)
            elif r <= 2.3:
                o.por(x, ARENA + 1, z, degrau(OPOSTO[cardeal(x, z)], "polished_diorite"))
    # os tocos de coluna na beira da arena (alturas desiguais, vãos largos para entrar)
    for az, alt in ((38, 6), (72, 2), (117, 4), (168, 7), (228, 1), (254, 5), (322, 3)):
        x, z = ponto(az, 7.6)
        o.por(x, ARENA + 1, z, TIJOLO)
        for k in range(1, alt + 1):
            o.por(x, ARENA + 1 + k, z, fuste("single" if alt == 1 else "base" if k == 1 else
                                             "top" if k == alt else "middle"))
        if alt >= 5:
            o.por(x, ARENA + alt + 2, z, laje("imperial"))
            if o.cheio(x + 1, ARENA, z):
                o.por(x + 1, ARENA + 1, z, S("soul_lantern", hanging=False, waterlogged=False))


def fosso(o, h):
    """O fundo: tambores de coluna caídos, ossos, drusas e a luz do Véu."""
    for k, (az, r, ang, n) in enumerate(((52, 10.4, 140, 6), (118, 10.8, 40, 5), (192, 10.6, 100, 4),
                                         (240, 10.2, 150, 3), (338, 11.2, 70, 5))):
        x0, z0 = polar(az, r)
        ux, uz = polar(ang, 1.0)
        for i in range(n):
            if i == n // 2:
                continue
            x, z = int(round(x0 + ux * i)), int(round(z0 + uz * i))
            if h.get((x, z)) == FOSSO:
                o.por(x, FOSSO + 1, z, TIJOLO if (i + k) % 3 else S("polished_deepslate"))
    for (x, z), y in h.items():
        if y != FOSSO or o.cheio(x, y + 1, z):
            continue
        r = o.acaso("fundo", x, z)
        if r < 0.025:
            o.por(x, y + 1, z, papel_druza("veil_druse"))
        elif r < 0.045:
            o.por(x, y + 1, z, S("bone_block", axis="x" if r < 0.035 else "z"))
        elif r < 0.09:
            o.por(x, y + 1, z, laje("cobblestone"))
        elif r < 0.11:
            o.por(x, y + 1, z, S("cobblestone"))
    for az in (22, 168, 282):                                # as drusas grandes
        for r in (10.8, 10.2, 11.4):
            x, z = ponto(az, r)
            if all(h.get((x + a, z + b)) == FOSSO and not o.cheio(x + a, FOSSO + 1, z + b)
                   for a in (-1, 0, 1) for b in (-1, 0, 1)):
                o.por(x, FOSSO + 1, z, papel_druza("veil_druse_large"))
                break


def ponte(o):
    """A ponte norte, do terraço de baixo à arena: desce 4, com arco por baixo e o parapeito quase todo caído."""
    fim = -int(round(boca(0) - 3 - 5)) - 1                   # onde o terraço de baixo começa no azimute 0
    z0, z1 = fim, -9
    n = z1 - z0
    ys = {}
    for z in range(z0, z1 + 1):
        t = min(1.0, max(0.0, (z - z0 - 1) / (n - 3)))
        ys[z] = T2 - int(round(4 * t))
    for z, y in ys.items():
        for x in (-1, 0, 1):
            for yy in range(y + 1, y + 4):
                o.ar(x, yy, z)
            s = degrau("north") if ys.get(z + 1, ARENA) == y - 1 else \
                (TIJOLO if o.acaso("ponte", x, z) < 0.75 else S("cracked_deepslate_bricks"))
            o.por(x, y, z, s)
            o.por(x, y - 1, z, TIJOLO)
        meio = abs((z - z0) / n - 0.5) * 2                   # o arco: grosso nas pontas, fino no meio
        for k in range(2, 2 + int(meio * meio * 4.5)):
            o.por(0, y - k, z, TIJOLO)
        for x in (-2, 2):
            if o.acaso("par", x, z) < 0.42:
                o.por(x, y, z, TIJOLO)
                o.por(x, y + 1, z, S("oldstories:imperial_brick_wall") if o.acaso("par2", x, z) < 0.7 else laje())
    for x in (-2, 2):                                        # os pilaretes com lanterna na boca da arena
        o.por(x, ARENA, -9, TIJOLO)
        for k in range(1, 3):
            o.por(x, ARENA + k, -9, S("oldstories:imperial_brick_wall"))
        o.por(x, ARENA + 3, -9, S("soul_lantern", hanging=False, waterlogged=False))


def plataforma(o):
    """A chegada: uma língua de pedra sobre o vazio, mais estreita na ponta partida, com mísulas por baixo."""
    r0 = int(round(boca(0)))
    for z in range(-r0 - 2, -r0 + 8):
        i = z + r0 + 2                                       # 0 na terra firme
        meia = 4 if i < 4 else 3 if i < 7 else 2
        for x in range(-meia, meia + 1):
            if i >= 8 and o.acaso("ponta", x, z) < 0.45:
                continue
            s = TIJOLO if abs(x) >= meia - 1 else \
                o.escolhe({S("polished_andesite"): 4, S("calcite"): 2, S("stone_bricks"): 2,
                           S("mossy_stone_bricks"): 1}, "plat", x, z)
            o.por(x, CLAREIRA, z, s)
            if i >= 2:
                o.por(x, CLAREIRA - 1, z, laje("imperial", "top") if abs(x) == meia else TIJOLO)
            o.chao[(x, z)] = CLAREIRA
        if i >= 3 and meia >= 3 and o.acaso("guarda", z) < 0.8:
            for x in (-meia, meia):
                if o.acaso("guarda2", x, z) < 0.65:
                    o.por(x, 0, z, S("oldstories:imperial_brick_wall"))
    for x in (-3, 3):                                        # as mísulas grandes que seguram a língua
        for k in range(1, 7):
            z = -r0 + 4 - k
            for yy in range(CLAREIRA - 2 - (6 - k), CLAREIRA - 1):
                o.por(x, yy, z, TIJOLO)
            o.por(x, CLAREIRA - 3 - (6 - k), z, degrau("north", "imperial", "top"))
    for x, alt, cap in ((-5, 11, True), (5, 6, False)):      # o portal: duas colunas desiguais
        z = -r0 - 2
        pilar_cruz(o, x, z, CLAREIRA + 1, alt, cap)


def pilar_cruz(o, cx, cz, y0, alt, capitel):
    """Pilar de seção em cruz (lê redondo): sapata larga, miolo de tijolo e colunelos nos quatro braços."""
    for dx in (-1, 0, 1):
        for dz in (-1, 0, 1):
            o.por(cx + dx, y0 - 1, cz + dz, TIJOLO)
            o.por(cx + dx, y0, cz + dz, laje() if dx and dz else TIJOLO)
    for k in range(1, alt):
        o.por(cx, y0 + k, cz, TIJOLO)
    for i, (d, (dx, dz)) in enumerate(DIRS.items()):
        topo = max(2, alt - 1 - (0 if capitel else int(o.acaso("braco", cx, cz, d) * 3)))
        for k in range(1, topo + 1):
            o.por(cx + dx, y0 + k, cz + dz, fuste("base" if k == 1 else "top" if k == topo else "middle"))
    if capitel:
        for dx in (-1, 0, 1):
            for dz in (-1, 0, 1):
                o.por(cx + dx, y0 + alt, cz + dz, TIJOLO)
        for d, (dx, dz) in DIRS.items():
            for l in (-1, 0, 1):
                a, b = dx * 2 + (-dz) * l, dz * 2 + dx * l
                o.por(cx + a, y0 + alt, cz + b, degrau(OPOSTO[d], "imperial", "top"))
        o.por(cx, y0 + alt + 1, cz, laje())


# ================================================================== as costelas da cúpula
def catmull(pts, passos=40):
    ext = [pts[0]] + pts + [pts[-1]]
    for i in range(1, len(ext) - 2):
        p0, p1, p2, p3 = ext[i - 1:i + 3]
        for k in range(passos):
            t = k / passos
            yield tuple(0.5 * (2 * p1[j] + (-p0[j] + p2[j]) * t + (2 * p0[j] - 5 * p1[j] + 4 * p2[j] - p3[j]) * t * t
                               + (-p0[j] + 3 * p1[j] - 3 * p2[j] + p3[j]) * t ** 3) for j in range(3))
    yield tuple(pts[-1])


def costela(o, nome, nos, larg=(5.0, 2.4), gros=(3.6, 1.8), quebrada=True, anel=7.0):
    """Uma costela: tubo de seção achatada ao longo da curva, com cintas salientes, espinha clara no dorso e
    degraus amaciando a escadinha. nos = [(azimute, raio, y)]."""
    P = [(*polar(a, r), y) for a, r, y in nos]               # (x, z, y)
    am = list(catmull(P))
    compr = [0.0]
    for a, b in zip(am, am[1:]):
        compr.append(compr[-1] + math.dist(a, b))
    total = compr[-1]
    celulas = {}
    for (x, z, y), s in zip(am, compr):
        t = s / total
        w = larg[0] + (larg[1] - larg[0]) * t
        g = gros[0] + (gros[1] - gros[0]) * t
        cinta = anel and (s % anel) < 1.1 and s > 3
        if cinta:
            w, g = w + 1.0, g + 0.7
        az = azimute(x, z) if math.hypot(x, z) > 1.5 else nos[0][0]
        tx, tz = polar(az + 90, 1.0)
        R = int(max(w, g) / 2) + 2
        for ix in range(int(x) - R, int(x) + R + 1):
            for iy in range(int(y) - R, int(y) + R + 1):
                for iz in range(int(z) - R, int(z) + R + 1):
                    lado = (ix - x) * tx + (iz - z) * tz
                    resto = math.sqrt(max(0.0, (ix - x) ** 2 + (iz - z) ** 2 + (iy - y) ** 2 - lado ** 2))
                    if abs(lado) <= w / 2 and resto <= g / 2:
                        if quebrada and t > 0.88 and o.acaso("ponta", nome, ix, iy, iz) < (t - 0.88) * 6:
                            continue
                        perto = (ix - x) ** 2 + (iz - z) ** 2 + (iy - y) ** 2
                        if (ix, iy, iz) not in celulas or perto < celulas[(ix, iy, iz)][3]:
                            # a cinta é do ponto mais próximo da curva: o anel sai limpo, sem malhar
                            celulas[(ix, iy, iz)] = (abs(lado), bool(anel) and (s % anel) < 1.2 and s > 3, s, perto)
    for (x, y, z), (lado, cinta, s, _) in celulas.items():
        if cinta:                                            # as cintas de mármore: o ritmo que dá a escala
            mat = S("polished_diorite") if o.acaso("cinta", x, y, z) < 0.85 else S("calcite")
        else:
            mat = TIJOLO if o.acaso(nome, x, y, z) < 0.96 else S("cracked_deepslate_bricks")
        o.por(x, y, z, mat)
        o.terreno.pop((x, y, z), None)
    # o amaciamento: meio degrau em cima e embaixo das quinas
    for (x, y, z) in list(celulas):
        for d, (dx, dz) in DIRS.items():
            for dy, meia in ((1, "bottom"),):
                q = (x - dx, y, z - dz)                      # ao lado da célula
                if q in celulas or o.cheio(*q) or (q[0], y - dy, q[2]) not in celulas:
                    continue
                if o.acaso("macio", nome, *q) < 0.7:
                    o.por(*q, degrau(d, "imperial", meia))
    return celulas


def costelas(o, h):
    B = boca
    # a mestra (sul-sudoeste): quase no topo dos paredões, atrás do Coração para quem chega
    costela(o, "mestra", [(199, B(199) - 1.5, -25), (199, B(199) - 0.8, -10), (199, B(199) + 0.4, 3),
                          (198, B(199) - 1.0, 16), (196, B(199) - 5.0, 28), (193, B(199) - 11, 35),
                          (188, B(199) - 17, 37.5), (180, 1.0, 35)],
            larg=(6.4, 2.6), gros=(4.4, 2.0), quebrada=False, anel=8.0)
    # a do sudeste e a do sudoeste, partidas em alturas diferentes
    costela(o, "sudeste", [(166, B(166) - 1.5, -25), (166, B(166) - 0.5, -8), (166, B(166) + 0.2, 6),
                           (165, B(166) - 3.5, 17), (163, B(166) - 9.0, 23)], larg=(5.0, 2.8), gros=(3.6, 2.2))
    costela(o, "sudoeste", [(238, B(238) - 1.5, -25), (238, B(238) - 0.4, -6), (237, B(238) - 0.4, 9),
                            (234, B(238) - 4.0, 22), (228, B(238) - 8.5, 28), (221, B(238) - 12, 29.5)],
            larg=(5.2, 2.2), gros=(3.6, 1.8))
    costela(o, "leste", [(70, B(70) - 1.2, -17), (70, B(70) - 0.2, -2), (70, B(70) - 1.5, 9),
                         (71, B(70) - 4.5, 13.5)], larg=(4.4, 3.0), gros=(3.0, 2.4), anel=6.0)
    costela(o, "toco", [(318, B(318) + 2.6, -2), (318, B(318) + 2.2, 4), (318, B(318) + 0.4, 7.5)],
            larg=(3.8, 3.0), gros=(2.8, 2.2), anel=0)
    # o resto do anel que unia as pontas: um arco partido saindo da mestra para o sudoeste
    costela(o, "anel", [(195, 15.0, 31), (207, 15.5, 30), (215, 15.0, 29.5)], larg=(2.0, 1.8), gros=(2.0, 1.6),
            anel=0)
    # a costela caída: o toco ainda atravessado no lábio sudeste e os dois pedaços no fundo, em linha. É o ponteiro
    # para o lado dos becos com segredo
    costela(o, "caida_1", [(133, B(133) + 4.6, 0), (132, B(133) + 1.0, 0.6), (131, B(133) - 4.0, -2.5)],
            larg=(3.6, 3.0), gros=(2.6, 2.4), anel=4.5)
    costela(o, "caida_2", [(131, 11.8, -23.4), (130, 9.6, -23.0)], larg=(3.4, 3.4), gros=(2.4, 2.4), anel=0)
    # correntes partidas penduradas nas pontas
    for az, r, y0, n in ((163, boca(166) - 9, 21, 9), (221, boca(238) - 12, 28, 14), (71, boca(70) - 4.5, 12, 6),
                         (215, 15.0, 28, 7)):
        x, z = ponto(az, r)
        y = y0 + 3
        while y > y0 - 4 and not o.cheio(x, y, z):
            y -= 1
        if o.cheio(x, y, z):
            for k in range(1, n):
                if o.cheio(x, y - k, z):
                    break
                o.por(x, y - k, z, S("chain", axis="y"))


def coracao(o):
    """O Coração do Véu: um cristal longo e torto suspenso sobre o altar, com núcleo de luz e estilhaços em volta."""
    cy = -6
    for y in range(-13, 3):
        t = (y - cy) / (8.5 if y >= cy else 7.5)
        raio = 4.1 * max(0.0, 1 - abs(t)) + 0.35
        ex, ez = 0.45 * (y - cy) / 7, -0.25 * (y - cy) / 7   # o eixo é torto
        for x in range(-5, 6):
            for z in range(-5, 6):
                a, b = abs(x - ex), abs(z - ez)
                d = max(a + b * 0.72, b + a * 0.5)           # facetas desiguais
                if d > raio:
                    continue
                if d <= raio - 1.2:
                    o.por(x, y, z, S("sea_lantern"))
                elif min(a, b) < 0.55 or y in (cy, 2, -13):          # as quatro arestas e a cinta do meio
                    o.por(x, y, z, ACESO)
                else:
                    o.por(x, y, z, S("cyan_stained_glass"))
    for az, r, y, n in ((24, 6.2, -5, 3), (96, 5.6, -9, 2), (161, 6.8, -2, 2), (214, 5.4, -11, 3),
                        (283, 6.6, -6, 4), (342, 5.0, 0, 2)):
        x, z = ponto(az, r)
        for k in range(n):
            o.por(x, y + k, z, S("cyan_stained_glass") if k != 1 else ACESO)
        if n >= 3:
            o.por(x + (1 if x < 0 else -1), y + 1, z, S("light_blue_stained_glass"))
    # a corrente que o segura na ponta da mestra
    topo = -1
    while topo < 40 and not o.cheio(0, topo + 1, 1):
        topo += 1
    if topo < 40:
        for y in range(1, topo + 1):
            o.por(0, y, 1, S("chain", axis="y"), so_vazio=True)


# ================================================================== a borda, os achados e o mato
def borda(o, h):
    """A borda inteira: restos do deambulatório (piso e parapeito em trechos), a calçada do norte e dois pilares."""
    for (x, z), y in h.items():
        r, az = math.hypot(x, z), azimute(x, z)
        if y != CLAREIRA or o.g(x, z) != CLAREIRA:
            continue
        fora = r - boca(az)
        if 0 < fora < 3.6 and o.ruido("deambulatorio", x, z, 4.2) > 0.50 + fora * 0.07:
            if not o.cheio(x, -1, z):
                o.por(x, -1, z, o.escolhe({TIJOLO: 5, S("andesite"): 2, S("mossy_cobblestone"): 3,
                                           S("cobblestone"): 2}, "deamb", x, z))
        beira = any(h.get((x + a, z + b), -1) < -5 for a, b in DIRS.values())
        if beira and abs(x) > 5 and o.ruido("parapeito", x, z, 3.0) > 0.60 and not o.cheio(x, 0, z):
            o.por(x, -1, z, TIJOLO)
            o.por(x, 0, z, S("oldstories:imperial_brick_wall") if o.acaso("pp", x, z) < 0.6 else laje())
    r0 = int(round(boca(0)))
    for z in range(-r0 - 13, -r0 - 2):                       # a calçada que vinha da fenda
        meio = math.sin(z / 5.0) * 1.4
        forca = 1.0 - (-r0 - 3 - z) / 13.0
        for dx in range(-3, 4):
            x = int(round(meio)) + dx
            if o.g(x, z) != CLAREIRA or o.ruido("calcada", x, z, 1.7) > forca * (1.0 - abs(dx) * 0.14) + 0.12:
                continue
            o.por(x, -1, z, o.escolhe({TIJOLO: 4, S("andesite"): 3, S("cobblestone"): 2,
                                       S("mossy_cobblestone"): 3}, "calc", x, z), so_vazio=True)
    # os pilares que restam na borda: poucos, de alturas bem diferentes, nunca em passo regular
    for az, fora, alt, cap in ((208, 2.6, 9, True), (256, 2.8, 4, False), (146, 2.6, 6, False),
                               (40, 2.8, 3, False)):
        x, z = ponto(az, boca(az) + fora)
        if o.g(x, z) == CLAREIRA:
            pilar_cruz(o, x, z, 0, alt, cap)


def alcancaveis(o, ini=(0, 0, -34)):
    """Onde se chega a pé desde a fenda do norte (de pé = apoio embaixo e 2 livres; sobe e desce 1)."""
    from collections import deque
    solto = ("air", "short_grass", "fern", "moss_carpet", "vine", "ivy", "candle", "cobweb", "druse", "hanging_roots")

    def livre(p):
        s = o.b.get(p) or o.terreno.get(p)
        return s is None or any(k in s.name.split(":")[1] for k in solto if k != "air") or s.name == "minecraft:air"

    def pe(p):
        x, y, z = p
        return not livre((x, y - 1, z)) and livre(p) and livre((x, y + 1, z))
    vistos, fila = {ini}, deque([ini])
    while fila:
        x, y, z = fila.popleft()
        for a, b in DIRS.values():
            for dy in (0, 1, -1):
                n = (x + a, y + dy, z + b)
                if abs(n[0]) <= 34 and abs(n[2]) <= 37 and n not in vistos and pe(n)                         and (dy != 1 or livre((x, y + 2, z))):
                    vistos.add(n)
                    fila.append(n)
    return vistos


def achados(o, h):
    """Os dois baús que não ficam à vista: junto do entulho do desabamento e no fundo, contra a parede."""
    chao = alcancaveis(o)

    def esconder(az0, nivel):
        melhor = None
        for (x, y, z) in chao:
            if not nivel(y) or abs((azimute(x, z) - az0 + 180) % 360 - 180) > 25 or math.hypot(x, z) < 10:
                continue
            cobre = sum(o.cheio(x + a, y, z + b) for a, b in DIRS.values())
            vizinho = any((x + a, y, z + b) in chao for a, b in DIRS.values())
            if not vizinho or cobre >= 4:
                continue
            nota = (cobre, math.hypot(x, z), -abs(x), -abs(z))
            if melhor is None or nota > melhor[0]:
                melhor = (nota, (x, y, z))
        if melhor:
            x, y, z = melhor[1]
            o.por(x, y, z, S("chest", facing=cardeal(-x, -z), type="single", waterlogged=False))

    esconder(128, lambda y: -16 < y < -8)
    esconder(216, lambda y: y <= -23)


def copa(o, cx, cy, cz, rx, ry, folha):
    for x in range(int(cx - rx) - 1, int(cx + rx) + 2):
        for y in range(int(cy - ry) - 1, int(cy + ry) + 2):
            for z in range(int(cz - rx) - 1, int(cz + rx) + 2):
                d = ((x - cx) / rx) ** 2 + ((y - cy) / ry) ** 2 + ((z - cz) / rx) ** 2
                if d <= 1.0 + (o.ruido("copa", x + y * 3.1, z - y * 2.3, 2.0) - 0.5) * 0.9:
                    if not o.cheio(x, y, z):
                        o.por(x, y, z, S(folha, persistent=True, distance=1, waterlogged=False))


def tronco(o, pts, madeira="oak"):
    for (x0, y0, z0), (x1, y1, z1) in zip(pts, pts[1:]):
        n = max(abs(x1 - x0), abs(y1 - y0), abs(z1 - z0), 1)
        ant = (x0, y0, z0)
        for i in range(n + 1):
            p = tuple(int(round(a + (b - a) * i / n)) for a, b in ((x0, x1), (y0, y1), (z0, z1)))
            for k in range(3):
                if p[k] != ant[k]:
                    q = list(ant)
                    q[k] = p[k]
                    ant = tuple(q)
                    o.por(*ant, S(f"{madeira}_log", axis="xyz"[k]))
            o.por(*p, S(f"{madeira}_log", axis="y"))
            ant = p


def mato(o, h, zona):
    # a árvore grande que nasceu no lábio leste e se debruça sobre o poço, e a menor ao norte dela
    ax, az_ = ponto(84, boca(84) + 2.5)
    tronco(o, [(ax, -1, az_), (ax, 4, az_), (ax - 3, 7, az_ - 1), (ax - 5, 9, az_ - 1)], "dark_oak")
    tronco(o, [(ax, 4, az_), (ax + 1, 8, az_ + 2)], "dark_oak")
    copa(o, ax - 5, 10.5, az_ - 1, 4.8, 2.8, "dark_oak_leaves")
    copa(o, ax + 1, 9.5, az_ + 3, 3.4, 2.4, "oak_leaves")
    bx, bz = ponto(52, boca(52) + 2.5)
    tronco(o, [(bx, -1, bz), (bx, 3, bz), (bx - 1, 6, bz + 1)])
    copa(o, bx - 1, 7, bz + 1, 3.4, 2.4, "oak_leaves")
    # raízes descendo a parede debaixo das árvores
    for azr in (74, 80, 86, 93, 56):
        p = pe_da_parede(h, azr, CLAREIRA, T2) or pe_da_parede(h, azr, CLAREIRA, T1)
        x, z = ponto(azr, boca(azr) - 0.8)
        y = -1
        while y > -24 and o.acaso("raiz", azr, y) < 0.93:
            if not o.cheio(x, y, z):
                o.por(x, y, z, S("oak_wood", axis="y"))
            y -= 1
            if o.cheio(x, y, z):
                break
    # moitas no leste, nos terraços e no desabamento
    for az, r, rr, folha in ((60, 14.5, 1.8, "azalea_leaves"), (88, 13.0, 2.2, "oak_leaves"),
                             (102, 14.0, 1.5, "flowering_azalea_leaves"), (140, 20.0, 1.6, "azalea_leaves"),
                             (226, 20.0, 1.3, "azalea_leaves"), (30, 22.0, 1.4, "oak_leaves"),
                             (112, 22.0, 2.0, "azalea_leaves")):
        x, z = ponto(az, r)
        copa(o, x, h.get((x, z), -1) + 1, z, rr, rr * 0.85, folha)
    # hera nas faces de pedra, em manchas que descem
    for (x, y, z), s in list(o.b.items()):
        if y > 3 or s.name not in ("oldstories:imperial_brick", "minecraft:stone", "minecraft:andesite",
                                   "minecraft:deepslate_bricks", "minecraft:cobblestone", "minecraft:tuff",
                                   "minecraft:mossy_cobblestone"):
            continue
        for d, (dx, dz) in DIRS.items():
            q = (x + dx, y, z + dz)
            v = o.get(*q)
            if v is None or v.name != "minecraft:air":
                continue
            peso = 0.07 if x > 6 else 0.0
            if o.ruido("hera", x + y * 0.2, z - y * 0.35, 3.0) + peso > 0.77:
                lados = {k: False for k in ("north", "south", "east", "west", "up")}
                lados[OPOSTO[d]] = True
                o.por(*q, papel("hera", **lados))
    # cipós caindo dos lábios
    for (x, z), y in h.items():
        if zona[(x, z)] not in ("borda", "t1"):
            continue
        for d, (dx, dz) in DIRS.items():
            q = (x + dx, z + dz)
            if h.get(q, y) > y - 6 or o.ruido("cipo", x, z, 2.6) < 0.64 or not o.cheio(x, y - 1, z):
                continue
            n = 2 + int(o.acaso("cipo_n", x, z, d) * 7)
            lados = {k: False for k in ("north", "south", "east", "west", "up")}
            lados[OPOSTO[d]] = True
            for k in range(1, n):
                v = o.get(q[0], y - k, q[1])
                if (v is not None and v.name != "minecraft:air") or not o.cheio(x, y - k, z):
                    break
                o.por(q[0], y - k, q[1], S("vine", **lados))
    # capim e musgo no chão
    for (x, z), y in h.items():
        if zona[(x, z)] == "paredao":
            continue
        s = o.get(x, y, z)
        nome = s.name if s is not None else getattr(o.terreno.get((x, y, z)), "name", "")
        v = o.get(x, y + 1, z)
        if v is not None and v.name != "minecraft:air":
            continue
        r = o.acaso("erva", x, z)
        n = o.ruido("erva_m", x, z, 3.4) + (0.1 if x > 6 else 0.0)
        if nome in ("minecraft:moss_block", "minecraft:grass_block"):
            if r < 0.06 + n * 0.26:
                o.por(x, y + 1, z, S("fern") if r < 0.08 else S("short_grass"))
            elif r > 0.86 and nome == "minecraft:moss_block":
                o.por(x, y + 1, z, S("moss_carpet"))
        elif nome in ("minecraft:mossy_cobblestone", "minecraft:andesite", "minecraft:cobblestone") \
                and zona[(x, z)] != "escada" and n > 0.68 and r < 0.3:
            o.por(x, y + 1, z, S("moss_carpet"))


def luzes(o, h):
    """Lanternas de almas ao longo da descida: marcam o caminho de quem está embaixo."""
    for az, r, nivel in ((300, None, None), (250, 15.0, T1), (214, 18.0, T1), (172, 19.0, T1), (96, 13.2, T2),
                         (46, 15.5, T2), (12, 20.0, T2), (344, None, None)):
        if r is None:
            r, nivel = boca(az) - 1.0, None
        for passo in (0.0, 0.8, -0.8, 1.6, -1.6):
            x, z = ponto(az, r + passo)
            y = h.get((x, z))
            if y is None or (nivel is not None and y != nivel):
                continue
            v, base = o.get(x, y + 1, z), o.get(x, y, z)
            if (v is not None and v.name != "minecraft:air") or base is None or "stairs" in base.name \
                    or "slab" in base.name:
                continue
            o.por(x, y + 1, z, S("soul_lantern", hanging=False, waterlogged=False))
            break


def aceitar(o):
    for chave in ("solto:-4,-6,0", "solto:-6,-6,-1", "solto:-3,-11,4", "solto:2,-4,-6", "solto:-2,0,-5",
                  "solto:2,-2,6", "solto:6,-9,1"):
        o.aceitar(chave, "o Coração do Véu e os estilhaços dele flutuam de propósito")
    for p in ((6, 22, 16),):                                 # migalha da costela partida
        o.tirar(*p)
    o.aceitar("fresta:imperial_column:do_lado", "o colunelo redondo encostado na parede mostra o vão: é o que faz "
              "a colunata ler como colunas soltas e dar sombra")
    for (x, y, z), s in list(o.b.items()):                   # folha solta de copa
        if s.name.endswith("_leaves") and not any(
                o.cheio(x + a, y + b, z + c) for a, b, c in ((1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0),
                                                             (0, 0, 1), (0, 0, -1))):
            o.ar(x, y, z) if y <= 1 else o.tirar(x, y, z)
    o.nota("os baús estão vazios: o loot entra quando a tabela ou a quest do labirinto existir")
