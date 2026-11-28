"""Lingote de ferro velado (lote da ferraria). Investimento: de ofício com o Véu. Lingote trapezoidal como o do jogo,
mas de ferro escuro puxado ao azul, com veios ciano do cristal que pulsam devagar. Sai do cadinho com ferro e pó de
drusa (liga, OFICIOS_FERRARIA 5.2)."""
import numpy as np

from forge.pixel.core import Canvas, Mask, Sprite
from forge.pixel.items import _smithy as S

META = dict(name="Lingote de ferro velado", name_en="Veiled Iron Ingot", kind="item",
            out="item/veiled_iron_ingot.png", focus=(16, 15), silhouette="lingote",
            compare=["iron_ingot", "netherite_ingot"],
            desc="Ferro ligado ao pó de drusa. Mais duro, mais difícil de trabalhar.",
            animate=S.PULSE_ANIM)

TOP = [(4.0, 15.0), (19.0, 9.0), (28.0, 13.0), (13.0, 19.0)]
FRONT = [(13.0, 19.0), (28.0, 13.0), (28.0, 18.0), (13.0, 24.0)]
END = [(4.0, 15.0), (13.0, 19.0), (13.0, 24.0), (4.0, 20.0)]
VEINS = [[(8.0, 15.4), (12.0, 13.8), (15.0, 14.2), (19.0, 12.4)],
         [(14.0, 21.4), (18.0, 19.0), (22.0, 18.6), (26.0, 16.0)],
         [(6.0, 18.0), (9.0, 19.8)]]


def _shape(c, kind="lingote"):
    top, front, end = c.poly(TOP), c.poly(FRONT), c.poly(END)
    return top, front, end


def silhouettes():
    c = Canvas(32)
    return {"lingote": S.union(*_shape(c))}


def build(t=0.0):
    s = Sprite("veiled_iron_ingot", size=32, color="free", focus=META["focus"])
    c = s.c
    top, front, end = _shape(c)
    s.silhouette = silhouettes()[META["silhouette"]]
    s.part("top", top, S.FERRO_VELADO, material="metal", normal=(-0.3, -0.8, 1.0), band=0.3, z=2)
    s.part("front", front, S.FERRO_VELADO, material="metal", normal=(0.4, 0.6, 1.0), band=0.3, z=1)
    s.part("end", end, S.FERRO_VELADO, material="metal", normal=(-0.8, 0.4, 1.0), band=0.3, z=0)
    veins = Mask(np.zeros((32, 32), bool))
    for v in VEINS:
        veins = veins | c.path(v, 0.45)
    veins = veins & (top | front | end)
    s.part("veins", veins, S.CRISTAL, material="crystal", core=0.4, pulse=S.pulse(t), z=3, glow=True)
    return s
