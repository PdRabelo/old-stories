from forge.pixel.core import Sprite

META = dict(name="Cristal do Véu bruto", name_en="Raw Veil Crystal", kind="item", out="item/veil_crystal_ore.png",
            desc="Lasca de rocha com cristais do Véu ainda presos. Precisa ser lapidado.")


def build():
    s = Sprite("veil_crystal_ore")
    c = s.c
    rock = c.poly([(1.5, 10.5), (3.5, 8), (7, 8.5), (11.5, 8), (14.5, 10.5), (13, 14.4), (3, 14.4)])
    top = c.poly([(1, 10.6), (3.5, 7.5), (7, 8.0), (11.5, 7.5), (15, 10.6), (8, 11.5)])
    left = c.halfplane((7.5, 10), (7.5, 16))
    s.part("rock", rock, "hij", facets=[(top, (-0.3, -1.0, 0.9)), (left - top, (-0.8, 0.3, 1.0)),
                                        (~left - top, (0.8, 0.6, 1.0))])
    # cristais largos saindo da rocha, uma face acesa e uma na sombra cada
    shards = (((6.0, 0.4), (2.8, 10.0), (8.6, 10.4)),
              ((11.8, 3.0), (8.8, 10.4), (13.4, 10.6)))
    for tip, base_l, base_r in shards:
        shard = c.poly([tip, base_r, base_l])
        mid = ((base_l[0] + base_r[0]) / 2, (base_l[1] + base_r[1]) / 2)
        lit = c.halfplane(tip, mid)
        s.part("shard", shard, "uvw", facets=[(~lit, (-0.8, -0.5, 1.0)), (lit, (0.7, 0.4, 1.0))],
               shine=("z", 1, (tip[0] - 0.6, tip[1] + 2.5)), sep="dark")
    return s
