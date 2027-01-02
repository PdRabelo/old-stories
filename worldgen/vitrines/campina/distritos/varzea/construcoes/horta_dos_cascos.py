"""A horta dos cascos: o barco virado que atravessa a estrada do Porto, e os outros que viraram canteiro.

Ficha: a cheia deixou três barcos longe do rio, e ninguém teve braço para levar de volta. O maior ficou emborcado por cima da estrada: o tabuado foi para as casas, e as
costelas ficaram de latada. Nos outros dois Maerwen pôs terra. Quem ela trata tem uma tarefa: vir até aqui regar. Há uma banqueta a cada dez passos, e quem faz o
caminho sem sentar pode ir embora. A bengala fica, fincada na cerca.

Coordenadas: x leste, z sul; a estrada vem do oeste (-16, -3) para o leste (20, 5), e a encosta sobe para o sul.
"""

from __future__ import annotations

import math

from mesa.obra import natureza as nt
from mesa.obra.encaixe import rejunte
from mesa.obra.kit import Obra, S, papel
from mesa.obra.lugar import no_lugar

VISTAS = {
    "porto": dict(olho=[-17, "+1.7", -3], alvo=[0, "+2.6", 0], fov=74),
    "dentro": dict(olho=[-5, "+1.7", -2], alvo=[10, "+2", 3], fov=78),
    "horta": dict(olho=[22, "+1.7", 4], alvo=[10, "+1.6", 7], fov=78),
}
DENTE = {"carrots": 7, "potatoes": 7, "wheat": 7, "beetroots": 3}


def meio(x):
    """O meio da estrada na coluna x."""
    return (x + 4) / 3 - 3


def casco(o: Obra, cx, cz, T, comprido, planta, fundo="spruce", furo=None):
    """Um barco cheio de terra: o costado em volta, em tábua da borda até o chão, mais largo em cima, afinando nas duas pontas, e a horta na altura da borda.
    Só a borda de tábua, com a terra à vista embaixo, lia como barranquinho (vistoria de 2027-01-02)."""
    dentro = {(x, z) for x in range(-comprido, comprido + 1) for z in range(-1, 2) if abs(z) <= 1.5 * (1 - (abs(x) / (comprido + 0.6)) ** 2.4)}
    volta = {(x + i, z + j) for x, z in dentro for i, j in ((1, 0), (-1, 0), (0, 1), (0, -1))} - dentro
    tabua = lambda x, y, z: S("dark_oak_planks" if (y + T) % 3 == 0 else "mangrove_planks" if o.acaso("remendo", x + z, y) < 0.10 else f"{fundo}_planks")
    for x, z in sorted(dentro | volta):
        for y in range(o.g(cx + x, cz + z) + 1, T + 1):
            o.por(cx + x, y, cz + z, S("coarse_dirt") if (x, z) in dentro else tabua(x, y, z))
        if (x, z) in volta and not o.cheio(cx + x, T, cz + z):
            o.por(cx + x, T, cz + z, tabua(x, T, z))                                         # a fiada que assenta no terreiro: a beira do terreiro não fica em terra
        o.chao[cx + x, cz + z] = T
    for x, z in sorted(volta):
        para = next(((i, j) for i, j in ((0, 1), (0, -1), (1, 0), (-1, 0)) if (x + i, z + j) in dentro), None)
        f = {(0, 1): "south", (0, -1): "north", (1, 0): "east", (-1, 0): "west"}[para]
        if (x, z) == furo:
            o.por(cx + x, T + 1, cz + z, S("rooted_dirt"))
            continue
        madeira = "dark_oak" if para[1] == 0 else "mangrove" if o.acaso("remendo", x, z) < 0.12 else fundo
        o.por(cx + x, T + 1, cz + z, S(f"{madeira}_stairs", facing=f, half="top", shape="straight", waterlogged=False))
    for x, z in sorted(dentro):
        if (x, z) == (0, 0):
            o.por(cx, T + 1, cz, S("water", level=0))
            continue
        o.por(cx + x, T + 1, cz + z, S("farmland", moisture=7))
        p = planta(x, z)
        if p:
            o.por(cx + x, T + 2, cz + z, S(p, age=DENTE[p]))
    for lado in (-1, 1):                                                                     # a roda de proa e o cadaste, que passam da borda
        x = lado * (max(a for a, _ in dentro) + 1)
        o.por(cx + x, T + 2, cz, S("dark_oak_fence", waterlogged=False) if lado < 0 else S("dark_oak_slab", type="bottom", waterlogged=False))
        if lado < 0:
            o.por(cx + x, T + 3, cz, S("lantern", hanging=False, waterlogged=False))


def construir() -> Obra:
    o = Obra("horta_dos_cascos")
    L = no_lugar(o, piso=62)
    L.vestir(o, -20, 24, -14, 20)

    # o barco emborcado: a quilha por cima da estrada, as costelas descendo dos dois lados
    Q = max(o.g(x, round(meio(x))) for x in range(-9, 8)) + 6                                # a altura da quilha: cinco blocos livres para quem passa
    osso = S("stripped_spruce_wood", axis="y")
    for x in range(-10, 8):
        c, y = round(meio(x)), Q
        o.por(x, y, c, S("dark_oak_log", axis="x"))
        if round(meio(x + 1)) != c and x < 7:
            o.por(x, y, round(meio(x + 1)), S("dark_oak_log", axis="x"))
    costelas = ((-9, 3.2, 1.0), (-6, 4.0, 1.0), (-3, 4.4, 1.0), (0, 4.5, 1.0), (3, 4.2, 0.42), (6, 3.4, 1.0))
    for x, larga, ate in costelas:
        c = meio(x)
        for lado in (-1, 1):
            cel, a = [], 0.0
            while a <= math.pi / 2:
                z, y = c + lado * larga * math.sin(a) ** 0.8, Q - (Q - 9) * (1 - math.cos(a)) ** 0.85
                cel.append((x, round(y), round(z)))
                a += 0.02
            ultimo = None
            for k, (a_, y, z) in enumerate(cel):
                if k > len(cel) * (ate if lado > 0 else 1.0) or y <= o.g(x, z):              # a que quebrou no meio ficou pendurada
                    break
                if ultimo and y != ultimo[0] and z != ultimo[1]:
                    o.por(x, ultimo[0], z, osso)
                o.por(x, y, z, osso)
                ultimo = (y, z)
            if ultimo and (lado < 0 or ate == 1.0):
                for y in range(o.g(x, ultimo[1]) + 1, ultimo[0]):
                    o.por(x, y, ultimo[1], osso)
    # a curva da costela: em cada canto do degrau, uma cunha por fora e outra por dentro. Só de cubo, o casco lia como portal em escada
    for x, _, _ in costelas:
        arco = {(y, z) for (a, y, z), s in o.b.items() if a == x and s == osso}
        for y, z in sorted(arco):
            for lado, para, fora in ((-1, "south", "north"), (1, "north", "south")):       # lado: para onde o casco cai; `para` é o rumo do meio
                if (y, z + lado) not in arco and (y - 1, z + lado) in arco and not o.cheio(x, y, z + lado):
                    o.por(x, y, z + lado, S("spruce_stairs", facing=para, half="bottom", shape="straight", waterlogged=False))
                if (y - 1, z) not in arco and (y - 1, z + lado) in arco and not o.cheio(x, y - 1, z) and y - 1 > o.g(x, z) + 2:
                    o.por(x, y - 1, z, S("spruce_stairs", facing=fora, half="top", shape="straight", waterlogged=False))
    # o tabuado que sobrou, do lado do rio, e a folhagem que tomou o resto
    folha = lambda: S("oak_leaves", persistent=True, distance=7, waterlogged=False)
    for x in range(-9, 7):
        c = meio(x)
        for z in range(-9, 11):
            for y in range(Q - 5, Q + 2):
                if o.cheio(x, y, z):
                    continue
                osso_perto = any(o.cheio(x + i, y + j, z + k) and o.get(x + i, y + j, z + k).name.endswith(("spruce_wood", "dark_oak_log")) for i, j, k in ((1, 0, 0), (-1, 0, 0), (0, -1, 0), (0, 1, 0), (0, 0, 1), (0, 0, -1)))
                fora = abs(z - c) > 2.6 or y >= Q
                if osso_perto and fora and y >= Q - 3 and o.ruido("folha", x * 0.8 + y, z, 2.3) > 0.53:
                    o.por(x, y, z, folha())
    for x0, x1, y, lado in ((-9, -4, Q - 3, -1), (-6, 0, Q - 4, -1), (0, 6, Q - 3, -1)):
        for x in range(x0, x1 + 1):
            larga = next((l for a, l, _ in costelas if abs(a - x) <= 1), 4)
            z = round(meio(x) + lado * larga)
            if not o.cheio(x, y, z) and y > o.g(x, z):
                o.por(x, y, z, S("spruce_planks") if o.acaso("tabua", x, y) < 0.6 else S("oldstories:archipelago_plank"))
    for x in range(-9, 7):                                                                   # o cacho de baga que ilumina o túnel de noite, sempre acima da cabeça
        c = round(meio(x))
        if o.acaso("baga", x) < 0.42 and o.cheio(x, Q, c) and not o.cheio(x, Q - 1, c):
            o.por(x, Q - 1, c, S("cave_vines", age=25, berries=True))

    # a horta: dois cascos na encosta do sul, um patamar para cada
    TA = sorted(o.g(x, z) for x in range(-10, 1) for z in range(6, 11))[27]
    nt.abrir(o, [(x, z) for x in range(-11, 2) for z in range(5, 12)], lambda x, z: TA, S("grass_block", snowy=False))
    casco(o, -5, 8, TA, 4, lambda x, z: "carrots" if x < 0 else "wheat" if z < 1 else None)
    TB = sorted(o.g(x, z) for x in range(10, 19) for z in range(6, 11))[22]
    nt.abrir(o, [(x, z) for x in range(8, 21) for z in range(5, 12) if (x, z) != (8, 11)], lambda x, z: TB, S("grass_block", snowy=False))
    casco(o, 14, 8, TB, 4, lambda x, z: "beetroots" if x < -1 else "potatoes" if x > 0 else None, fundo="oak", furo=(2, -2))
    nt.chao(o, [c for c in nt.faixa([(1, 1), (2, 5), (3, 8), (8, 8)], 2.2, o)], [("packed_mud", 3), ("coarse_dirt", 2)], "regador", 2.2)
    # as bengalas: uma por pessoa que foi embora andando, na beira e nunca no meio da estrada
    barro = lambda x, z: (s := o.terreno.get((x, o.g(x, z), z))) is not None and s.name.split(":")[-1] in ("packed_mud", "rooted_dirt", "mud_bricks", "coarse_dirt")
    na_estrada = lambda x, z: sum(barro(x + i, z + j) for i in (-1, 0, 1) for j in (-1, 0, 1)) >= 4
    for k, x in enumerate(range(8, 21)):
        z = 5 + (x % 3 == 0)
        if o.acaso("bengala", x) < 0.8 and not o.cheio(x, o.g(x, z) + 1, z) and not na_estrada(x, z):
            o.por(x, o.g(x, z) + 1, z, papel("vara", part="single", waterlogged=False))
    # onde se senta, e o que se usa
    for x, z, s in ((-12, 0, papel("banqueta", facing="north")), (4, 4, papel("banqueta", facing="north")), (17, 1, papel("banqueta", facing="south")), (1, 6, papel("barril", face="floor", facing="north")), (0, 5, papel("cesto", face="floor", look="ervas")),
                    (18, 1, S("decorated_pot", facing="south", cracked=False, waterlogged=False)), (3, 9, papel("cesto", face="floor", look="fundo"))):
        y = o.g(x, z) + 1
        if not o.cheio(x, y, z):
            o.por(x, y, z, s)
    for x, z, n in ((-8, -5, "pumpkin"), (-2, -5, "pumpkin"), (4, -4, "melon"), (-11, -6, "pumpkin")):   # o que desceu da latada e cresceu no pé
        nt.planta(o, x, z, S(n))
    for x, z, n in ((-10, -7, "fern"), (-5, -6, "short_grass"), (1, -5, "azure_bluet"), (7, -3, "fern"), (-11, 4, "short_grass"), (2, 13, "azure_bluet"), (-12, 8, "fern")):
        nt.planta(o, x, z, S(n))
    rejunte(o)
    o.nota("a horta dos cascos (a céu aberto): de manhã rega quem a curandeira mandou; Ivarn já chega até a segunda banqueta")
    return o
