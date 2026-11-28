"""Placa de ferreiro. Placa da família de ofícios (forge.block.signs); ficha: art/forge/fichas/item_trade_signs.md."""
from forge.block import signs as G

META = dict(G.META, name="Placa de ferreiro", name_en="Smithy sign",
            desc="Placa de rua do ferreiro: martelo sobre a bigorna.")


def emblem():
    a = G.Art()
    with a.ink() as d:                                     # bigorna: chifre, mesa, cintura e pés
        d.poly([(4, 22), (17, 21), (17, 29), (12, 27), (8, 25)])
        d.rect(16, 21, 46, 28)
        d.poly([(21, 28), (39, 28), (35, 32), (35, 34), (25, 34), (25, 32)])
        d.poly([(25, 34), (35, 34), (43, 38), (17, 38)])
        d.rect(15, 37, 45, 41)
    with a.carve() as d:
        d.line([(18, 23.5), (44, 23.5)], 1)
        d.line([(19, 39), (27, 39)], 1)
    with a.ink() as d:                                     # cabo do martelo, quase deitado
        d.line([(19, 12), (47, 7)], 3.4, round_ends=True)
    with a.ink() as d:                                     # cabeça: face quadrada embaixo, pena em cima
        d.poly([(11, 8), (18, 5), (21, 7), (23.5, 16), (23, 18), (16, 20), (14.5, 18.5), (11, 9.5)])
    with a.carve() as d:
        d.line([(13.5, 9), (16.5, 18)], 1)
        d.line([(36, 8.6), (45, 7)], 1)
    return a.image()


def model(m, face, variant):
    G.trade_sign(m, emblem())
