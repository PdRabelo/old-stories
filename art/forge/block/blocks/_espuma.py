"""O que as peças de água viva têm em comum (`waterfall_veil`, `river_foam`, `fall_mist`): os três tons da espuma e a
chapa recortada pintada pela posição.

A espuma é branca puxada para o verde-água do rio, nunca branco puro, e só tem três tons: com os vãos, é a água do jogo
atrás que faz o quarto.
"""
import numpy as np

from forge.core import Paint

LUZ = (230, 242, 237)        # a crista, o miolo do fio
MEIO = (194, 222, 220)       # a beira do fio, o rabo que se desfaz
SOMBRA = (150, 194, 202)     # a camada de trás
TONS = np.array([SOMBRA, MEIO, LUZ], float)
VAZIO, S, M, L = -1, 0, 1, 2


def chapa(m, nome, frm, to, fn, **kw):
    """Caixa (quase sempre uma chapa sem espessura) em que cada texel vem de fn(X, Y, Z, fase) -> índice do tom
    (-1 = vazio). X, Y, Z em px da autoria, no referencial da peça antes do giro do elemento."""
    def pinta(c):
        X, Y, Z = (np.asarray(c[e], float) for e in "XYZ")
        i = np.asarray(np.broadcast_to(fn(X, Y, Z, c["model"].phase), X.shape), int)
        return Paint(rgb=TONS[np.clip(i, 0, 2)], alpha=(i >= 0).astype(float))
    pinta._face = True
    return m.box("root", nome, frm, to, pinta, tags=("noshade",), **kw)


def sorte(*n):
    """Número em [0, 1) fixo para os inteiros dados (arrays ou não)."""
    h = np.zeros((), np.int64)
    for i, v in enumerate(n):
        h = (h ^ (np.asarray(v, np.int64) + 97 * i + 13)) * 1103515245 + 12345
        h &= 0x7FFFFFFF
    return ((h >> 12) % 997) / 997.0


def bolhas(X, Z, fase, lista, periodo=None, anda=0.6, traco=0.4):
    """A renda: a união de anéis. Cada bolha = (x, z, raio, cheia). O centro roda devagar num círculo de `anda` px e o
    raio respira, cada uma no seu passo, então as bolhas mudam de lugar aos poucos e o ciclo fecha. Com `periodo`, o
    desenho emenda de bloco em bloco (distância em volta). A beira virada para -x/-z é clara, a outra esfria."""
    v = np.full(np.shape(X), VAZIO)
    for i, (bx, bz, raio, cheia) in enumerate(lista):
        passo = 2 * np.pi * (fase + sorte(i, 3))
        cx, cz = bx + anda * np.cos(passo), bz + anda * np.sin(passo)
        r = raio + (0.35 * np.sin(passo + 2.0) if raio > 1.2 else 0.0)
        dx, dz = X - cx, Z - cz
        if periodo:
            dx, dz = dx - periodo * np.round(dx / periodo), dz - periodo * np.round(dz / periodo)
        d = np.hypot(dx, dz)
        luz = dx + dz < 0.3 * r
        if cheia:
            t = np.where(d <= r, np.where(luz, L, M), VAZIO)
        else:
            t = np.where(np.abs(d - r) <= traco, np.where(luz, L, M), VAZIO)
        v = np.maximum(v, t)
    return v
