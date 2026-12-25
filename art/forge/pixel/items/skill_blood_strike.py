"""Golpe de Sangue (V3). Skill do Guerreiro: o braçal de aço escuro com veias pretas e a lâmina de sombra saindo do punho.
Conteúdo do ícone; a moldura "ferro" é outra camada."""
from forge.pixel.core import Sprite, Canvas
from forge.pixel.items._guerreiro import ACO_FRIO, BREU, ROXO, fita, tudo

META = dict(name="Golpe de Sangue", name_en="Blood Strike", kind="skill", frame="ferro", out="item/skill_blood_strike.png",
            focus=(12, 17), silhouette="braco",
            desc="Ícone de skill (Guerreiro): braçal de aço escuro com veias pretas e a lâmina de sombra saindo do punho.")


def _shape(c):
    lamina = c.poly([(6.6, 17), (6.4, 11.0), (9.4, 7.4), (15.0, 5.4), (26.8, 4.4), (22.0, 8.0), (22.6, 11.0), (18.0, 10.8), (17.4, 14.2), (14.0, 13.2), (12.6, 17)])
    return dict(
        borda=lamina.grow(), lamina=lamina,
        bracal=c.poly([(14.6, 18.2), (27.4, 16.4), (27.4, 27.0), (14.6, 26.0)]),
        punheira=c.poly([(14.4, 17.0), (17.4, 16.6), (17.4, 27.2), (14.4, 27.0)]),
        punho=c.poly([(7.0, 16.0), (14.8, 16.0), (14.8, 27.4), (7.0, 27.4), (5.0, 25.4), (5.0, 18.0)]))


def silhouettes():
    return {"braco": tudo(_shape(Canvas(32)))}


def build():
    s = Sprite("skill_blood_strike", size=32, color="free", focus=META["focus"], max_colors=26)
    c = s.c
    s.silhouette = silhouettes()["braco"]
    p = _shape(c)
    s.part("borda", p["borda"], ROXO, profile="flat", z=0, cast=False, bias=0.2, outer=None)
    s.part("lamina", p["lamina"], BREU, profile="flat", z=1, cast=False)
    s.part("fio", fita(c, [(9.6, 15.4), (9.8, 11.4), (14.0, 8.4), (21.0, 6.6)], [0.6, 0.9, 0.8, 0.3]), ROXO[:3], profile="flat", z=2, cast=False, bias=-0.1, outer=None)
    s.part("punho", p["punho"], ACO_FRIO, material="metal", band=0.4, z=3, sep="dark", bias=-0.1)
    for i in range(4):                                           # os dedos dobrados em volta da lâmina
        s.part(f"dedo{i}", c.rect(5, 16 + 3 * i, 11, 17 + 3 * i) & p["punho"], ACO_FRIO, profile="round", depth=1.0, z=4, sep="ink", bias=0.2)
    s.part("bracal", p["bracal"], ACO_FRIO, material="metal", band=0.42, z=5, sep="dark", bias=0.12)
    s.part("punheira", p["punheira"], ACO_FRIO, material="metal", band=0.42, z=6, sep="dark", bias=0.1)
    braco = p["bracal"] | p["punheira"] | p["punho"]
    veia = (fita(c, [(27.6, 19.6), (24.0, 21.6), (20.6, 20.6), (16.6, 22.0), (12.6, 21.4)], [1.0, 1.0, 0.8, 0.8, 0.4])
            | fita(c, [(23.6, 21.6), (21.6, 24.0), (19.0, 24.6)], [0.8, 0.8, 0.4]))
    s.part("veia_borda", veia.shift(0, 1) & p["bracal"], ROXO[1:3], profile="flat", z=7, cast=False, outer=None)
    s.part("veia", veia & braco, BREU, profile="flat", z=8, cast=False, outer=None)
    return s
