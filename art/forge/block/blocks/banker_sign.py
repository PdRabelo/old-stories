"""Placa de banqueiro. Placa da família de ofícios (forge.block.signs); ficha: art/forge/fichas/item_trade_signs.md."""
from forge.block import signs as G

META = dict(G.META, name="Placa de banqueiro", name_en="Banker sign",
            desc="Placa de rua do banqueiro: moeda cunhada e pilhas.")


def emblem():
    a = G.Art()
    with a.ink() as d:                                     # a moeda grande, de pé
        d.disc(27, 15, 13.5)
    with a.carve() as d:                                   # aro e a coroa da cunhagem
        d.ring(27, 15, 11.2, 1)
        d.poly([(20.5, 19), (19.5, 9.5), (23.5, 13), (27, 7.5), (30.5, 13), (34.5, 9.5), (33.5, 19)])
        d.rect(20.5, 20.5, 33.5, 22.5)

    def pile(cx, n, base):                                 # moedas empilhadas, a de cima por último
        for i in range(n):
            y = base - i * 4
            with a.ink() as d:
                d.ellipse(cx - 8.5, y - 3, cx + 8.5, y + 2.5)
                d.rect(cx - 8.5, y - 2, cx + 8.5, y)
        y = base - (n - 1) * 4
        with a.carve() as d:
            d.ellipse(cx - 6, y - 1.9, cx + 6, y + .9)
        with a.ink(halo=False) as d:
            d.ellipse(cx - 3.5, y - 1.1, cx + 3.5, y + .1)

    pile(11, 5, 39.5)
    pile(43, 4, 39.5)
    pile(27, 2, 40.5)
    return a.image()


def model(m, face, variant):
    G.trade_sign(m, emblem())
