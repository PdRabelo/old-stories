"""Arrastão (V3). Skill do Guerreiro: a ponta da arma cravada na terra, abrindo o sulco e jogando torrões para os lados.
Conteúdo do ícone; a moldura "ferro" é outra camada."""
from forge.pixel.core import Sprite, Canvas
from forge.pixel.items._guerreiro import ACO, CHAO, FENDA, POEIRA, SANGUE, tudo

META = dict(name="Arrastão", name_en="Plow", kind="skill", frame="ferro", out="item/skill_plow.png",
            focus=(18, 19), silhouette="sulco",
            desc="Ícone de skill (Guerreiro): ponta de arma abrindo a terra.")


def _shape(c):
    return dict(
        cabo=c.capsule((3.6, 4.4), (6.4, 7.0), 1.3) & c.rect(4, 4, 27, 27),
        guarda=c.capsule((4.6, 11.6), (11.4, 5.0), 1.15),
        lamina=c.poly([(6.6, 10.6), (10.4, 6.8), (19.8, 16.2), (21.6, 23.0), (16.2, 20.2)]),
        terra=c.poly([(4, 21.0), (8, 20.0), (13, 21.6), (17, 22.6), (22, 20.4), (27.4, 21.6), (27.4, 25), (25, 27.4), (6.4, 27.4), (4, 25)]),
        onda=c.poly([(19.6, 24.4), (21.8, 20.0), (22.2, 15.4), (24.4, 12.0), (24.8, 15.4), (27.4, 14.2), (26.6, 18.0), (27.4, 24.4)]),
        torroes=[c.ellipse((21.0, 10.6), (1.5, 1.3)), c.ellipse((26.0, 9.0), (1.2, 1.2)), c.ellipse((18.0, 7.4), (1.0, 1.0)), c.rect(22, 6, 23, 7)],
        riscos=[c.taper((4.6, 14.6), (9.6, 19.4), 0.3, 0.8, cap1=True)])


def silhouettes():
    return {"sulco": tudo(_shape(Canvas(32)))}


def build():
    s = Sprite("skill_plow", size=32, color="free", focus=META["focus"], max_colors=28)
    c = s.c
    s.silhouette = silhouettes()["sulco"]
    p = _shape(c)
    s.part("terra", p["terra"], CHAO, material="stone", clusters=0.2, profile="bevel", depth=1.0, z=0)
    s.part("risco", p["riscos"][0], SANGUE, profile="flat", z=1, cast=False, bias=0.15, outer=None)
    eixo = c.halfplane((8.5, 8.7), (21.6, 23.0))
    s.part("lamina", p["lamina"], ACO, facets=[(eixo, (-0.4, -0.7, 1.0)), (~eixo, (0.4, 0.3, 1.0))], z=2, sep="dark")
    s.parts[-1].mark(c.capsule((9.0, 9.2), (16.0, 16.6), 0.5), -1.4)     # o sulco da lâmina
    s.part("sulco", c.poly([(4, 24.0), (12, 21.8), (21.6, 22.4), (18, 25.0), (4, 27)]) & p["terra"], FENDA, profile="flat", z=3, cast=False, bias=-0.1)
    s.part("onda", p["onda"], CHAO, material="stone", clusters=0.2, profile="round", depth=1.2, z=4, bias=0.12, sep="dark")
    for i, t in enumerate(p["torroes"]):
        s.part(f"torrao{i}", t, POEIRA, profile="round", depth=0.9, z=5, cast=False)
    s.part("cabo", p["cabo"], SANGUE[:3], profile="round", depth=0.8, z=5)
    s.part("guarda", p["guarda"], ACO, material="metal", z=6, sep="dark")
    return s
