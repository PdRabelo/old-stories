"""Sal grosso (lote da ferraria). Investimento: simples. Saquinho de pano cru, amarrado no pescoço e com a boca aberta
mostrando o sal branco em cristais. Com água no barril, faz a salmoura (OFICIOS_FERRARIA 8.4)."""
import numpy as np

from forge.pixel.core import Canvas, Mask, Sprite
from forge.pixel.items import _smithy as S

META = dict(name="Sal grosso", name_en="Coarse Salt", kind="item", out="item/salt.png",
            focus=(16, 9), silhouette="saco", compare=["sugar", "bone_meal"],
            desc="Na água do barril, vira salmoura. A lâmina sai afiada, se não trincar.")

PANO = dict(base=["c", "d", "e"], chroma=0.45, light=0.04)
SAL = [(138, 140, 150), (190, 194, 202), (226, 230, 236), (250, 252, 255)]
CRYSTALS = [(13, 8), (17, 7), (20, 9), (15, 10), (11, 10), (19, 11)]


def _shape(c, kind="saco"):
    if kind == "saco":
        sack = c.ellipse((16, 21), (10.0, 8.0)) | c.poly([(10.0, 15.0), (22.0, 15.0), (20.0, 12.0), (12.0, 12.0)])
    else:   # tigela
        sack = c.ellipse((16, 20), (12.0, 6.0)) & Mask(c.Y >= 17)
    salt = c.ellipse((16, 10), (6.5, 3.2))
    tie = c.rect(11, 12, 21, 14)
    return sack, salt, tie


def silhouettes():
    c = Canvas(32)
    return {k: S.union(*_shape(c, k)) for k in ("saco", "tigela")}


def build():
    s = Sprite("salt", size=32, color="free", focus=META["focus"])
    c = s.c
    sack, salt, tie = _shape(c, META["silhouette"])
    s.silhouette = silhouettes()[META["silhouette"]]
    s.ramp("pano", **PANO)
    s.ramp("barbante", ["b", "c", "d"], chroma=0.7)
    s.part("sack", sack - tie, "pano", material="cloth", z=0, profile="round", depth=2.2)
    sp = s.part("salt", salt, SAL, material="crust", z=1, profile="round", depth=1.4)
    grains = Mask(np.zeros((32, 32), bool))
    for x, y in CRYSTALS:
        grains = grains | c.ellipse((x, y), 0.6)
    sp.mark(grains & salt, (252, 254, 255))
    s.part("tie", tie, "barbante", material="cloth", z=2, sep="dark")
    return s
