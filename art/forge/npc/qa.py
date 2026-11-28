"""QA numérico das skins de NPC."""
from __future__ import annotations

import numpy as np

from forge.pixel.core import COLORS, EMPTY

from .layout import BASE, BY_NAME, OVERLAY
from .core import SIZE


def check(skin, meta):
    keys = skin.keys if skin.keys is not None else skin.bake()
    err, warn = [], []
    used = set(keys.flatten()) - {EMPTY}
    bad = used - set(COLORS)
    if bad:
        err.append(f"fora da paleta: {sorted(bad)}")

    # Camada de dentro tem que ser opaca: pixel vazio vira buraco no NPC.
    for part in BASE:
        holes = 0
        for face, (x, y, w, h) in BY_NAME[part].rects().items():
            holes += int((keys[y:y + h, x:x + w] == EMPTY).sum())
        if holes:
            err.append(f"{part}: {holes} px vazios na camada de dentro (buraco no modelo)")

    # Fora das caixas não pode ter nada (seria pixel perdido na textura).
    inside = np.zeros((SIZE, SIZE), bool)
    for part in BASE + OVERLAY:
        for face, (x, y, w, h) in BY_NAME[part].rects().items():
            inside[y:y + h, x:x + w] = True
    loose = int(((keys != EMPTY) & ~inside).sum())
    if loose:
        warn.append(f"{loose} px pintados fora das caixas da skin (não aparecem no jogo)")

    # Rosto: tem que ter olho e algum contraste.
    x, y, w, h = BY_NAME["head"].rects()["front"]
    face_keys = keys[y:y + h, x:x + w]
    if len(set(face_keys.flatten())) < 3:
        warn.append("rosto com menos de 3 cores: sem olhos legíveis")

    # Volume: cada parte precisa variar de tom, senão fica um boneco de papel.
    flat = []
    for part in BASE:
        tones = set()
        for face, (fx, fy, fw, fh) in BY_NAME[part].rects().items():
            tones |= set(keys[fy:fy + fh, fx:fx + fw].flatten())
        if len(tones) < 3:
            flat.append(part)
    if flat:
        warn.append(f"partes sem volume (menos de 3 tons): {flat}")

    colors = len(used)
    if colors > meta.get("max_colors", 16):
        warn.append(f"{colors} cores; acima de {meta.get('max_colors', 16)} a skin fica suja")

    overlay_px = 0
    for part in OVERLAY:
        for face, (fx, fy, fw, fh) in BY_NAME[part].rects().items():
            overlay_px += int((keys[fy:fy + fh, fx:fx + fw] != EMPTY).sum())
    if overlay_px == 0:
        warn.append("camada de fora vazia: nada de chapéu, capa, manga ou bolsa")

    stats = dict(cores=colors, camada_de_fora=overlay_px)
    return err, warn, stats
