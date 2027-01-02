"""A escada do mel: o favo pendura debaixo da pedra, e alguém achou um jeito de chegar lá.

Ficha: as abelhas bravas fazem casa na barriga do paredão, onde a chuva não pega. Ivarn amarrou um mastro na rocha e sobe com a faca entre os dentes: o mel vai
para a pomada da avó e para o licor da taverna. Embaixo fica o fogo de capim, que só se acende para subir. Ele tira um favo por vez e deixa os outros: a marca
clara na pedra é do último.

Coordenadas: x leste (para o remanso), z sul, y=0 o nível do remanso (62). A trilha passa em x 9..13, olhando para cima.
"""

from __future__ import annotations

import math

from mesa.obra import natureza as nt
from mesa.obra.encaixe import rejunte
from mesa.obra.kit import Obra, S, papel
from mesa.obra.lugar import no_lugar

VISTAS = {
    "trilha": dict(olho=[9, "+1.7", -13], alvo=[3, 14, 0], fov=78),
    "baixo": dict(olho=[13, "+1.7", 2], alvo=[2, 14, -2], fov=80),
    "tablado": dict(olho=[4.5, 15.2, -7.2], alvo=[4, 14.6, 1], fov=80),
}
SOB = 17                                                                                     # o y da barriga da pedra


def construir() -> Obra:
    o = Obra("escada_do_mel")
    L = no_lugar(o, piso=62)
    L.vestir(o, -14, 24, -18, 16)

    def rocha(x, y, z):
        n = o.ruido("veio", x * 0.4 + 1.7 * y, z * 0.3, 2.0)                                 # em camadas deitadas: a pedra é de outro tempo que o barranco
        return S("tuff" if n > 0.70 else "andesite" if n > 0.42 else "stone" if n > 0.14 else "mossy_cobblestone")

    def frente(y, z):
        """Até que x vai a pedra: recuada embaixo, e a barriga que avança em cima."""
        w = 1 - min(1.0, abs(z + 0.5) / 8.6) ** 2.2
        t = (y - SOB) / 8
        solta = 1.3 * (o.ruido("face", y * 1.3, z, 2.3) - 0.5)
        if t < 0:
            return 1.2 * w + solta
        return 1.2 + 6.2 * w * math.sin(math.pi * min(1.0, 0.27 + 0.62 * t)) ** 0.8 + solta
    alto = lambda z: SOB + 7 + 2.2 * (o.ruido("topo", z, 0, 3.0) - 0.4) - 0.12 * abs(z)
    for z in range(-9, 9):
        for y in range(4, SOB + 10):
            if y > alto(z) + 0.5:
                continue
            for x in range(-7, math.floor(frente(y, z)) + 1):
                if y > o.g(x, z) or x > 0 and y == o.g(x, z):
                    o.por(x, y, z, rocha(x, y, z))
                    o.rochedo.add((x, y, z))
    for z in range(-9, 9):                                                                   # capim e raiz em cima, que é onde a terra segura
        for x in range(-7, 9):
            y = max((y for y in range(SOB, SOB + 11) if (x, y, z) in o.rochedo), default=None)
            if y is not None and y > o.g(x, z):
                o.por(x, y, z, S("grass_block", snowy=False) if o.ruido("relva", x, z, 2.2) > 0.7 else S("moss_block"))
                if o.acaso("mato", x, z) < 0.4:
                    o.por(x, y + 1, z, S("short_grass") if o.acaso("qual", x, z) < 0.6 else S("fern") if o.acaso("qual", x, z) < 0.8 else S("oxeye_daisy"))

    # os favos: lâminas em pé, lado a lado e com vão entre elas, que saem da barriga para fora e acabam em curva. É assim que a abelha brava faz; acompanhando a pedra, lia como azulejo amarelo
    def favo(z, fora, desce):
        """Uma lâmina: nasce na pedra em z, avança `fora` blocos e desce até `desce`, mais funda no meio."""
        xs = [x for x in range(0, 10) if (t := next((y for y in range(SOB + 4, SOB - 3, -1) if (x, y, z) in o.rochedo and not o.cheio(x, y - 1, z)), None)) is not None]
        if not xs:
            return
        xs = xs[-fora:]
        for n, x in enumerate(xs):
            teto = next(y for y in range(SOB + 4, SOB - 3, -1) if (x, y, z) in o.rochedo and not o.cheio(x, y - 1, z))
            u = (n + 0.5) / len(xs) * 2 - 1
            fundo = max(1, round(desce * math.sqrt(1 - 0.85 * u * u) + 0.5 * (o.acaso("favo", x, z) - 0.5)))
            for k in range(1, fundo + 1):
                o.por(x, teto - k, z, S("honey_block") if k == fundo and o.acaso("mel", x, z) < 0.5 else
                      S("bee_nest", facing="east", honey_level=5) if k == 1 and o.acaso("boca", x, z) < 0.3 else S("honeycomb_block"))
    for z, fora, desce in ((-6, 2, 1.6), (-4, 4, 3.4), (-2, 5, 5.0), (3, 4, 3.8), (5, 3, 2.6), (7, 2, 1.4)):
        favo(z, fora, desce)
    for z in (0, 1):                                                                         # a marca do que ele já tirou
        x = math.floor(frente(SOB, z))
        if o.cheio(x, SOB, z):
            o.por(x, SOB, z, S("honeycomb_block"))

    # o mastro amarrado na pedra, com os degraus, e o tablado ao lado do favo grande
    MX, MZ, TAB = 7, -8, 12
    pe = o.g(MX, MZ)
    for y in range(pe + 1, TAB + 4):
        o.por(MX, y, MZ, S("stripped_spruce_log", axis="y"))
        if y <= TAB + 1:
            o.por(MX + 1, y, MZ, S("ladder", facing="east", waterlogged=False))
    for x, z in ((MX + 1, -7), (MX + 1, -6), (MX + 1, -9), (MX + 2, -9), (MX + 2, -8), (MX + 2, -7), (MX + 2, -6)):          # o tablado dobra o mastro, com o furo da escada no meio
        o.por(x, TAB, z, S("spruce_planks"))
        if x == MX + 1 and z > -9:
            o.passeio.add((x, TAB + 1, z))
        else:
            o.por(x, TAB + 1, z, S("spruce_fence", waterlogged=False))
    o.passeio.add((MX + 1, TAB + 1, MZ))
    for x in range(1, MX):                                                                   # as vigas enfiadas na rocha
        for z in (-9, -7):
            if not o.cheio(x, TAB - 1, z) and o.g(x, z) < TAB - 1:
                o.por(x, TAB - 1, z, papel("tora_redonda_viga", axis="x", part="single"))
    for x in range(1, MX + 1):
        for z in range(-9, -5):
            if (x, z) != (MX, MZ) and not o.cheio(x, TAB, z) and (x, z) != (1, -6):
                o.por(x, TAB, z, S("spruce_planks") if o.ruido("tabua", x, z * 3, 2.0) < 0.6 else S("oldstories:archipelago_plank"))
                o.passeio.add((x, TAB + 1, z))
                for y in (1, 2, 3):
                    if (x, TAB + y, z) in o.rochedo:
                        o.ar(x, TAB + y, z)
    for x, z in ((1, -9), (2, -9), (4, -9), (6, -9), (MX, -9), (MX + 1, -6), (MX, -6), (6, -6), (5, -6), (4, -6), (3, -6), (2, -6)):
        o.por(x, TAB + 1, z, S("spruce_fence", waterlogged=False), so_vazio=True)
    o.por(5, TAB + 1, -9, papel("cesto", face="floor", look="fundo"), so_vazio=True)
    o.por(3, TAB + 1, -9, papel("barril", face="floor", facing="south"), so_vazio=True)
    o.por(4, TAB + 1, -8, papel("rolo_corda", face="floor", facing="south", look="rolo"), so_vazio=True)

    for z in range(-8, 9):                                                                   # raiz que furou a pedra e ficou pendurada na beira
        for x in range(2, 9):
            baixo = min((y for y in range(SOB - 3, SOB + 9) if (x, y, z) in o.rochedo), default=None)
            if baixo is None or o.acaso("raiz", x, z) > 0.07 or any(o.cheio(x, baixo - k, z) for k in (1, 2, 3)) or baixo - o.g(x, z) < 6:
                continue
            for k in range(3 + int(3 * o.acaso("fio", x, z))):                                   # de um bloco só, a raiz lia como um bicho agarrado na pedra
                o.por(x, baixo - 1 - k, z, papel("raiz", part="single", waterlogged=False))

    # embaixo: o fogo de capim, os potes, o pedaço que caiu
    fx, fz = 6, -1
    g = o.g(fx, fz)
    nt.chao(o, nt.roda(fx + 1, fz, 3.4, o), [("coarse_dirt", 4), ("gravel", 2), ("moss_block", 1)], "pe")
    o.por(fx, g, fz, S("hay_block", axis="y"))
    o.por(fx, g + 1, fz, S("campfire", lit=True, facing="south", signal_fire=True, waterlogged=False))
    rente = sorted(((x, z) for x in range(fx, 13) for z in range(-6, 6) if (x, z) != (fx, fz) and abs(o.g(x, z) - g) <= 1 and math.hypot(x - fx, z - fz) > 1.5
                    and max(o.g(x + i, z + j) for i, j in nt.LADOS) - o.g(x, z) <= 1 and not o.cheio(x, o.g(x, z) + 1, z)), key=lambda c: math.dist(c, (fx, fz)))
    for s in (S("decorated_pot", facing="north", cracked=False, waterlogged=False), papel("barril", face="floor", facing="north"), S("hay_block", axis="x"),
              S("decorated_pot", facing="east", cracked=False, waterlogged=False)):              # ao pé do fogo e no mesmo chão: espalhado pela encosta, parecia ter rolado dali
        if rente:
            x, z = rente.pop(0)
            o.por(x, o.g(x, z) + 1, z, s, so_vazio=True)
    for x in range(-2, 16):                                                                  # a flor de que elas vivem, da pedra até a água
        for z in range(-14, 14):
            k = o.acaso("flor", x, z)
            if k < 0.16 * o.ruido("canteiro", x, z, 4.0) * 2 and x not in range(9, 14):
                nt.planta(o, x, z, S(("allium", "oxeye_daisy", "cornflower", "azure_bluet", "dandelion")[int(k * 997) % 5]))
    o.so_de_ver(1, 8, -5, 6, 16, 8, "os degraus do barranco debaixo da barriga da pedra: só se chega voando, e é onde a abelha mora")
    o.nota("a escada do mel (a céu aberto): do tablado se alcança o favo grande; é de Ivarn, e o mel vai para a pomada e para o licor")
    nt.meio_degrau(o, [(x, z) for x in range(9, 13) for z in range(-2, 2)])                  # a trilha sobe ao passar pelo fogo
    rejunte(o)
    return o
