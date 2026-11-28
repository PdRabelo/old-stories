"""Pixel forge: 16x16 sprites (items, skill icons, effect icons) described in code.

A sprite is a stack of *parts*. Each part has a shape (a boolean pixel mask), a ramp of palette
keys (dark -> light) and a shading model. The forge lights every part with one fixed light from the
top-left, quantizes the light into the ramp, cleans orphan pixels, adds cast shadows between parts
and draws the outer outline in Tinta. Every pixel ends up as a palette key, so the palette lock is
structural, not a check.

Coordinates: pixel indices, x to the right, y down, pixel (x, y) has its center at (x, y).
So capsule((2, 13), (13, 2), 0.5) is exactly the 1-px diagonal between those pixels.
"""
from __future__ import annotations

import json
import math
from pathlib import Path

import numpy as np
from PIL import Image

ART = Path(__file__).resolve().parents[2]
PALETTE_FILE = ART / "palette.json"
INK = "0"
EMPTY = "."


def load_palette():
    data = json.loads(PALETTE_FILE.read_text(encoding="utf-8"))
    colors, ramps, names = {}, {}, {}
    for ramp in data["ramps"]:
        keys = ""
        for c in ramp["colors"]:
            h = c["hex"].lstrip("#")
            colors[c["key"]] = tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))
            names[c["key"]] = c["name"]
            keys += c["key"]
        ramps[ramp["name"]] = keys
    return colors, ramps, names


COLORS, RAMPS, NAMES = load_palette()
GLOW_KEYS = set("wD")  # only Lume and Ferida may glow

# ----------------------------------------------------------------------------- masks


class Mask:
    """Boolean pixel set on a size x size canvas. Supports | & - ~ and shift."""

    def __init__(self, a: np.ndarray):
        self.a = a.astype(bool)

    @property
    def size(self):
        return self.a.shape[0]

    def __or__(self, o): return Mask(self.a | o.a)
    def __and__(self, o): return Mask(self.a & o.a)
    def __sub__(self, o): return Mask(self.a & ~o.a)
    def __invert__(self): return Mask(~self.a)
    def __bool__(self): return bool(self.a.any())

    def shift(self, dx, dy):
        out = np.zeros_like(self.a)
        n = self.size
        ys, xs = np.nonzero(self.a)
        xs, ys = xs + dx, ys + dy
        ok = (xs >= 0) & (xs < n) & (ys >= 0) & (ys < n)
        out[ys[ok], xs[ok]] = True
        return Mask(out)

    def flip_x(self): return Mask(self.a[:, ::-1])

    def grow(self, diagonal=False):
        a = self.a
        g = a.copy()
        for dx, dy in _N8 if diagonal else _N4:
            g |= _shift(a, dx, dy)
        return Mask(g)

    def edge(self):
        """Pixels of the mask that touch the outside (4-neighbourhood)."""
        return self & (~self).grow()

    def pixels(self):
        ys, xs = np.nonzero(self.a)
        return list(zip(xs.tolist(), ys.tolist()))


_N4 = ((1, 0), (-1, 0), (0, 1), (0, -1))
_N8 = _N4 + ((1, 1), (1, -1), (-1, 1), (-1, -1))


def _shift(a, dx, dy):
    """out[y, x] = a[y - dy, x - dx] (zero filled)."""
    out = np.zeros_like(a)
    h, w = a.shape
    ys = slice(max(dy, 0), h + min(dy, 0))
    yd = slice(max(-dy, 0), h + min(-dy, 0))
    xs = slice(max(dx, 0), w + min(dx, 0))
    xd = slice(max(-dx, 0), w + min(-dx, 0))
    out[ys, xs] = a[yd, xd]
    return out


class Canvas:
    """Shape factory bound to a canvas size."""

    def __init__(self, size=16):
        self.n = size
        self.Y, self.X = np.mgrid[0:size, 0:size].astype(float)

    def empty(self): return Mask(np.zeros((self.n, self.n), bool))
    def full(self): return Mask(np.ones((self.n, self.n), bool))

    def capsule(self, p0, p1, r):
        (x0, y0), (x1, y1) = p0, p1
        dx, dy = x1 - x0, y1 - y0
        L2 = dx * dx + dy * dy or 1e-9
        t = np.clip(((self.X - x0) * dx + (self.Y - y0) * dy) / L2, 0, 1)
        d = np.hypot(self.X - (x0 + t * dx), self.Y - (y0 + t * dy))
        return Mask(d <= r + 1e-6)

    def taper(self, p0, p1, r0, r1, cap0=True, cap1=False):
        """Segment whose radius goes from r0 (at p0) to r1 (at p1): blades, horns, staff tips.
        cap0/cap1: round end (True) or cut flat across the axis (False). r1=0 gives a point."""
        (x0, y0), (x1, y1) = p0, p1
        dx, dy = x1 - x0, y1 - y0
        L2 = dx * dx + dy * dy or 1e-9
        tr = ((self.X - x0) * dx + (self.Y - y0) * dy) / L2
        t = np.clip(tr, 0, 1)
        d = np.hypot(self.X - (x0 + t * dx), self.Y - (y0 + t * dy))
        m = d <= r0 + (r1 - r0) * t + 1e-6
        if not cap0:
            m &= tr >= 0
        if not cap1:
            m &= tr <= 1
        return Mask(m)

    def path(self, pts, r):
        m = self.empty()
        for a, b in zip(pts, pts[1:]):
            m = m | self.capsule(a, b, r)
        return m

    def ellipse(self, c, r):
        rx, ry = (r, r) if np.isscalar(r) else r
        return Mask(((self.X - c[0]) / rx) ** 2 + ((self.Y - c[1]) / ry) ** 2 <= 1 + 1e-6)

    def rect(self, x0, y0, x1, y1):
        """Inclusive pixel rectangle."""
        return Mask((self.X >= x0) & (self.X <= x1) & (self.Y >= y0) & (self.Y <= y1))

    def poly(self, pts):
        """Pixels whose center is inside the polygon (even-odd)."""
        inside = np.zeros((self.n, self.n), bool)
        X, Y = self.X, self.Y
        m = len(pts)
        for i in range(m):
            (xa, ya), (xb, yb) = pts[i], pts[(i + 1) % m]
            cond = (ya > Y) != (yb > Y)
            with np.errstate(divide="ignore", invalid="ignore"):
                xc = xa + (Y - ya) * (xb - xa) / (yb - ya)
            inside ^= cond & (X < xc)
        return Mask(inside)

    def halfplane(self, p0, p1):
        """Pixels on the LEFT of the directed line p0 -> p1 (screen coordinates, y down)."""
        (x0, y0), (x1, y1) = p0, p1
        cross = (x1 - x0) * (self.Y - y0) - (y1 - y0) * (self.X - x0)
        return Mask(cross < 0)

    def stencil(self, text, ch="#", origin=(0, 0)):
        """ASCII mask: lines of text, `ch` marks a pixel."""
        a = np.zeros((self.n, self.n), bool)
        lines = [ln for ln in text.strip("\n").splitlines()]
        for j, ln in enumerate(lines):
            for i, c in enumerate(ln):
                x, y = origin[0] + i, origin[1] + j
                if c == ch and 0 <= x < self.n and 0 <= y < self.n:
                    a[y, x] = True
        return Mask(a)

    def at(self, *pts):
        a = np.zeros((self.n, self.n), bool)
        for x, y in pts:
            a[y, x] = True
        return Mask(a)


# ----------------------------------------------------------------------------- shading


def distance_inside(mask: np.ndarray):
    """Euclidean distance from each pixel center to the nearest pixel center outside the mask
    (outside of the canvas counts as outside)."""
    n = mask.shape[0]
    pad = np.pad(mask, 1, constant_values=False)
    oy, ox = np.nonzero(~pad)
    iy, ix = np.nonzero(pad)
    d = np.zeros_like(pad, float)
    if len(iy):
        dd = np.hypot(ix[:, None] - ox[None, :], iy[:, None] - oy[None, :]).min(axis=1)
        d[iy, ix] = dd
    return d[1:n + 1, 1:n + 1]


def light_vector(v=(-1.0, -1.0, 1.3)):
    v = np.array(v, float)
    return v / np.linalg.norm(v)


class Part:
    def __init__(self, sprite, name, shape, ramp, z, profile="round", depth=1.6, normal=None,
                 facets=None, clip=None, bias=0.0, shine=None, cast=True, sep=None, outer="ink",
                 smooth=True, levels=None, material=None, glow=None, axis=None):
        self.sprite, self.name = sprite, name
        self.material, self.glow, self.axis, self.params = material, glow, axis, {}
        self.shape = shape            # mask used for shading (the whole object, even if hidden)
        self.clip = clip              # optional: only these pixels are visible
        self.ramp = ramp
        self.z = z
        self.profile, self.depth = profile, depth
        self.normal, self.facets = normal, facets
        self.bias = bias
        self.shine = shine            # (key, count, near=(x, y) or None)
        self.cast = cast              # drop a 1-px shadow on lower parts (down-right)
        self.sep = sep                # None | "dark" | "ink": mark lower pixels touching this part
        self.outer = outer            # outline color where this part meets transparency: "ink" | "self" | None
        self.smooth = smooth
        self.levels = levels
        self.marks = []               # (mask, delta or key)

    @property
    def mask(self):
        return self.shape & self.clip if self.clip is not None else self.shape

    def mark(self, mask, change):
        """Shift the ramp index by an int, or force a palette key (str)."""
        self.marks.append((mask, change))
        return self

    # light -> ramp index (H x W int, -1 outside)
    def intensity(self, L):
        a = self.shape.a
        n = a.shape[0]
        if self.normal is not None:
            nv = np.array(self.normal, float)
            nv /= np.linalg.norm(nv)
            I = np.full((n, n), float(nv @ L))
        elif self.facets:
            I = np.full((n, n), float(np.array([0, 0, 1.0]) @ L))
            for fm, nv in self.facets:
                nv = np.array(nv, float)
                nv /= np.linalg.norm(nv)
                I[fm.a] = float(nv @ L)
        else:
            d = distance_inside(a)
            if self.profile == "flat":
                h = np.zeros_like(d)
            elif self.profile == "bevel":
                h = self.depth * np.minimum(d, 2.0) / 2.0
            else:  # round
                R = max(d.max(), 1.0)
                u = np.clip(d / (R + 0.5), 0, 1)
                h = self.depth * R * np.sqrt(np.clip(1 - (1 - u) ** 2, 0, 1)) / 2.0
                h[~a] = 0
            if self.smooth and self.profile != "flat":
                hs = h.copy()
                acc = h.copy()
                cnt = np.ones_like(h)
                for dx, dy in _N4:
                    sh = _shift(h, dx, dy)
                    sm = _shift(a, dx, dy)
                    acc += np.where(sm, sh, 0)
                    cnt += sm
                hs[a] = (acc / cnt)[a]
                h = np.where(a, 0.5 * h + 0.5 * hs, 0)
            hp = np.pad(h, 1)
            gx = (hp[1:-1, 2:] - hp[1:-1, :-2]) / 2
            gy = (hp[2:, 1:-1] - hp[:-2, 1:-1]) / 2
            N = np.stack([-gx, -gy, np.ones_like(gx)], -1)
            N /= np.linalg.norm(N, axis=-1, keepdims=True)
            I = N @ L
        return I + self.bias

    def quantize(self, I):
        k = len(self.ramp)
        t = self.levels or list(np.linspace(0.2, 0.8, k - 1))
        idx = np.zeros(I.shape, int)
        for th in t:
            idx += I >= th
        return idx


PART_KW = {"z", "profile", "depth", "normal", "facets", "clip", "bias", "shine", "cast", "sep", "outer",
           "smooth", "levels", "material", "glow", "axis"}


class Sprite:
    """color="ramp" (default): the 16x16 engine of before, every pixel a palette key, byte for byte.
    color="free" (V3, docs/FORJA_ITENS_V3.md 3.1): continuous OKLab colour from derived ramps and
    materials, hue shift, selective outline, quantised at the end to max_colors. See pixel/free.py."""

    def __init__(self, name, size=16, light=(-1.0, -1.0, 1.3), corners=False, outline=True, color="ramp",
                 hue_shift=(-12, 8), max_colors=24, selective_lit="soft", focus=None):
        self.name, self.n = name, size
        self.c = Canvas(size)
        self.L = light_vector(light)
        self.parts: list[Part] = []
        self.corners = corners
        self.color = color
        if color == "free" and outline is True:
            outline = "selective"
        self.outline = outline
        self.touches = []   # final hand touches: (mask, key)
        self.no_outline = self.c.empty()
        self.specular = self.c.empty()
        self.hue_shift, self.max_colors, self.selective_lit, self.focus = hue_shift, max_colors, selective_lit, focus
        if color == "free":
            from ..color import RampSet
            self.ramps = RampSet()

    # ---- free colour (V3)
    def ramp(self, name, base, chroma=1.0, light=0.0, hue=0.0, warm=0.0):
        """Derived ramp for this sprite (free mode): s.ramp("aco_frio", "ferro", chroma=0.3, hue=-8)."""
        assert self.color == "free", "s.ramp() só em color='free'"
        return self.ramps.ramp(name, base, chroma, light, hue, warm)

    def dense(self, spec):
        return self.ramps.dense(spec)

    def part(self, name, shape, ramp, **kw):
        if self.color == "free":
            params = {k: kw.pop(k) for k in list(kw) if k not in PART_KW}
            self.dense(ramp)                   # fails early on an unknown ramp
            kw.setdefault("outer", "self")     # selective outline; outer="ink" keeps Tinta for this part
            p = Part(self, name, shape, ramp, z=kw.pop("z", len(self.parts)), **kw)
            p.params = params
            self.parts.append(p)
            return p
        if isinstance(ramp, str) and ramp in RAMPS:
            ramp = RAMPS[ramp]
        for k in ramp:
            assert k in COLORS, f"{self.name}/{name}: chave fora da paleta: {k!r}"
        p = Part(self, name, shape, ramp, z=kw.pop("z", len(self.parts)), **kw)
        self.parts.append(p)
        return p

    def touch(self, mask, key):
        """Final hand touch. Ramp mode: a palette key or '.'. Free mode: also an RGB triple."""
        if self.color == "free" and not isinstance(key, str):
            self.touches.append((mask, tuple(key)))
            return
        assert key == EMPTY or key in COLORS, key
        self.touches.append((mask, key))

    def touch_grid(self, text, origin=(0, 0)):
        """Hand touch from a grid of keys; spaces and '_' are ignored, '.' erases."""
        for j, ln in enumerate(text.strip("\n").splitlines()):
            for i, ch in enumerate(ln):
                if ch in " _":
                    continue
                self.touch(self.c.at((origin[0] + i, origin[1] + j)), ch)

    # ------------------------------------------------------------------ bake
    def bake(self):
        if self.color == "free":
            from .free import bake_free
            return bake_free(self)
        n = self.n
        keys = np.full((n, n), EMPTY, dtype="<U1")
        owner = np.full((n, n), -1, int)
        order = sorted(range(len(self.parts)), key=lambda i: self.parts[i].z)
        zs = np.full((n, n), -1e9)
        for i in order:
            m = self.parts[i].mask.a
            owner[m] = i
            zs[m] = self.parts[i].z
        index = np.full((n, n), -1, int)
        spec = np.zeros((n, n), bool)
        for i, p in enumerate(self.parts):
            vis = owner == i
            if not vis.any():
                continue
            I = p.intensity(self.L)
            idx = p.quantize(I)
            idx = self._clean(idx, vis)
            for mm, ch in p.marks:
                if isinstance(ch, int):
                    sel = vis & mm.a
                    idx[sel] = np.clip(idx[sel] + ch, 0, len(p.ramp) - 1)
            index[vis] = idx[vis]
            if p.shine:
                key, count, near = (list(p.shine) + [None, None])[:3]
                count = count or 1
                cand = np.argwhere(vis)
                if len(cand):
                    score = I[vis].copy()
                    if near is not None:
                        score = score - 0.03 * np.hypot(cand[:, 1] - near[0], cand[:, 0] - near[1])
                    for j in np.argsort(-score)[:count]:
                        y, x = cand[j]
                        spec[y, x] = True
                        keys[y, x] = key
        # cast shadows and separations (from higher parts onto lower ones)
        delta = np.zeros((n, n), int)
        ink = np.zeros((n, n), bool)
        for i, p in enumerate(self.parts):
            top = owner == i
            lower = (owner >= 0) & (zs < p.z)
            if p.cast:
                sh = _shift(top, 1, 0) | _shift(top, 0, 1)
                delta[sh & lower] -= 1
            if p.sep == "dark":
                g = Mask(top).grow().a & lower
                delta[g] -= 1
            elif p.sep == "ink":
                g = Mask(top).grow().a & lower
                ink |= g
        delta = np.maximum(delta, -1)
        for i, p in enumerate(self.parts):
            vis = owner == i
            ii = np.clip(index + delta, 0, len(p.ramp) - 1)
            for y, x in np.argwhere(vis & ~spec):
                keys[y, x] = p.ramp[ii[y, x]]
            for mm, ch in p.marks:
                if isinstance(ch, str):
                    keys[vis & mm.a] = ch
        keys[ink & ~spec] = INK
        # outer outline
        body = owner >= 0
        if self.outline:
            ring = Mask(body).grow(diagonal=self.corners).a & ~body & ~self.no_outline.a
            for y, x in np.argwhere(ring):
                col = None
                for dx, dy in _N8:
                    xx, yy = x + dx, y + dy
                    if 0 <= xx < n and 0 <= yy < n and owner[yy, xx] >= 0:
                        p = self.parts[owner[yy, xx]]
                        if p.outer == "ink":
                            col = INK
                            break
                        if p.outer == "self" and col is None:
                            col = p.ramp[0]
                if col is not None:
                    keys[y, x] = col
        for mm, key in self.touches:
            keys[mm.a] = key
        self.keys, self.owner, self.spec = keys, owner, spec
        return keys

    @staticmethod
    def _clean(idx, vis):
        """Replace isolated shade pixels (different from every 8-neighbour inside the part)."""
        out = idx.copy()
        n = idx.shape[0]
        for y, x in np.argwhere(vis):
            nb = [idx[y + dy, x + dx] for dx, dy in _N8
                  if 0 <= x + dx < n and 0 <= y + dy < n and vis[y + dy, x + dx]]
            if len(nb) >= 4 and all(v != idx[y, x] for v in nb):
                vals, cnt = np.unique(nb, return_counts=True)
                out[y, x] = vals[np.argmax(cnt)]
        return out

    # ------------------------------------------------------------------ output
    def image(self):
        if self.color == "free":
            if not hasattr(self, "rgba"):
                self.bake()
            return Image.fromarray(self.rgba, "RGBA")
        keys = self.keys if hasattr(self, "keys") else self.bake()
        n = self.n
        img = Image.new("RGBA", (n, n), (0, 0, 0, 0))
        px = img.load()
        for y in range(n):
            for x in range(n):
                k = keys[y, x]
                if k != EMPTY:
                    px[x, y] = (*COLORS[k], 255)
        return img

    def grid_text(self):
        if self.color == "free":
            from .free import grid_text
            return grid_text(self)
        return "\n".join("".join(row) for row in self.keys)
