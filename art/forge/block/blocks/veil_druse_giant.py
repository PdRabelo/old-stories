"""Drusa colossal do Véu: quase dois blocos de altura e cerca de 2,5 de largura; só no chão. Desenho próprio:
torres, cristais caídos, paredões de pedra e brotos nascendo deles (forge/block/druse.py)."""
from forge.block.druse import collar, crag, meta, prism

META = meta("Drusa colossal do Véu", "Colossal veil druse",
            "Uma colina de cristal do Véu. Colher leva tempo; cuidado com o que ronda por perto.",
            light=12, weights=(1, 1), count=(12, 16), channel=160, xp=15, delay=(36000, 54000),
            faces=("floor",), big=True, texture=256,
            min_level=30, chance=0.25, fragments=(8, 12))


def arrangements(m, stage, index):
    if index == 0:                                   # a coroa: mestre central e torres em volta
        prism(m, "main", (0.0, 1.5, 1.0), 25.5, 10.5, master=True, light=11)
        prism(m, "twin", (-5.5, 2.0, 6.0), 21.0, 7.5, 22.5, light=10)
        prism(m, "twin2", (8.0, 2.2, 6.5), 18.0, 6.0, light=10)
        prism(m, "r", (9.5, 2.4, -2.0), 15.0, 6.5, -45.0, light=10)
        prism(m, "f", (-3.0, 1.8, -7.2), 10.0, 6.0, 22.5)
        prism(m, "fall", (-9.0, 2.6, -3.0), 13.0, 5.0, 45.0)
        prism(m, "low", (4.0, 1.6, -9.0), 6.0, 4.5, -22.5)
        crag(m, "cragA", 13.0, 6.0, 9.0, 9.0, (7.0, 5.0, 4.0, 3.0))
        crag(m, "cragB", -15.0, 3.0, 8.0, 9.0, (6.0, 4.0, 3.0))
        prism(m, "p1", (-14.0, 11.5, 3.0), 5.0, 3.0, 45.0)          # brota do paredão
        prism(m, "p2", (14.0, 0.8, -9.0), 6.0, 3.5, -22.5)
        prism(m, "p3", (-8.0, 0.9, -13.0), 4.0, 3.0, 22.5)
        prism(m, "p4", (17.0, 0.7, 3.0), 4.0, 2.5, -22.5)
        collar(m, 7.0, 7, 6.0, 9, crest=0.8)
        collar(m, 15.5, 14, 5.0, 21, crest=1.1)
    else:                                            # a vaga: tudo sobe inclinado de um paredão
        prism(m, "main", (2.0, 1.5, 1.0), 25.0, 10.0, 22.5, master=True, light=11)
        prism(m, "tall", (9.5, 2.0, 5.0), 22.0, 8.0, light=10)
        prism(m, "lean", (-4.0, 2.2, 4.5), 18.0, 6.5, 45.0, light=10)
        prism(m, "mid", (4.0, 2.4, -6.0), 14.0, 6.5, 22.5)
        prism(m, "r", (13.0, 2.6, -2.0), 12.0, 5.0, -22.5)
        prism(m, "f", (-6.0, 1.8, -6.5), 11.0, 5.0, 45.0)
        prism(m, "low", (-1.5, 1.6, -11.0), 6.0, 4.0, 22.5)
        prism(m, "back", (-1.0, 2.0, 10.0), 15.0, 5.5, 22.5, ax="x")
        crag(m, "cragA", 17.0, 3.0, 10.0, 11.0, (8.0, 6.0, 5.0, 4.0))
        crag(m, "cragB", -13.0, 10.0, 8.0, 8.0, (5.0, 3.0))
        prism(m, "p1", (18.5, 17.0, 2.0), 5.0, 3.0, -45.0)
        prism(m, "p2", (-14.0, 0.8, -4.0), 5.5, 3.5, 22.5)
        prism(m, "p3", (9.0, 0.9, -12.5), 4.5, 3.0, -22.5)
        collar(m, 7.0, 7, 6.0, 63, crest=0.8, side=-0.2)
        collar(m, 15.0, 14, 5.0, 87, crest=1.0, side=-0.2)
