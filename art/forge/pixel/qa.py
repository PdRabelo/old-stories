"""Numeric QA for pixel sprites. Returns (errors, warnings) as lists of strings."""
from __future__ import annotations

import numpy as np

from .core import COLORS, EMPTY, INK, _N4, _N8


def check(sprite, meta):
    if getattr(sprite, "color", "ramp") == "free":
        return check_free(sprite, meta)
    keys = sprite.keys
    n = sprite.n
    err, warn = [], []
    want = meta.get("size", 16)
    if n != want:
        err.append(f"tamanho {n} != {want}")
    used = set(keys.flatten()) - {EMPTY}
    bad = used - set(COLORS)
    if bad:
        err.append(f"fora da paleta: {sorted(bad)}")
    opaque = keys != EMPTY

    # outline sealed: no colored pixel touches transparency orthogonally (outline itself excluded)
    if sprite.outline:
        leaks = []
        for y, x in np.argwhere(opaque & (keys != INK)):
            for dx, dy in _N4:
                xx, yy = x + dx, y + dy
                if not (0 <= xx < n and 0 <= yy < n) or keys[yy, xx] == EMPTY:
                    if not sprite.no_outline.a[y, x]:
                        leaks.append((int(x), int(y)))
                    break
        if leaks:
            warn.append(f"contorno aberto em {len(leaks)} px: {leaks[:6]}")
        # outline touching canvas border means no margin
        border = np.zeros_like(opaque)
        border[0, :] = border[-1, :] = border[:, 0] = border[:, -1] = True
        if (opaque & border & (keys != INK)).any():
            err.append("cor encostada na borda da tela (falta margem para o contorno)")

    # thick ink: 2x2 blocks of Tinta
    ink = keys == INK
    blocks = ink[:-1, :-1] & ink[1:, :-1] & ink[:-1, 1:] & ink[1:, 1:]
    if blocks.any():
        ys, xs = np.nonzero(blocks)
        warn.append(f"contorno grosso (2x2 de Tinta) em {list(zip(xs.tolist(), ys.tolist()))[:5]}")

    # orphans: a colored pixel unlike all 8 neighbours (ignoring declared speculars)
    orphans = []
    for y, x in np.argwhere(opaque & ~ink & ~sprite.spec):
        nb = [keys[y + dy, x + dx] for dx, dy in _N8 if 0 <= x + dx < n and 0 <= y + dy < n]
        if all(k != keys[y, x] for k in nb):
            orphans.append((int(x), int(y)))
    if orphans:
        warn.append(f"pixels órfãos (ruído): {orphans[:8]}")

    # size / legibility
    if opaque.any():
        ys, xs = np.nonzero(opaque)
        w, h = xs.max() - xs.min() + 1, ys.max() - ys.min() + 1
        if max(w, h) < meta.get("min_extent", 12):
            warn.append(f"silhueta pequena ({w}x{h}); lê mal no slot")
        fill = opaque.sum() / (n * n)
    else:
        err.append("sprite vazio")
        fill = 0
    colors = len(used)
    if colors > meta.get("max_colors", 14):
        warn.append(f"{colors} cores; acima de {meta.get('max_colors', 14)} fica ruidoso")

    # handheld: grip bottom-left, tip top-right (item/handheld transform assumes it)
    if meta.get("kind") == "handheld":
        grip = meta.get("grip")
        if grip:
            p = next((q for q in sprite.parts if q.name == grip), None)
            if p is not None:
                ys, xs = np.nonzero(p.mask.a)
                if xs.mean() > n / 2 or ys.mean() < n / 2:
                    err.append("empunhadura fora do canto inferior esquerdo (item/handheld)")

    stats = dict(colors=colors, fill=round(float(fill), 2))
    return err, warn, stats


# ============================================================================ V3 (color="free")
# docs/FORJA_ITENS_V3.md 3.4: guardrails are warnings except what the agent cannot see.

SIZES = {"item": 32, "handheld": 32, "held3d": 32, "skill": 32, "effect": 36}
COLOR_RANGE = (12, 40)
FOCUS_RADIUS = 5


def check_free(sprite, meta):
    from ..color import srgb_to_oklab
    a = sprite.rgba
    n = sprite.n
    err, warn = [], []
    want = meta.get("size", SIZES.get(meta.get("kind"), n))
    if n != want:
        err.append(f"tamanho {n} != {want} ({meta.get('kind')})")
    op = a[..., 3] > 0
    if not op.any():
        return ["sprite vazio"], [], {}
    border = np.zeros_like(op)
    border[0, :] = border[-1, :] = border[:, 0] = border[:, -1] = True
    if (op & border & ~sprite.ring).any():
        err.append("cor encostada na borda da tela (falta margem para o contorno)")
    colors = len(np.unique(a[op][:, :3], axis=0))
    lo, hi = meta.get("color_range", COLOR_RANGE)
    if not lo <= colors <= hi:
        warn.append(f"{colors} cores; faixa esperada {lo}-{hi}")
    # closed outline: a body texel touching transparency (where an outline was expected)
    if sprite.outline and sprite.selective_lit != "open":
        body = sprite.owner >= 0
        leak = 0
        for dx, dy in _N4:
            ys, xs = np.nonzero(body)
            xx, yy = xs + dx, ys + dy
            ok = (xx >= 0) & (xx < n) & (yy >= 0) & (yy < n)
            out = ~ok
            out[ok] = ~op[yy[ok], xx[ok]]
            leak += int((out & ~sprite.no_outline.a[ys, xs]).sum())
        if leak:
            warn.append(f"contorno aberto em {leak} lados de texel")
    # reading at 1x: extent along the diagonal (handheld) or bbox area share (item)
    ys, xs = np.nonzero(op)
    w, h = xs.max() - xs.min() + 1, ys.max() - ys.min() + 1
    stats = dict(colors=colors, fill=round(float(op.mean()), 2), bbox=f"{w}x{h}")
    if meta.get("kind") in ("handheld", "held3d"):
        d1 = (xs - ys).max() - (xs - ys).min()
        d2 = (xs + ys).max() - (xs + ys).min()
        diag = max(d1, d2) / (2 * n - 2)
        stats["diag"] = round(float(diag), 2)
        if diag < 0.55:
            warn.append(f"silhueta curta na diagonal ({diag:.0%} < 55%); lê mal a 1x")
    else:
        area = op.sum() / float(max(w, h) ** 2)
        stats["area"] = round(float(area), 2)
        if area < 0.45:
            warn.append(f"silhueta ocupa {area:.0%} do quadrado envolvente (< 45%)")
    # focal point: the strongest local contrast must fall within FOCUS_RADIUS of META focus
    focus = meta.get("focus") or sprite.focus
    if focus:
        L = srgb_to_oklab(a[..., :3].astype(float))[..., 0]
        L = np.where(op, L, np.nan)
        con = np.zeros((n, n))
        for y in range(1, n - 1):
            for x in range(1, n - 1):
                if not op[y, x] or sprite.ring[y, x]:
                    continue
                win = L[y - 1:y + 2, x - 1:x + 2]
                con[y, x] = np.nanmax(win) - np.nanmin(win)
        # contrast summed over a 3x3 window (a single bright texel on the outline is not a focus)
        acc = sum(np.roll(np.roll(con, dy, 0), dx, 1) for dy in (-1, 0, 1) for dx in (-1, 0, 1))
        y, x = np.unravel_index(np.argmax(acc), acc.shape)
        dist = float(np.hypot(x - focus[0], y - focus[1]))
        stats["focus_at"] = (int(x), int(y))
        if dist > FOCUS_RADIUS:
            warn.append(f"maior contraste em {(int(x), int(y))}, a {dist:.1f} px do foco {tuple(focus)} (> {FOCUS_RADIUS})")
    else:
        warn.append("sem META focus (ponto focal)")
    # chosen silhouette: the body should match it
    sil = getattr(sprite, "silhouette", None)
    if sil is not None:
        body = sprite.owner >= 0
        iou = (body & sil.a).sum() / max((body | sil.a).sum(), 1)
        stats["sil_iou"] = round(float(iou), 2)
        if iou < 0.8:
            warn.append(f"forma pintada difere da silhueta escolhida (IoU {iou:.2f} < 0,80)")
    return err, warn, stats
