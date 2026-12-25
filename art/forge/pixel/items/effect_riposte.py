"""Revide (V3). Ícone de efeito 36x36: a tábua de cima do escudo do vau, larga e escura, com três rebites em brasa em fila. Só para o
caso de as cargas virarem um efeito de status; o mostrador de verdade são os rebites acesos no próprio escudo."""
from forge.pixel.core import Sprite, Canvas
from forge.pixel.items._guerreiro import BRASA, NEGRO

META = dict(name="Revide", name_en="Riposte", kind="effect", out="mob_effect/riposte.png",
            focus=(18, 14), silhouette="escudo", desc="Ícone do efeito Revide (36x36; o jogo desenha em 18x18 de GUI).")


def _shape(c):
    return c.poly([(3, 6), (11, 5), (18, 3), (25, 5), (33, 6), (32.5, 17), (29.5, 25), (24, 30.5), (18, 34), (12, 30.5), (6.5, 25), (3.5, 17)])


def silhouettes():
    return {"escudo": _shape(Canvas(36))}


def build():
    s = Sprite("effect_riposte", size=36, color="free", focus=META["focus"], max_colors=18)
    c = s.c
    s.silhouette = silhouettes()["escudo"]
    s.part("aro", _shape(c), NEGRO, material="metal", band=0.42, z=0, bias=0.25)
    s.part("chapa", c.poly([(6, 9), (12, 8), (18, 6.2), (24, 8), (30, 9), (29.5, 17), (27, 23.4), (22.6, 28), (18, 30.6), (13.4, 28), (9, 23.4), (6.5, 17)]),
           NEGRO[:3], profile="round", depth=0.8, z=1, bias=-0.1, sep="dark", cast=False)
    for i, (x, y) in enumerate(((10.5, 15.5), (18, 14.5), (25.5, 15.5))):
        s.part(f"lume{i}", c.ellipse((x, y), (4.0, 4.0)), [(58, 24, 20), (92, 34, 20)], profile="flat", z=3, cast=False, outer=None)
        s.part(f"rebite{i}", c.ellipse((x, y), (2.7, 2.7)), BRASA[:3], profile="flat", z=4, cast=False, outer=None)
        s.touch(c.rect(int(x) - 1, int(y) - 1, int(x), int(y)), BRASA[3])
    return s
