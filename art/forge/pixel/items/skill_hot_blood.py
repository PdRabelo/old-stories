"""Sangue Quente (V3). Passiva de vida do Guerreiro: a ombreira vinho vestida no corpo, em três quartos, com calor na fresta de baixo.
Conteúdo do ícone; a moldura "ferro" é outra camada."""
from forge.pixel.core import Sprite, Canvas
from forge.pixel.items._guerreiro import ACO, BRASA, NEGRO, VAPOR, VINHO, fita, tudo

META = dict(name="Sangue Quente", name_en="Hot Blood", kind="skill", frame="ferro", out="item/skill_hot_blood.png",
            focus=(17, 12), silhouette="ombreira",
            desc="Ícone de skill (Guerreiro, passiva de vida): ombreira quente soltando vapor.")


def _shape(c):
    return dict(
        peito=c.poly([(4, 11.6), (8, 9.6), (17, 10.6), (17.6, 20), (15.6, 27.4), (4, 27.4)]),
        gorjal=c.poly([(4, 4.6), (11.4, 4.6), (12.0, 8.6), (14.0, 11.4), (4, 12.6)]),
        braco=c.poly([(17.6, 19), (25.0, 19), (25.4, 27.4), (18.6, 27.4)]),
        copa=c.ellipse((16.4, 13.0), (7.6, 5.4)) & c.rect(4, 4, 27, 15),
        laminas=[c.ellipse((18.2, 15.6), (7.8, 4.6)) & c.rect(11, 13, 27, 19), c.ellipse((19.8, 18.8), (7.2, 5.0)) & c.rect(13, 16, 27, 23)],
        vapor=fita(c, [(22.0, 10.4), (24.8, 8.8), (22.6, 6.6), (24.6, 3.8)], [0.9, 1.4, 1.2, 0.4]))


def silhouettes():
    return {"ombreira": tudo(_shape(Canvas(32)))}


def build():
    s = Sprite("skill_hot_blood", size=32, color="free", focus=META["focus"], max_colors=26)
    c = s.c
    s.silhouette = silhouettes()["ombreira"]
    p = _shape(c)
    s.part("vapor", p["vapor"], VAPOR, profile="round", depth=0.9, z=0, cast=False, outer=None)
    s.part("peito", p["peito"], NEGRO, material="metal", band=0.42, z=1, sep="dark", bias=0.05)
    s.part("gorjal", p["gorjal"], NEGRO, material="metal", z=2, sep="ink", bias=0.2)
    s.parts[-1].mark(c.rect(4, 5, 12, 5), 1.2)                    # a borda virada da gola
    s.parts[-1].mark(c.rect(4, 8, 13, 8), -1.6)
    s.part("braco", p["braco"], NEGRO, material="metal", band=0.42, z=2, sep="dark", bias=0.1)
    for i, l in enumerate(p["laminas"]):                         # as lâminas caem para fora, cada uma por baixo da outra
        s.part(f"lamina{i}", l, VINHO, material="metal", band=0.42, z=5 - i, sep="ink", bias=0.12)
        s.parts[-1].mark(l & ~l.shift(0, -1), (190, 84, 70))
    ult = p["laminas"][1]
    s.part("calor", (ult.shift(0, 1) & ~ult) & c.rect(16, 20, 25, 27), BRASA[:3], profile="flat", z=4.5, cast=False, bias=0.1, outer=None)
    s.part("copa", p["copa"], VINHO, material="metal", band=0.42, z=6, sep="ink", bias=0.25)
    s.parts[-1].mark(p["copa"] & ~p["copa"].shift(0, -1), (206, 100, 82))
    s.part("rebite", c.rect(13, 9, 14, 9), ACO, profile="flat", z=7, bias=0.4)
    return s
