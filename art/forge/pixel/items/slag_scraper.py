"""Raspador de escória (lote da ferraria). Investimento: de ofício. Haste de ferro fina, lâmina chata em ângulo na
ponta com crosta de escória, cabo curto de freixo. Tira a escória de cima do metal no cadinho (OFICIOS_FERRARIA 8.1).
Lê como rodo de ferro, não como enxada (a lâmina é larga e fina, quase reta com a haste)."""
import numpy as np

from forge.pixel.core import Canvas, Sprite
from forge.pixel.items import _smithy as S

META = dict(name="Raspador de escória", name_en="Slag Scraper", kind="handheld", out="item/slag_scraper.png", stack=1,
            focus=(24, 8), silhouette="rodo", compare=["iron_hoe", "iron_shovel"],
            desc="Tira a escória de cima do metal derretido.")

GRIP = ((4.0, 28.0), (10.0, 22.0))
ROD = ((10.0, 22.0), (22.0, 10.0))
END = np.array([23.6, 8.4])
PERP = np.array([0.707, 0.707])
ALONG = np.array([0.707, -0.707])


def _shape(c, kind="rodo"):
    grip = c.capsule(*GRIP, 1.5)
    rod = c.capsule(*ROD, 0.7)
    if kind == "rodo":                   # lâmina larga atravessada na ponta
        w, t = 5.2, 1.3
        plate = c.poly([S.pt(END + w * PERP + t * ALONG), S.pt(END + w * PERP - t * ALONG),
                        S.pt(END - w * PERP - t * ALONG), S.pt(END - w * PERP + t * ALONG)])
    else:                                # espátula: lâmina continuando a haste
        plate = c.poly([S.pt(END - 2.4 * ALONG + 2.0 * PERP), S.pt(END + 4.6 * ALONG + 3.0 * PERP),
                        S.pt(END + 4.6 * ALONG - 3.0 * PERP), S.pt(END - 2.4 * ALONG - 2.0 * PERP)])
    return grip, rod, plate


def silhouettes():
    c = Canvas(32)
    return {k: S.union(*_shape(c, k)) for k in ("rodo", "espatula")}


def build():
    s = Sprite("slag_scraper", size=32, color="free", focus=META["focus"])
    c = s.c
    grip, rod, plate = _shape(c, META["silhouette"])
    s.silhouette = silhouettes()[META["silhouette"]]
    s.ramp("freixo", **S.FREIXO)
    s.part("grip", grip, "freixo", material="wood", axis=(0.707, -0.707), z=0)
    s.part("rod", rod - grip, S.FERRO_FORJA[:5], material="metal_worn", axis=(0.707, -0.707), z=1)
    p = s.part("plate", plate, S.FERRO_FORJA[:5], material="metal_worn", axis=(0.707, 0.707), z=2, sep="dark")
    crust = c.capsule(S.pt(END + 4.0 * PERP + 0.6 * ALONG), S.pt(END - 2.0 * PERP + 0.8 * ALONG), 0.8) & plate
    p.mark(crust, (58, 46, 40))          # escória grudada na borda
    return s
