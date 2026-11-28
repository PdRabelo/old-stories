"""Paints corrupted_wolf.png (64x64) from wolf_spec geometry. Palette-locked (35 Old Stories colors).
Face conventions (verified against Blockbench box-UV nets):
  east=+X (ruined side) rect @ (u, v+d); north=-Z (front) @ (u+d, v+d); west @ (u+d+w, v+d); south @ (u+2d+w, v+d)
  up @ (u+d, v); down @ (u+d+w, v)
  east: pixel x grows toward the front (-Z); west: toward the back (+Z); north: toward -X; south: toward +X.
"""
import math, sys
from PIL import Image
from wolf_spec import CUBES, pack, size

import json
from pathlib import Path

# Paleta única do mod (art/palette.json): chave -> hex sem '#'.
_PALETTE_FILE = Path(__file__).resolve().parents[1] / "palette.json"
PAL = {c["key"]: c["hex"].lstrip("#").lower()
       for ramp in json.loads(_PALETTE_FILE.read_text(encoding="utf-8"))["ramps"]
       for c in ramp["colors"]}
USED = set()

def H(a, b=0, c=0, s=0):
    n = (int(a) * 73856093) ^ (int(b) * 19349663) ^ (int(c) * 83492791) ^ (s * 2654435761)
    n &= 0xFFFFFFFF
    n = ((n >> 16) ^ n) * 0x45d9f3b & 0xFFFFFFFF
    n = ((n >> 16) ^ n) * 0x45d9f3b & 0xFFFFFFFF
    n = (n >> 16) ^ n
    return (n & 0xFFFF) / 65535.0

def vnoise(x, y, z, s=1):
    xi, yi, zi = math.floor(x), math.floor(y), math.floor(z)
    fx, fy, fz = x - xi, y - yi, z - zi
    sm = lambda t: t * t * (3 - 2 * t)
    fx, fy, fz = sm(fx), sm(fy), sm(fz)
    def l(a, b, t): return a + (b - a) * t
    c = [[[H(xi + i, yi + j, zi + k, s) for k in (0, 1)] for j in (0, 1)] for i in (0, 1)]
    return l(l(l(c[0][0][0], c[0][0][1], fz), l(c[0][1][0], c[0][1][1], fz), fy),
             l(l(c[1][0][0], c[1][0][1], fz), l(c[1][1][0], c[1][1][1], fz), fy), fx)

FERRO = "hijk"
def shade(k, d):
    if k in FERRO:
        return FERRO[max(0, min(3, FERRO.index(k) + d))]
    return k

def corruption(X, Y, Z, extra=0.0):
    side = max(0.0, min(1.0, (X + 1.5) / 6.0))
    v = vnoise(X * 0.5, Y * 0.5, Z * 0.5, 7)
    return 0.14 + 0.40 * side + (v - 0.5) * 0.95 + extra

def fur(X, Y, Z, face, extra=0.0, dark=0, extra_body=False):
    # fur streaks flow along the body (Z)
    if face in ("east", "west"):
        s = H(math.floor(Z * 0.55), math.floor(Y), 1 if face == "east" else 2, 3)
    elif face in ("north", "south"):
        s = H(math.floor(X), math.floor(Y), 5, 3)
    else:
        s = H(math.floor(X), math.floor(Z * 0.7), 9, 3)
    k = "h" if s < 0.14 else "i" if s < 0.58 else "j" if s < 0.90 else "k"
    if face == "up" and Y > 13:
        k = shade(k, 1) if H(X, Z, 4, 1) > 0.45 else k
    if face == "down" or (Y < 9.2 and extra_body):
        k = shade(k, -1)
    k = shade(k, dark)
    c = corruption(X, Y, Z, extra) + (H(X * 3, Y * 3, Z * 3, 11) - 0.5) * 0.2
    if c > 0.92:
        k = "A" if H(X * 2, Y * 2, Z * 2, 5) < 0.6 else "B"
    elif c > 0.74:
        k = "B" if H(X * 2, Y * 2, Z * 2, 6) < 0.6 else "C"
    elif c > 0.58:
        k = "C" if H(X * 2, Y * 2, Z * 2, 8) < 0.35 else shade(k, -1)
    if c > 0.62 and H(X * 5, Y * 5, Z * 5, 21) > 0.94:
        k = "E"  # bile
    if c > 0.86 and H(X * 5, Y * 5, Z * 5, 22) > 0.93:
        k = "D"  # fresh wound
    return k

def gradient_growth(c, X, Y, Z, face, veins=False):
    t = (Y - c["frm"][1]) / max(1e-6, c["to"][1] - c["frm"][1])
    h = H(X * 4, Y * 4, Z * 4, 31)
    k = "A" if t < 0.2 else "B" if t < 0.5 else "C"
    if h < 0.25 and k != "A":
        k = "B" if k == "C" else "A"
    if t < 0.3 and h > 0.88:
        k = "E"
    if veins and t > 0.35 and h > 0.90:
        k = "D"
    return k

def cavity(X, Y, Z, zr, yr):
    """Exposed flesh behind the ribs; returns key or None."""
    e = min(Z - zr[0], zr[1] - Z, Y - yr[0], yr[1] - Y)
    if e < 0:
        return None
    h = H(X * 3, Y * 3, Z * 3, 41)
    if e < 0.6:
        return "C"
    if e < 1.4:
        return "B" if h > 0.2 else "C"
    k = "A" if h > 0.25 else "B"
    if h < 0.05:
        k = "D"
    if 0.05 <= h < 0.09:
        k = "E"
    return k

def eye_pixels():
    return {}

def paint(c, face, px, py, X, Y, Z):
    n = c["name"]
    # ---------- teeth / bone pieces ----------
    if n.startswith(("fang_", "tooth_")):
        return "k" if face in ("east", "west", "north", "south") and py == int(size(c)[1]) - 1 else "x"
    if n.startswith("rib_"):
        if face in ("north", "south"):
            return "k"
        if face in ("up",):
            return "x"
        return "j" if py >= int(size(c)[1]) - 1 else ("x" if H(X, Y, Z, 51) > 0.18 else "k")
    if n == "tail_4_seg":
        k = "x" if H(X * 3, Y * 3, Z * 3, 61) > 0.25 else "k"
        if face == "down" or (Z < 19.7 and face in ("east", "west", "up")):
            k = "C" if H(X * 4, Y * 4, Z * 4, 62) > 0.45 else "B"
        return k
    if n == "leg_fr_shin":
        k = "x" if H(X * 3, Y * 3, Z * 3, 63) > 0.3 else "k"
        if Y > 3.8:
            k = "C" if H(X * 4, Y * 4, Z * 4, 64) > 0.4 else "B"
            if H(X * 5, Y * 5, Z * 5, 65) > 0.8:
                k = "D"
        elif Y > 3.3:
            k = "A"  # torn edge
        return k
    if n.startswith("growth_") or n == "head_growth_crystal":
        return gradient_growth(c, X, Y, Z, face, veins=n in ("growth_2_spike", "growth_5_cluster", "head_growth_crystal"))
    # ---------- head ----------
    if n == "skull":
        if face == "north":
            # px 0 = X +2.5 ... px 5 = X -2.5 ; rows from y=14.5 down
            R = {
                (1, 2): "D", (0, 2): "D", (0, 3): "D", (1, 3): "C",   # ruined right eye
                (4, 2): "D",                                          # left eye
                (0, 4): "D", (0, 5): "C", (1, 4): "C",                 # weeping wound
                (4, 1): "A", (5, 1): "A", (3, 2): "A", (5, 2): "A", (4, 3): "A", (5, 3): "A",
                (1, 1): "A", (0, 1): "A", (2, 2): "A", (2, 3): "B",
                (2, 4): "B", (3, 4): "i", (3, 3): "h",
            }
            if (px, py) in R:
                return R[(px, py)]
        if face == "east" and 2 <= px <= 4 and 2 <= py <= 4 and H(px, py, 3, 71) > 0.35:
            return "C" if H(px, py, 4, 72) > 0.3 else "D"
    if n == "snout":
        if face == "north":
            if py == 0 and px == 1:
                return "0"
            if py == 2:
                return "0" if px != 1 else "A"
        if face == "down":
            return "C" if H(px, py, 1, 73) > 0.3 else "B"
    if n == "jaw_lower":
        if face == "up":
            return "C" if H(px, py, 1, 74) > 0.3 else "B"
        if face == "north":
            return "i" if py == 0 else "h"
    if n == "ear_l":
        if face == "north":
            return "C" if px == 0 and py >= 1 else "B" if py >= 1 else "i"
    if n == "ear_r":
        return "A" if (py == 0 and face != "down") else ("B" if H(px, py, int(Z * 3), 75) > 0.4 else "C")
    # ---------- legs: paws, claws ----------
    if n.endswith("_paw"):
        if face == "north" and py == int(size(c)[1]) - 1:
            return "x" if px % 2 == 0 else "0"
        if face == "down":
            return "0" if H(px, py, 1, 76) > 0.3 else "h"
        extra = 0.5 if n.startswith("leg_fr") else 0.0
        return fur(X, Y, Z, face, extra, dark=-1)
    # ---------- body ----------
    if n == "chest" and face == "east":
        k = cavity(X, Y, Z, (-7.6, -0.4), (9.2, 16.4))
        if k:
            return k
    if n == "spine" and face == "east":
        k = cavity(X, Y, Z, (-1.0, 1.2), (9.2, 14.0))
        if k:
            return k
    if n == "hips":
        return fur(X, Y, Z, face, 0.28 if X > 0 or face == "east" else 0.0)
    extra = {"leg_br_upper": 0.42, "leg_fr_upper": 0.2, "leg_br_shin": 0.3, "tail_3_seg": 0.38,
             "tail_2_seg": 0.12, "neck": 0.1, "leg_fr_paw": 0.5}.get(n, 0.0)
    return fur(X, Y, Z, face, extra, extra_body=n in ("chest", "spine", "hips"))

def rects(c, uv):
    u, v = uv
    w, h, d = size(c)
    w, h, d = int(math.ceil(w)), int(math.ceil(h)), int(math.ceil(d))
    return {"east": (u, v + d, d, h), "north": (u + d, v + d, w, h), "west": (u + d + w, v + d, d, h),
            "south": (u + 2 * d + w, v + d, w, h), "up": (u + d, v, w, d), "down": (u + d + w, v, w, d)}

def build(path):
    uvs, _ = pack()
    img = Image.new("RGBA", (64, 64), (0, 0, 0, 0))
    px_ = img.load()
    for c in CUBES:
        fx, fy, fz = c["frm"]; tx, ty, tz = c["to"]
        for face, (rx, ry, rw, rh) in rects(c, uvs[c["name"]]).items():
            for py in range(rh):
                for px in range(rw):
                    if face == "east":    X, Y, Z = tx, ty - (py + .5), tz - (px + .5)
                    elif face == "west":  X, Y, Z = fx, ty - (py + .5), fz + (px + .5)
                    elif face == "north": X, Y, Z = tx - (px + .5), ty - (py + .5), fz
                    elif face == "south": X, Y, Z = fx + (px + .5), ty - (py + .5), tz
                    elif face == "up":    X, Y, Z = tx - (px + .5), ty, tz - (py + .5)
                    else:                 X, Y, Z = fx + (px + .5), fy, fz + (py + .5)
                    k = paint(c, face, px, py, X, Y, Z)
                    USED.add(k)
                    r, g, b = (int(PAL[k][i:i + 2], 16) for i in (0, 2, 4))
                    px_[rx + px, ry + py] = (r, g, b, 255)
    img.save(path)
    return img

if __name__ == "__main__":
    out = sys.argv[1]
    build(out)
    print("used keys:", "".join(sorted(USED)), "-> all in palette:", USED <= set(PAL))
