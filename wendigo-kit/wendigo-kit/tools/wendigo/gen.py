#!/usr/bin/env python3
"""
Wendigo asset generator — single source of truth for geometry, texture and keyframe animations.

Outputs:
  * src/main/java/com/lontrus/fantasy/client/model/WendigoMesh.java        (geometry + UVs, emitted at K x scale)
  * src/main/java/com/lontrus/fantasy/client/model/WendigoAnimations.java  (vanilla AnimationDefinitions)
  * src/main/resources/assets/lontrusfantasy/textures/entity/wendigo/wendigo.png       (+ _glow.png for the eyes)
  * previews (stills + animated GIFs) with --preview DIR

Geometry is authored in Minecraft pixels (+Y down, faces -Z, ground at y=24) with half-pixel precision and emitted
K=2 times larger, so the texture has 2 texels per pixel; WendigoRenderer scales the model by 1/K.

Run:  python tools/wendigo/gen.py [--preview DIR] [--only stills|anims]
"""
import argparse
import math
import sys
from pathlib import Path

import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "modelgen"))
from detail import (Anim, Model, blend, cell_rand, emit_animations_java, fbm3, gmap, mx, noise3,  # noqa: E402
                    paint_model, rgba, smoothstep, solve_ik, srot, sx)
from modelgen import emit_java, pack_uvs  # noqa: E402
import zrender  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
K = 2
TEX_SIZES = [(256, 256), (512, 256), (512, 512), (1024, 512), (1024, 1024)]

# ==============================================================================================
# Geometry
# ==============================================================================================
M = Model()
part = M.part


def card(lo=0.45, hi=1.0):
    return ("card", lo, hi, False)


def card_up(lo=0.45, hi=1.0):
    return ("card", lo, hi, True)


# ---- spine chain -------------------------------------------------------------------------------
part("body", None, (0, -1.0, 1.5))  # hips; y is re-solved below so the hooves touch the ground
part("pelvis", "body", (0, 0, 0), (0.15, 0, 0), [
    ("pelvis", (-4.5, -2.5, -2.75), (9, 5, 5.5), "fur", 0),
    ("loin_front", (-3.5, 2.0, -2.85), (7, 5, 0), card(0.35, 1.0), 0),
    ("loin_back", (-4, 1.5, 2.85), (8, 6.5, 0), card(0.4, 1.0), 0),
])
part("abdomen", "pelvis", (0, -2.5, 0.25), (0.3, 0, 0), [
    ("waist", (-3.25, -7.5, -2.25), (6.5, 8, 4.5), "belly", 0),
    ("spine_low", (-0.75, -7.5, 1.75), (1.5, 7.5, 1), ("spine", "y"), 0),
])
part("chest", "abdomen", (0, -7.5, 0), (0.45, 0, 0), [
    ("mane", (-5.5, -12, 0), (11, 4, 5), "mane", 0.25),
    ("hump", (-4.5, -11, 2), (9, 9, 2.5), "fur", 0),
    ("spine_up", (-0.75, -10.5, 4), (1.5, 10, 1), ("spine", "y"), 0),
    ("back_card", (-4.5, -4, 5.1), (9, 7, 0), card(0.35, 1.0), 0),
    ("side_card_r", (-5.85, -9.5, -1), (0, 6, 6), card(0.4, 1.0), 0),
    ("side_card_l", (5.85, -9.5, -1), (0, 6, 6), card(0.4, 1.0), 0),
    ("hackles", (0, -16, -1), (0, 4, 6.5), card_up(0.3, 1.0), 0),
])
part("ribcage", "chest", (0, -5, 0), (0, 0, 0), [
    ("ribcage", (-5, -5.5, -3.5), (10, 11, 7), "ribcage", 0),
    ("sternum", (-0.75, -5, -4), (1.5, 8, 0.5), "sternum", 0),
])

RIB_Y = [-4 + 1.5 * i for i in range(6)]
RIB_LEN = [4.5, 4.5, 4.5, 4.5, 3.5, 2.5]
RIB_SLOPE = [0.30 + 0.06 * i for i in range(6)]


def ribs(s, side):
    for i in range(6):
        boxes = [("rib", (mx(s, -RIB_LEN[i], RIB_LEN[i]), 0, -0.5), (RIB_LEN[i], 0.5, 0.5), "rib", 0)]
        if i < 4:
            boxes.append(("rib_side", (mx(s, -4.75, 0.5), 0, 0), (0.5, 0.5, 5), "rib", 0))
        part(f"{side}_rib{i}", "ribcage", (sx(s, -0.75), RIB_Y[i], -3.5), srot(s, (0, 0, -RIB_SLOPE[i])), boxes)


M.sided(ribs)

# ---- neck & skull ------------------------------------------------------------------------------
part("neck", "chest", (0, -10.5, -2.5), (-1.15, 0, 0), [
    ("neck", (-2, -2, -10), (4, 4, 10.5), "neck", 0),
    ("ridge", (-0.75, -2.5, -9.5), (1.5, 0.5, 9.5), ("spine", "z"), 0),
    ("dewlap", (0, 2, -9), (0, 4, 8), card(0.3, 1.0), 0),
    ("neck_hackles", (0, -5.5, -9.5), (0, 3.5, 9.5), card_up(0.3, 1.0), 0),
])

head_boxes = [
    ("cranium", (-3, -4.5, -3), (6, 5.5, 5.5), "skull", 0),
    ("occiput", (-2.5, -4, 2.5), (5, 4, 1.5), "skull", 0),
    ("brow_r", (-3.5, -4, -3.5), (2, 1.5, 2), "skull", 0),
    ("brow_l", (1.5, -4, -3.5), (2, 1.5, 2), "skull", 0),
    ("cheek_r", (-3.5, -1, -4), (1.5, 2, 3), "skull", 0),
    ("cheek_l", (2, -1, -4), (1.5, 2, 3), "skull", 0),
    ("snout", (-2, -3, -9), (4, 3.5, 6), "skull", 0),
    ("nasal", (-1.5, -2.5, -12), (3, 3, 3), "skull", 0),
    ("bridge", (-1, -3.5, -11), (2, 0.5, 8), "skull", 0),
    ("incisor_r", (-0.75, 0.5, -12), (0.5, 1, 0.5), ("tooth", "down"), 0),
    ("incisor_l", (0.25, 0.5, -12), (0.5, 1, 0.5), ("tooth", "down"), 0),
]
UPPER_FANGS = [(-11.5, 1.5, -1.5), (-10, 2.5, -1.5), (-8.5, 1.0, -2), (-7, 1.5, -2), (-5.5, 1.0, -2), (-4.5, 1.0, -2)]
for s, side in ((-1, "r"), (1, "l")):
    for i, (z, hgt, x) in enumerate(UPPER_FANGS):
        head_boxes.append((f"fang_{side}{i}", (mx(s, x, 0.5), 0.5, z), (0.5, hgt, 0.5), ("tooth", "down"), 0))
part("head", "neck", (0, 0, -10), (0.3, 0, 0), head_boxes)

jaw_boxes = [
    ("mandible", (-1.75, 0, -9), (3.5, 1.5, 9), "jaw", 0),
    ("hinge", (-2.25, -1, -0.5), (4.5, 2, 2), "skull", 0),
    ("tongue", (-1, -0.5, -7.5), (2, 0.5, 6.5), "tongue", 0),
]
LOWER_FANGS = [(-8.75, 1.5), (-7.5, 1.0), (-6, 2.0), (-4.5, 1.0), (-3, 1.0)]
for s, side in ((-1, "r"), (1, "l")):
    for i, (z, hgt) in enumerate(LOWER_FANGS):
        jaw_boxes.append((f"lfang_{side}{i}", (mx(s, -1.75, 0.5), -hgt, z), (0.5, hgt, 0.5), ("tooth", "up"), 0))
part("jaw", "head", (0, 0.5, -2.5), (0.12, 0, 0), jaw_boxes)


def ears(s, side):
    part(f"{side}_ear", "head", (sx(s, -2.75), -3.5, 1), srot(s, (0.2, 0.5, -0.7)), [
        ("ear", (mx(s, -4.5, 4.5), -1, -0.25), (4.5, 2, 0.5), "ear", 0),
    ])


M.sided(ears)


def tine(name, parent, pivot, rot, length, t0, t1=1.0):
    part(name, parent, pivot, rot, [
        ("tine", (-0.5, -length, -0.5), (1, length, 1), ("antler", t0, t1 - 0.12), 0),
        ("tip", (-0.25, -length - 1.5, -0.25), (0.5, 1.5, 0.5), ("antler", t1 - 0.12, t1), 0),
    ])


def antlers(s, side):
    a = f"{side}_antler"
    part(a, "head", (sx(s, -2), -4.5, 0), srot(s, (-0.45, 0, -0.55)), [
        ("burr", (-1, -1, -1), (2, 1.5, 2), ("antler", 0.0, 0.05), 0),
        ("beam", (-0.75, -7, -0.75), (1.5, 7, 1.5), ("antler", 0.05, 0.35), 0),
    ])
    tine(f"{side}_antler_brow", a, (0, -2, 0), srot(s, (1.25, 0, 0.25)), 4.5, 0.3)
    part(f"{side}_antler2", a, (0, -7, 0), srot(s, (-0.3, 0, 0.3)), [
        ("beam", (-0.5, -6.5, -0.5), (1, 6.5, 1), ("antler", 0.35, 0.6), 0),
    ])
    tine(f"{side}_antler_t2", f"{side}_antler2", (0, -2.5, 0), srot(s, (1.0, 0, 0.15)), 4.5, 0.5)
    tine(f"{side}_antler_t3", f"{side}_antler2", (0, -5.5, 0), srot(s, (0.5, 0, -0.6)), 4, 0.6)
    part(f"{side}_antler3", f"{side}_antler2", (0, -6.5, 0), srot(s, (-0.25, 0, 0.35)), [
        ("beam", (-0.5, -5, -0.5), (1, 5, 1), ("antler", 0.6, 0.85), 0),
    ])
    tine(f"{side}_antler_t4", f"{side}_antler3", (0, -5, 0), srot(s, (0.35, 0, 0.45)), 3, 0.85)
    tine(f"{side}_antler_t5", f"{side}_antler3", (0, -5, 0), srot(s, (-0.5, 0, -0.25)), 2.5, 0.85)


M.sided(antlers)

# Charms hanging from the antlers (asymmetric on purpose)
part("right_charm", "right_antler2", (0, -1.5, 0.5), (0, 0, 0), [
    ("string", (-0.25, 0, 0), (0.5, 4, 0), "string", 0),
    ("bead", (-0.5, 4, -0.5), (1, 1, 1), "bead", 0),
    ("feather", (-1, 5, 0), (2, 5.5, 0), ("feather", 0), 0),
])
part("right_charm2", "right_antler", (0, -5, 0.75), (0, 0, 0), [
    ("string", (-0.25, 0, 0), (0.5, 2.5, 0), "string", 0),
    ("feather", (-1, 2.5, 0), (2, 4.5, 0), ("feather", 1), 0),
])
part("left_charm", "left_antler2", (0, -2, 0.5), (0, 0, 0), [
    ("string", (-0.25, 0, 0), (0.5, 3, 0), "string", 0),
    ("bone", (-0.5, 3, -0.5), (1, 2.5, 1), "bead_bone", 0),
    ("feather", (-1, 5.5, 0), (2, 4.5, 0), ("feather", 2), 0),
])
M.counter_hang("right_charm", (0, 0.5, 0))
M.counter_hang("right_charm2", (0, -0.4, 0.05))
M.counter_hang("left_charm", (0, -0.7, 0))

# ---- arms ----------------------------------------------------------------------------------------
FINGER_Z = [-1.5, -0.5, 0.5, 1.5]
FINGER_LEN = [(3.5, 3.0), (4.0, 3.5), (3.5, 3.0), (3.0, 2.5)]


def claw_part(name, parent, pivot, rot):
    part(name, parent, pivot, rot, [
        ("claw", (-0.5, 0, -0.5), (1, 1.5, 1), ("claw", 0.0, 0.5), 0),
        ("claw_tip", (-0.25, 1.5, -0.25), (0.5, 1.5, 0.5), ("claw", 0.5, 1.0), 0),
    ])


def arms(s, side):
    arm = f"{side}_arm"
    part(arm, "chest", (sx(s, -5.25), -9.5, 0.5), srot(s, (-1.05, 0, 0.12)), [
        ("shoulder", (mx(s, -2.5, 5), -2.5, -2.5), (5, 5, 5), "mane", 0),
        ("upper", (mx(s, -1.5, 3), 0, -1.5), (3, 13, 3), "arm", 0),
        ("card_back", (mx(s, -1.25, 2.5), 0.5, 1.6), (2.5, 7, 0), card(0.4, 1.0), 0),
        ("card_out", (mx(s, -1.6, 0), 0, -1.25), (0, 6, 2.5), card(0.4, 1.0), 0),
    ])
    fore = f"{side}_forearm"
    part(fore, arm, (0, 13, 0), (-0.35, 0, 0), [
        ("elbow", (mx(s, -1, 2), -1, 0.75), (2, 2, 1.5), "bone", 0),
        ("forearm", (mx(s, -1.25, 2.5), 0, -1.25), (2.5, 13, 2.5), "forearm", 0),
        ("wrist", (mx(s, -1.5, 3), 11.5, -1.5), (3, 1.5, 3), "forearm", 0),
    ])
    hand = f"{side}_hand"
    part(hand, fore, (0, 13, 0), (0.15, 0, 0), [
        ("palm", (mx(s, -1, 2), 0, -2), (2, 3, 4), "hand", 0),
    ])
    for j, z in enumerate(FINGER_Z):
        l1, l2 = FINGER_LEN[j]
        a, b, c = f"{side}_f{j}a", f"{side}_f{j}b", f"{side}_f{j}c"
        part(a, hand, (0, 3, z), srot(s, (0.1 * z, 0, -0.2)), [
            ("phalanx", (-0.5, 0, -0.5), (1, l1, 1), ("finger", 0.0, 0.5), 0)])
        part(b, a, (0, l1, 0), srot(s, (0, 0, -0.3)), [
            ("phalanx", (-0.5, 0, -0.5), (1, l2, 1), ("finger", 0.5, 1.0), 0)])
        claw_part(c, b, (0, l2, 0), srot(s, (0, 0, -0.25)))
    part(f"{side}_thumb", hand, (sx(s, 0.5), 1.5, -2), srot(s, (-0.7, 0, -0.4)), [
        ("phalanx", (-0.5, 0, -0.5), (1, 2.5, 1), ("finger", 0.3, 1.0), 0)])
    claw_part(f"{side}_thumb_claw", f"{side}_thumb", (0, 2.5, 0), srot(s, (0, 0, -0.3)))


M.sided(arms)


# ---- legs (digitigrade) --------------------------------------------------------------------------
def legs(s, side):
    thigh, shin, hock, foot = (f"{side}_{n}" for n in ("thigh", "shin", "hock", "foot"))
    part(thigh, "body", (sx(s, -3.25), 0, 0.5), srot(s, (-0.55, 0, 0.06)), [
        ("thigh", (mx(s, -2, 4), -1, -2.25), (4, 11, 4.5), "thigh", 0),
        ("card_back", (mx(s, -1.75, 3.5), 1, 2.35), (3.5, 9, 0), card(0.4, 1.0), 0),
        ("card_out", (mx(s, -2.1, 0), 0, -2), (0, 9, 4), card(0.35, 1.0), 0),
    ])
    part(shin, thigh, (0, 10, 0), (1.3, 0, 0), [
        ("knee", (mx(s, -1.25, 2.5), -1, -2.25), (2.5, 2, 1.5), "bone", 0),
        ("shin", (mx(s, -1.5, 3), -0.5, -1.5), (3, 10.5, 3), "shin", 0),
        ("card_back", (mx(s, -1.25, 2.5), 0, 1.6), (2.5, 5, 0), card(0.3, 1.0), 0),
    ])
    part(hock, shin, (0, 10, 0), (-1.05, 0, 0), [
        ("heel", (mx(s, -1, 2), -1.5, 0), (2, 2, 1.5), "bone", 0),
        ("meta", (mx(s, -1, 2), -0.5, -1), (2, 8.5, 2), "hock", 0),
        ("dewclaw", (mx(s, -0.5, 1), 5, 0.75), (1, 1.5, 1), ("claw", 0.3, 1.0), 0),
    ])
    part(foot, hock, (0, 8, 0), (0.3, 0, 0), [
        ("heel_pad", (-1, -0.5, -0.5), (2, 1.5, 1.5), "toe", 0),
        ("toe_out", (mx(s, -1.25, 1), 0, -3.5), (1, 1.5, 4.5), "toe", 0),
        ("toe_in", (mx(s, 0.25, 1), 0, -3.5), (1, 1.5, 4.5), "toe", 0),
        ("claw_out", (mx(s, -1.25, 1), 0.5, -5), (1, 1, 1.5), ("claw", 0.3, 1.0), 0),
        ("claw_in", (mx(s, 0.25, 1), 0.5, -5), (1, 1, 1.5), ("claw", 0.3, 1.0), 0),
    ])


M.sided(legs)

# Plant the hooves on the ground (y = 24)
_low = M.lowest_y(["right_foot", "left_foot"])
_b = M.parts["body"]
_b["pivot"] = (_b["pivot"][0], _b["pivot"][1] + (24.0 - _low), _b["pivot"][2])

# ==============================================================================================
# Palette
# ==============================================================================================
FUR_STOPS = [(0.0, (18, 13, 11)), (0.25, (36, 27, 22)), (0.5, (60, 46, 36)), (0.75, (88, 70, 54)), (1.0, (128, 106, 84))]
MANE_STOPS = [(0.0, (14, 11, 10)), (0.3, (30, 24, 21)), (0.6, (52, 42, 36)), (0.85, (84, 72, 62)), (1.0, (120, 110, 100))]
SKIN_STOPS = [(0.0, (46, 36, 34)), (0.3, (78, 64, 58)), (0.6, (110, 94, 84)), (0.85, (140, 124, 110)), (1.0, (168, 152, 136))]
BONE_STOPS = [(0.0, (88, 74, 56)), (0.3, (150, 134, 106)), (0.6, (200, 188, 160)), (0.85, (224, 214, 190)), (1.0, (240, 234, 218))]
ANTLER_STOPS = [(0.0, (52, 42, 32)), (0.35, (104, 86, 64)), (0.65, (156, 136, 108)), (0.85, (204, 190, 162)), (1.0, (234, 226, 206))]
FROST = (210, 222, 234)
FLESH = (128, 40, 38)
FLESH_DARK = (70, 18, 20)
BLOOD = (112, 12, 14)
BLOOD_DRY = (64, 10, 12)
BLOOD_WET = (168, 22, 22)
VEIN = (70, 52, 72)
PAINT = (150, 26, 24)
SOCKET = (6, 4, 6)
GUM = (82, 24, 28)
TONGUE = (104, 36, 44)
TOOTH_STOPS = [(0.0, (92, 56, 40)), (0.25, (170, 148, 104)), (0.6, (218, 204, 164)), (1.0, (242, 236, 214))]
CLAW_STOPS = [(0.0, (10, 8, 8)), (0.5, (30, 26, 26)), (0.8, (60, 54, 52)), (1.0, (110, 104, 100))]
HOOF_STOPS = [(0.0, (16, 13, 12)), (0.5, (38, 32, 30)), (1.0, (72, 64, 58))]
STRING = (74, 54, 36)
EYE_CORE = (236, 248, 255)
EYE_HALO = (120, 200, 255)


# ==============================================================================================
# Texture painting (3D fields in part-local pixel coordinates)
# ==============================================================================================
def seed_of(name):
    return sum(ord(ch) * (i + 1) for i, ch in enumerate(name)) % 9973


def texel(c, seed):
    k = c["k"]
    return cell_rand(c["X"], c["Y"], c["Z"], (1 / k, 1 / k, 1 / k), seed)


def edge_ao(c, strength=0.18, width=1.5):
    h, w = c["h"], c["w"]
    if h < 3 or w < 3:
        return np.ones((h, w))
    jj, ii = np.mgrid[0:h, 0:w]
    dist = np.minimum.reduce([ii, w - 1 - ii, jj, h - 1 - jj]).astype(float)
    return 1.0 - strength * (1.0 - np.clip(dist / width, 0, 1))


def face_shade(c):
    """Fake bounce/occlusion per face direction on top of in-game lighting."""
    return {"top": 1.06, "bottom": 0.72}.get(c["face"], 1.0)


def fur_rgb(c, seed, stops=FUR_STOPS, axis="y", tone=0.0, frost=0.35):
    X, Y, Z = c["X"], c["Y"], c["Z"]
    f = (2.4, 0.3, 2.4) if axis == "y" else (2.4, 2.4, 0.3)
    fc = (0.7, 0.22, 0.7) if axis == "y" else (0.7, 0.7, 0.22)
    n = fbm3(X, Y, Z, f, 3, seed)
    clump = noise3(X, Y, Z, fc, seed + 5)
    gaps = noise3(X, Y, Z, (f[0] * 0.55, f[1] * 0.7, f[2] * 0.55), seed + 13)
    v = 0.12 + 0.55 * n + 0.3 * clump + 0.16 * (texel(c, seed + 9) - 0.5) + tone
    v -= 0.45 * smoothstep(0.6, 0.78, gaps)
    rgb = gmap(v, stops)
    if frost > 0:
        up = c["face"] == "top"
        fr = cell_rand(X, Y, Z, (1 / c["k"],) * 3, seed + 31)
        amt = np.where(fr < (0.08 if up else 0.012) * frost / 0.35, 0.4, 0.0)
        amt *= smoothstep(0.35, 0.6, noise3(X, Y, Z, (0.5, 0.5, 0.5), seed + 33))
        rgb = blend(rgb, FROST, amt)
    return rgb * face_shade(c)


def skin_rgb(c, seed, stops=SKIN_STOPS, tone=0.0, sinew_axis="y", veins=0.6):
    X, Y, Z = c["X"], c["Y"], c["Z"]
    m = fbm3(X, Y, Z, (0.45, 0.45, 0.45), 3, seed)
    fs = (1.8, 0.14, 1.8) if sinew_axis == "y" else (1.8, 1.8, 0.14)
    sinew = noise3(X, Y, Z, fs, seed + 3)
    v = 0.18 + 0.55 * m + 0.28 * (sinew - 0.5) + 0.1 * (texel(c, seed + 1) - 0.5) + tone
    rgb = gmap(v, stops)
    if veins:
        vn = noise3(X, Y, Z, (0.7, 0.28, 0.7), seed + 21)
        line = np.abs(vn - 0.5) < 0.035
        rgb = blend(rgb, VEIN, line * veins)
    # scabs / raw spots
    raw = smoothstep(0.78, 0.86, noise3(X, Y, Z, (0.9, 0.9, 0.9), seed + 40))
    rgb = blend(rgb, FLESH, raw * 0.8)
    return rgb * face_shade(c)


def bone_rgb(c, seed, dirt=0.4, stops=BONE_STOPS, tone=0.0):
    X, Y, Z = c["X"], c["Y"], c["Z"]
    m = fbm3(X, Y, Z, (0.8, 0.8, 0.8), 3, seed)
    v = 0.5 + 0.45 * (m - 0.5) * 2 * 0.6 + 0.1 * (texel(c, seed + 2) - 0.5) + tone
    rgb = gmap(v, stops)
    cr = noise3(X, Y, Z, (0.9, 0.9, 0.9), seed + 7)
    brk = noise3(X, Y, Z, (0.6, 0.6, 0.6), seed + 8) > 0.45
    rgb = blend(rgb, (70, 58, 44), (np.abs(cr - 0.5) < 0.022) & brk)
    d = fbm3(X, Y, Z, (0.35, 0.35, 0.35), 2, seed + 11)
    rgb = blend(rgb, (96, 78, 56), smoothstep(0.5, 0.75, d) * dirt)
    return rgb * edge_ao(c)[..., None] * face_shade(c)


def drips(c, y_src, max_len, seed, freq=1.6, density=0.55):
    """Blood running down local +Y from y_src. Returns amount in [0, 1] (1 = fresh)."""
    X, Y, Z = c["X"], c["Y"], c["Z"]
    col = noise3(X, Y * 0.0, Z, (freq, 0.0, freq), seed)
    col2 = cell_rand(X, Y * 0.0, Z, (0.5, 1e9, 0.5), seed + 1)
    length = max_len * np.clip((col - (1 - density)) / density, 0, 1) * (0.5 + 0.5 * col2)
    dy = Y - y_src
    run = (dy >= 0) & (dy < length)
    tip = (dy >= length - 0.5) & (dy < length + 0.35) & (length > 0.6)
    return np.clip(run * 0.85 + tip * 1.0, 0, 1)


def apply_blood(rgb, amount, c, seed, wet=0.35):
    if np.ndim(amount) == 0 and amount == 0:
        return rgb
    n = noise3(c["X"], c["Y"], c["Z"], (1.2, 1.2, 1.2), seed + 77)
    col = gmap(n, [(0.0, BLOOD_DRY), (0.6, BLOOD), (1.0, BLOOD_WET)])
    col = blend(col, BLOOD_WET, wet * (texel(c, seed + 78) > 0.85))
    return blend(rgb, col, np.clip(amount, 0, 1))


def ragged(c, field, threshold, seed, roughness=0.18):
    """Hard-edged mask: field + noise > threshold (jagged fur/skin borders)."""
    n = noise3(c["X"], c["Y"], c["Z"], (1.3, 1.3, 1.3), seed) - 0.5
    j = (texel(c, seed + 1) - 0.5) * 0.5
    return (field + (n + j * 0.4) * roughness * 4) > threshold


def paint_card(c, lo, hi, up, seed):
    """Alpha-cut fur strands hanging along local +Y (or rising along -Y)."""
    X, Y, Z = c["X"], c["Y"], c["Z"]
    oy, h = c["origin"][1], c["size"][1]
    across = X if c["size"][0] > 0 else Z
    clump = noise3(across, across * 0, across * 0, (0.9, 0, 0), seed)
    strand = cell_rand(across, across * 0, across * 0, (1 / c["k"], 1e9, 1e9), seed + 3)
    frac = lo + (hi - lo) * np.clip(0.65 * clump + 0.45 * strand, 0, 1)
    t = ((oy + h) - Y) / h if up else (Y - oy) / h
    alpha = (t < frac) | (t < 0.12)
    rgb = fur_rgb(c, seed, MANE_STOPS, axis="y", tone=0.05, frost=0.0)
    rgb *= (1.0 - 0.35 * np.clip(t / np.maximum(frac, 1e-3), 0, 1))[..., None]
    return rgba(rgb, alpha)


def feather(c, variant):
    X, Y = c["X"], c["Y"]
    ox, oy = c["origin"][0], c["origin"][1]
    w, h = c["size"][0], c["size"][1]
    u = (X - (ox + w / 2)) / (w / 2)
    t = (Y - oy) / h
    hw = 0.95 * np.sin(np.pi * np.clip(0.1 + 0.9 * t, 0, 1) ** 0.75) * smoothstep(0.08, 0.25, t)
    tip_round = np.where(t > 0.85, np.sqrt(np.clip(1 - ((t - 0.85) / 0.15) ** 2, 0, 1)), 1.0)
    hw = hw * tip_round
    split = (cell_rand(X * 0, Y, X * 0, (1e9, 0.5, 1e9), 11 + variant) < 0.25) & (np.abs(u) > 0.45)
    shaft = np.abs(u) < 0.2
    alpha = ((np.abs(u) < hw) & ~split) | (shaft & (t < 0.97))
    base = [(226, 220, 208), (200, 190, 176), (236, 232, 224)][variant % 3]
    rgb = np.broadcast_to(np.array(base, float), u.shape + (3,)).copy()
    bars = np.sin(t * (20 + variant * 4)) > 0.55
    rgb = blend(rgb, (46, 40, 38), bars * 0.85)
    rgb = blend(rgb, (30, 26, 24), smoothstep(0.78, 0.86, t))
    if variant == 0:
        rgb = blend(rgb, PAINT, smoothstep(0.9, 0.95, t))
    rgb = blend(rgb, (60, 50, 40), shaft * 0.7)
    rgb *= (0.85 + 0.15 * (1 - np.abs(u)))[..., None]
    return rgba(rgb, alpha)


def skull_paint(c, rgb):
    """Eye sockets (+ glowing pupils), nasal cavity, red war paint, gums and blood, in head-local coords."""
    X, Y, Z = c["X"], c["Y"], c["Z"]
    glow = np.zeros(X.shape + (4,))
    box = c["box"]
    for s in (-1, 1):
        cx = 2.15 * s
        d = ((X - cx) / 1.05) ** 2 + ((Y + 2.0) / 1.15) ** 2 + ((Z + 3.1) / 1.4) ** 2
        rgb = blend(rgb, (52, 40, 30), (d < 1.7) * 0.7)
        rgb = blend(rgb, SOCKET, d < 1.0)
        # war-paint tears running down from the socket
        tear = (np.abs(X - cx * 0.95) < 0.3) & (Y > -1.0) & (Y < 0.6) & (Z < -2.4) & (Z > -4.2)
        rgb = blend(rgb, PAINT, tear * 0.9)
        if c["face"] == "front" and box == "cranium":
            pd = np.sqrt((X - cx) ** 2 + (Y + 1.85) ** 2)
            core = pd < 0.24
            halo = (pd < 0.5) & ~core
            rgb = np.where(core[..., None], np.array(EYE_CORE, float), rgb)
            rgb = np.where(halo[..., None], blend(rgb, EYE_HALO, 0.35), rgb)
            glow[core] = EYE_CORE + (255,)
            glow[halo] = tuple(int(v * 0.4) for v in EYE_HALO) + (255,)
    # forehead stripe up to the crown, and snout bands
    stripe = (np.abs(X) < 0.45) & (Z < 0.5) & (Y < -1.6) & ((c["face"] in ("front", "top")) | (box == "bridge"))
    bands = ((np.abs(Z + 10.0) < 0.3) | (np.abs(Z + 8.4) < 0.3)) & (Y < -1.2)
    rings = (c["face"] in ("west", "east")) & (box == "cranium")
    ring = rings & (np.abs(np.sqrt((Y + 2.0) ** 2 + (Z - 0.7) ** 2) - 1.3) < 0.28)
    dot = rings & (np.sqrt((Y + 2.0) ** 2 + (Z - 0.7) ** 2) < 0.35)
    weather = noise3(X, Y, Z, (1.5, 1.5, 1.5), 404) > 0.18
    rgb = blend(rgb, PAINT, (stripe | bands | ring | dot) & weather)
    # nasal cavity
    if box == "nasal" and c["face"] == "front":
        hole = (np.abs(X) < 0.75 + 0.25 * (Y + 2.0)) & (Y > -2.1) & (Y < -0.4)
        rgb = blend(rgb, SOCKET, hole)
    # gums under the snout, and blood smeared up the lips
    if c["face"] == "bottom" and box in ("snout", "nasal", "cheek_r", "cheek_l"):
        rgb = blend(rgb, GUM, 0.85)
        rgb = apply_blood(rgb, 0.6 * (noise3(X, Y, Z, (1, 1, 1), 5) > 0.4), c, 50)
    lip = smoothstep(-0.2, 0.5, Y + (noise3(X, Y, Z, (1.4, 0.15, 1.4), 61) - 0.5) * 1.4) * (Z < -4.5)
    if box in ("snout", "nasal", "cheek_r", "cheek_l") and c["face"] != "bottom":
        rgb = apply_blood(rgb, lip * 0.9, c, 62)
    return rgb, glow


def paint(c):
    mat, X, Y, Z = c["mat"], c["X"], c["Y"], c["Z"]
    sd = seed_of(c["part"] + c["box"])
    kind = mat[0] if isinstance(mat, tuple) else mat

    if kind == "card":
        return paint_card(c, mat[1], mat[2], mat[3], sd)
    if kind == "feather":
        return feather(c, mat[1])
    if kind == "fur":
        return rgba(fur_rgb(c, sd))
    if kind == "mane":
        return rgba(fur_rgb(c, sd, MANE_STOPS, tone=-0.02, frost=0.6))
    if kind == "thigh":
        rgb = fur_rgb(c, sd, tone=0.03)
        skin = skin_rgb(c, sd + 1, tone=-0.1)
        bare = ragged(c, (Y - 4) / 6 - (Z < -1.5) * 0.4, 0.75, sd)
        return rgba(np.where(bare[..., None], skin, rgb))
    if kind == "shin":
        skin = skin_rgb(c, sd, tone=-0.05)
        furry = ragged(c, (Z + 0.5) / 2 + (2 - Y) / 6, 0.55, sd)
        return rgba(np.where(furry[..., None], fur_rgb(c, sd + 1), skin))
    if kind == "hock":
        skin = skin_rgb(c, sd, tone=-0.12)
        tuft = ragged(c, (Z - 0.2) / 1.0 - Y / 9, 0.45, sd)
        return rgba(np.where(tuft[..., None], fur_rgb(c, sd + 1, tone=-0.05), skin))
    if kind == "toe":
        v = 0.45 + 0.4 * (noise3(X, Y, Z, (2.5, 0.6, 0.8), sd) - 0.5) + 0.1 * (texel(c, sd) - 0.5)
        rgb = gmap(v, HOOF_STOPS) * edge_ao(c, 0.25)[..., None] * face_shade(c)
        rgb = apply_blood(rgb, 0.5 * (Y > 0.9) * (noise3(X, Y, Z, (1, 1, 1), sd) > 0.55), c, sd)
        return rgba(rgb)
    if kind == "claw":
        t0, t1 = mat[1], mat[2]
        oy, h = c["origin"][1], c["size"][1]
        t = t0 + (t1 - t0) * np.clip((Y - oy) / max(h, 1e-6), 0, 1)
        v = 0.35 + 0.3 * (noise3(X, Y, Z, (3, 0.5, 3), sd) - 0.5) + 0.15 * (texel(c, sd) - 0.5)
        v += 0.35 * (c["face"] in ("front", "top"))
        rgb = gmap(v, CLAW_STOPS)
        rgb = apply_blood(rgb, smoothstep(0.45, 0.85, t) * 0.75, c, sd, wet=0.6)
        return rgba(rgb * face_shade(c))
    if kind == "bone":
        rgb = bone_rgb(c, sd, dirt=0.55, tone=-0.08)
        return rgba(blend(rgb, gmap(fbm3(X, Y, Z, (0.6,) * 3, 2, sd), SKIN_STOPS), 0.35))
    if kind == "spine":
        axis = Y if mat[1] == "y" else Z
        rgb = bone_rgb(c, sd, dirt=0.6, tone=-0.05)
        gap = np.abs(((axis + 0.25) % 1.5) - 0.75) > 0.55
        rgb = blend(rgb, (40, 30, 26), gap * 0.8)
        return rgba(blend(rgb, gmap(fbm3(X, Y, Z, (0.6,) * 3, 2, sd), SKIN_STOPS), 0.3))
    if kind == "rib":
        v = 0.6 + 0.3 * (fbm3(X, Y, Z, (0.8,) * 3, 2, sd) - 0.5) + 0.1 * (texel(c, sd) - 0.5)
        rgb = gmap(v + {"top": 0.15, "bottom": -0.35}.get(c["face"], 0.0), SKIN_STOPS)
        return rgba(blend(rgb, (198, 182, 156), 0.35))
    if kind == "sternum":
        rgb = gmap(0.65 + 0.3 * (fbm3(X, Y, Z, (0.8,) * 3, 2, sd) - 0.5), SKIN_STOPS)
        rgb = apply_blood(rgb, drips(c, -5.5, 6, sd, density=0.7) * 0.9, c, sd)
        return rgba(blend(rgb, (198, 182, 156), 0.3))
    if kind == "ribcage":
        return rgba(paint_ribcage(c, sd))
    if kind == "belly":
        return rgba(paint_belly(c, sd))
    if kind == "neck":
        skin = skin_rgb(c, sd, tone=-0.06, sinew_axis="z")
        furry = ragged(c, -Y / 2.0 + 0.2, 0.0, sd)
        rgb = np.where(furry[..., None], fur_rgb(c, sd + 1, MANE_STOPS, axis="z"), skin)
        throat = (Y > 0.5) & (Z < -2)
        rgb = apply_blood(rgb, throat * (noise3(X, Y, Z, (0.5, 1.5, 0.25), sd + 5) > 0.42) * 0.9, c, sd)
        return rgba(rgb)
    if kind in ("skull", "jaw"):
        rgb = bone_rgb(c, sd)
        if kind == "skull":
            rgb, glow = skull_paint(c, rgb)
            return rgba(rgb), glow
        # jaw: mouth interior on top, blood running down the sides
        if c["face"] == "top":
            rgb = blend(rgb, GUM, 0.9)
            rgb = apply_blood(rgb, 0.7, c, sd, wet=0.6)
        else:
            rgb = apply_blood(rgb, np.maximum(drips(c, 0.0, 2.5, sd, density=0.8), smoothstep(0.5, 0.0, Y) * 0.8), c, sd)
        return rgba(rgb)
    if kind == "tongue":
        v = 0.5 + 0.5 * (noise3(X, Y, Z, (1.5, 1.5, 0.6), sd) - 0.5)
        rgb = gmap(v, [(0, (52, 16, 22)), (0.6, TONGUE), (1, (150, 70, 78))])
        rgb = blend(rgb, (190, 120, 120), (texel(c, sd) > 0.9) * 0.6)
        return rgba(rgb)
    if kind == "tooth":
        oy, h = c["origin"][1], c["size"][1]
        t = (Y - oy) / h if mat[1] == "down" else ((oy + h) - Y) / h
        rgb = gmap(np.clip(t * 1.1 + 0.08 * (texel(c, sd) - 0.5), 0, 1), TOOTH_STOPS)
        rgb = apply_blood(rgb, smoothstep(0.35, 0.0, t) * 0.7, c, sd)
        return rgba(rgb * face_shade(c))
    if kind == "ear":
        outer = c["face"] in ("back", "top", "west" if c["part"].startswith("right") else "east")
        rgb = fur_rgb(c, sd, tone=0.05, frost=0.2) if outer else skin_rgb(c, sd, tone=0.1, veins=1.0)
        if not outer:
            rgb = blend(rgb, (150, 96, 92), 0.35)
        tip = np.abs(X) > 3.2 + 1.0 * noise3(X, Y, Z, (2, 2, 2), sd)
        torn = tip & (cell_rand(X, Y, Z, (0.5, 0.5, 1e9), sd) < 0.5)
        return rgba(rgb, ~torn)
    if kind == "antler":
        t0, t1 = mat[1], mat[2]
        oy, h = c["origin"][1], c["size"][1]
        t = t0 + (t1 - t0) * np.clip(((oy + h) - Y) / max(h, 1e-6), 0, 1)
        groove = noise3(X, Y, Z, (2.6, 0.25, 2.6), sd)
        knob = noise3(X, Y, Z, (2.5, 2.5, 2.5), sd + 1)
        v = 0.15 + 0.75 * t + 0.25 * (groove - 0.5) + 0.12 * (texel(c, sd) - 0.5)
        v -= 0.25 * (t < 0.08) * (knob > 0.5)
        rgb = gmap(v, ANTLER_STOPS) * edge_ao(c, 0.12)[..., None] * face_shade(c)
        band = (t > 0.14) & (t < 0.2) & (noise3(X, Y, Z, (1.5, 1.5, 1.5), 3) > 0.3)
        rgb = blend(rgb, PAINT, band)
        wrap = (t > 0.24) & (t < 0.28)
        return rgba(blend(rgb, STRING, wrap * 0.9))
    if kind == "string":
        stripe = ((np.floor(Y * c["k"]) % 2) == 0)
        return rgba(blend(np.broadcast_to(np.array(STRING, float), X.shape + (3,)).copy(), (40, 28, 20), stripe * 0.6))
    if kind == "bead":
        rgb = bone_rgb(c, sd, dirt=0.2)
        return rgba(blend(rgb, PAINT, (np.abs(Y - 4.5) < 0.25)))
    if kind == "bead_bone":
        rgb = bone_rgb(c, sd, dirt=0.3, tone=0.05)
        return rgba(blend(rgb, PAINT, ((np.abs(Y - 3.4) < 0.2) | (np.abs(Y - 5.1) < 0.2))))
    if kind == "arm":
        skin = skin_rgb(c, sd)
        furry = ragged(c, (3.5 - Y) / 3 + (Z - 0.5) / 4, 0.0, sd)
        return rgba(np.where(furry[..., None], fur_rgb(c, sd + 1, MANE_STOPS), skin))
    if kind == "forearm":
        rgb = skin_rgb(c, sd, tone=-0.08)
        tuft = ragged(c, (Z - 0.6) / 1.2 + (4 - Y) / 8, 0.4, sd)
        rgb = np.where(tuft[..., None], fur_rgb(c, sd + 1, MANE_STOPS), rgb)
        streak = noise3(X, Y, Z, (1.6, 0.12, 1.6), sd + 7)
        gore = smoothstep(9.0, 13.5, Y + (streak - 0.5) * 9) * smoothstep(0.3, 0.55, streak)
        rgb = apply_blood(rgb, np.clip(gore * 0.8 + drips(c, 8.5, 3, sd, density=0.35) * 0.5, 0, 0.85), c, sd, wet=0.1)
        return rgba(rgb)
    if kind == "hand":
        rgb = skin_rgb(c, sd, tone=-0.15)
        return rgba(apply_blood(rgb, 0.3 + 0.45 * (noise3(X, Y, Z, (1, 1, 1), sd) > 0.5), c, sd, wet=0.1))
    if kind == "finger":
        t0, t1 = mat[1], mat[2]
        oy, h = c["origin"][1], c["size"][1]
        tt = np.clip((Y - oy) / h, 0, 1)
        rgb = skin_rgb(c, sd, tone=-0.15, veins=0)
        crease = (np.abs(tt - 0.5) < 0.08) | (tt > 0.9)
        rgb = blend(rgb, (30, 22, 22), crease * 0.6)
        t = t0 + (t1 - t0) * tt
        return rgba(apply_blood(rgb, smoothstep(0.2, 0.9, t + (noise3(X, Y, Z, (1, 1, 1), sd) - 0.5) * 0.6) * 0.85, c, sd))
    raise ValueError(f"unknown material {mat}")


def paint_ribcage(c, sd):
    X, Y, Z = c["X"], c["Y"], c["Z"]
    fur = fur_rgb(c, sd + 3, MANE_STOPS)
    skin = gmap(0.45 + 0.35 * (fbm3(X, Y, Z, (0.5,) * 3, 3, sd) - 0.5) * 2 * 0.5, SKIN_STOPS)
    xa = np.minimum(np.abs(X), 4.6)
    rgb = skin.copy()
    for i in range(6):
        yr = RIB_Y[i] + math.tan(RIB_SLOPE[i]) * np.maximum(0, xa - 0.75)
        d = Y - yr
        reach = 0.75 + RIB_LEN[i] if i >= 4 else 9.0
        on = np.abs(X) < reach
        rgb = blend(rgb, (178, 160, 138), ((d >= -0.6) & (d < 0.0) & on) * 0.55)   # light catching the rib top
        groove = (d >= 0.5) & (d < 1.25) & on
        rawn = noise3(X, Y, Z, (1.2, 1.2, 1.2), sd + i) > 0.55
        rgb = blend(rgb, FLESH_DARK, groove * 0.75)
        rgb = blend(rgb, FLESH, (groove & rawn) * 0.8)
    # sternum ridge & costal arch (below the ribs the skin sinks into the belly)
    rgb = blend(rgb, (172, 156, 134), (np.abs(X) < 0.8) * 0.4)
    arch = Y > (RIB_Y[-1] + 1.0 - 0.35 * np.abs(X))
    rgb = blend(rgb, (40, 30, 30), arch * 0.55)
    # blood from the mouth down the chest
    rgb = apply_blood(rgb, drips(c, -5.5, 8, sd, freq=1.2, density=0.5) * (np.abs(X) < 3.5), c, sd)
    # fur takes over toward the back and on top
    furry = ragged(c, (Z - 0.8) / 1.5 + (-Y - 4.5) / 2, 0.0, sd)
    rgb = np.where(furry[..., None], fur, rgb)
    if c["face"] in ("back", "top"):
        rgb = fur
    return rgb * face_shade(c)


def paint_belly(c, sd):
    X, Y, Z = c["X"], c["Y"], c["Z"]
    rgb = skin_rgb(c, sd, tone=-0.12)
    rgb = blend(rgb, (26, 20, 20), (smoothstep(0.6, 0.0, np.abs(X)) * 0.35) * (Z < -1.5))  # sunken midline
    # three claw gashes across the stomach
    for i in range(3):
        g = np.abs((Y + 0.55 * X) - (-5.5 + 1.4 * i)) < 0.28
        g &= (np.abs(X) < 2.6) & (Z < -1.0)
        rgb = blend(rgb, FLESH_DARK, g)
        rgb = apply_blood(rgb, drips(c, -5.5 + 1.4 * i - 0.55 * X, 2.5, sd + i, density=0.6) * (np.abs(X) < 2.4) * (Z < -1.0) * 0.8, c, sd + i)
    rgb = apply_blood(rgb, drips(c, -7.5, 4, sd + 9, density=0.4) * (Z < -1.5), c, sd + 9)
    furry = ragged(c, (Z - 0.6) / 1.5, 0.0, sd)
    rgb = np.where(furry[..., None], fur_rgb(c, sd + 1), rgb)
    return rgb * face_shade(c)


# ==============================================================================================
# Animations — authored in degrees / pixels as ADDITIVE offsets on the mesh pose.
# Rotation signs (mesh space): +xRot tips a part's bottom backward (+Z) / its top forward (-Z);
# for right-side parts +zRot swings the bottom outward (-X). Left-side parts are mirrored automatically.
# Keys: (t, x, y, z[, 'l' for linear]) — linear keys make the twitchy, unnatural snaps.
# ==============================================================================================
FINGERS = [f"f{j}{seg}" for j in range(4) for seg in "ab"]


def periodic(points, length, offset=0.0):
    """Cyclic key list [(phase, x, y, z)] shifted by `offset`, with seam keys at 0 and `length`."""
    pts = sorted(((pt[0] + offset) % length,) + tuple(pt[1:]) for pt in points)
    first, last = pts[0], pts[-1]
    span = first[0] + (length - last[0])
    a = (length - last[0]) / span if span > 0 else 0.0
    seam = tuple(last[i] + (first[i] - last[i]) * a for i in (1, 2, 3))
    keys = [(0.0,) + seam] + [p for p in pts if 1e-6 < p[0] < length - 1e-6] + [(length,) + seam]
    return keys


def both(anim, ch, bone, keys_right, keys_left=None):
    """Adds a channel to right_<bone> and its mirror to left_<bone> (optionally with different keys)."""
    getattr(anim, ch)(f"right_{bone}", *keys_right)
    mirror = Anim(anim.length, anim.loop)
    getattr(mirror, ch)(f"right_{bone}", *(keys_left if keys_left is not None else keys_right))
    for b, chans in mirror.mirrored().bones.items():
        for c, keys in chans.items():
            anim.bones.setdefault(b, {})[c] = keys


# ---- foot planting (IK) ------------------------------------------------------------------------------
TOE_LOCAL = (0, 1.5, -4.5)
HEEL_LOCAL = (0, 1.0, 0.5)


def plant(anim, side, controls, step=0.05):
    """Re-solves <side> leg keys of `anim` so the foot follows `controls`:
    [(t, toe_dz, toe_lift, heel_lift)] in pixels relative to the rest stance (linearly interpolated, sampled every
    `step` s). The authored leg keys (if any) are the IK's preferred pose, so knees keep their style."""
    bones = [f"{side}_{n}" for n in ("thigh", "shin", "hock", "foot")]
    variables = [(bones[0], 0), (bones[0], 2), (bones[1], 0), (bones[2], 0), (bones[3], 0)]
    toe0 = M.world_point(bones[3], TOE_LOCAL)
    heel0 = M.world_point(bones[3], HEEL_LOCAL)
    others = Anim(anim.length, anim.loop)
    others.bones = {b: c for b, c in anim.bones.items() if b not in bones}
    authored = {b: anim.bones.get(b, {}).get("rot") for b in bones}
    ct = np.array([c[0] for c in controls])
    n = int(round(anim.length / step))
    solved = {b: [] for b in bones}
    for i in range(n + 1):
        t = min(anim.length, i * step)
        dz, lift, heel = (np.interp(t, ct, [c[k] for c in controls]) for k in (1, 2, 3))
        pose = {}
        zrender.accumulate(pose, others.as_dict(), t, 1.0, pos_scale=1.0)
        guess = []
        for (b, axis) in variables:
            keys = authored[b]
            guess.append(zrender.sample_channel(keys, t)[axis] if keys else 0.0)
        eff = [(bones[3], TOE_LOCAL, (toe0[0], toe0[1] - lift, toe0[2] + dz), 1.0),
               (bones[3], HEEL_LOCAL, (None, heel0[1] - heel, None), 1.0)]
        x = solve_ik(M.parts, pose, variables, eff, guess, reg=0.002)
        solved[bones[0]].append((t, x[0], 0, x[1]))
        solved[bones[1]].append((t, x[2], 0, 0))
        solved[bones[2]].append((t, x[3], 0, 0))
        solved[bones[3]].append((t, x[4], 0, 0))
    for b in bones:
        anim.bones.pop(b, None)
        anim.rot(b, *solved[b])


# ---- idle: laboured breathing, twitches, drumming claws --------------------------------------------
idle = Anim(6.0, loop=True)
idle.scale("ribcage", (0, 0, 0, 0), (0.9, 0.05, 0.02, 0.07), (1.9, 0, 0, 0), (2.6, 0.03, 0.01, 0.04),
           (3.4, 0, 0, 0), (3.7, 0.04, 0.01, 0.05, "l"), (3.85, 0.01, 0, 0.01, "l"), (4.0, 0.05, 0.02, 0.07, "l"),
           (5.0, 0, 0, 0), (6.0, 0, 0, 0))
idle.scale("abdomen", (0, 0, 0, 0), (0.9, -0.03, 0, -0.08), (1.9, 0, 0, 0), (2.6, -0.02, 0, -0.05), (3.4, 0, 0, 0),
           (4.0, -0.03, 0, -0.08), (5.0, 0, 0, 0), (6.0, 0, 0, 0))
idle.rot("chest", (0, 0, 0, 0), (0.9, -2.5, 0, 0), (1.9, 0, 0, 0), (2.6, -1.5, 0, 0), (3.4, 0, 0, 0),
         (4.0, -3, 0, 0), (5.0, 0, 0, 0), (6.0, 0, 0, 0))
idle.pos("body", (0, 0, 0, 0), (0.9, 0, -0.3, 0), (1.9, 0, 0, 0), (2.6, 0, -0.2, 0), (3.4, 0, 0, 0),
         (4.0, 0, -0.35, 0), (5.0, 0, 0, 0), (6.0, 0, 0, 0))
idle.rot("neck", (0, 0, 0, 0), (1.4, 3, -6, 0), (3.0, -2, 2, 0), (4.6, 2, 6, 0), (6.0, 0, 0, 0))
idle.rot("head", (0, 0, 0, 0), (1.5, 0, 0, 0), (1.56, -4, 8, 24, "l"), (2.3, -4, 8, 21), (2.9, 0, 0, 0),
         (4.1, 0, 0, 0), (4.15, 7, -20, -6, "l"), (4.24, 6, 12, -4, "l"), (4.33, 4, -7, -3, "l"), (4.9, 0, 0, 0),
         (6.0, 0, 0, 0))
idle.rot("jaw", (0, 0, 0, 0), (1.5, 0, 0, 0), (1.58, 7, 0, 0, "l"), (2.3, 6, 0, 0), (2.9, 0, 0, 0), (4.1, 0, 0, 0),
         (4.15, 16, 0, 0, "l"), (4.22, -2, 0, 0, "l"), (4.3, 12, 0, 0, "l"), (4.38, -1, 0, 0, "l"), (5.0, 0, 0, 0),
         (5.4, 3, 0, 0), (5.5, 0, 0, 0), (5.6, 3, 0, 0), (6.0, 0, 0, 0))
both(idle, "rot", "arm", [(0, 0, 0, 0), (2.0, 3, 0, -2), (4.0, -2, 0, 2), (6.0, 0, 0, 0)],
     [(0, 0, 0, 0), (1.0, -2, 0, 1), (3.5, 3, 0, -2), (6.0, 0, 0, 0)])
both(idle, "rot", "forearm", [(0, 0, 0, 0), (2.5, -4, 0, 0), (5.0, 2, 0, 0), (6.0, 0, 0, 0)])
both(idle, "rot", "ear", [(0, 0, 0, 0), (0.8, 0, 0, 0), (0.85, -25, 0, 10, "l"), (1.05, 0, 0, 0), (6.0, 0, 0, 0)],
     [(0, 0, 0, 0), (5.1, 0, 0, 0), (5.15, -25, 0, 10, "l"), (5.35, 0, 0, 0), (6.0, 0, 0, 0)])
# right hand drums its claws one by one; left hand slowly clenches and releases
for j in range(4):
    t = 3.0 + 0.12 * j
    idle.rot(f"right_f{j}a", (0, 0, 0, 0), (t, 0, 0, 0), (t + 0.08, 0, 0, -32, "l"), (t + 0.28, 0, 0, 0), (6.0, 0, 0, 0))
    idle.rot(f"right_f{j}b", (0, 0, 0, 0), (t, 0, 0, 0), (t + 0.08, 0, 0, -28, "l"), (t + 0.3, 0, 0, 0), (6.0, 0, 0, 0))
clench = Anim(6.0, True)
for j in range(4):
    clench.rot(f"right_f{j}a", (0, 0, 0, 0), (0.8, 0, 0, 0), (1.8, 0, 0, -30), (2.6, 0, 0, -30), (3.6, 0, 0, 0), (6.0, 0, 0, 0))
    clench.rot(f"right_f{j}b", (0, 0, 0, 0), (0.8, 0, 0, 0), (1.8, 0, 0, -40), (2.6, 0, 0, -40), (3.6, 0, 0, 0), (6.0, 0, 0, 0))
idle.bones.update(clench.mirrored().bones)
idle.rot("right_charm", (0, 0, 0, 0), (1.5, 4, 0, 7), (3.0, -3, 0, -5), (4.5, 3, 0, 4), (6.0, 0, 0, 0))
idle.rot("right_charm2", (0, 0, 0, 0), (1.2, -3, 0, -6), (2.9, 4, 0, 5), (4.8, -2, 0, -3), (6.0, 0, 0, 0))
idle.rot("left_charm", (0, 0, 0, 0), (1.7, 3, 0, -6), (3.3, -4, 0, 5), (5.0, 2, 0, -3), (6.0, 0, 0, 0))

# ---- walk: hunched stalking gait (1.2 s per cycle at speedFactor 1) ----------------------------------
WALK = 1.2
walk = Anim(WALK, loop=True)
both(walk, "rot", "thigh", periodic([(0, -22, 0, 0), (0.3, 0, 0, 0), (0.6, 24, 0, 0), (0.9, -5, 0, 0)], WALK),
     periodic([(0, -22, 0, 0), (0.3, 0, 0, 0), (0.6, 24, 0, 0), (0.9, -5, 0, 0)], WALK, 0.6))
both(walk, "rot", "shin", periodic([(0, -4, 0, 0), (0.3, 0, 0, 0), (0.6, 8, 0, 0), (0.85, 34, 0, 0)], WALK),
     periodic([(0, -4, 0, 0), (0.3, 0, 0, 0), (0.6, 8, 0, 0), (0.85, 34, 0, 0)], WALK, 0.6))
both(walk, "rot", "hock", periodic([(0, 4, 0, 0), (0.3, 0, 0, 0), (0.6, 10, 0, 0), (0.85, -26, 0, 0)], WALK),
     periodic([(0, 4, 0, 0), (0.3, 0, 0, 0), (0.6, 10, 0, 0), (0.85, -26, 0, 0)], WALK, 0.6))
both(walk, "rot", "foot", periodic([(0, -6, 0, 0), (0.3, 0, 0, 0), (0.6, 28, 0, 0), (0.85, -12, 0, 0)], WALK),
     periodic([(0, -6, 0, 0), (0.3, 0, 0, 0), (0.6, 28, 0, 0), (0.85, -12, 0, 0)], WALK, 0.6))
walk.pos("body", *periodic([(0.05, 0, 0.8, 0), (0.35, 0, -0.6, 0), (0.65, 0, 0.8, 0), (0.95, 0, -0.6, 0)], WALK))
walk.rot("pelvis", *periodic([(0, 0, 5, 3), (0.6, 0, -5, -3)], WALK))
walk.rot("chest", *periodic([(0, 2, -4, -2), (0.3, -1, 0, 0), (0.6, 2, 4, 2), (0.9, -1, 0, 0)], WALK))
walk.rot("neck", *periodic([(0.05, -3, 0, 0), (0.35, 2, 0, 0), (0.65, -3, 0, 0), (0.95, 2, 0, 0)], WALK))
both(walk, "rot", "arm", periodic([(0, 16, 0, 0), (0.6, -16, 0, 0)], WALK),
     periodic([(0, 16, 0, 0), (0.6, -16, 0, 0)], WALK, 0.6))
both(walk, "rot", "forearm", periodic([(0.15, 0, 0, 0), (0.45, -14, 0, 0), (0.75, 0, 0, 0), (1.05, 6, 0, 0)], WALK),
     periodic([(0.15, 0, 0, 0), (0.45, -14, 0, 0), (0.75, 0, 0, 0), (1.05, 6, 0, 0)], WALK, 0.6))
both(walk, "rot", "hand", periodic([(0.3, 0, 0, 0), (0.6, -12, 0, 0), (0.9, 0, 0, 0), (1.2 - 1e-3, 8, 0, 0)], WALK),
     periodic([(0.3, 0, 0, 0), (0.6, -12, 0, 0), (0.9, 0, 0, 0), (1.2 - 1e-3, 8, 0, 0)], WALK, 0.6))
for bone in ("right_charm", "right_charm2", "left_charm"):
    walk.rot(bone, *periodic([(0, 8, 0, 4), (0.3, -6, 0, -4), (0.6, 8, 0, 4), (0.9, -6, 0, -4)], WALK, 0.1))

# ---- run pose (static, weighted by the run blend) + gallop cycle -------------------------------------
run_pose = Anim(1.0, loop=True)
run_pose.pos("body", (0, 0, 4.5, -1))
run_pose.rot("pelvis", (0, 22, 0, 0))
run_pose.rot("abdomen", (0, 10, 0, 0))
run_pose.rot("chest", (0, 10, 0, 0))
run_pose.rot("neck", (0, -32, 0, 0))
run_pose.rot("head", (0, -6, 0, 0))
run_pose.rot("jaw", (0, 22, 0, 0))
both(run_pose, "rot", "arm", [(0, -48, 0, 4)])
both(run_pose, "rot", "forearm", [(0, 12, 0, 0)])
both(run_pose, "rot", "hand", [(0, 40, 0, 0)])
both(run_pose, "rot", "thigh", [(0, -22, 0, 4)])
both(run_pose, "rot", "shin", [(0, 18, 0, 0)])
both(run_pose, "rot", "hock", [(0, -8, 0, 0)])
for j in range(4):
    both(run_pose, "rot", f"f{j}a", [(0, -6 * (j - 1.5), 0, 14)])
    both(run_pose, "rot", f"f{j}b", [(0, 0, 0, 12)])
both(run_pose, "rot", "ear", [(0, 35, 0, 15)])

RUN = 0.6
run = Anim(RUN, loop=True)
ARM_CYCLE = [(0, -28, 0, 0), (0.15, -2, 0, 0), (0.3, 30, 0, 0), (0.45, 4, 0, 0)]
FORE_CYCLE = [(0, 0, 0, 0), (0.28, -8, 0, 0), (0.4, -55, 0, 0), (0.52, -14, 0, 0)]
HAND_CYCLE = [(0, -22, 0, 0), (0.15, 8, 0, 0), (0.3, 42, 0, 0), (0.42, -38, 0, 0)]
THIGH_CYCLE = [(0, 28, 0, 0), (0.15, 4, 0, 0), (0.3, -32, 0, 0), (0.45, -4, 0, 0)]
SHIN_CYCLE = [(0, -6, 0, 0), (0.12, 30, 0, 0), (0.3, 22, 0, 0), (0.45, -10, 0, 0)]
HOCK_CYCLE = [(0, 16, 0, 0), (0.12, -30, 0, 0), (0.3, -12, 0, 0), (0.45, 10, 0, 0)]
FOOT_CYCLE = [(0, 30, 0, 0), (0.12, -10, 0, 0), (0.3, -6, 0, 0), (0.45, 4, 0, 0)]
for bone, cyc in (("arm", ARM_CYCLE), ("forearm", FORE_CYCLE), ("hand", HAND_CYCLE), ("thigh", THIGH_CYCLE),
                  ("shin", SHIN_CYCLE), ("hock", HOCK_CYCLE), ("foot", FOOT_CYCLE)):
    both(run, "rot", bone, periodic(cyc, RUN), periodic(cyc, RUN, 0.07))  # left limbs trail -> rotary gallop
run.rot("pelvis", *periodic([(0, -8, 0, -2), (0.3, 10, 0, 2)], RUN))
run.rot("abdomen", *periodic([(0, -5, 0, 0), (0.3, 6, 0, 0)], RUN))
run.rot("chest", *periodic([(0.03, -7, 3, 0), (0.33, 8, -3, 0)], RUN))
run.pos("body", *periodic([(0, 0, -1.6, 0), (0.15, 0, 0.9, 0), (0.3, 0, -0.8, 0), (0.45, 0, 1.4, 0)], RUN))
run.rot("neck", *periodic([(0.03, 10, 0, 0), (0.33, -12, 0, 0)], RUN))
run.rot("head", *periodic([(0, 0, -4, 0), (0.18, 0, 4, 0), (0.38, 0, 0, 0), (0.41, 4, 6, 16, "l"), (0.48, 0, -2, -3)], RUN))
run.rot("jaw", *periodic([(0, 14, 0, 0), (0.3, 0, 0, 0)], RUN))
for bone in ("right_charm", "right_charm2", "left_charm"):
    run.rot(bone, *periodic([(0, -22, 0, 10), (0.3, 26, 0, -12)], RUN, 0.08))

# ---- bite: rear back, gape, lunge, snap shut, tear --------------------------------------------------
bite = Anim(0.8)
bite.rot("neck", (0, 0, 0, 0), (0.22, -28, 0, 0), (0.36, -4, 0, 0, "l"), (0.48, -6, 12, 0), (0.56, -6, -12, 0),
         (0.64, -4, 8, 0), (0.8, 0, 0, 0))
bite.rot("head", (0, 0, 0, 0), (0.22, -18, 0, 0), (0.36, 10, 0, 0, "l"), (0.48, 8, 0, 16), (0.56, 8, 0, -16),
         (0.64, 8, 0, 9), (0.8, 0, 0, 0))
bite.rot("jaw", (0, 0, 0, 0), (0.2, 44, 0, 0), (0.33, 50, 0, 0), (0.37, -4, 0, 0, "l"), (0.64, -2, 0, 0), (0.8, 0, 0, 0))
bite.rot("chest", (0, 0, 0, 0), (0.22, -12, 0, 0), (0.36, 16, 0, 0, "l"), (0.6, 10, 0, 0), (0.8, 0, 0, 0))
bite.pos("body", (0, 0, 0, 0), (0.22, 0, 0, 1.5), (0.36, 0, 0.6, -3.5, "l"), (0.6, 0, 0.3, -2.5), (0.8, 0, 0, 0))
both(bite, "rot", "arm", [(0, 0, 0, 0), (0.22, 14, 0, 16), (0.36, -24, 0, 6), (0.6, -12, 0, 4), (0.8, 0, 0, 0)])
for j in range(4):
    both(bite, "rot", f"f{j}a", [(0, 0, 0, 0), (0.22, 0, 0, 18), (0.36, 0, 0, -26, "l"), (0.6, 0, 0, -20), (0.8, 0, 0, 0)])

# ---- swipe (right arm; mirrored for the left) ------------------------------------------------------
# Whole-body blow: weight loads onto the right leg while the left foot steps in, the hips coil away and then
# whip into the strike as the right leg pushes off (heel up, toes driving), the off arm counterbalances,
# the head lags behind the shoulders, fingers rake shut one after another, then overshoot and settle.
SWIPE = 0.9
swipe_r = Anim(SWIPE)
swipe_r.rot("right_arm", (0, 0, 0, 0), (0.12, -40, 0, -10), (0.3, -155, 0, -26), (0.36, -142, 0, -22),
            (0.46, -14, 0, -40, "l"), (0.58, 22, 0, -32), (0.74, 6, 0, -8), (SWIPE, 0, 0, 0))
swipe_r.rot("right_forearm", (0, 0, 0, 0), (0.3, -60, 0, 0), (0.4, -16, 0, 0), (0.46, 6, 0, 0), (0.58, -6, 0, 0),
            (SWIPE, 0, 0, 0))
swipe_r.rot("right_hand", (0, 0, 0, 0), (0.3, 32, 0, 0), (0.46, -36, 0, 0, "l"), (0.6, -10, 0, 0), (SWIPE, 0, 0, 0))
for j in range(4):
    d = 0.015 * j
    swipe_r.rot(f"right_f{j}a", (0, 0, 0, 0), (0.3, -8 * (j - 1.5), 0, 28), (0.44 + d, 0, 0, 8),
                (0.5 + d, 0, 0, -42, "l"), (0.66, 0, 0, -30), (SWIPE, 0, 0, 0))
    swipe_r.rot(f"right_f{j}b", (0, 0, 0, 0), (0.3, 0, 0, 22), (0.44 + d, 0, 0, 0), (0.5 + d, 0, 0, -38, "l"),
                (0.66, 0, 0, -25), (SWIPE, 0, 0, 0))
swipe_r.rot("right_thumb", (0, 0, 0, 0), (0.3, -22, 0, 22), (0.5, 16, 0, -22, "l"), (0.66, 8, 0, -12), (SWIPE, 0, 0, 0))
# torso: coil away, whip through, overshoot
swipe_r.pos("body", (0, 0, 0, 0), (0.3, -0.8, 0.6, 1.4), (0.36, -0.7, 0.7, 1.2), (0.46, 0.5, 1.2, -2.4, "l"),
            (0.58, 0.7, 1.0, -2.9), (0.74, 0.2, 0.1, -1.0), (0.82, 0, -0.2, -0.3), (SWIPE, 0, 0, 0))
swipe_r.rot("pelvis", (0, 0, 0, 0), (0.3, -4, 18, -4), (0.36, -4, 20, -4), (0.46, 3, -20, 4, "l"), (0.58, 4, -26, 5),
            (0.74, 2, -6, 1), (SWIPE, 0, 0, 0))
swipe_r.rot("abdomen", (0, 0, 0, 0), (0.3, -6, 6, 0), (0.46, 4, -8, 0), (0.58, 5, -6, 0), (0.74, 1, 0, 0), (SWIPE, 0, 0, 0))
swipe_r.rot("chest", (0, 0, 0, 0), (0.3, -12, 0, 8), (0.46, 10, 0, -8, "l"), (0.58, 8, 0, -6), (0.74, 2, 0, 0),
            (SWIPE, 0, 0, 0))
swipe_r.scale("ribcage", (0, 0, 0, 0), (0.3, 0.06, 0.02, 0.08), (0.46, -0.02, 0, -0.03), (0.7, 0, 0, 0), (SWIPE, 0, 0, 0))
# head keeps its eyes on the prey (counter-twists), then lags and snaps after the blow
swipe_r.rot("neck", (0, 0, 0, 0), (0.3, 6, -16, 0), (0.46, -10, 14, 0), (0.58, -10, 20, 0), (0.74, -3, 4, 0), (SWIPE, 0, 0, 0))
swipe_r.rot("head", (0, 0, 0, 0), (0.3, -6, -6, -8), (0.46, -2, -4, 0), (0.54, 6, 10, 6, "l"), (0.66, 2, 4, 0),
            (SWIPE, 0, 0, 0))
swipe_r.rot("jaw", (0, 0, 0, 0), (0.28, 34, 0, 0), (0.42, 38, 0, 0), (0.47, 4, 0, 0, "l"), (0.6, 10, 0, 0), (SWIPE, 0, 0, 0))
both(swipe_r, "rot", "ear", [(0, 0, 0, 0), (0.15, 25, 0, -20), (0.7, 25, 0, -20), (SWIPE, 0, 0, 0)])
# off arm counterbalances, forearm trailing
swipe_r.rot("left_arm", (0, 0, 0, 0), (0.3, -4, 0, -24), (0.46, 22, 0, -10), (0.58, 28, 0, -4), (0.74, 6, 0, 0),
            (SWIPE, 0, 0, 0))
swipe_r.rot("left_forearm", (0, 0, 0, 0), (0.34, -14, 0, 0), (0.5, 2, 0, 0), (0.62, -16, 0, 0), (SWIPE, 0, 0, 0))
swipe_r.rot("left_hand", (0, 0, 0, 0), (0.3, -20, 0, 0), (0.58, 20, 0, 0), (SWIPE, 0, 0, 0))
# legs: right leg loads then drives off its toes; left leg steps in and plants
swipe_r.rot("right_thigh", (0, 0, 0, 0), (0.3, -8, 0, 2), (0.36, -8, 0, 2), (0.46, 16, 0, 0), (0.58, 20, 0, 0),
            (0.74, 6, 0, 0), (SWIPE, 0, 0, 0))
swipe_r.rot("right_shin", (0, 0, 0, 0), (0.3, 14, 0, 0), (0.36, 16, 0, 0), (0.46, 0, 0, 0), (0.58, -2, 0, 0), (SWIPE, 0, 0, 0))
swipe_r.rot("right_hock", (0, 0, 0, 0), (0.3, -10, 0, 0), (0.46, 12, 0, 0), (0.58, 16, 0, 0), (0.74, 4, 0, 0), (SWIPE, 0, 0, 0))
swipe_r.rot("right_foot", (0, 0, 0, 0), (0.3, 4, 0, 0), (0.46, 26, 0, 0), (0.58, 30, 0, 0), (0.74, 6, 0, 0), (SWIPE, 0, 0, 0))
swipe_r.rot("left_thigh", (0, 0, 0, 0), (0.18, -20, 0, -3), (0.3, -30, 0, -4), (0.4, -26, 0, -4), (0.46, -22, 0, -3),
            (0.58, -20, 0, -2), (0.74, -8, 0, 0), (SWIPE, 0, 0, 0))
swipe_r.rot("left_shin", (0, 0, 0, 0), (0.18, 26, 0, 0), (0.3, 22, 0, 0), (0.4, 8, 0, 0), (0.46, 6, 0, 0), (0.58, 8, 0, 0),
            (0.74, 4, 0, 0), (SWIPE, 0, 0, 0))
swipe_r.rot("left_hock", (0, 0, 0, 0), (0.18, -20, 0, 0), (0.3, -14, 0, 0), (0.4, -4, 0, 0), (0.46, -2, 0, 0), (SWIPE, 0, 0, 0))
swipe_r.rot("left_foot", (0, 0, 0, 0), (0.18, 10, 0, 0), (0.3, 8, 0, 0), (0.4, -6, 0, 0), (0.46, -2, 0, 0), (SWIPE, 0, 0, 0))
for bone, ph in (("right_charm", 0.0), ("right_charm2", 0.03), ("left_charm", 0.05)):
    swipe_r.rot(bone, (0, 0, 0, 0), (0.3 + ph, -15, 0, 12), (0.46 + ph, 25, 0, -20), (0.6 + ph, -10, 0, 10),
                (0.75 + ph, 6, 0, -5), (SWIPE, 0, 0, 0))


# Feet stay planted: the right toes grip the ground while the heel rises on the push-off; the left foot steps in.
plant(swipe_r, "right", [(0, 0, 0, 0), (0.3, 0, 0, 0.3), (0.46, 0, 0, 2.6), (0.58, 0, 0, 3.0), (0.74, 0, 0, 1.0),
                         (0.82, 0, 0, 0.3), (SWIPE, 0, 0, 0)])
plant(swipe_r, "left", [(0, 0, 0, 0), (0.06, 0, 0, 1.0), (0.12, -1.0, 1.4, 2.2), (0.2, -3.5, 2.6, 2.8),
                        (0.3, -6.0, 2.2, 2.2), (0.38, -8.0, 0.8, 0.6), (0.44, -8.5, 0, 0), (0.7, -8.5, 0, 0),
                        (0.76, -6.5, 1.5, 1.6), (0.83, -3.0, 1.6, 1.6), (0.88, -0.5, 0.3, 0.3), (SWIPE, 0, 0, 0)])

plant(bite, "right", [(0, 0, 0, 0), (0.22, 0, 0, 0), (0.36, 0, 0, 1.8), (0.6, 0, 0, 1.2), (0.8, 0, 0, 0)])
plant(bite, "left", [(0, 0, 0, 0), (0.22, 0, 0, 0.2), (0.36, 0, 0, 1.4), (0.6, 0, 0, 1.0), (0.8, 0, 0, 0)])

# ---- scream: howls at the sky with its chest torn open ------------------------------------------------
# Gathers (hunches, arms drawn in, ribcage clenched), then erupts upward: head thrown back to the sky, jaw
# dislocating, every rib swinging open from the sternum (wave from top to bottom), arms flung wide with the
# hands writhing the whole time (wrists rolling, fingers rippling, the two sides out of phase). Then it
# collapses: head drops, ribs fall shut past rest, arms swing down, jaw clacks.
SCREAM = 2.4
SCREAM_HIT = 0.7
HOLD_END = 1.8
scream = Anim(SCREAM)
_jrng = np.random.default_rng(666)


def jitter(t0, t1, base, amp, dt=0.04, interp="l"):
    """Convulsive tremor: linear keys around `base` (x, y, z) with per-axis amplitude `amp`."""
    keys = []
    t = t0
    while t < t1 - 1e-6:
        keys.append((round(t, 3),) + tuple(b + a * _jrng.uniform(-1, 1) for b, a in zip(base, amp)) + (interp,))
        t += dt
    return keys


def wave(t0, t1, period, lo, hi, phase=0.0, noise=(0, 0, 0)):
    """Alternating keys between two poses lo/hi (x, y, z) every half period, smooth (Catmull-Rom), with a
    little random variation so it never looks mechanical."""
    keys = []
    t = t0 + phase
    k = 0
    while t < t1 - 1e-6:
        base = hi if k % 2 else lo
        keys.append((round(t, 3),) + tuple(b + n * _jrng.uniform(-1, 1) for b, n in zip(base, noise)))
        t += period / 2
        k += 1
    return keys


# ribcage: clench, swell, convulse while screaming, collapse below rest
swell = [(t, 0.24 + a, 0.06, 0.4 + a * 1.5, "l") for (t, a) in
         ((0.74, 0.03), (0.82, -0.02), (0.9, 0.04), (0.98, -0.02), (1.08, 0.03), (1.18, -0.02), (1.28, 0.04),
          (1.38, -0.02), (1.5, 0.03), (1.62, -0.01), (1.72, 0.02))]
scream.scale("ribcage", (0, 0, 0, 0), (0.3, -0.04, 0, -0.06), (0.62, 0.2, 0.05, 0.32), *swell,
             (HOLD_END, 0.2, 0.05, 0.3), (2.02, -0.07, -0.02, -0.09), (2.2, 0.01, 0, 0.01), (SCREAM, 0, 0, 0))
scream.scale("abdomen", (0, 0, 0, 0), (0.3, 0.02, 0, 0.03), (0.62, -0.05, 0, -0.14), (HOLD_END, -0.05, 0, -0.14),
             (2.02, 0.03, 0, 0.04), (SCREAM, 0, 0, 0))
# each rib swings open from the sternum (forward-outward and lifted), top ribs first
for i in range(6):
    d = 0.05 * i
    open_ = (-6, -46 - 5 * i, 24 + 2 * i)
    keys = [(0, 0, 0, 0), (0.3, 3, 4, -4), (0.4 + d, 0, 0, 0), (0.66 + d, *open_)]
    keys += jitter(0.74 + d * 0.5, HOLD_END - 0.08, (open_[0], open_[1] - 6, open_[2]), (3, 8, 6), dt=0.045)
    keys += [(HOLD_END, *open_), (1.98 + d * 0.4, 4, 7, -6), (2.15 + d * 0.4, -1, -2, 1), (SCREAM, 0, 0, 0)]
    both(scream, "rot", f"rib{i}", keys)
# body: hunch down, then rise tall and arch back
scream.pos("body", (0, 0, 0, 0), (0.3, 0, 1.0, -0.4), (0.62, 0, -1.6, 0.8), (0.72, 0, -1.8, 1.0),
           (HOLD_END, 0, -1.5, 0.9), (2.0, 0, 0.5, -0.4), (2.2, 0, -0.1, 0), (SCREAM, 0, 0, 0))
scream.rot("pelvis", (0, 0, 0, 0), (0.3, 6, 0, 0), (0.62, -8, 0, 0), (HOLD_END, -7, 0, 0), (2.0, 3, 0, 0), (SCREAM, 0, 0, 0))
scream.rot("abdomen", (0, 0, 0, 0), (0.3, 6, 0, 0), (0.62, -12, 0, 0), (HOLD_END, -11, 0, 0), (2.0, 4, 0, 0),
           (SCREAM, 0, 0, 0))
scream.rot("chest", (0, 0, 0, 0), (0.3, 10, 0, 0), (0.62, -28, 0, 0), (0.72, -32, 0, 0),
           *jitter(0.76, HOLD_END - 0.05, (-30, 0, 0), (2, 3, 3)), (HOLD_END, -28, 0, 0), (2.02, 8, 0, 0),
           (2.2, -1, 0, 0), (SCREAM, 0, 0, 0))
# head thrown back to the sky, shaking; drops forward when it's over
scream.rot("neck", (0, 0, 0, 0), (0.3, 14, 0, 0), (0.62, -40, 0, 0), (0.72, -44, 0, 0), (HOLD_END, -42, 0, 0),
           (2.02, 10, 6, 0), (2.18, -4, -4, 0), (SCREAM, 0, 0, 0))
scream.rot("head", (0, 0, 0, 0), (0.3, 16, 0, 0), (0.62, -26, 0, -6), (0.72, -30, 0, 0, "l"),
           *jitter(0.76, HOLD_END - 0.05, (-30, 0, 0), (4, 7, 10), dt=0.05), (HOLD_END, -26, 0, 0),
           (1.96, 10, 14, 18, "l"), (2.04, 6, 6, 10), (2.14, 2, -8, -10, "l"), (2.26, 0, 0, 0), (SCREAM, 0, 0, 0))
# jaw: slow gape on the rise, dislocates (opens past its hinge and drops) on the scream, clacks shut
scream.rot("jaw", (0, 0, 0, 0), (0.3, -2, 0, 0), (0.62, 30, 0, 0), (0.74, 64, 0, 0, "l"),
           *jitter(0.78, HOLD_END - 0.05, (62, 0, 0), (4, 3, 3), dt=0.05), (HOLD_END, 52, 0, 0),
           (1.98, -3, 0, 0, "l"), (2.06, 7, 0, 0), (2.12, -2, 0, 0, "l"), (SCREAM, 0, 0, 0))
scream.pos("jaw", (0, 0, 0, 0), (0.62, 0, 0.2, 0), (0.74, 0, 1.3, 0.6, "l"), (HOLD_END, 0, 1.2, 0.5),
           (1.98, 0, 0, 0, "l"), (SCREAM, 0, 0, 0))
both(scream, "rot", "ear", [(0, 0, 0, 0), (0.3, 20, 0, -15), (0.62, 32, 0, -28), (HOLD_END, 32, 0, -28),
                            (2.1, 0, 0, 0), (SCREAM, 0, 0, 0)])
# arms: drawn in, then flung wide and a little up, trembling; they swing down on the collapse
arm_hold = (24, 0, 72)
both(scream, "rot", "arm", [(0, 0, 0, 0), (0.3, -14, 0, -8), (0.62, 30, 0, 66), (0.74, *arm_hold)]
     + jitter(0.8, HOLD_END - 0.06, arm_hold, (4, 2, 5), dt=0.07)
     + [(HOLD_END, 22, 0, 66), (2.04, 2, 0, -6), (2.2, 3, 0, 4), (SCREAM, 0, 0, 0)],
     [(0, 0, 0, 0), (0.3, -14, 0, -8), (0.64, 30, 0, 66), (0.76, *arm_hold)]
     + jitter(0.82, HOLD_END - 0.06, arm_hold, (4, 2, 5), dt=0.07)
     + [(HOLD_END, 22, 0, 66), (2.06, 2, 0, -6), (2.22, 3, 0, 4), (SCREAM, 0, 0, 0)])
# forearms and wrists writhe (the two hands out of phase)
both(scream, "rot", "forearm",
     [(0, 0, 0, 0), (0.3, -40, 0, 0), (0.62, -16, 0, 0)] + wave(0.74, HOLD_END - 0.05, 0.42, (-28, 0, 0), (-6, 0, 0), 0.0, (5, 0, 0))
     + [(HOLD_END, -14, 0, 0), (2.04, 4, 0, 0), (SCREAM, 0, 0, 0)],
     [(0, 0, 0, 0), (0.3, -40, 0, 0), (0.62, -16, 0, 0)] + wave(0.74, HOLD_END - 0.05, 0.42, (-6, 0, 0), (-28, 0, 0), 0.11, (5, 0, 0))
     + [(HOLD_END, -14, 0, 0), (2.04, 4, 0, 0), (SCREAM, 0, 0, 0)])
both(scream, "rot", "hand",
     [(0, 0, 0, 0), (0.3, -20, 0, 0), (0.62, 20, 0, 0)] + wave(0.72, HOLD_END - 0.05, 0.3, (38, 10, 18), (-22, -10, -14), 0.0, (8, 6, 6))
     + [(HOLD_END, 10, 0, 0), (2.06, -12, 0, 0), (2.2, 4, 0, 0), (SCREAM, 0, 0, 0)],
     [(0, 0, 0, 0), (0.3, -20, 0, 0), (0.62, 20, 0, 0)] + wave(0.72, HOLD_END - 0.05, 0.3, (-22, -10, -14), (38, 10, 18), 0.08, (8, 6, 6))
     + [(HOLD_END, 10, 0, 0), (2.06, -12, 0, 0), (2.2, 4, 0, 0), (SCREAM, 0, 0, 0)])
# fingers ripple open/shut one after another, like something crawling under the skin
for j in range(4):
    ph = 0.06 * j
    spread = (-10 * (j - 1.5), 0, 34)
    curl = (-4 * (j - 1.5), 0, -38)
    pre = [(0, 0, 0, 0), (0.3, 0, 0, -30), (0.62, *spread)]
    post = [(HOLD_END, *spread), (1.96, 0, 0, -32), (2.2, 0, 0, -6), (SCREAM, 0, 0, 0)]
    both(scream, "rot", f"f{j}a", pre + wave(0.72, HOLD_END - 0.06, 0.34, spread, curl, ph, (6, 0, 8)) + post,
         pre + wave(0.72, HOLD_END - 0.06, 0.34, curl, spread, ph + 0.05, (6, 0, 8)) + post)
    pre_b = [(0, 0, 0, 0), (0.3, 0, 0, -36), (0.62, 0, 0, 22)]
    post_b = [(HOLD_END, 0, 0, 22), (1.96, 0, 0, -36), (2.2, 0, 0, -6), (SCREAM, 0, 0, 0)]
    both(scream, "rot", f"f{j}b", pre_b + wave(0.76, HOLD_END - 0.06, 0.34, (0, 0, 22), (0, 0, -40), ph, (0, 0, 8)) + post_b,
         pre_b + wave(0.76, HOLD_END - 0.06, 0.34, (0, 0, -40), (0, 0, 22), ph + 0.05, (0, 0, 8)) + post_b)
both(scream, "rot", "thumb", [(0, 0, 0, 0), (0.3, 10, 0, -20), (0.62, -30, 0, 26)]
     + wave(0.72, HOLD_END - 0.06, 0.4, (-30, 0, 26), (10, 0, -16), 0.1, (5, 0, 5))
     + [(HOLD_END, -20, 0, 16), (2.1, 0, 0, 0), (SCREAM, 0, 0, 0)])
for bone, ph in (("right_charm", 0.0), ("right_charm2", 0.04), ("left_charm", 0.07)):
    scream.rot(bone, (0, 0, 0, 0), (0.3 + ph, -12, 0, 6), (0.62 + ph, 34, 0, -12), (0.85 + ph, -24, 0, 14),
               (1.1 + ph, 14, 0, -10), (1.4 + ph, -8, 0, 6), (1.7 + ph, 5, 0, -3), (2.05 + ph, -16, 0, 12),
               (SCREAM, 0, 0, 0))
# braced stance: feet planted, heels rise as it stretches up, settle when it collapses
plant(scream, "right", [(0, 0, 0, 0), (0.3, 0, 0, 0), (0.62, 0, 0, 1.6), (0.74, 0, 0, 1.8), (HOLD_END, 0, 0, 1.5),
                        (2.02, 0, 0, 0), (SCREAM, 0, 0, 0)])
plant(scream, "left", [(0, 0, 0, 0), (0.3, 0, 0, 0), (0.62, 0, 0, 1.4), (0.74, 0, 0, 1.6), (HOLD_END, 0, 0, 1.3),
                       (2.02, 0, 0, 0), (SCREAM, 0, 0, 0)])

CHARMS = ("right_charm", "right_charm2", "left_charm")

ANIMS = {
    "IDLE": idle,
    "WALK": walk,
    "RUN_POSE": run_pose,
    "RUN": run,
    "BITE": bite,
    "SWIPE_RIGHT": swipe_r,
    "SWIPE_LEFT": swipe_r.mirrored(keep=CHARMS),
    "SCREAM": scream,
}

# ==============================================================================================
# Build
# ==============================================================================================


def build():
    sparts = M.scaled(K)
    uv = None
    for (tw, th) in TEX_SIZES:
        try:
            uv = pack_uvs(sparts, tw, th)
            break
        except SystemExit:
            continue
    if uv is None:
        raise SystemExit("texture too small")
    tex, glow = paint_model(M.parts, sparts, uv, tw, th, paint, K)
    return sparts, uv, tex, glow, (tw, th)


def spawn_egg():
    """16x16 egg: matted dark fur, a bone-white skull blotch with an eye pinprick, blood speckles."""
    rng = np.random.default_rng(13)
    img = Image.new("RGBA", (16, 16), (0, 0, 0, 0))
    for y in range(16):
        for x in range(16):
            rx = 5.0 + (y - 4) * 0.12
            d = ((x - 7.5) / rx) ** 2 + ((y - 8.6) / 6.8) ** 2
            if d > 1.0:
                continue
            v = 0.35 + 0.3 * rng.random() - 0.25 * (y / 16)
            c = gmap(np.array(v), FUR_STOPS)
            if d > 0.72:
                c = np.array((22, 16, 13))
            img.putpixel((x, y), tuple(int(t) for t in c) + (255,))
    for (x, y) in [(6, 4), (7, 4), (8, 4), (6, 5), (7, 5), (8, 5), (9, 5), (7, 6), (8, 6), (7, 7)]:
        img.putpixel((x, y), (214, 204, 180, 255))
    img.putpixel((8, 5), (6, 4, 6, 255))
    for (x, y) in [(5, 3), (10, 3), (4, 2), (11, 2)]:
        img.putpixel((x, y), (156, 136, 108, 255))
    for (x, y) in [(5, 10), (9, 11), (10, 9), (6, 13), (8, 8), (7, 12)]:
        img.putpixel((x, y), BLOOD + (255,))
    return img


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--preview")
    ap.add_argument("--only", choices=["stills", "anims"])
    ap.add_argument("--clips", help="comma-separated subset of animation previews")
    args = ap.parse_args()

    sparts, uv, tex, glow, (tw, th) = build()
    nparts, nboxes = M.count()
    print(f"parts={nparts} boxes={nboxes} texture={tw}x{th}")
    lo, hi = M.extents()
    print(f"extents px: x {lo[0]:.1f}..{hi[0]:.1f}  y {lo[1]:.1f}..{hi[1]:.1f}  z {lo[2]:.1f}..{hi[2]:.1f}"
          f"  (height {(24 - lo[1]) / 16:.2f} blocks)")
    print(f"hand tips y: {M.lowest_y(['right_f1c']):.1f}")

    tdir = ROOT / "src/main/resources/assets/lontrusfantasy/textures/entity/wendigo"
    tdir.mkdir(parents=True, exist_ok=True)
    tex.save(tdir / "wendigo.png")
    glow.save(tdir / "wendigo_glow.png")
    idir = ROOT / "src/main/resources/assets/lontrusfantasy/textures/item"
    idir.mkdir(parents=True, exist_ok=True)
    spawn_egg().save(idir / "wendigo_spawn_egg.png")
    mdir = ROOT / "src/main/java/com/lontrus/fantasy/client/model"
    (mdir / "WendigoMesh.java").write_text(
        emit_java(sparts, uv, tw, th, "com.lontrus.fantasy.client.model", "WendigoMesh", "tools/wendigo/gen.py",
                  "WendigoModel"), encoding="utf-8")
    if ANIMS:
        (mdir / "WendigoAnimations.java").write_text(
            emit_animations_java(ANIMS, "com.lontrus.fantasy.client.model", "WendigoAnimations", "tools/wendigo/gen.py",
                                 K, set(sparts)), encoding="utf-8")

    if args.preview:
        out = Path(args.preview)
        out.mkdir(parents=True, exist_ok=True)
        kw = dict(glow=glow, scale=3.4, size=(560, 640))
        if args.only != "anims":
            zrender.render(sparts, uv, tex, out / "front.png", yaw=0, pitch=8, **kw)
            zrender.render(sparts, uv, tex, out / "three_quarter.png", yaw=35, pitch=10, **kw)
            zrender.render(sparts, uv, tex, out / "side.png", yaw=90, pitch=4, **kw)
            zrender.render(sparts, uv, tex, out / "back34.png", yaw=150, pitch=14, **kw)
            zrender.render(sparts, uv, tex, out / "head.png", yaw=30, pitch=8, glow=glow, scale=11, size=(560, 560),
                           center=(0.62, 2.1), shadow=None)
            tex.resize((tw * 2, th * 2), Image.NEAREST).save(out / "texture_x2.png")
        if args.only != "stills":
            render_anims(sparts, uv, tex, glow, out, clips=args.clips.split(",") if args.clips else None)
    print("ok")


def pose_at(layers):
    """layers: [(Anim, weight, time_seconds)] -> zrender pose."""
    pose = {}
    for a, w, t in layers:
        zrender.accumulate(pose, a.as_dict(), t, w, pos_scale=K)
    return pose


def render_anims(sparts, uv, tex, glow, out, fps=15, clips=None):
    kw = dict(glow=glow, scale=2.8, size=(460, 520), center=(0.56, 0.86))
    I = ANIMS
    clip_defs = {
        "idle": (6.0, 30, lambda t: [(I["IDLE"], 1.0, t)]),
        "walk": (2 * WALK, 30, lambda t: [(I["IDLE"], 0.35, t), (I["WALK"], 1.0, t)]),
        "run": (4 * RUN, 55, lambda t: [(I["IDLE"], 0.2, t), (I["RUN_POSE"], 1.0, 0.0), (I["RUN"], 1.0, t)]),
        "run_side": (4 * RUN, 90, lambda t: [(I["IDLE"], 0.2, t), (I["RUN_POSE"], 1.0, 0.0), (I["RUN"], 1.0, t)]),
        "bite": (1.4, 25, lambda t: [(I["IDLE"], 1.0, t), (I["BITE"], 1.0, max(0.0, t - 0.3))]),
        "swipe": (1.5, 25, lambda t: [(I["IDLE"], 1.0, t), (I["SWIPE_RIGHT"], 1.0, max(0.0, t - 0.3))]),
        "scream": (2.8, 30, lambda t: [(I["IDLE"], 1.0, t), (I["SCREAM"], 1.0, max(0.0, t - 0.2))]),
        "scream_front": (2.8, 8, lambda t: [(I["IDLE"], 1.0, t), (I["SCREAM"], 1.0, max(0.0, t - 0.2))]),
        "swipe_side": (1.5, -60, lambda t: [(I["IDLE"], 1.0, t), (I["SWIPE_RIGHT"], 1.0, max(0.0, t - 0.3))]),
    }
    sheets = []
    for name, (length, yaw, layers) in clip_defs.items():
        if clips and name not in clips:
            continue
        frames = []
        n = int(round(length * fps))
        for i in range(n):
            t = i / fps
            frames.append(zrender.render(sparts, uv, tex, yaw=yaw, pitch=10, pose=pose_at(layers(t)), **kw))
        zrender.save_gif(frames, out / f"anim_{name}.gif", fps)
        sheets.append((name, frames))
        print(f"  {name}: {n} frames")
    # contact sheet with 6 evenly spaced frames per clip
    cw, ch = 230, 260
    sheet = Image.new("RGB", (cw * 6, ch * len(sheets)), (30, 30, 34))
    for r, (name, frames) in enumerate(sheets):
        for c in range(6):
            f = frames[int(c * len(frames) / 6)].resize((cw, ch), Image.LANCZOS)
            sheet.paste(f, (c * cw, r * ch))
    sheet.save(out / "anim_sheet.png")


if __name__ == "__main__":
    main()
