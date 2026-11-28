"""Placa da Guilda dos Aventureiros. Placa da família de ofícios (forge.block.signs); ficha: art/forge/fichas/item_trade_signs.md."""
from forge.block import signs as G

META = dict(G.META, name="Placa da Guilda dos Aventureiros", name_en="Adventurers Guild sign",
            desc="Placa de rua da Guilda: escudo sobre duas espadas cruzadas.")


def emblem():
    a = G.Art()
    for s in (1, -1):                                      # duas espadas cruzadas
        def X(x, s=s):
            return 27 + s * (x - 27)
        with a.ink() as d:                                 # lâmina
            d.poly([(X(6), 1.5), (X(12), 3), (X(40), 31), (X(36.5), 34.5), (X(7.5), 7)])
        with a.carve() as d:
            d.line([(X(10), 5.5), (X(36), 31.5)], .9)
        with a.ink() as d:                                 # guarda, cabo e pomo
            d.line([(X(33), 39), (X(44), 28)], 3, round_ends=True)
            d.line([(X(39), 33), (X(46), 40)], 3.2)
            d.disc(X(46.5), 40.5, 3)
    with a.ink() as d:                                     # escudo
        d.poly([(16, 10), (38, 10), (38, 25), (34.5, 32), (27, 39), (19.5, 32), (16, 25)])
    with a.carve() as d:                                   # filete e a estrela da Guilda
        d.line([(18.5, 12.5), (35.5, 12.5), (35.5, 24.5), (32.5, 30.5), (27, 35.8), (21.5, 30.5),
                (18.5, 24.5), (18.5, 12.5)], 1)
        d.poly([(27, 15), (28.8, 21.2), (34, 23), (28.8, 24.8), (27, 32), (25.2, 24.8), (20, 23),
                (25.2, 21.2)])
    return a.image()


def model(m, face, variant):
    G.trade_sign(m, emblem())
