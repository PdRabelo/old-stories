"""Placa de carpinteiro. Placa da família de ofícios (forge.block.signs); ficha: art/forge/fichas/item_trade_signs.md."""
from forge.block import signs as G

META = dict(G.META, name="Placa de carpinteiro", name_en="Carpenter sign",
            desc="Placa de rua do carpinteiro: machado e serrote de arco.")


def emblem():
    a = G.Art()
    u, v, c = (.915, .404), (-.404, .915), (17.0, 8.0)     # eixo do cabo, direção do gume, olho do machado

    def at(i, j):
        return (c[0] + u[0] * i + v[0] * j, c[1] + u[1] * i + v[1] * j)
    with a.ink() as d:                                     # cabo, passando um pouco do olho
        d.line([at(-6, 0), at(33, 0)], 3.2, round_ends=True)
    with a.ink() as d:                                     # lâmina: pescoço estreito abrindo no gume curvo
        d.poly([at(-3.5, -4), at(3.5, -4), at(3.5, 4), at(6, 9), at(10, 13), at(5, 15), at(0, 15.8),
                at(-5, 15), at(-8, 13), at(-4.5, 8), at(-3.5, 4)])
    with a.carve() as d:                                   # o fio e a cunha do olho
        d.line([at(-6, 12), at(-2, 13), at(2.5, 13), at(7, 11.8)], 1)
        d.line([at(0, -3), at(0, 2)], 1.2)
    with a.ink() as d:                                     # serrote de arco: montantes e travessa
        d.line([(8, 27), (10.5, 41)], 3.4, round_ends=True)
        d.line([(46, 27), (43.5, 41)], 3.4, round_ends=True)
        d.line([(9, 31), (45, 31)], 2.4)
    with a.ink(halo=False) as d:                           # corda torcida e a cunha
        d.line([(8, 27), (27, 28.5), (46, 27)], 1.3)
        d.line([(27, 27), (27, 33)], 2)
    with a.ink() as d:                                     # lâmina dentada
        d.rect(10, 36, 44, 39)
        for i in range(8):
            x = 11 + i * 4
            d.poly([(x, 38.5), (x + 4, 38.5), (x + 3.4, 43)])
    return a.image()


def model(m, face, variant):
    G.trade_sign(m, emblem())
