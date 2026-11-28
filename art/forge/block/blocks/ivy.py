"""Hera (lote C2, caso de teste do `climber`): folhas pequenas em dois verdes com o caule visível, subindo pela
parede; não cresce. Os caules entram e saem pelas quatro bordas, então a hera emenda entre blocos.

Receita (RECEITAS.md, "trepadeira"): o caule escuro desenha o caminho e é o que lê de longe; as folhas em dois
verdes (claro em cima, escuro embaixo de cada folha) dão volume; deixar ~40% da parede aparecendo.
"""
from forge.pixel.core import Sprite

META = dict(name="Hera", name_en="Ivy", kind="climber", sound="grass",
            desc="Hera de folhas pequenas, presa às paredes. Não cresce.")

STEMS = [[(5, -1), (4, 3), (6, 6), (5, 10), (7, 13), (6, 16)],          # caule principal (passa a borda)
         [(5, 10), (9, 11), (12, 9), (16, 8)],                            # galho para a direita (sai na borda)
         [(-1, 8), (2, 6), (4, 3)],                                       # entra pela esquerda
         [(12, 9), (13, 13), (11, 16)],
         [(11, -1), (12, 2), (10, 5), (12, 9)]]
LEAVES = [(3, 1), (7, 4), (3, 6), (8, 8), (4, 11), (10, 10), (13, 7), (14, 12), (9, 14), (1, 8), (12, 3), (6, 15),
          (10, 1), (15, 9)]


def build():
    s = Sprite("ivy", size=16, color="free", outline=False, max_colors=8)
    c = s.c
    stem = c.empty()
    for path in STEMS:
        stem = stem | c.path(path, 0.45)
    s.part("stem", stem, [(34, 30, 20), (58, 50, 30), (84, 74, 44)], material="plain", profile="flat")
    leaf_ramp = [(20, 44, 22), (34, 70, 32), (56, 102, 44), (92, 140, 64), (128, 170, 84)]
    leaves = c.empty()
    for i, (x, y) in enumerate(LEAVES):
        r = (1.3, 1.0) if i % 3 else (1.6, 1.2)
        leaves = leaves | c.ellipse((x, y), r)
    s.part("leaves", leaves, leaf_ramp, material="plain", profile="round", depth=1.2)
    return {"plant": s}
