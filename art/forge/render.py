"""Offline renderer for GeckoLib models: reads the *exported* .geo.json / .animation.json / PNG
and draws them exactly the way GeckoLib 4.9 does in game (no Blockbench, no screenshots).

Conventions copied from GeckoLib's source (BakedModelFactory, RenderUtil, BakedAnimationsAdapter):
  file -> game space:  pivot x and cube x are negated (cube origin x' = -(x + size_x));
                       rotations (rest and keyframes) become (-rx, -ry, +rz);
                       keyframe position x is negated.
  bone matrix:         M = M_parent * T(anim_pos) * T(pivot) * Rz * Ry * Rx * S * T(-pivot)
  cube matrix:         T(pivot) * Rz * Ry * Rx * T(-pivot)
  rotation keyframes are added to the rest rotation; easing belongs to the keyframe that ENDS a segment.
Game space ("mob space"): +Y up, the mob looks toward -Z, +X is the mob's RIGHT side.
Units are model pixels (1/16 block).
"""
from __future__ import annotations

import bisect
import json
import math
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

# ----------------------------------------------------------------------------- math

def rx(a):
    c, s = math.cos(a), math.sin(a)
    return np.array([[1, 0, 0, 0], [0, c, -s, 0], [0, s, c, 0], [0, 0, 0, 1]], float)

def ry(a):
    c, s = math.cos(a), math.sin(a)
    return np.array([[c, 0, s, 0], [0, 1, 0, 0], [-s, 0, c, 0], [0, 0, 0, 1]], float)

def rz(a):
    c, s = math.cos(a), math.sin(a)
    return np.array([[c, -s, 0, 0], [s, c, 0, 0], [0, 0, 1, 0], [0, 0, 0, 1]], float)

def tr(x, y, z):
    m = np.eye(4)
    m[:3, 3] = (x, y, z)
    return m

def sc(x, y, z):
    return np.diag([x, y, z, 1.0])

def rot_zyx(r):  # r in radians, game space
    return rz(r[2]) @ ry(r[1]) @ rx(r[0])

# ----------------------------------------------------------------------------- easing (GeckoLib names)

def _in(f): return f
def _out(f): return lambda t: 1 - f(1 - t)
def _inout(f): return lambda t: f(2 * t) / 2 if t < 0.5 else 1 - f(2 - 2 * t) / 2
_sine = lambda t: 1 - math.cos(t * math.pi / 2)
_quad = lambda t: t * t
_cubic = lambda t: t ** 3
_quart = lambda t: t ** 4
_quint = lambda t: t ** 5
_circ = lambda t: 1 - math.sqrt(max(0.0, 1 - t * t))
_expo = lambda t: 0.0 if t == 0 else 2 ** (10 * (t - 1))
_back = lambda t: t * t * (2.70158 * t - 1.70158)
EASINGS = {"linear": lambda t: t}
for _n, _f in (("sine", _sine), ("quad", _quad), ("cubic", _cubic), ("quart", _quart),
               ("quint", _quint), ("circ", _circ), ("expo", _expo), ("back", _back)):
    EASINGS[f"easein{_n}"] = _in(_f)
    EASINGS[f"easeout{_n}"] = _out(_f)
    EASINGS[f"easeinout{_n}"] = _inout(_f)

def ease(name, t):
    return EASINGS.get((name or "linear").lower(), EASINGS["linear"])(t)

# ----------------------------------------------------------------------------- loading

class Geo:
    def __init__(self, path_or_dict):
        src = path_or_dict if isinstance(path_or_dict, dict) else json.loads(Path(path_or_dict).read_text(encoding="utf-8"))
        d = src["minecraft:geometry"][0]
        desc = d["description"]
        self.tw, self.th = desc["texture_width"], desc["texture_height"]
        self.bones = {}
        self.order = []
        for b in d["bones"]:
            p = b.get("pivot", [0, 0, 0])
            r = b.get("rotation", [0, 0, 0])
            cubes = []
            for c in b.get("cubes", []):
                o, s = c["origin"], c["size"]
                cp = c.get("pivot", [0, 0, 0])
                cr = c.get("rotation", [0, 0, 0])
                cubes.append(dict(
                    origin=np.array([-(o[0] + s[0]), o[1], o[2]], float), size=np.array(s, float),
                    pivot=np.array([-cp[0], cp[1], cp[2]], float),
                    rot=np.radians([-cr[0], -cr[1], cr[2]]), uv=c["uv"], inflate=c.get("inflate", 0.0),
                    mirror=bool(c.get("mirror", b.get("mirror", False)))))
            self.bones[b["name"]] = dict(parent=b.get("parent"), pivot=np.array([-p[0], p[1], p[2]], float),
                                         rot=np.radians([-r[0], -r[1], r[2]]), cubes=cubes)
            self.order.append(b["name"])


class Animations:
    def __init__(self, path):
        self.anims = json.loads(Path(path).read_text(encoding="utf-8"))["animations"]
        self._keys = {}

    def names(self):
        return list(self.anims)

    def find(self, short):
        for k in self.anims:
            if k == short or k.endswith("." + short):
                return k
        raise KeyError(short)

    def length(self, name):
        return float(self.anims[self.find(name)].get("animation_length", 0))

    def _sample(self, chan, t, default):
        if isinstance(chan, (list, int, float)):
            return _vec(chan, default)
        # ordenar as chaves uma vez por canal, não por quadro (o objeto guardado segura o id do canal)
        got = self._keys.get(id(chan))
        if got is None or got[0] is not chan or len(got[1]) != len(chan):
            keys = sorted(((float(k), v) for k, v in chan.items()), key=lambda kv: kv[0])
            got = self._keys[id(chan)] = (chan, [k for k, _ in keys], [v for _, v in keys])
        ts, vs = got[1], got[2]
        if t <= ts[0]:
            return _vec(vs[0], default)
        i = bisect.bisect_left(ts, t)                          # a primeira chave com tempo >= t
        if i == len(ts):
            return _vec(vs[-1], default)
        t0, t1, v1 = ts[i - 1], ts[i], vs[i]
        a = _vec(vs[i - 1], default)
        b = _vec(v1, default)
        e = v1.get("easing") if isinstance(v1, dict) else None
        u = 0.0 if t1 == t0 else ease(e, (t - t0) / (t1 - t0))
        return a + (b - a) * u

    def pose(self, name, t):
        """Returns {bone: (rot_deg_file, pos_file, scale)} for one animation at time t (seconds)."""
        if not name:
            return {}
        a = self.anims[self.find(name)]
        out = {}
        for bone, ch in a.get("bones", {}).items():
            r = self._sample(ch["rotation"], t, 0) if "rotation" in ch else np.zeros(3)
            p = self._sample(ch["position"], t, 0) if "position" in ch else np.zeros(3)
            s = self._sample(ch["scale"], t, 1) if "scale" in ch else np.ones(3)
            out[bone] = (r, p, s)
        return out


def _vec(v, default):
    if isinstance(v, dict):
        v = v.get("vector", v.get("post", v.get("pre")))
        if isinstance(v, dict):
            v = v.get("vector")
    if isinstance(v, (int, float)):
        return np.array([v, v, v], float)
    return np.array([float(x) if not isinstance(x, str) else default for x in v], float)

# ----------------------------------------------------------------------------- posing

def bone_matrices(geo: Geo, pose: dict):
    mats = {}
    def get(name):
        if name in mats:
            return mats[name]
        b = geo.bones[name]
        parent = get(b["parent"]) if b["parent"] in geo.bones else np.eye(4)
        r, p, s = pose.get(name, (np.zeros(3), np.zeros(3), np.ones(3)))
        rot = b["rot"] + np.radians([-r[0], -r[1], r[2]])
        piv = b["pivot"]
        m = parent @ tr(-p[0], p[1], p[2]) @ tr(*piv) @ rot_zyx(rot) @ sc(*s) @ tr(*(-piv))
        mats[name] = m
        return m
    for n in geo.order:
        get(n)
    return mats


def cube_quads(c, tw, th):
    """Yields (face, 4 corner points (game space, before matrices), 4 uv pairs in pixels) like GeckoLib box UV."""
    o, s, inf = c["origin"], c["size"], c["inflate"]
    x0, y0, z0 = o - inf
    x1, y1, z1 = o + s + inf
    # VertexSet naming in GeckoLib: Left/Right = z0/z1, Back/Front = x0/x1
    BLB, BRB, TLB, TRB = (x0, y0, z0), (x0, y0, z1), (x0, y1, z0), (x0, y1, z1)
    TLF, TRF, BLF, BRF = (x1, y1, z0), (x1, y1, z1), (x1, y0, z0), (x1, y0, z1)
    quads = {"west": [TRB, TLB, BLB, BRB], "east": [TLF, TRF, BRF, BLF], "north": [TLB, TLF, BLF, BLB],
             "south": [TRF, TRB, BRB, BRF], "up": [TRB, TRF, TLF, TLB], "down": [BLB, BLF, BRF, BRB]}
    if c["mirror"]:
        quads["west"], quads["east"] = quads["east"], quads["west"]
    u, v = c["uv"]
    W, H, D = (math.floor(x) for x in s)
    rects = {"west": (u + D + W, v + D, D, H), "east": (u, v + D, D, H), "north": (u + D, v + D, W, H),
             "south": (u + D + W + D, v + D, W, H), "up": (u + D, v, W, D), "down": (u + D + W, v + D, W, -D)}
    for face, verts in quads.items():
        uu, vv, us, vs = rects[face]
        a, b = uu, uu + us
        if not c["mirror"]:
            a, b = b, a
        uvs = [(a, vv), (b, vv), (b, vv + vs), (a, vv + vs)]
        yield face, np.array(verts, float), np.array(uvs, float)


NORMALS = {"west": (-1, 0, 0), "east": (1, 0, 0), "north": (0, 0, -1), "south": (0, 0, 1),
           "up": (0, 1, 0), "down": (0, -1, 0)}
# Minecraft entity lights (world space, mob faces +Z in world = -Z in model, so x and z are flipped)
_L0 = np.array([-0.2, 1.0, 0.7]); _L0 /= np.linalg.norm(_L0)
_L1 = np.array([0.2, 1.0, -0.7]); _L1 /= np.linalg.norm(_L1)


def _cube_cache(geo: Geo):
    """Por cubo, o que não depende da pose (matrizes do pivô e da rotação do cubo, cantos e UV das faces),
    calculado uma vez por Geo. As contas por pose ficam na mesma ordem de antes (resultados idênticos)."""
    cache = getattr(geo, "_cube_cache", None)
    if cache is None:
        cache = {}
        for name in geo.order:
            items = []
            for c in geo.bones[name]["cubes"]:
                faces = [(np.c_[verts, np.ones(4)], uvs, np.array(NORMALS[face], float))
                         for face, verts, uvs in cube_quads(c, geo.tw, geo.th)]
                corners = np.unique(np.concatenate([f[0] for f in faces]), axis=0)
                items.append((tr(*c["pivot"]), rot_zyx(c["rot"]), tr(*(-c["pivot"])), faces, corners))
            cache[name] = items
        geo._cube_cache = cache
    return cache


def build_triangles(geo: Geo, pose: dict, only=None):
    """Returns list of (points[4,3] world, uv[4,2], normal[3], bone) for every face.
    only: a set of bone names to keep (None = all)."""
    mats = bone_matrices(geo, pose)
    cache = _cube_cache(geo)
    out = []
    for name in geo.order:
        if only is not None and name not in only:
            continue
        bm = mats[name]
        for A, B, C, faces, _ in cache[name]:
            cm = bm @ A @ B @ C
            for hverts, uvs, normal in faces:
                hv = hverts @ cm.T
                n = cm[:3, :3] @ normal
                nn = np.linalg.norm(n)
                out.append((hv[:, :3], uvs, n / nn if nn else n, name))
    return out


def lowest_point(geo: Geo, pose: dict):
    """(menor y, osso) entre os cantos de todos os cubos na pose: o mesmo que o mínimo de build_triangles, sem
    montar as faces."""
    mats = bone_matrices(geo, pose)
    best = (math.inf, None)
    for name, items in _cube_cache(geo).items():
        bm = mats[name]
        for A, B, C, _, corners in items:
            cand = (float((corners @ (bm @ A @ B @ C).T)[:, 1].min()), name)
            if best[1] is None or cand < best:     # mesmo desempate (y, nome) do min() de antes
                best = cand
    return best

# ----------------------------------------------------------------------------- rasterizer

class Camera:
    """Orthographic camera. yaw 0 = looking at the mob's face; yaw 90 = looking at its RIGHT side (+X)."""
    def __init__(self, yaw=30, pitch=20, scale=8.0, center=(0, 10, 0), size=(360, 300)):
        self.yaw, self.pitch, self.scale, self.center, self.size = yaw, pitch, scale, np.array(center, float), size
        # world -> camera: the camera sits at -Z (in front) for yaw 0; OpenGL style (camera looks down -Zc)
        self.R = (rx(math.radians(pitch)) @ ry(math.radians(180 + yaw)))[:3, :3]

    def project(self, P):
        q = (P - self.center) @ self.R.T
        W, H = self.size
        sx = W / 2 + q[:, 0] * self.scale
        sy = H / 2 - q[:, 1] * self.scale
        return np.c_[sx, sy, q[:, 2]]  # bigger z = nearer


def raster_into(img, zb, S, UV, color_fn, Y=None):
    """Draws one quad (4 projected points S[:, (sx, sy, depth)], bigger depth = nearer; UV[4, 2]) into
    img (H, W, 3) with the z-buffer zb. color_fn(u, v) -> (rgb (h, w, 3), alpha (h, w)); alpha <= 0.5 is
    cut. Y: the world height of the 4 corners; given, the pixels below the ground (y < 0) are cut (the terrain
    hides them in the game). Shared with forge.elements_render (same rasteriser for element models)."""
    H2, W2 = zb.shape
    for tri in ((0, 1, 2), (0, 2, 3)):
        s = S[list(tri)]
        uv = UV[list(tri)]
        xmin, xmax = int(max(0, math.floor(s[:, 0].min()))), int(min(W2 - 1, math.ceil(s[:, 0].max())))
        ymin, ymax = int(max(0, math.floor(s[:, 1].min()))), int(min(H2 - 1, math.ceil(s[:, 1].max())))
        if xmin > xmax or ymin > ymax:
            continue
        (x0, y0, _), (x1, y1, _), (x2, y2, _) = s
        den = (y1 - y2) * (x0 - x2) + (x2 - x1) * (y0 - y2)
        if abs(den) < 1e-9:
            continue
        # linha e coluna em broadcasting: os mesmos valores do meshgrid, sem montar as duas grades
        xs = (np.arange(xmin, xmax + 1) + 0.5)[None, :]
        ys = (np.arange(ymin, ymax + 1) + 0.5)[:, None]
        a = ((y1 - y2) * (xs - x2) + (x2 - x1) * (ys - y2)) / den
        b = ((y2 - y0) * (xs - x2) + (x0 - x2) * (ys - y2)) / den
        c = 1 - a - b
        m = (a >= -1e-6) & (b >= -1e-6) & (c >= -1e-6)
        if Y is not None:
            yt = np.asarray(Y, float)[list(tri)]
            m &= (a * yt[0] + b * yt[1] + c * yt[2]) >= -0.05
        if not m.any():
            continue
        z = a * s[0, 2] + b * s[1, 2] + c * s[2, 2]
        sub = zb[ymin:ymax + 1, xmin:xmax + 1]
        m &= z > sub
        if not m.any():
            continue
        u = a * uv[0, 0] + b * uv[1, 0] + c * uv[2, 0]
        v = a * uv[0, 1] + b * uv[1, 1] + c * uv[2, 1]
        col, alpha = color_fn(u, v)
        m &= alpha > 0.5
        sub[m] = z[m]
        img[ymin:ymax + 1, xmin:xmax + 1][m] = col[m]


_GROUND_CACHE: dict = {}


def render(geo: Geo, tex: Image.Image, pose: dict, cam: Camera, bg=(236, 233, 240), ground=True, ssaa=2,
           only=None, flat=False, ground_shift=None, clip_ground=False, under=None, over=None):
    """only: draw only these bones (close-ups). flat: no entity light (silhouettes, id renders).
    ground_shift: (x, z) em unidades da geometria: o chão anda por baixo do mob (root motion, marchas), em ladrilhos
    maiores para o olho seguir; um pé plantado tem de ficar parado sobre o mesmo ladrilho.
    clip_ground: corta o que está abaixo do chão (y < 0), como a terra esconde no jogo (a folha de revisão usa).
    under / over: fn(img, zb, cam) chamada antes / depois do modelo, na resolução do ssaa (forge.mobfx desenha
    o chão e as partículas do JSON assim, com o mesmo z-buffer)."""
    W, H = cam.size
    W2, H2 = W * ssaa, H * ssaa
    img = np.zeros((H2, W2, 3), float); img[:] = bg
    zb = np.full((H2, W2), -1e9)
    texa = np.asarray(tex.convert("RGBA"), float)
    th, tw = texa.shape[:2]
    cam2 = Camera(cam.yaw, cam.pitch, cam.scale * ssaa, cam.center, (W2, H2))

    def raster(P, UV, color_fn):
        raster_into(img, zb, cam2.project(P), UV, color_fn)

    if ground:
        # o chão quadriculado só depende da câmera: desenhado uma vez por câmera (os quadros de uma animação
        # repetem a mesma) e copiado depois
        g, span = (2.0, 40) if ground_shift is None else (8.0, 160)
        sx, sz = (0.0, 0.0) if ground_shift is None else (ground_shift[0] % (2 * g), ground_shift[1] % (2 * g))
        gkey = (cam2.yaw, cam2.pitch, cam2.scale, tuple(cam2.center), cam2.size, tuple(bg), span, round(sx, 3), round(sz, 3))
        cached = _GROUND_CACHE.get(gkey)
        if cached is None:
            step = int(g)
            for i in range(-span // 2, span // 2, step):
                for j in range(-span // 2, span // 2, step):
                    x0, z0 = i - sx, j - sz
                    P = np.array([[x0, 0, z0], [x0 + g, 0, z0], [x0 + g, 0, z0 + g], [x0, 0, z0 + g]], float)
                    shade = 0.9 if ((i + j) // step) % 2 == 0 else 0.85
                    base = np.array(bg) * shade
                    raster(P, np.zeros((4, 2)), lambda u, v, base=base: (np.broadcast_to(base, u.shape + (3,)),
                                                                         np.ones(u.shape)))
            if len(_GROUND_CACHE) > 64:
                _GROUND_CACHE.clear()
            _GROUND_CACHE[gkey] = (img.copy(), zb.copy())
        else:
            img[:], zb[:] = cached
    if under:
        under(img, zb, cam2)
    for P, UV, n, _ in build_triangles(geo, pose, only):
        lit = 1.0 if flat else min(1.0, 0.4 + 0.6 * (max(0.0, n @ _L0) + max(0.0, n @ _L1)))
        def color_fn(u, v, lit=lit):
            iu = np.clip(np.floor(u - 1e-4 * np.sign(u)), 0, tw - 1).astype(int)
            iv = np.clip(np.floor(v - 1e-4 * np.sign(v)), 0, th - 1).astype(int)
            t = texa[iv, iu]
            return t[..., :3] * lit, t[..., 3] / 255.0
        if clip_ground:
            raster_into(img, zb, cam2.project(P), UV, color_fn, P[:, 1])
        else:
            raster(P, UV, color_fn)

    if over:
        over(img, zb, cam2)
    out = Image.fromarray(np.clip(img, 0, 255).astype(np.uint8))
    if ssaa > 1:
        out = out.resize((W, H), Image.LANCZOS)
    return out

# ----------------------------------------------------------------------------- sheets

VIEWS = {"front": (0, 12), "right": (90, 8), "left": (-90, 8), "back": (180, 15),
         "3/4 right": (40, 22), "3/4 left": (-40, 22), "top": (20, 70)}

def fit_camera(geo, pose, yaw, pitch, size, margin=0.9, only=None):
    pts = np.concatenate([P for P, *_ in build_triangles(geo, pose, only)])
    cam = Camera(yaw, pitch, 1.0, (0, 0, 0), size)
    q = cam.project(pts)
    w = q[:, 0].max() - q[:, 0].min()
    h = q[:, 1].max() - q[:, 1].min()
    scale = margin * min(size[0] / max(w, 1e-6), size[1] / max(h, 1e-6))
    cx = (q[:, 0].max() + q[:, 0].min()) / 2 - size[0] / 2
    cy = (q[:, 1].max() + q[:, 1].min()) / 2 - size[1] / 2
    center = np.array([0.0, 0.0, 0.0]) + cam.R.T @ np.array([cx, -cy, 0.0])
    return scale, center


def label(img, text):
    d = ImageDraw.Draw(img)
    d.text((6, 4), text, fill=(40, 30, 50))
    return img


def sheet(images, cols):
    w, h = images[0].size
    rows = math.ceil(len(images) / cols)
    out = Image.new("RGB", (w * cols, h * rows), (236, 233, 240))
    for i, im in enumerate(images):
        out.paste(im, ((i % cols) * w, (i // cols) * h))
    return out


def contact_sheet(geo, tex, size=(380, 320), views=("front", "3/4 right", "right", "3/4 left", "left", "back"),
                  pose=None, scale=None, center=None):
    pose = pose or {}
    if scale is None:
        # one scale for every view, so the sizes compare
        scale = min(fit_camera(geo, pose, *VIEWS[v], size)[0] for v in views)
    if center is None:
        pts = np.concatenate([P for P, *_ in build_triangles(geo, pose)])
        center = tuple((pts.max(0) + pts.min(0)) / 2)
    ims = []
    for v in views:
        yaw, pitch = VIEWS[v]
        ims.append(label(render(geo, tex, pose, Camera(yaw, pitch, scale, center, size)), v))
    return sheet(ims, 3)


def anim_frames(geo, tex, anims, name, times, view="right", size=(380, 300), scale=7.0, center=(0, 10, -2),
                root=None):
    """root: fn(t) -> (x, z) deslocamento da entidade em unidades da geometria (o chão anda por baixo)."""
    yaw, pitch = VIEWS.get(view, (view, 10)) if isinstance(view, str) else view
    ims = []
    for t in times:
        pose = anims.pose(name, t)
        ims.append(label(render(geo, tex, pose, Camera(yaw, pitch, scale, center, size),
                                ground_shift=None if root is None else root(t)), f"{name} {t:.2f}s"))
    return ims


class _Baked:
    """As poses já amostradas de uma animação, para mandar a outro processo só o que a folha usa."""

    def __init__(self, poses):
        self.poses = poses

    def pose(self, name, t):
        return self.poses[t]


def anim_sheet(job):
    """Uma folha de quadros de uma animação (forge/__main__.previews manda cada uma a um processo; por isso mora aqui e não lá:
    o processo filho não enxerga o `__main__` da forja)."""
    geo, tex, poses, roots, short, times, cam, path = job
    ims = anim_frames(geo, tex, _Baked(poses), short, times, root=None if roots is None else roots.__getitem__, **cam)
    sheet(ims, 4).save(path)


def anim_gif(geo, tex, anims, name, path, fps=20, view="3/4 right", size=(320, 260), scale=6.5, center=(0, 10, -2),
             root=None, fx=None):
    """root: fn(t) -> (x, z), o chão anda por baixo. fx: um forge.mobfx.MobFx da animação (partículas do JSON, alvo
    e área de acerto por cima dos quadros)."""
    L = anims.length(name)
    n = max(2, int(round(L * fps)))
    yaw, pitch = VIEWS[view] if isinstance(view, str) else view
    frames = []
    for i in range(n):
        under, over = fx.layers(L * i / n) if fx else (None, None)
        frames.append(render(geo, tex, anims.pose(name, L * i / n), Camera(yaw, pitch, scale, center, size), ssaa=1,
                             ground_shift=None if root is None else root(L * i / n), under=under, over=over))
    # sem pontilhado: o dithering do GIF muda a cada quadro e cintila como z-fighting
    frames = [f.convert("RGB").quantize(colors=255, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE)
              for f in frames]
    frames[0].save(path, save_all=True, append_images=frames[1:], duration=int(1000 / fps), loop=0)


if __name__ == "__main__":
    import sys
    geo_p, anim_p, tex_p, out = sys.argv[1:5]
    g, a, t = Geo(geo_p), Animations(anim_p), Image.open(tex_p)
    contact_sheet(g, t).save(out)
    print("saved", out)
