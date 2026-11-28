"""Pó de drusa do Véu (lote da ferraria). Investimento: simples. Montinho de pó ciano com grãos acesos, sem
recipiente. Sai do fragmento ou da drusa moída no rebolo e vai para o cadinho com o ferro (liga, OFICIOS_FERRARIA 5.2).
Os grãos do cume pulsam devagar (o pó ainda é cristal do Véu)."""
import numpy as np

from forge.pixel.core import Canvas, Mask, Sprite
from forge.pixel.items import _smithy as S

META = dict(name="Pó de drusa do Véu", name_en="Veil Druse Dust", kind="item", out="item/veil_dust.png",
            focus=(16, 15), silhouette="monte", compare=["glowstone_dust", "redstone"],
            desc="Cristal do Véu moído. Com ferro, no cadinho, vira ferro velado.",
            animate=S.PULSE_ANIM)

GRAINS = [(12, 17), (19, 14), (16, 12), (22, 20), (9, 22), (17, 20), (14, 23), (24, 23), (20, 25)]


def _shape(c, kind="monte"):
    if kind == "monte":
        pile = c.ellipse((16, 24), (12.5, 4.5)) | c.poly([(5.0, 24.0), (13.0, 13.0), (16.0, 10.0), (19.5, 13.0),
                                                           (27.0, 24.0)]) | c.ellipse((16, 14.5), (4.0, 4.5))
    else:   # espalhado: dois montinhos
        pile = c.ellipse((12, 22), (8.5, 5.5)) | c.ellipse((22, 24), (6.5, 4.0))
    return pile


def silhouettes():
    c = Canvas(32)
    return {k: _shape(c, k) for k in ("monte", "espalhado")}


def build(t=0.0):
    s = Sprite("veil_dust", size=32, color="free", focus=META["focus"])
    c = s.c
    pile = _shape(c, META["silhouette"])
    s.silhouette = silhouettes()[META["silhouette"]]
    p = s.part("pile", pile, S.CRISTAL[:4], material="crystal", core=0.2, pulse=S.pulse(t), z=0,
               profile="round", depth=2.4)
    grains = Mask(np.zeros((32, 32), bool))
    for x, y in GRAINS:
        grains = grains | c.ellipse((x, y), 0.5)
    p.mark(grains & pile, 3)
    return s
