"""Placa de cartógrafo. Placa da família de ofícios (forge.block.signs); ficha: art/forge/fichas/item_trade_signs.md."""
from forge.block import signs as G

META = dict(G.META, name="Placa de cartógrafo", name_en="Cartographer sign",
            desc="Placa de rua do cartógrafo: compasso sobre um mapa com a rota.")


def emblem():
    a = G.Art()
    with a.ink() as d:                                     # mapa aberto
        d.poly([(9, 15), (45, 15), (45, 40), (9, 40)])
    with a.carve() as d:
        d.rect(10.5, 17, 43.5, 38)
    for x in (7.5, 46.5):                                  # rolos das pontas
        with a.ink() as d:
            d.rect(x - 3.5, 12.5, x + 3.5, 42.5)
        with a.carve() as d:
            d.line([(x - .8, 15), (x - .8, 40)], 1)
    with a.ink(halo=False) as d:                           # rota tracejada, o X e a serra
        for p, q in (((14, 35), (17, 33)), ((19.5, 31.5), (22, 29)), ((24.5, 28.5), (28, 29)),
                     ((30.5, 31), (33, 33)), ((35, 34), (37, 33.5))):
            d.line([p, q], 1.8)
        d.line([(37, 28), (42, 33.5)], 2.2)
        d.line([(42, 28), (37, 33.5)], 2.2)
        d.line([(12.5, 26), (16, 21), (18.5, 24.5), (20.5, 22), (23, 26)], 1.4)
    with a.ink() as d:                                     # compasso aberto sobre o mapa
        d.poly([(25.5, 8), (29, 9), (22, 23), (18.5, 29), (19.5, 21)])
        d.poly([(32, 9), (28.5, 8), (33.5, 20), (40, 27), (38, 18)])
    with a.ink() as d:
        d.disc(28.7, 8, 4.2)
        d.rect(27, 0.5, 30.5, 5)
    with a.carve() as d:
        d.disc(28.7, 8, 1.5)
    return a.image()


def model(m, face, variant):
    G.trade_sign(m, emblem())
