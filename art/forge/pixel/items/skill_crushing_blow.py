"""Golpe Esmagador (V3). Skill do Guerreiro: a manopla fechada cai e o chão racha embaixo dela.
Conteúdo do ícone; a moldura "ferro" é outra camada."""
from forge.pixel.core import Sprite, Canvas
from forge.pixel.items._guerreiro import ACO, SANGUE, POEIRA

META = dict(name="Golpe Esmagador", name_en="Crushing Blow", kind="skill", frame="ferro", out="item/skill_crushing_blow.png",
            focus=(15, 19), silhouette="manopla",
            desc="Ícone de skill (Guerreiro): manopla de aço esmagando o chão rachado.")
CHAO = [(52, 40, 34), (92, 72, 56), (134, 108, 82), (176, 146, 112)]
FENDA = [(14, 8, 10), (30, 14, 14), (70, 18, 16)]


def _shape(c):
    dedos = [c.rect(9 + 4 * i, 14, 11 + 4 * i, 19 - (i == 3)) for i in range(4)]
    return dict(
        punho=c.poly([(9.4, 4), (21.6, 4), (19.8, 9.6), (11.6, 9.6)]),
        mao=c.poly([(10.6, 9), (21.0, 9), (24.0, 12), (24.0, 17), (21.8, 19.4), (9.6, 19.4), (7.8, 17), (7.8, 12)]),
        dedos=dedos,
        polegar=c.poly([(6.4, 11.6), (9.4, 10.6), (10.6, 14.4), (9.0, 17.4), (6.4, 16.2)]),
        chao=c.poly([(4.6, 21.6), (10, 20.2), (15.5, 22.0), (21.5, 20.0), (26.6, 21.6), (26.6, 23.4), (23.8, 26.4), (7.6, 26.4), (4.6, 23.4)]),
        lascas=[c.poly([(4.8, 18.8), (6.6, 16.8), (7.2, 19.4)]), c.poly([(25.2, 15.6), (27.0, 17.4), (25.0, 18.8)]),
                c.poly([(4.8, 12.0), (5.8, 13.2), (4.6, 14.2)]), c.poly([(26.0, 10.8), (27.2, 12.0), (26.0, 12.8)])])


def silhouettes():
    p = _shape(Canvas(32))
    m = p["punho"] | p["mao"] | p["polegar"] | p["chao"]
    for o in p["lascas"]:
        m = m | o
    return {"manopla": m}


def build():
    s = Sprite("skill_crushing_blow", size=32, color="free", focus=META["focus"], max_colors=28)
    c = s.c
    s.silhouette = silhouettes()["manopla"]
    p = _shape(c)
    s.part("chao", p["chao"], CHAO, material="stone", clusters=0.2, profile="bevel", depth=1.0, z=0)
    fenda = (c.path([(15.5, 20.5), (14.6, 23.0), (16.4, 26.4)], 0.75) | c.path([(12, 20.5), (9.4, 22.8), (8.6, 25.6)], 0.5)
             | c.path([(19, 20.5), (21.6, 22.6), (23.0, 25.4)], 0.5)) & p["chao"]
    s.part("fenda", fenda, FENDA, profile="flat", z=1, cast=False, bias=0.1, outer=None)
    for i, l in enumerate(p["lascas"]):
        s.part(f"lasca{i}", l, POEIRA, profile="round", depth=0.8, z=1, cast=False)
    s.part("mao", p["mao"], ACO, material="metal", band=0.4, z=3, sep="dark")
    for i, d in enumerate(p["dedos"]):
        s.part(f"dedo{i}", d & p["mao"], ACO, profile="round", depth=1.3, z=4, sep="dark", bias=0.12)
    s.part("polegar", p["polegar"], ACO, profile="round", depth=1.2, z=5, sep="dark")
    s.part("punho", p["punho"], ACO, material="metal", band=0.42, z=6, sep="dark")
    s.part("debrum", c.rect(9, 4, 22, 5) & p["punho"], SANGUE[:3], profile="flat", z=7, cast=False)
    return s
