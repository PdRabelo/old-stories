"""Avanço de Muralha (V3). Skill do Guerreiro: o escudo alto de frente toma o quadro e a parede parte atrás dele.
Conteúdo do ícone; a moldura "ferro" é outra camada."""
from forge.pixel.core import Sprite, Canvas
from forge.pixel.items._guerreiro import ACO, FENDA, PEDRA, SANGUE, tudo

META = dict(name="Avanço de Muralha", name_en="Bulwark Advance", kind="skill", frame="ferro", out="item/skill_bulwark_advance.png",
            focus=(15, 14), silhouette="torre",
            desc="Ícone de skill (Guerreiro): escudo alto de frente, pedra partindo atrás.")


def _shape(c):
    return dict(
        pedras=[c.poly([(4, 7), (7, 4), (13, 4), (12, 9), (4, 10)]), c.poly([(14, 4), (20, 4), (19, 9), (14, 9)]), c.poly([(21.6, 4), (25, 4), (27.4, 7), (27.4, 11), (20, 9)]),
                c.rect(4, 12, 11, 18), c.poly([(20, 11.6), (27.4, 13), (27.4, 19), (20, 19)]), c.poly([(4, 20), (12, 20), (12, 27.4), (7, 27.4), (4, 24)]),
                c.poly([(20, 21), (27.4, 21), (27.4, 24), (24.4, 27.4), (18, 27.4)])],
        fundo=c.rect(5, 5, 26, 26),
        escudo=c.poly([(8.6, 9.0), (12, 7.4), (15.5, 6.8), (19, 7.4), (22.4, 9.0), (22.4, 21.8), (19.4, 25.2), (15.5, 27.4), (11.6, 25.2), (8.6, 21.8)]))


def silhouettes():
    return {"torre": tudo(_shape(Canvas(32)))}


def build():
    s = Sprite("skill_bulwark_advance", size=32, color="free", focus=META["focus"], max_colors=30)
    c = s.c
    s.silhouette = silhouettes()["torre"]
    p = _shape(c)
    s.part("fundo", p["fundo"], FENDA[:2], profile="flat", z=-1, cast=False)
    for i, o in enumerate(p["pedras"]):
        s.part(f"pedra{i}", o, PEDRA, material="stone", clusters=0.15, profile="bevel", depth=1.2, z=0, bias=(0.1, 0.2, 0.1, 0.12, 0.05, 0.0, -0.05)[i])
    s.part("fenda", c.path([(8, 16), (6.4, 14.6), (4, 15.6)], 0.5) | c.path([(23, 14), (24.8, 16.4), (27, 16)], 0.5) | c.path([(24, 7), (25, 9), (27, 9)], 0.5)
           | c.path([(8, 22), (6.4, 23.6), (7, 26)], 0.5), FENDA[:2], profile="flat", z=1, cast=False, outer=None)
    s.part("escudo", p["escudo"], ACO, material="metal", band=0.42, z=3, sep="ink")
    dentro = c.poly([(10.6, 10.2), (12.8, 9.2), (15.5, 8.8), (18.2, 9.2), (20.4, 10.2), (20.4, 21.2), (18.2, 23.6), (15.5, 25.2), (12.8, 23.6), (10.6, 21.2)])
    s.part("chapa", dentro, ACO, material="metal", band=0.4, z=4, bias=-0.25, cast=False)
    for i, y in enumerate((11, 19)):
        s.part(f"faixa{i}", c.rect(9, y, 22, y + 2) & p["escudo"], SANGUE[:3], profile="flat", z=5, cast=False, bias=0.1)
    s.part("umbo", c.ellipse((15.5, 16.5), (3.3, 3.3)), ACO, profile="round", depth=1.5, z=6, sep="ink", bias=0.1)
    return s
