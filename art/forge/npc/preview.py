"""Prévias de NPC: o modelo de jogador renderizado offline e o mapa da skin.

O render é o mesmo `forge.render` dos mobs (regras de transformação copiadas do GeckoLib), com a
geometria do modelo de jogador do jogo. Foi conferido contra uma skin oficial do Minecraft: rosto na
frente, mecha no lado certo, camada de fora por cima.
"""
from __future__ import annotations

from PIL import Image, ImageDraw

from forge.pixel.preview import LIGHT_BG, _font, hstack, label, vstack, zoom
from forge.render import Geo, VIEWS, Camera, build_triangles, render

from .layout import BY_NAME, BASE, OVERLAY, POSES, geo

_GEO = None


def model():
    global _GEO
    if _GEO is None:
        _GEO = Geo(geo())
    return _GEO


def views(tex, pose="parado", size=(260, 300), names=("front", "3/4 right", "right", "back")):
    g = model()
    p = POSES.get(pose, {})
    import numpy as np
    pts = np.concatenate([P for P, *_ in build_triangles(g, p)])
    center = tuple((pts.max(0) + pts.min(0)) / 2)
    scale = min(size[0] / 24.0, size[1] / 36.0)
    out = []
    for v in names:
        yaw, pitch = VIEWS[v]
        out.append(label(render(g, tex, p, Camera(yaw, pitch, scale, center, size)), f"{v} ({pose})"))
    return out


def layout_map(tex, z=5):
    """A skin plana com as caixas marcadas: ajuda a achar o que está em que face."""
    img = zoom(tex, z, LIGHT_BG, grid=True)
    d = ImageDraw.Draw(img)
    for part in BASE + OVERLAY:
        for face, (x, y, w, h) in BY_NAME[part].rects().items():
            color = (120, 60, 160) if part in OVERLAY else (40, 90, 160)
            d.rectangle([x * z, y * z, (x + w) * z - 1, (y + h) * z - 1], outline=color)
    d.text((2, 2), "azul: camada de dentro   roxo: camada de fora", fill=(30, 26, 36), font=_font(11))
    return img


def card(name, tex, title):
    top = hstack(views(tex, "parado"))
    mid = hstack(views(tex, "conversa", names=("front", "3/4 right")) + [layout_map(tex)])
    return vstack([label(top, title), mid])


def overview(items):
    tiles = []
    for name, tex in items:
        tiles.append(label(views(tex, "parado", size=(150, 220), names=("3/4 right",))[0], name[:18]))
    rows = [hstack(tiles[i:i + 5]) for i in range(0, len(tiles), 5)]
    return vstack(rows)
