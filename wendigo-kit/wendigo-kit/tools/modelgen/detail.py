"""
Toolkit for HIGH-DETAIL procedural entity models (used by tools/wendigo/gen.py; reusable for any mob).

Building blocks on top of modelgen.py:

* Model             - part/box builder with automatic left/right mirroring, hanging (gravity) counter-rotation
                      and a texel-density factor K: geometry is authored in Minecraft pixels (half-pixel precision)
                      and emitted K times larger, so the texture gets K texels per pixel. The renderer must scale
                      the model by 1/K (LivingEntityRenderer#scale), which keeps the feet on the ground because
                      the scale is applied before the -1.501 translation.
* paint_model       - calls a painter once per box face with the part-local 3D coordinates of every texel, so
                      textures can be authored as 3D fields (seamless across faces/boxes of a part, and both sides
                      of zero-thickness "cards" match).
* noise3 / fbm3     - deterministic 3D value noise (hash based, no RNG state), gmap (gradient map), helpers.
* Anim              - keyframe animation authoring (degrees / pixels), mirroring right<->left, and Java emission
                      as vanilla AnimationDefinition (net.minecraft.client.animation).
"""
import math

import numpy as np
from PIL import Image

from modelgen import face_regions, isize, pack_uvs, emit_java
from zrender import euler_from_matrix, face_corners, part_matrices, rot_matrix


# ==============================================================================================
# Geometry
# ==============================================================================================


class Model:
    def __init__(self):
        self.parts = {}

    def part(self, name, parent, pivot, rot=(0, 0, 0), boxes=()):
        if name in self.parts:
            raise ValueError(f"duplicate part {name}")
        if parent is not None and parent not in self.parts:
            raise ValueError(f"{name}: parent {parent} must be defined first")
        self.parts[name] = dict(parent=parent, pivot=tuple(pivot), rot=tuple(rot), boxes=[tuple(b) for b in boxes])
        return name

    def sided(self, build):
        """build(s, side) defines parts for one side: s=-1 for 'right' (model -X), +1 for 'left'.
        Author with mx()/sx() helpers below so both sides come out mirrored."""
        build(-1, "right")
        build(1, "left")

    def counter_hang(self, name, extra=(0, 0, 0)):
        """Sets the rest rotation of `name` so it hangs straight down (world-aligned) given its parents' rest pose,
        then adds `extra` (world-space tilt applied as local rotation)."""
        p = self.parts[name]
        if p["parent"] is None:
            p["rot"] = tuple(extra)
            return
        mats = part_matrices(self.parts)
        PM, _ = mats[p["parent"]]
        # Remove any scale (rest pose has none) -> pure rotation
        R = PM.T @ rot_matrix(extra)
        p["rot"] = euler_from_matrix(R)

    def world_point(self, name, local, pose=None):
        M, t = part_matrices(self.parts, pose)[name]
        return M @ np.asarray(local, dtype=float) + t

    def extents(self, pose=None):
        """Model-space min/max over every box corner."""
        mats = part_matrices(self.parts, pose)
        lo, hi = np.full(3, np.inf), np.full(3, -np.inf)
        for n, p in self.parts.items():
            M, t = mats[n]
            for (_, o, s, _, inf) in p["boxes"]:
                for cx in (o[0] - inf, o[0] + s[0] + inf):
                    for cy in (o[1] - inf, o[1] + s[1] + inf):
                        for cz in (o[2] - inf, o[2] + s[2] + inf):
                            v = M @ np.array([cx, cy, cz]) + t
                            lo, hi = np.minimum(lo, v), np.maximum(hi, v)
        return lo, hi

    def lowest_y(self, names):
        mats = part_matrices(self.parts)
        best = -np.inf
        for n in names:
            M, t = mats[n]
            for (_, o, s, _, inf) in self.parts[n]["boxes"]:
                for cx in (o[0], o[0] + s[0]):
                    for cy in (o[1], o[1] + s[1]):
                        for cz in (o[2], o[2] + s[2]):
                            best = max(best, (M @ np.array([cx, cy, cz]) + t)[1])
        return best

    def scaled(self, k, ground=24.0):
        """Returns parts scaled by k (root pivots scale around the ground line). Sizes must become integers."""
        out = {}
        for n, p in self.parts.items():
            px, py, pz = p["pivot"]
            if p["parent"] is None:
                piv = (px * k, ground + (py - ground) * k, pz * k)
            else:
                piv = (px * k, py * k, pz * k)
            boxes = []
            for (bid, o, s, mat, inf) in p["boxes"]:
                ss = tuple(v * k for v in s)
                for v in ss:
                    if abs(v - round(v)) > 1e-6:
                        raise ValueError(f"{n}/{bid}: size {s} * {k} is not integral")
                boxes.append((bid, tuple(v * k for v in o), tuple(float(round(v)) for v in ss), mat, inf * k))
            out[n] = dict(parent=p["parent"], pivot=piv, rot=p["rot"], boxes=boxes)
        return out

    def count(self):
        return len(self.parts), sum(len(p["boxes"]) for p in self.parts.values())


def mx(s, x, w):
    """Mirror a box x-origin for side s (author for the right side, s=-1, where 'outward' is -X)."""
    return x if s < 0 else -x - w


def sx(s, x):
    """Mirror a point x-coordinate (pivots) for side s."""
    return x if s < 0 else -x


def srot(s, r):
    """Mirror a rotation authored for the right side."""
    return (r[0], r[1] if s < 0 else -r[1], r[2] if s < 0 else -r[2])


# ==============================================================================================
# Painting in 3D
# ==============================================================================================


def face_texel_coords(origin, size, inflate, face, rw, rh):
    """Part-local (X, Y, Z) arrays of shape (rh, rw) at texel centres, plus outward normal."""
    p0, pa, pb = (np.array(v, dtype=float) for v in face_corners(origin, size, inflate)[face])
    a = (np.arange(rw) + 0.5) / rw
    b = (np.arange(rh) + 0.5) / rh
    A, B = np.meshgrid(a, b)
    P = p0[None, None, :] + A[..., None] * (pa - p0) + B[..., None] * (pb - p0)
    n = {"front": (0, 0, -1), "back": (0, 0, 1), "west": (-1, 0, 0), "east": (1, 0, 0),
         "top": (0, -1, 0), "bottom": (0, 1, 0)}[face]
    return P[..., 0], P[..., 1], P[..., 2], np.array(n, dtype=float)


def paint_model(parts_px, parts_k, uv, tex_w, tex_h, painter, k):
    """painter(ctx) -> rgba (h, w, 4) array, or (rgba, glow_rgba). ctx keys:
    part, box, mat, face, w, h (texels), X, Y, Z (part-local pixel coords per texel), n (normal),
    origin, size (pixels), k."""
    img = np.zeros((tex_h, tex_w, 4), dtype=np.float32)
    glow = np.zeros((tex_h, tex_w, 4), dtype=np.float32)
    for pname, p in parts_px.items():
        for bi, (bid, origin, size, mat, inflate) in enumerate(p["boxes"]):
            _, _, ksize, _, _ = parts_k[pname]["boxes"][bi]
            w, h, d = (isize(v) for v in ksize)
            for fname, (x, y, fw, fh) in face_regions(*uv[(pname, bi)], w, h, d).items():
                if fw <= 0 or fh <= 0:
                    continue
                X, Y, Z, n = face_texel_coords(origin, size, 0, fname, fw, fh)
                ctx = dict(part=pname, box=bid, mat=mat, face=fname, w=fw, h=fh, X=X, Y=Y, Z=Z, n=n,
                           origin=origin, size=size, k=k)
                res = painter(ctx)
                g = None
                if isinstance(res, tuple):
                    res, g = res
                img[y:y + fh, x:x + fw] = res
                if g is not None:
                    glow[y:y + fh, x:x + fw] = g
    to_img = lambda a: Image.fromarray(np.clip(a, 0, 255).astype(np.uint8), "RGBA")
    return to_img(img), to_img(glow)


# ---- deterministic 3D noise ------------------------------------------------------------------


def _hash3(ix, iy, iz, seed):
    h = (ix.astype(np.int64) * 374761393 + iy.astype(np.int64) * 668265263 + iz.astype(np.int64) * 2147483647
         + seed * 1013904223) & 0xFFFFFFFF
    h = ((h ^ (h >> 13)) * 1274126177) & 0xFFFFFFFF
    h = h ^ (h >> 16)
    return (h & 0xFFFFFF).astype(np.float64) / float(0xFFFFFF)


def noise3(X, Y, Z, freq=(1, 1, 1), seed=0):
    """Smooth value noise in [0, 1]. freq per axis = features per pixel (anisotropic -> strands)."""
    x, y, z = X * freq[0], Y * freq[1], Z * freq[2]
    xi, yi, zi = np.floor(x), np.floor(y), np.floor(z)
    xf, yf, zf = x - xi, y - yi, z - zi
    u, v, w = (t * t * (3 - 2 * t) for t in (xf, yf, zf))
    xi, yi, zi = xi.astype(np.int64), yi.astype(np.int64), zi.astype(np.int64)
    c = lambda dx, dy, dz: _hash3(xi + dx, yi + dy, zi + dz, seed)
    x00 = c(0, 0, 0) * (1 - u) + c(1, 0, 0) * u
    x10 = c(0, 1, 0) * (1 - u) + c(1, 1, 0) * u
    x01 = c(0, 0, 1) * (1 - u) + c(1, 0, 1) * u
    x11 = c(0, 1, 1) * (1 - u) + c(1, 1, 1) * u
    y0 = x00 * (1 - v) + x10 * v
    y1 = x01 * (1 - v) + x11 * v
    return y0 * (1 - w) + y1 * w


def fbm3(X, Y, Z, freq=(1, 1, 1), octaves=3, seed=0, gain=0.5):
    total, amp, norm = 0.0, 1.0, 0.0
    f = np.array(freq, dtype=float)
    for o in range(octaves):
        total = total + amp * noise3(X, Y, Z, f, seed + o * 97)
        norm += amp
        amp *= gain
        f = f * 2.0
    return total / norm


def cell_rand(X, Y, Z, cell, seed=0):
    """Per-cell random value in [0, 1] (cell = size in pixels per axis). Same texel position -> same value."""
    return _hash3(np.floor(X / cell[0]).astype(np.int64), np.floor(Y / cell[1]).astype(np.int64),
                  np.floor(Z / cell[2]).astype(np.int64), seed)


def gmap(v, stops):
    """Gradient map: v array -> (..., 3) colours. stops: [(pos, (r, g, b)), ...]."""
    v = np.clip(v, 0, 1)
    pos = [s[0] for s in stops]
    return np.stack([np.interp(v, pos, [s[1][c] for s in stops]) for c in range(3)], axis=-1)


def smoothstep(e0, e1, x):
    t = np.clip((x - e0) / (e1 - e0), 0, 1)
    return t * t * (3 - 2 * t)


def blend(base, color, amount):
    """base (..., 3), color (3,) or (..., 3), amount (...) in [0, 1]."""
    a = np.asarray(amount, dtype=float)[..., None]
    return base * (1 - a) + np.asarray(color, dtype=float) * a


def rgba(rgb, alpha=None):
    a = np.full(rgb.shape[:2] + (1,), 255.0) if alpha is None else (np.asarray(alpha, dtype=float) * 255.0)[..., None]
    return np.concatenate([rgb, a], axis=-1)


# ==============================================================================================
# Keyframe animations
# ==============================================================================================


class Anim:
    """Keyframes: rot in degrees (added to xRot/yRot/zRot), pos in model pixels (+Y down, added to the pivot),
    scale as additive offsets. Interp per key: 'c' = Catmull-Rom (default), 'l' = linear."""

    def __init__(self, length, loop=False):
        self.length, self.loop = float(length), loop
        self.bones = {}

    def _add(self, bone, ch, keys):
        norm = []
        for k in keys:
            t, x, y, z = k[:4]
            interp = k[4] if len(k) > 4 else "c"
            norm.append((float(t), (float(x), float(y), float(z)), interp))
        norm.sort(key=lambda e: e[0])
        self.bones.setdefault(bone, {})[ch] = norm
        return self

    def rot(self, bone, *keys):
        return self._add(bone, "rot", keys)

    def pos(self, bone, *keys):
        return self._add(bone, "pos", keys)

    def scale(self, bone, *keys):
        return self._add(bone, "scale", keys)

    def as_dict(self):
        return dict(length=self.length, loop=self.loop, bones=self.bones)

    def mirrored(self, keep=()):
        """Right <-> left swap (part names containing right_/left_), negating yRot/zRot and x position.
        Bones in `keep` (asymmetric parts without a counterpart) keep their name and are only sign-mirrored."""
        m = Anim(self.length, self.loop)
        for bone, chans in self.bones.items():
            nb = bone if bone in keep else bone.replace("right_", "\0").replace("left_", "right_").replace("\0", "left_")
            for ch, keys in chans.items():
                out = []
                for (t, (x, y, z), i) in keys:
                    if ch == "rot":
                        out.append((t, x, -y, -z, i))
                    elif ch == "pos":
                        out.append((t, -x, y, z, i))
                    else:
                        out.append((t, x, y, z, i))
                m._add(nb, ch, out)
        return m


def solve_ik(parts, pose, variables, effectors, init, reg=0.02, iters=40):
    """Small Gauss-Newton IK.
    parts: model parts in PIXELS. pose: zrender pose (radians / pixels) for everything else.
    variables: [(bone, axis)] rotation offsets in DEGREES that replace the pose's offsets on those axes.
    effectors: [(part, local_point, target, weight)] with target an (x, y, z) tuple whose entries may be None (free).
    init: starting/preferred degrees (regularised toward them, so the authored 'style' is kept).
    Returns the solved degrees (numpy array)."""
    init = np.asarray(init, dtype=float)

    def residual(x):
        p = {k: dict(v) for k, v in pose.items()}
        for (bone, axis), deg in zip(variables, x):
            o = p.setdefault(bone, {})
            r = list(o.get("rot", (0.0, 0.0, 0.0)))
            r[axis] = math.radians(deg)
            o["rot"] = tuple(r)
        mats = part_matrices(parts, p)
        res = []
        for (pname, local, target, w) in effectors:
            M, t = mats[pname]
            wp = M @ np.asarray(local, dtype=float) + t
            for i in range(3):
                if target[i] is not None:
                    res.append(w * (wp[i] - target[i]))
        res.extend(math.sqrt(reg) * (x - init))
        return np.array(res)

    x = init.copy()
    for _ in range(iters):
        r = residual(x)
        J = np.empty((len(r), len(x)))
        for j in range(len(x)):
            dx = np.zeros_like(x)
            dx[j] = 0.05
            J[:, j] = (residual(x + dx) - r) / 0.05
        step, *_ = np.linalg.lstsq(J, -r, rcond=None)
        x += np.clip(step, -15, 15)
        if np.abs(step).max() < 1e-3:
            break
    return x


def _f(v):
    r = round(float(v), 3)
    if r == 0:
        r = 0.0
    return f"{r}F"


def _method(const):
    parts = const.lower().split("_")
    return parts[0] + "".join(p.capitalize() for p in parts[1:])


def emit_animations_java(anims, package, class_name, generator, k, part_names=None):
    """anims: {CONST_NAME: Anim}. Positions are multiplied by k (model emitted at k-times scale)."""
    if part_names is not None:
        for name, a in anims.items():
            for bone in a.bones:
                if bone not in part_names:
                    raise ValueError(f"animation {name} references unknown part {bone}")
    # One factory method per animation: keeps each method far below the JVM's 64 KB bytecode limit.
    fields = "\n".join(f"    public static final AnimationDefinition {name} = {_method(name)}();" for name in anims)
    blocks = []
    for name, a in anims.items():
        lines = [f"    private static AnimationDefinition {_method(name)}() {{",
                 f"        return AnimationDefinition.Builder.withLength({_f(a.length)})"]
        if a.loop:
            lines.append("            .looping()")
        for bone, chans in a.bones.items():
            for ch, keys in chans.items():
                target = {"rot": "ROTATION", "pos": "POSITION", "scale": "SCALE"}[ch]
                frames = []
                for (t, (x, y, z), interp) in keys:
                    if ch == "rot":
                        vec = f"KeyframeAnimations.degreeVec({_f(x)}, {_f(y)}, {_f(z)})"
                    elif ch == "pos":
                        # posVec negates y; we author +Y down like ModelPart.y, so pre-negate.
                        vec = f"KeyframeAnimations.posVec({_f(x * k)}, {_f(-y * k)}, {_f(z * k)})"
                    else:
                        vec = f"KeyframeAnimations.scaleVec({1 + x:.4f}, {1 + y:.4f}, {1 + z:.4f})"
                    ip = "CATMULLROM" if interp == "c" else "LINEAR"
                    frames.append(f"                    new Keyframe({_f(t)}, {vec}, AnimationChannel.Interpolations.{ip})")
                lines.append(f"            .addAnimation(\"{bone}\", new AnimationChannel(AnimationChannel.Targets.{target},\n"
                             + ",\n".join(frames) + "))")
        lines.append("            .build();")
        lines.append("    }")
        blocks.append("\n".join(lines))
    body = fields + "\n\n" + "\n\n".join(blocks)
    return f"""package {package};

import net.minecraft.client.animation.AnimationChannel;
import net.minecraft.client.animation.AnimationDefinition;
import net.minecraft.client.animation.Keyframe;
import net.minecraft.client.animation.KeyframeAnimations;

/**
 * GENERATED by {generator} — do not edit by hand, edit the generator and re-run it.
 * Keyframe animations (additive offsets on top of the mesh pose). Positions are in mesh units ({k} per pixel).
 */
public final class {class_name} {{
    private {class_name}() {{}}

{body}
}}
"""


def anim_pose(anims_weights, k):
    """Helper for previews: anims_weights = [(Anim, weight, time_seconds)] -> pose dict for zrender."""
    from zrender import accumulate
    pose = {}
    for a, w, t in anims_weights:
        accumulate(pose, a.as_dict(), t, w, pos_scale=k)
    return pose


__all__ = [
    "Model", "mx", "sx", "srot", "paint_model", "noise3", "fbm3", "cell_rand", "gmap", "smoothstep", "blend", "rgba",
    "Anim", "emit_animations_java", "anim_pose", "pack_uvs", "emit_java",
]
