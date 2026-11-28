"""Placa de ferreiro (lote C2; refeita em 2026-11-26): placa de loja GRANDE, perpendicular à parede, para quem
passa na rua ver de longe e dos dois lados. Tábua de 1,5 x 1,25 bloco com moldura escura, crista e gota,
pendurada por duas correntes num braço de ferro de 2 blocos (chapa na parede, mão-francesa, tirante, voluta).
Campo cor de sangue de boi com filete dourado; bigorna de aço com o martelo deitado em cima e faíscas.

Por que mudou (feedback do jogo): a primeira placa era uma plaquinha de 12 x 7 px colada na parede; a ideia do
usuário é a placa de rua que pende para fora da casa, larga, com o ícone da profissão no meio. A peça agora é
`parts.hanging_sign` (o motor) + um emblema por profissão (este arquivo): outra loja = outro emblem().

Receita (RECEITAS.md, "placa"): silhueta primeiro (a tábua larga perpendicular à fachada e o braço que passa
dela); ponto focal no emblema (aço claro sobre vermelho escuro, contorno quase preto, a maior diferença de
valor da peça); o ferro é metade da graça; tinta gasta nas bordas do desenho.
"""
import numpy as np
from PIL import Image, ImageDraw

from forge.block import parts as P

META = dict(name="Placa de ferreiro", name_en="Smithy sign", kind="shape", faces=["wall"], k=2, sound="wood",
            collision=False, desc="Placa de rua do ferreiro: bigorna e martelo. Pende da parede num braço de ferro.")

W, H = 44, 36                          # campo da placa em texels (24 x 20 px de tábua, menos a moldura, em k=2)
OX, OY = 2, 2                          # o desenho foi feito em 40 x 32: deslocamento para centrar
OUT = (18, 12, 12, 255)
STEEL = [(40, 40, 48), (70, 72, 82), (104, 108, 120), (150, 156, 166), (206, 210, 216)]
GOLD = [(120, 78, 20), (186, 132, 40), (232, 186, 80), (255, 226, 140)]
HANDLE = [(60, 36, 20), (96, 62, 34), (132, 92, 52)]
SPARKS = ((7, 9, 3), (5, 6, 2), (8, 4, 1), (4, 11, 1), (9, 12, 2), (33, 12, 3), (35, 4, 2), (30, 4, 1), (36, 11, 1))


def _outline(img, solid):
    pad = np.pad(solid, 1)
    nb = pad[:-2, 1:-1] | pad[2:, 1:-1] | pad[1:-1, :-2] | pad[1:-1, 2:]
    img[nb & ~solid] = OUT


def emblem():
    """RGBA 44 x 36: filete dourado com cantos, bigorna (chifre à esquerda, tampo com luz, cintura, pé largo),
    martelo deitado acima dela (cabeça à esquerda, cabo de madeira) e faíscas douradas dos dois lados. Cada
    figura tem o próprio contorno escuro, para não fundirem."""
    sil = Image.new("L", (W, H), 0)
    d = ImageDraw.Draw(sil)
    d.polygon([(3, 16), (10, 15), (10, 19), (7, 19)], fill=1)          # chifre
    d.rectangle([10, 15, 31, 18], fill=1)                              # tampo e calcanhar
    d.rectangle([12, 19, 29, 19], fill=1)
    d.polygon([(13, 20), (28, 20), (25, 23), (16, 23)], fill=1)        # cintura
    d.rectangle([16, 23, 25, 24], fill=1)
    d.polygon([(13, 25), (28, 25), (30, 28), (11, 28)], fill=1)        # pé
    body = np.roll(np.array(sil) > 0, (OY, OX), (0, 1))
    img = np.zeros((H, W, 4), np.uint8)
    yy, xx = np.mgrid[0:H, 0:W]
    yy, xx = yy - OY, xx - OX                                          # coordenadas do desenho 40 x 32
    col = np.zeros((H, W, 3))
    col[:] = STEEL[2]
    col[yy <= 16] = STEEL[3]
    col[yy == 15] = STEEL[4]
    col[yy >= 25] = STEEL[1]
    col[(xx >= 27) & (yy >= 19)] = STEEL[1]
    img[body, :3] = col[body]
    img[body, 3] = 255
    _outline(img, body)
    head = (xx >= 12) & (xx <= 16) & (yy >= 4) & (yy <= 11)
    head |= (xx == 11) & (yy >= 5) & (yy <= 10)                        # face de bater
    handle = (xx >= 17) & (xx <= 32) & (yy >= 7) & (yy <= 8)
    handle |= (xx == 33) & (yy >= 7) & (yy <= 9)                       # ponta do cabo
    hc = np.zeros((H, W, 3))
    hc[:] = STEEL[2]
    hc[yy == 4] = STEEL[4]
    hc[(yy >= 5) & (yy <= 6)] = STEEL[3]
    hc[yy >= 10] = STEEL[1]
    hc[xx == 11] = STEEL[3]
    img[head, :3] = hc[head]
    img[head, 3] = 255
    img[handle, :3] = HANDLE[1]
    img[handle & (yy == 7), :3] = HANDLE[2]
    img[handle & (xx == 33), :3] = HANDLE[0]
    img[handle, 3] = 255
    _outline(img, head | handle)
    for x, y, c in SPARKS:
        img[y + OY, x + OX] = (*GOLD[c], 255)
    # filete dourado a 1 texel da moldura, cantos mais claros
    for sl in ((1, slice(2, -2)), (-2, slice(2, -2))):
        img[sl[0], sl[1]] = (*GOLD[1], 255)
    for sl in ((slice(2, -2), 1), (slice(2, -2), -2)):
        img[sl[0], sl[1]] = (*GOLD[1], 255)
    for x, y in ((1, 1), (W - 2, 1), (1, H - 2), (W - 2, H - 2)):
        img[y, x] = (*GOLD[2], 255)
    return img


def model(m, face, variant):
    P.hanging_sign(m, "root", "sign", emblem())
