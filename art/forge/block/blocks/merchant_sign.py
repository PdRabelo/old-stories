"""Placa de mercador. Placa da família de ofícios (forge.block.signs); ficha: art/forge/fichas/item_trade_signs.md."""
from forge.block import signs as G

META = dict(G.META, name="Placa de mercador", name_en="Merchant sign",
            desc="Placa de rua do mercador: balança de dois pratos.")


def emblem():
    a = G.Art()
    with a.ink() as d:                                     # coluna, pé e ponteiro
        d.rect(25, 8, 29, 38)
        d.poly([(22, 36), (32, 36), (36, 41), (18, 41)])
        d.disc(27, 6, 3.4)
        d.poly([(27, 0.5), (29, 4), (25, 4)])
    with a.ink() as d:                                     # travessão
        d.rect(9, 9, 45, 13)
        d.disc(10, 11, 2.8)
        d.disc(44, 11, 2.8)
    with a.carve() as d:
        d.disc(27, 11, 1.4)
        d.line([(27, 18), (27, 34)], 1)
    for cx in (11, 43):
        with a.ink(halo=False) as d:                       # correntes
            d.line([(cx, 12), (cx - 8, 28)], 1.3)
            d.line([(cx, 12), (cx + 8, 28)], 1.3)
        with a.ink() as d:                                 # prato
            d.poly([(cx - 10, 27), (cx + 10, 27), (cx + 7, 32), (cx + 3, 34), (cx - 3, 34), (cx - 7, 32)])
        with a.carve() as d:
            d.line([(cx - 7, 29.5), (cx + 7, 29.5)], 1)
    return a.image()


def model(m, face, variant):
    G.trade_sign(m, emblem())
