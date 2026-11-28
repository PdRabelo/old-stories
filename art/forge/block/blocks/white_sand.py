"""Areia branca do Arquipélago: praia clara, grão fino e marcas de maré."""
from forge.block.core import Tile

META = dict(name="Areia branca", name_en="White sand", kind="cube_all", sound="sand",
            desc="Areia das ilhas do Arquipélago. Clara, de grão fino, com marola marcada.")


def build():
    t = Tile("white_sand")
    c = t.c
    # Dunas: ruído de período longo vira altura, e a altura vira luz.
    dunes = c.noise(period=8, seed=2, octaves=2) * 1.6 + c.noise(period=4, seed=5) * 0.5
    t.fill("defg", level=0.72, height=dunes, grain=0.18, seed=7)
    # Marola: faixas rasas na diagonal, bem suaves.
    ripple = c.where(c.noise(period=16, seed=9, octaves=1) > 0.56)
    t.mark(ripple, +0.5)
    # Grãos escuros (conchinha moída) e brilhos de quartzo.
    t.speckle(0.04, -1, seed=13)
    t.speckle(0.03, +1, seed=17)
    return {"all": t}
