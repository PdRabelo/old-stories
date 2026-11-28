"""QA das texturas de fluido: o que o jogo exige e o que a animação exige.

Erro = não instalar. O jogo é exigente aqui: tamanho errado derruba o atlas, cor na textura
estraga o tingimento por bioma e emenda ruim faz a água piscar.
"""
from __future__ import annotations

import numpy as np

from . import core

EXPECTED = {
    "water_still": (core.STILL_SIZE, core.FRAMES),
    "water_flow": (core.FLOW_SIZE, core.FRAMES),
}


def check(name, strip: np.ndarray, meta: dict):
    err, warn = [], []
    height, width = strip.shape[:2]
    size, frames = EXPECTED.get(name, (width, height // max(1, width)))

    if width != size or height != size * frames:
        err.append(f"tamanho {width}x{height}; o jogo espera {size}x{size * frames} "
                   f"({frames} quadros de {size}x{size})")
        return err, warn, ""

    rgb = strip[..., :3].astype(int)
    if not (np.all(rgb[..., 0] == rgb[..., 1]) and np.all(rgb[..., 1] == rgb[..., 2])):
        err.append("a textura tem cor; a água é tingida pelo bioma e precisa ser cinza")
    alpha = strip[..., 3]
    if alpha.min() != alpha.max():
        warn.append("alfa variável; o vanilla usa um valor só (180)")
    grey = rgb[..., 0]
    if grey.min() < 140:
        warn.append(f"pixel escuro demais ({grey.min()}); a água fica suja")
    if grey.max() < 230:
        warn.append(f"sem brilho forte (máximo {grey.max()}); faltam cáusticas")

    #  emendas: a costura tem de ser tão suave quanto o miolo
    cube = np.stack([grey[t * size:(t + 1) * size] for t in range(frames)], axis=-1)
    for axis, label in ((0, "vertical"), (1, "horizontal")):
        inside = np.abs(np.diff(cube, axis=axis)).mean()
        seam = np.abs(np.take(cube, 0, axis) - np.take(cube, size - 1, axis)).mean()
        if seam > inside * 2.2 + 1:
            err.append(f"emenda {label} ruim: {seam:.1f} contra {inside:.1f} no miolo")
    step = np.abs(np.diff(cube, axis=2)).mean()
    loop = np.abs(cube[:, :, 0] - cube[:, :, -1]).mean()
    if loop > step * 2.2 + 1:
        err.append(f"o último quadro não emenda no primeiro: {loop:.1f} contra {step:.1f} por quadro")
    if step < 0.5:
        warn.append("quadros quase iguais: a animação não vai aparecer")
    if step > 14:
        warn.append(f"mudança de {step:.1f} por quadro: a água vai ferver")

    levels = len(np.unique(grey))
    if levels > 24:
        warn.append(f"{levels} tons de cinza: parece foto, não pixel art")

    stats = (f"{frames}x{size}x{size}, cinza {grey.min()}-{grey.max()} (média {grey.mean():.1f}, "
             f"vanilla {core.VANILLA_MEAN}), alfa {alpha.min()}, {levels} tons, "
             f"{step:.1f}/quadro")
    return err, warn, stats
