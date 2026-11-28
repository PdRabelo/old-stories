"""Mesa de molde: bloco de profissão do ferreiro. Chapa de ferro com a cavidade de uma lâmina."""
from forge.block.core import Tile

META = dict(name="Mesa de molde", name_en="Mold table", kind="cube_bottom_top", sound="metal",
            desc="Bancada de ferreiro: tampo de ferro com o molde de uma lâmina, corpo de madeira.")


def build():
    top = Tile("mold_table_top")
    c = top.c
    top.fill("hijk", level=1.9, grain=0.18, seed=3)
    # Chapa: borda rebaixada e miolo levantado.
    plate = c.rect(1, 1, 14, 14)
    top.blob(plate, "hijk", level=0.58, profile="bevel", depth=1.6, relief=1.0)
    # Cavidade da lâmina (molde), na diagonal, com a boca clara e o fundo escuro.
    blade = c.capsule((4.0, 11.5), (11.0, 4.5), 1.1)
    guard = c.capsule((3.0, 9.0), (5.5, 12.0), 0.7)
    mold = blade | guard
    top.mark(mold, -2)
    top.mark(c.capsule((4.4, 11.1), (10.6, 4.9), 0.4), -3)
    # Rebites nos quatro cantos.
    for x, y in ((2, 2), (13, 2), (2, 13), (13, 13)):
        top.mark(c.ellipse((x, y), 0.9), "k")
        top.mark(c.at((x + 1, y + 1)), "h")

    side = Tile("mold_table_side")
    s = side.c
    labels, _ = s.planks(height=8, seed=2, cuts=1)
    side.patches(labels, "abc", level=1.3, bevel=0.7, tone=0.3, seed=4, gap="a", inner=0.3)
    # Cinta de ferro no alto (embaixo do tampo) e pés reforçados.
    band = s.rect(0, 0, 15, 2)
    side.blob(band, "hijk", level=0.6, profile="bevel", depth=1.2, relief=0.8)
    side.mark(s.rect(0, 3, 15, 3), -1)
    for x in (2, 13):
        side.mark(s.ellipse((x, 1), 0.9), "k")
    # Ferramenta pendurada: um prego com um elo.
    side.mark(s.capsule((12.0, 6.0), (12.0, 10.0), 0.5), "i")
    side.mark(s.ellipse((12.0, 11.0), 1.1), "j")
    side.mark(s.ellipse((12.0, 11.0), 0.4), "a")

    bottom = Tile("mold_table_bottom")
    b = bottom.c
    labels, _ = b.planks(height=8, seed=6, cuts=1)
    bottom.patches(labels, "abc", level=0.9, bevel=0.6, tone=0.3, seed=8, gap="a", inner=0.2)
    return {"top": top, "side": side, "bottom": bottom}
