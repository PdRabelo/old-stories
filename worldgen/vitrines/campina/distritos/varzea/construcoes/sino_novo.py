"""O sino novo: a encomenda que chegou até a entrada do Vau e dali não passou.

Ficha: a cheia levou a torre e o sino (ver `o_que_ficou_no_fundo_b`). Anos depois a vila mineira fundiu outro, e o eixo da carroça partiu a cem passos do rio. Os
mineiros o penduraram ali mesmo, numa armação de tora, para não apodrecer na lama, e foram buscar outro eixo. Ninguém do Vau foi recebê-lo. Na primeira noite de vento
ele bateu, e o velho respondeu do fundo. De manhã o badalo estava amarrado na perna da armação. Passa-se por baixo dele.

A forma já foi outra: deitado parecia um forno, e de boca no chão, uma caldeira (crítica cega de 2027-01-01). Sino se reconhece pendurado.
Coordenadas: x leste, z sul; a estrada do norte passa a oeste, e a carroça ficou atrás, com a traseira no chão.
"""

from __future__ import annotations

import math

from mesa.obra import natureza as nt
from mesa.obra.encaixe import rejunte
from mesa.obra.kit import Obra, S, papel
from mesa.obra.lugar import no_lugar

VISTAS = {
    "estrada": dict(olho=[-12, "+1.7", 7], alvo=[2, "+6", 0], fov=76),
    "norte": dict(olho=[3, "+1.7", -12], alvo=[5, "+5", 0], fov=80),
    "baixo": dict(olho=[-2.5, "+1.7", 2.5], alvo=[1.5, "+5", 0], fov=84),
    "carroca": dict(olho=[15, "+1.7", 12], alvo=[6, "+4", 0], fov=78),
}
LADO = {(1, 0): "west", (-1, 0): "east", (0, 1): "north", (0, -1): "south"}                 # a escada do cobre sobe para o meio do sino
QUINA = {(1, 1): ("north", "outer_left"), (-1, 1): ("north", "outer_right"), (1, -1): ("south", "outer_right"), (-1, -1): ("south", "outer_left")}


PERFIL = ((4.3, 3.2), (3.2, 2.3), (3.2, 2.3), (3.2, 2.3), (3.2, 2.3), (3.2, 2.3), (2.3, 0), (1.1, 0))      # (fora, oco) de cada fiada, da boca para a alça: 9, 7, 5 e 3 blocos, e nenhuma é quadrada


def sino(o: Obra, cx, y0, cz):
    """Sino oco: o lábio aberto, o corpo reto, o ombro e a alça, com uma escada em cada mudança de largura. Por baixo se vê o badalo."""
    def escada(x, y, z, i, j):
        f, forma = (LADO[i, j], "straight") if (i, j) in LADO else QUINA[i, j]
        o.por(x, y, z, S("waxed_cut_copper_stairs", facing=f, half="bottom", shape=forma, waterlogged=False))
    sinal = lambda a: (a > 0) - (a < 0)
    for k, (fora, oco) in enumerate(PERFIL):
        antes = PERFIL[k - 1][0] if k else 0
        for dx in range(-4, 5):
            for dz in range(-4, 5):
                x, y, z, d = cx + dx, y0 + k, cz + dz, math.hypot(dx, dz)
                lado = (sinal(dx), sinal(dz)) if abs(dx) == abs(dz) else (sinal(dx), 0) if abs(dx) > abs(dz) else (0, sinal(dz))
                if d < oco:
                    o.ar(x, y, z)
                elif d <= fora:
                    o.por(x, y, z, S("waxed_cut_copper" if k == 0 else "waxed_chiseled_copper" if k == 2 else "waxed_copper_block"))
                elif fora < d <= antes:
                    escada(x, y, z, *lado)


def construir() -> Obra:
    o = Obra("sino_novo")
    L = no_lugar(o, piso=62)
    L.vestir(o, -14, 28, -16, 18)
    T = sorted(o.g(x, z) for x in range(-2, 11) for z in range(-3, 4))[45]                   # a altura do terreiro
    nt.abrir(o, [(x, z) for x in range(-7, 16) for z in range(-8, 9) if math.hypot((x - 4.0) / 1.6, z) <= 6.4 + 0.9 * (o.ruido("borda", x, z, 2.0) - 0.5)], lambda x, z: T, S("grass_block", snowy=False))
    nt.chao(o, [c for c in nt.faixa([(-7, 2), (-3, 1), (2, 0), (9, 0)], 6.2, o) if o.g(*c) <= T + 1], [("packed_mud", 4), ("coarse_dirt", 3)], "sulco", 2.4)
    terreiro = [(x, z) for x in range(-6, 17) for z in range(-8, 9) if math.hypot((x - 5.0) / 1.5, z) <= 6.9 + 0.8 * (o.ruido("aterro", x, z, 2.0) - 0.5)]
    talude = nt.aterro(o, terreiro, T, lambda x, y, z: S("packed_mud" if o.ruido("barro", x, z, 2.2) < 0.5 else "coarse_dirt" if x < 9 else "grass_block", **({} if x < 9 or o.ruido("barro", x, z, 2.2) < 0.5 else {"snowy": False})))
    B, A = T + 4, T + 14                                                                     # a boca do sino, acima da cabeça de quem passa, e a travessa
    sino(o, 1, B, 0)
    # a armação: dois cavaletes de tora e a travessa dobrada, com a corrente na alça
    for lado in (-1, 1):
        for dx in (-4, 4):
            ant = None
            for k in range(0, 41):
                u = k / 40
                q = (round(1 + dx * (1 - u)), round(T + 1 + (A - T - 2) * u), lado * round(6 - 0.9 * u))
                for p in nt._degraus(ant, q) if ant else [q]:                                # de face em face: a perna inclinada não se parte na quina
                    o.por(*p, S("dark_oak_wood", axis="y"))
                ant = q
        for dx in range(-1, 2):
            o.por(1 + dx, T + 6, lado * 6, S("stripped_spruce_log", axis="x"))
    for z in range(-6, 7):
        o.por(1, A, z, S("dark_oak_log", axis="z"))
        if abs(z) <= 1:
            o.por(1, A - 1, z, S("stripped_spruce_log", axis="z"))
    o.por(1, B + 8, 0, S("waxed_copper_grate", waterlogged=False))                           # a alça
    for y in range(B + 9, A - 1):
        o.por(1, y, 0, S("chain", axis="y", waterlogged=False))
    # o badalo, e a corda que o prende na travessa da perna
    for y in range(B, B + 6):
        o.por(1, y, 0, S("chain", axis="y", waterlogged=False))
    o.por(1, B - 1, 0, S("polished_blackstone_wall", up=True, north="none", south="none", east="none", west="none", waterlogged=False))                                   # a bola de ferro passa da boca: é por ela que se vê que aquilo toca
    for z in range(1, 6):
        o.por(1, B - 1, z, papel("corda_esticada", axis="z", part="single"), so_vazio=True)
    for x in range(-3, 6):                                                                   # a travessa de baixo, só deste lado
        o.por(x, B - 1, 6, S("stripped_spruce_log", axis="x"), so_vazio=True)
    for x, z in ((-3, -6), (5, 6)):                                                          # a pedra no pé das pernas
        for i, j in ((-1, 0), (1, 0)):
            if not o.cheio(x + i, T + 1, z + j):
                o.por(x + i, T + 1, z + j, S("mossy_cobblestone_slab" if i > 0 else "cobblestone", **({"type": "bottom", "waterlogged": False} if i > 0 else {})))
                break

    # a carroça: a dianteira no eixo, a traseira no chão, de onde o sino escorregou
    for x in range(6, 14):
        for z in range(-2, 3):
            y, meia = (T + 1, "bottom") if x <= 7 else (T + 1, "top") if x <= 9 else (T + 1, "double") if x == 10 else (T + 2, "bottom")
            if (x, z) in ((6, 1), (6, -2), (7, 2)):
                continue
            if x == 8 and not o.cheio(x - 1, y, z):
                meia = "double"
            o.por(x, y, z, S("stripped_dark_oak_log", axis="z") if x == 11 else S("dark_oak_planks") if x > 11 and abs(z) == 2 else S("dark_oak_slab" if z in (-2, 2) else "spruce_slab", type=meia, waterlogged=False))
    for z in (-1, 1):                                                                        # os calços de quem ainda tentou levantar
        o.por(12, T + 1, z, S("cobblestone" if z < 0 else "mossy_cobblestone"))
    for z in (-2, 2):                                                                        # a grade: de um lado inteira, do outro só o que sobrou
        xs = range(11, 14) if z < 0 else range(12, 14)
        for x in xs:
            o.por(x, T + 3, z, S("spruce_fence", east=x + 1 in xs, west=x - 1 in xs, north=False, south=False, waterlogged=False))
    def roda(x0, y0, z, meia=False):
        """Roda maciça de três blocos: o cubo no meio, os cantos arredondados."""
        for i in (-1, 0, 1):
            for j in ((0, 1) if meia else (-1, 0, 1)):
                if o.cheio(x0 + i, y0 + j, z) or o.g(x0 + i, z) >= y0 + j:
                    continue
                o.por(x0 + i, y0 + j, z, S("dark_oak_stairs", facing="east" if i < 0 else "west", half="bottom" if j > 0 else "top", shape="straight", waterlogged=False) if i and j
                      else S("stripped_oak_log", axis="z") if not i and not j else S("dark_oak_planks"))
    roda(11, T + 2, -3)
    roda(11, T + 2, 3)
    roda(7, min(o.g(x, 5) for x in (6, 7, 8)) + 1, 5, meia=True)                                                             # a de trás afundou de pé no barro, onde saiu do eixo
    for x in (14, 15, 16):                                                                   # os varais, no capim desde que levaram o cavalo
        for z in (-1, 1):
            if o.g(x, z) <= T:
                o.por(x, o.g(x, z) + 1, z, S("stripped_spruce_log", axis="x"))
    # o que ficou: a corda que segurava a carga, a cunha que não bastou, a lanterna na grade
    for x, z, s in ((10, 5, papel("rolo_corda", face="floor", facing="south", look="dois")), (9, -6, papel("roda", face="lying", facing="south", look=0)), 
                    (-3, -5, papel("galho", face="floor", facing="east", look=2))):
        y = o.g(x, z) + 1
        if not o.cheio(x, y, z):
            o.por(x, y, z, s)
    o.por(13, T + 4, -2, S("lantern", hanging=False, waterlogged=False))
    for x, z, n in ((-4, -4, "short_grass"), (0, -5, "fern"), (8, 3, "short_grass"), (14, 0, "short_grass"), (3, 5, "fern"), (9, 4, "azure_bluet"), (-3, 5, "azure_bluet"), (13, -5, "short_grass")):
        nt.planta(o, x, z, S(n))
    for x, z in sorted(talude - set(terreiro)):                                              # o talude fecha de mato
        if o.acaso("mato", x, z) < 0.55:
            nt.planta(o, x, z, S("fern" if o.acaso("qual", x, z) < 0.3 else "short_grass"))
    rejunte(o)
    o.nota("o sino novo (a céu aberto): o carroceiro foi buscar outro eixo e não voltou; a gente do Vau só chegou perto uma vez, para amarrar o badalo")
    return o
