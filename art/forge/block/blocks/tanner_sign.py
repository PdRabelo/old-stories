"""Placa de coureiro. Placa da família de ofícios (forge.block.signs); ficha: art/forge/fichas/item_trade_signs.md."""
from forge.block import signs as G

META = dict(G.META, name="Placa de coureiro", name_en="Tanner sign",
            desc="Placa de rua do coureiro: pele esticada para curtir.")


def emblem():
    a = G.Art()
    for x in (7, 47):                                      # quadro de curtir: dois montantes...
        with a.ink() as d:
            d.line([(x, 2), (x, 42)], 3, round_ends=True)
    for y in (5, 39):                                      # ...e duas travessas amarradas neles
        with a.ink() as d:
            d.line([(3, y), (51, y)], 2.6, round_ends=True)
    with a.ink(halo=False) as d:                           # os tentos que esticam a pele
        for p, q in (((17, 11), (13, 6)), ((27, 9), (27, 6)), ((37, 11), (41, 6)), ((16, 22), (8, 22)),
                     ((38, 22), (46, 22)), ((16, 33), (12, 38)), ((27, 35), (27, 38)), ((38, 33), (42, 38))):
            d.line([p, q], 1.2)
    # a pele: pontas puxadas por cada tento, bordas cavadas entre elas, pescoço em cima e rabo embaixo
    with a.ink() as d:
        d.poly([(16, 10), (21, 13), (24, 11), (25, 8.5), (29, 8.5), (30, 11), (33, 13), (38, 10), (37, 15),
                (35, 18), (39, 22), (35, 26), (36, 30), (39, 34), (33, 32), (29, 33), (28, 36), (26, 36),
                (25, 33), (21, 32), (15, 34), (18, 30), (19, 26), (15, 22), (19, 18), (17, 15)])
    with a.carve() as d:                                   # o vinco da espinha
        d.line([(27, 14), (27, 29)], 1)
    return a.image()


def model(m, face, variant):
    G.trade_sign(m, emblem())
