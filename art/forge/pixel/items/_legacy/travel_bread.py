from forge.pixel.core import Sprite

META = dict(name="Pão de viagem", kind="item", out="item/travel_bread.png",
            desc="Massa dura assada duas vezes. Aguenta semanas na mochila.")


def build():
    s = Sprite("travel_bread")
    c = s.c
    loaf = c.ellipse((7.5, 8.5), (6.6, 4.4))
    # topo arredondado e base achatada, levemente inclinado para dar volume
    s.part("loaf", loaf, "bcde", profile="bevel", depth=1.4, shine=("f", 2, (4, 6)))
    p = s.parts[-1]
    p.mark(c.rect(0, 12, 15, 15) & loaf, -1)            # base na sombra
    for x0 in (3.6, 7.1, 10.6):                         # três cortes na casca
        cut = c.capsule((x0, 9.4), (x0 + 1.4, 7.0), 0.4)
        p.mark(cut, "b")
        p.mark(cut.shift(1, 0) - cut, "e")             # borda iluminada do corte
    return s
