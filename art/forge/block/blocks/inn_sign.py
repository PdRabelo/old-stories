"""Placa de estalagem. Placa da família de ofícios (forge.block.signs); ficha: art/forge/fichas/item_trade_signs.md."""
from forge.block import signs as G

META = dict(G.META, name="Placa de estalagem", name_en="Inn sign",
            desc="Placa de rua da estalagem: a chave do quarto sob a lua.")


def emblem():
    a = G.Art()
    with a.ink() as d:                                     # argola de três lobos
        for x, y in ((13, 24), (13, 36), (8.5, 30)):
            d.disc(x, y, 5.5)
        d.disc(15, 30, 7.5)
    with a.carve() as d:
        d.disc(14.5, 30, 3.6)
        for x, y in ((13, 23.5), (13, 36.5), (8, 30)):
            d.disc(x, y, 1.7)
    with a.ink() as d:                                     # haste, colar e palhetão
        d.rect(21, 27.5, 49, 32.5)
        d.rect(23, 25.5, 26, 34.5)
        d.rect(36, 32, 48, 41)
    with a.carve() as d:
        d.rect(39.5, 35, 41.5, 41)
        d.rect(41.5, 37, 45, 38.6)
        d.line([(27, 29), (47, 29)], 1)
    with a.ink() as d:                                     # lua crescente
        d.disc(24, 12, 9)
        d.disc(29, 9, 7.6, fill=0)
    with a.ink() as d:                                     # estrelas
        for x, y, r in ((39, 9, 5), (47, 19, 3.5), (8, 8, 3)):
            d.poly([(x, y - r), (x + r * .3, y - r * .3), (x + r, y), (x + r * .3, y + r * .3), (x, y + r),
                    (x - r * .3, y + r * .3), (x - r, y), (x - r * .3, y - r * .3)])
    return a.image()


def model(m, face, variant):
    G.trade_sign(m, emblem())
