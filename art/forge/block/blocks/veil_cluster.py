"""Cacho de cristal do Véu: cresce no chão e nas paredes das cavernas de cristal, e acende."""
from forge.pixel.core import Sprite

META = dict(name="Cacho do Véu", name_en="Veil cluster", kind="cluster", sound="crystal", light=7,
            desc="Cristais do Véu nascendo da rocha. Luz fria; marca as cavernas de cristal.")


def build():
    s = Sprite("veil_cluster")
    c = s.c
    # Pedrinha de base: dá chão para os cristais e evita a planta flutuando.
    base = c.poly([(2.5, 15.4), (3.5, 13.2), (7.5, 12.4), (12.0, 13.0), (13.5, 15.4)])
    s.part("base", base, "hij", profile="bevel", depth=1.2)
    # Três cristais: um alto no meio, um médio inclinado e um baixo. Cada um com face clara e escura.
    shards = (((7.5, 1.0), (5.2, 13.0), (9.8, 13.0)),
              ((12.6, 5.0), (10.4, 13.2), (14.2, 12.6)),
              ((3.2, 7.5), (1.8, 13.4), (5.4, 13.2)))
    for tip, left, right in shards:
        shard = c.poly([tip, right, ((left[0] + right[0]) / 2, right[1] + 0.6), left])
        mid = ((left[0] + right[0]) / 2, (left[1] + right[1]) / 2)
        lit = c.halfplane(tip, mid)
        s.part("shard", shard, "tuvw",
               facets=[(~lit, (-0.9, -0.4, 1.0)), (lit, (0.7, 0.5, 1.0))],
               shine=("z", 1, (tip[0], tip[1] + 2)), sep="dark")
    return {"plant": s}
