"""Concentração (V3). Passiva do Mago: um olho calmo, de pálpebra a meio, dentro de um círculo de runas que fica parado. Amêndoa
deitada, branco do olho e pálpebra à mostra: nada da esfera do olho do Ender. Conteúdo; a moldura "arcano" é outra camada."""
import numpy as np

from forge.pixel.core import Sprite, Canvas, Mask
from forge.pixel.items._mago import ALVO, CLARO, FUNDO, RUNA, VIOLETA, anel, disco

META = dict(name="Concentração", name_en="Concentration", kind="skill", frame="arcano", out="item/skill_concentration.png",
            focus=(15, 17), silhouette="olho", desc="Ícone de skill (Mago, passiva): olho calmo dentro de um círculo de runas.")

O = (15.5, 15.5)


def _shape(c):
    amendoa = disco(c, (15.5, 8.6), 13.2) & disco(c, (15.5, 23.8), 12.6)
    aro = anel(c, O, 10.9, 0.75)
    ang = np.degrees(np.arctan2(c.Y - O[1], c.X - O[0])) % 45
    aro = aro - Mask((ang > 18.5) & (ang < 26.5))
    return amendoa & c.rect(5, 4, 26, 27), aro


def silhouettes():
    a, r = _shape(Canvas(32))
    return {"olho": a | r}


def build():
    s = Sprite("skill_concentration", size=32, color="free", focus=META["focus"], max_colors=22)
    c = s.c
    s.silhouette = silhouettes()["olho"]
    olho, aro = _shape(c)
    s.part("aro", aro, RUNA[:3], profile="flat", z=0, cast=False, bias=-0.25, outer=None)
    s.part("olho", olho, ALVO, profile="round", depth=0.8, z=2, sep="dark", bias=0.05)
    s.part("iris", disco(c, (15.5, 17.0), 4.2) & olho, RUNA[:3], profile="flat", z=3, cast=False, outer=None)
    s.part("pupila", disco(c, (15.5, 17.2), 2.0), FUNDO, profile="flat", z=4, cast=False, outer=None)
    palp = olho & Mask(c.Y < 14.8 + 0.018 * (c.X - 15.5) ** 2)
    s.part("palpebra", palp, VIOLETA, profile="round", depth=1.0, z=5, sep="ink", bias=-0.05)
    s.touch(c.at((14, 16)), CLARO)
    return s
