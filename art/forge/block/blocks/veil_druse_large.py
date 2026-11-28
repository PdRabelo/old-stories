"""Drusa grande do Véu: bate na cintura e passa um pouco do bloco (forge/block/druse.py). Chão e parede."""
from forge.block.druse import collar, meta, prism

META = meta("Drusa grande do Véu", "Large veil druse",
            "Um cacho alto de cristais do Véu. Coleta com picareta, e leva tempo.",
            light=9, weights=(1, 1), count=(5, 7), channel=80, xp=6, delay=(14400, 21600),
            faces=("floor", "wall"), big=True,
            min_level=20, chance=0.3, fragments=(4, 6))


def arrangements(m, stage, index):
    if index == 0:                                   # mestre em pé
        prism(m, "main", (0.5, 0.5, 1.0), 17.0, 7.5, master=True, light=10)
        prism(m, "twin", (-4.0, 0.8, 2.8), 12.0, 5.0, 22.5)
        prism(m, "r", (4.6, 1.0, -0.6), 11.0, 5.0, -22.5)
        prism(m, "f", (-1.4, 0.7, -4.6), 7.0, 4.5, 22.5)
        prism(m, "b", (3.0, 1.1, 5.0), 8.0, 3.5, 22.5, ax="x")
        prism(m, "fl", (-6.0, 1.2, -3.4), 5.0, 3.0, 45.0)
        prism(m, "p1", (4.8, 0.9, -5.2), 3.5, 2.5, -22.5)
        collar(m, 8.4, 11, 4.4, 5)
    else:                                            # duas torres, uma deitando para fora
        prism(m, "main", (-2.6, 0.5, 1.4), 16.0, 7.0, 0.0, master=True, light=10)
        prism(m, "tower", (3.4, 0.8, 0.4), 14.0, 6.0, -22.5)
        prism(m, "fall", (-4.6, 1.1, -1.8), 10.0, 4.5, 45.0)
        prism(m, "f", (0.6, 0.7, -4.4), 8.0, 4.0, -22.5)
        prism(m, "b", (-1.0, 1.0, 5.6), 9.0, 4.0, 22.5, ax="x")
        prism(m, "low", (5.4, 1.2, -3.8), 5.0, 3.5, -45.0)
        prism(m, "p1", (-3.8, 0.9, -5.8), 3.5, 2.5)
        collar(m, 8.6, 11, 4.4, 77, side=-0.5)
