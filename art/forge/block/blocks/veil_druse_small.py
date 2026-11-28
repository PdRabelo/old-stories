"""Broto de drusa do Véu: o menor da família (forge/block/druse.py). Três cristais entre pedrinhas."""
from forge.block.druse import collar, meta, prism

META = meta("Broto de drusa do Véu", "Small veil druse", "Um broto de cristal do Véu. Coleta com picareta.",
            light=4, weights=(1, 1, 1), count=1, channel=30, xp=1, delay=(3600, 6000),
            faces=("floor", "wall", "ceiling"), texture=64,
            min_level=10, chance=0.4, fragments=1)


def _p(m, name, base, h, w, tilt=0.0, **kw):
    prism(m, name, base, h, w, tilt, light=7, **kw)


def arrangements(m, stage, index):
    if index == 0:                                   # mestre em pé
        _p(m, "main", (0.2, 0.3, 0.2), 5.0, 3.0, master=True)
        _p(m, "l", (-1.8, 0.4, -0.6), 3.5, 2.0, 22.5)
        _p(m, "r", (1.9, 0.5, -1.0), 2.5, 2.0, -22.5)
        collar(m, 3.4, 6, 1.9, 11, crest=0.35)
    elif index == 1:                                 # gêmeos que se abrem
        _p(m, "main", (-0.8, 0.3, 0.5), 4.5, 3.0, 22.5, master=True)
        _p(m, "twin", (1.2, 0.4, 0.0), 4.0, 2.5, -22.5)
        _p(m, "p", (0.4, 0.5, -2.2), 2.0, 1.5)
        collar(m, 3.5, 6, 1.8, 41, crest=0.35, side=-0.5)
    else:                                            # puxado para um lado
        _p(m, "main", (1.0, 0.3, 0.3), 4.5, 3.0, -22.5, master=True)
        _p(m, "low", (1.8, 0.4, -1.2), 3.0, 2.0, -45.0)
        _p(m, "up", (-1.2, 0.5, 0.6), 3.0, 2.0)
        collar(m, 3.5, 6, 1.8, 57, crest=0.35, side=0.9)
