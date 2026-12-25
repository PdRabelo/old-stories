"""Golpe de Escudo (V3). Skill do Guerreiro: o escudo de lado, empurrado pelo braço de aço, e o estouro de faíscas onde ele bate.
Conteúdo do ícone; a moldura "ferro" é outra camada."""
from forge.pixel.core import Sprite, Canvas
from forge.pixel.items._guerreiro import ACO, BRASA, SANGUE, tudo

META = dict(name="Golpe de Escudo", name_en="Shield Bash", kind="skill", frame="ferro", out="item/skill_shield_bash.png",
            focus=(20, 15), silhouette="lado",
            desc="Ícone de skill (Guerreiro): escudo de lado batendo, faíscas.")


def _shape(c):
    estouro = [(19.4, 9.6), (21.0, 12.0), (24.4, 6.4), (23.8, 11.8), (27.6, 11.0), (25.0, 14.4), (28.0, 16.0), (25.0, 17.6),
               (27.4, 21.4), (23.6, 19.8), (23.8, 25.2), (20.8, 20.0), (19.4, 22.0)]
    return dict(
        braco=c.poly([(4, 12.4), (12, 11.4), (12, 20.4), (4, 19.4)]),
        casco=c.ellipse((11.4, 15.5), (4.0, 11.4)),
        face=c.ellipse((14.0, 15.5), (4.8, 11.4)),
        umbo=c.ellipse((18.0, 15.5), (2.8, 3.4)),
        estouro=c.poly(estouro),
        lascas=[c.rect(21, 4, 22, 5), c.rect(26, 8, 26, 8), c.rect(21, 26, 21, 27), c.rect(26, 24, 26, 24)])


def silhouettes():
    return {"lado": tudo(_shape(Canvas(32)))}


def build():
    s = Sprite("skill_shield_bash", size=32, color="free", focus=META["focus"], max_colors=26)
    c = s.c
    s.silhouette = silhouettes()["lado"]
    p = _shape(c)
    s.part("braco", p["braco"], ACO, material="metal", band=0.42, z=0, sep="dark")
    s.parts[-1].mark(c.rect(6, 11, 6, 21), -1.6)
    s.part("casco", p["casco"], ACO, profile="flat", z=1, bias=-0.35, sep="dark")
    s.part("estouro", p["estouro"], BRASA, profile="flat", z=2, cast=False, bias=-0.1, outer=None)
    meio = c.poly([(20, 12), (22.6, 13.4), (24.0, 10.4), (23.8, 14.2), (26.4, 15.8), (23.8, 17.2), (23.6, 21.0), (21.8, 18.4), (20, 19.6)])
    s.part("clarao", meio, BRASA, profile="flat", z=2.5, cast=False, bias=0.4, outer=None)
    s.part("face", p["face"], ACO, material="metal", band=0.42, z=3, sep="dark")      # o aro de aço
    s.part("campo", c.ellipse((14.3, 15.5), (3.2, 9.3)), SANGUE[:3], profile="round", depth=1.0, z=4, cast=False)
    for i, r in enumerate(p["lascas"]):
        s.part(f"lasca{i}", r, BRASA, profile="flat", z=4, cast=False, outer=None)
    s.part("umbo", p["umbo"], ACO, profile="round", depth=1.5, z=5, sep="dark", bias=0.1)
    return s
