"""Fôlego (V3). Passiva do Guerreiro: a couraça de aço com os pulmões acesos em âmbar, a cor da barra de stamina.
Conteúdo do ícone; a moldura "ferro" é outra camada."""
from forge.pixel.core import Sprite, Canvas
from forge.pixel.items._guerreiro import ACO, AMBAR, COURO

META = dict(name="Fôlego", name_en="Endurance", kind="skill", frame="ferro", out="item/skill_endurance.png",
            focus=(15, 15), silhouette="couraça",
            desc="Ícone de skill (Guerreiro, passiva): couraça de aço com os pulmões acesos em âmbar.")

VAO = [(20, 12, 12), (38, 22, 18), (60, 34, 22)]


def _par(c, pts):
    """O polígono e o espelho dele em volta de x = 15.5."""
    return [c.poly(pts), c.poly([(31 - x, y) for x, y in pts])]


def _shape(c):
    return dict(
        peito=c.poly([(8, 7.6), (11.6, 6.4), (13.4, 8.4), (17.6, 8.4), (19.4, 6.4), (23, 7.6), (25.2, 15), (23.8, 21.8), (24.2, 26.2), (6.8, 26.2), (7.2, 21.8), (5.8, 15)]),
        ombros=[c.ellipse((7.0, 9.6), (2.9, 3.7)), c.ellipse((24.0, 9.6), (2.9, 3.7))],
        gola=c.poly([(11.8, 4.8), (19.2, 4.8), (18.0, 8.4), (13.0, 8.4)]),
        pulmoes=_par(c, [(13.6, 11.0), (11.8, 11.0), (10.4, 13.6), (9.6, 17.6), (9.8, 20.6), (11.8, 21.0), (14.0, 19.4), (14.2, 14.0)]),
        traqueia=c.rect(15, 7, 16, 13) | c.rect(14, 13, 17, 13))


def silhouettes():
    p = _shape(Canvas(32))
    return {"couraça": p["peito"] | p["ombros"][0] | p["ombros"][1] | p["gola"]}


def build():
    s = Sprite("skill_endurance", size=32, color="free", focus=META["focus"], max_colors=26)
    c = s.c
    s.silhouette = silhouettes()["couraça"]
    p = _shape(c)
    s.part("gola", p["gola"], COURO, profile="flat", z=0)
    s.part("peito", p["peito"], ACO, material="metal", band=0.4, z=1, sep="dark", bias=-0.2)
    s.parts[-1].mark(c.path([(8, 24.6), (23, 24.6)], 0.5), -1.4)
    furo = (p["pulmoes"][0] | p["pulmoes"][1] | p["traqueia"]).grow()     # o recorte escuro em volta do âmbar
    s.part("vao", furo & p["peito"], VAO, profile="flat", z=2, cast=False)
    for i, o in enumerate(p["ombros"]):
        s.part(f"ombro{i}", o, ACO, material="metal", band=0.42, z=3, sep="dark")
    s.part("traqueia", p["traqueia"], AMBAR, profile="flat", z=4, cast=False, bias=0.05)
    for i, o in enumerate(p["pulmoes"]):
        s.part(f"pulmao{i}", o, AMBAR, profile="round", depth=1.4, z=5, cast=False, bias=0.05)
    return s
