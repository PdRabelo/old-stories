"""Element models (the Minecraft block/item model format) from a forge.core Model: 3D held items, block
`elements` models, harvest nodes and, later, projectiles with a model (docs/FORJA_ITENS_V3.md 2.1, 4.2).

Shared module: imports forge.core (the authoring Model and its painter), forge.render, forge.color and
forge.materials, never pixel/, block/, fx/ or mobs/.

Format limits (checked in the NeoForge 21.1 sources, BlockElement / ItemTransform):
    coordinates -16..32; rotation per element on ONE axis, angle in {-45, -22.5, 0, 22.5, 45};
    display translation within +-80 px, scale within +-4; brightness per element with
    "neoforge_data": {"block_light": 15, "sky_light": 15} (BlockElement reads it per element; the faces
    inherit it).

Face orientation (FaceInfo + BlockFaceUV, 1.21.1): face vertex i gets the uv corner of index
(i + rotation/90) % 4 in [(u0, v0), (u0, v1), (u1, v1), (u1, v0)], with the vertices (from = x0 y0 z0,
to = x1 y1 z1):
    down  (x0,y0,z1) (x0,y0,z0) (x1,y0,z0) (x1,y0,z1)      up    (x0,y1,z0) (x0,y1,z1) (x1,y1,z1) (x1,y1,z0)
    north (x1,y1,z0) (x1,y0,z0) (x0,y0,z0) (x0,y1,z0)      south (x0,y1,z1) (x0,y0,z1) (x1,y0,z1) (x1,y1,z1)
    west  (x0,y1,z0) (x0,y0,z0) (x0,y0,z1) (x0,y1,z1)      east  (x1,y1,z1) (x1,y0,z1) (x1,y0,z0) (x1,y1,z0)
The exporter does not hard-code the GeckoLib -> block conversion: for every face it matches the corners
of render.cube_quads (GeckoLib box UV) to the corners above by POSITION and solves the uv rectangle and
the rotation. GECKO_TO_BLOCK (filled by face_table()) is that solution for an unrotated cube, written
down; elements_render.arrow_test() renders a cube with an arrow texture in both conventions and compares.

API:
    surface(material, ramp, axis=(0,1,0), span=None, glow=False, **params)
                        face material for Model.box(paint=...): paints a face with a forge.materials
                        material through materials.from_face_ctx (same material as the 2D icon)
    to_elements(m, geo, offset) -> (elements, errors)
                        flattens the bone hierarchy at the rest pose, one element per cube; errors name
                        the cube and the angle found when a rotation is not allowed
    display_for(hold, override=None) -> dict    the perspectives from a base pose (4.3)
    grip_offset(m, hold, grip) -> offset        translation that puts the grip where the hold expects it
    held_model(m, hold, grip, texture, override=None) -> (model_json, texture_img, glow_img, report)
    check(model_json, tex_size=None) -> (errors, warnings)
    crystal(m, bone, name, base, length, width, ...), stump(...)   prisms for harvest nodes (6.3)
    rock_base(m, bone, name, center, radius, height, ...), nugget(m, bone, name, pos, size, ...)

Authoring rule: model the object aligned to +Y (staff standing, blade up) and tilt only detail pieces;
the tilt of the whole object goes in `display`, never in the elements.

Example (art/forge/pixel/items/guild_sword.py, model3d()):
    m = Model("guild_sword", texture=64, k=2, color="free")
    m.bone("root")
    m.box("root", "blade", (-1.5, 0, -0.25), (1.5, 13, 0.25), paint=surface("metal", FERRO, span=(0, 15)))
    model, tex, glow, rep = held_model(m, "blade", grip=(0, -3.25, 0), texture="oldstories:item/3d/guild_sword")
"""
from __future__ import annotations

import math

import numpy as np

from . import render as R
from .color import RampSet, quantize, to_rgb, _is_rgb_list
from .core import Model, Paint
from .materials import MATERIALS, from_face_ctx

ANGLES = (-45.0, -22.5, 0.0, 22.5, 45.0)
COORD_MIN, COORD_MAX = -16.0, 32.0
TRANSLATION_MAX = 80.0
SCALE_MAX = 4.0
ELEMENT_BUDGET = 120
SCALE_WARN = 2.0

FACE_VERTS = {   # FaceInfo (1.21.1): per face, 4 corners as (x, y, z) picks: 0 = from, 1 = to
    "down": ((0, 0, 1), (0, 0, 0), (1, 0, 0), (1, 0, 1)),
    "up": ((0, 1, 0), (0, 1, 1), (1, 1, 1), (1, 1, 0)),
    "north": ((1, 1, 0), (1, 0, 0), (0, 0, 0), (0, 1, 0)),
    "south": ((0, 1, 1), (0, 0, 1), (1, 0, 1), (1, 1, 1)),
    "west": ((0, 1, 0), (0, 0, 0), (0, 0, 1), (0, 1, 1)),
    "east": ((1, 1, 1), (1, 0, 1), (1, 0, 0), (1, 1, 0)),
}
UV_CORNER = ((0, 1), (0, 3), (2, 3), (2, 1))   # BlockFaceUV: shifted index -> (u slot, v slot) in [u0,v0,u1,v1]
FACE_OF_NORMAL = {(0, -1, 0): "down", (0, 1, 0): "up", (0, 0, -1): "north", (0, 0, 1): "south",
                  (-1, 0, 0): "west", (1, 0, 0): "east"}


def face_corners(frm, to, face):
    """The 4 corners of a block face in FaceInfo order."""
    lo, hi = np.asarray(frm, float), np.asarray(to, float)
    return np.array([[(hi if p else lo)[i] for i, p in enumerate(pick)] for pick in FACE_VERTS[face]], float)


def uv_at(uv, rotation, i):
    """(u, v) the game gives to vertex i of a face (BlockFaceUV.getU/getV)."""
    j = (i + rotation // 90) % 4
    a, b = UV_CORNER[j]
    return uv[a], uv[b]


# ============================================================================ painting

def _dense(m, spec, rs):
    if isinstance(spec, str) and spec in m.derived:
        return m.dense(spec)
    if _is_rgb_list(spec):
        return rs.dense(spec)
    return m.dense(spec)


def surface(material, ramp, axis=(0.0, 1.0, 0.0), span=None, glow=False, relief=0.2, level=0.62,
            hue_shift=(-12, 8), post=None, extra=None, **params):
    """Face material that paints with forge.materials (needs Model(color="free")).
    ramp: house chain, derived ramp of the model (m.ramp) or a list of RGB (darkest first).
    axis/span: see materials.from_face_ctx. glow: True or fn(ctx) -> bool mask (texels to the glow mask).
    post: fn(ctx, field, lab) -> lab, last touches in OKLab (a fuller groove, a scratch).
    extra: fn(ctx) -> dict for field.extra (end_grain reads r/R/ang from it).
    The material's alpha (glass_block) goes to the Paint (binary in element models: >= 0.5 is opaque).
    Extra params go to the material (band=, period=, knots=, core=, wear=, tint=...)."""
    rs = RampSet()
    mat = MATERIALS[material]

    def fn(c):
        f = from_face_ctx(c, axis, span, relief, level, hue_shift, extra=extra(c) if extra else None)
        prm = dict(params)
        if isinstance(prm.get("under"), (list, tuple, str)):       # painted: the wood under the paint
            prm["under"] = _dense(c["model"], prm["under"], rs)
        s = mat(f, _dense(c["model"], ramp, rs), **prm)
        lab = s.color if post is None else post(c, f, s.color)
        g = glow(c) if callable(glow) else bool(glow)
        if s.glow is not None:
            g = np.asarray(g, bool) | s.glow
        return Paint(rgb=np.clip(to_rgb(lab), 0, 255), glow=g, alpha=s.alpha)
    fn._face = True
    fn.material = material
    return fn


# ============================================================================ geometry -> elements

def _single_axis(A, tol=1e-4):
    """Rotation matrix -> (axis, degrees) if it turns around one axis only, else None. (None, 0) = none."""
    if np.allclose(A, np.eye(3), atol=tol):
        return None, 0.0
    for ax, i in (("x", 0), ("y", 1), ("z", 2)):
        e = np.zeros(3); e[i] = 1
        if np.allclose(A[:, i], e, atol=tol) and np.allclose(A[i, :], e, atol=tol):
            if ax == "x":
                ang = math.degrees(math.atan2(A[2, 1], A[1, 1]))
            elif ax == "y":
                ang = math.degrees(math.atan2(A[0, 2], A[0, 0]))
            else:
                ang = math.degrees(math.atan2(A[1, 0], A[0, 0]))
            return ax, ang
    return "multi", float("nan")


def _euler_text(A):
    """Readable XYZ angles of a rotation matrix (for the error message)."""
    sy = -A[2, 0]
    y = math.degrees(math.asin(max(-1, min(1, sy))))
    x = math.degrees(math.atan2(A[2, 1], A[2, 2]))
    z = math.degrees(math.atan2(A[1, 0], A[0, 0]))
    return f"x={x:.1f} y={y:.1f} z={z:.1f}"


def _solve_uv(block_pts, gk_pts, gk_uv, tw, th):
    """Matches the GeckoLib corners to the block corners by position and finds (uv[4] in 0..16, rotation)."""
    uv_of = []
    for p in block_pts:
        d = np.linalg.norm(gk_pts - p, axis=1)
        j = int(np.argmin(d))
        if d[j] > 1e-3:
            return None
        uv_of.append(gk_uv[j])
    for rot in (0, 90, 180, 270):
        slots = [None] * 4
        ok = True
        for i, (u, v) in enumerate(uv_of):
            a, b = UV_CORNER[(i + rot // 90) % 4]
            for s, val in ((a, u), (b, v)):
                if slots[s] is None:
                    slots[s] = val
                elif abs(slots[s] - val) > 1e-6:
                    ok = False
        if ok:
            uv = [slots[0] * 16 / tw, slots[1] * 16 / th, slots[2] * 16 / tw, slots[3] * 16 / th]
            return [round(x, 4) for x in uv], rot
    return None


def _r(x):
    x = round(float(x), 4)
    return int(x) if x == int(x) else x


def to_elements(m: Model, geo: R.Geo, offset=(8.0, 8.0, 8.0), texture="#0"):
    """Flattens the Model at the rest pose into block elements. Coordinates: model px (authoring units,
    the k density stays in the texture), translated by `offset`. Returns (elements, errors).
    Cubes tagged "glow" get neoforge_data block/sky light 15; "light:<n>" gives a partial light n (0..15)."""
    k = m.k
    mats = R.bone_matrices(geo, {})
    by_bone = {}
    for c in m.cubes:
        by_bone.setdefault(c.bone, []).append(c)
    errors, elements = [], []
    off = np.asarray(offset, float)
    for bname in geo.order:
        mine = by_bone.get(bname, [])
        for cube, gc in zip(mine, geo.bones[bname]["cubes"]):
            cm = mats[bname] @ R.tr(*gc["pivot"]) @ R.rot_zyx(gc["rot"]) @ R.tr(*(-gc["pivot"]))
            A, t = cm[:3, :3], cm[:3, 3]
            ax, ang = _single_axis(A)
            inf = gc["inflate"]
            lo = gc["origin"] - inf
            hi = gc["origin"] + gc["size"] + inf
            el = {"name": cube.name}
            if ax is None:
                frm, to = lo + t, hi + t
                local_shift = t
                rot = None
            elif ax == "multi" or min(abs(ang - a) for a in ANGLES) > 0.01:
                errors.append(f"{cube.name}: rotação no mundo não é de um eixo só nem num dos ângulos "
                              f"{ANGLES} (encontrado {ax} {ang:.2f}°; {_euler_text(A)}). Modele alinhado e "
                              f"incline só detalhes, num eixo, em 22,5 ou 45")
                continue
            else:
                # world = A p + t = A (p - o) + o  with (I - A) o = t
                o = np.linalg.lstsq(np.eye(3) - A, t, rcond=None)[0]
                frm, to = lo, hi
                local_shift = np.zeros(3)
                ang = min(ANGLES, key=lambda a: abs(a - ang))
                rot = {"origin": [_r(x) for x in o / k + off], "axis": ax, "angle": ang}
            el["from"] = [_r(x) for x in frm / k + off]
            el["to"] = [_r(x) for x in to / k + off]
            if rot:
                el["rotation"] = rot
            faces = {}
            for gface, verts, uvs in R.cube_quads(gc, geo.tw, geo.th):
                us, vs = uvs[:, 0], uvs[:, 1]
                if us.max() - us.min() < 1e-9 or vs.max() - vs.min() < 1e-9:
                    continue
                n = np.cross(verts[1] - verts[0], verts[3] - verts[0])
                n = tuple(int(round(x)) for x in n / (np.linalg.norm(n) or 1))
                face = FACE_OF_NORMAL.get(n)
                if face is None:
                    continue
                # GeckoLib quads wind outward or inward depending on the face; the name is what matters:
                # compare with the cube centre to know which side this face is on
                ctr = (lo + hi) / 2
                fc = verts.mean(0)
                axis_i = [i for i in range(3) if n[i]][0]
                side = 1 if fc[axis_i] > ctr[axis_i] else -1
                nn = [0, 0, 0]; nn[axis_i] = side
                face = FACE_OF_NORMAL[tuple(nn)]
                bp = face_corners(lo, hi, face)
                sol = _solve_uv(bp, verts, uvs, geo.tw, geo.th)
                if sol is None:
                    errors.append(f"{cube.name}/{face}: UV sem correspondência (face degenerada?)")
                    continue
                uv, rr = sol
                fj = {"uv": uv, "texture": texture}
                if rr:
                    fj["rotation"] = rr
                faces[face] = fj
                if hi[axis_i] - lo[axis_i] < 1e-9:
                    # chapa sem espessura: o jogo descarta a face vista de costas (cutout), então o avesso precisa da
                    # sua própria face, com o mesmo texel no mesmo ponto (espelhado, como papel recortado)
                    nn[axis_i] = -side
                    back = FACE_OF_NORMAL[tuple(nn)]
                    sol = _solve_uv(face_corners(lo, hi, back), verts, uvs, geo.tw, geo.th)
                    if sol is not None:
                        faces[back] = {"uv": sol[0], "texture": texture, **({"rotation": sol[1]} if sol[1] else {})}
            if not faces:
                errors.append(f"{cube.name}: nenhuma face com UV")
                continue
            el["faces"] = faces
            if "glow" in cube.tags:
                el["neoforge_data"] = {"block_light": 15, "sky_light": 15}
            else:
                soft = [t for t in cube.tags if str(t).startswith("light:")]
                if soft:                       # luz parcial: o elemento não some no escuro e ainda tem sombra
                    n = max(0, min(15, int(str(soft[0]).split(":")[1])))
                    el["neoforge_data"] = {"block_light": n, "sky_light": n}
            if "noshade" in cube.tags:
                el["shade"] = False
            elements.append(el)
    return elements, errors


def face_table():
    """GeckoLib box-UV face -> block face uv/rotation for a unit test cube (documentation and the arrow
    test). Returns {face: (uv corners named by GeckoLib rect corner, rotation)}."""
    m = Model("_t", texture=32, k=1)
    m.bone("b")
    m.box("b", "c", (0, 0, 0), (2, 3, 4), paint=lambda t: "i")
    geo = R.Geo(m.geo_json())
    els, err = to_elements(m, geo, offset=(0, 0, 0))
    assert not err, err
    return {f: (d["uv"], d.get("rotation", 0)) for f, d in els[0]["faces"].items()}


# ============================================================================ display (4.3)

# vanilla item/handheld (sprite in the XY plane, handle down-left, tip up-right) and item/generated
HANDHELD = {
    "thirdperson_righthand": dict(rotation=[0, -90, 55], translation=[0, 4.0, 0.5], scale=0.85),
    "firstperson_righthand": dict(rotation=[0, -90, 25], translation=[1.13, 3.2, 1.13], scale=0.68),
}
GENERATED = {
    "ground": dict(rotation=[0, 0, 0], translation=[0, 2, 0], scale=0.5),
    "head": dict(rotation=[0, 180, 0], translation=[0, 13, 7], scale=1.0),
    "fixed": dict(rotation=[0, 180, 0], translation=[0, 0, 0], scale=1.0),
}
# Where the grip goes in the 0..16 item space, per hold. The hand of a vanilla handheld sprite sits on
# texel ~(3.5, 12.5) of 16, i.e. model (3.5, 3.5, 8): 6.4 px down the diagonal from the centre. The 3D
# model is aligned to +Y, so the grip goes 6.4 px below the centre.
GRIP_AT = {"blade": (8.0, 1.6, 8.0), "staff": (8.0, 1.6, 8.0), "held": (8.0, 6.0, 8.0)}
VANILLA_GRIP = (3.5, 3.5, 8.0)
# Display per hold, for a model aligned to +Y. Blade = handheld composed with Rz(-45) (+Y -> the sprite
# diagonal): Rz(55) Rz(-45) = Rz(10), same translation and scale, so the blade sits exactly where a
# vanilla sword sits. Staff and held: no translation here; display_for computes it so that the GRIP lands
# where the vanilla handheld grip lands, whatever the rotation (the hand never slides along the shaft).
# Staff third person z=-60: the shaft 12 deg from vertical, leaning forward (checked with
# elements_render.hand_matrix); first person [0, -30, 30]: the head up, leaning to the screen centre and
# away (searched with first_person_matrix). All of this is approximate: tune in game with display_override.
HOLDS = {
    "blade": {
        "thirdperson_righthand": dict(rotation=[0, -90, 10], translation=[0, 4.0, 0.5], scale=0.85),
        "firstperson_righthand": dict(rotation=[0, -90, -20], translation=[1.13, 3.2, 1.13], scale=0.68),
        **GENERATED,
    },
    "staff": {
        "thirdperson_righthand": dict(rotation=[0, -90, -60], scale=0.8),
        "firstperson_righthand": dict(rotation=[0, -30, 30], scale=0.6),     # top leans to the centre
        **GENERATED,
    },
    "held": {
        "thirdperson_righthand": dict(rotation=[0, -90, -45], scale=0.55),
        "firstperson_righthand": dict(rotation=[0, -90, -20], scale=0.68),
        **GENERATED,
    },}

# Shield (vanilla models/item/shield.json and shield_blocking.json, both hands written out: the game's left hand is NOT
# the mirror here). Author the shield in ITEM space, centred on (0, 0): front (+Z) at z ~2, back at z ~0, the hand at
# (0, 0, -2), top at +Y. grip=(0, 0, 0). "shield_raised" is the same model in the blocking pose.
GRIP_AT["shield"] = GRIP_AT["shield_raised"] = (0.0, 0.0, 0.0)
_SHIELD_REST = {"ground": dict(rotation=[0, 0, 0], translation=[3.2, 6.0, 2.6], scale=0.4),
                "fixed": dict(rotation=[0, 180, 0], translation=[-4.5, 4.5, -5], scale=0.55)}
HOLDS["shield"] = {
    "thirdperson_righthand": dict(rotation=[0, 90, 0], translation=[10, 6, -4], scale=1.0),
    "thirdperson_lefthand": dict(rotation=[0, 90, 0], translation=[10, 6, 12], scale=1.0),
    "firstperson_righthand": dict(rotation=[0, 180, 5], translation=[-10, 2, -10], scale=1.25),
    "firstperson_lefthand": dict(rotation=[0, 180, 5], translation=[10, 0, -10], scale=1.25),
    **_SHIELD_REST}
HOLDS["shield_raised"] = {
    "thirdperson_righthand": dict(rotation=[45, 155, 0], translation=[-3.49, 11, -2], scale=1.0),
    "thirdperson_lefthand": dict(rotation=[45, 155, 0], translation=[11.51, 7, 2.5], scale=1.0),
    "firstperson_righthand": dict(rotation=[0, 180, -5], translation=[-15, 5, -11], scale=1.25),
    "firstperson_lefthand": dict(rotation=[0, 180, -5], translation=[5, 5, -11], scale=1.25),
    **_SHIELD_REST}

# Display override of an axe (one edge, authored on +X): the base "blade" pose turned 180 deg around the shaft, so
# the edge looks DOWN at rest. The axe animations (melee/golpes/axe.py, giro_d) turn it back for the swing: every
# item of the axe family must use this.
EDGE_DOWN = {"thirdperson_righthand": dict(rotation=[0, 90, -10]),
             "firstperson_righthand": dict(rotation=[0, 90, 20])}


def _rot_xyz(r):
    return (R.rx(math.radians(r[0])) @ R.ry(math.radians(r[1])) @ R.rz(math.radians(r[2])))[:3, :3]


def _grip_translation(persp, hold, rotation, scale):
    """translation that puts GRIP_AT[hold] where the vanilla handheld grip goes in this perspective
    (ItemTransform: T(t) Rxyz S, after T(-8, -8, -8))."""
    v = HANDHELD[persp]
    c = np.array([8.0, 8.0, 8.0])
    target = np.array(v["translation"]) + _rot_xyz(v["rotation"]) @ (v["scale"] * (np.array(VANILLA_GRIP) - c))
    s = scale if isinstance(scale, (int, float)) else scale[0]
    return list(target - _rot_xyz(rotation) @ (s * (np.array(GRIP_AT[hold]) - c)))


def _tf(d):
    s = d.get("scale", 1.0)
    s = [s, s, s] if isinstance(s, (int, float)) else list(s)
    return {"rotation": [_r(x) for x in d.get("rotation", [0, 0, 0])],
            "translation": [_r(x) for x in d.get("translation", [0, 0, 0])], "scale": [_r(x) for x in s]}


def display_for(hold, override=None):
    """The six perspectives of the 3D model. Left hands mirror the right ones as vanilla does (rotation
    y and z negated; the game negates them again for the left hand and mirrors the translation x).
    override: {perspective: {rotation/translation/scale}} merged over the base (the fine tuning lives in
    the item file, never in the installed JSON)."""
    if hold not in HOLDS:
        raise SystemExit(f"hold={hold!r}: use um de {', '.join(HOLDS)}")
    base = {k: dict(v) for k, v in HOLDS[hold].items()}
    for p, v in (override or {}).items():
        base.setdefault(p, {}).update(v)
    for p in ("thirdperson_righthand", "firstperson_righthand"):
        if "translation" not in base[p]:
            base[p]["translation"] = _grip_translation(p, hold, base[p]["rotation"], base[p].get("scale", 1.0))
    out = {p: _tf(v) for p, v in base.items()}
    for side in ("thirdperson", "firstperson"):
        r = out[f"{side}_righthand"]
        left = f"{side}_lefthand"
        if left in HOLDS[hold]:                       # the hold brings its own left hand (shield)
            continue
        if left not in (override or {}):
            out[left] = {"rotation": [r["rotation"][0], -r["rotation"][1], -r["rotation"][2]],
                         "translation": list(r["translation"]), "scale": list(r["scale"])}
        else:
            out[left] = _tf({**out[f"{side}_righthand"], **override[left]})
    order = ["thirdperson_righthand", "thirdperson_lefthand", "firstperson_righthand", "firstperson_lefthand",
             "ground", "head", "fixed"]
    return {p: out[p] for p in order if p in out}


def grip_offset(m: Model, hold, grip):
    """offset for to_elements so that the model point `grip` (authoring px) lands on GRIP_AT[hold]."""
    return tuple(GRIP_AT[hold][i] - grip[i] for i in range(3))


# ============================================================================ build + QA

def held_model(m: Model, hold, grip, texture, override=None, max_colors=None):
    """Exports a held 3D item. texture: the resource id of the 3D texture, which must live under
    textures/item/ (item atlas), e.g. 'oldstories:item/3d/gnarled_staff'.
    Returns (model_json, texture RGBA image, glow image, report dict with errors/warnings/notes)."""
    if m.color != "free":
        raise SystemExit(f"{m.id}: item 3D usa Model(color='free')")
    geo_d = m.geo_json()
    geo = R.Geo(geo_d)
    img, glow, _ = m.paint_texture(geo)
    if max_colors:
        img, glow = quantize(img, glow, max_colors)
    elements, errors = to_elements(m, geo, grip_offset(m, hold, grip))
    model = {"textures": {"0": texture, "particle": texture}, "elements": elements,
             "display": display_for(hold, override)}
    e2, warnings = check(model, (geo.tw, geo.th))
    errors += e2
    return model, img, glow, dict(errors=errors, warnings=warnings, notes=list(m.notes), tex=(geo.tw, geo.th))


def check(model_json, tex_size=None, atlas="item"):
    """Errors (format limits the game enforces or silently breaks) and warnings (budget, taste).
    atlas: "item" (held 3D: textures under textures/item/) or "block" (block models and harvest nodes:
    textures under textures/block/, the block atlas)."""
    errors, warnings = [], []
    els = model_json.get("elements", [])
    tex = model_json.get("textures", {})
    for key, val in tex.items():
        if key != "particle" and ":" in val and not val.split(":", 1)[1].startswith(f"{atlas}/"):
            errors.append(f"textura {key}={val} fora de textures/{atlas}/ (não entra no atlas "
                          f"{'de itens' if atlas == 'item' else 'de blocos'})")
    for el in els:
        nm = el.get("name", "?")
        for p in el["from"] + el["to"]:
            if not COORD_MIN <= p <= COORD_MAX:
                errors.append(f"{nm}: coordenada {p} fora de {COORD_MIN:g}..{COORD_MAX:g}")
                break
        rot = el.get("rotation")
        if rot and (rot["axis"] not in "xyz" or rot["angle"] not in ANGLES):
            errors.append(f"{nm}: rotação inválida {rot}")
        for f in ("north", "south", "east", "west", "up", "down"):
            fd = el.get("faces", {}).get(f)
            if fd is None:
                continue
            if "uv" not in fd:
                errors.append(f"{nm}/{f}: face sem UV")
            elif any(not 0 <= x <= 16 for x in fd["uv"]):
                errors.append(f"{nm}/{f}: UV fora de 0..16 {fd['uv']}")
    if len(els) > ELEMENT_BUDGET:
        warnings.append(f"{len(els)} elementos (orçamento {ELEMENT_BUDGET}: cada um são até 6 quads por quadro)")
    for p, d in model_json.get("display", {}).items():
        if any(abs(x) > TRANSLATION_MAX for x in d.get("translation", [])):   # px in JSON (game: x/16, ±5)
            errors.append(f"display.{p}: translation {d['translation']} fora de ±{TRANSLATION_MAX:g}")
        if any(abs(x) > SCALE_MAX for x in d.get("scale", [])):
            errors.append(f"display.{p}: scale {d['scale']} fora de ±{SCALE_MAX:g}")
        elif any(abs(x) > SCALE_WARN for x in d.get("scale", [])):
            warnings.append(f"display.{p}: scale {d['scale']} > {SCALE_WARN:g} (texel grande demais perto do ícone)")
    return errors, warnings


def mean_colour(img, mask=None):
    """Mean sRGB of the opaque texels (QA: the 3D and the icon are the same object)."""
    a = np.asarray(img.convert("RGBA"), float)
    op = a[..., 3] > 127
    if mask is not None:
        op &= mask
    return a[op][:, :3].mean(0) if op.any() else np.zeros(3)


# ============================================================================ geometry tools (6.3)

def crystal(m: Model, bone, name, base, length, width, paint=None, tilt=None, tip=0.3, steps=3, tags=("glow",),
            yaw45=False):
    """Prism with a pointed tip along +Y from `base` (x, y, z of the bottom centre): a body box and
    `steps` narrowing boxes for the tip (tip = fraction of the length). tilt=(axis, angle) turns every box
    around the base point (one axis, an allowed angle). yaw45: turn the prism 45 deg around Y (a diamond
    seen from the front). Sizes are rounded to the model's 1/k grid. Returns the list of cubes."""
    g = 1.0 / m.k
    q = lambda x: max(g, round(x / g) * g)
    bx, by, bz = base
    body = q(length * (1 - tip))
    cubes = []
    rot, piv = (0, 0, 0), None
    if tilt:
        ax, ang = tilt
        rot = {"x": (ang, 0, 0), "y": (0, ang, 0), "z": (0, 0, ang)}[ax]
        piv = base
    if yaw45:
        if tilt:
            raise SystemExit(f"crystal {name}: tilt e yaw45 juntos dariam rotação em dois eixos")
        rot, piv = (0, 45, 0), base
    h = q(width) / 2
    cubes.append(m.box(bone, f"{name}_body", (bx - h, by, bz - h), (bx + h, by + body, bz + h), paint,
                       pivot=piv, rot=rot, tags=tags))
    y = by + body
    rest = length - body
    for i in range(steps):
        w = q(width * (1 - (i + 1) / (steps + 1)))
        hh = q(rest / steps)
        h2 = w / 2
        cubes.append(m.box(bone, f"{name}_tip{i}", (bx - h2, y, bz - h2), (bx + h2, y + hh, bz + h2), paint,
                           pivot=piv, rot=rot, tags=tags))
        y += hh
    return cubes


def stump(m: Model, bone, name, base, length, width, paint=None, tilt=None, cut=0.35, tags=(), yaw45=False):
    """A broken crystal: the same prism body, cut at `cut` of its length, no tip (paint the top matte)."""
    return crystal(m, bone, name, base, max(length * cut, 1.0 / m.k), width, paint, tilt, tip=0.0, steps=0, tags=tags,
                   yaw45=yaw45)


def _h(*v, seed=0):
    """Deterministic 0..1 from integers (layout of rocks and nuggets: same seed, same arrangement)."""
    x = 2166136261
    for i in (*v, seed):
        x = ((x ^ (int(i) & 0xFFFFFFFF)) * 16777619) & 0xFFFFFFFF
    x ^= x >> 13
    x = (x * 1274126177) & 0xFFFFFFFF
    return (x ^ (x >> 16)) / 0xFFFFFFFF


def rock_base(m: Model, bone, name, center, radius, height, paint=None, count=5, seed=0, tags=()):
    """Irregular low rock: `count` axis-aligned blocks around `center` (x, y, z of the bottom centre), the
    middle one the tallest, the others lower and pushed outwards, so the outline is not a square. Sizes on
    the model's 1/k grid. Returns the list of cubes."""
    g = 1.0 / m.k
    q = lambda x: round(x / g) * g
    cx, cy, cz = center
    cubes = []
    for i in range(count):
        if i == 0:
            ox = oz = 0.0
            w, d, h = radius * 1.1, radius * 1.0, height
        else:
            ang = 2 * math.pi * (i - 1 + 0.6 * _h(i, 1, seed=seed)) / (count - 1)
            r = radius * (0.45 + 0.35 * _h(i, 2, seed=seed))
            ox, oz = r * math.cos(ang), r * math.sin(ang)
            w = radius * (0.55 + 0.35 * _h(i, 3, seed=seed))
            d = radius * (0.5 + 0.35 * _h(i, 4, seed=seed))
            h = height * (0.35 + 0.45 * _h(i, 5, seed=seed))
        w, d, h = max(g * 2, q(w)), max(g * 2, q(d)), max(g, q(h))
        x0, z0 = q(cx + ox - w / 2), q(cz + oz - d / 2)
        cubes.append(m.box(bone, f"{name}{i}", (x0, cy, z0), (x0 + w, cy + h, z0 + d), paint, tags=tags))
    return cubes


def nugget(m: Model, bone, name, pos, size, paint=None, tags=("glow",)):
    """Metal nugget sitting on a surface: a lump `size` px wide with a smaller cap on top (reads round
    from a distance). pos = bottom centre. Returns the cubes."""
    g = 1.0 / m.k
    q = lambda x: max(g, round(x / g) * g)
    x, y, z = pos
    s = q(size)
    h = q(size * 0.6)
    c1 = m.box(bone, f"{name}_lump", (x - s / 2, y, z - s / 2), (x + s / 2, y + h, z + s / 2), paint, tags=tags)
    s2 = q(size * 0.55)
    c2 = m.box(bone, f"{name}_cap", (x - s2 / 2, y + h, z - s2 / 2), (x + s2 / 2, y + h + q(size * 0.3), z + s2 / 2),
               paint, tags=tags)
    return [c1, c2]


# ============================================================================ halo in the hand (step 5, user test)

HALO_RENDER_TYPE = "oldstories:glow"     # RegisterNamedRenderTypesEvent in OldStoriesClient: RenderType.eyes (additive)


def halo_model(halos, offset, texture):
    """Glow cards around a point of a held 3D item: the "real light" of the sky_bell's HaloLayer, drawn by
    the item model itself, so it shows in 1st/3rd person and on the ground with no Java per item (the
    GUI and the frame use the 2D icon, so no halo there: the inventory stays calm).
    halos: [dict(center=(x, y, z) authoring px, radius=px)]; each one is two crossed vertical cards
    (XY and ZY planes, like the sky_bell's halo cards) with a soft radial texture. Several halos at the
    same point with different radii add up (additive) into a brighter core. offset: grip_offset().
    The cards go in a separate child of a neoforge:composite with render_type oldstories:glow (additive,
    no depth write): the staff in front still hides the glow behind it.
    -> (model json, errors)."""
    els, errors = [], []
    for i, h in enumerate(halos):
        cx, cy, cz = (h["center"][k] + offset[k] for k in range(3))
        r = float(h["radius"])
        for plane in ("xy", "zy"):
            if plane == "xy":
                frm, to, faces = [cx - r, cy - r, cz], [cx + r, cy + r, cz], ("north", "south")
            else:
                frm, to, faces = [cx, cy - r, cz - r], [cx, cy + r, cz + r], ("east", "west")
            for p in frm + to:
                if not COORD_MIN <= p <= COORD_MAX:
                    errors.append(f"halo {i}: coordenada {p:.2f} fora de {COORD_MIN:g}..{COORD_MAX:g} "
                                  f"(diminua o raio ou aproxime o centro)")
                    break
            els.append({"name": f"halo_{i}_{plane}", "from": [_r(x) for x in frm], "to": [_r(x) for x in to],
                        "shade": False,
                        "faces": {f: {"uv": [0, 0, 16, 16], "texture": "#0"} for f in faces}})
    return {"textures": {"0": texture, "particle": texture}, "elements": els}, errors


def halo_texture(color, frames=1, period_frames=None, pulse=0.18, flare=0.35, size=32):
    """Soft radial glow (colour in the RGB, intensity in RGB and alpha: the additive type ignores alpha,
    see the HaloLayer lesson), one frame per animation step. Brightness over the cycle: a slow breath
    (`pulse`, relative) and, once per cycle, a stronger swell (`flare`, relative): "it glows, sometimes a
    little more". -> list of RGBA images."""
    from PIL import Image
    yy, xx = np.mgrid[0:size, 0:size].astype(float)
    c = (size - 1) / 2.0
    d = np.hypot(xx - c, yy - c) / (size / 2.0)
    fall = np.clip(1.0 - d, 0, 1) ** 2.2                        # soft, no hard rim
    col = np.array(color, float) / 255.0
    out = []
    for i in range(frames):
        t = i / max(frames, 1)
        b = halo_brightness(t, pulse, flare)
        a = np.clip(fall * b, 0, 1)
        rgba = np.zeros((size, size, 4))
        rgba[..., :3] = np.clip(a[..., None] * col * 255.0, 0, 255)
        rgba[..., 3] = a * 255.0
        out.append(Image.fromarray(np.rint(rgba).astype(np.uint8), "RGBA"))
    return out


def halo_brightness(t, pulse=0.18, flare=0.35, breaths=3):
    """1 +- pulse over `breaths` slow breaths per cycle, plus one smooth swell of +flare around t = 0.7.
    Periodic in t (the swell is ~0 at the ends), so the animated texture closes its loop."""
    swell = math.exp(-((t - 0.7) / 0.09) ** 2)
    return 0.72 * (1.0 + pulse * math.sin(2 * math.pi * breaths * t)) + flare * 0.72 * swell
