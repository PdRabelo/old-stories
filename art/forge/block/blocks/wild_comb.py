"""Favo bravo: o favo velho da abelha de penhasco, coberto por uma manta de abelhas em telhas.

Cada abelha é um carimbo de 3 x 6 (cabeça para cima): o abdome de quem está em cima cobre o ombro de quem está em
baixo e deixa uma sombra; a cabeça aparece no vão. As abelhas que atravessam a borda do bloco são as mesmas nas 4 variantes, então a manta
emenda com qualquer vizinho. Só o miolo muda, e nele um vão pequeno mostra a cera em hexágono com um ponto de mel.
"""
import numpy as np

from forge.block.blocks import _telhados as T

META = dict(name="Favo Bravo", name_en="Wild Comb", kind="cube_all", sound="wool",
            desc="Cera velha de penhasco, vestida de abelhas até não sobrar parede.",
            variants=4, variant_weights=[6, 6, 5, 5])

#        0 fundo       1 sombra       2 abdome       3 tórax        4 lombo        5 âmbar       6 mel
CORES = [(46, 29, 22), (62, 40, 28), (84, 53, 32), (104, 67, 37), (128, 86, 44), (142, 96, 42), (202, 138, 40)]
FUNDO, SOMBRA, ABDOME, TORAX, LOMBO, AMBAR, MEL = range(7)

# (coluna esquerda do corpo, y da cabeça, tom 0..2). Três fiadas tortas de quatro abelhas, desencontradas de meio passo.
BORDA = [(1, 0, 0), (5, 15, 1), (9, 0, 0), (13, 1, 2),       # a fiada que atravessa a emenda de cima
         (15, 5, 0),                                          # a que atravessa os lados
         (0, 10, 1), (4, 11, 0), (8, 10, 2), (12, 11, 0)]     # a fiada que desce para o bloco de baixo
MIOLO = {
    0: [(3, 5, 1), (7, 6, 0), (11, 5, 2)],
    1: [(3, 6, 0), (7, 5, 2), (11, 5, 0)],
    2: [(3, 5, 2), (7, 5, 0), (11, 6, 1)],
    3: [(3, 5, 0), (7, 6, 1), (11, 6, 0)],
}
# Vão: canto do primeiro hexágono e número de células. Fica no miolo, longe da borda.
VAO = {0: (8, 8, 2), 1: (1, 2, 2), 2: (7, 1, 2), 3: (2, 8, 2)}


def _abelha(px, cx, cy, tom):
    """Pinta no toroide. px guarda (profundidade, cor): vence quem está mais perto da própria ponta de baixo."""
    torax = (LOMBO, TORAX, LOMBO)[tom]
    ambar = (AMBAR, LOMBO, LOMBO)[tom]
    linhas = [".h.",        # cabeça: aparece no vão entre as duas de cima
              "TTt",        # tórax felpudo, luz do lado esquerdo
              "ttt",
              "AAA",        # o anel
              "ddd",
              ".d.",        # ponta do abdome
              ".s."]        # a sombra embaixo
    cor = {"h": TORAX, "T": torax, "t": TORAX, "A": ambar, "d": ABDOME, "s": FUNDO}
    for dy, linha in enumerate(linhas):
        for dx, c in enumerate(linha):
            if c == ".":
                continue
            x, y = (cx + dx) % 16, (cy + dy) % 16
            peso = {"h": 9, "s": 0}.get(c, dy)          # a cabeça nunca some
            if peso > px[0][y, x]:
                px[0][y, x], px[1][y, x] = peso, cor[c]


# Um hexágono de cera: P parede, F fundo. As células vizinhas dividem a parede.
HEX = [" PP ",
       "PFFP",
       "PFFP",
       " PP "]


def _vao(v, x0, y0, n, mel_em):
    cel = [(0, 0), (3, 2), (0, 4)][:n]
    for ox, oy in cel:
        for dy, linha in enumerate(HEX):
            for dx, c in enumerate(linha):
                x, y = x0 + ox + dx, y0 + oy + dy
                if c == "F":
                    v[y, x] = FUNDO
                elif c == "P":
                    v[y, x] = LOMBO if dy == 0 else TORAX
    ox, oy = cel[mel_em]
    v[y0 + oy + 2, x0 + ox + 2] = MEL


def build(variant=0):
    px = (np.full((16, 16), -9), np.full((16, 16), SOMBRA))
    for a in BORDA + MIOLO[variant]:
        _abelha(px, *a)
    v = px[1].copy()
    _vao(v, *VAO[variant], mel_em=variant % 2)
    return {"all": T.tile("wild_comb", [CORES], v.astype(float), np.zeros((16, 16), int), max_colors=8, material="stone")}
