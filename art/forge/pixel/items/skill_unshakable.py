"""Inabalável (V3). Skill-chave do Guerreiro: o elmo de frente sobre os ombros, dois olhos em brasa no escuro e vapor dos lados.
Conteúdo do ícone; a moldura "ferro" é outra camada."""
from forge.pixel.core import Sprite, Canvas
from forge.pixel.items._guerreiro import BRASA, NEGRO, VAPOR, fita, tudo

META = dict(name="Inabalável", name_en="Unshakable", kind="skill", frame="ferro", out="item/skill_unshakable.png",
            focus=(15, 15), silhouette="elmo",
            desc="Ícone de skill (Guerreiro, chave): elmo de frente, olhos em brasa, vapor.")


def _shape(c):
    esq = lambda pts: [c.poly(pts), c.poly([(31 - x, y) for x, y in pts])]
    return dict(
        ombros=esq([(3.6, 27.4), (3.6, 23.6), (6.6, 20.6), (11, 20.6), (14, 23), (15.6, 27.4)]),
        elmo=c.ellipse((15.5, 12.4), (7.6, 7.6)) & c.rect(4, 4, 27, 13) | c.poly([(7.8, 12), (23.2, 12), (22.8, 20), (19.4, 25), (15.5, 26.2), (11.6, 25), (8.2, 20)]),
        vapor=[fita(c, [(6.0, 20.0), (4.8, 16.6), (6.8, 13.2), (5.0, 9.4), (6.4, 6.4)], [1.2, 1.7, 1.5, 1.2, 0.4]),
               fita(c, [(25.0, 20.0), (26.2, 17.0), (24.4, 13.6), (26.0, 10.4), (24.4, 7.0)], [1.2, 1.7, 1.5, 1.2, 0.4])])


def silhouettes():
    return {"elmo": tudo(_shape(Canvas(32)))}


def build():
    s = Sprite("skill_unshakable", size=32, color="free", focus=META["focus"], max_colors=24)
    c = s.c
    s.silhouette = silhouettes()["elmo"]
    p = _shape(c)
    VAO = [(8, 7, 9), (18, 14, 16)]
    for i, v in enumerate(p["vapor"]):
        s.part(f"vapor{i}", v, VAPOR, profile="round", depth=0.9, z=0, cast=False, outer=None)
    for i, o in enumerate(p["ombros"]):
        s.part(f"ombro{i}", o, NEGRO, material="metal", band=0.42, z=1, sep="dark")
    s.part("elmo", p["elmo"], NEGRO, material="metal", band=0.42, z=2, bias=0.12, sep="ink")
    s.part("vao", c.poly([(9.4, 12.6), (21.6, 12.6), (21.2, 16.6), (17.2, 17.4), (17.0, 24.6), (14.0, 24.6), (13.8, 17.4), (9.8, 16.6)]), VAO, profile="flat", z=3, cast=False)
    s.part("crista", c.rect(15, 4, 16, 14), NEGRO, material="metal", z=4, bias=0.3, sep="dark")
    for i, x in enumerate((11, 18)):
        s.part(f"lume{i}", c.rect(x - 1 + i, 14, x + 1 + i, 15) | c.rect(x, 14, x + 1, 15), BRASA[:2], profile="flat", z=5, cast=False, bias=0.0, outer=None)
        s.touch(c.rect(x, 14, x + 1, 14), BRASA[3])
    return s
