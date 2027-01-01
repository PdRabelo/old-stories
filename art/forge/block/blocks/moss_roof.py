"""Telhado de musgo do Vau: um colchão baixo de musgo sobre tábua.

Cada fiada (8 px) é uma fileira de almofadas de larguras e alturas diferentes, como escamas moles: luz no alto de
cada uma, barriga em verde-escuro, só três tons vizinhos. O musgo cobre a tábua; ela aparece em poucas frestas
curtas, em arco, debaixo da borda que pende.

4 variantes: 0, 1 e 2 mudam as almofadas do meio, 3 (rara) dá flor.
"""
import numpy as np

from forge.block.blocks import _telhados as T

META = dict(name="Telhado de Musgo", name_en="Moss Roof", kind="cube_all", sound="grass",
            desc="Musgo deixado crescer sobre a tábua: a casa respira, e a chuva demora a descer.",
            variants=4, variant_weights=[9, 8, 6, 1], roof=True, family=["slab", "stairs"])

MUSGO = [(36, 63, 55), (49, 80, 62), (63, 98, 65), (77, 113, 68), (91, 127, 71), (107, 141, 77), (126, 156, 90)]
TABUA = [(46, 42, 34), (64, 54, 40)]
FLOR = [(160, 182, 142), (202, 214, 176)]

# posições na rampa: o beiral e três tons vizinhos para as almofadas
BEIRAL, BARRIGA, CORPO, LUZ = 1.0, 2.0, 3.0, 4.0

# Uma almofada: (largura, linha do alto 0 a 2, linha mais baixa 6 ou 7). As fiadas são fileiras de almofadas lado a
# lado, 16 px no total. A primeira de cada fiada começa na coluna X0, atravessa a emenda e é igual nas variantes.
X0 = {0: 13, 1: 1}
FIXA = {0: (5, 1, 6), 1: (6, 0, 7)}             # fiada de cima: colunas 13..1; fiada de baixo: 1..6 (a 0 fecha a volta)
MEIO = {
    # variante: (fiada 0: 11 px a partir da coluna 2, fiada 1: 10 px a partir da coluna 7)
    0: ([(6, 0, 7), (5, 2, 6)], [(4, 2, 6), (6, 0, 7)]),
    1: ([(4, 2, 6), (7, 0, 7)], [(6, 1, 7), (4, 0, 6)]),
    2: ([(7, 1, 7), (4, 0, 6)], [(5, 0, 6), (5, 2, 7)]),
    3: ([(5, 0, 6), (6, 1, 7)], [(5, 1, 7), (5, 0, 6)]),
}
# Frestas: (x, largura de cada linha de baixo para cima: (deslocamento, px)). Duas ou três por bloco.
FRESTAS = {                                  # o degrau de cima fica de um lado só: fresta em ponta lê como furo
    0: [(0, 1, 4, ((0, 4), (0, 2))), (1, 11, 3, ((0, 3),))],
    1: [(0, 8, 3, ((0, 3), (1, 2))), (1, 3, 4, ((0, 4),))],
    2: [(0, 12, 3, ((0, 3),)), (1, 1, 2, ((0, 2),)), (1, 9, 4, ((0, 4), (2, 2)))],
    3: [(0, 5, 3, ((0, 3),)), (1, 10, 4, ((0, 4), (0, 2)))],
}
FLORES = [(4, 2, 0), (7, 1, 1), (11, 3, 0), (10, 10, 0)]          # (x, y, cor), só na variante 3


def _almofada(v, y0, x0, w, alto, baixo):
    for i in range(w):
        x = (x0 + i) % 16
        ponta = i in (0, w - 1)                              # cantos redondos em cima e embaixo
        topo, fim = alto + ponta, baixo - ponta
        for ly in range(8):
            if ly > fim:
                lv = BEIRAL
            elif ly == fim:
                lv = BARRIGA
            elif ly < topo:
                lv = BARRIGA                                 # atrás, por baixo da fiada de cima
            elif ly <= topo + 1 and not ponta and i < w - 2:
                lv = LUZ                                     # a luz no alto, do lado de cá
            elif ly == topo and not ponta:
                lv = LUZ
            elif ly == topo + 2 and i == 2 and w >= 5:
                lv = LUZ                                     # a luz escorre um texel, sem recorte reto
            elif i == w - 1 and ly >= topo + 2:
                lv = BARRIGA                                 # o vinco entre uma almofada e a outra
            else:
                lv = CORPO
            v[y0 + ly, x] = lv


def build(variant=0):
    v = np.zeros((16, 16))
    r = np.zeros((16, 16), int)
    for b in range(2):
        y0, x = b * T.BANDA, X0[b]
        for w, alto, baixo in [FIXA[b]] + MEIO[variant][b]:
            _almofada(v, y0, x, w, alto, baixo)
            x += w
    for b, x, w, linhas in FRESTAS[variant]:                 # a tábua: fresta em arco, o musgo pende em volta
        y = b * T.BANDA + 7
        for k, (desl, larg) in enumerate(linhas):
            for i in range(larg):
                xx = (x + desl + i) % 16
                v[y - k, xx], r[y - k, xx] = (1.0 if k == 0 else 0.0), 1
        for i in range(w):                                   # a borda que pende sobre a fresta
            xx = (x + i) % 16
            alto = 8
            while alto > 0 and r[y - 8 + alto, xx] == 1:
                alto -= 1
            v[y - 8 + alto, xx] = min(v[y - 8 + alto, xx], BARRIGA)
    t = T.tile("moss_roof", [MUSGO, TABUA, FLOR], v, r, max_colors=8)
    if variant == 3:
        for x, y, c in FLORES:
            m = np.zeros((16, 16), bool)
            m[y, x] = True
            t.mark(t.c.where(m), FLOR[c])
    return {"all": t}
