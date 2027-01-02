"""O pombal: a torre branca de onde saem os recados.

Ficha: o rio demora três dias até a capital; o pombo, meio dia. A Guilda pagou a torre, e quem cuida é Nym, que aprendeu a ler nos bilhetes. Ela guarda num pote
os que voltaram sem ninguém abrir. São os de um nome só.

Coordenadas: x leste, z sul; o meio da torre é (0, 0) e a porta olha para a estrada da capital, ao norte. y=0 é 62.
"""

from __future__ import annotations

import math

from mesa.obra import natureza as nt
from mesa.obra.encaixe import escada_de_terreno, rejunte
from mesa.obra.forma import Fatias
from mesa.obra.kit import Obra, S, papel
from mesa.obra.lugar import no_lugar

VISTAS = {
    "estrada": dict(olho=[-9, "+1.7", -12], alvo=[0, 11, 0], fov=78),
    "lado": dict(olho=[11, "+2", -6], alvo=[0, 11, 0], fov=78),
    "dentro": dict(olho=[0.5, 9.2, 1.6], alvo=[0.2, 10.4, -2], fov=86),
}


def construir() -> Obra:
    o = Obra("pombal")
    L = no_lugar(o, piso=62)
    L.vestir(o, -18, 18, -18, 16)
    R = 3.3
    disco = lambda r: [(x, z) for x in range(-6, 7) for z in range(-6, 7) if math.hypot(x, z) <= r]
    fora = set(disco(R))
    dentro = {c for c in fora if all((c[0] + i, c[1] + j) in fora for i, j in nt.LADOS) and math.hypot(*c) <= R - 1.1}
    parede = fora - dentro
    B = o.g(0, -3)                                                                           # o piso sai rente ao chão da porta; atrás a torre entra no morro
    pedra = lambda x, y, z: S("mossy_cobblestone" if o.ruido("pe", x + y, z, 2.0) > 0.58 else "cobblestone")
    cal = lambda x, y, z: S("mossy_stone_bricks") if o.ruido("queda", x * 2, y + z * 2, 2.2) > 0.84 else papel("reboco")
    TETO = B + 9
    for x, z in sorted(fora):
        for y in range(min(o.g(x, z), B), B + 1):
            o.por(x, y, z, pedra(x, y, z))
    for x, z in sorted(dentro):
        o.por(x, B, z, S("spruce_planks"))
        for y in range(B + 1, TETO + 1):
            o.ar(x, y, z)
    for x, z in sorted(parede):
        for y in range(B + 1, TETO + 1):
            o.por(x, y, z, pedra(x, y, z) if y <= B + 2 + (o.acaso("rodape", x, z) < 0.35) else cal(x, y, z))
    o.comodo("pombal", -1, B + 1, -1, 1, B + 4, 1)                                           # redondo por dentro: a caixa é o quadrado que cabe no disco
    for y, h in ((B + 1, "lower"), (B + 2, "upper")):
        o.por(0, y, -3, S("spruce_door", facing="south", half=h, hinge="left", open=False, powered=False))
        o.por(0, y, -4, S("air"))
    o.por(0, B + 3, -3, S("stripped_spruce_log", axis="x"))

    # a linha dos ninhos: uma aba de pedra em volta, e os buracos em duas fiadas desencontradas
    aba = set(disco(R + 1.0)) - fora
    for x, z in sorted(aba):
        if y_ := o.g(x, z) < B + 5:
            o.por(x, B + 5, z, S("spruce_slab", type="top", waterlogged=False))
    buracos = []
    for n, (x, z) in enumerate(sorted(parede, key=lambda c: math.atan2(c[1], c[0]))):
        reto = sum((x + i, z + j) not in fora for i, j in nt.LADOS) == 1
        for y in (B + 6, B + 7, B + 8):
            if reto and (n + y) % 2 == 0:
                o.ar(x, y, z)
                buracos.append((x, y, z))
    # por dentro: o mezanino dos ninhos, com a escada de mão
    for x, z in sorted(dentro):
        if (x, z) != (1, 1):
            o.por(x, B + 5, z, S("spruce_planks"))
    encosto = next(z for z in (2, 3) if (1, z) in parede)
    for y in range(B + 1, B + 6):
        o.por(1, y, encosto - 1, S("ladder", facing="north", waterlogged=False), comodo="pombal")
    for x, y, z in buracos:                                                                  # palha no peitoril
        if y == B + 6:
            o.por(x, y - 1, z, S("hay_block", axis="y"))
    o.comodo("ninhos", -1, B + 6, -1, 1, B + 8, 1)
    with o.em("ninhos"):
        for x, z in ((-1, 1), (-1, -1)):
            if (x, z) in dentro:
                o.por(x, B + 6, z, S("hay_block", axis="y"))
        o.por(0, B + 6, 1, papel("cesto", face="floor", look="fundo"))
        o.vida("os ninhos", 0, B + 6, 0, "criar", "Nym", "palha nova em todos os buracos menos num, que está entupido de bilhete", prova=(-1, B + 6, 1))
    with o.em("pombal"):
        o.por(-1, B + 1, 1, papel("mesa", facing="north", part="single"))
        o.por(-1, B + 2, 1, S("decorated_pot", facing="north", cracked=False, waterlogged=False))
        o.por(-2, B + 1, 0, S("lectern", facing="east", has_book=True, powered=False))
        o.por(0, B + 1, 1, papel("banqueta", facing="west"))
        o.por(2, B + 1, -1, papel("barril", face="floor", facing="west"))
        o.por(1, B + 1, -1, papel("cesto", face="floor", look="fundo")) if (1, -1) in dentro else None
        o.por(0, B + 4, 0, S("lantern", hanging=True, waterlogged=False))
        o.vida("o pé da torre", 0, B + 1, 0, "passar", "Nym", "o pote com os bilhetes que voltaram fechados, todos com o mesmo nome", prova=(-1, B + 2, 1))

    # o chapéu de palha, um pouco torto
    cone = lambda y: max(0.35, 4.75 * (1 - (y - TETO - 0.5) / 7.2) ** 0.85)
    Fatias(lambda y: (0.35 * max(0, (y - TETO - 2)) / 4, -0.2 * max(0, (y - TETO - 2)) / 4), cone, TETO + 0.5, TETO + 7.4).erguer(
        o, lambda x, y, z: "oldstories:moss_roof" if o.ruido("palha", x * 2, z + y, 2.4) > 0.74 else "oldstories:kingdom_thatch", oco=1.2)
    for x, z in sorted(set(disco(R + 1.2)) - fora):
        o.por(x, TETO + 1, z, S("oldstories:kingdom_thatch_slab", type="bottom", waterlogged=False), so_vazio=True)
    topo = max(y for x, y, z in o.b if abs(x) <= 1 and abs(z) <= 1 and o.cheio(x, y, z))
    tx, tz = next((x, z) for x, y, z in sorted(o.b) if y == topo and abs(x) <= 1 and abs(z) <= 1 and o.cheio(x, y, z))
    o.por(tx, topo, tz, S("oldstories:kingdom_thatch"))
    o.por(tx, topo + 1, tz, S("lightning_rod", facing="up", powered=False, waterlogged=False))

    for x in (-1, 0, 1):                                                                     # a torre fica no alto do barranco: um patamar na porta, e a escada desce dele
        for y in range(o.g(x, -4) + 1, B + 1):
            o.por(x, y, -4, pedra(x, y, -4))
        o.por(x, B, -4, pedra(x, B, -4))
        o.chao[x, -4] = B
        for y in (1, 2, 3):
            if not o.cheio(x, B + y, -4):
                o.ar(x, B + y, -4)
    for x in (-1, 0):
        escada_de_terreno(o, x, -4, "north", B, material="cobblestone")
    # o caminho até a estrada, e o milho no chão
    nt.chao(o, nt.faixa([(0, -4), (-1, -6), (-4, -8)], 2.2, o), [("dirt_path", 3), ("coarse_dirt", 2), ("gravel", 1)], "porta")
    for x, z, s in ((2, -4, papel("barril", face="floor", facing="north")), (-2, -4, papel("cesto", face="floor", look="fundo")), (4, -2, S("hay_block", axis="x"))):
        o.por(x, o.g(x, z) + 1, z, s, so_vazio=True)
    o.posto("nym_pombal", -2, o.g(-2, -6) + 1, -6, "north")
    rejunte(o)
    return o
