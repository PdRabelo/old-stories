"""Salto Esmagador (V3). Skill do Guerreiro: as duas grevas caem juntas e o chão abre em estrela embaixo delas.
Conteúdo do ícone; a moldura "ferro" é outra camada."""
from forge.pixel.core import Sprite, Canvas
from forge.pixel.items._guerreiro import ACO, CHAO, FENDA, SANGUE, tudo

META = dict(name="Salto Esmagador", name_en="Crushing Leap", kind="skill", frame="ferro", out="item/skill_crushing_leap.png",
            focus=(15, 20), silhouette="grevas",
            desc="Ícone de skill (Guerreiro): duas grevas caindo sobre o chão em estrela.")


def _shape(c):
    esq = lambda pts: [c.poly(pts), c.poly([(31 - x, y) for x, y in pts])]
    return dict(
        chao=c.ellipse((15.5, 21.6), (11.9, 5.9)),
        pes=esq([(9.4, 12.0), (14.0, 12.0), (14.4, 15), (12.8, 18.6), (9.4, 18.6), (7.4, 16.2)]),
        canelas=esq([(9.0, 6), (14.4, 6), (13.8, 13.0), (9.6, 13.0)]),
        joelhos=esq([(8.2, 5.4), (10.0, 3.6), (13.4, 3.6), (14.8, 5.4), (13.8, 7.8), (11.6, 8.8), (9.2, 7.8)]),
        riscos=[c.rect(5, 7, 5, 14), c.rect(26, 7, 26, 14)])


def silhouettes():
    return {"grevas": tudo(_shape(Canvas(32)))}


def build():
    s = Sprite("skill_crushing_leap", size=32, color="free", focus=META["focus"], max_colors=28)
    c = s.c
    s.silhouette = silhouettes()["grevas"]
    p = _shape(c)
    s.part("chao", p["chao"], CHAO, profile="bevel", depth=0.8, z=0, bias=0.12)
    estrela = c.ellipse((15.5, 19.4), (5.4, 1.8))
    for x, y, r in ((3.2, 19.6, 1.0), (6.6, 25.4, 1.1), (15.5, 28.6, 1.7), (24.4, 25.4, 1.1), (27.8, 19.6, 1.0)):
        estrela = estrela | c.taper((15.5, 19.6), (x, y), r, 0.35, cap1=True)
    s.part("estrela", estrela & p["chao"], FENDA[:2], profile="flat", z=1, cast=False, outer=None)
    for i in (0, 1):
        s.part(f"risco{i}", p["riscos"][i], SANGUE, profile="flat", z=1, cast=False, bias=0.1, outer=None)
        s.part(f"pe{i}", p["pes"][i], ACO, material="metal", band=0.42, z=2, sep="ink")
        for y in (13, 16):
            s.parts[-1].mark(c.rect(4, y, 27, y), -1.6)
        s.part(f"canela{i}", p["canelas"][i], ACO, material="metal", band=0.42, z=3, sep="dark")
        s.part(f"correia{i}", c.rect(4, 10, 27, 10) & p["canelas"][i], SANGUE[:3], profile="flat", z=4, cast=False)
        s.part(f"joelho{i}", p["joelhos"][i], ACO, material="metal", band=0.42, z=5, sep="dark")
    return s
