"""Skill icon frames (docs/FORJA_ITENS_V3.md 3.6): one family per file, a free name (META["frame"] of a
skill picks it; never an enum). The user creates new families whenever he wants.

A frame file defines:

    META = dict(name="Arcano", desc="...", window=(x0, y0, x1, y1))   # inclusive; where the content lives
    def build():
        return dict(back=<Sprite or None>, ring=<Sprite>)              # both 32x32, color="free"

`back` is drawn UNDER the content (the plate) and `ring` OVER it (the border). The skill model is an
item/generated with layer0 = back, layer1 = content, layer2 = ring (only layer1 + ring when back is None).
The content is painted like a normal item, inside `window`, without caring about the frame.
"""
from __future__ import annotations

import importlib
import pkgutil

import numpy as np
from PIL import Image

from ..core import Mask

SIZE = 32


def names():
    return sorted(m.name for m in pkgutil.iter_modules(__path__) if not m.name.startswith("_"))


def load(name):
    if name not in names():
        raise SystemExit(f"moldura {name!r} não existe em art/forge/pixel/frames/ (há: {', '.join(names())})")
    mod = importlib.import_module(f"forge.pixel.frames.{name}")
    importlib.reload(mod)
    return mod


def build(name):
    """Bakes a family -> dict(back=Image|None, ring=Image, window=(x0, y0, x1, y1), meta=META)."""
    mod = load(name)
    layers = mod.build()
    out = {"meta": mod.META, "window": tuple(mod.META["window"])}
    for key in ("back", "ring"):
        s = layers.get(key)
        if s is None:
            out[key] = None
            continue
        s.bake()
        assert s.n == SIZE, f"moldura {name}/{key}: {s.n}x{s.n} (tem que ser {SIZE})"
        out[key] = s.image()
    if out["ring"] is None:
        raise SystemExit(f"moldura {name}: build() sem 'ring'")
    return out


def side_facets(c, tilt=0.6):
    """Facets for a square border: each texel takes the normal of its nearest side (top and left face the
    light, bottom and right turn away), so a 2-texel band still reads as a bevelled rail."""
    X, Y = c.X, c.Y
    n = c.n - 1
    d = np.stack([Y, n - X, n - Y, X])                 # distance to top, right, bottom, left
    side = np.argmin(d, 0)
    normals = [(0, -tilt, 1), (tilt, 0, 1), (0, tilt, 1), (-tilt, 0, 1)]
    return [(Mask(side == i), normals[i]) for i in range(4)]


def compose(frame, content):
    """What the game draws: back, content, ring (item/generated draws the layers in order)."""
    im = Image.new("RGBA", (SIZE, SIZE), (0, 0, 0, 0))
    for layer in (frame["back"], content, frame["ring"]):
        if layer is not None:
            im.alpha_composite(layer.convert("RGBA"))
    return im


def check(frame, content):
    """Warnings for a skill content against its frame: texels hidden under the ring, texels outside the
    window, and how much of the window the content fills."""
    warn = []
    a = np.asarray(content.convert("RGBA"))[..., 3] > 0
    ring = np.asarray(frame["ring"].convert("RGBA"))[..., 3] > 0
    hidden = int((a & ring).sum())
    if hidden:
        warn.append(f"{hidden} texels do conteúdo ficam sob a moldura")
    x0, y0, x1, y1 = frame["window"]
    win = np.zeros_like(a)
    win[y0:y1 + 1, x0:x1 + 1] = True
    out = int((a & ~win & ~ring).sum())
    if out:
        warn.append(f"{out} texels do conteúdo fora da janela {frame['window']}")
    stats = {"window_fill": round(float((a & win).sum() / win.sum()), 2)}
    return warn, stats
