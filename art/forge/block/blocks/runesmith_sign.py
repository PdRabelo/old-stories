"""Placa de joalheiro e encantador rúnico. Placa da família de ofícios (forge.block.signs); ficha: art/forge/fichas/item_trade_signs.md."""
from forge.block import signs as G

META = dict(G.META, name="Placa de joalheiro e encantador rúnico", name_en="Jeweller and runesmith sign",
            desc="Placa de rua do joalheiro e encantador: gema lapidada com uma runa.")


def emblem():
    a = G.Art()
    with a.ink() as d:                                     # gema lapidada
        d.poly([(16, 10), (38, 10), (47, 19), (27, 43), (7, 19)])
    with a.carve() as d:                                   # coroa e as facetas dos lados
        d.line([(8, 18.5), (46, 18.5)], 1)
        d.line([(19, 11), (16.5, 18)], 1)
        d.line([(35, 11), (37.5, 18)], 1)
        d.line([(27, 11), (27, 18)], 1)
        d.line([(14.5, 19), (21, 34)], 1)
        d.line([(39.5, 19), (33, 34)], 1)
    with a.carve() as d:                                   # a runa, grande, no corpo da pedra
        d.line([(27, 21), (27, 37)], 2.4)
        d.line([(27, 27), (21.5, 21.5)], 2)
        d.line([(27, 27), (32.5, 21.5)], 2)
    with a.ink() as d:                                     # raios do encanto
        for p, q in (((27, 1.5), (27, 6)), ((13, 3), (16.5, 7)), ((41, 3), (37.5, 7)), ((4, 10), (9, 12.5)),
                     ((50, 10), (45, 12.5)), ((4, 31), (9, 29)), ((50, 31), (45, 29))):
            d.line([p, q], 2.2, round_ends=True)
    return a.image()


def model(m, face, variant):
    G.trade_sign(m, emblem())
