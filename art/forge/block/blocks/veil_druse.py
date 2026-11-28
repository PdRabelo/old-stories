"""Drusa do Véu (ponto de coleta, tamanho médio): quartzo do Véu em pontas de bisel, agarrado pela pedra.

Quarta versão (2026-11-28). As anteriores liam como foguete, mamadeira e palitos: eram dezenas de cristais finos,
em gomos, com ponta clara em degraus. Agora são poucos volumes grossos, um mestre claro e o bisel de um cubo a
45 graus (forge/block/druse.py). Os outros tamanhos são veil_druse_small, _large e _giant.
Tem colisão. Colhida, some e renasce em volta da âncora (node.py)."""
from forge.block.druse import collar, meta, prism

META = meta("Drusa do Véu", "Veil druse",
            "Cristais do Véu nascendo da rocha das cavernas. Coleta com picareta.",
            light=6, weights=(2, 2, 1), count=(2, 3), channel=40, xp=3, delay=(6000, 9000),
            faces=("floor", "wall", "ceiling"),
            min_level=15, chance=0.35, fragments=(2, 3))


def arrangements(m, stage, index):
    if index == 0:                                   # mestre em pé com satélites
        prism(m, "main", (0.4, 0.5, 0.4), 10.0, 5.0, master=True)
        prism(m, "l", (-2.6, 0.7, -0.5), 7.5, 3.5, 22.5)
        prism(m, "r", (3.1, 0.8, -1.1), 6.0, 3.0, -22.5)
        prism(m, "f", (-0.6, 0.6, -3.2), 4.0, 3.0, 22.5)
        prism(m, "b", (-1.8, 0.9, 3.2), 5.0, 2.5, 22.5, ax="x")
        collar(m, 5.6, 8, 3.0, 3, crest=0.8)
    elif index == 1:                                 # par de gêmeos abrindo em V
        prism(m, "main", (-1.6, 0.5, 0.8), 9.5, 4.5, 22.5, master=True)
        prism(m, "twin", (2.0, 0.7, 0.0), 9.0, 4.0, -22.5)
        prism(m, "mid", (0.4, 0.6, -2.8), 5.0, 3.0)
        prism(m, "b", (0.8, 0.9, 3.4), 5.5, 2.5, 22.5, ax="x")
        prism(m, "low", (-3.2, 0.8, -3.4), 3.5, 2.5, 45.0)
        collar(m, 5.7, 8, 2.8, 19, crest=0.5, side=0.1)
    else:                                            # cacho puxado para um lado
        prism(m, "main", (0.6, 0.5, 0.6), 10.0, 5.0, -22.5, master=True)
        prism(m, "up", (-2.8, 0.7, 1.2), 7.5, 3.5)
        prism(m, "low", (2.6, 0.8, -1.4), 7.0, 3.5, -45.0)
        prism(m, "f", (-0.8, 0.6, -3.0), 4.5, 3.0, -22.5)
        prism(m, "p", (-4.2, 0.9, -1.0), 3.0, 2.0, 22.5)
        collar(m, 5.7, 8, 2.8, 31, crest=0.55, side=1.5)
