"""Colour for every forge (mobs, pixel, blocks, and later the FX forge V2): OKLab, the house palette,
dense and derived ramps, the free-colour helpers, hue shift and OKLab quantisation.

Shared module (docs/FORJA_ITENS_V3.md, 2.1): imports nothing from mobs/, pixel/, block/ or fx/.
forge.core re-exports the names it had before, so mob files are unchanged. Changing behaviour here
needs the byte-identical test of the mob builds (python -m forge build <mob>, compare out/<mob>/*.png).

API (colours are OKLab arrays (..., 3), L in 0..1):
    PAL                         the house palette (art/palette.json): PAL.rgb(key), PAL.chain(spec), PAL.dense(chain)
    srgb_to_oklab / oklab_to_srgb / lab_of(key_or_rgb) / to_rgb(lab)
    derive_labs(keys, chroma, light, hue, warm) -> transformed anchors of a derived ramp
    RampSet(steps)              named derived ramps outside a Model: rs.ramp("aco", "ferro", chroma=0.3);
                                rs.dense("aco") / rs.dense("ferro") / rs.dense([(r, g, b), ...])
    ramp_color(ctx, chain, v)   continuous colour of a ramp at v (ctx['model'] has .dense)
    mix, shade, tint            OKLab mixing, multiplicative light, hue pull
    hue_rotate(lab, deg)        turns (a, b)
    hue_shifted(lab, v, shift)  shadows cold, lights warm (the classic pixel-art ramp), v in 0..1
    darken(lab, factor, cool)   outline colour: darker, a bit less chroma, hue pulled to cold
    quantize(img, glow, n)      Pillow median cut in sRGB (the mob forge; unchanged)
    quantize_lab(rgba, n)       median cut in OKLab, no dithering, alpha kept (sprites, tiles)

Example:
    from forge.color import RampSet, shade, hue_shifted, to_rgb
    rs = RampSet(); rs.ramp("aco_frio", "ferro", chroma=0.3, light=0.05, hue=-8)
    lab = hue_shifted(rs.dense("aco_frio").sample(v), v, (-12, 8))
    rgb = to_rgb(shade(lab, -0.2))
"""
from __future__ import annotations

import json
import math
import unicodedata
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]          # art/
PALETTE_FILE = ROOT / "palette.json"

# ============================================================================ OKLab
# Standard OKLab (Björn Ottosson). Used to derive the dense ramps and by the identity QA.

_M1 = np.array([[0.4122214708, 0.5363325363, 0.0514459929],
                [0.2119034982, 0.6806995451, 0.1073969566],
                [0.0883024619, 0.2817188376, 0.6299787005]])
_M2 = np.array([[0.2104542553, 0.7936177850, -0.0040720468],
                [1.9779984951, -2.4285922050, 0.4505937099],
                [0.0259040371, 0.7827717662, -0.8086757660]])
_M1i, _M2i = np.linalg.inv(_M1), np.linalg.inv(_M2)


def srgb_to_oklab(rgb):
    """rgb [..., 3] in 0..255 -> OKLab [..., 3] (L in 0..1)."""
    c = np.asarray(rgb, float) / 255.0
    lin = np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)
    return np.cbrt(lin @ _M1.T) @ _M2.T


def oklab_to_srgb(lab):
    """OKLab [..., 3] -> rgb [..., 3] float in 0..255 (clipped to the sRGB gamut)."""
    lin = np.clip(((np.asarray(lab, float) @ _M2i.T) ** 3) @ _M1i.T, 0, 1)
    return np.where(lin <= 0.0031308, 12.92 * lin, 1.055 * lin ** (1 / 2.4) - 0.055) * 255.0


def plain(s):
    """'Véu' -> 'veu': ramp and nature names compare without accents or case."""
    return "".join(ch for ch in unicodedata.normalize("NFD", s.lower()) if unicodedata.category(ch) != "Mn")

# ============================================================================ palette

TINTA = "0"
# Ramps whose last colour is an accent, not the next step of light: the chain leaves it out
# (Auréola is "used little"; Bile is disease, not a lighter blood). Use those keys on their own.
CHAIN_OVERRIDES = {"imutavel": ["0", "x", "y", "z"], "corpo": ["0", "F", "G"]}


class DenseRamp:
    """A chain of palette keys (the ANCHORS) with derived steps in between, interpolated in OKLab.
    Index 0 is the darkest. `near[i]` is the anchor closest in index to step i (glow and QA use it).
    labs: the anchors in OKLab (for a derived ramp, the transformed anchors; `keys` stay the BASE keys,
    so the lore rule and the QA still see which house ramp the colour came from)."""

    def __init__(self, keys, rgb, anchor_at, labs=None):
        self.keys = list(keys)
        self.rgb = rgb                          # (steps, 3) uint8
        self.anchor_at = list(anchor_at)        # step index of each anchor
        idx = np.arange(len(rgb))
        nearest = np.argmin(np.abs(idx[:, None] - np.array(anchor_at)[None, :]), axis=1)
        self.near = np.array([self.keys[a] for a in nearest])
        self.labs = srgb_to_oklab(np.array([PAL.rgb(k) for k in keys], float)) if labs is None else np.asarray(labs, float)
        n = len(rgb)
        self.anchor_v = np.array(anchor_at, float) / max(n - 1, 1)      # where each anchor sits on v

    @property
    def steps(self):
        return len(self.rgb)

    def index(self, v):
        """v in [0, 1] (array) -> step index."""
        return np.rint(np.clip(v, 0.0, 1.0) * (self.steps - 1)).astype(int)

    def sample(self, v):
        """v in [0, 1] (array) -> OKLab (..., 3), CONTINUOUS: piecewise linear between the anchors,
        which sit at the same v as in the stepped ramp (the perceptual distribution of dense()).
        No rounding to a step: this is the free colour mode."""
        v = np.clip(np.asarray(v, float), 0.0, 1.0)
        if len(self.keys) == 1:
            return np.broadcast_to(self.labs[0], v.shape + (3,)).copy()
        return np.stack([np.interp(v, self.anchor_v, self.labs[:, i]) for i in range(3)], axis=-1)

    def nearest_key(self, lab):
        """OKLab (..., 3) -> the key of the nearest anchor (report, glow)."""
        d = np.linalg.norm(np.asarray(lab)[..., None, :] - self.labs, axis=-1)
        return np.array(self.keys)[np.argmin(d, axis=-1)]


class Palette:
    def __init__(self, path=PALETTE_FILE):
        data = json.loads(Path(path).read_text(encoding="utf-8"))
        self.hex, self.name, self.ramp_of, self.ramps = {}, {}, {}, {}
        self.ramp_name = {}                     # key -> plain ramp name ('veu')
        self._plain = {}                        # plain ramp name -> keys
        for ramp in data["ramps"]:
            keys = [c["key"] for c in ramp["colors"]]
            self.ramps[ramp["name"].lower()] = keys
            self._plain[plain(ramp["name"])] = keys
            for c in ramp["colors"]:
                self.hex[c["key"]] = c["hex"].lstrip("#")
                self.name[c["key"]] = c["name"]
                self.ramp_of[c["key"]] = keys
                self.ramp_name[c["key"]] = plain(ramp["name"])
        self._dense = {}

    def nearest_key(self, lab):
        """OKLab (..., 3) -> nearest palette key over the whole palette (report only)."""
        if not hasattr(self, "_all_lab"):
            self._all_keys = np.array(list(self.hex))
            self._all_lab = srgb_to_oklab(np.array([self.rgb(k) for k in self._all_keys], float))
        d = np.linalg.norm(np.asarray(lab)[..., None, :] - self._all_lab, axis=-1)
        return self._all_keys[np.argmin(d, axis=-1)]

    def rgb(self, k):
        h = self.hex[k]
        return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))

    def shade(self, k, d):
        """Step a key along its ramp (d<0 darker, d>0 lighter), clamped."""
        r = self.ramp_of[k]
        return r[max(0, min(len(r) - 1, r.index(k) + d))]

    def pick(self, ramp, t):
        """t in [0,1] -> key of a ramp (0 = darkest)."""
        r = self.ramps[ramp.lower()] if isinstance(ramp, str) else ramp
        return r[max(0, min(len(r) - 1, int(t * len(r))))]

    # ---- chains and dense ramps (continuous painter)
    def ramp_keys(self, name):
        n = plain(name)
        if n not in self._plain:
            raise SystemExit(f"rampa desconhecida: {name!r} (existem: {', '.join(self._plain)})")
        return list(self._plain[n])

    def chain(self, spec):
        """Palette keys of a chain, darkest first.
          'terra'            -> Tinta + Terra (a ramp name always starts in Tinta, the shared shadow)
          '0' / 'H'          -> just that key (a one-colour chain: outlines, a fleck of Auréola)
          ['h', 'i', 'j']    -> exactly these keys; ramp names inside a list expand to their keys"""
        if isinstance(spec, str):
            if spec in self.hex:
                return [spec]
            n = plain(spec)
            if n in CHAIN_OVERRIDES:
                return list(CHAIN_OVERRIDES[n])
            keys = self.ramp_keys(n)
            return keys if keys[0] == TINTA else [TINTA] + keys
        out = []
        for s in spec:
            out += [s] if s in self.hex else self.ramp_keys(s)
        return out

    def dense(self, chain, steps=None) -> DenseRamp:
        """Chain -> DenseRamp with exactly `steps` colours, the anchors always among them.
        steps=None: max(12, 3 per gap between anchors + 1). The derived steps go where the perceptual
        distance is (OKLab), not evenly by index, so a long jump gets more steps than a short one."""
        keys = self.chain(chain) if isinstance(chain, str) else list(chain)
        labs = srgb_to_oklab(np.array([self.rgb(k) for k in keys], float))
        return self._dense_of(keys, labs, steps, exact=True)

    def derived(self, keys, labs, steps=None):
        """A ramp with the BASE keys but transformed anchors (Model.ramp). Not cached here."""
        return self._dense_of(list(keys), np.asarray(labs, float), steps, exact=False)

    def _dense_of(self, keys, labs, steps, exact):
        n = len(keys)
        if steps is None:
            steps = max(12, 3 * (n - 1) + 1)
        steps = n if n == 1 else max(steps, n)
        ck = (tuple(keys), steps)
        if exact and ck in self._dense:
            return self._dense[ck]
        if n == 1:
            rgb1 = self.rgb(keys[0]) if exact else tuple(np.rint(oklab_to_srgb(labs[0])).astype(int))
            d = DenseRamp(keys, np.array([rgb1], np.uint8), [0], labs)
            if exact:
                self._dense[ck] = d
            return d
        dist = np.linalg.norm(np.diff(labs, axis=0), axis=1)
        extra = steps - n
        share = extra * dist / dist.sum() if dist.sum() > 0 else np.full(n - 1, extra / (n - 1))
        per = np.floor(share).astype(int)
        for i in np.argsort(-(share - per))[:extra - per.sum()]:      # largest remainder
            per[i] += 1
        cols, anchor_at = [], []
        for i in range(n - 1):
            anchor_at.append(len(cols))
            cols.append(labs[i])
            for j in range(1, per[i] + 1):
                cols.append(labs[i] + (labs[i + 1] - labs[i]) * j / (per[i] + 1))
        anchor_at.append(len(cols))
        cols.append(labs[-1])
        rgb = np.rint(oklab_to_srgb(np.array(cols))).astype(np.uint8)
        if exact:
            for a, k in zip(anchor_at, keys):           # anchors are the authored colours, exactly
                rgb[a] = self.rgb(k)
        d = DenseRamp(keys, rgb, anchor_at, labs)
        if exact:
            self._dense[ck] = d
        return d

PAL = Palette()


def derive_labs(keys, chroma=1.0, light=0.0, hue=0.0, warm=0.0):
    """Anchors of a ramp DERIVED from house keys, transformed in OKLab: chroma multiplies the chroma,
    light is added to L, hue turns (a, b) by that many degrees, warm pushes (a, b) towards orange (+) or
    blue (-), 0.04 per unit. -> (n, 3). The keys stay the BASE (lore rule, QA)."""
    lab = srgb_to_oklab(np.array([PAL.rgb(k) for k in keys], float))
    L, a, b = lab[:, 0] + light, lab[:, 1] * chroma, lab[:, 2] * chroma
    if hue:
        h = math.radians(hue)
        a, b = a * math.cos(h) - b * math.sin(h), a * math.sin(h) + b * math.cos(h)
    if warm:
        a, b = a + 0.04 * warm * math.cos(math.radians(60)), b + 0.04 * warm * math.sin(math.radians(60))
    return np.stack([np.clip(L, 0.0, 1.0), a, b], axis=1)


class RampSet:
    """Named derived ramps outside a mob Model (sprites, tiles, element models, FX). Same rules as
    Model.ramp: a derived ramp may not take a house ramp name; it keeps its base keys.
    dense(spec): a derived name, a house chain spec ('ferro', 'H', ['h', 'i']) or a list of explicit
    RGB triples [(r, g, b), ...] (darkest first; keys are then None)."""

    def __init__(self, steps=None):
        self.steps = steps
        self.derived = {}

    def ramp(self, name, base, chroma=1.0, light=0.0, hue=0.0, warm=0.0):
        assert name not in self.derived, f"ramp {name} already registered"
        if plain(name) in PAL._plain or name in PAL.hex:
            raise SystemExit(f"ramp({name!r}) tem o nome de uma rampa da casa; use outro")
        keys = self.chain(base)
        self.derived[name] = dict(base=base, keys=keys, labs=derive_labs(keys, chroma, light, hue, warm))
        return name

    def chain(self, spec):
        if isinstance(spec, str) and spec in self.derived:
            return list(self.derived[spec]["keys"])
        return PAL.chain(spec)

    def base_ramps(self, spec):
        """Plain house ramp names a spec comes from (for the lore rule)."""
        if _is_rgb_list(spec):
            return set()
        return {PAL.ramp_name[k] for k in self.chain(spec)}

    def dense(self, spec):
        if isinstance(spec, str) and spec in self.derived:
            d = self.derived[spec]
            if "dense" not in d:
                d["dense"] = PAL.derived(d["keys"], d["labs"], self.steps)
            return d["dense"]
        if _is_rgb_list(spec):
            ck = ("rgb", tuple(map(tuple, spec)))
            if ck not in self.derived:
                self.derived[ck] = dict(dense=_explicit_ramp(srgb_to_oklab(np.array(spec, float))))
            return self.derived[ck]["dense"]
        return PAL.dense(self.chain(spec), self.steps)


def _is_rgb_list(spec):
    return (isinstance(spec, (list, tuple)) and len(spec) > 0 and isinstance(spec[0], (list, tuple))
            and len(spec[0]) == 3)


def _explicit_ramp(labs):
    """DenseRamp over explicit OKLab anchors (no palette keys)."""
    labs = np.asarray(labs, float)
    n = len(labs)
    d = DenseRamp.__new__(DenseRamp)
    d.keys, d.anchor_at, d.labs = [None] * n, list(range(n)), labs
    d.rgb = np.rint(oklab_to_srgb(labs)).astype(np.uint8)
    d.near = np.array([None] * n)
    d.anchor_v = np.arange(n, dtype=float) / max(n - 1, 1)
    return d

# ============================================================================ free colour (OKLab)
# For Model(color="free") and the V3 sprites/tiles. Colours are OKLab arrays (..., 3); build them with
# these, convert once with to_rgb (mobs: return Paint(rgb=...)). The v offsets above (edge_ao, face_shade, grain, ragged) still work
# for Paint(v) and for the v you pass to ramp_color.

def ramp_color(ctx, chain, v):
    """Continuous colour of a chain (house, key list or a derived ramp) at v -> OKLab (h, w, 3).
    ctx needs 'h', 'w' and 'model': any object with .dense(chain) (a mob Model, a RampSet, a Sprite)."""
    v = np.broadcast_to(np.asarray(v, float), (ctx["h"], ctx["w"]))
    return ctx["model"].dense(chain).sample(v)


def _bc(color, *arrays):
    """Broadcast a colour (..., 3) and per-texel arrays to one shape -> (colour copy, arrays...)."""
    c = np.asarray(color, float)
    shape = np.broadcast_shapes(c.shape[:-1], *(np.shape(x) for x in arrays))
    return (np.broadcast_to(c, shape + (3,)).copy(),) + tuple(np.broadcast_to(np.asarray(x, float), shape)
                                                              for x in arrays)


def mix(a, b, t):
    """Mix two OKLab colours (arrays (h, w, 3) or one colour (3,)); t (h, w) or number, 0 = a, 1 = b."""
    t = np.asarray(t, float)
    if t.ndim:
        t = t[..., None]
    return np.asarray(a, float) + (np.asarray(b, float) - np.asarray(a, float)) * t


def shade(color, amount):
    """Multiplies the lightness: amount -0.2 = 20% darker (multiplicative AO, light), +0.1 = lighter.
    Chroma follows by the square root, so a darkened colour does not go grey. amount: number or (h, w)."""
    c, k = _bc(color, 1.0 + np.asarray(amount, float))
    c[..., 0] = np.clip(c[..., 0] * k, 0.0, 1.0)
    c[..., 1:] *= np.sqrt(np.clip(k, 0.0, None))[..., None]
    return c


def tint(color, toward, amount, light=0.0):
    """Pulls the HUE and chroma towards another colour (dirt, frost) keeping the lightness; light (0..1)
    also pulls the lightness by that fraction of amount. amount: number or (h, w)."""
    c, w = _bc(color, amount)
    t = np.asarray(toward, float)
    c[..., 1:] += (t[..., 1:] - c[..., 1:]) * w[..., None]
    c[..., 0] += (t[..., 0] - c[..., 0]) * w * light
    return c


def lab_of(key_or_rgb):
    """A palette key ('w') or an sRGB triple -> OKLab (3,)."""
    rgb = PAL.rgb(key_or_rgb) if isinstance(key_or_rgb, str) else key_or_rgb
    return srgb_to_oklab(np.array(rgb, float))


def to_rgb(lab):
    """OKLab -> sRGB float 0..255 (for Paint(rgb=...))."""
    return oklab_to_srgb(lab)


def quantize(img, glow, n):
    """Model(max_colors=n): reduce the opaque texels of the PNG to n colours (Pillow, no dithering, alpha
    kept); the glow mask takes the same reduced colours."""
    a = np.asarray(img)
    op = a[..., 3] > 0
    if not op.any():
        return img, glow
    px = Image.fromarray(a[op][None, :, :3].astype(np.uint8), "RGB")
    pal = px.quantize(colors=n, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE)
    full = Image.fromarray(a[..., :3].astype(np.uint8), "RGB").quantize(palette=pal, dither=Image.Dither.NONE)
    q = np.asarray(full.convert("RGB"))
    out = a.copy()
    out[op, :3] = q[op]
    g = np.asarray(glow).copy()
    gm = g[..., 3] > 0
    g[gm, :3] = q[gm]
    return Image.fromarray(out, "RGBA"), Image.fromarray(g, "RGBA")


# ============================================================================ V3: hue shift, outline, OKLab quantisation

def hue_rotate(lab, deg):
    """Turns the hue of OKLab colours by deg (array (...) or number)."""
    c = np.array(lab, float, copy=True)
    h = np.radians(np.asarray(deg, float))
    a, b = c[..., 1].copy(), c[..., 2].copy()
    c[..., 1] = a * np.cos(h) - b * np.sin(h)
    c[..., 2] = a * np.sin(h) + b * np.cos(h)
    return c


_COLD, _WARM = -95.0, 65.0          # OKLab hue (degrees) of a cold blue and a warm orange


def hue_shifted(lab, v, shift=(-12, 8)):
    """Hue shift along a ramp (docs/FORJA_ITENS_V3.md 3.1): below v = 0.5 the colour turns towards cold
    (|shift[0]| degrees at v = 0, a bit less chroma), above it towards warm (|shift[1]| at v = 1, a bit
    more chroma). The turn is signed per colour towards blue or orange, because a plain negative turn
    of a warm colour would go to magenta. shift=(0, 0) returns a copy unchanged."""
    lab = np.asarray(lab, float)
    s0, s1 = shift
    if not s0 and not s1:
        return lab.copy()
    v = np.asarray(v, float)
    shape = np.broadcast_shapes(lab.shape[:-1], v.shape)
    lab, v = np.broadcast_to(lab, shape + (3,)), np.broadcast_to(v, shape)
    dark = np.clip((0.5 - v) * 2, 0, 1)
    lit = np.clip((v - 0.5) * 2, 0, 1)
    hue = np.degrees(np.arctan2(lab[..., 2], lab[..., 1]))

    def towards(target, amount):
        d = (target - hue + 180.0) % 360.0 - 180.0
        return np.sign(d) * np.minimum(np.abs(d), abs(amount))
    out = hue_rotate(lab, towards(_COLD, s0) * dark + towards(_WARM, s1) * lit)
    out[..., 1:] *= (1.0 - 0.25 * dark + 0.12 * lit)[..., None]
    return out


def darken(lab, factor=0.5, cool=10.0, chroma=0.85):
    """Outline colour of a texel (docs 3.2): L x factor, chroma x chroma, hue pulled `cool` degrees
    towards blue."""
    c = np.array(lab, float, copy=True)
    c[..., 0] *= factor
    c[..., 1:] *= chroma
    return hue_shifted(c, np.zeros(c.shape[:-1]), (-abs(cool), 0)) if cool else c


def quantize_lab(rgba, n, keep=None):
    """Median cut in OKLab over the opaque texels of an RGBA array (h, w, 4) uint8. No dithering (dither
    at 32x32 is drizzle). Each box takes its member colour nearest to the count-weighted OKLab mean.
    keep: optional bool mask (h, w) of texels that stay as they are and do not vote (glow, focal point).
    -> (rgba copy, number of distinct opaque colours)."""
    a = np.array(rgba, np.uint8, copy=True)
    op = a[..., 3] > 0
    vote = op & ~keep if keep is not None else op
    if vote.any():
        cols, inv, counts = np.unique(a[vote][:, :3], axis=0, return_inverse=True, return_counts=True)
        if len(cols) > n:
            labs = srgb_to_oklab(cols.astype(float))
            boxes = [np.arange(len(cols))]
            while len(boxes) < n:
                best, bi, bax = -1.0, None, 0
                for i, idx in enumerate(boxes):
                    if len(idx) < 2:
                        continue
                    # split the box with the largest squared error, along its axis of largest
                    # variance (hue counts as much as lightness: a/b scaled x2)
                    w = counts[idx].astype(float)
                    x = labs[idx] * (1.0, 2.0, 2.0)
                    var = (w[:, None] * (x - (x * w[:, None]).sum(0) / w.sum()) ** 2).sum(0)
                    ax = int(np.argmax(var))
                    score = var.sum()
                    if score > best:
                        best, bi, bax = score, i, ax
                if bi is None or best <= 0:
                    break
                idx = boxes.pop(bi)
                order = idx[np.argsort(labs[idx, bax], kind="stable")]
                cum = np.cumsum(counts[order])
                cut = min(max(int(np.searchsorted(cum, cum[-1] / 2.0)), 1), len(order) - 1)
                boxes += [order[:cut], order[cut:]]
            mapped = np.zeros((len(cols), 3), np.uint8)
            for idx in boxes:
                # the box takes the member colour closest to its weighted mean: never a colour nobody
                # painted (a mean of grey outline and brown leather would be a muddy third colour)
                w = counts[idx][:, None].astype(float)
                mean = (labs[idx] * w).sum(0) / w.sum()
                mapped[idx] = cols[idx[np.argmin(np.linalg.norm(labs[idx] - mean, axis=1))]]
            sub = a[vote]
            sub[:, :3] = mapped[np.ravel(inv)]
            a[vote] = sub
    distinct = len(np.unique(a[op][:, :3], axis=0)) if op.any() else 0
    return a, distinct
