"""Molhado (V3, lote D). Ícone de efeito 36x36 (o jogo desenha 18x18 de GUI: exato em escala 2 e 4).
Uma gota grande de água limpa, vidro com fundo escuro e reflexo, e duas gotinhas caindo. Sem moldura: o
HUD do jogo já desenha a caixa do efeito."""
from forge.pixel.core import Sprite, Canvas

META = dict(name="Molhado", name_en="Wet", kind="effect", out="mob_effect/wet.png",
            focus=(13, 19), silhouette="gota",
            desc="Ícone do efeito Molhado (36x36; o jogo desenha em 18x18 de GUI).")

AGUA = [(16, 34, 72), (28, 70, 128), (52, 124, 186), (116, 190, 230), (226, 246, 255)]


def _shape(c, kind="gota"):
    if kind == "gota":
        drop = c.ellipse((17.5, 22.5), (9.6, 9.2)) | c.poly([(17.5, 3.0), (26.4, 19.0), (8.6, 19.0)])
        small = c.ellipse((6.5, 9.5), (2.2, 2.6)) | c.ellipse((30.0, 29.0), (1.9, 2.2))
    else:                    # "duas": duas gotas médias, lado a lado
        drop = c.ellipse((13.0, 22.5), (7.2, 7.0)) | c.poly([(13.0, 7.0), (19.8, 20.0), (6.2, 20.0)])
        small = c.ellipse((25.5, 17.0), (5.0, 4.9)) | c.poly([(25.5, 6.5), (30.2, 15.5), (20.8, 15.5)])
    return drop, small


def silhouettes():
    c = Canvas(36)
    return {k: (lambda d, s: d | s)(*_shape(c, k)) for k in ("gota", "duas")}


def build():
    s = Sprite("effect_wet", size=36, color="free", focus=META["focus"], max_colors=20)
    c = s.c
    s.silhouette = silhouettes()[META["silhouette"]]
    drop, small = _shape(c, META["silhouette"])
    d = s.part("drop", drop, AGUA, material="glass", interior=0.42, rim=0.9, profile="round", depth=2.4, z=0)
    # profundidade: a barriga da gota é mais funda (mais escura) do lado oposto à luz
    d.mark(c.ellipse((21.5, 26.5), (4.5, 3.5)) & drop, -1)
    s.part("small", small, AGUA, material="glass", interior=0.55, rim=0.7, reflection=False, profile="round", z=1)
    # reflexo principal: arco claro no alto à esquerda da barriga, e um ponto de luz
    s.touch(c.at((11, 21), (11, 20), (12, 18), (12, 19), (13, 17), (12, 20), (13, 18)), (236, 250, 255))
    s.touch(c.at((14, 16), (11, 22)), (150, 208, 238))
    # luz refletida embaixo à direita (a água devolve a luz de dentro)
    s.touch(c.at((22, 29), (23, 28), (24, 27)), (96, 170, 214))
    return s
