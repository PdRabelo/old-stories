"""Restauração. Ícone de efeito 36x36: um coração de vidro que enche de baixo para cima, o líquido inclinado e três gotas chegando.
É o efeito da poção de cura: a vida volta aos poucos, não na hora."""
from forge.pixel.core import Sprite, Canvas, Mask

META = dict(name="Restauração", name_en="Mending", kind="effect", out="mob_effect/mending.png",
            focus=(17, 20), silhouette="coracao", desc="Ícone do efeito Restauração (36x36; o jogo desenha em 18x18 de GUI).")

VIDRO = [(40, 16, 24), (66, 28, 38), (92, 44, 54), (124, 68, 78)]
CHEIO = [(96, 12, 24), (156, 22, 36), (206, 44, 52), (238, 92, 84), (255, 172, 146)]
BRILHO = (255, 236, 222)


def _shape(c):
    alto = c.ellipse((11.6, 13.4), 7.0) | c.ellipse((23.4, 13.4), 7.0)
    baixo = c.poly([(5.0, 15.4), (17.5, 10.0), (30.0, 15.4), (17.5, 32.4)])
    coracao = alto | baixo
    nivel = c.poly([(-2, 18.6), (9, 17.2), (17, 19.4), (26, 16.0), (38, 17.4), (38, 40), (-2, 40)])
    gotas = [c.poly([(17.4, 1.2), (19.6, 5.0), (17.4, 7.2), (15.2, 5.0)]), c.poly([(29.6, 2.8), (31.0, 5.2), (29.6, 6.6), (28.2, 5.2)])]
    return coracao, coracao & nivel, gotas


def silhouettes():
    coracao, _, gotas = _shape(Canvas(36))
    return {"coracao": coracao | gotas[0] | gotas[1]}


def build():
    s = Sprite("effect_mending", size=36, color="free", focus=META["focus"], max_colors=20)
    c = s.c
    s.silhouette = silhouettes()["coracao"]
    coracao, cheio, gotas = _shape(c)
    v = s.part("vidro", coracao, VIDRO, profile="round", depth=1.2, z=1)
    v.mark(c.path([(8.0, 13.6), (9.4, 10.0), (12.0, 8.6)], 0.7), (196, 148, 150))              # o reflexo do vidro
    dentro = cheio & (coracao - coracao.edge())
    p = s.part("liquido", dentro, CHEIO, profile="round", depth=1.4, z=2, cast=False, bias=0.1)
    superficie = dentro - dentro.shift(0, 1)
    p.mark(superficie, CHEIO[4])
    for q in ((13.0, 24.0), (20.6, 22.0), (17.6, 27.6)):
        p.mark(c.ellipse(q, 0.8), CHEIO[4])
    for i, g in enumerate(gotas):
        s.part(f"gota{i}", g, CHEIO[1:], profile="round", z=3, cast=False, bias=0.3)
    return s
