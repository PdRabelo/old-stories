"""Tabuinha molhada do Vau: lascas de madeira rachadas a machado, pregadas em fiadas.

Cada fiada (8 px) tem três tabuinhas de larguras desiguais, com as pontas desencontradas e um vão estreito entre
elas. A água fica na quina de baixo de metade delas: um ponto de brilho frio e apagado.

4 variantes: 0 assentada, 1 com uma tabuinha trocada (mais nova), 2 com uma torta, 3 (rara) com um fio de musgo.
"""
import numpy as np

from forge.block.blocks import _telhados as T

META = dict(name="Tabuinha Molhada", name_en="Wet Shingle", kind="cube_all", sound="wood",
            desc="Madeira rachada a machado, escura de chuva; quando uma apodrece, troca-se só ela.",
            variants=4, variant_weights=[9, 7, 4, 2], roof=True, family=["slab", "stairs"])

LENHA = [(44, 30, 31), (62, 40, 37), (80, 51, 43), (93, 60, 48), (105, 69, 54), (120, 82, 64), (140, 101, 80)]
BRILHO = [(81, 83, 96), (99, 102, 114)]
MUSGO = [(50, 72, 50), (66, 92, 58), (82, 108, 66)]

# Tabuinha: (largura sem o vão, última linha 5 a 7, tom). Depois de cada uma vem 1 px de vão. Uma por fiada é igual
# em todas as variantes: na de cima atravessa a emenda (colunas 14..1); na de baixo fica nas colunas 11..14, e a
# coluna 15 é vão em todas.
FIXA = {0: (14, 4, 6, -0.1), 1: (11, 4, 7, 0.1)}      # (x0, largura, fim, tom)
MEIO = {
    # duas tabuinhas por fiada (larguras somam 10 na fiada de cima e 10 na de baixo)
    0: ([(5, 7, 0.3), (4, 5, -0.3)], [(6, 6, -0.25), (3, 5, 0.3)]),
    1: ([(3, 6, -0.3), (6, 7, 0.2)], [(4, 5, 0.3), (5, 7, -0.2)]),
    2: ([(4, 5, 0.2), (5, 7, -0.25)], [(5, 6, 0.0), (4, 7, -0.4)]),
    3: ([(6, 6, -0.15), (3, 7, 0.35)], [(3, 7, 0.25), (6, 6, -0.25)]),
}


def _pecas(b, variant):
    """(x inicial, largura, fim, tom) de cada tabuinha da fiada."""
    yield FIXA[b]
    x = (FIXA[b][0] + FIXA[b][1] + 1) % 16
    for w, fim, tom in MEIO[variant][b]:
        yield x, w, fim, tom
        x = (x + w + 1) % 16


def _tabuinha(v, r, y0, x0, w, fim, tom, k, agua):
    for i in range(w):
        x = (x0 + i) % 16
        for ly in range(fim + 1):
            lv = {0: 2.0, 1: 2.9}.get(ly, 3.5)               # a sombra da fiada de cima
            if i == 0 and ly >= 2:
                lv += 0.6                                    # a quina rachada pega luz
            if i == w - 1 and ly >= 1:
                lv -= 0.6
            if ly == fim:
                lv = 4.6 if i < w - 1 else 3.2               # o topo da ponta
            v[y0 + ly, x], r[y0 + ly, x] = lv + tom, 0
    # veio: um risco corrido ao longo da lasca (é o que diz que é madeira)
    gx = (x0 + 1 + k % max(w - 2, 1)) % 16
    v[y0 + 2:y0 + fim, gx] -= 0.65
    if w >= 5:
        gx2 = (x0 + 1 + (k + 2) % (w - 2)) % 16
        v[y0 + 2 + k % 2:y0 + fim - 1, gx2] += 0.45
    if agua:                                                 # a água na quina de baixo
        bx = (x0 + (w - 2 if k // 2 % 2 else 0)) % 16
        v[y0 + fim, bx], r[y0 + fim, bx] = float(k // 2 % 2), 1


def build(variant=0):
    v = np.zeros((16, 16))
    r = np.zeros((16, 16), int)
    for b in range(2):
        y0 = b * T.BANDA
        v[y0:y0 + 8, :] = 1.8                                    # o vão entre tabuinhas
        v[y0, :] = 1.5
        v[y0 + 6:y0 + 8, :] = 0.6                                # onde a ponta não chega: sombra
        for k, (x0, w, fim, tom) in enumerate(_pecas(b, variant)):
            _tabuinha(v, r, y0, x0, w, fim, tom, k + 3 * b, (k + 3 * b + variant) % 2 == 0)

    if variant == 1:                                             # a trocada: mais nova e mais clara
        x0, w, fim, _ = list(_pecas(0, variant))[2]
        v[1:fim + 1, [(x0 + i) % 16 for i in range(w)]] += 0.8
    if variant == 2:                                             # a torta: a metade de baixo escorregou 1 px
        x0, w, fim, _ = list(_pecas(1, variant))[1]
        cols = [(x0 + i) % 16 for i in range(w)]
        desl = [(x0 + 1 + i) % 16 for i in range(w)]
        linhas = slice(T.BANDA + 4, T.BANDA + 8)
        bv, br = v[linhas][:, cols].copy(), r[linhas][:, cols].copy()
        v[T.BANDA + 4:T.BANDA + fim + 1, cols[0]] = 1.5
        r[T.BANDA + 4:T.BANDA + 8, cols[0]] = 0
        for j, x in enumerate(desl):
            v[linhas, x], r[linhas, x] = bv[:, j], br[:, j]
    if variant == 3:                                             # um fio de musgo num vão
        x0, w = list(_pecas(0, variant))[1][:2]
        g = (x0 + w) % 16
        for dx, y, c in ((0, 3, 0), (0, 4, 1), (0, 5, 1), (-1, 5, 2), (0, 6, 0)):
            v[y, (g + dx) % 16], r[y, (g + dx) % 16] = c, 2
    return {"all": T.tile("wet_shingle", [LENHA, BRILHO, MUSGO], v, r, max_colors=8)}
