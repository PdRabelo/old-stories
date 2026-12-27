"""Forge: mobs written as code. One Python file describes geometry, texture and animations;
this module turns it into the three files GeckoLib reads (geo.json, animation.json, PNG).

AUTHORING SPACE (= GeckoLib's in-game space; the exporter converts to the file format):
  +Y up, the mob looks toward -Z, +X is the mob's RIGHT side. Units: model pixels (16 = 1 block).
  Rotations in degrees, right-handed, applied Z, then Y, then X:
    +X rot: anything pointing forward (-Z) tips UP; a leg's foot swings FORWARD; a tail (+Z) tips DOWN.
    +Y rot: the nose turns to the mob's LEFT (-X).
    +Z rot: the top leans to the mob's LEFT (-X).
  Animation position: -Z = forward, +Y = up, +X = right. Animation values add to the rest pose.
"""
from __future__ import annotations

import copy
import fnmatch
import json
import math
import unicodedata
from collections import Counter, namedtuple
from dataclasses import dataclass, field
from pathlib import Path
from typing import Callable

import numpy as np
from PIL import Image

from . import render as R

# ============================================================================ colour (art/forge/color.py)
# OKLab, the palette, dense and derived ramps and the free-colour helpers live in color.py since the
# item/block forge V3 (docs/FORJA_ITENS_V3.md, 2.1); re-exported here so mob files keep importing core.
from .color import (ROOT, PALETTE_FILE, srgb_to_oklab, oklab_to_srgb, plain, TINTA, CHAIN_OVERRIDES,
                    DenseRamp, Palette, PAL, derive_labs, ramp_color, _bc, mix, shade, tint, lab_of, to_rgb,
                    quantize)

# ============================================================================ natures (GDD 9.1)
# ramps: the ramps a nature is painted with, PRIMARY FIRST (its anchors, without Tinta, are the
# signature colour the QA checks). Each material uses ONE of them as its chain (Tinta + ramp): ramps
# are not concatenated, because the light end of one ramp is darker than the dark end of the next.
# accent: allowed; the QA only warns when it covers too much (like a secondary nature).
# sub: the subtype after ':' ('elemental:fogo'); for corrompido it is what the creature was.
# These lists are a starting point and a source of WARNINGS, not a cage: the mob's concept decides.
# The only hard rule is RESERVED below.

NATURES = {
    "bestial":    dict(ramps=["terra", "pergaminho"]),            # pergaminho: bone, horn, teeth
    "humanoide":  dict(ramps=["terra", "ferro", "pergaminho"]),   # pergaminho: linen
    "construto":  dict(ramps=["ferro", "pergaminho"], accent=["veu"]),
    "espiritual": dict(ramps=["veu"]),
    # pedra is Ferro (palette lore: "metal, pedra, lobos")
    "elemental":  dict(sub={"fogo": ["chama"], "gelo": ["veu"], "agua": ["veu"],
                            "pedra": ["ferro", "terra"], "terra": ["ferro", "terra"]}),
    "feerico":    dict(ramps=["campo", "veu"]),
    "corrompido": dict(ramps=["macula"], sub="nature"),
    "abissal":    dict(ramps=["macula"]),
    "sagrado":    dict(ramps=["imutavel"]),
}

# Lore, not aesthetics: these ramps SAY what the creature is, so using them on another nature is a
# build error (the old Wendigo painted a beast in the saints' porcelain). Auréola (H) is in Imutável
# and Ferida (D) in Mácula, so they are covered.
RESERVED = {"imutavel": {"sagrado"}, "macula": {"corrompido", "abissal"}}

# Body plans for the authoring warnings (Model(body=...), docs/FORJA_MOBS_V3.md 3.0). A warning that
# assumes a shape only runs on the plans it was made for.
BODIES = ("biped", "quadruped", "multileg", "serpent", "floating", "amorphous")


@dataclass
class Nature:
    name: str
    sub: str | None
    ramps: list
    accent: list


def parse_nature(text):
    """'bestial/elemental:fogo' -> [Nature(bestial), Nature(elemental, fogo)] (primary, secondary)."""
    out = []
    parts = [p.strip() for p in text.split("/") if p.strip()]
    if len(parts) > 2:
        raise SystemExit(f"natureza {text!r}: no máximo duas (primária/secundária), GDD 9.2")
    for part in parts:
        name, _, sub = (plain(x).strip() for x in part.partition(":"))
        if name not in NATURES:
            raise SystemExit(f"natureza desconhecida {name!r} em {text!r} (GDD 9.1: {', '.join(NATURES)})")
        spec = NATURES[name]
        ramps, accent = list(spec.get("ramps", [])), list(spec.get("accent", []))
        if spec.get("sub") == "nature":
            if sub:
                base = parse_nature(sub)[0]
                if base.name == name:
                    raise SystemExit(f"natureza {text!r}: {name} não pode ser de {name}")
                ramps += [r for r in base.ramps if r not in ramps]
        elif "sub" in spec:
            if not sub:
                raise SystemExit(f"natureza {text!r}: {name} precisa de subtipo ({name}:{'|'.join(spec['sub'])})")
            if sub not in spec["sub"]:
                raise SystemExit(f"natureza {text!r}: subtipo {sub!r} desconhecido ({', '.join(spec['sub'])})")
            ramps = list(spec["sub"][sub])
        elif sub:
            raise SystemExit(f"natureza {text!r}: {name} não tem subtipo")
        out.append(Nature(name, sub or None, ramps, accent))
    if out and out[0].name == "corrompido" and not out[0].sub and len(out) == 1:
        raise SystemExit(f"natureza {text!r}: diga o que a criatura era (corrompido:bestial ou bestial/corrompido)")
    return out

# ============================================================================ noise

def hash01(*v, seed=0):
    n = seed * 2654435761
    for i, x in enumerate(v):
        n ^= int(math.floor(x)) * (73856093, 19349663, 83492791, 1640531527)[i % 4]
    n &= 0xFFFFFFFF
    n = ((n >> 16) ^ n) * 0x45D9F3B & 0xFFFFFFFF
    n = ((n >> 16) ^ n) * 0x45D9F3B & 0xFFFFFFFF
    return (((n >> 16) ^ n) & 0xFFFF) / 65535.0

def vnoise(x, y, z, seed=0):
    xi, yi, zi = math.floor(x), math.floor(y), math.floor(z)
    f = [x - xi, y - yi, z - zi]
    f = [t * t * (3 - 2 * t) for t in f]
    def c(i, j, k): return hash01(xi + i, yi + j, zi + k, seed=seed)
    def l(a, b, t): return a + (b - a) * t
    return l(l(l(c(0, 0, 0), c(0, 0, 1), f[2]), l(c(0, 1, 0), c(0, 1, 1), f[2]), f[1]),
             l(l(c(1, 0, 0), c(1, 0, 1), f[2]), l(c(1, 1, 0), c(1, 1, 1), f[2]), f[1]), f[0])

def fbm(x, y, z, seed=0, octaves=3):
    s, a, tot = 0.0, 1.0, 0.0
    for o in range(octaves):
        s += a * vnoise(x * 2 ** o, y * 2 ** o, z * 2 ** o, seed + o * 17)
        tot += a
        a *= 0.5
    return s / tot

# ---- vectorized noise (continuous painter). Inputs are numpy arrays of the same shape.
# These do NOT reproduce the scalar functions above value for value; they are their array version.

def _hash3(ix, iy, iz, seed=0):
    n = (ix.astype(np.int64) * 73856093) ^ (iy.astype(np.int64) * 19349663) ^ \
        (iz.astype(np.int64) * 83492791) ^ np.int64((seed * 2654435761) & 0xFFFFFFFF)
    n &= 0xFFFFFFFF
    n = (((n >> 16) ^ n) * 0x45D9F3B) & 0xFFFFFFFF
    n = (((n >> 16) ^ n) * 0x45D9F3B) & 0xFFFFFFFF
    return (((n >> 16) ^ n) & 0xFFFF) / 65535.0


def _freq(X, Y, Z, freq):
    f = (freq, freq, freq) if np.isscalar(freq) else freq
    return np.asarray(X, float) * f[0], np.asarray(Y, float) * f[1], np.asarray(Z, float) * f[2]


def noise3(X, Y, Z, freq=1.0, seed=0):
    """Value noise in [0, 1] with frequency PER AXIS (cycles per model pixel). Fur: high across the
    strand, low along it, e.g. freq=(2.4, 0.3, 2.4) for strands that run along Y."""
    x, y, z = _freq(X, Y, Z, freq)
    xi, yi, zi = np.floor(x), np.floor(y), np.floor(z)
    fx, fy, fz = (t * t * (3 - 2 * t) for t in (x - xi, y - yi, z - zi))
    xi, yi, zi = xi.astype(np.int64), yi.astype(np.int64), zi.astype(np.int64)
    c = lambda i, j, k: _hash3(xi + i, yi + j, zi + k, seed)
    l = lambda a, b, t: a + (b - a) * t
    return l(l(l(c(0, 0, 0), c(0, 0, 1), fz), l(c(0, 1, 0), c(0, 1, 1), fz), fy),
             l(l(c(1, 0, 0), c(1, 0, 1), fz), l(c(1, 1, 0), c(1, 1, 1), fz), fy), fx)


def fbm3(X, Y, Z, freq=1.0, octaves=3, seed=0):
    """Fractal value noise in [0, 1], per-axis base frequency (see noise3)."""
    f = np.array((freq,) * 3 if np.isscalar(freq) else freq, float)
    s, a, tot = 0.0, 1.0, 0.0
    for o in range(octaves):
        s = s + a * noise3(X, Y, Z, f * 2 ** o, seed + o * 17)
        tot += a
        a *= 0.5
    return s / tot


def cell_rand(X, Y, Z, size=1.0, seed=0):
    """One random value in [0, 1) per grid cell of `size` model pixels (per axis): flat inside the cell.
    size=1/k gives one value per texel (grain)."""
    s = (size,) * 3 if np.isscalar(size) else size
    return _hash3(np.floor(np.asarray(X) / s[0]), np.floor(np.asarray(Y) / s[1]),
                  np.floor(np.asarray(Z) / s[2]), seed)


def worley3(X, Y, Z, freq=1.0, seed=0):
    """Cellular noise: (f1, f2, cell id in [0, 1)). f2 - f1 near 0 = crack between cells; the cell id
    gives each plate its own tone (basalt, scales, cracked shell)."""
    x, y, z = _freq(X, Y, Z, freq)
    xi, yi, zi = (np.floor(t).astype(np.int64) for t in (x, y, z))
    f1 = np.full(x.shape, 9.0)
    f2 = np.full(x.shape, 9.0)
    cid = np.zeros(x.shape)
    for i in (-1, 0, 1):
        for j in (-1, 0, 1):
            for k in (-1, 0, 1):
                cx, cy, cz = xi + i, yi + j, zi + k
                px = cx + _hash3(cx, cy, cz, seed)
                py = cy + _hash3(cx, cy, cz, seed + 1)
                pz = cz + _hash3(cx, cy, cz, seed + 2)
                d = np.sqrt((px - x) ** 2 + (py - y) ** 2 + (pz - z) ** 2)
                closer = d < f1
                f2 = np.where(closer, f1, np.minimum(f2, d))
                cid = np.where(closer, _hash3(cx, cy, cz, seed + 3), cid)
                f1 = np.where(closer, d, f1)
    return f1, f2, cid


def smoothstep(e0, e1, x):
    t = np.clip((np.asarray(x, float) - e0) / (e1 - e0), 0.0, 1.0)
    return t * t * (3 - 2 * t)


def seam_distance(c, gap):
    """Distance in TEXELS from each texel to the nearest crack (gap = f2 - f1 of a Worley field).
    Dividing by the gradient on the face keeps cracks one texel wide even where the cell wall meets the
    face at a grazing angle (there a raw threshold on gap smears into a wide blotch). c: a face_material
    ctx (uses w, h). Used by the scorpion's shell and the golem's plates."""
    if c["w"] < 2 or c["h"] < 2:
        return np.full(gap.shape, 99.0)
    gy, gx = np.gradient(gap)
    g = np.hypot(gx, gy)
    return np.where(g > 1e-4, gap / np.maximum(g, 1e-4), 99.0)

# ============================================================================ model

@dataclass
class Cube:
    name: str
    bone: str
    frm: tuple
    to: tuple
    pivot: tuple | None = None
    rot: tuple = (0, 0, 0)
    paint: Callable | str | None = None
    tags: set = field(default_factory=set)
    inflate: float = 0.0

    @property
    def size(self):
        return tuple(round(self.to[i] - self.frm[i], 4) for i in range(3))


@dataclass
class Bone:
    name: str
    parent: str | None
    pivot: tuple
    rot: tuple = (0, 0, 0)


@dataclass
class Texel:
    """What a paint function receives for one texture pixel."""
    cube: Cube
    face: str            # north (front), south, east (+X, right), west, up, down
    px: int              # column inside the face rect
    py: int              # row inside the face rect (0 = top of the image rect)
    w: int
    h: int
    x: float             # world position in the REST pose (bone rotations applied)
    y: float
    z: float
    lx: float            # local position (cube coordinates, before any rotation)
    ly: float
    lz: float

    @property
    def fy(self):
        """0 at the bottom of the cube, 1 at the top (local Y)."""
        s = self.cube.size[1]
        return (self.ly - self.cube.frm[1]) / s if s else 0.5

    @property
    def fz(self):
        """0 at the front (-Z) of the cube, 1 at the back (local Z)."""
        s = self.cube.size[2]
        return (self.lz - self.cube.frm[2]) / s if s else 0.5

    @property
    def fx(self):
        """0 at the left (-X), 1 at the right (+X) of the cube."""
        s = self.cube.size[0]
        return (self.lx - self.cube.frm[0]) / s if s else 0.5

    def edge(self):
        """Distance in texels to the nearest edge of this face (0 = border row/column)."""
        return min(self.px, self.py, self.w - 1 - self.px, self.h - 1 - self.py)


Paint = namedtuple("Paint", "v chain alpha mask rgb glow", defaults=(None, None, None, None, None, None))
Paint.__doc__ = """What a face material returns (one per face, or a list composited in order).
  v      array (h, w) or number in [0, 1] -> position on the dense ramp (0 = darkest)
  chain  None = the model's primary chain; a ramp name ('pergaminho' = Tinta + Pergaminho), a single
         key ('0'), a list of keys (see Palette.chain), or a ramp derived with Model.ramp
  alpha  None = opaque; array (h, w) in [0, 1], cut at 0.5 (cards, ragged fur borders)
  mask   None = the whole face; bool array (h, w): this Paint covers only those texels (cracks, eyes)
  rgb    (color="free" only) array (h, w, 3) in sRGB 0..255: explicit colour, v and chain ignored.
         Build it in OKLab with ramp_color / mix / shade / tint and convert with to_rgb.
  glow   (color="free" only) bool array (h, w) or bool: these texels go to the glow mask"""


class Model:
    def __init__(self, ident, texture=64, nature="", k=1, steps=None, color="ramp", max_colors=None,
                 body=None, waive=None, head=None, focus=None, reference=None):
        """k: texels per model pixel. Author in pixels as always (sizes multiple of 1/k); the export
        multiplies the geometry by k, packs the UV k times denser and the mob JSON gets
        model.render_scale = 1/k so the mob keeps its size in the game.
        steps: size of the dense ramps (None = automatic, see Palette.dense).
        color: "ramp" (default, the old behaviour: every colour rounds to a step of the dense ramp) or
          "free" (new mobs: continuous colour along the ramp, derived ramps, explicit rgb, mixing).
        max_colors: None, or 64..256 to reduce the final PNG to that many colours (no dithering).
        body: body plan for the authoring warnings (BODIES); None = only the universal ones.
        waive: {warning_id: "why"} switches a warning off for this mob (the reason is required).
        head / focus: bone of the head (default "head" if it exists) / of the focal point when there is
          no head. reference: image for 00_vs_ref.png (path relative to art/ or absolute)."""
        assert k in (1, 2, 4), "k must be 1, 2 or 4"
        if color not in ("ramp", "free"):
            raise SystemExit(f"{ident}: color={color!r} (use 'ramp' ou 'free')")
        if max_colors is not None and not 64 <= max_colors <= 256:
            raise SystemExit(f"{ident}: max_colors={max_colors} (use None ou 64..256)")
        if body is not None and body not in BODIES:
            raise SystemExit(f"{ident}: body={body!r} (use um de {', '.join(BODIES)})")
        for wid, why in (waive or {}).items():
            if not (isinstance(why, str) and why.strip()):
                raise SystemExit(f"{ident}: waive[{wid!r}] precisa de justificativa (texto)")
        self.color = color
        self.max_colors = max_colors
        self.body = body
        self.waive = dict(waive or {})
        self.head = head
        self.focus = focus
        self.reference = reference
        self.derived: dict[str, dict] = {}       # Model.ramp registry
        self.gaits: list[dict] = []              # Model.gait declarations (filled at export)
        self.knees: dict[str, tuple] = {}        # Model.human_knees: shin bone -> (chain, lo, hi) on rot X
        self.reserved_area: Counter = Counter()  # texels per BASE ramp of the chains used (lore rule)
        self.id = ident
        self.tex = texture
        self.tex_h = texture                    # texture height (set by pack_uv; may be < tex when k > 1)
        self.nature = nature
        self.natures = parse_nature(nature) if nature else []
        self.k = k
        self.steps = steps
        self.bones: dict[str, Bone] = {}
        self.cubes: list[Cube] = []
        self.paints: dict[str, Callable] = {}
        self.face_paints: dict[str, Callable] = {}
        self.ramp_area: Counter = Counter()    # painted texels per ramp (filled by paint_texture; QA)
        self.anims: dict[str, "Anim"] = {}
        self.glow_keys: set = set()
        self.halos: list[dict] = []      # Model.halo registry (soft light drawn by the game, not the texture)
        self.mob_json: dict | None = None
        # img -> img: pele de estátua (mob com poleiro dormente). O build grava <id>_stone.png; o jogo desenha por cima
        # com a opacidade da pedra (StoneSkinLayer), sumindo no despertar.
        self.stone_skin: Callable | None = None
        # Variantes de textura do mesmo modelo (o jogo sorteia uma no nascimento): [(sufixo, setup)]. `setup()` muda o
        # estado lido pelos materiais antes de pintar; `tex_base_setup` volta ao padrão antes da textura principal.
        self.tex_variants: list = []
        self.tex_base_setup: Callable | None = None
        self.render_mul = 1.0            # escala visual extra (além de 1/k): mob menor com a mesma geometria e textura
        self.notes: list[str] = []
        self.preview: dict = {}          # overrides for the animation preview camera (view, size, scale, center)

    # ---- geometry
    def bone(self, name, parent=None, pivot=(0, 0, 0), rot=(0, 0, 0)):
        assert name not in self.bones, f"duplicate bone {name}"
        assert parent is None or parent in self.bones, f"unknown parent {parent}"
        self.bones[name] = Bone(name, parent, tuple(pivot), tuple(rot))
        return name

    def box(self, bone, name, frm, to, paint=None, pivot=None, rot=(0, 0, 0), tags=(), inflate=0.0):
        assert bone in self.bones, f"unknown bone {bone}"
        assert all(t >= f for f, t in zip(frm, to)), f"{name}: 'to' must not be smaller than 'from'"
        c = Cube(name, bone, tuple(frm), tuple(to), tuple(pivot) if pivot else None, tuple(rot), paint, set(tags), inflate)
        flat = sum(1 for s in c.size if s == 0)
        assert flat <= 1, f"{name}: only one axis may be zero (a card); got {c.size}"
        k = self.k
        assert all(abs(s * k - round(s * k)) < 1e-6 for s in c.size), \
            f"{name}: sizes must be multiples of {'1' if k == 1 else f'1/{k}'} px (got {c.size})"
        self.cubes.append(c)
        return c

    def card(self, bone, name, frm, to, paint=None, **kw):
        """Zero-thickness plane (fur, fringe, feathers, membrane): one axis of frm/to must be equal.
        Two-sided in the game (GeckoLib draws entities without culling). Box UV still emits both
        coincident faces, which would z-fight; GeoRpgMobRenderer draws only the north/east/up one, so
        that face is what both sides show (the back sees it mirrored). Paint both faces alike anyway."""
        assert sum(1 for f, t in zip(frm, to) if f == t) == 1, f"{name}: a card has exactly one flat axis"
        return self.box(bone, name, frm, to, paint, **kw)

    def mirror(self, mapping: dict[str, str], rename=lambda n: n):
        """Mirror bones (and their cubes) across X. mapping: {source_bone: new_bone}."""
        for src, dst in mapping.items():
            b = self.bones[src]
            parent = mapping.get(b.parent, b.parent)
            self.bone(dst, parent, (-b.pivot[0], b.pivot[1], b.pivot[2]), (b.rot[0], -b.rot[1], -b.rot[2]))
        for c in [c for c in self.cubes if c.bone in mapping]:
            piv = (-c.pivot[0], c.pivot[1], c.pivot[2]) if c.pivot else None
            self.box(mapping[c.bone], rename(c.name), (-c.to[0], c.frm[1], c.frm[2]), (-c.frm[0], c.to[1], c.to[2]),
                     c.paint, piv, (c.rot[0], -c.rot[1], -c.rot[2]), c.tags, c.inflate)

    def rest_min_y(self, bones):
        """Lowest point (rest pose, game space) of the cubes in these bones and their children."""
        geo = R.Geo(self.geo_json())
        sub = set()
        for b in bones:
            sub |= self.subtree(b)
        return min(P[:, 1].min() for P, uv, n, name in R.build_triangles(geo, {}) if name in sub) / self.k

    def subtree(self, bone):
        out = {bone}
        for b in self.bones.values():
            if b.parent in out or b.parent == bone:
                out.add(b.name)
        changed = True
        while changed:
            changed = False
            for b in self.bones.values():
                if b.parent in out and b.name not in out:
                    out.add(b.name)
                    changed = True
        return out

    def plant(self, bone, axis=0, lo=-80.0, hi=80.0, ground=0.0, iters=30):
        """Rest-pose solver: turns `bone` around one axis (0=x, 1=y, 2=z) until the lowest point of its
        subtree touches the ground. Use it for feet instead of guessing angles."""
        b = self.bones[bone]
        def f(a):
            r = list(b.rot); r[axis] = a; b.rot = tuple(r)
            return self.rest_min_y([bone]) - ground
        flo, fhi = f(lo), f(hi)
        if flo * fhi > 0:
            a = lo if abs(flo) < abs(fhi) else hi
            f(a)
            self.notes.append(f"plant({bone}): no ground contact between {lo} and {hi} deg, kept {a}")
            return a
        for _ in range(iters):
            mid = (lo + hi) / 2
            fm = f(mid)
            if (fm > 0) == (flo > 0):
                lo, flo = mid, fm
            else:
                hi = mid
        a = round((lo + hi) / 2, 2)
        f(a)
        return a

    # ---- painting
    def material(self, name):
        """Per-texel material (legacy): fn(t: Texel) -> palette key."""
        def deco(fn):
            assert name not in self.face_paints, f"material {name} already registered as face_material"
            self.paints[name] = fn
            return fn
        return deco

    def face_material(self, name):
        """Per-face material (continuous painter): fn(ctx: dict) -> Paint or [Paint, ...].
        ctx: cube, face, w, h (texels), px, py (texel column/row arrays, py=0 at the top of the image
        rect), X, Y, Z (local cube coordinates, model px), wx, wy, wz (world, rest pose, model px),
        fx, fy, fz (0..1 inside the cube), n (world normal, rest pose), edge (texels to the face border),
        k, chain (keys of the model's primary chain), model. Both kinds of material can coexist."""
        def deco(fn):
            assert name not in self.paints, f"material {name} already registered as material"
            fn._face = True
            self.face_paints[name] = fn
            return fn
        return deco

    def chain(self, spec=None):
        """Keys of a chain; None = the primary chain of the model's primary nature. For a derived
        ramp (Model.ramp) these are the keys of its BASE chain."""
        if spec is None:
            if not self.natures:
                raise SystemExit(f"{self.id}: Paint sem chain precisa de Model(nature=...)")
            return PAL.chain(self.natures[0].ramps[0])
        if isinstance(spec, str) and spec in self.derived:
            return list(self.derived[spec]["keys"])
        return PAL.chain(spec)

    def ramp(self, name, base, chroma=1.0, light=0.0, hue=0.0, warm=0.0):
        """Registers a chain DERIVED from a house chain, for this mob only (palette.json never changes).
        Every anchor of `base` is transformed in OKLab: chroma multiplies the chroma, light is added to
        L, hue turns (a, b) by that many degrees, warm pushes (a, b) towards orange (+) or blue (-),
        0.04 per unit. Use it as Paint(chain=name) or ramp_color(c, name, v).
        The ramp keeps its base: the lore rule (RESERVED) checks the base, not the final colour."""
        assert name not in self.derived, f"ramp {name} already registered"
        if plain(name) in PAL._plain or name in PAL.hex:
            raise SystemExit(f"{self.id}: m.ramp({name!r}) tem o nome de uma rampa da casa; use outro")
        keys = self.chain(base)
        labs = derive_labs(keys, chroma, light, hue, warm)
        self.derived[name] = dict(base=base, keys=keys, labs=labs)
        return name

    def dense(self, spec=None):
        """DenseRamp of a chain spec (house chain, key list or derived ramp)."""
        if isinstance(spec, str) and spec in self.derived:
            d = self.derived[spec]
            if "dense" not in d:
                d["dense"] = PAL.derived(d["keys"], d["labs"], self.steps)
            return d["dense"]
        return PAL.dense(self.chain(spec), self.steps)

    def _material(self, cube):
        """-> (fn, is_face_material)."""
        fn = cube.paint
        if isinstance(fn, str):
            if fn in self.face_paints:
                return self.face_paints[fn], True
            if fn not in self.paints:
                raise KeyError(f"{cube.name}: material {fn!r} is not registered")
            return self.paints[fn], False
        if fn is None:
            if "default" in self.face_paints:
                return self.face_paints["default"], True
            return self.paints.get("default", lambda t: "i"), False
        return fn, getattr(fn, "_face", False)

    # ---- animation
    def halo(self, bone, offset=(0, 0, 0), radius=6.0, color=(255, 214, 110), alpha=0.5, pulse=0.15,
             period=2.0, toward_camera=0.0):
        """A SOFT LIGHT (halo) the game draws around a bone: an additive camera-facing sprite that follows the
        bone through every animation and scales with the mob (client class HaloLayer). It is not texture
        paint: the texture only holds colour, the halo is what makes it shine. Several per bone are fine
        (a wide faint one plus a small hot one). offset: from the bone's pivot, in authoring px, in the
        bone's own frame (before its rotation). radius: half-size of the sprite, px. color: 0..255.
        alpha: peak opacity (additive: 0.3 faint, 0.8 strong). pulse: relative swing of alpha over
        `period` seconds. toward_camera: px, pushes the sprite towards the viewer so geometry in front
        of the bone does not cut it. Written to <id>_halo.json (values already multiplied by k)."""
        assert bone in self.bones, f"halo: unknown bone {bone}"
        self.halos.append(dict(bone=bone, offset=tuple(offset), radius=radius, color=tuple(color), alpha=alpha,
                               pulse=pulse, period=period, toward_camera=toward_camera))
        return self

    def halo_json(self):
        k = self.k
        out = []
        for h in self.halos:
            ox, oy, oz = h["offset"]
            out.append({"bone": h["bone"], "offset": [round(-ox * k, 3), round(oy * k, 3), round(oz * k, 3)],
                        "radius": round(h["radius"] * k, 3), "color": list(h["color"]), "alpha": h["alpha"],
                        "pulse": h["pulse"], "period": h["period"], "toward_camera": round(h["toward_camera"] * k, 3)})
        return {"halos": out}

    def anim(self, name, length, loop=False, fps=24):
        a = Anim(self, name, length, loop, fps)
        self.anims[name] = a
        return a

    def human_knees(self, *chains, lo=-150.0, hi=0.0):
        """Joelho de gente (dobra só para a frente do pé): cada chain é [coxa, canela, pé]. O leg_ik passa a limitar a
        rot X da canela a [lo, hi] (na autoria, canela com X positivo leva o pé para a FRENTE do joelho: perna de
        cachorro) e parte de uma dobra no sentido certo; o build e a folha de revisão medem a dobra contra a ponta do
        pé (forge/joelho.py) e avisam. Opt-in: pernas de jarrete (gárgulas, wendigo) dobram ao contrário de propósito.
        Declare antes de animar."""
        for ch in chains:
            assert len(ch) == 3 and all(b in self.bones for b in ch), f"human_knees: chain {ch} (coxa, canela, pé)"
            self.knees[ch[1]] = (list(ch), float(lo), float(hi))

    def gait(self, anim, enter=None, exit=None, stride=None, feet=None, dir="forward"):
        """Declares a locomotion animation as a GAIT (docs/FORJA_MOBS_V3.md 2.6). Declare them from the
        slowest to the fastest. At build time the engine measures it on the exported files: with feet
        (default: bones named foot/paw/tarsus/hoof or holding a cube tagged "foot") it measures the
        stride (how far the body moves per cycle for the planted feet not to skate) and the cycle; with
        no foot touching the ground (floating, crawling, flying) `stride` (blocks per cycle, at the
        model scale 1) is REQUIRED. enter/exit (blocks/tick) default to around the geometric mean of
        the natural speeds of this gait and the previous one. Writes model.gaits in the mob JSON.
        dir: where the body goes in this gait relative to where it faces ("forward", "back", "left", "right"):
        the game picks the gait by the real velocity measured against the body (a duelist circling the player
        sideways plays the side gait). Each direction is its own list, from the slowest to the fastest; a
        direction with no gait falls back to the forward ones."""
        assert anim in self.anims, f"gait: animation {anim!r} does not exist (declare after animating)"
        assert dir in GAIT_DIRS, f"gait {anim!r}: dir {dir!r} (use one of {', '.join(GAIT_DIRS)})"
        self.gaits.append(dict(anim=anim, enter=enter, exit=exit, stride=stride, feet=feet, dir=dir))
        return self

    def resolve_gaits(self, geo, anims):
        """Measures the declared gaits -> (list for the JSON, report dicts). Called by build()."""
        rows = []
        for d in self.gaits:
            name = d["anim"]
            feet = feet_of(self, d["feet"])
            meas = measure_gait(self, geo, anims, name, feet, move=GAIT_DIRS[d["dir"]]) if feet else {}
            touching = {f: r for f, r in meas.items() if r["contact"] > 0 and r["speed"] is not None}
            cycle = anims.length(name)
            measured = _median([r["speed"] for r in touching.values()])
            measured = None if measured is None else measured * cycle / 16.0
            if d["stride"] is not None:
                stride, source = float(d["stride"]), "manual"
            elif measured:
                stride, source = measured, "medida"
            else:
                raise SystemExit(f"{self.id}: gait {name!r}: nenhum pé toca o chão "
                                 f"(pés: {', '.join(feet) or 'nenhum'}). Mob que flutua, rasteja ou voa: "
                                 f"informe m.gait({name!r}, stride=<blocos por ciclo que a animação promete>)")
            rows.append(dict(anim=name, stride=stride, cycle=cycle, source=source, measured=measured,
                             feet=sorted(touching), all_feet=feet,
                             stance=_median([r["contact"] for r in touching.values()]),
                             lift=min((r["lift"] for r in touching.values()), default=None),
                             enter=d["enter"], exit=d["exit"], dir=d["dir"]))
        scale = float((self.mob_json or {}).get("scale", 1.0))
        for dname in GAIT_DIRS:                      # enter/exit only between gaits of the same direction
            group = [r for r in rows if r["dir"] == dname]
            for i in range(1, len(group)):
                a, b = group[i - 1], group[i]
                nat = lambda r: r["stride"] * scale / r["cycle"] / 20.0          # blocks/tick at rate 1
                mid = math.sqrt(nat(a) * nat(b))
                if b["enter"] is None:
                    b["enter"] = round(1.1 * mid, 3)
                if b["exit"] is None:
                    b["exit"] = round(min(0.9 * mid, b["enter"] * 0.95), 3)
        js = []
        for dname in GAIT_DIRS:
            for i, r in enumerate([r for r in rows if r["dir"] == dname]):
                g = {"anim": r["anim"], "stride": round(r["stride"], 3), "cycle": round(r["cycle"], 3)}
                if i > 0:
                    g["enter"], g["exit"] = r["enter"], r["exit"]
                if dname != "forward":
                    g["dir"] = dname
                js.append(g)
        return js, rows

    def gait_states(self, rows):
        """Estimated in-game speed per AI state and the gait/rate it gets. -> list of dicts."""
        mj = self.mob_json or {}
        attr = float(mj.get("speed", 0.25))
        scale = float(mj.get("scale", 1.0))
        mv = {**MOVEMENT_DEFAULTS, **mj.get("movement", {})}
        # nado e voo novo andam por velocidade direta: cruise_speed (blocos/s) x o modificador do estado
        cruise = float(mj.get("swim", {}).get("cruise_speed", 3.0) if "swim" in mj
                       else mj.get("model", {}).get("flight", {}).get("cruise_speed", 0.0))
        out = []
        rows = [r for r in rows if r.get("dir", "forward") == "forward"]
        if not rows:
            return out
        for state, label in (("stroll", "passeio"), ("chase", "perseguição")):
            v = cruise * mv[state] if cruise > 0 else ground_speed(attr, mv[state])
            active = 0
            for i in range(1, len(rows)):
                if v / 20.0 >= rows[i]["enter"]:
                    active = i
            r = rows[active]
            rate = v * r["cycle"] / (r["stride"] * scale)
            out.append(dict(state=state, label=label, speed=v, gait=r["anim"], rate=rate,
                            ok=RATE_OK[0] <= rate <= RATE_OK[1]))
        return out

    def taper_chain(self, parent, name, start, direction, segments, base, tip, bend=(0, 0, 0), branches=(),
                    paint=None, length=None, _depth=0):
        """A chain of bones (one box each) that thins from `base` to `tip` thickness: antler, horn, tail,
        finger, tentacle. start: pivot of the first bone (authoring layout, like any pivot); direction:
        where the chain points, in the frame of `parent` (a vector; the first bone gets the rest rotation
        that turns its +Y there); segments: number of segments (then `length` = total px) or a list of
        segment lengths; bend: rest rotation of every following segment relative to the previous one
        (curvature); branches: [(segment 1..n, direction in that segment's frame, n_segments)] start at the
        END of that segment. Sizes snap to multiples of 1/k. -> list of all bone names created."""
        k = self.k
        snap = lambda x: max(1.0 / k, round(x * k) / k)
        if isinstance(segments, int):
            assert length, "taper_chain: with segments=int give length= (total px)"
            lens = [length / segments] * segments
        else:
            lens = list(segments)
        lens = [snap(x) for x in lens]
        n = len(lens)
        d = np.asarray(direction, float)
        d = d / (np.linalg.norm(d) or 1.0)
        rx = math.degrees(math.asin(max(-1.0, min(1.0, d[2]))))
        rz = math.degrees(math.atan2(-d[0], d[1]))
        names = []
        piv = np.asarray(start, float)
        par = parent
        thick = []
        for i, L in enumerate(lens):
            t = base + (tip - base) * (i / max(n - 1, 1)) if n > 1 else base
            t = snap(t)
            thick.append(t)
            b = f"{name}_{i + 1}"
            rot = (round(rx, 3), 0.0, round(rz, 3)) if i == 0 else tuple(bend)
            self.bone(b, par, tuple(np.round(piv, 4)), rot)
            h = t / 2
            self.box(b, f"{b}:seg", (piv[0] - h, piv[1], piv[2] - h), (piv[0] + h, piv[1] + L, piv[2] + h), paint)
            names.append(b)
            par = b
            piv = piv + np.array([0.0, L, 0.0])
        for j, br in enumerate(branches):
            seg, bdir, bn = br[0], br[1], br[2]
            assert 1 <= seg <= n, f"taper_chain {name}: branch on segment {seg} of {n}"
            bstart = np.asarray(start, float) + np.array([0.0, sum(lens[:seg]), 0.0])
            blen = sum(lens[seg:seg + bn]) if seg < n else lens[-1] * bn
            blen = max(blen * 0.8, bn / k)
            names += self.taper_chain(f"{name}_{seg}", f"{name}_b{j + 1}", tuple(bstart), bdir, bn,
                                      thick[seg - 1] * 0.75, tip, bend, (), paint, blen, _depth + 1)
        return names

    def hang(self, bone):
        """Rest rotation that makes `bone` hang straight down (its local -Y = world down) whatever the
        rotations of its parents (the guide's counter_hang): the inverse of the parents' rest rotation.
        Use it for pelts, ears, trinkets; add follow_through in the animations for the sway."""
        Rp = np.eye(3)
        chain = []
        b = self.bones[bone].parent
        while b:
            chain.append(b)
            b = self.bones[b].parent
        for n in reversed(chain):
            Rp = Rp @ rot3(self.bones[n].rot)
        R = Rp.T
        y = math.degrees(math.asin(max(-1.0, min(1.0, -R[2, 0]))))
        x = math.degrees(math.atan2(R[2, 1], R[2, 2]))
        z = math.degrees(math.atan2(R[1, 0], R[0, 0]))
        self.bones[bone].rot = (round(x, 3), round(y, 3), round(z, 3))
        return self.bones[bone].rot

    def bones_like(self, *patterns):
        out = []
        for p in patterns:
            out += [b for b in self.bones if fnmatch.fnmatch(b, p) and b not in out]
        return out

    # ============================================================ export
    def pack_uv(self):
        k = self.k
        items = []
        for c in self.cubes:
            w, h, d = (int(math.floor(round(s * k, 4))) for s in c.size)
            items.append((c, 2 * (w + d), h + d))
        items.sort(key=lambda i: (-i[2], -i[1]))
        for tex in (self.tex, self.tex * 2, self.tex * 4):
            x = y = shelf = 0
            uv = {}
            for c, W, H in items:
                if x + W > tex:
                    x, y, shelf = 0, y + shelf, 0
                uv[id(c)] = (x, y)
                x += W
                shelf = max(shelf, H)
            if y + shelf <= tex:
                grew = tex != self.tex
                self.tex = tex
                self._uv_rows = y + shelf
                # k > 1: the height shrinks to the next power of two that holds the rows (the packer
                # fills the width first, so a square sheet would be mostly empty). k = 1 keeps the
                # square sheet so the old builds stay byte-identical.
                self.tex_h = tex if self.k == 1 else max(16, 1 << max(0, math.ceil(math.log2(self._uv_rows))))
                if grew:
                    self.notes.append(f"texture grew to {self.tex}x{self.tex_h} to fit the UV")
                return uv
        raise SystemExit("UV does not fit even in 4x texture; share UVs or simplify")

    def _k(self, x):
        """Authoring units -> emitted units (unchanged when k = 1, so old builds stay byte-identical)."""
        return x if self.k == 1 else round(x * self.k, 4)

    def geo_json(self):
        uv = self.pack_uv()
        K = self._k
        bones = []
        for b in self.bones.values():
            jb = {"name": b.name, "pivot": [K(-b.pivot[0]), K(b.pivot[1]), K(b.pivot[2])]}
            if b.parent:
                jb["parent"] = b.parent
            if any(b.rot):
                jb["rotation"] = [-b.rot[0], -b.rot[1], b.rot[2]]
            cubes = []
            for c in self.cubes:
                if c.bone != b.name:
                    continue
                s = c.size
                jc = {"origin": [K(round(-c.to[0], 4)), K(c.frm[1]), K(c.frm[2])], "size": [K(x) for x in s],
                      "uv": list(uv[id(c)])}
                if any(c.rot):
                    p = c.pivot or c.frm
                    jc["pivot"] = [K(-p[0]), K(p[1]), K(p[2])]
                    jc["rotation"] = [-c.rot[0], -c.rot[1], c.rot[2]]
                if c.inflate:
                    jc["inflate"] = K(c.inflate)
                cubes.append(jc)
            if cubes:
                jb["cubes"] = cubes
            bones.append(jb)
        lo, hi = self.bounds()
        k = self.k
        return {"format_version": "1.12.0", "minecraft:geometry": [{"description": {
            "identifier": f"geometry.{self.id}", "texture_width": self.tex, "texture_height": self.tex_h,
            "visible_bounds_width": round(k * max(hi[0] - lo[0], hi[2] - lo[2]) / 16 + 1, 1),
            "visible_bounds_height": round(k * (hi[1] - lo[1]) / 16 + 1, 1),
            "visible_bounds_offset": [0, round(k * (hi[1] + lo[1]) / 32, 2), 0]}, "bones": bones}]}

    def bounds(self):
        """Authoring-space bounds (model px), independent of k."""
        pts = np.array([p for c in self.cubes for p in (c.frm, c.to)], float)
        return pts.min(0), pts.max(0)

    def paint_texture(self, geo: R.Geo):
        """Paints every face. Legacy materials are called per texel with a Texel and return a key;
        face materials are called once per face with arrays and return Paint (see face_material)."""
        T, TH = self.tex, self.tex_h
        img = np.zeros((TH, T, 4), np.uint8)
        glow = np.zeros((TH, T, 4), np.uint8)
        mats = R.bone_matrices(geo, {})
        used = set()
        self.ramp_area = Counter()
        self.reserved_area = Counter()
        # per texel: which bone painted it (authoring QA renders id textures from it) and whether it is
        # an ACCENT (the secondary nature's ramps; focal_point counts them as attention pixels)
        self.texel_bone = np.full((TH, T), "", dtype=object)
        self.texel_accent = np.zeros((TH, T), bool)
        self.face_rects = []                     # (x, y, w, h) of every painted face in the texture
        acc = self.accent_ramps()
        self._accent_keys = {k_ for k_ in PAL.hex if PAL.ramp_name[k_] in acc}
        k = self.k
        geo_cubes = [(name, c) for name in geo.order for c in geo.bones[name]["cubes"]]
        by_bone = {}
        for c in self.cubes:
            by_bone.setdefault(c.bone, []).append(c)
        mine = [c for name in geo.order for c in by_bone.get(name, [])]
        assert len(mine) == len(geo_cubes)
        for cube, (bname, gc) in zip(mine, geo_cubes):
            fn, is_face = self._material(cube)
            cm = mats[bname] @ R.tr(*gc["pivot"]) @ R.rot_zyx(gc["rot"]) @ R.tr(*(-gc["pivot"]))
            for face, verts, uvs in R.cube_quads(gc, geo.tw, geo.th):
                u0, v0 = uvs[0]
                u1, v1 = uvs[1][0], uvs[3][1]
                if u1 == u0 or v1 == v0:
                    continue
                umin, umax = sorted((u0, u1))
                vmin, vmax = sorted((v0, v1))
                W, H = int(umax - umin), int(vmax - vmin)
                self.face_rects.append((int(umin), int(vmin), W, H))
                if is_face:
                    self._paint_face(fn, cube, face, verts, cm, u0, v0, u1, v1, int(umin), int(vmin), W, H,
                                     img, glow, used)
                    continue
                for j in range(H):
                    for i in range(W):
                        uc, vc = umin + i + 0.5, vmin + j + 0.5
                        a = (uc - u0) / (u1 - u0)
                        b = (vc - v0) / (v1 - v0)
                        P = verts[0] + a * (verts[1] - verts[0]) + b * (verts[3] - verts[0])
                        Pw = (cm @ np.r_[P, 1])[:3]
                        # local position in authoring coords (verts are already game space)
                        t = Texel(cube, face, i, j if face != "down" else H - 1 - j, W, H,
                                  float(Pw[0]) / k, float(Pw[1]) / k, float(Pw[2]) / k,
                                  float(P[0]) / k, float(P[1]) / k, float(P[2]) / k)
                        key = fn(t)
                        assert key in PAL.hex, f"{cube.name}/{face}: '{key}' is not a palette key"
                        used.add(key)
                        self.ramp_area[PAL.ramp_name[key]] += 1
                        self.reserved_area[PAL.ramp_name[key]] += 1
                        X, Y = int(umin) + i, int(vmin) + j
                        img[Y, X] = PAL.rgb(key) + (255,)
                        self.texel_bone[Y, X] = cube.bone
                        self.texel_accent[Y, X] = key in self._accent_keys
                        if key in self.glow_keys or ("glow" in cube.tags):
                            glow[Y, X] = PAL.rgb(key) + (255,)
        self.check_reserved()
        return Image.fromarray(img, "RGBA"), Image.fromarray(glow, "RGBA"), used

    def accent_ramps(self):
        """Ramps that are an ACCENT for this mob: the secondary nature's (and the natures' accent lists),
        minus the primary nature's own ramps."""
        if not self.natures:
            return set()
        prim, sec = self.natures[0], (self.natures[1] if len(self.natures) > 1 else None)
        acc = set(prim.accent) | (set(sec.ramps) | set(sec.accent) if sec else set())
        return acc - set(prim.ramps)

    def head_bone(self):
        """The head for the authoring previews and warnings: Model(head=...), else "head" if it exists."""
        if self.head:
            assert self.head in self.bones, f"Model(head={self.head!r}): bone does not exist"
            return self.head
        return "head" if "head" in self.bones else None

    def check_reserved(self):
        """Hard lore rule: reserved ramps only on the natures that own them (see RESERVED)."""
        mine = {n.name for n in self.natures}
        # free mode: only texels painted FROM A CHAIN count, by the chain's base keys (an explicit rgb
        # colour that happens to look like Mácula is not Mácula); ramp mode keeps the old count
        area = self.reserved_area if self.color == "free" else self.ramp_area
        bad = []
        for ramp, owners in RESERVED.items():
            if area.get(ramp) and not (mine & owners):
                bad.append(f"{ramp} ({area[ramp]} texels; só {' ou '.join(sorted(owners))})")
        if bad:
            raise SystemExit(f"{self.id}: rampa reservada fora da natureza '{self.nature or '(nenhuma)'}': "
                             + "; ".join(bad))

    def _paint_face(self, fn, cube, face, verts, cm, u0, v0, u1, v1, X0, Y0, W, H, img, glow, used):
        k = self.k
        jj, ii = np.mgrid[0:H, 0:W]
        a = (X0 + ii + 0.5 - u0) / (u1 - u0)
        b = (Y0 + jj + 0.5 - v0) / (v1 - v0)
        P = verts[0] + a[..., None] * (verts[1] - verts[0]) + b[..., None] * (verts[3] - verts[0])
        Pw = P @ cm[:3, :3].T + cm[:3, 3]
        n = cm[:3, :3] @ np.array(R.NORMALS[face], float)
        n = n / (np.linalg.norm(n) or 1.0)
        L = P / k
        size = cube.size
        frac = [(L[..., i] - cube.frm[i]) / size[i] if size[i] else np.full((H, W), 0.5) for i in range(3)]
        ctx = dict(cube=cube, face=face, w=W, h=H, px=ii, py=jj if face != "down" else H - 1 - jj,
                   X=L[..., 0], Y=L[..., 1], Z=L[..., 2], wx=Pw[..., 0] / k, wy=Pw[..., 1] / k, wz=Pw[..., 2] / k,
                   fx=frac[0], fy=frac[1], fz=frac[2], n=n,
                   edge=np.minimum.reduce([ii, jj, W - 1 - ii, H - 1 - jj]), k=k, chain=None, model=self)
        if self.natures:
            ctx["chain"] = self.chain(None)
        res = fn(ctx)
        paints = [res] if isinstance(res, Paint) else list(res)
        free = self.color == "free"
        rgb = np.zeros((H, W, 3), np.uint8)
        lab = np.zeros((H, W, 3))                # free mode: chain colours, converted once at the end
        direct = np.zeros((H, W, 3))             # free mode: explicit rgb
        is_direct = np.zeros((H, W), bool)
        alpha = np.zeros((H, W), bool)
        lit = np.zeros((H, W), bool)
        near = np.full((H, W), "", dtype="<U1")
        chained = np.zeros((H, W), bool)         # texel painted from a chain (counts for the lore rule)
        done = np.zeros((H, W), bool)
        glow_keys = list(self.glow_keys)
        tag_glow = "glow" in cube.tags
        for p in paints:
            assert isinstance(p, Paint), f"{cube.name}/{face}: a face material returns Paint, got {type(p)}"
            m = np.ones((H, W), bool) if p.mask is None else np.broadcast_to(np.asarray(p.mask, bool), (H, W))
            op = np.ones((H, W), bool) if p.alpha is None else \
                np.broadcast_to(np.asarray(p.alpha, float), (H, W)) >= 0.5
            if not free and (p.rgb is not None or p.glow is not None):
                raise SystemExit(f"{self.id}: {cube.name}/{face}: Paint(rgb=/glow=) só com Model(color='free')")
            pg = np.zeros((H, W), bool) if p.glow is None else np.broadcast_to(np.asarray(p.glow, bool), (H, W))
            if p.rgb is not None:
                col = np.broadcast_to(np.asarray(p.rgb, float), (H, W, 3))
                if not np.all(np.isfinite(col)):
                    raise ValueError(f"{cube.name}/{face}: rgb has NaN/inf")
                direct[m] = np.clip(col, 0, 255)[m]
                is_direct[m] = True
                near[m] = PAL.nearest_key(srgb_to_oklab(np.clip(col, 0, 255)))[m]     # report only
                chained[m] = False
                lit[m] = (pg | tag_glow)[m]           # an explicit colour has no anchor: glow= or the tag
            else:
                if p.v is None:
                    raise SystemExit(f"{self.id}: {cube.name}/{face}: Paint sem v nem rgb")
                v = np.broadcast_to(np.asarray(p.v, float), (H, W))
                if not np.all(np.isfinite(v)):
                    raise ValueError(f"{cube.name}/{face}: v has NaN/inf")
                D = self.dense(p.chain)
                if free:
                    lb = D.sample(v)
                    nk = D.nearest_key(lb)
                    lab[m] = lb[m]
                    is_direct[m] = False
                else:
                    idx = D.index(v)
                    nk = D.near[idx]
                    rgb[m] = D.rgb[idx][m]
                near[m] = nk[m]
                chained[m] = True
                lit[m] = (np.isin(nk, glow_keys) | tag_glow | pg)[m]
            alpha[m] = op[m]
            done |= m
        assert done.all(), f"{cube.name}/{face}: {int((~done).sum())} texels not covered by any Paint mask"
        if free:
            conv = np.rint(oklab_to_srgb(lab))
            rgb = np.where(is_direct[..., None], np.rint(direct), conv).astype(np.uint8)
        ys, xs = Y0 + jj, X0 + ii
        img[ys, xs, :3] = np.where(alpha[..., None], rgb, 0)
        img[ys, xs, 3] = np.where(alpha, 255, 0)
        self.texel_bone[ys, xs] = cube.bone
        self.texel_accent[ys, xs] = np.isin(near, list(self._accent_keys)) & alpha
        g = alpha & lit
        glow[ys, xs, :3] = np.where(g[..., None], rgb, 0)
        glow[ys, xs, 3] = np.where(g, 255, 0)
        for key, cnt in zip(*np.unique(near[alpha], return_counts=True)):
            used.add(str(key))
            self.ramp_area[PAL.ramp_name[str(key)]] += int(cnt)
        for key, cnt in zip(*np.unique(near[alpha & chained], return_counts=True)):
            self.reserved_area[PAL.ramp_name[str(key)]] += int(cnt)

    def anim_json(self):
        out = {}
        for a in self.anims.values():
            out[f"animation.{self.id}.{a.name}"] = a.export()
        return {"format_version": "1.8.0", "animations": out, "geckolib_format_version": 2}

    def build(self, out_dir):
        out_dir = Path(out_dir)
        out_dir.mkdir(parents=True, exist_ok=True)
        geo = self.geo_json()
        gp = out_dir / f"{self.id}.geo.json"
        gp.write_text(json.dumps(geo, indent=1), encoding="utf-8")
        g = R.Geo(gp)
        for suffix, setup in self.tex_variants:          # variantes primeiro: a textura principal fica por último (estado do QA)
            setup()
            vimg, vglow, _ = self.paint_texture(g)
            vimg.save(out_dir / f"{self.id}_{suffix}.png")
            if vglow.getbbox() is not None:
                vglow.save(out_dir / f"{self.id}_{suffix}_glowmask.png")
            if self.stone_skin:
                self.stone_skin(vimg).save(out_dir / f"{self.id}_{suffix}_stone.png")
        if self.tex_base_setup:
            self.tex_base_setup()
        img, glow, used = self.paint_texture(g)
        if self.max_colors:
            img, glow = quantize(img, glow, self.max_colors)
        self._glow_img = glow
        img.save(out_dir / f"{self.id}.png")
        has_glow = glow.getbbox() is not None
        if has_glow:
            glow.save(out_dir / f"{self.id}_glowmask.png")
        stone_path = out_dir / f"{self.id}_stone.png"
        if self.stone_skin:
            self.stone_skin(img).save(stone_path)
        elif stone_path.exists():
            stone_path.unlink()
        halo_path = out_dir / f"{self.id}_halo.json"
        if self.halos:
            halo_path.write_text(json.dumps(self.halo_json(), indent=2), encoding="utf-8")
            for suffix, _ in self.tex_variants:          # o HaloLayer procura <textura>_halo.json
                (out_dir / f"{self.id}_{suffix}_halo.json").write_text(halo_path.read_text(encoding="utf-8"), encoding="utf-8")
        elif halo_path.exists():
            halo_path.unlink()
        ap = out_dir / f"{self.id}.animation.json"
        ap.write_text(json.dumps(self.anim_json(), indent=1), encoding="utf-8")
        self.gait_rows = []
        if self.gaits:
            gj, self.gait_rows = self.resolve_gaits(g, R.Animations(ap))
            if self.mob_json and "model" in self.mob_json:
                self.mob_json["model"]["gaits"] = gj
        if self.mob_json:
            if self.k != 1 and "model" in self.mob_json:
                self.mob_json["model"]["render_scale"] = round(self.render_mul / self.k, 4)
            from .lab.balanco import numeros            # os números do balanço vencem os da ficha (BALANCO_COMBATE 6)
            numeros.por_cima(f"mob/{self.id}", self.mob_json)
            from . import pendente                     # ids que esperam parecer: fica o som instalado (pendente.py)
            fora = pendente.enxertar(self.id, self.mob_json)
            if fora:
                (out_dir / "pendente.json").write_text(json.dumps(fora, indent=1, ensure_ascii=False), encoding="utf-8")
                self.notes.append(f"{len(fora)} sons ou efeitos esperam parecer e não entram no jogo (pendente.json)")
            (out_dir / f"{self.id}.mob.json").write_text(json.dumps(self.mob_json, indent=2, ensure_ascii=False),
                                                          encoding="utf-8")
        return dict(geo=gp, anim=ap, tex=out_dir / f"{self.id}.png", used=used, glow=has_glow)


# ============================================================================ animation

def _smoothstep_keys(keys, t):
    """Catmull-Rom through key values (keys: sorted list of (t, np.array))."""
    ts = [k[0] for k in keys]
    i = max(0, min(len(keys) - 2, np.searchsorted(ts, t, side="right") - 1))
    t0, p1 = keys[i]
    t1, p2 = keys[i + 1]
    p0 = keys[i - 1][1] if i > 0 else p1 - (p2 - p1)
    p3 = keys[i + 2][1] if i + 2 < len(keys) else p2 + (p2 - p1)
    u = 0 if t1 == t0 else (t - t0) / (t1 - t0)
    u2, u3 = u * u, u * u * u
    return 0.5 * ((2 * p1) + (-p0 + p2) * u + (2 * p0 - 5 * p1 + 4 * p2 - p3) * u2 + (-p0 + 3 * p1 - 3 * p2 + p3) * u3)

EASE_ALIASES = {"in": "easeInSine", "out": "easeOutSine", "inout": "easeInOutSine", "sine": "easeInOutSine",
                "snap": "easeOutCubic", "windup": "easeInOutSine", "hit": "easeOutQuart", "settle": "easeOutBack"}


class Track:
    """Keyframes for one bone channel. Each key: (time, vec, ease) where ease shapes the segment ENDING at it.
    ease may be any GeckoLib easing name, an alias above, 'linear', 'smooth' (Catmull-Rom) or 'step'."""
    def __init__(self, default):
        self.keys: list = []
        self.layers: list = []          # additive functions f(t) -> vec (for scale: deltas, 0 = no change)
        self.default = np.array(default, float)

    def value(self, t):
        v = self.default.copy()
        if self.keys:
            ks = sorted(self.keys, key=lambda k: k[0])
            if t <= ks[0][0]:
                v = ks[0][1].copy()
            elif t >= ks[-1][0]:
                v = ks[-1][1].copy()
            else:
                for (t0, a, _), (t1, b, e) in zip(ks, ks[1:]):
                    if t0 <= t <= t1:
                        if e == "smooth":
                            v = _smoothstep_keys([(k[0], k[1]) for k in ks], t)
                        elif e == "step":
                            v = a.copy() if t < t1 else b.copy()
                        else:
                            u = R.ease(EASE_ALIASES.get(e, e) if e else "linear", (t - t0) / (t1 - t0) if t1 > t0 else 1)
                            v = a + (b - a) * u
                        break
        for f in self.layers:
            v = v + np.array(f(t), float)
        return v


class Anim:
    def __init__(self, model: Model, name, length, loop, fps):
        self.m, self.name, self.length, self.loop, self.fps = model, name, float(length), loop, fps
        self.tracks: dict[tuple, Track] = {}
        self.cuts: set = {0.0, float(length)}     # times that must exist as exact keys
        self.post: list = []                      # post-process passes f(anim)
        self._baked_cache = None                  # (fingerprint, data): baked() é caro (IK) e é pedido várias vezes
        self._export_cache = None
        self.root = None                          # deslocamento da entidade (Track, model px; ver set_root)

    def set_root(self, frames: dict, ease="inout"):
        """Root motion: quanto a ENTIDADE anda durante a animação, em model px no espaço do modelo (+X direita,
        -Z frente), cumulativo desde t=0. frames: {t: z} (só frente/trás: z NEGATIVO = andou para a frente),
        {t: (x, z)} ou {t: ((x, z), ease)}. Os pés plantados pelo `plant` do mob ficam no mundo (local = mundo -
        raiz), a prévia anda o chão por baixo e o mob emite o caminho no JSON (`root_ticks`): o jogo move o corpo
        pela animação em vez de empurrar por física (a "lunge" que patinava)."""
        tr = Track((0, 0, 0))
        for t, v in frames.items():
            e = ease
            if isinstance(v, tuple) and len(v) == 2 and isinstance(v[1], str):
                v, e = v
            x, z = (0.0, float(v)) if isinstance(v, (int, float)) else (float(v[0]), float(v[1]))
            tr.keys.append((float(t), np.array([x, 0.0, z]), e))
            self.cuts.add(round(float(t), 4))
        self.root = tr
        return self

    def root_at(self, t):
        """Deslocamento da entidade no instante t (model px, np.array x, 0, z); zero sem root motion."""
        return np.zeros(3) if self.root is None else self.root.value(t)

    def root_ticks(self, tick_of, scale=1.0):
        """O caminho da raiz para o JSON: [[tick, frente, direita], ...] em blocos, cumulativo, um ponto por tick
        onde muda (o Java interpola entre eles). tick_of(t) -> tick do JSON (o mob soma a transição)."""
        if self.root is None:
            return []
        out = []
        n = int(round(self.length * 20))
        for i in range(n + 1):
            r = self.root.value(i / 20.0)
            row = [tick_of(i / 20.0), round(-r[2] / 16.0 * scale, 3), round(r[0] / 16.0 * scale, 3)]
            if out and out[-1][1:] == row[1:]:
                continue
            if out and out[-1][0] == row[0]:
                out[-1] = row
                continue
            out.append(row)
        # o último ponto que mudou já é o destino; pontos parados no fim não acrescentam nada
        return out

    def _fingerprint(self):
        """Muda sempre que a animação muda (chave, camada, pós-processo, corte): invalida os caches."""
        return (self.length, self.loop, self.fps, len(self.tracks), len(self.post), len(self.cuts),
                sum(len(tr.keys) + len(tr.layers) for tr in self.tracks.values()),
                0 if self.root is None else len(self.root.keys))

    def _bones(self, target):
        if isinstance(target, (list, tuple)):
            out = []
            for t in target:
                out += self._bones(t)
            return out
        if any(ch in target for ch in "*?["):
            return self.m.bones_like(target)
        assert target in self.m.bones, f"anim {self.name}: unknown bone {target}"
        return [target]

    def track(self, bone, ch):
        ch = {"rot": "rotation", "pos": "position", "scale": "scale"}.get(ch, ch)
        key = (bone, ch)
        if key not in self.tracks:
            self.tracks[key] = Track((1, 1, 1) if ch == "scale" else (0, 0, 0))
        return self.tracks[key]

    def key(self, bones, ch, t, vec, ease=None):
        """Set a keyframe. vec: 3 values, or one number for uniform scale."""
        if isinstance(vec, (int, float)):
            vec = (vec, vec, vec)
        for b in self._bones(bones):
            self.track(b, ch).keys.append((float(t), np.array(vec, float), ease))
        self.cuts.add(round(float(t), 4))
        return self

    def keys(self, bones, ch, frames: dict, ease=None):
        """frames: {time: vec} or {time: (vec, ease)}."""
        for t, v in frames.items():
            if isinstance(v, tuple) and len(v) == 2 and isinstance(v[1], str):
                self.key(bones, ch, t, v[0], v[1])
            else:
                self.key(bones, ch, t, v, ease)
        return self

    def add(self, bones, ch, fn):
        """Additive procedural layer: fn(t) -> vec (or fn(t, i) with the index of the bone in the list)."""
        bl = self._bones(bones)
        for i, b in enumerate(bl):
            # pass the index only to fn(t, i); fn(t, ph=ph) binds a value by default and must keep it
            required = fn.__code__.co_argcount - len(fn.__defaults__ or ())
            f = (lambda t, i=i: fn(t, i)) if required == 2 else fn
            self.track(b, ch).layers.append(f)
        return self

    def sample(self, t):
        return {k: tr.value(t) for k, tr in self.tracks.items()}

    def times(self):
        n = max(1, int(round(self.length * self.fps)))
        ts = {round(self.length * i / n, 4) for i in range(n + 1)} | {round(c, 4) for c in self.cuts if 0 <= c <= self.length}
        return sorted(ts)

    def baked(self):
        """{(bone, ch): [(t, vec)]} densely sampled, then post-processed. Em cache enquanto a animação não muda
        (cada chamada devolve uma cópia: quem recebe pode mexer)."""
        fp = self._fingerprint()
        if self._baked_cache is None or self._baked_cache[0] != fp:
            self._baked_cache = (fp, self._bake())
        return {k: [(t, np.array(v, copy=True)) for t, v in seq] for k, seq in self._baked_cache[1].items()}

    def _bake(self):
        ts = self.times()
        data = {k: [(t, tr.value(t)) for t in ts] for k, tr in self.tracks.items()}
        for p in self.post:
            data = p(self, ts, data)
        if self.loop:   # close the loop exactly
            for k, seq in data.items():
                seq[-1] = (seq[-1][0], seq[0][1].copy())
        return data

    def export(self, tol_rot=0.08, tol_pos=0.015, tol_scale=0.002):
        key = (self._fingerprint(), tol_rot, tol_pos, tol_scale)
        if self._export_cache is None or self._export_cache[0] != key:
            self._export_cache = (key, self._export(tol_rot, tol_pos, tol_scale))
        return copy.deepcopy(self._export_cache[1])

    def _export(self, tol_rot, tol_pos, tol_scale):
        data = self.baked()
        bones = {}
        for (bone, ch), seq in data.items():
            tol = {"rotation": tol_rot, "position": tol_pos, "scale": tol_scale}[ch]
            keep = _decimate(seq, tol, self.cuts)
            vals = {}
            for t, v in keep:
                if ch == "rotation":
                    v = (-v[0], -v[1], v[2])
                elif ch == "position":      # model px -> emitted units (geometry is k times bigger)
                    v = (-v[0] * self.m.k, v[1] * self.m.k, v[2] * self.m.k)
                vals[_fmt_t(t)] = {"vector": [_r(x) for x in v]}
            if all(np.allclose(v, (1, 1, 1) if ch == "scale" else (0, 0, 0), atol=tol) for _, v in seq):
                continue
            bones.setdefault(bone, {})[ch] = vals
        out = {"loop": True} if self.loop else {}
        out["animation_length"] = self.length
        out["bones"] = bones
        return out


def _fmt_t(t):
    s = f"{t:.4f}".rstrip("0")
    return s + "0" if s.endswith(".") else s

def _r(x):
    x = round(float(x), 3)
    return 0 if x == 0 else (int(x) if x == int(x) else x)

def _decimate(seq, tol, cuts):
    """Drop samples that linear interpolation already reproduces (keeps cut times and endpoints)."""
    if len(seq) <= 2:
        return seq
    keep = [seq[0]]
    anchor = 0
    cutset = {round(c, 4) for c in cuts}
    for i in range(1, len(seq) - 1):
        t_i = round(seq[i][0], 4)
        # test whether skipping from anchor to i+1 stays within tolerance
        ta, va = seq[anchor]
        tb, vb = seq[i + 1]
        ok = t_i not in cutset
        if ok:
            for j in range(anchor + 1, i + 1):
                tj, vj = seq[j]
                u = (tj - ta) / (tb - ta)
                if np.max(np.abs(va + (vb - va) * u - vj)) > tol:
                    ok = False
                    break
        if not ok:
            keep.append(seq[i])
            anchor = i
    keep.append(seq[-1])
    return keep

# ============================================================================ motion helpers

TAU = 2 * math.pi

def wave(amp, period, phase=0.0, offset=0.0):
    """Sine helper for additive layers: returns f(t) -> amp*sin(2pi*(t/period) - phase) + offset (scalar)."""
    return lambda t: amp * math.sin(TAU * t / period - phase) + offset

def follow_through(anim: Anim, chain: list[str], driver: Callable, stiffness=60.0, damping=9.0, gain=1.0,
                   lag=0.06, axis=(1, 1, 0), ch="rotation"):
    """Secondary motion: each segment of a chain (tail, ears, growths) springs after a driver signal.
    driver(t) -> np.array(3): the motion the chain reacts to (e.g. -body rotation, body acceleration).
    Segment i follows the driver delayed by i*lag through a damped spring; the result is added
    to the chain's rotation as a post-process (so it also reacts to keyframed motion).
    Loops are simulated over several cycles so the start and end match."""
    def post(a: Anim, ts, data):
        dt = 1.0 / 240
        L = a.length
        cycles = 4 if a.loop else 1
        total = L * cycles
        n = int(total / dt) + 1
        for i, bone in enumerate(chain):
            x = np.zeros(3)
            v = np.zeros(3)
            rec = {}
            for s in range(n + 1):
                t = s * dt
                tl = (t - i * lag) % L if a.loop else max(0.0, t - i * lag)
                target = np.array(driver(min(tl, L)), float) * gain * np.array(axis, float)
                acc = stiffness * (target - x) - damping * v
                v += acc * dt
                x += v * dt
                if t >= total - L - 1e-9:
                    rec[round(t - (total - L), 4)] = x.copy()
            keys = np.array(sorted(rec))
            def at(t):
                j = int(np.argmin(np.abs(keys - t)))
                return rec[keys[j]]
            k = (bone, ch)
            base = data.get(k) or [(t, np.zeros(3)) for t in ts]
            data[k] = [(t, v0 + at(t)) for t, v0 in base]
        return data
    anim.post.append(post)

# ============================================================================ continuous painter helpers
# All of these work on v (the position on the dense ramp), never on RGB, so the colour never leaves
# the chain. They return OFFSETS to add to v (or masks), so they compose: v = base + face_shade + edge_ao.

def edge_ao(ctx, strength=0.12, width=1.0):
    """Darkens towards the border of the face (contact shadow at the seams between boxes).
    width in MODEL PIXELS (k-independent). Faces thinner than 3 texels are left alone."""
    if ctx["w"] < 3 or ctx["h"] < 3:
        return np.zeros((ctx["h"], ctx["w"]))
    d = (ctx["edge"] + 0.5) / ctx["k"]
    return -strength * (1.0 - np.clip(d / width, 0.0, 1.0))


def face_shade(ctx, top=0.06, bottom=-0.14, side=0.0):
    """Offset by face direction (rest-pose world normal): tops a bit lighter, undersides darker.
    The game's entity light already does this in part; keep it small."""
    ny = float(ctx["n"][1])
    return np.full((ctx["h"], ctx["w"]), top * max(ny, 0.0) + bottom * max(-ny, 0.0) + side * (1 - abs(ny)))


def grain(ctx, seed=0, amp=0.04):
    """Per-texel jitter in v (+-amp), one value per texel on the world grid. Small: it breaks up flat
    areas without turning into dithering (the old texture's problem was coin-flips between distant steps)."""
    s = 1.0 / ctx["k"]
    return (cell_rand(ctx["wx"], ctx["wy"], ctx["wz"], s, seed) - 0.5) * 2 * amp


def ragged(ctx, field, threshold, seed=0, roughness=0.18, freq=1.3):
    """Hard-edged mask: field + noise > threshold. For jagged borders between fur and skin, torn
    membranes and the alpha of cards. field: array (h, w), e.g. ctx['fy']."""
    n = noise3(ctx["wx"], ctx["wy"], ctx["wz"], freq, seed) - 0.5
    j = cell_rand(ctx["wx"], ctx["wy"], ctx["wz"], 1.0 / ctx["k"], seed + 1) - 0.5
    return (np.asarray(field, float) + (n + 0.2 * j) * roughness * 4) > threshold


# ============================================================================ painting utilities (V3)
# These return FIELDS or MASKS (arrays (h, w)), never colours, so they serve both colour modes.

def _coords(ctx, coords):
    return (ctx["X"], ctx["Y"], ctx["Z"]) if coords == "local" else (ctx["wx"], ctx["wy"], ctx["wz"])


def strands(ctx, axis=1, freq=1.2, length=3.0, length_var=0.5, seed=0, wave=0.5, hang=True, coords="local"):
    """Fur that does not read as wood grain: a field of individual strands. Each strand is a cell of a
    jittered lattice that is `1/freq` px across and `length` px along `axis` (0=X, 1=Y, 2=Z of the
    cube, or of the world with coords="world"), with its own length (+-length_var), its own tone and its
    own offset along the axis, and the strands wander sideways a little (wave), so no regular stripes.
    hang=True: strands grow from the root towards -axis (fur hanging down a box); False: towards +axis.
    -> dict(tone 0..1 per strand, tip 0..1 position along the strand (0 = root, 1 = tip), gap 0..1
    (1 = between strands), id 0..1 per strand)."""
    X, Y, Z = (np.asarray(a, float) for a in _coords(ctx, coords))
    P = [X, Y, Z]
    ax = [i for i in range(3) if i != axis]
    s = P[axis] * (1 if hang else -1)
    lo = noise3(X, Y, Z, 0.18, seed + 7) - 0.5
    u = P[ax[0]] * freq + wave * 2 * lo
    w = P[ax[1]] * freq + wave * 2 * (noise3(X, Y, Z, 0.18, seed + 8) - 0.5)
    y = s / max(length, 1e-6)
    ui, yi, wi = np.floor(u).astype(np.int64), np.floor(y).astype(np.int64), np.floor(w).astype(np.int64)
    best = np.full(u.shape, 9.0)
    tone = np.zeros(u.shape)
    tip = np.zeros(u.shape)
    sid = np.zeros(u.shape)
    cross = np.full(u.shape, 9.0)
    for i in (-1, 0, 1):
        for j in (-1, 0, 1, 2):
            for k in (-1, 0, 1):
                cu, cy, cw = ui + i, yi + j, wi + k
                fu = cu + _hash3(cu, cy, cw, seed)
                fw = cw + _hash3(cu, cy, cw, seed + 1)
                fy = cy + _hash3(cu, cy, cw, seed + 2)                     # the root, along the axis
                lf = 1.0 + length_var * 2 * (_hash3(cu, cy, cw, seed + 3) - 0.5)
                dy = (fy - y) / lf                                         # 0 at the root, 1 at the tip
                dc = np.hypot(u - fu, w - fw)
                out = np.maximum(0.0, -dy) + np.maximum(0.0, dy - 1.0)
                d = dc + 4.0 * out
                closer = d < best
                best = np.where(closer, d, best)
                cross = np.where(closer, dc, cross)
                tip = np.where(closer, np.clip(dy, 0, 1), tip)
                h = _hash3(cu, cy, cw, seed + 4)
                tone = np.where(closer, h, tone)
                sid = np.where(closer, _hash3(cu, cy, cw, seed + 5), sid)
    gap = np.clip(cross / 0.75, 0, 1) ** 2
    return dict(tone=tone, tip=tip, gap=gap, id=sid)


def drips(ctx, mask_src, length=2.0, seed=0, var=0.6, density=0.6):
    """Streaks running DOWN the face from the texels of mask_src (blood, lava, slime): each texel column
    gets its own length (length px +- var) and only some columns drip (density). On faces that look up
    or down nothing runs; the source itself is returned there. -> bool mask (h, w)."""
    src = np.broadcast_to(np.asarray(mask_src, bool), (ctx["h"], ctx["w"]))
    if abs(float(ctx["n"][1])) > 0.7 or ctx["h"] < 2:
        return src.copy()
    k = ctx["k"]
    # rows of the image grow downwards on side faces (py = 0 is the top)
    col = cell_rand(ctx["wx"], ctx["wy"] * 0, ctx["wz"], 1.0 / k, seed)
    drip_len = np.maximum(0, np.rint((length + var * 2 * (col - 0.5)) * k)).astype(int)
    on = cell_rand(ctx["wx"], ctx["wy"] * 0, ctx["wz"], 1.0 / k, seed + 1) < density
    order = np.argsort(ctx["py"], axis=0)                     # image rows top -> bottom
    out = src.copy()
    run = np.zeros(src.shape[1], int)                          # remaining length per column
    rows = order[:, 0] if order.ndim == 2 else order
    for r in rows:
        s = src[r]
        run = np.where(s, drip_len[r] * on[r], np.maximum(run - 1, 0))
        out[r] |= run > 0
    return out


def band(ctx, axis, at, width, ragged_amt=0.2, seed=0, coords="world"):
    """A stripe across the body (war paint, a scar, a brand): the slice |coord[axis] - at| < width/2,
    with a ragged edge (ragged_amt in px). axis 0/1/2 = x/y/z. -> bool mask (h, w)."""
    P = _coords(ctx, coords)
    n = (noise3(ctx["wx"], ctx["wy"], ctx["wz"], 1.4, seed) - 0.5) * 2 * ragged_amt
    return np.abs(np.asarray(P[axis], float) - at + n) < width / 2


# ============================================================================ kinematics (V3, Frente 2)
# Promoted from wendigo_a3.py: forward kinematics with GeckoLib rules, foot IK as a post-process over
# the baked frames, and a step-cycle generator for any number of legs.

def _rot9(x, y, z):
    """rot3 em nove números soltos (linhas): o IK chama isto centenas de milhares de vezes por mob."""
    x, y, z = math.radians(x), math.radians(y), math.radians(z)
    cx, sx, cy, sy, cz, sz = math.cos(x), math.sin(x), math.cos(y), math.sin(y), math.cos(z), math.sin(z)
    return (cz * cy, cz * sy * sx - sz * cx, cz * sy * cx + sz * sx,
            sz * cy, sz * sy * sx + cz * cx, sz * sy * cx - cz * sx,
            -sy, cy * sx, cy * cx)


def rot3(r):
    """Rotation matrix of authoring-space Euler angles (deg), applied Z, then Y, then X."""
    return np.array(_rot9(float(r[0]), float(r[1]), float(r[2]))).reshape(3, 3)


class FK:
    """Forward kinematics in authoring space, same rules as GeckoLib (checked against render.py).
    pose: {(bone, "rotation"|"position"): vec} (animation values, added to the rest)."""

    def __init__(self, m):
        self.m = m

    def chain(self, bone):
        out = []
        while bone:
            out.append(bone)
            bone = self.m.bones[bone].parent
        return out[::-1]

    def mat(self, chain, pose, start=None):
        """Matriz 4x4 da cadeia (da raiz para a ponta). start: matriz já acumulada dos ossos de cima."""
        if start is None:
            a, b, c, d, e, f, g, h, i, tx, ty, tz = 1.0, 0.0, 0.0, 0.0, 1.0, 0.0, 0.0, 0.0, 1.0, 0.0, 0.0, 0.0
        else:
            (a, b, c, tx), (d, e, f, ty), (g, h, i, tz) = start[:3].tolist()
        bones = self.m.bones
        for n in chain:
            bone = bones[n]
            rx, ry, rz = bone.rot
            r = pose.get((n, "rotation"))
            if r is not None:
                rx, ry, rz = rx + float(r[0]), ry + float(r[1]), rz + float(r[2])
            px, py, pz = bone.pivot
            r0, r1, r2, r3, r4, r5, r6, r7, r8 = _rot9(rx, ry, rz)
            ox = px - (r0 * px + r1 * py + r2 * pz)
            oy = py - (r3 * px + r4 * py + r5 * pz)
            oz = pz - (r6 * px + r7 * py + r8 * pz)
            o = pose.get((n, "position"))
            if o is not None:
                ox, oy, oz = ox + float(o[0]), oy + float(o[1]), oz + float(o[2])
            tx, ty, tz = (tx + a * ox + b * oy + c * oz, ty + d * ox + e * oy + f * oz, tz + g * ox + h * oy + i * oz)
            a, b, c, d, e, f, g, h, i = (
                a * r0 + b * r3 + c * r6, a * r1 + b * r4 + c * r7, a * r2 + b * r5 + c * r8,
                d * r0 + e * r3 + f * r6, d * r1 + e * r4 + f * r7, d * r2 + e * r5 + f * r8,
                g * r0 + h * r3 + i * r6, g * r1 + h * r4 + i * r7, g * r2 + h * r5 + i * r8)
        return np.array(((a, b, c, tx), (d, e, f, ty), (g, h, i, tz), (0.0, 0.0, 0.0, 1.0)))

    def point(self, bone, pose, p=None):
        M = self.mat(self.chain(bone), pose)
        return (M @ np.r_[self.m.bones[bone].pivot if p is None else p, 1])[:3]


KNEE_SEED = 15.0          # graus: de onde o joelho de gente parte no IK (já dobrado para a frente do pé)


def leg_ik(anim, legs, reg=0.04, iters=14):
    """Foot IK as a post-process (after keys, layers and follow_through): for every baked frame, the
    joints of the leg are solved (Gauss-Newton, finite differences) so its end point sits at base + offset
    and, optionally, the last bone keeps a pitch, staying close to the keyed angles.
    legs: list of dicts, one per leg (2 to 4 segments, any body plan):
      chain    [bones, root side first]                       (required)
      target   fn(t) -> None | (offset xyz, pitch deg | None[, weight 0..1[, yaw deg | None]])   (required)
               yaw: where the last bone points on the ground (rot Y of the authoring, like a bone rot), for a
               planted foot that must not spin when the hips twist; needs a yaw dof (e.g. (thigh, "rot", 1))
      end      point on the last bone, rest-pose authoring coords (default: its pivot); e.g. a toe tip
      base     absolute point the offset is added to (default: where `end` is in the rest pose)
      dofs     [(bone, "rot"|"pos", axis)] (default: first bone rot X and Z, the others rot X)
      forward  local direction of the last bone that the pitch is measured on (default (0, 0, -1))
      limits   {(bone, "rot"|"pos", axis): (lo, hi)} joint limits (projected each iteration); default: the
               knees declared with m.human_knees (shin rot X <= 0), which also start the solve already bent the
               right way (from a straight leg the solver could pick the mirrored, dog-leg solution)"""
    m = anim.m
    fk = FK(m)
    prepared = []
    for leg in legs:
        chain = list(leg["chain"])
        assert 2 <= len(chain) <= 4, f"leg_ik: chain of 2 to 4 bones, got {chain}"
        for a, b in zip(chain, chain[1:]):
            assert m.bones[b].parent == a, f"leg_ik: {b} is not a child of {a}"
        last = chain[-1]
        end = np.r_[leg.get("end") if leg.get("end") is not None else m.bones[last].pivot, 1.0]
        dofs = leg.get("dofs") or ([(chain[0], "rot", 0), (chain[0], "rot", 2)] + [(b, "rot", 0) for b in chain[1:]])
        full = fk.chain(last)
        base = np.asarray(leg["base"], float) if leg.get("base") is not None else (fk.mat(full, {}) @ end)[:3]
        fwd = np.asarray(leg.get("forward", (0.0, 0.0, -1.0)), float)
        limits = leg.get("limits")
        if limits is None:
            limits = {(b, "rot", 0): (lo, hi) for b, (ch, lo, hi) in getattr(m, "knees", {}).items() if b in chain}
        lo = np.array([limits.get(d, (-np.inf, np.inf))[0] for d in dofs], float)
        hi = np.array([limits.get(d, (-np.inf, np.inf))[1] for d in dofs], float)
        # partida dobrada: um joelho limitado a <= 0 que começa reto (ou do lado errado) parte de -KNEE_SEED
        seed = np.array([-KNEE_SEED if (h == 0.0 and lo_ < -KNEE_SEED) else np.nan for lo_, h in zip(lo, hi)])
        prepared.append((leg["target"], full, end, dofs, base, fwd, lo, hi, seed))

    def post(a, ts, data):
        for target, full, end, dofs, base, fwd, lo, hi, seed in prepared:
            keys = sorted({(b, "rotation" if ch == "rot" else "position") for b, ch, ax in dofs})
            for k in keys:
                data.setdefault(k, [(t, np.zeros(3)) for t in ts])
            idx = [((b, "rotation" if ch == "rot" else "position"), ax) for b, ch, ax in dofs]
            scl = np.array([10.0 if k[1] == "rotation" else 1.0 for k, ax in idx])
            step = np.array([0.2 if k[1] == "rotation" else 0.02 for k, ax in idx])
            for i, t in enumerate(ts):
                tgt = target(t)
                if tgt is None:
                    continue
                off, pitch = tgt[0], tgt[1]
                wgt = tgt[2] if len(tgt) > 2 else 1.0
                if wgt <= 0:
                    continue
                goal = base + np.asarray(off, float)
                pose = {k: v[i][1] for k, v in data.items()}
                q0 = np.array([pose[k][ax] for k, ax in idx])

                def apply(q):
                    p = dict(pose)
                    for (k, ax), val in zip(idx, q):
                        v = np.array(p[k], float)
                        v[ax] = val
                        p[k] = v
                    return p

                # os ossos acima do primeiro que o IK mexe não mudam dentro do quadro: uma conta só
                cut = min(full.index(k[0]) for k, ax in idx)
                above, below = fk.mat(full[:cut], pose), full[cut:]
                sp = None if pitch is None else math.sin(math.radians(pitch))
                yaw = tgt[3] if len(tgt) > 3 else None
                dyaw = None if yaw is None else rot3((0.0, yaw, 0.0)) @ fwd

                def res(q):
                    M = fk.mat(below, apply(q), above)
                    r = [(M @ end)[:3] - goal]
                    f = M[:3, :3] @ fwd
                    if sp is not None:
                        r.append([3.0 * (f[1] - sp)])
                    if dyaw is not None:
                        # a ponta no chão (x, z) contra a direção pedida: zero só apontando para lá (não ao contrário)
                        h = math.hypot(f[0], f[2]) or 1.0
                        r.append([3.0 * (f[0] / h - dyaw[0]), 3.0 * (f[2] / h - dyaw[2])])
                    r.append(reg * (q - q0) / scl)
                    return np.concatenate(r)

                q = np.clip(q0, lo, hi)
                q = np.where(~np.isnan(seed) & (q > seed), seed, q)
                n = len(q)
                for _ in range(iters):
                    r = res(q)
                    J = np.empty((len(r), n))
                    for j in range(n):
                        dq = np.zeros(n)
                        dq[j] = step[j]
                        J[:, j] = (res(q + dq) - r) / step[j]
                    st = np.linalg.solve(J.T @ J + 1e-3 * np.eye(n), -J.T @ r)
                    qn = np.clip(q + st, lo, hi)
                    st = qn - q
                    q = qn
                    if np.abs(st).max() < 0.005:
                        break
                q = np.clip(q0 + (q - q0) * wgt, lo, hi)
                p = apply(q)
                for k in keys:
                    data[k][i] = (t, p[k])
        return data
    anim.post.append(post)


def step_path(L, phase, stride, lift, stance=0.6, toe_pitch=0.0, pitch=0.0, lift_pow=0.8):
    """One foot of a step cycle (in place): -> fn(t) -> (offset, pitch). stride = how far the BODY moves
    per cycle (model px); during contact the foot slides back stride * stance (so it stays glued to a
    ground moving at stride / cycle). Swing: lift with sin^lift_pow, smooth reach forward, the toe
    pitches by toe_pitch. phase: where in the cycle (0..1) the contact of this foot starts.
    pitch=None leaves the pitch of the last bone to the keys."""
    S = stride * stance

    def fn(t):
        u = ((t / L) + phase) % 1.0
        if u < stance:
            return np.array([0.0, 0.0, -S / 2 + S * (u / stance)]), pitch
        v = (u - stance) / (1 - stance)
        e = v * v * (3 - 2 * v)
        y = lift * math.sin(math.pi * v) ** lift_pow
        p = None if pitch is None else pitch + toe_pitch * math.sin(math.pi * v)
        return np.array([0.0, y, S / 2 - S * e]), p
    return fn


def step_cycle(anim, legs, stride, lift, stance=0.6, toe_pitch=0.0, reg=0.04):
    """Step cycle for N legs (biped, quadruped, 6 or 8 legs): each leg slides back on the ground during
    its contact and swings forward in the air, then leg_ik solves its joints. No bone names are assumed.
    legs: list of dicts with `chain` and `phase` (0..1, start of contact; e.g. biped 0 / 0.5, alternating
      tetrapod 0 / 0.5 per group) plus any leg_ik key (end, base, dofs, forward) and optional overrides
      `stride`, `lift`, `stance`, `toe_pitch`, `pitch` (stance pitch of the last bone; None = free).
    stride: body advance per cycle (model px), same meaning as the "gaits" stride (in blocks) in the JSON.
    Returns the list of foot path functions (to drive the body from them if you want)."""
    L = anim.length
    out, ik = [], []
    for leg in legs:
        fn = step_path(L, leg.get("phase", 0.0), leg.get("stride", stride), leg.get("lift", lift),
                       leg.get("stance", stance), leg.get("toe_pitch", toe_pitch), leg.get("pitch", 0.0))
        out.append(fn)
        spec = {k: v for k, v in leg.items() if k in ("chain", "end", "base", "dofs", "forward")}
        spec["target"] = fn
        ik.append(spec)
    leg_ik(anim, ik, reg=reg)
    return out


# ---- gait measurement (m.gait) ----
FOOT_WORDS = ("foot", "paw", "tarsus", "hoof")
GROUND_TOL = 0.3          # model px: a foot this close to the ground is in contact
# Vanilla ground speed (LivingEntity.travel, Mob.setSpeed, MoveControl; 1.21.1 sources): zza = 0.98 s,
# acceleration = zza * s (friction 0.6 cancels in getFrictionInfluencedSpeed), velocity kept x0.546 per
# tick -> steady displacement 0.98 s^2 / (1 - 0.546) blocks/tick, s = attribute x goal modifier.
GROUND_K = 0.98 / (1 - 0.6 * 0.91)
MOVEMENT_DEFAULTS = {"stroll": 0.8, "chase": 1.15, "return_home": 1.2}
RATE_OK = (0.6, 1.8)      # outside this the gait warns ("falta marcha")


def ground_speed(attr, modifier):
    """Blocks per second of a vanilla mob on normal ground."""
    s = attr * modifier
    return 20.0 * GROUND_K * s * s


def feet_of(model, feet=None):
    """Foot bones: the ones given, else bones whose name says foot/paw/tarsus/hoof or that hold a cube
    tagged "foot"."""
    if feet:
        missing = [f for f in feet if f not in model.bones]
        assert not missing, f"gait: unknown foot bones {missing}"
        return list(feet)
    tagged = {c.bone for c in model.cubes if "foot" in c.tags}
    return [b for b in model.bones if any(w in b.lower() for w in FOOT_WORDS) or b in tagged]


GAIT_DIRS = {"forward": (0.0, 0.0, -1.0), "back": (0.0, 0.0, 1.0), "right": (1.0, 0.0, 0.0),
             "left": (-1.0, 0.0, 0.0)}      # where the body goes, model space (the mob faces -Z, its right is +X)


def measure_gait(model, geo, anims, name, feet, n=96, move=(0.0, 0.0, -1.0)):
    """Measures a locomotion animation from the EXPORTED files (GeckoLib rules). -> {foot: dict(contact
    fraction, speed = horizontal slide speed during contact in model px/s, lift = max clearance in the
    swing in model px)}. stride (model px per cycle) = slide speed x cycle = how far the body must move
    per cycle for the planted foot not to skate.
    Contact = the lowest point of the foot is on the ground (GROUND_TOL) AND its contact patch (the
    vertices within GROUND_TOL of the lowest) moves backwards (+Z, the mob walks to -Z): a foot that
    scrapes the ground while it swings forward is dragging, not standing (the lift warning says so)."""
    k = model.k
    L = anims.length(name)
    ts = [L * i / n for i in range(n)]
    per = {}
    for t in ts:
        pose = anims.pose(name, t)
        tris = R.build_triangles(geo, pose)
        mats = R.bone_matrices(geo, pose)
        for f in feet:
            pts = [P for P, uv, nn, b in tris if b == f]
            if not pts:
                continue
            V = np.concatenate(pts)
            low = V[:, 1].min() / k
            patch = V[V[:, 1] / k <= low + GROUND_TOL]
            Minv = np.linalg.inv(mats[f])
            local = (np.c_[patch, np.ones(len(patch))] @ Minv.T)[:, :3].mean(0)
            per.setdefault(f, []).append((low, local, mats[f]))
    out = {}
    dt = L / n
    for f, rows in per.items():
        low = np.array([r[0] for r in rows])
        # a point FIXED on the foot (the mean contact patch in the bone frame): it does not jump between
        # heel and toe like the lowest vertex does on a big flat foot
        on = low <= GROUND_TOL
        ref = np.mean([r[1] for r, o in zip(rows, on) if o] or [rows[0][1]], axis=0)
        W = np.array([(r[2] @ np.r_[ref, 1])[:3] / k for r in rows])
        px, pz = W[:, 0], W[:, 2]
        vx_ = (np.roll(px, -1) - np.roll(px, 1)) / (2 * dt)
        vz = (np.roll(pz, -1) - np.roll(pz, 1)) / (2 * dt)
        along = vx_ * move[0] + vz * move[2]         # a planted foot slides against the way the body goes
        contact = (low <= GROUND_TOL) & (along < 0.5)
        if not contact.any():
            out[f] = dict(contact=0.0, speed=None, lift=float(low.min()))
            continue
        c2 = np.r_[contact, contact]                 # longest cyclic run of contact frames
        best = run = end = 0
        for i, cc in enumerate(c2):
            run = run + 1 if cc else 0
            if run > best:
                best, end = run, i
        best = min(best, n)
        start = end - best + 1
        idx = [(start + j) % n for j in range(best)]
        tt = np.array([ts[i] + (L if start + j >= n else 0.0) for j, i in enumerate(idx)])
        speed = None
        if best >= 3:
            vx = np.polyfit(tt, px[idx], 1)[0]
            vzz = np.polyfit(tt, pz[idx], 1)[0]
            speed = float(np.hypot(vx, vzz))
        swing = ~contact
        out[f] = dict(contact=best / n, speed=speed, lift=float(low[swing].max()) if swing.any() else 0.0)
    return out


def _median(xs):
    xs = [x for x in xs if x is not None]
    return float(np.median(xs)) if xs else None


def eye(ctx, center, radius=1.0, depth=0.85, pupil=0.3, highlight=True, glow=True, color="w", around=None):
    """An eye that looks at you (color="free" only): a deep dark orbit as a 3D field around `center`
    (rest-pose world position, model px), a small pupil of `color` (palette key or OKLab) with a halo,
    and one texel of highlight above it. Paint it over the face's base (it covers only the orbit).
    depth 0..1: how dark the bottom of the orbit is; around: OKLab of the surrounding skin/bone for the
    rim of the orbit (default: a dark neutral). -> Paint (mask = the orbit, glow = pupil + highlight)."""
    if ctx["model"].color != "free":
        raise SystemExit(f"{ctx['model'].id}: eye() só com Model(color='free')")
    c = np.asarray(center, float)
    d = np.sqrt((ctx["wx"] - c[0]) ** 2 + (ctx["wy"] - c[1]) ** 2 + (ctx["wz"] - c[2]) ** 2)
    orbit = d < radius
    dark = lab_of((14, 11, 16))
    rim = dark if around is None else np.asarray(around, float)
    t = np.clip(d / max(radius, 1e-6), 0, 1)
    col = mix(dark, rim, smoothstep(0.55, 1.0, t) * (1 - depth) + smoothstep(0.85, 1.0, t) * depth * 0.6)
    pc = lab_of(color) if isinstance(color, str) else np.asarray(color, float)
    pmask = d < pupil
    halo = (d >= pupil) & (d < pupil * 1.9)
    col = np.where(halo[..., None], mix(dark, pc, 0.35), col)
    col = np.where(pmask[..., None], np.broadcast_to(pc, col.shape), col)
    lit = pmask | halo                       # the halo glows too, at its darker colour (a soft bloom)
    if highlight and orbit.any():
        # the texel closest to a point just above the pupil: the catch light
        hp = c + np.array([0.0, pupil * 0.9 + 0.5 / ctx["k"], 0.0])
        dh = np.sqrt((ctx["wx"] - hp[0]) ** 2 + (ctx["wy"] - hp[1]) ** 2 + (ctx["wz"] - hp[2]) ** 2)
        dh = np.where(orbit, dh, np.inf)
        j = np.unravel_index(np.argmin(dh), dh.shape)
        if np.isfinite(dh[j]) and dh[j] < radius:
            hl = np.zeros_like(orbit)
            hl[j] = True
            col = np.where(hl[..., None], np.broadcast_to(lab_of("g"), col.shape), col)
            lit |= hl
    return Paint(rgb=to_rgb(col), mask=orbit, glow=(lit & orbit) if glow else None)
