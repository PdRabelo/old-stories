"""Placa de boticário. Placa da família de ofícios (forge.block.signs); ficha: art/forge/fichas/item_trade_signs.md."""
from forge.block import signs as G

META = dict(G.META, name="Placa de boticário", name_en="Apothecary sign",
            desc="Placa de rua do boticário: frasco redondo e ramo de erva.")


def emblem():
    a = G.Art()
    with a.ink() as d:                                     # frasco: bojo, gargalo, boca e rolha
        d.disc(20, 29, 12)
        d.rect(16, 10, 24, 20)
        d.rect(14, 9, 26, 12)
    with a.ink() as d:
        d.poly([(17, 3), (23, 3), (22, 9), (18, 9)])
    with a.carve() as d:
        d.disc(20, 29, 9.8)
        d.rect(18, 12, 22, 21)
    with a.ink(halo=False) as d:                           # o líquido: a metade de baixo do bojo
        d.disc(20, 29, 8.4)
        d.rect(8, 15, 34, 27.5, fill=0)
    with a.carve() as d:                                   # bolhas
        for x, y, r in ((17, 32, 1.7), (24, 30, 1.2), (22, 35, 1)):
            d.disc(x, y, r)
    with a.ink(halo=False) as d:
        d.disc(17, 23, 1.3)
        d.disc(23.5, 20.5, 1)
    with a.ink() as d:                                     # ramo
        d.line([(37, 42), (40, 28), (43, 15), (44, 7)], 2, round_ends=True)
    for (bx, by), (tx, ty) in (((39, 32), (51, 25)), ((40, 28), (33, 20)), ((42, 21), (52, 13)),
                               ((42.5, 18), (34, 9)), ((44, 9), (47, 1))):
        mx, my = (bx + tx) / 2, (by + ty) / 2
        nx, ny = (ty - by) * .34, -(tx - bx) * .34
        with a.ink() as d:                                 # folha
            d.poly([(bx, by), (mx + nx, my + ny), (tx, ty), (mx - nx, my - ny)])
        with a.carve() as d:
            d.line([(bx + (tx - bx) * .3, by + (ty - by) * .3), (bx + (tx - bx) * .72, by + (ty - by) * .72)], .9)
    return a.image()


def model(m, face, variant):
    G.trade_sign(m, emblem())
