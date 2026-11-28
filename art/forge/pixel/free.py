"""Free-colour bake of a Sprite (docs/FORJA_ITENS_V3.md 3.1 and 3.2).

Per part: a height profile gives a normal field (same profiles as the ramp engine: round, bevel, flat,
facets or one fixed normal), the part's main axis gives u/v, and a MATERIAL (forge.materials) turns that
SurfaceField into continuous OKLab colour sampled on the part's ramp with the sprite's hue shift.
Then, in order:
  1. marks           part.mark(mask, n): n > 0 lighter, n < 0 darker (x 0.12 of L per step);
                     part.mark(mask, colour): a palette key or RGB triple, kept exactly
  2. shine           (colour, count, near): the `count` most lit texels (near a point) take that colour
  3. cast / sep      a higher part darkens the texels of lower parts just below-right of it (cast) or
                     all around it (sep="dark": the lower part's own colour, darkened; "ink": Tinta)
  4. outline         selective (default): each outline texel takes the colour of the inner texel next to
                     it, darkened in OKLab (L x 0.5, a bit less chroma, hue to cold); on the side facing
                     the light (up-left) only L x 0.65 (selective_lit="soft") or no outline ("open").
                     part.outer="ink" keeps Tinta for that part; outline="ink" or False as before
  5. touches         s.touch(mask, colour): final hand touches, kept exactly
  6. quantisation    to s.max_colors (default 24) by median cut in OKLab, no dithering; glow, shine,
                     touches and explicit marks keep their colour exactly
  7. orphan cleanup  a texel far (OKLab) from all its 8 neighbours, which agree among themselves, takes
                     their colour (kept texels and the outline are left alone)
Result: s.rgba (h, w, 4) uint8, s.glowmask (bool), s.ring (outline texels), s.owner, s.spec.
"""
from __future__ import annotations

import numpy as np

from ..color import PAL, TINTA, darken, lab_of, oklab_to_srgb, quantize_lab, shade, srgb_to_oklab
from ..materials import MATERIALS, SurfaceField
from .core import EMPTY, Mask, _N4, _N8, _shift, distance_inside

MARK_STEP = 0.12
CAST = -0.20
ORPHAN_DE = 0.09


def _colour_lab(c):
    if isinstance(c, str):
        return lab_of(c)
    return srgb_to_oklab(np.array(c, float))


def normal_field(p):
    """Unit normal (n, n, 3) of a part (x right, y down, z to the viewer), same profiles as
    Part.intensity."""
    a = p.shape.a
    n = a.shape[0]
    if p.normal is not None:
        nv = np.array(p.normal, float)
        return np.broadcast_to(nv / np.linalg.norm(nv), (n, n, 3)).copy()
    if p.facets:
        N = np.zeros((n, n, 3))
        N[..., 2] = 1.0
        for fm, nv in p.facets:
            nv = np.array(nv, float)
            N[fm.a] = nv / np.linalg.norm(nv)
        return N
    d = distance_inside(a)
    if p.profile == "flat":
        h = np.zeros_like(d)
    elif p.profile == "bevel":
        h = p.depth * np.minimum(d, 2.0) / 2.0
    else:
        R = max(d.max(), 1.0)
        u = np.clip(d / (R + 0.5), 0, 1)
        h = p.depth * R * np.sqrt(np.clip(1 - (1 - u) ** 2, 0, 1)) / 2.0
        h[~a] = 0
    if p.smooth and p.profile != "flat":
        acc, cnt = h.copy(), np.ones_like(h)
        for dx, dy in _N4:
            sm = _shift(a, dx, dy)
            acc += np.where(sm, _shift(h, dx, dy), 0)
            cnt += sm
        h = np.where(a, 0.5 * h + 0.5 * acc / cnt, 0)
    hp = np.pad(h, 1)
    gx = (hp[1:-1, 2:] - hp[1:-1, :-2]) / 2
    gy = (hp[2:, 1:-1] - hp[:-2, 1:-1]) / 2
    N = np.stack([-gx, -gy, np.ones_like(gx)], -1)
    return N / np.linalg.norm(N, axis=-1, keepdims=True)


def main_axis(mask, axis=None):
    """Unit 2D axis (x, y down): given, or the principal direction of the mask (pointing up/right)."""
    if axis is not None:
        a = np.array(axis, float)
        return a / np.linalg.norm(a)
    ys, xs = np.nonzero(mask)
    if len(xs) < 2:
        return np.array([0.0, -1.0])
    P = np.stack([xs - xs.mean(), ys - ys.mean()], 1)
    w, V = np.linalg.eigh(P.T @ P)
    a = V[:, -1]
    if a[1] > 0 or (abs(a[1]) < 1e-9 and a[0] < 0):
        a = -a
    return a


def surface_field(s, p, extra=None):
    a = p.shape.a
    n = s.n
    N = normal_field(p)
    I = N @ s.L + p.bias
    ax = main_axis(a, p.axis)
    perp = np.array([-ax[1], ax[0]])
    if perp @ np.array([-1.0, -1.0]) < 0:          # +v towards the light (up-left)
        perp = -perp
    Y, X = np.mgrid[0:n, 0:n].astype(float)
    ys, xs = np.nonzero(a)
    cx, cy = (xs.mean(), ys.mean()) if len(xs) else (n / 2, n / 2)
    au = (X - cx) * ax[0] + (Y - cy) * ax[1]
    av = (X - cx) * perp[0] + (Y - cy) * perp[1]
    u = np.zeros((n, n))
    v = np.zeros((n, n))
    yrel = np.zeros((n, n))
    if len(xs):
        lo, hi = au[a].min(), au[a].max()
        u = np.clip((au - lo) / max(hi - lo, 1e-9), 0, 1)
        bins = np.rint(au).astype(int)
        for b in np.unique(bins[a]):
            sel = a & (bins == b)
            near = a & (np.abs(au - b) <= 1.0)
            s0, s1 = av[near].min(), av[near].max()
            v[sel] = 0.0 if s1 - s0 < 1e-9 else 2 * (av[sel] - s0) / (s1 - s0) - 1
        y0, y1 = ys.min(), ys.max()
        yrel = np.clip((Y - y0) / max(y1 - y0, 1), 0, 1)
    edge = distance_inside(a) - 1.0                # 0 on the border texels
    return SurfaceField(mask=a, edge=edge, normal=N, I=I, u=u, v=v, au=au, av=av, y=yrel,
                        axis=tuple(ax), hue_shift=s.hue_shift, seed=sum(map(ord, p.name)),
                        extra=extra or {})


def bake_free(s, quantize=True):
    n = s.n
    owner = np.full((n, n), -1, int)
    zs = np.full((n, n), -1e9)
    for i in sorted(range(len(s.parts)), key=lambda i: s.parts[i].z):
        m = s.parts[i].mask.a
        owner[m] = i
        zs[m] = s.parts[i].z
    lab = np.zeros((n, n, 3))
    glow = np.zeros((n, n), bool)
    keep = np.zeros((n, n), bool)
    spec = np.zeros((n, n), bool)
    fields = {}
    for i, p in enumerate(s.parts):
        vis = owner == i
        if not vis.any():
            continue
        extra = {}
        if p.clip is not None:                     # liquid level: top row of the visible part
            vm = p.mask.a
            extra["top"] = vm & ~_shift(vm, 0, 1)
        f = surface_field(s, p, extra)
        fields[i] = f
        ramp = s.dense(p.ramp)
        mat = MATERIALS[p.material or "plain"]
        surf = mat(f, ramp, **p.params)
        lab[vis] = surf.color[vis]
        if p.glow is True:
            glow |= vis
        elif p.glow is not None:
            glow |= vis & np.asarray(p.glow.a if isinstance(p.glow, Mask) else p.glow, bool)
        if surf.glow is not None:
            glow |= vis & surf.glow
        for mm, ch in p.marks:
            sel = vis & mm.a
            if isinstance(ch, (int, float)) and not isinstance(ch, bool):
                lab[sel] = shade(lab[sel], MARK_STEP * ch)
            else:
                lab[sel] = _colour_lab(ch)
                keep |= sel
        if p.shine:
            col, count, near = (list(p.shine) + [None, None])[:3]
            cand = np.argwhere(vis)
            score = f.I[vis].copy()
            if near is not None:
                score -= 0.03 * np.hypot(cand[:, 1] - near[0], cand[:, 0] - near[1])
            for j in np.argsort(-score)[:count or 1]:
                y, x = cand[j]
                lab[y, x] = _colour_lab(col)
                spec[y, x] = keep[y, x] = True
    # cast shadows and separations
    darker = np.zeros((n, n))
    ink = np.zeros((n, n), bool)
    sep = np.zeros((n, n), bool)
    for i, p in enumerate(s.parts):
        top = owner == i
        lower = (owner >= 0) & (zs < p.z)
        if p.cast:
            sh = _shift(top, 1, 0) | _shift(top, 0, 1)
            darker[sh & lower] = CAST
        if p.sep == "dark":
            sep |= Mask(top).grow().a & lower
        elif p.sep == "ink":
            ink |= Mask(top).grow().a & lower
    sel = (darker < 0) & ~spec & ~sep
    lab[sel] = shade(lab[sel], darker[sel])
    sel = sep & ~spec
    lab[sel] = darken(lab[sel], 0.62, 8.0)
    lab[ink & ~spec] = lab_of(TINTA)
    # outline
    body = owner >= 0
    ring = np.zeros((n, n), bool)
    if s.outline:
        cand = Mask(body).grow(diagonal=s.corners).a & ~body & ~s.no_outline.a
        for y, x in np.argwhere(cand):
            inner, dirs, inkp = [], [], False
            for dx, dy in (_N4 if not s.corners else _N8):
                xx, yy = x + dx, y + dy
                if 0 <= xx < n and 0 <= yy < n and owner[yy, xx] >= 0:
                    q = s.parts[owner[yy, xx]]
                    if q.outer is None:
                        continue
                    inkp |= q.outer == "ink"
                    inner.append(lab[yy, xx])
                    dirs.append((-dx, -dy))            # from the body towards the outline texel
            if not inner:
                continue
            if s.outline == "ink" or inkp:
                lab[y, x] = lab_of(TINTA)
                ring[y, x] = True
                continue
            d = np.mean(dirs, 0)
            lit = (d[0] + d[1]) < -0.4                 # outline texel up-left of the body
            if lit and s.selective_lit == "open":
                continue
            base = np.mean(inner, 0)
            lab[y, x] = darken(base, 0.65 if lit else 0.48, 10.0, 0.8)
            ring[y, x] = True
    opaque = body | ring
    for mm, col in s.touches:
        m = mm.a
        if col == EMPTY:
            opaque &= ~m
            continue
        lab[m] = _colour_lab(col)
        opaque |= m
        keep |= m
    rgba = np.zeros((n, n, 4), np.uint8)
    rgba[..., :3] = np.clip(np.rint(oklab_to_srgb(lab)), 0, 255).astype(np.uint8)
    rgba[..., 3] = np.where(opaque, 255, 0)
    s.fixed = keep | glow | ring
    if quantize:
        rgba, _ = quantize_lab(rgba, s.max_colors, keep=keep | glow)
        rgba = _clean(rgba, s.fixed)
    s.rgba, s.glowmask, s.ring, s.owner, s.spec, s.keep = rgba, glow & opaque, ring & opaque, owner, spec, keep
    s.fields = fields
    s.keys = np.where(opaque, "#", EMPTY)          # opaque map for code that only needs the shape
    return rgba


def bake_frames(sprites):
    """Animated texture (FORJA_ITENS_V3 section 7): bakes every frame, then quantises ALL frames together
    (one palette for the whole cycle, so the still parts do not flicker between frames) and cleans each
    frame. -> list of RGBA arrays; each sprite's rgba is updated."""
    raws = [bake_free(s, quantize=False) for s in sprites]
    n = sprites[0].n
    stack = np.concatenate(raws, 0)
    keep = np.concatenate([s.keep | s.glowmask for s in sprites], 0)
    stack, _ = quantize_lab(stack, sprites[0].max_colors, keep=keep)
    out = []
    for i, s in enumerate(sprites):
        s.rgba = _clean(stack[i * n:(i + 1) * n], s.fixed)
        out.append(s.rgba)
    return out


def _clean(rgba, fixed):
    """Orphan texels: far from all 8 neighbours while the neighbours agree -> the neighbours' colour."""
    a = rgba.copy()
    op = a[..., 3] > 0
    lab = srgb_to_oklab(a[..., :3].astype(float))
    n = a.shape[0]
    for y, x in np.argwhere(op & ~fixed):
        nb = [(yy, xx) for dx, dy in _N8 for yy, xx in [(y + dy, x + dx)]
              if 0 <= yy < n and 0 <= xx < n and op[yy, xx]]
        if len(nb) < 6:
            continue
        L = np.array([lab[q] for q in nb])
        d = np.linalg.norm(L - lab[y, x], axis=1)
        if d.min() > ORPHAN_DE and np.linalg.norm(L - np.median(L, 0), axis=1).max() < ORPHAN_DE:
            cols, cnt = np.unique(np.array([a[q][:3] for q in nb]), axis=0, return_counts=True)
            a[y, x, :3] = cols[np.argmax(cnt)]
    return a


def grid_text(s):
    """Indexed colour grid + legend (free mode has no palette keys)."""
    chars = "0123456789abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ"
    op = s.rgba[..., 3] > 0
    cols = [tuple(c) for c in np.unique(s.rgba[op][:, :3], axis=0)] if op.any() else []
    idx = {c: chars[i % len(chars)] for i, c in enumerate(cols)}
    rows = ["".join(idx[tuple(s.rgba[y, x, :3])] if op[y, x] else "." for x in range(s.n)) for y in range(s.n)]
    legend = [f"{ch} #{c[0]:02x}{c[1]:02x}{c[2]:02x} ({PAL.name.get(PAL.nearest_key(srgb_to_oklab(np.array(c, float))), '')})"
              for c, ch in idx.items()]
    return "\n".join(rows + [""] + legend)
