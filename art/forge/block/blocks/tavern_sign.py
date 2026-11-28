"""Placa de taverna. Placa da família de ofícios (forge.block.signs); ficha: art/forge/fichas/item_trade_signs.md."""
from forge.block import signs as G

META = dict(G.META, name="Placa de taverna", name_en="Tavern sign",
            desc="Placa de rua da taverna: caneca de aduelas com espuma.")


def emblem():
    a = G.Art()
    with a.ink() as d:                                     # asa
        d.arc(29, 18, 46, 36, 270, 90, 4)
    with a.ink() as d:                                     # corpo, um pouco mais largo embaixo
        d.poly([(16, 16), (36, 16), (38, 40), (14, 40)])
        d.rect(13, 38, 39, 41)
    with a.carve() as d:
        for y in (21, 33):                                 # aros
            d.line([(14, y), (38, y)], 1)
            d.line([(14, y + 3), (38, y + 3)], 1)
        for x0, x1 in ((21, 20), (26, 26), (31, 32)):      # aduelas
            d.line([(x0, 25), (x1, 32)], 1)
    with a.ink() as d:                                     # espuma: contorno de tinta
        for x, y, r in ((18, 13, 5.5), (25, 9, 6.5), (33, 12, 5.5), (37, 16, 3.5), (15, 18, 3)):
            d.disc(x, y, r)
        d.rect(18, 12, 35, 18)
        d.rect(13, 18, 18, 26)
        d.disc(15.5, 26, 2.5)
    with a.carve() as d:                                   # miolo de cal
        for x, y, r in ((18, 13, 3.9), (25, 9, 4.9), (33, 12, 3.9), (37, 16, 1.9), (15, 18, 1.6)):
            d.disc(x, y, r)
        d.rect(18, 11, 35, 16.5)
        d.rect(14.6, 18, 16.4, 26)
    with a.ink(halo=False) as d:                           # bolhas da espuma
        d.arc(20, 6, 29, 15, 190, 300, 1.2)
        d.arc(28, 9, 36, 17, 200, 320, 1.2)
        d.arc(15, 10, 22, 17, 160, 260, 1.2)
    return a.image()


def model(m, face, variant):
    G.trade_sign(m, emblem())
