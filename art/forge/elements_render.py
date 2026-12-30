"""Offline renderer for element models (block/item JSON format), reusing the rasteriser of
forge.render (render.raster_into): only the triangle assembly changes (block elements instead of
GeckoLib cubes) (docs/FORJA_ITENS_V3.md 2.1, 4.4).

Two light models:
    entity  the two diffuse lights of forge.render (held item, entity, projectile)
    block   face light of the block forge preview: up 1.0, north/south 0.8, east/west 0.6, down 0.5
Elements with neoforge_data block_light 15 are drawn at full light.

API:
    triangles(model_json, tex_size, M=None) -> [(P[4,3], uv[4,2] px, n[3], name, glow)]
    draw(items, cam, size, bg, ssaa) -> Image          items: (tris, texture RGBA array | colour, light)
    render(model_json, tex, cam, light="entity", M=None) -> Image   one model alone
    held_scenes(...)    third person on a reference player, approximate first person, ground
    card(item_id, model_json, tex, icon, vanilla=[(name, img)], vanilla_held=img) -> the all-perspectives card
    arrow_test(out_png) -> max pixel difference between the GeckoLib and the element path (0 = identical)

Game chains (1.21.1, conferred in ItemInHandLayer, HumanoidModel, ItemInHandRenderer, ItemEntityRenderer,
ItemRenderer), all in px:
    third person   W · T(arm pivot) · Rx(arm) · Rx(-90) · Ry(180) · T(±1, 2, -10) · display · T(-8, -8, -8)
                   right arm pivot (-5, 2, 0) in the player model (Y down), ArmPose.ITEM: xRot = -18 deg
    first person   view space: T(±8.96, -8.32, -11.52) · display · T(-8, -8, -8), camera at the eye, FOV 70
    ground         T(0, 1.6 + 4 · scale_y, 0) · Ry(spin) · display · T(-8, -8, -8)
    display        T(translation) · Rx · Ry · Rz · S(scale)   (ItemTransform.apply, rotationXYZ)
"""
from __future__ import annotations

import math

import numpy as np
from PIL import Image, ImageDraw, ImageFont

from . import render as R
from .elements import face_corners, uv_at

BLOCK_FACE_LIGHT = {"up": 1.0, "north": 0.8, "south": 0.8, "east": 0.6, "west": 0.6, "down": 0.5}
FACES = ("down", "up", "north", "south", "west", "east")
NORMAL = {"down": (0, -1, 0), "up": (0, 1, 0), "north": (0, 0, -1), "south": (0, 0, 1), "west": (-1, 0, 0),
          "east": (1, 0, 0)}
RESCALE_22_5 = 1.0 / math.cos(math.radians(22.5)) - 1.0
RESCALE_45 = 1.0 / math.cos(math.radians(45.0)) - 1.0
BG = (236, 233, 240)
INK = (40, 30, 50)


# ============================================================================ math

def deg_xyz(r):
    """ItemTransform rotation: Quaternionf.rotationXYZ(x, y, z) = Rx · Ry · Rz (degrees)."""
    return R.rx(math.radians(r[0])) @ R.ry(math.radians(r[1])) @ R.rz(math.radians(r[2]))


def display_matrix(d, left=False):
    """ItemTransform.apply as a 4x4 (px). left=True: the game's left-hand mirror of the same values."""
    if not d:
        return np.eye(4)
    t = list(d.get("translation", [0, 0, 0]))
    r = list(d.get("rotation", [0, 0, 0]))
    s = d.get("scale", [1, 1, 1])
    if left:
        t[0], r[1], r[2] = -t[0], -r[1], -r[2]
    return R.tr(*t) @ deg_xyz(r) @ R.sc(*s)


# ============================================================================ triangles

def _element_matrix(el):
    rot = el.get("rotation")
    if not rot or not rot.get("angle"):
        return np.eye(4)
    ang = math.radians(rot["angle"])
    o = np.array(rot["origin"], float)
    Rm = {"x": R.rx, "y": R.ry, "z": R.rz}[rot["axis"]](ang)
    if rot.get("rescale"):
        f = RESCALE_22_5 if abs(rot["angle"]) == 22.5 else RESCALE_45
        sv = [1 + f * (0 if a == rot["axis"] else 1) for a in "xyz"]
    else:
        sv = [1, 1, 1]
    # FaceBakery.rotateVertexBy: (v - origin) rotated, then multiplied by the scale vector, + origin
    return R.tr(*o) @ R.sc(*sv) @ Rm @ R.tr(*(-o))


def triangles(model_json, tex_size, M=None):
    """Every face of every element as (P[4,3], uv[4,2] in texture px, unit normal, element name, glow)."""
    tw, th = tex_size
    M = np.eye(4) if M is None else M
    transform = model_json.get("transform")
    rotation = transform.get("rotation") if isinstance(transform, dict) else None
    yaw = rotation.get("y", 0) if isinstance(rotation, dict) else 0
    if yaw:
        c, s = np.cos(np.radians(yaw)), np.sin(np.radians(yaw))
        T = np.array([[c, 0, s, 8 - 8 * c - 8 * s], [0, 1, 0, 0], [-s, 0, c, 8 + 8 * s - 8 * c], [0, 0, 0, 1]])
        M = M @ T
    out = []
    for el in model_json.get("elements", []):
        E = M @ _element_matrix(el)
        glow = el.get("neoforge_data", {}).get("block_light", 0) >= 15
        for face, fd in el.get("faces", {}).items():
            P = face_corners(el["from"], el["to"], face)
            uv = fd.get("uv")
            if uv is None:      # the game derives it from the position; the forge always writes it
                continue
            rot = fd.get("rotation", 0)
            UV = np.array([uv_at(uv, rot, i) for i in range(4)], float)
            UV[:, 0] *= tw / 16.0
            UV[:, 1] *= th / 16.0
            Pw = (np.c_[P, np.ones(4)] @ E.T)[:, :3]
            n = E[:3, :3] @ np.array(NORMAL[face], float)
            nn = np.linalg.norm(n)
            out.append((Pw, UV, n / nn if nn else n, el.get("name", ""), glow, face))
    return out


def light_of(n, light, glow=False, face=None):
    if glow or light == "flat":
        return 1.0
    if light == "block":
        return BLOCK_FACE_LIGHT[face] if face else 1.0
    return min(1.0, 0.4 + 0.6 * (max(0.0, n @ R._L0) + max(0.0, n @ R._L1)))


# ============================================================================ cameras

class Persp:
    """Perspective camera in view space (eye at the origin looking -Z, +Y up), vertical FOV in degrees."""
    def __init__(self, fov=70.0, size=(300, 240)):
        self.fov, self.size = fov, size
        self.f = (size[1] / 2) / math.tan(math.radians(fov) / 2)

    def scaled(self, k):
        return Persp(self.fov, (self.size[0] * k, self.size[1] * k))

    def project(self, P):
        W, H = self.size
        z = np.minimum(P[:, 2], -1e-3)
        return np.c_[W / 2 + self.f * P[:, 0] / -z, H / 2 - self.f * P[:, 1] / -z, P[:, 2]]


def _scaled(cam, k):
    if isinstance(cam, Persp):
        return cam.scaled(k)
    return R.Camera(cam.yaw, cam.pitch, cam.scale * k, cam.center, (cam.size[0] * k, cam.size[1] * k))


def fit(points, yaw, pitch, size, margin=0.86):
    """Orthographic camera that frames these points."""
    cam = R.Camera(yaw, pitch, 1.0, (0, 0, 0), size)
    q = cam.project(points)
    w = q[:, 0].max() - q[:, 0].min()
    h = q[:, 1].max() - q[:, 1].min()
    scale = margin * min(size[0] / max(w, 1e-6), size[1] / max(h, 1e-6))
    cx = (q[:, 0].max() + q[:, 0].min()) / 2 - size[0] / 2
    cy = (q[:, 1].max() + q[:, 1].min()) / 2 - size[1] / 2
    center = cam.R.T @ np.array([cx, -cy, 0.0])
    return R.Camera(yaw, pitch, scale, tuple(center), size)


# ============================================================================ drawing

def draw(items, cam, bg=BG, ssaa=2, silhouette=None, dim=1.0):
    """items: list of (tris, tex, light). tex: RGBA float array (h, w, 4) or an RGB colour (solid).
    silhouette: an RGB colour -> everything drawn flat in that colour.
    dim: light multiplier for everything that does not glow (low-light previews of block pieces)."""
    W, H = cam.size
    cam2 = _scaled(cam, ssaa)
    img = np.zeros((H * ssaa, W * ssaa, 3), float)
    img[:] = bg
    zb = np.full((H * ssaa, W * ssaa), -1e9)
    for tris, tex, light in items:
        solid = not isinstance(tex, np.ndarray)
        if not solid:
            th, tw = tex.shape[:2]
        for P, UV, n, name, glow, face in tris:
            lit = light_of(n, light, glow, face)
            if not glow:
                lit = lit * dim

            def color_fn(u, v, lit=lit):
                if silhouette is not None and solid:
                    return np.broadcast_to(np.array(silhouette, float), u.shape + (3,)), np.ones(u.shape)
                if solid:
                    return np.broadcast_to(np.array(tex, float) * lit, u.shape + (3,)), np.ones(u.shape)
                iu = np.clip(np.floor(u - 1e-4 * np.sign(u)), 0, tw - 1).astype(int)
                iv = np.clip(np.floor(v - 1e-4 * np.sign(v)), 0, th - 1).astype(int)
                t = tex[iv, iu]
                if silhouette is not None:
                    return np.broadcast_to(np.array(silhouette, float), u.shape + (3,)), t[..., 3] / 255.0
                return t[..., :3] * lit, t[..., 3] / 255.0
            R.raster_into(img, zb, cam2.project(P), UV, color_fn)
    out = Image.fromarray(np.clip(img, 0, 255).astype(np.uint8))
    return out.resize((W, H), Image.LANCZOS) if ssaa > 1 else out


def tex_array(img):
    return np.asarray(img.convert("RGBA"), float)


def render(model_json, tex, cam, light="entity", M=None, bg=BG, ssaa=2):
    t = tex_array(tex)
    return draw([(triangles(model_json, (t.shape[1], t.shape[0]), M), t, light)], cam, bg, ssaa)


def _points(items):
    return np.concatenate([P for tris, _, _ in items for P, *_ in tris])


# ============================================================================ reference scenes

def _box_tris(frm, to, M, name):
    el = {"from": list(frm), "to": list(to), "faces": {f: {"uv": [0, 0, 16, 16]} for f in FACES}}
    return triangles({"elements": [el]}, (16, 16), M)


# the player model (HumanoidModel, Y down, px), drawn in the world as W · p: the player looks to -Z,
# his right side is +X (the convention of forge.render)
W_PLAYER = R.tr(0, 24, 0) @ R.sc(-1, -1, 1)
ARM_ITEM_X = -18.0                       # ArmPose.ITEM: xRot = xRot * 0.5 - PI/10
SKIN, SHIRT, PANTS = (196, 150, 120), (70, 110, 150), (62, 58, 110)


def player_tris(right_arm_x=ARM_ITEM_X, left_arm_x=ARM_ITEM_X):
    parts = []
    W = W_PLAYER
    parts.append((_box_tris((-4, -8, -4), (4, 0, 4), W, "head"), SKIN, "entity"))
    parts.append((_box_tris((-4, 0, -2), (4, 12, 2), W, "body"), SHIRT, "entity"))
    for px, ax in ((-5, right_arm_x), (5, left_arm_x)):
        A = W @ R.tr(px, 2, 0) @ R.rx(math.radians(ax))
        lo = (-3, -2, -2) if px < 0 else (-1, -2, -2)
        parts.append((_box_tris(lo, (lo[0] + 4, 10, 2), A, "arm"), SKIN, "entity"))
    for px in (-1.9, 1.9):
        parts.append((_box_tris((-2, 0, -2), (2, 12, 2), W @ R.tr(px, 12, 0), "leg"), PANTS, "entity"))
    return parts


def hand_matrix(display, left=False, arm_x=ARM_ITEM_X):
    """Third person: model px of the item -> world (see the module docstring)."""
    px = 5 if left else -5
    D = display_matrix(display, left)
    return (W_PLAYER @ R.tr(px, 2, 0) @ R.rx(math.radians(arm_x)) @ R.rx(math.radians(-90)) @
            R.ry(math.radians(180)) @ R.tr(-1 if left else 1, 2, -10) @ D @ R.tr(-8, -8, -8))


def first_person_matrix(display, left=False):
    i = -1 if left else 1
    return R.tr(i * 0.56 * 16, -0.52 * 16, -0.72 * 16) @ display_matrix(display, left) @ R.tr(-8, -8, -8)


def ground_matrix(display, spin=0.0):
    sy = display.get("scale", [1, 1, 1])[1] if display else 1.0
    return R.tr(0, 1.6 + 4 * sy, 0) @ R.ry(math.radians(spin)) @ display_matrix(display) @ R.tr(-8, -8, -8)


def sprite_model(size=16):
    """A flat item/generated stand-in (front and back quads, alpha cut) for vanilla references."""
    el = {"from": [0, 0, 7.5], "to": [16, 16, 8.5],
          "faces": {"north": {"uv": [16, 0, 0, 16]}, "south": {"uv": [0, 0, 16, 16]}}}
    return {"elements": [el]}


VANILLA_HANDHELD = {"thirdperson_righthand": {"rotation": [0, -90, 55], "translation": [0, 4.0, 0.5],
                                              "scale": [0.85] * 3},
                    "thirdperson_lefthand": {"rotation": [0, 90, -55], "translation": [0, 4.0, 0.5],
                                             "scale": [0.85] * 3}}


def third_person(model_json, tex, yaw, pitch=12, size=(260, 300), vanilla_left=None):
    """The reference player holding the item in the right hand (and, optionally, a vanilla handheld item
    in the left hand for scale)."""
    t = tex_array(tex)
    d = model_json["display"].get("thirdperson_righthand")
    items = player_tris()
    items.append((triangles(model_json, (t.shape[1], t.shape[0]), hand_matrix(d)), t, "entity"))
    if vanilla_left is not None:
        vt = tex_array(vanilla_left)
        items.append((triangles(sprite_model(), (vt.shape[1], vt.shape[0]),
                                hand_matrix(VANILLA_HANDHELD["thirdperson_lefthand"], left=True)), vt, "entity"))
    pts = _points(items)
    cam = fit(np.vstack([pts, [[0, 0, 0], [0, 34, 0]]]), yaw, pitch, size)
    return draw(items, cam)


VANILLA_FP = {"rotation": [0, -90, 25], "translation": [1.13, 3.2, 1.13], "scale": [0.68] * 3}


def first_person(model_json, tex, size=(384, 216), vanilla=None):
    """Camera at the eye, vertical FOV 70, 16:9. vanilla: a handheld texture drawn in the LEFT hand with
    the vanilla handheld transform, for comparison."""
    t = tex_array(tex)
    d = model_json["display"].get("firstperson_righthand")
    items = [(triangles(model_json, (t.shape[1], t.shape[0]), first_person_matrix(d)), t, "entity")]
    if vanilla is not None:
        vt = tex_array(vanilla)
        items.append((triangles(sprite_model(), (vt.shape[1], vt.shape[0]),
                                first_person_matrix(VANILLA_FP, left=True)), vt, "entity"))
    return draw(items, Persp(70.0, size), bg=(150, 176, 205))


def view_mean(model_json, tex, yaw=35, pitch=20):
    """Mean sRGB of the model as seen (close 3/4, entity light): what the eye compares with the icon."""
    t = tex_array(tex)
    tris = triangles(model_json, (t.shape[1], t.shape[0]))
    pts = np.concatenate([P for P, *_ in tris])
    bg = (255, 0, 255)
    im = np.asarray(draw([(tris, t, "entity")], fit(pts, yaw, pitch, (200, 260)), bg=bg, ssaa=1), float)
    m = np.any(np.abs(im - bg) > 1, -1)
    return im[m].mean(0) if m.any() else np.zeros(3)


def ground(model_json, tex, spin=30.0, size=(180, 180)):
    t = tex_array(tex)
    d = model_json["display"].get("ground")
    items = [(triangles(model_json, (t.shape[1], t.shape[0]), ground_matrix(d, spin)), t, "entity")]
    floor = [(_box_tris((-12, -1, -12), (12, 0, 12), np.eye(4), "floor"), (120, 160, 90), "block")]
    cam = fit(np.vstack([_points(items), [[-6, 0, -6], [6, 0, 6]]]), 30, 25, size, margin=0.75)
    return draw(floor + items, cam)


# ============================================================================ 2D bits (slots, frame)

def _font(size=12):
    for f in ("arial.ttf", "DejaVuSans.ttf"):
        try:
            return ImageFont.truetype(f, size)
        except OSError:
            pass
    return ImageFont.load_default()


def label(img, text, h=18, bg=(250, 248, 252)):
    out = Image.new("RGB", (img.width, img.height + h), bg)
    out.paste(img, (0, h))
    ImageDraw.Draw(out).text((4, 2), text, fill=INK, font=_font(12))
    return out


def hstack(imgs, gap=8, bg=(250, 248, 252)):
    w = sum(i.width for i in imgs) + gap * (len(imgs) - 1)
    h = max(i.height for i in imgs)
    out = Image.new("RGB", (w, h), bg)
    x = 0
    for i in imgs:
        out.paste(i, (x, 0))
        x += i.width + gap
    return out


def vstack(imgs, gap=10, bg=(250, 248, 252)):
    w = max(i.width for i in imgs)
    h = sum(i.height for i in imgs) + gap * (len(imgs) - 1)
    out = Image.new("RGB", (w, h), bg)
    y = 0
    for i in imgs:
        out.paste(i, (0, y))
        y += i.height + gap
    return out


def slot(icon, gs, dark=False):
    """A vanilla inventory slot (18 GUI px) with the icon drawn in 16 GUI px, at gui scale gs."""
    S = 18 * gs
    bg = (55, 55, 55) if dark else (139, 139, 139)
    out = Image.new("RGB", (S, S), bg)
    d = ImageDraw.Draw(out)
    d.rectangle([0, 0, S - 1, gs - 1], fill=(55, 55, 55) if not dark else (25, 25, 25))
    d.rectangle([0, 0, gs - 1, S - 1], fill=(55, 55, 55) if not dark else (25, 25, 25))
    d.rectangle([0, S - gs, S - 1, S - 1], fill=(255, 255, 255) if not dark else (80, 80, 80))
    d.rectangle([S - gs, 0, S - 1, S - 1], fill=(255, 255, 255) if not dark else (80, 80, 80))
    ic = icon.convert("RGBA").resize((16 * gs, 16 * gs), Image.NEAREST)
    out.paste(ic, (gs, gs), ic)
    return out


def item_frame(icon, size=150):
    """FIXED: the separate_transforms perspective uses the 2D icon; an oak-ish frame around it."""
    out = Image.new("RGB", (size, size), (180, 170, 150))
    d = ImageDraw.Draw(out)
    b = size // 8
    d.rectangle([0, 0, size - 1, size - 1], fill=(120, 84, 48))
    d.rectangle([b, b, size - 1 - b, size - 1 - b], fill=(150, 116, 78))
    ic = icon.convert("RGBA").resize((size - 4 * b, size - 4 * b), Image.NEAREST)
    out.paste(ic, (2 * b, 2 * b), ic)
    return out


# ============================================================================ the card (4.4)

def card(item_id, model_json, tex, icon, vanilla=(), vanilla_held=None, title=None, notes=()):
    """All perspectives of a held 3D item. vanilla: [(name, 16x16 image)] for the slot comparison;
    vanilla_held: a vanilla handheld texture put in the player's LEFT hand (scale reference)."""
    rows = []
    strips = []
    for gs in (2, 3, 4):
        light = [slot(icon, gs)] + [slot(v, gs) for _, v in vanilla]
        dark = [slot(icon, gs, True)] + [slot(v, gs, True) for _, v in vanilla]
        strips.append(label(hstack([hstack(light, 2), hstack(dark, 2)], 14),
                            f"GUI {gs}x: este | " + ", ".join(n for n, _ in vanilla) + "  (claro e escuro)"))
    rows.append(hstack(strips, 16))
    rows.append(hstack([
        label(third_person(model_json, tex, 0, vanilla_left=vanilla_held), "3ª pessoa, frente"),
        label(third_person(model_json, tex, 35, vanilla_left=vanilla_held), "3ª pessoa, 3/4 (lado da mão)"),
        label(third_person(model_json, tex, 100, 5, vanilla_left=vanilla_held), "3ª pessoa, perfil"),
        label(first_person(model_json, tex, vanilla=vanilla_held), "1ª pessoa (APROXIMADA; vanilla na esquerda)"),
    ]))
    t = tex_array(tex)
    tris = triangles(model_json, (t.shape[1], t.shape[0]))
    pts = np.concatenate([P for P, *_ in tris])
    size = (220, 300)
    close = [label(draw([(tris, t, "entity")], fit(pts, y, p, size)), txt)
             for (y, p, txt) in ((35, 20, "close 3/4"), (-145, 20, "close 3/4 (trás)"))]
    sil = [label(draw([(tris, t, "flat")], fit(pts, y, 0, (120, 300)), bg=(250, 248, 252),
                      silhouette=(20, 18, 24)), txt) for y, txt in ((0, "silhueta frente"), (90, "perfil"))]
    rows.append(hstack(close + sil + [
        label(vstack([ground(model_json, tex, 30), ground(model_json, tex, 120)], 4), "chão (giro)"),
        label(item_frame(icon), "moldura (ícone 2D)"),
    ]))
    head = Image.new("RGB", (900, 26), (250, 248, 252))
    ImageDraw.Draw(head).text((4, 4), f"{title or item_id} ({item_id})  —  {len(model_json['elements'])} elementos",
                              fill=INK, font=_font(15))
    rows.insert(0, head)
    for n in notes:
        im = Image.new("RGB", (900, 18), (250, 248, 252))
        ImageDraw.Draw(im).text((4, 2), n, fill=(120, 40, 40), font=_font(12))
        rows.append(im)
    return vstack(rows)


# ============================================================================ face-orientation test (4.2)

def arrow_test(out_png=None):
    """Cube with an arrow texture, rendered through GeckoLib (render.build_triangles) and through the
    exported elements, same camera. Returns the max pixel difference (0 = identical)."""
    from .core import Model
    from .elements import to_elements
    m = Model("_arrows", texture=64, k=1)
    m.bone("root")
    m.bone("tilted", "root", pivot=(3, 2, 1), rot=(0, 0, 22.5))
    m.box("root", "a", (-3, 0, -4), (2, 6, 4), paint=lambda t: "i")
    m.box("tilted", "b", (3, 0, -1), (6, 4, 2), paint=lambda t: "i")
    m.box("root", "c", (-6, 0, -2), (-4, 3, 2), paint=lambda t: "i", pivot=(-5, 0, 0), rot=(45, 0, 0))
    geo_d = m.geo_json()
    geo = R.Geo(geo_d)
    tex = Image.new("RGBA", (geo.tw, geo.th), (0, 0, 0, 0))
    d = ImageDraw.Draw(tex)
    palette = [(220, 60, 60), (60, 160, 70), (60, 90, 220), (230, 190, 40), (180, 70, 200), (40, 190, 200)]
    i = 0
    for b in geo.order:
        for gc in geo.bones[b]["cubes"]:
            for face, verts, uvs in R.cube_quads(gc, geo.tw, geo.th):
                u0, u1 = sorted((uvs[:, 0].min(), uvs[:, 0].max()))
                v0, v1 = sorted((uvs[:, 1].min(), uvs[:, 1].max()))
                if u1 - u0 < 1 or v1 - v0 < 1:
                    continue
                col = palette[i % len(palette)]
                i += 1
                d.rectangle([u0, v0, u1 - 1, v1 - 1], fill=col + (255,))
                # arrow: a light column on the left edge and a dark row on the top edge (asymmetric)
                d.line([u0, v0, u0, v1 - 1], fill=(250, 250, 250, 255))
                d.line([u0, v0, u1 - 1, v0], fill=(20, 20, 20, 255))
                d.point([u1 - 1, v1 - 1], fill=(255, 255, 255, 255))
    els, err = to_elements(m, geo, offset=(0, 0, 0))
    assert not err, err
    mj = {"elements": els}
    t = tex_array(tex)
    ims, worst = [], 0
    for yaw, pitch in ((30, 25), (210, -25), (120, 60)):
        gk = []
        for P, UV, n, name in R.build_triangles(geo, {}):
            gk.append((P, UV, n, name, False, None))
        el = triangles(mj, (geo.tw, geo.th))
        cam = fit(np.concatenate([P for P, *_ in gk]), yaw, pitch, (200, 200))
        a = draw([(gk, t, "entity")], cam, ssaa=1)
        b = draw([(el, t, "entity")], cam, ssaa=1)
        diff = np.abs(np.asarray(a, int) - np.asarray(b, int)).max()
        worst = max(worst, int(diff))
        ims.append(hstack([label(a, f"GeckoLib {yaw}/{pitch}"), label(b, f"elementos (dif {diff})")]))
    if out_png:
        vstack(ims).save(out_png)
    return worst
