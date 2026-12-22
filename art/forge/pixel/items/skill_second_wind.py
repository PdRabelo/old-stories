"""Segundo Fôlego (V3). Passiva do Guerreiro: a caveira do inimigo morto solta o fôlego âmbar, que sobe em espiral.
Conteúdo do ícone; a moldura "ferro" é outra camada."""
from forge.pixel.core import Sprite, Canvas
from forge.pixel.items._guerreiro import AMBAR, fita

META = dict(name="Segundo Fôlego", name_en="Second Wind", kind="skill", frame="ferro", out="item/skill_second_wind.png",
            focus=(12, 18), silhouette="caveira",
            desc="Ícone de skill (Guerreiro, passiva): caveira soltando o fôlego âmbar.")
OSSO = [(62, 48, 42), (112, 94, 78), (164, 146, 120), (208, 194, 166), (240, 232, 210)]
VAO = [(18, 10, 10), (40, 20, 16)]


def _shape(c):
    return dict(
        cranio=c.ellipse((11.8, 15.0), (7.0, 6.4)) | c.poly([(6.6, 16), (17.6, 16), (16.8, 21.4), (8.0, 21.4)]),
        dentes=c.poly([(8.6, 21), (16.6, 21), (16.0, 25.6), (9.4, 25.6)]),
        olhos=[c.ellipse((9.0, 17.0), (1.8, 1.9)), c.ellipse((14.8, 17.0), (1.8, 1.9))],
        nariz=c.poly([(11.9, 18.4), (13.0, 20.6), (10.8, 20.6)]),
        sopro=fita(c, [(15.6, 24.0), (19.4, 24.8), (23.6, 21.4), (23.0, 16.4), (22.4, 12.4), (25.0, 8.6), (23.4, 4.8)],
                   [0.8, 1.6, 2.3, 2.1, 1.9, 1.4, 0.4]),
        fio=fita(c, [(22.0, 14.0), (19.0, 10.0), (20.0, 6.6), (17.6, 5.0)], [1.3, 1.2, 0.9, 0.4]))


def silhouettes():
    p = _shape(Canvas(32))
    return {"caveira": p["cranio"] | p["dentes"] | p["sopro"] | p["fio"]}


def build():
    s = Sprite("skill_second_wind", size=32, color="free", focus=META["focus"], max_colors=24)
    c = s.c
    s.silhouette = silhouettes()["caveira"]
    p = _shape(c)
    s.part("dentes", p["dentes"], OSSO, profile="round", depth=0.9, z=0)
    for x in (10.5, 12.5, 14.5):
        s.parts[-1].mark(c.path([(x, 22), (x, 25)], 0.4), -2)
    s.part("cranio", p["cranio"], OSSO, profile="round", depth=1.5, z=1, sep="dark")
    for i, o in enumerate(p["olhos"]):
        s.part(f"olho{i}", o, VAO, profile="flat", z=2, cast=False)
    s.part("nariz", p["nariz"], VAO, profile="flat", z=2, cast=False)
    s.part("sopro", p["sopro"], AMBAR, profile="round", depth=1.0, z=3, cast=False, bias=0.12, outer=None)
    s.part("fio", p["fio"], AMBAR, profile="flat", z=3, cast=False, bias=0.0, outer=None)
    return s
