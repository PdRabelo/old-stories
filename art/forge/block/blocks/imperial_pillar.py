"""Coluna imperial: caneluras verticais na lateral, topo com anéis e um olho de cristal."""
from forge.block.core import Tile

META = dict(name="Coluna imperial", name_en="Imperial pillar", kind="cube_column", sound="stone",
            desc="Coluna das ruínas do Império. Lateral canelada; topo com o olho de cristal gasto.")


def build():
    side = Tile("imperial_pillar_side")
    c = side.c
    flutes, _ = c.bands(width=4, axis="x")
    # Canelura: cada faixa clara à esquerda e escura à direita (luz vem da esquerda).
    side.patches(flutes, "hijk", level=0.75, bevel=1.0, tone=0.12, grain=0.0, seed=5, inner=0.45)
    # Dois anéis de amarração, como os aros de pedra das colunas imperiais.
    for y in (1, 14):
        side.mark(c.rect(0, y, 15, y), +1)
        side.mark(c.rect(0, y + 1, 15, y + 1), -1)
    side.speckle(0.04, -1, seed=9)

    end = Tile("imperial_pillar_end")
    e = end.c
    end.fill("hijk", level=1.5, grain=0.12, seed=3)
    disc = e.ellipse((7.5, 7.5), 7.2)
    end.blob(disc, "hijk", level=0.62, profile="bevel", depth=1.4, relief=0.9)
    ring = e.ellipse((7.5, 7.5), 5.0) - e.ellipse((7.5, 7.5), 4.0)
    end.mark(ring, -1)
    eye = e.ellipse((7.5, 7.5), 2.4)
    end.blob(eye, "tuvw", level=0.5, profile="round", depth=1.8, relief=1.2, shine=("w", 1))
    end.mark(e.ellipse((7.5, 7.5), 2.9) - eye, "h")
    return {"side": side, "end": end}
