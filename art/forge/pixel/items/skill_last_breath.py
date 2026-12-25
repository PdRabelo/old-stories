"""Último Suspiro (V3). Skill-chave do Guerreiro: o elmo preto e rachado, um olho roxo aceso e o manto de sombra subindo atrás.
Conteúdo do ícone; a moldura "ferro" é outra camada."""
from forge.pixel.core import Sprite, Canvas
from forge.pixel.items._guerreiro import ACO_FRIO, BREU, ROXO, fita, gira, tudo

META = dict(name="Último Suspiro", name_en="Last Breath", kind="skill", frame="ferro", out="item/skill_last_breath.png",
            focus=(12, 17), silhouette="rachado",
            desc="Ícone de skill (Guerreiro, chave): elmo preto rachado, um olho roxo aceso, manto de sombra atrás.")


def _shape(c):
    g = lambda *pts: c.poly(gira(pts, -8, (15.5, 17)))
    elmo = g((8.6, 9.8), (11.6, 8.0), (19.6, 8.0), (22.6, 9.8), (23.2, 16), (22, 24.6), (15.5, 27.4), (9, 24.6), (7.8, 16))
    rombo = g((18.4, 5), (19.0, 9.6), (17.6, 11.4), (20.0, 13.0), (22.0, 11.4), (27, 13), (27, 5))
    manto = c.poly([(4, 27.4), (4, 14), (5.4, 9.4), (4.8, 5.0), (8.4, 7.8), (11.0, 3.8), (13.6, 7.0), (17.4, 3.6), (19.2, 7.0), (23.6, 4.2), (23.4, 8.4), (27.4, 9.0), (26.0, 14), (27.4, 19), (27.4, 27.4)])
    return dict(manto=manto, elmo=elmo - rombo)


def silhouettes():
    return {"rachado": tudo(_shape(Canvas(32)))}


def build():
    s = Sprite("skill_last_breath", size=32, color="free", focus=META["focus"], max_colors=24)
    c = s.c
    s.silhouette = silhouettes()["rachado"]
    p = _shape(c)
    g = lambda *pts: c.poly(gira(pts, -8, (15.5, 17)))
    esq = g((0, 0), (15.5, 0), (15.5, 32), (0, 32))
    m = p["manto"]
    s.part("manto", m, ROXO, profile="flat", z=0, cast=False, bias=0.2, outer=None)
    s.part("manto_dentro", m & m.shift(1, 1) & m.shift(-1, 1) & m.shift(0, 2), BREU, profile="flat", z=1, cast=False, outer=None)
    s.part("dobras", fita(c, [(6.0, 26), (6.4, 18), (8.6, 10.4)], [0.7, 0.9, 0.4]) | fita(c, [(25.4, 26), (25.0, 19), (23.0, 11.0)], [0.7, 0.9, 0.4]), ROXO[:2], profile="flat", z=2, cast=False, outer=None)
    s.part("elmo", p["elmo"], ACO_FRIO, z=3, sep="ink", bias=-0.22, facets=[(esq, (-0.55, -0.25, 1.0)), (~esq, (0.05, 0.0, 1.0))])
    el = s.parts[-1]
    el.mark(p["elmo"].edge() & esq, 1.4)                         # a luz fria segura a silhueta
    el.mark(g((14.6, 6), (16.4, 6), (16.4, 28), (14.6, 28)), 1.5)
    el.mark(g((6, 7), (26, 7), (26, 10.0), (6, 10.0)), 0.8)
    s.part("borda", p["elmo"].edge() & ~esq, ROXO[1:3], profile="flat", z=4, cast=False, bias=0.1, outer=None)
    s.part("fresta", g((9.2, 14.6), (14.4, 14.6), (14.4, 18.0), (9.2, 18.0)) | g((16.8, 14.6), (22.0, 14.6), (22.0, 18.0), (16.8, 18.0)), BREU, profile="flat", z=5, cast=False)
    for x in (10.2, 12.6, 18.6, 21.0):
        for y in (20.6, 23.2):
            s.part(f"respiro{x}{y}", g((x - .6, y - .6), (x + .7, y - .6), (x + .7, y + .8), (x - .6, y + .8)), BREU, profile="flat", z=5, cast=False)
    racha = fita(c, gira([(18.4, 10.6), (17.4, 13.6), (19.2, 17.0), (16.8, 20.0), (18.4, 23.0), (17.0, 26.6)], -8, (15.5, 17)), [1.5, 1.1, 1.0, 0.8, 0.7, 0.5])
    s.part("racha", racha & p["elmo"], BREU, profile="flat", z=6, cast=False)
    x, y = [round(k) for k in gira([(11.6, 16.4)], -8, (15.5, 17))[0]]
    s.part("lume", c.ellipse((x + .5, y), (2.6, 1.6)), ROXO[2:], profile="flat", z=7, cast=False, bias=0.2, outer=None)
    s.touch(c.rect(x, y, x + 1, y), (206, 132, 255))
    return s
