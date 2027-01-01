"""Telhado de palha do Vau (ficha item_kingdom_thatch.md, conceito A: colmo penteado em fiadas com franja).

Cada fiada (8 px): a sombra da franja de cima, o fio vertical curtido, a ponta que acinzenta com a umidade e a
franja em tufos de comprimentos diferentes. Cada fio acinzenta numa altura própria, para a fiada não virar faixa.

4 variantes: 0 e 1 penteados diferentes, 2 com um punhado de centeio mais escuro, 3 com uma palha solta atravessada.
"""
import numpy as np

from forge.block.blocks import _telhados as T

META = dict(name="Telhado de Palha", name_en="Thatch Roof", kind="cube_all", sound="grass",
            desc="Palha dos campos de baixo, penteada em fiadas e curtida por muitos invernos de neblina.",
            variants=4, variant_weights=[8, 7, 3, 2], roof=True, family=["slab", "stairs"])

PALHA = [(73, 58, 45), (99, 82, 61), (124, 105, 78), (146, 126, 94), (164, 143, 108), (180, 161, 125),
         (196, 179, 144)]
PONTA = [(70, 60, 50), (96, 85, 71), (119, 107, 89), (139, 127, 106), (155, 142, 119), (171, 159, 135),
         (188, 177, 154)]

# Um fio = (tom, última linha 4 a 7, linha em que começa a acinzentar). As colunas 14, 15, 0 e 1 são as mesmas em
# todas as variantes; só as colunas 2 a 13 mudam. A fiada de cima e a de baixo têm penteados próprios.
BORDA = {0: {14: (0.2, 7, 6), 15: (-0.5, 7, 5), 0: (0.4, 6, 5), 1: (0.3, 5, 4)},
         1: {14: (-0.4, 5, 5), 15: (0.4, 6, 6), 0: (0.4, 7, 6), 1: (-0.4, 7, 5)}}


def _fios(texto):
    """'tom fim cinza' por coluna, separados por vírgula: o tom é um dígito 1..5 (3 = neutro)."""
    return [((int(p[0]) - 3) * 0.33, int(p[1]), min(int(p[2]) + 1, int(p[1]))) for p in texto.split()]


MEIO = {
    0: (_fios("264 464 176 166 454 445 265 365 174 174 553 453"),
        _fios("475 474 254 144 365 365 576 165 453 253 464 364")),
    1: (_fios("466 466 374 154 264 174 553 453 376 276 465 244"),
        _fios("265 165 475 475 344 444 176 276 364 553 163 463")),
    2: (_fios("375 475 264 265 164 165 175 154 465 376 243 443"),
        _fios("455 455 364 164 176 576 243 343 265 465 374 174")),
    3: (_fios("276 176 464 465 354 553 174 274 465 365 154 454"),
        _fios("365 265 576 176 453 453 364 164 475 274 165 465")),
}
# fio solto: um trecho que troca de tom no meio do fio (x, linha inicial, linha final, passos)
SOLTOS = {0: [(5, 2, 3, 0.7), (10, 10, 11, -0.8)], 1: [(9, 2, 3, -0.8), (4, 10, 12, 0.7)],
          2: [(11, 1, 3, 0.7), (3, 9, 11, 0.6)], 3: [(3, 10, 11, -0.7)]}
# fiapos em diagonal (x, y, sentido): dois px claros
FIAPOS = {0: [(7, 3, 1), (12, 12, -1)], 1: [(3, 11, 1), (11, 3, -1)], 2: [(4, 3, -1), (9, 10, 1)],
          3: [(11, 12, 1), (9, 3, 1)]}
PALHA_TORTA = [(5, 1), (5, 2), (6, 3), (7, 4), (7, 5), (8, 6)]      # variante 3: atravessada sobre a fiada de cima


def build(variant=0):
    v = np.zeros((16, 16))
    r = np.zeros((16, 16), int)
    fiadas = []
    for b in range(2):
        cols = dict(BORDA[b])
        cols.update({2 + i: c for i, c in enumerate(MEIO[variant][b])})
        fiadas.append(cols)
    for b in range(2):
        y0 = b * T.BANDA
        for x in range(16):
            tom, fim, cinza = fiadas[b][x]
            acima = fiadas[1 - b][x][1]
            for ly in range(8):
                rampa = 1 if ly >= cinza else 0
                lv = 4.0 + tom
                if ly == 0:                                   # sombra sob a franja de cima: funda sob o tufo comprido
                    lv, rampa = {7: 1.0, 6: 1.6, 5: 2.5, 4: 3.0}[acima] + tom * 0.3, 0
                elif ly == 1:
                    lv = 3.3 + tom * 0.8 - (0.7 if acima == 7 else 0.0)
                if ly > fim:                                  # vão da franja: o que está por baixo, na sombra
                    lv, rampa = 1.7 + tom * 0.4, 0
                elif ly == fim:
                    lv, rampa = 4.9 + tom * 0.5, 1            # o corte da palha pega luz
                v[y0 + ly, x], r[y0 + ly, x] = lv, rampa
    for x, a, z, d in SOLTOS[variant]:
        v[a:z + 1, x] += d
    for x, y, s in FIAPOS[variant]:
        for i in range(2):
            v[y - i, (x + s * i) % 16] += 0.9
    if variant == 3:
        for x, y in PALHA_TORTA:
            v[y, x], r[y, x] = 5.4, 0
            v[y, x + 1] -= 1.0
    return {"all": T.tile("kingdom_thatch", [PALHA, PONTA], v, r, max_colors=8)}
