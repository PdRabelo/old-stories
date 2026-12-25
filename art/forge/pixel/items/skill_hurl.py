"""Arremesso (V3). Skill do Guerreiro: a manopla aberta embaixo e o corpo que ela acabou de jogar, com o rastro vermelho.
Conteúdo do ícone; a moldura "ferro" é outra camada."""
from forge.pixel.core import Sprite, Canvas
from forge.pixel.items._guerreiro import ACO, POEIRA, SANGUE, fita, tudo

META = dict(name="Arremesso", name_en="Hurl", kind="skill", frame="ferro", out="item/skill_hurl.png",
            focus=(12, 20), silhouette="arremesso",
            desc="Ícone de skill (Guerreiro): manopla aberta e um corpo voando.")


def _shape(c):
    dedos = [((7.0, 20.4), (5.2, 15.4)), ((9.2, 19.6), (8.8, 13.8)), ((11.6, 20.0), (12.6, 14.8)), ((13.4, 21.4), (16.2, 17.6))]
    corpo = """
A....hhh...A
AA...hhh..AA
.AA..hhh.AA.
..AATTTTAA..
...ATTTTA...
....TTTT....
...TTTT.....
...TTTT.....
..LLLLLL....
.LLL..LLL...
LLL....LL...
LL.....LL..."""
    return dict(
        punho=c.poly([(5.6, 24.6), (12.6, 26.0), (12.0, 27.4), (6.4, 27.4), (4.4, 26)]),
        palma=c.poly([(6.0, 19.6), (13.0, 19.6), (14.6, 22.4), (12.6, 26.2), (5.6, 25.0)]),
        dedos=[c.taper(a, b, 1.3, 1.0, cap1=True) for a, b in dedos],
        polegar=c.taper((12.8, 24.6), (17.8, 23.6), 1.4, 1.0, cap1=True),
        corpo=[c.stencil(corpo, k, (15, 4)) for k in "ALTh"],
        rastro=[fita(c, [(19.6, 22.4), (22.6, 20.8), (24.6, 17.6)], [0.4, 1.0, 0.4]), fita(c, [(6.4, 11.6), (8.2, 8.6), (12.2, 6.8)], [0.4, 1.0, 0.4])])


def silhouettes():
    return {"arremesso": tudo(_shape(Canvas(32)))}


def build():
    s = Sprite("skill_hurl", size=32, color="free", focus=META["focus"], max_colors=26)
    c = s.c
    s.silhouette = silhouettes()["arremesso"]
    p = _shape(c)
    for i, r in enumerate(p["rastro"]):
        s.part(f"rastro{i}", r, SANGUE, profile="flat", z=0, cast=False, bias=0.15, outer=None)
    for i, (m, rampa) in enumerate(zip(p["corpo"], (POEIRA[1:], POEIRA[:3], POEIRA[1:], [(214, 184, 144), (236, 212, 178)]))):
        s.part(f"corpo{i}", m, rampa, profile="flat", z=1, cast=False, bias=0.1)
    s.part("palma", p["palma"], ACO, material="metal", band=0.4, z=3, bias=-0.15)
    for i, d in enumerate(p["dedos"]):
        s.part(f"dedo{i}", d, ACO, profile="round", depth=1.2, z=4, sep="dark", bias=0.12)
    s.part("polegar", p["polegar"], ACO, profile="round", depth=1.2, z=5, sep="dark", bias=0.1)
    s.part("punho", p["punho"], ACO, material="metal", band=0.42, z=6, sep="dark")
    return s
