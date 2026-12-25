"""Bolha d'Água (V3). Skill de água do Mago: um corpo mole boiando preso dentro da bolha. Água funda e esverdeada, parede clara só na
beirada, reflexo torto no alto e bolhinhas subindo: o vulto escuro é o que a separa de um orbe. Moldura "agua" em outra camada."""
import numpy as np

from forge.pixel.core import Sprite, Canvas, Mask
from forge.pixel.items._mago import AGUA, VULTO, fita, suspenso

META = dict(name="Bolha d'Água", name_en="Water Bubble", kind="skill", frame="agua", out="item/skill_water_bubble.png",
            focus=(12, 9), silhouette="bolha", desc="Ícone de skill (Mago, água): a bolha com um vulto preso dentro.")

O = (15.6, 15.4)


def _shape(c):
    a = np.arctan2(c.Y - O[1], c.X - O[0])
    r = np.hypot(c.X - O[0], c.Y - O[1])
    borda = 10.4 + 0.45 * np.sin(3 * a + 0.6) + 0.3 * np.sin(5 * a)       # parede que ondula: não é esfera de vidro
    return Mask(r <= borda), borda - r, suspenso(c, (15.8, 15.6), 0.98)


def silhouettes():
    return {"bolha": _shape(Canvas(32))[0]}


def build():
    s = Sprite("skill_water_bubble", size=32, color="free", focus=META["focus"], max_colors=22)
    c = s.c
    s.silhouette = silhouettes()["bolha"]
    bolha, d, vulto = _shape(c)
    p = s.part("bolha", bolha, AGUA, profile="flat", z=0, cast=False, bias=-0.15)
    p.mark(Mask(c.Y > 18 + np.sin(c.X / 2.0)) & Mask(d > 1.6), -1)
    p.mark(Mask(d <= 1.3), 2.4)
    p.mark(Mask((d > 1.3) & (d <= 2.3)), 0.9)
    s.part("vulto", vulto & bolha, VULTO, profile="flat", bias=-0.3, z=2, cast=False, outer=None)
    s.touch(fita(c, [(7.2, 13.4), (8.2, 10.2), (10.4, 7.8), (13.4, 6.6)], [0.4, 0.95, 0.95, 0.4]) - vulto, AGUA[4])
    s.touch(c.at((16, 21), (16, 22), (17, 21), (15, 18), (22, 10), (20, 8), (14, 24)) - vulto, AGUA[3])
    return s
