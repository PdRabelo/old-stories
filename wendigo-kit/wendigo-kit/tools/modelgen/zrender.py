"""
Z-buffered software renderer for previewing generated entity models (numpy).

Unlike modelgen.render_preview (per-texel quads + painter's algorithm), this rasterizes whole box faces with a
depth buffer, applies Minecraft-like entity lighting, alpha cutout, an emissive (glow) texture and supersampling.
It also understands keyframe-style poses: part -> {"rot": (rx, ry, rz) radians, "pos": (dx, dy, dz) model units,
"scale": (dsx, dsy, dsz) additive}, which is exactly what vanilla's KeyframeAnimation does to a ModelPart.
"""
import math

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

from modelgen import face_regions, isize

_L0 = np.array([-0.2, -1.0, -0.7])
_L0 /= np.linalg.norm(_L0)
_L1 = np.array([0.2, -1.0, 0.7])
_L1 /= np.linalg.norm(_L1)


def rot_matrix(r):
    """Matrix of ModelPart rotation (applied X, then Y, then Z = rotationZYX)."""
    rx, ry, rz = r
    cx, sx = math.cos(rx), math.sin(rx)
    cy, sy = math.cos(ry), math.sin(ry)
    cz, sz = math.cos(rz), math.sin(rz)
    Rx = np.array([[1, 0, 0], [0, cx, -sx], [0, sx, cx]])
    Ry = np.array([[cy, 0, sy], [0, 1, 0], [-sy, 0, cy]])
    Rz = np.array([[cz, -sz, 0], [sz, cz, 0], [0, 0, 1]])
    return Rz @ Ry @ Rx


def euler_from_matrix(R):
    """Inverse of rot_matrix: returns (rx, ry, rz)."""
    ry = -math.asin(max(-1.0, min(1.0, R[2, 0])))
    rx = math.atan2(R[2, 1], R[2, 2])
    rz = math.atan2(R[1, 0], R[0, 0])
    return (rx, ry, rz)


def part_matrices(parts, pose=None):
    """name -> (M, t): part-local point p maps to model space as M @ p + t."""
    pose = pose or {}
    out = {}

    def get(n):
        if n in out:
            return out[n]
        p = parts[n]
        o = pose.get(n, {})
        r = np.add(p["rot"], o.get("rot", (0, 0, 0)))
        piv = np.add(p["pivot"], o.get("pos", (0, 0, 0)))
        sc = np.add((1.0, 1.0, 1.0), o.get("scale", (0, 0, 0)))
        L = rot_matrix(r) @ np.diag(sc)
        if p["parent"] is None:
            res = (L, piv.astype(float))
        else:
            PM, Pt = get(p["parent"])
            res = (PM @ L, PM @ piv + Pt)
        out[n] = res
        return res

    for n in parts:
        get(n)
    return out


def face_corners(origin, size, inflate):
    """Per face: (p0, pa, pb) in part-local space, matching modelgen's box-UV orientation (a = u, b = v)."""
    ox, oy, oz = origin
    w, h, d = size
    x0, y0, z0 = ox - inflate, oy - inflate, oz - inflate
    x1, y1, z1 = ox + w + inflate, oy + h + inflate, oz + d + inflate
    return {
        "front": ((x0, y0, z0), (x1, y0, z0), (x0, y1, z0)),
        "back": ((x1, y0, z1), (x0, y0, z1), (x1, y1, z1)),
        "west": ((x0, y0, z1), (x0, y0, z0), (x0, y1, z1)),
        "east": ((x1, y0, z0), (x1, y0, z1), (x1, y1, z0)),
        "top": ((x0, y0, z1), (x1, y0, z1), (x0, y0, z0)),
        "bottom": ((x0, y1, z0), (x1, y1, z0), (x0, y1, z1)),
    }


def _camera(yaw_deg, pitch_deg):
    yaw, pitch = math.radians(yaw_deg), math.radians(pitch_deg)
    Ry = np.array([[math.cos(yaw), 0, math.sin(yaw)], [0, 1, 0], [-math.sin(yaw), 0, math.cos(yaw)]])
    Rx = np.array([[1, 0, 0], [0, math.cos(pitch), -math.sin(pitch)], [0, math.sin(pitch), math.cos(pitch)]])
    return Rx @ Ry


def render(parts, uv, tex, out=None, *, yaw=30, pitch=12, pose=None, scale=6.0, size=(560, 620), ground_y=24.0,
           glow=None, ss=2, bg=((196, 202, 210), (120, 126, 136)), center=(0.5, 0.86), shadow=(20, 26),
           root_offset=(0, 0, 0)):
    """Renders the model and returns a PIL RGB image (also saved to `out` if given).
    tex/glow: PIL RGBA images. scale: screen pixels per model unit. center: where the ground origin lands (fractions).
    shadow: (radius_x, radius_z) of the soft ground shadow in model units, or None."""
    W, H = size[0] * ss, size[1] * ss
    texa = np.asarray(tex.convert("RGBA"), dtype=np.float32)
    glowa = np.asarray(glow.convert("RGBA"), dtype=np.float32) if glow is not None else None
    cam = _camera(yaw, pitch)
    s = scale * ss
    cx, cy = W * center[0], H * center[1]

    # background: vertical gradient (foggy sky -> ground)
    t = np.linspace(0, 1, H)[:, None, None]
    top, bot = np.array(bg[0], dtype=np.float32), np.array(bg[1], dtype=np.float32)
    color = np.broadcast_to(top + (bot - top) * t, (H, W, 3)).copy()
    zbuf = np.full((H, W), np.inf, dtype=np.float32)

    def project(p):
        q = cam @ (np.asarray(p, dtype=float) + root_offset - np.array([0, ground_y, 0]))
        return np.array([cx + q[0] * s, cy + q[1] * s]), q[2]

    if shadow:
        sh = Image.new("L", (W, H), 0)
        dr = ImageDraw.Draw(sh)
        pts = []
        for i in range(48):
            a = i / 48 * 2 * math.pi
            sp, _ = project((math.cos(a) * shadow[0], ground_y, math.sin(a) * shadow[1]))
            pts.append(tuple(sp))
        dr.polygon(pts, fill=150)
        sh = np.asarray(sh.filter(ImageFilter.GaussianBlur(14 * ss)), dtype=np.float32)[:, :, None] / 255.0
        color *= 1.0 - 0.45 * sh

    mats = part_matrices(parts, pose)
    for pname, p in parts.items():
        M, tr = mats[pname]
        for bi, (bid, origin, bsize, mat, inflate) in enumerate(p["boxes"]):
            w, h, d = (isize(v) for v in bsize)
            regs = face_regions(*uv[(pname, bi)], w, h, d)
            for fname, (p0, pa, pb) in face_corners(origin, bsize, inflate).items():
                rx_, ry_, rw, rh = regs[fname]
                if rw <= 0 or rh <= 0:
                    continue
                P0, PA, PB = (M @ np.array(v, dtype=float) + tr for v in (p0, pa, pb))
                S0, Z0 = project(P0)
                SA, ZA = project(PA)
                SB, ZB = project(PB)
                ea, eb = SA - S0, SB - S0
                det = ea[0] * eb[1] - ea[1] * eb[0]
                if det <= 1e-9:
                    continue  # back face (or degenerate)
                n = -np.cross(PA - P0, PB - P0)
                nl = np.linalg.norm(n)
                if nl < 1e-12:
                    continue
                n /= nl
                light = min(1.0, 0.4 + 0.6 * (max(0.0, n @ _L0) + max(0.0, n @ _L1)))
                corners = np.array([S0, SA, SB, SA + eb])
                xmin, ymin = np.floor(corners.min(axis=0)).astype(int)
                xmax, ymax = np.ceil(corners.max(axis=0)).astype(int)
                xmin, ymin = max(xmin, 0), max(ymin, 0)
                xmax, ymax = min(xmax, W - 1), min(ymax, H - 1)
                if xmin > xmax or ymin > ymax:
                    continue
                gx, gy = np.meshgrid(np.arange(xmin, xmax + 1) + 0.5, np.arange(ymin, ymax + 1) + 0.5)
                dx, dy = gx - S0[0], gy - S0[1]
                a = (dx * eb[1] - dy * eb[0]) / det
                b = (ea[0] * dy - ea[1] * dx) / det
                inside = (a >= 0) & (a < 1) & (b >= 0) & (b < 1)
                if not inside.any():
                    continue
                tx = rx_ + np.clip((a * rw).astype(int), 0, rw - 1)
                ty = ry_ + np.clip((b * rh).astype(int), 0, rh - 1)
                texel = texa[ty, tx]
                inside &= texel[..., 3] > 0
                z = Z0 + a * (ZA - Z0) + b * (ZB - Z0)
                zb = zbuf[ymin:ymax + 1, xmin:xmax + 1]
                m = inside & (z < zb)
                if not m.any():
                    continue
                zb[m] = z[m]
                rgb = texel[..., :3] * light
                if glowa is not None:
                    g = glowa[ty, tx]
                    rgb = np.where(g[..., 3:4] > 0, np.maximum(rgb, g[..., :3]), rgb)
                region = color[ymin:ymax + 1, xmin:xmax + 1]
                region[m] = rgb[m]
    img = Image.fromarray(np.clip(color, 0, 255).astype(np.uint8), "RGB")
    if ss > 1:
        img = img.resize(size, Image.LANCZOS)
    if out:
        img.save(out)
    return img


def save_gif(frames, out, fps=20):
    frames[0].save(out, save_all=True, append_images=frames[1:], duration=int(1000 / fps), loop=0, optimize=False)


# ----------------------------------------------------------------------------------------------
# Keyframe animations (mirrors net.minecraft.client.animation.KeyframeAnimation exactly)
# ----------------------------------------------------------------------------------------------


def _catmullrom(t, p0, p1, p2, p3):
    return 0.5 * (2 * p1 + (p2 - p0) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t * t + (3 * p1 - p0 - 3 * p2 + p3) * t * t * t)


def sample_channel(keys, time):
    """keys: list of (t, (x, y, z), interp 'c'|'l'). Same lookup/interpolation as vanilla."""
    n = len(keys)
    i = 0
    while i < n and not (time <= keys[i][0]):
        i += 1
    prev = max(0, i - 1)
    nxt = min(n - 1, prev + 1)
    if nxt != prev:
        alpha = max(0.0, min(1.0, (time - keys[prev][0]) / (keys[nxt][0] - keys[prev][0])))
    else:
        alpha = 0.0
    if keys[nxt][2] == "l":
        a, b = np.array(keys[prev][1], float), np.array(keys[nxt][1], float)
        return a + (b - a) * alpha
    p0 = np.array(keys[max(0, prev - 1)][1], float)
    p1 = np.array(keys[prev][1], float)
    p2 = np.array(keys[nxt][1], float)
    p3 = np.array(keys[min(n - 1, nxt + 1)][1], float)
    return np.array([_catmullrom(alpha, p0[k], p1[k], p2[k], p3[k]) for k in range(3)])


def accumulate(pose, anim, time, weight=1.0, pos_scale=1.0):
    """Adds `anim` (dict: length, loop, bones{name: {rot|pos|scale: keys}}) sampled at `time` seconds into `pose`.
    rot keys are in degrees, pos keys in model pixels (multiplied by pos_scale), scale keys are additive offsets."""
    if weight == 0:
        return pose
    if anim["loop"]:
        time = time % anim["length"]
    for bone, chans in anim["bones"].items():
        o = pose.setdefault(bone, {})
        for ch, keys in chans.items():
            v = sample_channel(keys, time) * weight
            if ch == "rot":
                v = np.radians(v)
            elif ch == "pos":
                v = v * pos_scale
            o[ch] = tuple(np.add(o.get(ch, (0, 0, 0)), v))
    return pose
