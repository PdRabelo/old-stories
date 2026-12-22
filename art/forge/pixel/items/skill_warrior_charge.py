"""Investida (V3). Skill do Guerreiro: a greva de aço no meio da passada, poeira no calcanhar e riscos vermelhos atrás.
Conteúdo do ícone; a moldura "ferro" é outra camada."""
from forge.pixel.core import Sprite, Canvas
from forge.pixel.items._guerreiro import ACO, COURO, SANGUE, POEIRA

META = dict(name="Investida", name_en="Charge", kind="skill", frame="ferro", out="item/skill_warrior_charge.png",
            focus=(18, 20), silhouette="greva",
            desc="Ícone de skill (Guerreiro): greva de aço em passada, poeira e riscos atrás.")


def _shape(c):
    return dict(
        canela=c.poly([(15.4, 8.8), (22.6, 10.8), (18.6, 19.6), (11.8, 17.4)]),
        joelho=c.poly([(16.2, 4.6), (21.6, 4.6), (25.2, 8.2), (23.6, 11.8), (15.4, 9.6)]),
        pe=c.poly([(11.6, 16.6), (18.4, 18.4), (22.4, 21.0), (26.4, 23.4), (26.4, 25.6), (20.4, 25.6), (14.6, 23.4), (9.4, 21.4), (9.6, 18.4)]),
        poeira=[c.ellipse((13.0, 25.0), (2.4, 1.9)) | c.ellipse((8.8, 24.2), (2.9, 2.5)) | c.ellipse((5.6, 25.2), (1.6, 1.4)), c.ellipse((5.2, 20.6), (0.9, 0.9))],
        riscos=[c.taper((6.0, 7.0), (14.0, 7.0), 0.3, 0.8), c.taper((4.4, 11.4), (12.4, 11.4), 0.3, 0.9),
                c.taper((5.0, 15.8), (9.6, 15.8), 0.3, 0.8)])


def silhouettes():
    p = _shape(Canvas(32))
    m = p["canela"] | p["joelho"] | p["pe"]
    for o in p["poeira"] + p["riscos"]:
        m = m | o
    return {"greva": m}


def build():
    s = Sprite("skill_warrior_charge", size=32, color="free", focus=META["focus"], max_colors=26)
    c = s.c
    s.silhouette = silhouettes()["greva"]
    p = _shape(c)
    for i, r in enumerate(p["riscos"]):
        s.part(f"risco{i}", r, SANGUE, profile="flat", z=0, cast=False, bias=0.15, outer=None)
    for i, d in enumerate(p["poeira"]):
        s.part(f"poeira{i}", d, POEIRA, profile="round", depth=0.9, z=1, cast=False)
    s.part("pe", p["pe"], ACO, material="metal", band=0.42, z=2, sep="dark")
    for x in (14.5, 18.0, 21.5):                              # as lâminas do sapato de aço
        s.parts[-1].mark(c.path([(x + 0.8, 18), (x - 1.2, 25)], 0.45), -1.8)
    s.part("canela", p["canela"], ACO, material="metal", band=0.42, z=3, sep="dark")
    s.parts[-1].mark(c.path([(19.8, 10.5), (16.6, 18.0)], 0.5), 1.0)   # a quina da canela
    s.part("correia", c.path([(12.8, 13.6), (21.6, 16.0)], 0.7) & p["canela"], COURO, profile="flat", z=4, bias=0.1)
    s.part("joelho", p["joelho"], ACO, material="metal", band=0.42, z=4, sep="dark")
    return s
