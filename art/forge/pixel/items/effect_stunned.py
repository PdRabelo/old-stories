"""Atordoado. Ícone de efeito 36x36: a cabeça tombada, os olhos riscados e três estrelas âmbar girando em volta."""
from forge.pixel.core import Sprite, Canvas
from forge.pixel.items._mago import CORPO, fita

META = dict(name="Atordoado", name_en="Stunned", kind="effect", out="mob_effect/stunned.png",
            focus=(8, 11), silhouette="cabeca", desc="Ícone do efeito Atordoado (36x36; o jogo desenha em 18x18 de GUI).")

AMBAR = [(92, 48, 18), (150, 84, 26), (206, 132, 40), (240, 180, 72), (255, 224, 150)]      # o âmbar do Desequilibrado
PELE = CORPO[1:] + [(190, 198, 210)]
INK = (30, 32, 44)

# à mão: no tamanho do ícone, estrela feita por ângulo sai torta
GRANDE = """
.....###.....
.....###.....
....#####....
#############
.###########.
..#########..
...#######...
...#######...
..#########..
..####.####..
..##.....##..
"""
MEDIA = """
....#....
...###...
...###...
#########
.#######.
..#####..
..#####..
.###.###.
.#.....#.
"""
PEQUENA = """
...#...
...#...
#######
.#####.
..###..
.##.##.
.#...#.
"""


def _shape(c):
    cabeca = c.poly([(13.0, 18.4), (15.6, 15.4), (20.6, 14.6), (25.0, 16.6), (26.6, 21.0), (25.4, 26.0), (21.4, 29.4), (17.0, 28.8), (13.6, 24.6)])
    ombros = c.poly([(15.6, 27.0), (24.0, 26.6), (30.4, 30.0), (32.4, 34.4), (6.4, 34.4), (8.4, 30.6)])
    olhos = c.stencil("#.#..#.#\n.#....#.\n#.#..#.#", origin=(15, 20))
    estrelas = [c.stencil(PEQUENA, origin=(16, 2)), c.stencil(MEDIA, origin=(25, 5)), c.stencil(GRANDE, origin=(2, 6))]
    rastros = [fita(c, [(8.6, 5.6), (11.4, 3.6), (14.6, 3.2)], [0.9, 0.7, 0.3]), fita(c, [(24.4, 4.4), (26.6, 4.8), (28.4, 5.8)], [0.3, 0.6, 0.8]),
               fita(c, [(30.0, 15.2), (28.6, 17.2), (27.6, 18.4)], [0.9, 0.6, 0.3])]
    return cabeca, ombros, olhos, rastros, estrelas


def silhouettes():
    c = Canvas(36)
    cabeca, ombros, _, rastros, est = _shape(c)
    tudo = cabeca | ombros
    for m in rastros + est:
        tudo = tudo | m
    return {"cabeca": tudo, "so_estrelas": est[0] | est[1] | est[2]}


def build():
    s = Sprite("effect_stunned", size=36, color="free", focus=META["focus"], max_colors=20)
    c = s.c
    s.silhouette = silhouettes()["cabeca"]
    cabeca, ombros, olhos, rastros, est = _shape(c)
    for i, r in enumerate(rastros):
        s.part(f"rastro{i}", r, AMBAR[1:4], profile="flat", z=0, cast=False)
    s.part("ombros", ombros, PELE, profile="round", depth=1.0, z=1, sep="ink", bias=-0.2)
    s.part("cabeca", cabeca, PELE, profile="round", depth=1.4, z=2, sep="ink", bias=0.15)
    s.part("olhos", olhos, [INK], profile="flat", z=3, cast=False)
    for i, e in enumerate(est):
        p = s.part(f"estrela{i}", e, AMBAR[1:], profile="flat", z=5 + i, sep="ink", cast=False)
        p.mark(e - e.edge(), 1)
    return s
