"""O sino: o sino da capela que a cheia levou, deitado no leito com a boca para quem vem do cais, e a torre dele em pedaços.

Ficha: dizem na vila que, quando o rio sobe, ele toca. Silhueta: um cone largo de cobre verde, meio enterrado, no meio de três
pedaços de coluna; é redondo onde tudo em volta é reto ou é planta. Dentro da boca há luz.
O sino é um volume de revolução (o raio cresce para a boca, r = 1,1 + 2,3 u^2,2), deitado: o eixo é x. A obra lê o leito por `o.g`.
"""

from __future__ import annotations

import math

from mesa.obra.encaixe import agua_de_teste, terreno_de_teste
from mesa.obra.kit import Obra, S

VISTAS = {
    "mergulho": dict(olho=[-9, -4.6, -5], alvo=[1, -8.6, 0], fov=70),
    "boca": dict(olho=[-7.5, -7.4, 0.5], alvo=[3, -8.2, 0.4], fov=74),
    "de_cima": dict(olho=[-2, 8, -7], alvo=[0.5, -8, 0], fov=56),
}


def construir() -> Obra:
    o = Obra("o_que_ficou_no_fundo_b")
    terreno_de_teste(o, lambda x, z: -11 + round(2.2 * o.ruido("leito", x, z, 7.0)), -14, 14, -14, 14)
    agua_de_teste(o, -1)
    leito = sorted(o.g(x, z) for x in range(-3, 5) for z in range(-3, 4))[28]
    eixo_y, L = leito + 2.2, 7                                # deitado: um terço dele já entrou na lama

    def raio(x):
        u = 1 - (x + 3) / (L - 1)                             # u = 1 na boca (oeste), 0 na coroa
        return 1.1 + 2.3 * u ** 2.2 if 0 <= u <= 1 else -1
    for x in range(-3, L - 3):
        for y in range(leito - 2, leito + 7):
            for z in range(-5, 6):
                d = math.hypot(y - eixo_y, z)
                if raio(x) - 1.0 < d <= raio(x) + 0.15 or x == L - 4 and d <= raio(x) + 0.15:
                    r = o.ruido("azinhavre", x + y, z, 2.2)
                    borda = x == -3 or x == 0                 # o lábio e o friso são de outro cobre
                    o.por(x, y, z, S("weathered_chiseled_copper" if borda and r > 0.4 else "oxidized_cut_copper" if borda
                                     else "oxidized_copper" if r > 0.34 else "weathered_copper"))
    for z in (-1, 0, 1):                                      # a coroa, por onde ele pendia
        o.por(L - 3, leito + 2, z, S("oxidized_copper_grate", waterlogged=True) if z else S("oxidized_copper"))
    o.por(0, leito + 2, 0, S("oxidized_copper"))              # o badalo caiu junto
    o.por(-1, leito + 1, 0, S("oxidized_cut_copper_slab", type="top", waterlogged=True))
    for x, z, n in ((-1, 1, 4), (1, 0, 3), (-2, -1, 2)):
        y = leito + 1
        while (x, y, z) in o.b:
            y += 1
        o.por(x, y, z, S("sea_pickle", pickles=n, waterlogged=True)) if (x, y - 1, z) in o.b or o.g(x, z) == y - 1 else None

    # os pedaços da torre: três tambores de coluna e um arco que não se partiu
    def pilha(x, z, blocos):
        for k, s in enumerate(blocos):
            o.por(x, o.g(x, z) + 1 + k, z, s)
    tijolo, musgo = S("stone_bricks"), S("mossy_stone_bricks")
    pilha(5, -4, [musgo, tijolo, S("chiseled_stone_bricks"), S("stone_brick_slab", type="bottom", waterlogged=True)])
    pilha(6, -4, [musgo, S("mossy_stone_brick_stairs", facing="west", half="bottom", shape="straight", waterlogged=True)])
    pilha(5, -5, [musgo, S("mossy_stone_brick_slab", type="bottom", waterlogged=True)])
    pilha(-5, 4, [musgo, S("cracked_stone_bricks")])
    pilha(-4, 5, [S("mossy_stone_brick_stairs", facing="north", half="bottom", shape="straight", waterlogged=True)])
    pilha(3, 5, [musgo, musgo, tijolo, S("sea_pickle", pickles=3, waterlogged=True)])
    pilha(4, 5, [musgo])
    pilha(-6, -3, [S("mossy_cobblestone")])
    pilha(-5, -4, [S("sea_pickle", pickles=2, waterlogged=True)])
    return o
