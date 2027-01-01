"""Pano de Vela (Vau): linho cru encerado, esticado. Vela do barco dos achados, tenda, cobertura de barraca.

A ideia: um creme só, cortado por UMA costura em pé por bloco (sempre na mesma coluna, então os panos emendam e a parede
vira faixas largas de lona). Sem nada deitado na variante comum: linha horizontal repetida desenharia a grade.

Variantes: 0 e 1 o pano, cada um com as suas rugas puxadas pelo ponto; 2 remendo de lona de outro lote; 3 marca de maré.
"""
import numpy as np

from forge.block.blocks import _sail as S
from forge.block.core import Tile

META = dict(name="Pano de Vela", name_en="Sailcloth", kind="cube_all", sound="wool", variants=4,
            variant_weights=[5, 5, 1, 2], family=["slab", "stairs"],
            desc="Linho cru encerado, costurado a cordão. Já foi vela, já foi tenda, e seca onde estiver.")

# lona de outro lote (o remendo): mais fria e um pouco mais escura
PATCH = [(110, 104, 88), (134, 126, 104), (156, 147, 120), (172, 163, 134), (186, 177, 147)]

# o cordão encerado, a um passo só do linho: numa parede de vela a costura se sente, não risca
CORDAO = [(150, 128, 95), (172, 149, 113), (190, 167, 129)]
SUMIDOS = {(0, 2), (1, 0), (1, 1), (1, 3), (1, 4), (3, 1)}

# rugas: (x, y, comprimento). Cada uma é um vinco curto que desce para a direita, com a crista clara por cima
CREASES = [[(7, 2, 4), (8, 9, 3), (13, 12, 3)],
           [(10, 5, 5), (7, 12, 3), (0, 7, 3)],
           [(0, 12, 3), (12, 1, 3)],
           [(8, 2, 4), (12, 6, 3)]]


def build(variant=0):
    t = Tile("sail_cloth", color="free", material="plaster", hue_shift=(-6, 5), max_colors=7)
    c = t.c
    y, x = np.mgrid[0:16, 0:16]
    col = (x - S.SEAM) % 16
    t.fill(S.SAIL, level=0.66)
    # a barriga da lona entre duas costuras: quase nada, só o bastante para o olho sentir o pano
    t.val[:] = 4.0 + 0.14 * np.sin(2 * np.pi * (col - 2.5) / 16.0)
    # trama: fios curtos deitados, ralos
    weave = c.random(41 + variant)
    t.val[(weave > 0.93) | (np.roll(weave, 1, 1) > 0.93)] += 0.45
    t.val[(weave < 0.05) | (np.roll(weave, 1, 1) < 0.05)] -= 0.45

    for cx, cy, n in CREASES[variant]:
        for i in range(n):
            px, py = (cx + i) % 16, (cy + i // 2) % 16
            t.val[py, px] = 3.3 if 0 < i < n - 1 else 3.6
            t.val[(py - 1) % 16, px] = 4.8

    # a costura: beirada na luz, sombra embaixo dela e o ponto atravessando
    t.val[:, S.SEAM] = 4.9
    t.val[:, S.SEAM + 1] = 3.2
    t.val[:, S.SEAM + 2] = np.minimum(t.val[:, S.SEAM + 2], 3.5)
    for k, (row, dx) in enumerate(S.STITCHES):
        if (variant, k) in SUMIDOS:                                          # o cordão entrou no pano: a fiada não vira pontilhado
            continue
        x0 = S.SEAM + dx
        t.fill(CORDAO, level=0.6, mask=c.rect(x0, row, x0 + 1, row))
        t.fill(CORDAO, level=1.0, mask=c.rect(x0, row, x0, row))            # a ponta do cordão pega a luz
        t.val[(row - 1) % 16, x0 + 2] = 3.3                                  # o pano franze onde o ponto puxa

    if variant == 2:
        _patch(t, c)
    elif variant == 3:
        _tide(t, c)
    return {"all": t}


def _patch(t, c):
    """Remendo torto, longe da costura: a borda de cima um texel deslocada da de baixo."""
    y, x = np.mgrid[0:16, 0:16]
    # um retângulo torto: a borda de cima desce um texel na metade da direita, a de baixo também
    top, bot = np.where(x < 11, 4, 5), np.where(x < 12, 11, 12)
    body = (x >= 8) & (x <= 14) & (y >= top) & (y <= bot)
    mask = c.rect(0, 0, 15, 15)
    mask.a[:] = body
    t.fill(PATCH, level=0.74, mask=mask)
    t.val[body] += 0.5 * (c.random(77)[body] > 0.86)
    down = body & ~np.roll(body, -1, 0)
    t.val[np.roll(down, 1, 0) & ~body] = 2.9                        # a sombra do remendo no pano
    # o ponto corre POR DENTRO da beirada, um texel sim, um não
    borda = body & ~(np.roll(body, 1, 0) & np.roll(body, -1, 0) & np.roll(body, 1, 1) & np.roll(body, -1, 1))
    ponto = borda & ((x + y) % 2 == 0)
    mask.a[:] = ponto
    t.fill(S.STITCH, level=0.45, mask=mask)


def _tide(t, c):
    """Marca de maré: embaixo de uma linha torta o linho ficou um tom pardo, com a crosta fina na beirada. Nas duas
    pontas do bloco a crosta falha, para não cortar reto no vizinho."""
    y, x = np.mgrid[0:16, 0:16]
    top = np.array([11, 11, 11, 10, 10, 10, 11, 11, 11, 10, 10, 10, 10, 11, 11, 11])
    wet = (y >= top[x]) & ~(((x < 2) | (x > 13)) & ((x + y) % 2 == 0))
    t.val[wet] -= 0.75
    crosta = (y == top[x]) & (x > 1) & (x < 14)
    t.val[crosta] -= 0.9
    t.val[(y == top[x] + 1) & (x > 2) & (x < 13)] += 0.35
