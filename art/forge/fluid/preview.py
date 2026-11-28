"""Prévia das texturas de fluido.

Três coisas, que são as que o jogo mostra e a tira de quadros não deixa ver:

1. os quadros em sequência, ampliados (a textura em si);
2. a textura repetida 3x3, tingida com a `water_color` de cada bioma (é assim que o jogo pinta);
3. a água por cima de um fundo de areia e pedra, com o alfa aplicado — para julgar se dá para ver
   o fundo, que é o ponto da "água cristalina".

**Fidelidade:** o tingimento (multiplicar pela cor do bioma) e a repetição são exatos. A
composição sobre o fundo é aproximada: o jogo ainda põe névoa de água por cima, escurece com a
luz e a profundidade, e desenha a face de cima com reflexo. Aqui é só alfa.
"""
from __future__ import annotations

import numpy as np
from PIL import Image, ImageDraw, ImageFont


def font(size=13):
    """A fonte embutida do PIL é só ASCII e come os acentos; aqui se usa uma do sistema."""
    for name in ("C:/Windows/Fonts/segoeui.ttf", "C:/Windows/Fonts/arial.ttf",
                 "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"):
        try:
            return ImageFont.truetype(name, size)
        except OSError:
            continue
    return ImageFont.load_default()


FONT = font(13)
FONT_BIG = font(16)
BG = (18, 16, 24)
TEXT = (236, 233, 240)


def frame_of(strip, index, size):
    return strip[index * size:(index + 1) * size]


def tint(frame, hex_color):
    """Multiplica pela cor do bioma, como o jogo faz com a `water_color`."""
    c = hex_color.lstrip("#")
    rgb = np.array([int(c[i:i + 2], 16) for i in (0, 2, 4)], float) / 255.0
    out = frame.astype(float).copy()
    out[..., :3] *= rgb
    return out


def over(frame_rgba, floor):
    """Água por cima do fundo, com o alfa da textura."""
    a = frame_rgba[..., 3:4] / 255.0
    return (frame_rgba[..., :3] * a + floor * (1 - a)).astype(np.uint8)


def seabed(size):
    """Fundo de areia com pedras, para enxergar a transparência."""
    rng = np.random.default_rng(4)
    base = np.zeros((size, size, 3), float)
    sand = np.array([200, 180, 130], float)
    stone = np.array([110, 112, 120], float)
    for y in range(size):
        for x in range(size):
            n = rng.random()
            base[y, x] = stone if n > 0.82 else sand * (0.85 + 0.3 * rng.random())
    return np.clip(base, 0, 255)


def zoom(array, factor):
    return Image.fromarray(array.astype(np.uint8)).resize(
        (array.shape[1] * factor, array.shape[0] * factor), Image.NEAREST)


def tiled(frame_rgba, floor_tile, times=3):
    size = frame_rgba.shape[0]
    out = np.zeros((size * times, size * times, 3), np.uint8)
    for i in range(times):
        for j in range(times):
            out[i * size:(i + 1) * size, j * size:(j + 1) * size] = over(frame_rgba, floor_tile)
    return out


def card(name, strip, meta, stats):
    size = strip.shape[1]
    frames = strip.shape[0] // size
    floor = seabed(size)
    tints = meta.get("tints", {"vanilla": "#3f76e4"})
    picks = [0, frames // 4, frames // 2, 3 * frames // 4]

    #  linha 1: os quadros crus, ampliados
    row1 = [zoom(np.dstack([frame_of(strip, i, size)[..., :3]]), 5) for i in picks]
    #  linha 2: repetido 3x3 e tingido, sobre o fundo
    row2 = [zoom(tiled(tint(frame_of(strip, 0, size), hexv), floor), 3) for hexv in tints.values()]

    pad, top = 16, 58
    w = max(sum(im.width + pad for im in row1), sum(im.width + pad for im in row2)) + pad
    h = top + row1[0].height + pad + row2[0].height + 34 + pad
    out = Image.new("RGB", (w, h), BG)
    d = ImageDraw.Draw(out)
    d.text((pad, 10), f"{name} — {meta.get('name', '')}", fill=TEXT, font=FONT_BIG)
    d.text((pad, 32), f"{stats} — 3x3 sobre areia e pedra, tingido pela cor do bioma",
           fill=(170, 166, 185), font=FONT)
    x = pad
    for im, i in zip(row1, picks):
        out.paste(im, (x, top))
        d.text((x, top - 16), f"quadro {i}", fill=(170, 166, 185), font=FONT)
        x += im.width + pad
    y = top + row1[0].height + pad + 18
    x = pad
    for im, label in zip(row2, tints):
        out.paste(im, (x, y))
        d.text((x, y - 16), label, fill=(170, 166, 185), font=FONT)
        x += im.width + pad
    return out


def gif(strip, meta, path, factor=4, times=3, fps=10):
    size = strip.shape[1]
    frames = strip.shape[0] // size
    floor = seabed(size)
    hexv = next(iter(meta.get("tints", {"vanilla": "#3f76e4"}).values()))
    ims = [zoom(tiled(tint(frame_of(strip, t, size), hexv), floor, times), factor) for t in range(frames)]
    ims[0].save(path, save_all=True, append_images=ims[1:], duration=int(1000 / fps), loop=0)
