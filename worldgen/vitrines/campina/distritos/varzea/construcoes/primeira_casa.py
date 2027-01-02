"""A primeira casa: a porta no paredão, e a pedra cheia de nichos.

Ficha: no primeiro inverno Vaelis morou aqui, num oco da pedra, com a porta que o rio trouxe. As coisas que achava iam para os nichos que abriu na parede, do lado de
fora, para quem passasse na trilha reconhecer. Foi dando certo. Cada dono que vem buscar deixa uma vela no lugar vazio. Há quatro nichos que ninguém esvaziou.

Coordenadas: x leste (para dentro da pedra), z sul, y=0 o nível do rio (62). A trilha passa a oeste, a três blocos da parede.
"""

from __future__ import annotations

import math

from mesa.obra import natureza as nt
from mesa.obra.encaixe import rejunte
from mesa.obra.kit import Obra, S, papel
from mesa.obra.lugar import no_lugar

VISTAS = {
    "sul": dict(olho=[-5, 5.0, 10], alvo=[2, 5.6, 0], fov=74),
    "norte": dict(olho=[-2, 5.0, -10], alvo=[2, 5.4, 0], fov=74),
    "frente": dict(olho=[-5, 5.0, 1], alvo=[3, 5.6, -0.5], fov=84),
    "dentro": dict(olho=[3.3, 5.6, -0.4], alvo=[6.5, 4.6, 0.6], fov=96),
}
LARGO = 10


def construir() -> Obra:
    o = Obra("primeira_casa")
    L = no_lugar(o, piso=62)
    L.vestir(o, -14, 16, -16, 16)
    T = o.g(0, 0)                                                                            # o chão do terreiro, ao pé da pedra
    PX = 2                                                                                   # a face da pedra na porta

    def face(z):
        """A face acompanha o morro em lances de tamanho diferente, e fica reta no lance da porta."""
        if abs(z) <= 3:
            return PX
        return PX - 1 if 3 < z < 10 else PX - 2 if z > 9 else PX + 1

    def rocha(x, y, z):
        n = o.ruido("camada", 0.3 * x + 1.7 * y, 0.22 * z, 1.5)
        limo = o.ruido("limo", x + 0.7 * y, z, 1.8)
        if limo > 0.74 or y <= T + 1 and limo > 0.5:
            return S("mossy_cobblestone")
        return S("andesite" if n > 0.62 else "stone" if n > 0.36 else "tuff" if n > 0.2 else "cobblestone")
    alto = {z: T + 6 + round(3.0 * (o.ruido("crista", z, 0, 2.2) - 0.4)) - max(0, abs(z) - 8) for z in range(-LARGO, LARGO + 1)}
    for z in range(-LARGO, LARGO + 1):                                                       # a parede: da face para dentro, até encontrar o morro
        f = face(z)
        for x in range(f, f + 9):
            for y in range(min(T, o.g(x, z)), alto[z] + 1):
                if x <= f or o.g(x, z) < y:
                    o.por(x, y, z, rocha(x, y, z))
            if o.g(x, z) < alto[z]:
                o.chao[x, z] = alto[z]
                if x > f or o.acaso("topo", x, z) < 0.6:
                    o.por(x, alto[z], z, S("grass_block", snowy=False) if x > f else S("moss_block"))
        for x in range(f - 4, f):                                                            # a pedra que avançava sobre o terreiro
            for y in range(T + 1, alto[z] + 1):
                if o.g(x, z) >= y:
                    o.ar(x, y, z)
            if o.g(x, z) > T:
                o.chao[x, z] = T
                o.por(x, T, z, S("grass_block", snowy=False))
    tem = lambda z: o.ruido("aba", z, 4, 1.9) > 0.55
    for z in range(-LARGO, LARGO + 1):                                                       # a pedra não é prumo: aba em cima, pé que avança, e o que pende dela
        f, n = face(z), o.ruido("aba", z, 4, 1.9)
        if abs(z) > 3 and (n > 0.55 or tem(z - 1) and tem(z + 1)):                           # aba sem falha no meio: a falha lê como buraco no alto
            o.por(f - 1, alto[z] - 1, z, rocha(f - 1, alto[z] - 1, z))
            o.por(f - 1, alto[z], z, S("moss_block"))
            for k in range(1, 2 + int(3 * o.acaso("pende", z, 1))):
                o.por(f - 1, alto[z] - 1 - k, z, papel("musgo_pendente", part="single"), so_vazio=True)
        elif abs(z) > 3 and n < 0.4 and not o.cheio(f - 1, T + 1, z):
            o.por(f - 1, T + 1, z, S("mossy_cobblestone" if o.acaso("pe", z, 2) < 0.6 else "cobblestone"))
            if o.acaso("pe2", z, 2) < 0.5:
                o.por(f - 2, T + 1, z, S("mossy_cobblestone_slab", type="bottom", waterlogged=False), so_vazio=True)
        for x in (f - 1, f - 2):                                                             # o que avança assenta no chão
            if o.cheio(x, T + 1, z):
                for y in range(o.g(x, z), T + 1):
                    if not o.cheio(x, y, z):
                        o.por(x, y, z, S("mossy_cobblestone"))
    for z in range(-LARGO, LARGO + 1):                                                       # a hera que cai da crista, em cortinas: a pedra nua lia como muro
        f = face(z)
        if abs(z) <= 3 or o.ruido("hera", z, 9, 2.0) < 0.36:
            continue
        for y in range(alto[z] - 1, max(T + 1, alto[z] - 2 - int(4 * o.acaso("hera_fio", z, 3))), -1):
            if o.cheio(f, y, z) and not o.cheio(f - 1, y, z):
                o.por(f - 1, y, z, papel("hera", up=False, east=True, west=False, north=False, south=False), so_vazio=True)
    # a toca: a frente de tábua de barco, a porta do rio, uma janela, e quatro passos de pedra forrada
    tabua = lambda y, z: S("oldstories:archipelago_plank" if o.ruido("tabua", z * 0.4, y * 1.5, 1.4) < 0.58 else "spruce_planks")
    for x in range(PX, PX + 6):
        for z in range(-3, 4):
            for y in range(T, T + 5):
                dentro = PX < x < PX + 5 and abs(z) <= 2
                if dentro and T < y < T + 4:
                    o.ar(x, y, z)
                elif y == T:
                    o.por(x, y, z, S("spruce_planks") if dentro else rocha(x, y, z))
                elif y == T + 4 and dentro:
                    o.por(x, y, z, S("stripped_spruce_log", axis="z") if x % 2 else S("spruce_planks"))
                elif x == PX and abs(z) == 3 and y < T + 4:
                    o.por(x, y, z, S("stripped_dark_oak_log", axis="y"))
                elif x == PX and y == T + 4:
                    o.por(x, y, z, S("dark_oak_log", axis="z"))
                elif x == PX:
                    o.por(x, y, z, tabua(y, z))
                else:
                    o.por(x, y, z, rocha(x, y, z))
    for k, hh in ((1, "lower"), (2, "upper")):
        o.por(PX, T + k, -1, S("warped_door", facing="east", half=hh, hinge="left", open=False, powered=False))
    for z in (1, 2):
        o.por(PX, T + 2, z, S("glass_pane", north=True, south=True, east=False, west=False, waterlogged=False))
    o.por(PX - 1, T + 1, 1, S("stripped_oak_log", axis="y"))
    o.por(PX - 1, T + 2, 1, S("potted_blue_orchid"))
    for z in range(-3, 4):                                                                   # o beiral: telha de musgo em cima da porta, com um pedaço caído
        if z != 3:
            o.por(PX - 1, T + 4, z, S("oldstories:moss_roof_slab" if o.acaso("beiral", z, 0) < 0.6 else "dark_oak_slab", type="bottom", waterlogged=False))
    for z in (-3, 2):
        o.por(PX - 1, T + 3, z, S("dark_oak_fence", east=True, west=False, north=False, south=False, waterlogged=False))
    o.por(PX - 1, T + 3, -2, S("lantern", hanging=True, waterlogged=False))
    o.comodo("a toca", PX + 1, T + 1, -2, PX + 4, T + 3, 2)
    dentro = lambda x, y, z, s: o.por(x, y, z, s, comodo="a toca")
    dentro(PX + 4, T + 1, -2, papel("enxerga", face="floor", facing="south", look="enrolada"))
    dentro(PX + 4, T + 1, 2, papel("mesa", facing="west", part="single"))
    dentro(PX + 4, T + 2, 2, S("candle", candles=3, lit=True, waterlogged=False))
    dentro(PX + 3, T + 1, 2, papel("banqueta", facing="east"))
    dentro(PX + 1, T + 1, 2, papel("cesto", face="floor", look="fundo"))
    dentro(PX + 4, T + 1, 0, papel("barril", face="floor", facing="west"))
    dentro(PX + 4, T + 2, 0, S("decorated_pot", facing="west", cracked=False, waterlogged=False))
    for x, z, k in ((PX + 2, -2, 3), (PX + 4, -1, 7), (PX + 1, 1, 6), (PX + 3, 1, 5)):
        dentro(x, T + 3, z, papel("achado", face="ceiling", facing="west", look=k))
    dentro(PX + 2, T + 3, 0, S("lantern", hanging=True, waterlogged=False))
    o.vida("a toca", PX + 3, T + 1, 0, "olhar", "Vaelis", "a enxerga enrolada e a mesa de um só: o primeiro inverno, antes da casa dos achados", prova=(PX + 4, T + 1, -2))

    # os nichos: um bloco de fundo na pedra, sem dois colados, e cada um com o que sobrou
    FICA = ["vela", "achado", "vela", "flor", "vela", "achado", "vela", "vazio", "vela", "achado", "vela", "flor", "vela", "vazio", "achado", "vela", "vela", "vela"]
    abertos, n = set(), 0
    for z in sorted(range(-LARGO + 1, LARGO), key=lambda z: o.acaso("ordem", z, 3)):
        f = face(z)
        if abs(z) <= 3 or face(z - 1) > f or face(z + 1) > f:
            continue
        for y in sorted(range(T + 2, T + 6), key=lambda y: o.acaso("altura", y, z)):
            if y > alto[z] - 2 or o.cheio(f - 1, y, z) or n >= len(FICA) or any((z + i, y + j) in abertos for i in (-1, 0, 1) for j in (-1, 0, 1)):
                continue
            que = FICA[n]
            if que == "achado" and (y - 2 <= T or o.cheio(f - 1, y - 1, z) or (z, y - 2) in abertos):
                que = "vela"
            fundo = y - (que == "achado")                                                    # o que pende pede nicho de dois
            for k in range(fundo, y + 1):
                abertos.add((z, k))
                o.por(f + 1, k, z, S("smooth_stone"))
                o.ar(f, k, z)
            o.por(f, fundo - 1, z, S("polished_andesite"))                                   # a soleira gasta
            o.ar(f, y, z)
            if que == "vela":
                o.por(f, y, z, S("white_candle" if n % 3 else "candle", candles=1 + n % 3, lit=True, waterlogged=False))
            elif que == "flor":
                o.por(f, y, z, S("potted_azure_bluet" if n % 2 else "potted_blue_orchid"))
            elif que == "achado":
                o.por(f, y, z, papel("achado", face="ceiling", facing="west", look=(0, 1, 6, 3)[n % 4]))
            n += 1
    # o terreiro: onde se para, e o que se deixa
    nt.chao(o, [c for c in nt.faixa([(-2, 5), (-1, 0), (0, -5)], 4.0, o) if o.g(*c) == T and c[0] < face(c[1])], [("packed_mud", 4), ("gravel", 2), ("coarse_dirt", 2), ("moss_block", 1)], "parada", 2.2)
    for x, z, s in ((-1, 4, papel("banqueta", facing="east")), (1, -3, papel("cesto", face="floor", look="fundo")), (0, -4, S("decorated_pot", facing="west", cracked=False, waterlogged=False))):
        if x < face(z):
            o.por(x, o.g(x, z) + 1, z, s)
    for x, z, p in ((-1, 7, "fern"), (1, 5, "fern"), (1, -6, "azure_bluet"), (0, 8, "short_grass"), (2, -8, "fern")):
        nt.planta(o, x, z, S(p))
    o.chegada(PX - 1, T + 1, -1)
    o.nota("a primeira casa: Vaelis volta de sete em sete dias para trocar as velas; a porta fica aberta a quem quiser ver")
    o.nichos = len(abertos)
    rejunte(o)
    return o
