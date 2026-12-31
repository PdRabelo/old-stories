"""Trechos do varal do Vau. A corda emenda de poste a poste, com roupa de tamanhos diferentes."""

import numpy as np

from forge.block.blocks._vau import WET_WOOD, cord_paint
from forge.elements import surface
from forge.core import Paint


META = dict(name="Varal do Vau", name_en="Ford clothesline", kind="shape", faces=["ceiling"], k=2,
            looks=["corda", "lençol", "túnica", "roupa de criança", "pano remendado"],
            sound="wool", collision=False, outline="bounds", texture=128)


def fabric(look):
    colors = ((216, 207, 177), (130, 143, 162), (168, 196, 188), (177, 120, 98))
    color = np.array(colors[look - 1], dtype=float)

    def paint(c):
        x, y = np.asarray(c["wx"]), np.asarray(c["wy"])
        edge = np.abs(x)
        hem = (y < 4) | (edge > 5.5)
        shadow = np.where((np.floor(x + 0.10 * y) % 4) < 1, 0.81, 1.0)
        ink = color * shadow[..., None]
        ink = np.where(hem[..., None], ink * 0.83, ink)
        if look == 1:
            keep = y > 2 + (x + 3) ** 2 * 0.03
        elif look == 2:
            keep = ((edge <= 3.5) | ((y > 9.5) & (y < 14) & (edge <= 7.0))) & ((edge > 1.2) | (y < 14))
        elif look == 3:
            keep = (edge < 3.4) & ((edge > 0.8) | (y > 10))
        else:
            keep = (edge < 5.0) & (y > 6 + edge * 0.28)
            ink = np.where(((x > 0.5) & (x < 3.5) & (y > 8) & (y < 11))[..., None], ink * 0.65, ink)
        return Paint(rgb=ink, alpha=keep.astype(float))

    paint._face = True
    return paint


def model(m, face, look):
    m.box("root", "line", (-8, 15, -0.5), (8, 16, 0.5), cord_paint("x", pitch=4))
    if look == 0:
        return
    low = (2, 4, 7, 6)[look - 1]
    width = (7, 7, 4, 5)[look - 1]
    m.card("root", "cloth", (-width, low, 0), (width, 15.5, 0), fabric(look),
           pivot=(0, 15.5, 0), rot=(22.5 if look % 2 else -22.5, 0, 0))
    for x in (-2.5, 2.5):
        m.box("root", f"peg{x}", (x - 0.25, 14.5, -0.75), (x + 0.25, 16.5, 0.75), surface("plain", WET_WOOD))
