"""Surface materials shared by the pixel forge (2D icons), the block forge and the element models
(3D held items, harvest nodes), and later the FX forge V2 (docs/FORJA_ITENS_V3.md, 2.1 and 3.3).

Shared module: imports only forge.color (never mobs/, pixel/, block/ or fx/).

A material is a function  fn(field, ramp, **params) -> Surface  registered with @material("name").
`field` is a SurfaceField: the same shape in both worlds, so the same `metal` paints the icon and the
3D model of one sword and the two look like the same object.
    2D sprite part:  built by the pixel forge from the part mask (edge distance, normal from the
                     height profile, u/v along and across the part's main axis)
    3D face:         built from the mob forge face context by from_face_ctx (step 3)
`ramp` is a DenseRamp (forge.color): materials sample it CONTINUOUSLY with field.sample(ramp, t), which
also applies the sprite's hue shift (dark = cold, light = warm). They never pick palette keys.
Surface.color is OKLab (h, w, 3); Surface.glow a bool mask or None.

Every material accepts wear (0..1) and tint=(colour, amount) (dirt, frost); colour is a palette key, an
RGB triple or an OKLab triple.

Materials (section 3.3):
    plain       light only (the default when a part has no material)
    metal       hard specular BAND along the axis, crisp terminator, 1-px bright edge on the lit side,
                dark reflection on the far side          params: band (0..1 across, lit side), polish
    metal_worn  metal + low-contrast wear blotches
    gold, brass metal with the shadow pulled to red-brown
    wood        grain along the axis (continuous lines with a wave), rare knots       params: knots, freq
    leather     wrap: periodic diagonal bands with a 1-px shadow between turns        params: period, slant
    cloth       broad soft folds, no specular                                         params: folds
    glass       1-px light rim on the lit border, dark see-through inside, inverted-L reflection
    liquid      depth gradient, light meniscus on the top row, optional bubbles       params: bubbles
    crystal     facets (from the part normals), lighter core, bright edges            params: core
    crust       baked crust: toasted top, pores, light flour dust                     params: pores, flour
    bone, stone, fur
    bark        tree bark: dark furrows running along the axis between lighter ridges, a few
                light flecks (lichen, worn ridge tops)        params: furrow, ridge
    end_grain   cut end of a log: growth rings around the pith, bark rim, a radial check (crack)
                needs field.extra: r (texels from the log axis), R (radius in texels)  params: period
    painted     paint over wood: flat colour with brush strokes along the axis, chipped at the
                edges where the wood shows                    params: under (ramp of the wood), chip
    plaster     lime render: soft low clusters, rare hairline crack, a little dirt at the bottom
    glass_block thick glass: cool interior, light rim, two slanted streaks; alpha < 1 (translucent)
    metal_forged hammered iron: small facets (hammer marks), dark forge scale, light only on the
                lit edge, no polished band

Example:
    from forge.materials import MATERIALS
    surf = MATERIALS["metal"](field, sprite.dense("aco_frio"), wear=0.2)
"""
from __future__ import annotations

from dataclasses import dataclass, field as dc_field
from typing import Callable

import numpy as np

from .color import hue_shifted, lab_of, mix, shade, srgb_to_oklab, tint as _tint

LIGHT = np.array([-1.0, -1.0, 1.3])               # light from top-left-front (x right, y DOWN, z to viewer)
LIGHT = LIGHT / np.linalg.norm(LIGHT)
LIGHT2D = np.array([-1.0, -1.0]) / np.sqrt(2.0)


@dataclass
class SurfaceField:
    """What a material sees of a surface. Arrays are (h, w); normal is (h, w, 3).
    I: the raw light term (normal . light + bias), about 0.2..1.0; tone() maps it to 0..1.
    u: 0..1 along the main axis (0 = start). v: -1..1 across it, +1 on the side facing the light.
    au, av: the same in texels (for periodic patterns). y: 0..1 top to bottom inside the mask."""
    mask: np.ndarray
    edge: np.ndarray
    normal: np.ndarray
    I: np.ndarray
    u: np.ndarray
    v: np.ndarray
    au: np.ndarray
    av: np.ndarray
    y: np.ndarray
    axis: tuple = (0.0, -1.0)
    texel: float = 1.0                   # model px per texel (2D sprite = 1; 3D with k=2 = 0.5)
    hue_shift: tuple = (-12, 8)
    seed: int = 0
    extra: dict = dc_field(default_factory=dict)

    @property
    def shape(self):
        return self.mask.shape

    def tone(self, lo=0.18, hi=0.95):
        """Light term -> ramp position 0..1."""
        return np.clip((self.I - lo) / (hi - lo), 0.0, 1.0)

    def sample(self, ramp, t):
        """Continuous colour of the ramp at t, with the hue shift."""
        t = np.clip(np.broadcast_to(np.asarray(t, float), self.shape), 0.0, 1.0)
        return hue_shifted(ramp.sample(t), t, self.hue_shift)

    def noise(self, scale=3.0, seed=0, stretch=(1.0, 1.0)):
        """Smooth value noise 0..1 in texel space, optionally stretched along (u, v) axes."""
        return value_noise(self.au / (scale * stretch[0]), self.av / (scale * stretch[1]), self.seed + seed)

    def hash(self, seed=0):
        """Per-texel random 0..1."""
        h, w = self.shape
        Y, X = np.mgrid[0:h, 0:w]
        return _hash2(X, Y, self.seed * 131 + seed)


@dataclass
class Surface:
    color: np.ndarray                    # OKLab (h, w, 3)
    glow: np.ndarray | None = None       # bool (h, w)
    alpha: np.ndarray | None = None      # 0..1 (h, w)


MATERIALS: dict[str, Callable[..., Surface]] = {}


def material(*names):
    """Decorator: registers fn(field, ramp, **params) -> Surface under each name. Wraps it with the
    common wear and tint parameters."""
    def deco(fn):
        def wrapped(field, ramp, wear=0.0, tint=None, **params):
            s = fn(field, ramp, **params)
            if wear:
                s.color = _wear(field, s.color, wear)
            if tint is not None:
                col, amount = tint
                s.color = _tint(s.color, _lab(col), amount)
            return s
        wrapped.__doc__ = fn.__doc__
        for n in names:
            assert n not in MATERIALS, f"material {n} already registered"
            MATERIALS[n] = wrapped
        return fn
    return deco


LIGHT3D = np.array([1.0, 1.0, -1.3])                # the same light as LIGHT, in model space (see below)
LIGHT3D = LIGHT3D / np.linalg.norm(LIGHT3D)


def from_face_ctx(c, axis=(0.0, 1.0, 0.0), span=None, relief=0.2, level=0.62, hue_shift=(-12, 8), seed=None,
                  extra=None) -> SurfaceField:
    """Mob-forge face context (forge.core face_material ctx) -> SurfaceField, so one material paints the
    icon and the 3D model of the same object alike.

    View convention: the model is seen from the front (-Z, as render.Camera yaw 0), so the 2D frame of
    the materials (x right, y DOWN, z to the viewer) is model (-X, -Y, -Z) and the 2D light (up-left-
    front) is LIGHT3D = model (+X, +Y, -Z). The normal handed to the material is converted to that frame.

    axis: the part's main axis in model space (the blade, the shaft); default +Y, the authoring rule of
      element models (object aligned to +Y).
    span: (lo, hi) of the PART along the axis in model px, so u runs 0..1 over the whole part even when it
      is made of several cubes (a tapered blade). None = this cube's own extent.
    relief, level: the light term is I = level + relief * (n . light): per FACE, gentle, because the game
      shades faces again (entity light in the hand, face light on blocks). tone() of the front is ~0.73,
      of the back ~0.37.
    v (across the axis, -1..1, +1 towards the light) is measured inside each face; on a cap face (normal
    along the axis) it runs along the light's projection on the face.
    edge: texels to the face border (0 on the border row), as in the 2D field."""
    h, w = c["h"], c["w"]
    k = c.get("k", 1) or 1
    ax = np.asarray(axis, float)
    ax = ax / np.linalg.norm(ax)
    n = np.asarray(c["n"], float)
    P = np.stack([c["wx"], c["wy"], c["wz"]], -1)                 # model px, rest pose
    along = P @ ax
    if span is None:
        cube = c["cube"]
        corners = np.array([[x, y, z] for x in (cube.frm[0], cube.to[0]) for y in (cube.frm[1], cube.to[1])
                            for z in (cube.frm[2], cube.to[2])], float)
        # the cube's own extent: its corners in the same frame as P (P minus local plus local corner)
        off = P.reshape(-1, 3)[0] - np.array([c["X"].flat[0], c["Y"].flat[0], c["Z"].flat[0]])
        proj = (corners + off) @ ax
        span = (proj.min(), proj.max())
    lo, hi = span
    u = np.clip((along - lo) / max(hi - lo, 1e-9), 0.0, 1.0)
    across = np.cross(ax, n)
    if np.linalg.norm(across) < 1e-6:                             # cap face: use the light's projection
        across = LIGHT3D - (LIGHT3D @ n) * n
        if np.linalg.norm(across) < 1e-6:
            across = np.cross(n, [1.0, 0.0, 0.0]) if abs(n[0]) < 0.9 else np.cross(n, [0.0, 1.0, 0.0])
    across = across / np.linalg.norm(across)
    if across @ LIGHT3D < 0:
        across = -across
    sa = P @ across
    s0, s1 = sa.min(), sa.max()
    v = np.zeros((h, w)) if s1 - s0 < 1e-9 else 2 * (sa - s0) / (s1 - s0) - 1
    I = np.full((h, w), level + relief * float(n @ LIGHT3D))
    n2 = np.broadcast_to(-n, (h, w, 3)).copy()
    yrel = 1.0 - np.asarray(c["fy"], float) if np.ndim(c["fy"]) else np.full((h, w), 1.0 - float(c["fy"]))
    if seed is None:
        seed = sum(map(ord, c["cube"].name)) * 7 + sum(map(ord, c["face"]))
    return SurfaceField(mask=np.ones((h, w), bool), edge=np.asarray(c["edge"], float), normal=n2, I=I, u=u, v=v,
                        au=along * k, av=sa * k, y=np.broadcast_to(yrel, (h, w)).copy(), axis=tuple(ax),
                        texel=1.0 / k, hue_shift=hue_shift, seed=int(seed), extra=extra or {})


# ============================================================================ noise (texel space)

def _hash2(ix, iy, seed=0):
    h = (np.asarray(ix, np.int64) * 374761393 + np.asarray(iy, np.int64) * 668265263 + seed * 1442695041)
    h = (h ^ (h >> 13)) * 1274126177
    h = h ^ (h >> 16)
    return (h & 0xFFFF) / 65535.0


def value_noise(x, y, seed=0):
    x, y = np.asarray(x, float), np.asarray(y, float)
    xi, yi = np.floor(x).astype(np.int64), np.floor(y).astype(np.int64)
    fx, fy = x - xi, y - yi
    fx, fy = fx * fx * (3 - 2 * fx), fy * fy * (3 - 2 * fy)
    a, b = _hash2(xi, yi, seed), _hash2(xi + 1, yi, seed)
    c, d = _hash2(xi, yi + 1, seed), _hash2(xi + 1, yi + 1, seed)
    return a + (b - a) * fx + (c - a) * fy + (a - b - c + d) * fx * fy


def _lab(col):
    if isinstance(col, str):
        return lab_of(col)
    col = np.asarray(col, float)
    return srgb_to_oklab(col) if (np.abs(col) > 1.5).any() else col    # sRGB 0..255 or OKLab


def _wear(field, color, amount):
    """Low-contrast blotches: a bit darker and greyer where the noise passes a threshold."""
    n = field.noise(2.5, seed=91) * 0.7 + field.hash(92) * 0.3
    m = (n > 1.0 - 0.55 * amount).astype(float)
    out = shade(color, -0.10 * m)
    out[..., 1:] *= (1.0 - 0.35 * m)[..., None]
    return out


# ============================================================================ materials

@material("plain")
def plain(field, ramp, lo=0.18, hi=0.95):
    """Light only."""
    return Surface(field.sample(ramp, field.tone(lo, hi)))


@material("metal")
def metal(field, ramp, band=0.35, band_width=0.32, polish=1.0, edge_light=True, reflection=True):
    """Polished metal: two flat planes (lit side, shadow side) with a crisp terminator, a hard specular
    band along the axis on the lit side, a 1-px bright edge facing the light and a dark reflection
    band near the far edge."""
    v, edge = field.v, field.edge
    t = np.where(v > -0.05, 0.66, 0.42)
    t = t + 0.08 * (field.tone() - 0.5)
    spec = np.abs(v - band) < band_width * 0.5
    t = np.where(spec, 0.80 + 0.15 * polish, t)
    if reflection:
        t = np.where((v < -0.5) & (edge >= 1.0), 0.24, t)
    if edge_light:
        lit_edge = (edge < 1.0) & (v > 0.3)
        t = np.where(lit_edge, 1.0, t)
        far_edge = (edge < 1.0) & (v < -0.3)
        t = np.where(far_edge, 0.34, t)
    return Surface(field.sample(ramp, t))


@material("metal_worn")
def metal_worn(field, ramp, **kw):
    """metal with wear blotches (the wear param defaults to 0.5)."""
    s = metal(field, ramp, **kw)
    s.color = _wear(field, s.color, 0.5)
    return s


@material("gold", "brass")
def gold(field, ramp, **kw):
    """Warm metal: the shadow is pulled towards red-brown, not grey."""
    s = metal(field, ramp, **kw)
    dark = np.clip(0.55 - field.v, 0, 1) * 0.5
    s.color = _tint(s.color, srgb_to_oklab(np.array((120, 52, 30), float)), dark * 0.6)
    return s


@material("wood")
def wood(field, ramp, freq=1.0, knots=0, contrast=0.16, wave=0.6):
    """Grain along the axis: continuous lines (stripes across v that wander slowly along u), rare knots."""
    t = field.tone()
    wav = (field.noise(6.0, seed=3, stretch=(1.0, 1.0)) - 0.5) * wave * 2
    lines = np.sin((field.av * 1.6 * freq + wav) * np.pi)
    stripe = (lines > 0.35).astype(float) - 0.5 * (lines < -0.6)
    t = t - contrast * stripe * 0.65
    if knots:
        r = field.hash(7)
        cand = np.argwhere(field.mask & (field.edge >= 1.0))
        if len(cand):
            order = np.argsort(r[field.mask & (field.edge >= 1.0)])[:knots]
            for j in order:
                y, x = cand[j]
                d = np.hypot((np.arange(field.shape[1])[None, :] - x), (np.arange(field.shape[0])[:, None] - y) * 1.6)
                t = np.where(d < 1.0, t - 0.3, np.where(d < 1.8, t + 0.06, t))
    return Surface(field.sample(ramp, t))


@material("leather")
def leather(field, ramp, period=2.5, slant=0.6, depth=0.28):
    """Wrapped grip: diagonal bands every `period` texels along the axis, a shadow line between turns,
    each turn rounded (lighter in the middle)."""
    t = field.tone()
    ph = (field.au + slant * field.av) / period
    f = ph - np.floor(ph)
    turn = np.sin(f * np.pi)                      # 0 at the seam, 1 in the middle of the turn
    t = t + 0.18 * (turn - 0.6)
    t = np.where(f < 1.0 / period, t - depth, t)
    return Surface(field.sample(ramp, t))


@material("cloth")
def cloth(field, ramp, folds=2.0):
    """Broad soft folds, no specular."""
    t = field.tone(0.1, 1.05) * 0.8 + 0.1
    t = t + 0.14 * np.sin((field.u * folds + 0.3 * field.noise(4.0, seed=11)) * 2 * np.pi)
    return Surface(field.sample(ramp, t))


@material("glass")
def glass(field, ramp, interior=0.22, rim=0.95, reflection=True):
    """Glass: dark see-through interior, a light 1-px rim on the lit border, the far border dim, and
    an inverted-L reflection near the top-left inside."""
    n = field.normal
    facing = -(n[..., 0] + n[..., 1]) / np.sqrt(2)          # > 0 where the surface turns to the light
    t = interior + 0.15 * field.tone()
    t = np.where((field.edge < 1.0) & (facing > 0.15), rim, t)
    t = np.where((field.edge < 1.0) & (facing <= 0.15), interior + 0.12, t)
    if reflection:
        refl = (field.edge >= 1.0) & (field.edge < 2.0) & (facing > 0.35)
        t = np.where(refl, 0.85, t)
    return Surface(field.sample(ramp, t))


@material("liquid")
def liquid(field, ramp, bubbles=0, surface=None):
    """Liquid inside a vessel (use the part's clip for the level): depth gradient (darker at the
    bottom), lit from the left, light meniscus on its top row, optional bubbles."""
    t = 0.78 - 0.5 * field.y + 0.18 * (field.tone() - 0.5)
    top = field.extra.get("top")
    if top is not None:
        t = np.where(top, 0.95, t)
    if bubbles:
        r = field.hash(31)
        inner = field.mask & (field.edge >= 1.5) & (field.y > 0.25)
        if inner.any():
            th = np.sort(r[inner])[-bubbles]
            t = np.where(inner & (r >= th), 0.98, t)
    return Surface(field.sample(ramp, t))


def glint_band(field, phase, width=0.07, slant=0.35):
    """Animated glint (FORJA_ITENS_V3 section 7): a slanted band across the part's axis at u = phase
    (0 = base, 1 = tip; outside 0..1 it is partly or wholly off the part). -> (core, halo) bool masks:
    core = the band itself, halo = one band-width either side. Same field in 2D and 3D, so the icon and
    the 3D texture of one object glint alike. None -> no glint."""
    if phase is None:
        z = np.zeros(field.mask.shape, bool)
        return z, z
    d = np.abs(field.u + slant * field.v * 0.5 - phase)
    core = field.mask & (d <= width)
    return core, field.mask & ~core & (d <= 2 * width)


@material("crystal")
def crystal(field, ramp, core=0.25, edges=True, glint=None, glint_width=0.07, pulse=0.0):
    """Faceted crystal: light from the facet normals, a lighter core along the axis (inner light) and
    bright edges on the lit side. glint: phase of the animated glint (see glint_band), None = still.
    pulse: inner light level for a breathing animation (-1 dim .. 0 rest .. +1 bright); it moves the
    core more than the facets, so the crystal seems lit from inside, not just repainted."""
    t = 0.22 + 0.62 * field.tone(-0.2, 1.0)        # a crystal is never black: light passes through
    inner = np.clip(1.0 - np.abs(field.v) * 1.4, 0, 1) * (0.4 + 0.6 * (1 - field.u))
    t = t + core * inner + pulse * (0.07 + 0.16 * inner)
    if edges:
        n = field.normal
        facing = -(n[..., 0] + n[..., 1]) / np.sqrt(2)
        t = np.where((field.edge < 1.0) & (facing > 0.0), np.maximum(t, 0.92), t)
    g_core, g_halo = glint_band(field, glint, glint_width)
    # the band is pure light and its edges dim a little: on an already light crystal (the icon) the
    # glint only reads by contrast
    t = np.where(g_core, 1.0, np.where(g_halo, t - 0.16, t))
    return Surface(field.sample(ramp, t))


@material("crust")
def crust(field, ramp, pores=0.06, flour=0.0, toast=0.30):
    """Bread/baked crust: the top is more toasted (darker, warmer), the belly lighter, a few pores,
    optional flour dust on the top."""
    t = field.tone(0.2, 1.0) * 0.55 + 0.35
    t = t - toast * np.clip(1.0 - field.y * 1.6, 0, 1) * 0.6 + 0.12 * field.y
    t = t + 0.08 * (field.noise(2.0, seed=5) - 0.5)
    if pores:
        r = field.hash(17)
        t = np.where(field.mask & (field.edge >= 1.0) & (r < pores), t - 0.2, t)
    col = field.sample(ramp, t)
    if flour:
        r = field.noise(1.5, seed=19)
        m = (r > 1 - flour) & (field.y < 0.4) & field.mask
        col = np.where(m[..., None], mix(col, srgb_to_oklab(np.array((236, 226, 200), float)), 0.6), col)
    return Surface(col)


@material("bone")
def bone(field, ramp, pits=0.04):
    t = field.tone() * 0.7 + 0.25 + 0.06 * (field.noise(2.0, seed=41) - 0.5)
    r = field.hash(43)
    t = np.where((field.edge >= 1.0) & (r < pits), t - 0.25, t)
    return Surface(field.sample(ramp, t))


@material("stone")
def stone(field, ramp, clusters=0.18):
    n = field.noise(1.8, seed=51) * 0.7 + field.noise(4.0, seed=52) * 0.3
    t = field.tone() + clusters * (np.round(n * 3) / 3 - 0.5)
    return Surface(field.sample(ramp, t))


@material("fur")
def fur(field, ramp, freq=1.3):
    t = field.tone()
    s = field.noise(1.0, seed=61, stretch=(3.0, 0.5 / freq))
    t = t + 0.2 * (s - 0.5)
    return Surface(field.sample(ramp, t))


# ============================================================================ block pieces (FORJA_ITENS_V3 5.7.2b)

@material("end_grain")
def end_grain(field, ramp, period=1.6, bark=1.0, check=True, pith=True):
    """Cut end of a log (the cap face of forge.block.parts.log). field.extra: r = distance to the log axis
    in texels (array), R = radius in texels, ang = angle around the axis. Rings every `period` texels,
    wobbling a little; the outer `bark` texels are bark (darkest); one radial check (a dark crack from the
    pith outwards)."""
    r = np.asarray(field.extra.get("r", np.hypot(field.av, field.au)), float)
    R = float(field.extra.get("R", max(float(r.max()), 1.0)))
    ang = np.asarray(field.extra.get("ang", np.zeros(field.shape)), float)
    wob = (field.noise(3.0, seed=71) - 0.5) * 0.9
    ring = np.sin((r + wob) / period * 2 * np.pi)
    t = 0.62 + 0.14 * ring - 0.10 * (r / R)                 # lighter in the heartwood, rings around it
    if pith:
        t = np.where(r < 0.8, 0.30, t)
    if check:
        a0 = 0.7 + 2.0 * (field.seed % 7) / 7.0
        d = np.abs(np.angle(np.exp(1j * (ang - a0))))
        t = np.where((d < 0.16) & (r > 0.9) & (r < R * 0.85), t - 0.30, t)
    t = np.where(r > R - bark, 0.12 + 0.08 * field.hash(72), t)
    return Surface(field.sample(ramp, t))


@material("painted")
def painted(field, ramp, under=None, chip=0.35, strokes=0.06):
    """Paint over wood (a sign, a shutter): the paint colour flat, faint brush strokes along the axis, and
    chips near the face border (edge < 2) where the wood (`under`, a DenseRamp, or the paint's darkest
    third) shows through."""
    t = 0.55 + 0.30 * (field.tone() - 0.5)
    t = t + strokes * (field.noise(2.0, seed=81, stretch=(3.0, 0.6)) - 0.5) * 2
    col = field.sample(ramp, t)
    n = field.noise(1.6, seed=82) * 0.6 + field.hash(83) * 0.4
    chips = (n > 1.0 - chip * np.clip(1.6 - field.edge * 0.5, 0, 1)) & field.mask
    if under is not None:
        wood = field.sample(under, 0.45 + 0.2 * field.noise(2.0, seed=84))
    else:
        wood = field.sample(ramp, np.full(field.shape, 0.15))
    col = np.where(chips[..., None], wood, col)
    return Surface(col)


@material("plaster")
def plaster(field, ramp, cracks=0.04, dirt=0.25):
    """Lime render: soft, low clusters of tone, a rare hairline crack, a little dirt towards the bottom."""
    n = field.noise(2.2, seed=91) * 0.6 + field.noise(5.0, seed=92) * 0.4
    t = 0.66 + 0.10 * (np.round(n * 4) / 4 - 0.5) + 0.12 * (field.tone() - 0.5)
    t = t - dirt * 0.15 * np.clip(field.y - 0.6, 0, 1) * 2.5
    if cracks:
        c = field.noise(1.2, seed=93, stretch=(0.4, 3.0))
        t = np.where((np.abs(c - 0.5) < 0.02) & (field.hash(94) < cracks * 12), t - 0.18, t)
    return Surface(field.sample(ramp, t))


@material("glass_block")
def glass_block(field, ramp, opacity=0.45, streaks=True, rim=True, period=16):
    """Thick glass: cool see-through interior (alpha = opacity), light rim on the border (more opaque; rim=False
    leaves it to a frame, as in the connected glass of forge.block.ctm), two slanted streaks of reflection
    that repeat every `period` texels along the diagonal (16: closes on a block tile). Element models only
    keep alpha >= 0.5 (binary); the tiled glass of forge.block.ctm keeps the real alpha."""
    t = 0.45 + 0.10 * field.tone()
    alpha = np.full(field.shape, float(opacity))
    edge = (field.edge < 1.0) if rim else np.zeros(field.shape, bool)
    t = np.where(edge, 0.85, t)
    alpha = np.where(edge, 0.85, alpha)
    if streaks:
        d = (field.au + field.av) % period
        st = ((np.abs(d - 3.0) < 1.0) | (np.abs(d - 6.0) < 0.5)) & ~edge
        t = np.where(st, 0.85, t)
        alpha = np.where(st, np.maximum(alpha, opacity + 0.18), alpha)
    return Surface(field.sample(ramp, t), alpha=alpha)


@material("metal_forged")
def metal_forged(field, ramp, marks=0.5, scale=0.25):
    """Hammered iron: facets of 2 texels with their own tone (hammer marks), dark forge scale in blotches,
    a light 1-texel edge only on the lit side; no polished band (that is `metal`)."""
    t = 0.40 + 0.22 * (field.tone() - 0.5)
    cell = _hash2(np.floor(field.au / 2.0), np.floor(field.av / 2.0), field.seed + 101)
    t = t + marks * 0.16 * (cell - 0.5)
    sc = field.noise(2.0, seed=102) > 1.0 - scale * 0.6
    t = np.where(sc, t - 0.12, t)
    t = np.where((field.edge < 1.0) & (field.v > 0.2), np.maximum(t, 0.78), t)
    return Surface(field.sample(ramp, t))


@material("bark")
def bark(field, ramp, furrow=0.42, ridge=3.5, flecks=0.04):
    """Tree bark: deep dark furrows ALONG the axis (noise stretched `ridge` times along u), ridges lighter
    on their lit side, rare light flecks. The side of a log, a post with bark."""
    s = field.noise(1.0, seed=111, stretch=(ridge, 0.55))
    t = 0.40 + 0.22 * (field.tone() - 0.5) + 0.25 * (s - 0.5)
    t = np.where(s < furrow * 0.75, 0.10, t)
    r = field.hash(112)
    t = np.where((s > 0.8) & (r < flecks * 6), t + 0.25, t)
    return Surface(field.sample(ramp, t))
