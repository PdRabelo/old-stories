"""Corrupted Wolf: geometry spec (single source of truth). Y up, front = -Z, +X = right side (ruined side)."""
import json, math

# group: (parent, pivot, rotation)
GROUPS = {
    "body":        ("root", (0, 12, -2), (0, 0, 0)),
    "head":        ("body", (0, 13, -8), (0, 0, 0)),
    "jaw":         ("head", (0, 8.5, -13), (0, 0, 0)),
    "head_growth": ("head", (4, 10.5, -12.5), (0, 0, 25)),
    "ribs":        ("body", (3.5, 12, -4), (0, 0, 0)),
    "growths":     ("body", (0, 15, 2), (0, 0, 0)),
    "growth_1":    ("growths", (1.5, 17, -5), (0, 0, -15)),
    "growth_2":    ("growths", (-1, 17, -2.5), (0, 0, 12)),
    "growth_3":    ("growths", (3, 15, 1), (0, 0, -55)),
    "growth_4":    ("growths", (0, 15, 3.5), (15, 0, 0)),
    "growth_5":    ("growths", (-1, 14, 8.5), (0, 0, 20)),
    "tail_1":      ("body", (0, 12, 10), (-25, 0, 0)),
    "tail_2":      ("tail_1", (0, 12, 13), (-15, 0, 0)),
    "tail_3":      ("tail_2", (0, 12, 16), (-15, 0, 0)),
    "tail_4":      ("tail_3", (0, 12, 19), (-10, 0, 0)),
    # legs: top-level; front = f, back = b; l = -X, r = +X (r is the corrupted side)
    "leg_fr":       ("root", (3, 9, -5), (0, 0, 0)),
    "leg_fr_lower": ("leg_fr", (3, 5, -5), (0, 0, 0)),
    "leg_fl":       ("root", (-3, 9, -5), (0, 0, 0)),
    "leg_fl_lower": ("leg_fl", (-3, 5, -5), (0, 0, 0)),
    "leg_br":       ("root", (3.5, 11.5, 7.5), (-20, 0, 0)),
    "leg_br_lower": ("leg_br", (3.5, 7, 8), (30, 0, 0)),
    "leg_bl":       ("root", (-3.5, 11.5, 7.5), (-20, 0, 0)),
    "leg_bl_lower": ("leg_bl", (-3.5, 7, 8), (30, 0, 0)),
}

def C(name, group, f, t, origin=None, rot=(0, 0, 0)):
    return dict(name=name, group=group, frm=f, to=t, origin=origin or f, rot=rot)

def mirror(c, name, group):
    f, t, o = c["frm"], c["to"], c["origin"]
    return dict(name=name, group=group, frm=(-t[0], f[1], f[2]), to=(-f[0], t[1], t[2]),
                origin=(-o[0], o[1], o[2]), rot=(c["rot"][0], -c["rot"][1], -c["rot"][2]))

CUBES = [
    # body
    C("chest", "body", (-3.5, 8, -8), (3.5, 17, -1)),
    C("spine", "body", (-3, 8, -1), (3, 15, 4)),
    C("hips", "body", (-3, 8, 4), (3, 14, 10)),
    # head
    C("neck", "head", (-2.5, 10, -11), (2.5, 15, -7)),
    C("skull", "head", (-3, 8.5, -15), (3, 14.5, -10)),
    C("snout", "head", (-1.5, 8.5, -19), (1.5, 11.5, -15)),
    C("fang_l", "head", (-1.5, 7.5, -18.5), (-0.5, 8.5, -17.5)),
    C("fang_r", "head", (0.5, 7.5, -18.5), (1.5, 8.5, -17.5)),
    C("ear_l", "head", (-3, 14.5, -12), (-1, 17.5, -11), origin=(-2, 14.5, -11.5), rot=(0, 0, 10)),
    C("ear_r", "head", (1, 14.5, -12), (3, 16.5, -11), origin=(2, 14.5, -11.5), rot=(0, 0, -25)),
    C("head_growth_crystal", "head_growth", (3, 10.5, -13.5), (5, 13.5, -11.5), origin=(4, 10.5, -12.5)),
    # jaw
    C("jaw_lower", "jaw", (-1, 6.5, -18.5), (1, 8.5, -13.5)),
    C("tooth_l", "jaw", (-1, 8.5, -18), (0, 9.5, -17)),
    C("tooth_r", "jaw", (0, 8.5, -16.5), (1, 9.5, -15.5)),
    # ribs (right side only)
    C("rib_1", "ribs", (3.5, 9, -7), (4.5, 16, -6)),
    C("rib_2", "ribs", (3.5, 9, -5), (4.5, 16, -4)),
    C("rib_3", "ribs", (3.5, 9, -3), (4.5, 15, -2)),
    C("rib_4", "ribs", (3, 9, -1), (4, 14, 0)),
    # growths
    C("growth_1_spike", "growth_1", (0.5, 17, -6), (2.5, 21, -4), origin=(1.5, 17, -5), rot=(0, 0, -15)),
    C("growth_2_spike", "growth_2", (-2, 17, -3.5), (0, 23, -1.5), origin=(-1, 17, -2.5), rot=(0, 0, 12)),
    C("growth_3_spike", "growth_3", (2, 15, 0), (4, 19, 2), origin=(3, 15, 1), rot=(0, 0, -55)),
    C("growth_4_spike", "growth_4", (-1, 15, 2.5), (1, 18, 4.5), origin=(0, 15, 3.5), rot=(15, 0, 0)),
    C("growth_5_cluster", "growth_5", (-2.5, 14, 7), (0.5, 17, 10), origin=(-1, 14, 8.5), rot=(0, 0, 20)),
    # tail
    C("tail_1_seg", "tail_1", (-1.5, 10.5, 10), (1.5, 13.5, 13)),
    C("tail_2_seg", "tail_2", (-1.5, 10.5, 13), (1.5, 13.5, 16)),
    C("tail_3_seg", "tail_3", (-1, 11, 16), (1, 13, 19)),
    C("tail_4_seg", "tail_4", (-1, 11, 19), (1, 13, 21)),
]

# right front / right back legs, then mirrored to the left
_r = [
    C("leg_fr_upper", "leg_fr", (2, 5, -6), (4, 9, -4)),
    C("leg_fr_shin", "leg_fr_lower", (2, 2, -6), (4, 5, -4)),
    C("leg_fr_paw", "leg_fr_lower", (1.5, 0, -6.5), (4.5, 2, -3.5)),
    C("leg_br_upper", "leg_br", (2, 7, 5.5), (5, 12, 9.5)),
    C("leg_br_shin", "leg_br_lower", (2.5, 2, 7), (4.5, 7, 9)),
    C("leg_br_paw", "leg_br_lower", (2, 0, 6.5), (5, 2, 9.5)),
]
CUBES += _r
CUBES += [
    mirror(_r[0], "leg_fl_upper", "leg_fl"), mirror(_r[1], "leg_fl_shin", "leg_fl_lower"),
    mirror(_r[2], "leg_fl_paw", "leg_fl_lower"), mirror(_r[3], "leg_bl_upper", "leg_bl"),
    mirror(_r[4], "leg_bl_shin", "leg_bl_lower"), mirror(_r[5], "leg_bl_paw", "leg_bl_lower"),
]

def size(c):
    return tuple(round(c["to"][i] - c["frm"][i], 4) for i in range(3))

def pack(tex=64):
    """Shelf-pack box-UV nets; returns {name: (u, v)}."""
    items = []
    for c in CUBES:
        w, h, d = size(c)
        items.append((c["name"], math.ceil(2 * (w + d)), math.ceil(h + d)))
    items.sort(key=lambda i: (-i[2], -i[1]))
    x = y = shelf = 0
    out = {}
    for n, W, H in items:
        if x + W > tex:
            x, y, shelf = 0, y + shelf, 0
        out[n] = (x, y)
        x += W
        shelf = max(shelf, H)
    if y + shelf > tex:
        raise SystemExit(f"UV overflow: needs {y+shelf} rows")
    return out, y + shelf

if __name__ == "__main__":
    uv, used = pack()
    print("rows used", used, "cubes", len(CUBES))
    print(json.dumps(uv))
