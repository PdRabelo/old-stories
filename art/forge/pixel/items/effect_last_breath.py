"""Último Suspiro (V3). Ícone de efeito 36x36: o elmo preto rachado, de frente, com um olho roxo aceso.
O mesmo desenho do ícone da skill, mais simples, para ler em 18x18 de GUI."""
from forge.pixel.core import Sprite, Canvas
from forge.pixel.items._guerreiro import ACO_FRIO, BREU, ROXO

META = dict(name="Último Suspiro", name_en="Last Breath", kind="effect", out="mob_effect/last_breath.png",
            focus=(12, 17), silhouette="elmo", desc="Ícone do efeito Último Suspiro (36x36; o jogo desenha em 18x18 de GUI).")


def _shape(c):
    elmo = c.poly([(5, 8), (10, 3), (26, 3), (31, 8), (31, 24), (25, 31), (18, 33.4), (11, 31), (5, 24)]) - c.poly([(22, 0), (21, 7), (24, 10), (27, 7), (34, 9), (34, 0)])
    return dict(elmo=elmo, borda=elmo.grow(), tudo=elmo.grow())


def silhouettes():
    return {"elmo": _shape(Canvas(36))["tudo"]}


def build():
    s = Sprite("effect_last_breath", size=36, color="free", focus=META["focus"], max_colors=18)
    c = s.c
    s.silhouette = silhouettes()["elmo"]
    p = _shape(c)
    esq = c.rect(0, 0, 17, 35)
    s.part("borda", p["borda"], ROXO, profile="flat", z=0, cast=False, bias=0.2)
    s.part("elmo", p["elmo"], ACO_FRIO, z=1, bias=-0.3, cast=False, facets=[(esq, (-0.55, -0.25, 1.0)), (~esq, (0.05, 0.0, 1.0))])
    s.parts[-1].mark(p["elmo"].edge() & esq, 1.4)
    s.parts[-1].mark(c.rect(17, 3, 18, 33), 1.4)
    s.part("fresta", c.rect(8, 14, 15, 19) | c.rect(20, 14, 28, 19), BREU, profile="flat", z=2, cast=False)
    s.part("respiro", c.rect(9, 23, 10, 26) | c.rect(13, 23, 14, 26) | c.rect(25, 23, 26, 26), BREU, profile="flat", z=2, cast=False)
    s.part("racha", c.path([(23, 9), (21, 14), (24, 18), (20.6, 23), (22.6, 27), (21, 31)], 1.3) & p["elmo"], BREU, profile="flat", z=3, cast=False)
    s.part("lume", c.ellipse((11.5, 16.5), (3.6, 2.4)), ROXO[2:], profile="flat", z=4, cast=False, bias=0.2, outer=None)
    s.touch(c.rect(10, 16, 13, 17), (206, 132, 255))
    return s
