"""Escorpiao de Cinzas. Bestial / Elemental:fogo. Deserto de cinzas (GDD 4.4/4.5).

Concept: a desert scorpion whose shell is ash that cooled over living embers. The plates are dark crust
(Tinta + Terra, each plate its own tone) with grey ash settled on what faces up (Ferro, in patches, not
sprinkled); heat shows only in the seams between plates (Chama: Brasa -> Chama -> Ouro velho), and the
seams go cold and dark in places. Venom is Bile. No glow: in the art direction only Lume and Ferida light up.
Reads at a distance by silhouette: low wide body, two heavy pincers, tail curled high over the back.

Behaviour: melee, slow and armoured. The telegraph is loud: the body rises, pincers open wide and the
tail cocks back and rattles for half a second; then the stinger whips over the head (hit at 0.6 s).

Phase C (2026-11-24): k=2, continuous painter, half-pixel geometry. Bone names are the same as the
k=1 version, so the animations carry over.
"""
import math

import numpy as np

from forge.core import (Model, Paint, follow_through, TAU, edge_ao, face_shade, grain, fbm3, noise3,
                        worley3, smoothstep, cell_rand, seam_distance)

SIDE = {"r": 1, "l": -1}
LEG_Z = [-8.5, -6.5, -4.5, -2.5]
LEG_SPREAD = [38, 13, -13, -36]          # yaw of each right leg: + = points forward
STANCE_LIFT = 4.0        # deg of tibia lift at mid-stance (solved against the QA's foot check)
TAIL = ["tail_1", "tail_2", "tail_3", "tail_4", "tail_5", "stinger"]


def build():
    m = Model("ash_scorpion", texture=256, nature="bestial/elemental:fogo", k=2)

    # ================================================================ skeleton + geometry
    m.bone("root", None, (0, 0, 0))
    m.bone("body", "root", (0, 6, -3))
    # prosoma: a low shield, a raised dorsal plate on top and a narrower front lip
    m.box("body", "prosoma", (-4, 4, -10.5), (4, 7.5, -3), "carapace")
    m.box("body", "shield", (-3.5, 7.5, -10), (3.5, 8.5, -3.5), "carapace")
    m.box("body", "clypeus", (-3, 4.5, -11.5), (3, 7, -10.5), "carapace")
    m.box("body", "tubercle", (-0.5, 8.5, -8.5), (0.5, 9, -6.5), "ridge")
    m.box("body", "eye_l", (-1.5, 8.5, -8.5), (-0.5, 9.5, -7.5), "eye")
    m.box("body", "eye_r", (0.5, 8.5, -8.5), (1.5, 9.5, -7.5), "eye")
    m.box("body", "lat_eye_l", (-3.5, 7.5, -10.5), (-2.5, 8, -9.5), "eye")
    m.box("body", "lat_eye_r", (2.5, 7.5, -10.5), (3.5, 8, -9.5), "eye")
    for s, x0 in (("l", -2), ("r", 0.5)):
        m.box("body", f"fang_{s}", (x0, 4.5, -12.5), (x0 + 1.5, 6.5, -11.5), "fang")
        m.box("body", f"fang_{s}_tip", (x0 + 0.5, 4.5, -13.5), (x0 + 1, 5.5, -12.5), "fang")

    # mesosoma: six tergites, widest in the middle, each a half pixel off its neighbour so the
    # segmentation reads in the silhouette; a low median keel runs along the top
    m.bone("abdomen", "body", (0, 6, -3))
    plates = [(4.5, 4, 7.5, -3, -0.5), (5, 4, 8, -0.5, 2), (4.5, 4, 7.5, 2, 4.5),
              (4, 4.5, 7.5, 4.5, 6.5), (3.5, 4.5, 7, 6.5, 8.5), (2.5, 5, 7, 8.5, 10)]
    for i, (hw, y0, y1, z0, z1) in enumerate(plates, 1):
        m.box("abdomen", f"seg_{i}", (-hw, y0, z0), (hw, y1, z1), "plate")
        if i < 6:
            m.box("abdomen", f"keel_{i}", (-0.5, y1, z0 + 0.5), (0.5, y1 + 0.5, z1 - 0.5), "ridge")

    # metasoma: each segment sits straight behind the previous one in the parent's own frame; the
    # rest rotations (-X = tip up) curl it over the back. Two dorsal keels per segment.
    curl = [-55, -42, -40, -38, -36, -48]
    z = 10
    sizes = [(3.5, 3, 3), (3, 3, 3), (3, 2.5, 3), (2.5, 2.5, 3), (2.5, 2.5, 3.5)]   # (width, height, length)
    parent = "abdomen"
    for i, ((w, h, d), r) in enumerate(zip(sizes, curl)):
        name = TAIL[i]
        m.bone(name, parent, (0, 6, z), (r, 0, 0))
        top = 6 + h / 2
        m.box(name, f"{name}_neck", (-w / 2 + 0.5, 6 - h / 2 + 0.5, z), (w / 2 - 0.5, top - 0.5, z + 0.5), "neck")
        m.box(name, f"{name}_seg", (-w / 2, 6 - h / 2, z + 0.5), (w / 2, top, z + d), "tail")
        for s, x0 in (("l", -w / 2), ("r", w / 2 - 0.5)):
            m.box(name, f"{name}_keel_{s}", (x0, top, z + 0.5), (x0 + 0.5, top + 0.5, z + d - 0.5), "tail")
        parent, z = name, z + d
    m.bone("stinger", parent, (0, 6, z), (curl[-1], 0, 0))
    # telson: a rounded venom bulb (two crossed boxes) and a curved aculeus in two steps
    m.box("stinger", "bulb", (-1.5, 4.5, z + 0.5), (1.5, 7.5, z + 2.5), "bulb")
    m.box("stinger", "bulb_core", (-1, 4, z), (1, 8, z + 3), "bulb")
    m.box("stinger", "barb", (-0.5, 3.5, z + 2), (0.5, 4.5, z + 3.5), "barb")
    m.box("stinger", "barb_tip", (-0.25, 2.5, z + 3), (0.25, 3.5, z + 4), "barb")

    # pedipalps (right side, mirrored below): femur, patella, chela with a bulging hand
    m.bone("arm_r", "body", (3.5, 6, -9), (24, -38, 0))
    m.box("arm_r", "arm_r_upper", (2.75, 5.25, -14), (4.25, 6.75, -9), "limb")
    m.bone("arm_r_lower", "arm_r", (3.5, 6, -14), (-14, 60, 0))
    m.box("arm_r_lower", "arm_r_knee", (2.5, 5, -15), (4.5, 7, -13.5), "limb")
    m.box("arm_r_lower", "arm_r_fore", (2.75, 5, -18), (4.25, 7, -15), "limb")
    m.bone("claw_r", "arm_r_lower", (3.5, 6, -18), (-12, -22, 0))
    m.box("claw_r", "claw_r_palm", (1.5, 4, -22.5), (5.5, 8, -17.5), "palm")
    m.box("claw_r", "claw_r_bulge", (5.5, 4.5, -22), (6, 7.5, -18.5), "palm")
    m.box("claw_r", "claw_r_crown", (2, 8, -22), (5, 8.5, -18.5), "palm")
    m.box("claw_r", "claw_r_fixed", (1.5, 4.5, -25), (2.5, 6.5, -22.5), "finger")
    m.box("claw_r", "claw_r_fixed_tip", (1.75, 4.75, -27.5), (2.25, 6.25, -25), "finger")
    m.box("claw_r", "claw_r_fixed_hook", (2.25, 5, -28), (2.75, 6, -27), "finger")
    m.bone("claw_r_finger", "claw_r", (4.5, 6, -22.5), (0, -8, 0))
    m.box("claw_r_finger", "claw_r_finger", (3.5, 5, -25), (5.5, 7, -22.5), "finger")
    m.box("claw_r_finger", "claw_r_finger_tip", (4, 5.25, -27.5), (5, 6.75, -25), "finger")
    m.box("claw_r_finger", "claw_r_finger_hook", (3.5, 5.5, -28), (4, 6.5, -27), "finger")

    # legs: femur goes out and up, tibia comes down, a thin tarsus touches the ground
    # (angle solved, not guessed)
    for i, (lz, spread) in enumerate(zip(LEG_Z, LEG_SPREAD), 1):
        up, low = f"leg_r{i}", f"leg_r{i}_lower"
        m.bone(up, "root", (4, 5.5, lz), (0, spread, 45))
        m.box(up, f"{up}_femur", (4, 4.75, lz - 0.75), (8.5, 6.25, lz + 0.75), "limb")
        m.bone(low, up, (9, 5.5, lz))
        m.box(low, f"{low}_knee", (8.25, 4.75, lz - 0.75), (9.75, 6.25, lz + 0.75), "limb")
        m.box(low, f"{low}_tibia", (8.5, -2, lz - 0.5), (9.5, 5, lz + 0.5), "leg")
        m.box(low, f"{low}_tarsus", (8.75, -5.5, lz - 0.25), (9.25, -2, lz + 0.25), "leg_tip", tags=("foot",))
        m.plant(low, axis=2, lo=-45, hi=50)   # -45 = tibia vertical; solve on the splayed side

    mapping = {"arm_r": "arm_l", "arm_r_lower": "arm_l_lower", "claw_r": "claw_l", "claw_r_finger": "claw_l_finger"}
    for i in range(1, 5):
        mapping[f"leg_r{i}"] = f"leg_l{i}"
        mapping[f"leg_r{i}_lower"] = f"leg_l{i}_lower"
    m.mirror(mapping, rename=lambda n: n.replace("_r", "_l", 1))

    paint(m)
    animate(m)
    m.mob_json = {
        "name": "Escorpião de Cinzas", "level": 4, "behavior": "melee",
        "texture": f"oldstories:textures/entity/{m.id}.png",
        "size": "medium", "health": 85, "damage": 13, "defense": 6, "speed": 0.26, "follow_range": 16, "xp": 50,
        "coins_min": 2, "coins_max": 5,
        "model": {"geo": f"oldstories:{m.id}", "width": 1.2, "height": 0.9, "walk_anim_speed": 1.8,
                  "attacks": [{"anim": "attack", "max_range": 1.4, "length_ticks": 32, "cooldown_ticks": 24,
                               "turn_speed": 20, "hits": [{"tick": 15, "reach": 0.9}]}]},
    }
    return m


# ==================================================================== texture
# Everything is a position on a dense ramp (v), never a coin flip between keys. Three chains:
# Terra (the crust, primary), Chama (the heat in the seams), Ferro (the ash patches on top).

CRACK_FREQ = 0.30        # Worley cells per model px: shell plates of ~3 px
SEAM_TEXELS = 0.75       # half-width of a crack, in texels (one texel wide and connected at any angle)
PORE_FREQ = 1.1          # porous surface: cells of about one model px (2x2 texels at k=2)


def _base(c, lift=0.0):
    """Shading every crust face shares: face direction, contact shadow at the seams, a little grain,
    darker towards the bottom of the cube, a lit top rim on the sides (reads the box at a distance)."""
    up = float(c["n"][1])
    side = 1 - abs(up)
    top_row = (c["py"] == 0) if c["face"] != "down" else np.zeros_like(c["py"], bool)
    rim = 0.07 * side * top_row
    ao = edge_ao(c, 0.10, 0.75) * (1 - 0.7 * max(up, 0.0))          # tops stay clean, seams underneath
    return face_shade(c, top=0.06, bottom=-0.16) + ao + grain(c, 5, 0.025) + 0.12 * (c["fy"] - 0.5) + rim + lift


def crust(c, base=0.32, ash=1.0, heat=1.0, cracks=True, lift=0.0):
    """Ash crust: shell plates with their own tone, a porous surface (small cells with their own
    tone and a little relief, all within a short stretch of the ramp), thin cracks that are hot in
    places, cold elsewhere and filled with grey ash where they face up. -> list of Paint."""
    wx, wy, wz = c["wx"], c["wy"], c["wz"]
    f1, f2, cid = worley3(wx, wy, wz, CRACK_FREQ, seed=3)
    p1, p2, pid = worley3(wx, wy, wz, PORE_FREQ, seed=17)
    n = fbm3(wx, wy, wz, 0.45, 3, seed=9)
    v = (base + 0.12 * (cid - 0.5) + 0.10 * (n - 0.5)
         + 0.09 * (pid - 0.5) + 0.10 * (0.45 - p1)                       # pores: tone + dome
         + _base(c, lift))
    out = [Paint(v)]
    up = float(c["n"][1])

    if ash > 0 and up > 0.35:
        # ash settles on what faces up: a few soft drifts
        patch = fbm3(wx, wy, wz, 0.32, 3, seed=21)
        m_ash = (patch + 0.25 * (ash - 1) + 0.2 * (up - 0.8)) > 0.63
        av = 0.38 + 0.40 * smoothstep(0.63, 0.8, patch) + grain(c, 6, 0.03)
        out.append(Paint(av, chain="ferro", mask=m_ash))

    if cracks:
        d = seam_distance(c, f2 - f1)
        seam = d < SEAM_TEXELS
        live = noise3(wx, wy, wz, 0.18, seed=12) * heat      # long stretches of the network stay hot
        hot = seam & (live > 0.55) & (up > -0.6)
        cold = seam & ~hot
        if up > 0.35 and ash > 0:                             # cold cracks on top are full of ash
            out.append(Paint(0.55 + grain(c, 7, 0.04), chain="ferro", mask=cold))
        else:
            out.append(Paint(0.04 + 0.05 * np.clip(v, 0, 1), mask=cold))
        out.append(Paint(0.30 + 0.35 * smoothstep(0.55, 0.85, live) + grain(c, 8, 0.03), chain="chama", mask=hot))
    return out


def joint_heat(c, mask, seed=0):
    """The fire showing between two plates: Brasa to Chama along the gap, a little Ouro velho where
    it runs hottest. mask=None: the whole face."""
    live = noise3(c["wx"], c["wy"], c["wz"], 0.35, seed=seed)
    return Paint(0.22 + 0.42 * live + grain(c, seed + 1, 0.04), chain="chama", mask=mask)


def rows_from_back(c, n_px):
    """Texels within n_px model px of the cube's back (+Z) face."""
    return c["fz"] > 1 - n_px / max(c["cube"].size[2], 1e-6) - 1e-6


def paint(m: Model):
    fm = m.face_material

    @fm("carapace")
    def _(c):
        p = crust(c)
        if abs(float(c["n"][1])) < 0.5:          # dark lip under the head shield
            p.append(Paint(0.06, mask=c["fy"] < 0.5 / c["cube"].size[1] + 1e-6))
        return p

    @fm("plate")
    def _(c):
        # segmented armour: heat glows in the gap behind each tergite; the underside (sternites)
        # is paler, softer leather, banded by the same gaps gone cold
        up = float(c["n"][1])
        back = rows_from_back(c, 0.5)
        if up < -0.5:
            v = 0.60 + 0.10 * (fbm3(c["wx"], c["wy"], c["wz"], 0.6, 2, seed=31) - 0.5) + _base(c)
            return [Paint(v), Paint(0.12, mask=back)]
        p = crust(c)
        if abs(float(c["n"][2])) < 0.5:          # sides and top
            belly = (c["fy"] < 0.3) & (abs(up) < 0.5)
            p.append(Paint(0.56 + 0.12 * c["fy"] + grain(c, 32, 0.03), mask=belly))
            p.append(joint_heat(c, back & ~belly, seed=33))
            p.append(Paint(0.10, mask=back & belly))
        return p

    @fm("ridge")
    def _(c):
        return crust(c, base=0.40, ash=1.2, cracks=False)

    @fm("eye")
    def _(c):
        # black glossy eyes with an ember pinpoint in front (not glow: just the colour of an ember)
        front = (float(c["n"][2]) < -0.5) or (float(c["n"][1]) > 0.5)
        pin = (c["px"] == 0) & (c["py"] == 0) if front else np.zeros_like(c["px"], bool)
        return [Paint(0.03), Paint(0.62, chain="chama", mask=pin)]

    @fm("fang")
    def _(c):
        return Paint(0.50 - 0.30 * (1 - c["fy"]) + face_shade(c) + grain(c, 41, 0.03))

    @fm("tail")
    def _(c):
        return crust(c)

    @fm("neck")
    def _(c):
        # the soft joint between two tail segments: the fire shows through it
        return joint_heat(c, None, seed=36)

    @fm("bulb")
    def _(c):
        # venom sac: an oval of dark Bile shows through thinner shell underneath; the rest is crust
        p = crust(c, ash=0.6)
        if c["face"] == "down":
            r = (c["fx"] - 0.5) ** 2 + (c["fz"] - 0.55) ** 2
            f = fbm3(c["wx"], c["wy"], c["wz"], 0.9, 2, seed=44)
            sac = r + 0.08 * (f - 0.5) < 0.09
            p.append(Paint(0.22 + 0.9 * (0.09 - r) + grain(c, 45, 0.03), chain=["0", "E"], mask=sac))
        return p

    @fm("barb")
    def _(c):
        # hardened point: dark at the base, heated to Chama at the tip
        return Paint(0.20 + 0.40 * (1 - c["fy"]) + face_shade(c), chain="chama")

    @fm("limb")
    def _(c):
        p = crust(c, base=0.31, ash=0.8)
        if abs(float(c["n"][2])) < 0.5 and c["cube"].name.endswith("knee"):
            ends = rows_from_back(c, 0.5) | (c["fz"] < 0.5 / c["cube"].size[2])
            p.append(joint_heat(c, ends, seed=38))
        return p

    @fm("leg")
    def _(c):
        # thin shell: plain crust, the knee end dark
        p = crust(c, base=0.30, ash=0.4, heat=0.0)
        p.append(Paint(0.06, mask=c["fy"] > 1 - 0.5 / c["cube"].size[1] - 1e-6))
        return p

    @fm("leg_tip")
    def _(c):
        # tarsus: the last joint keeps an ember, the claw tip is black
        fy = c["fy"]
        v = 0.12 + 0.30 * smoothstep(0.2, 0.75, fy) * (1 - smoothstep(0.8, 1.0, fy)) + grain(c, 51, 0.03)
        return [Paint(v, chain="chama"), Paint(0.04, mask=fy < 0.15)]

    @fm("palm")
    def _(c):
        return crust(c, base=0.34)

    @fm("finger")
    def _(c):
        # fingers: crust that heats towards the hooked tip; a row of pale teeth on the inner edge
        cube = c["cube"]
        tip = cube.name.endswith(("_tip", "_hook"))
        p = crust(c, base=0.30, ash=0.6, heat=0.6)
        if tip:
            fz = c["fz"] if cube.name.endswith("_tip") else np.zeros_like(c["fz"])
            v = 0.12 + 0.26 * (1 - fz) + face_shade(c) + grain(c, 61, 0.03)
            p.append(Paint(v, chain="chama"))
            return p
        cx = (cube.frm[0] + cube.to[0]) / 2
        x0 = math.copysign(3.5, cx)                    # the claw's axis: the gap between the fingers
        d = {"east": 1, "west": -1}.get(c["face"], 0)
        if d * (x0 - cx) > 0:                          # the face looking at the other finger
            teeth = (c["fy"] < 0.5) & (cell_rand(c["wx"], c["wy"], c["wz"], 0.5, 63) > 0.3)
            p.append(Paint(0.70 + grain(c, 64, 0.04), chain="pergaminho", mask=teeth))
        return p


# ==================================================================== animation

def legs(side=None):
    return [f"leg_{s}{i}" for s in (side or "rl") for i in range(1, 5)]


def animate(m: Model):
    idle(m)
    walk(m)
    attack(m)
    hurt(m)


def idle(m):
    L = 2.4
    a = m.anim("idle", L, loop=True)
    w = lambda t: TAU * t / L
    a.add("body", "pos", lambda t: (0, 0.15 * math.sin(w(t)), 0))
    a.add("abdomen", "scale", lambda t: (0.02 * math.sin(w(t)), 0.03 * math.sin(w(t)), 0))
    a.add("abdomen", "rot", lambda t: (0.8 * math.sin(w(t) - 0.6), 0, 0))
    for i, b in enumerate(TAIL):
        a.add(b, "rot", lambda t, i=i: (2.2 * math.sin(w(t) - 0.5 * i), 3.0 * math.sin(w(t) * 0.5 * 2 - 0.4 * i), 0))
    for s, sg in SIDE.items():
        a.add(f"arm_{s}", "rot", lambda t, sg=sg: (2 * math.sin(w(t) + (0 if sg > 0 else 1.3)), 0, 0))
    # pincers snip twice, the right one first (restless, not mirrored)
    for s, sg, t0 in (("r", 1, 0.5), ("l", -1, 1.55)):
        a.keys(f"claw_{s}_finger", "rot", {0: (0, 0, 0), t0: (0, 0, 0), t0 + 0.12: ((0, -26 * sg, 0), "out"),
                                           t0 + 0.22: ((0, 0, 0), "snap"), t0 + 0.32: ((0, -18 * sg, 0), "out"),
                                           t0 + 0.4: ((0, 0, 0), "snap"), L: (0, 0, 0)})
    # one leg taps the sand
    a.keys("leg_r2", "rot", {0: (0, 0, 0), 1.0: (0, 0, 0), 1.12: ((0, 0, 14), "out"), 1.3: ((0, 0, 0), "in"), L: (0, 0, 0)})
    a.keys("leg_l3", "rot", {0: (0, 0, 0), 1.9: (0, 0, 0), 2.0: ((0, 0, -12), "out"), 2.16: ((0, 0, 0), "in"),
                             L: (0, 0, 0)})


def walk(m):
    L = 0.8
    a = m.anim("walk", L, loop=True)
    w = lambda t: TAU * t / L
    # alternating tetrapod gait: r1, l2, r3, l4 together; the other four half a cycle later
    for s, sg in SIDE.items():
        for i in range(1, 5):
            ph = (0 if (i % 2 == 1) == (s == "r") else math.pi) + i * 0.25
            leg = f"leg_{s}{i}"
            a.add(leg, "rot", lambda t, ph=ph, sg=sg: (0, sg * 14 * math.sin(w(t) + ph),
                                                       sg * 14 * max(0.0, math.cos(w(t) + ph)) ** 1.5))
            # stance: the femur's yaw swing lowers the foot a little; lift it back by the same amount
            a.add(f"{leg}_lower", "rot", lambda t, ph=ph, sg=sg: (0, 0, -sg * (8 * max(0.0, math.cos(w(t) + ph))
                                                                            - STANCE_LIFT * math.sin(w(t) + ph) ** 2)))
    a.add("body", "pos", lambda t: (0, 0.25 * math.cos(2 * w(t)), 0))
    a.add("body", "rot", lambda t: (0, 2 * math.sin(w(t)), 1.5 * math.sin(w(t))))
    a.add("abdomen", "rot", lambda t: (0, -2.5 * math.sin(w(t) - 0.5), 0))
    for s, sg in SIDE.items():
        a.add(f"arm_{s}", "rot", lambda t, sg=sg: (2.5 * math.cos(2 * w(t)), sg * 3 * math.sin(w(t)), 0))
    sway = lambda t: np.array([3 * math.cos(2 * w(t)), -5 * math.sin(w(t)), 0])
    follow_through(a, TAIL, sway, stiffness=60, damping=6, gain=1.4, lag=0.04)


def attack(m):
    a = m.anim("attack", 1.5)
    # body rises on its legs and leans back while the tail cocks; then drives forward with the strike
    a.keys("body", "pos", {0: (0, 0, 0), 0.35: ((0, 1.0, 1.0), "inout"), 0.55: ((0, 1.2, 1.3), "inout"),
                           0.6: ((0, 0.2, -1.5), "snap"), 0.85: (0, 0.2, -1.5), 1.2: ((0, 0, 0), "inout")})
    a.keys("root", "pos", {0: (0, 0, 0), 0.55: (0, 0, 0), 0.6: ((0, 0, -2.5), "snap"), 0.85: (0, 0, -2.5),
                           1.5: ((0, 0, 0), "inout")})
    a.keys("body", "rot", {0: (0, 0, 0), 0.35: ((8, 0, 0), "inout"), 0.55: ((10, 0, 0), "inout"),
                           0.6: ((-7, 0, 0), "snap"), 0.85: (-6, 0, 0), 1.2: ((0, 0, 0), "inout")})
    a.keys("abdomen", "rot", {0: (0, 0, 0), 0.55: ((-6, 0, 0), "inout"), 0.6: ((5, 0, 0), "snap"),
                              1.1: ((0, 0, 0), "inout")})
    a.keys("abdomen", "scale", {0: (1, 1, 1), 0.5: ((1.05, 1.06, 0.95), "inout"), 0.6: ((0.97, 0.96, 1.06), "snap"),
                                0.8: ((1, 1, 1), "settle")})
    # tail: cock back (curl tighter), rattle, whip over the head, pull out, settle
    # strike pose solved numerically so the stinger lands just in front of the head (0, 8, -12)
    cock = [12, -8, -8, -10, -10, -20]
    strike = [-80, 20, 20, 30, 30, 30]
    for b, c, s in zip(TAIL, cock, strike):
        a.keys(b, "rot", {0: (0, 0, 0), 0.35: ((c * 0.8, 0, 0), "inout"), 0.55: ((c, 0, 0), "inout"),
                          0.6: ((s, 0, 0), "hit"), 0.72: (s * 0.92, 0, 0), 0.85: ((s * 0.6, 0, 0), "inout"),
                          1.5: ((0, 0, 0), "inout")})
    rattle = lambda t, i: (0, (6 + 2 * i) * math.sin(TAU * 16 * t + i) * (1 if 0.3 <= t <= 0.55 else 0), 0)
    a.add(TAIL, "rot", rattle)
    # pincers spread and open wide, then snap shut on the strike
    for s, sg in SIDE.items():
        a.keys(f"arm_{s}", "rot", {0: (0, 0, 0), 0.35: ((14, -16 * sg, 0), "inout"), 0.55: ((18, -20 * sg, 0), "inout"),
                                   0.6: ((-8, 6 * sg, 0), "snap"), 0.85: (-6, 4 * sg, 0), 1.3: ((0, 0, 0), "inout")})
        a.keys(f"claw_{s}_finger", "rot", {0: (0, 0, 0), 0.3: ((0, -30 * sg, 0), "out"), 0.55: (0, -38 * sg, 0),
                                           0.6: ((0, 0, 0), "snap"), 0.7: (0, -8 * sg, 0), 0.76: (0, 0, 0),
                                           1.5: (0, 0, 0)})
        # the claws stay just off the sand while the body pitches forward on the strike
        a.keys(f"claw_{s}", "rot", {0: (0, 0, 0), 0.55: ((10, 0, 0), "inout"), 0.6: ((-2, 0, 0), "snap"),
                                    1.3: ((0, 0, 0), "inout")})
    # legs brace: they push out while the body rises, the back pair digs in on the strike
    for s, sg in SIDE.items():
        for i in range(1, 5):
            a.keys(f"leg_{s}{i}_lower", "rot", {0: (0, 0, 0), 0.35: ((0, 0, -1.5 * sg), "inout"),
                                                0.6: ((0, 0, 2 * sg), "snap"), 1.2: ((0, 0, 0), "inout")})


def hurt(m):
    a = m.anim("hurt", 0.6)
    a.keys("root", "pos", {0: (0, 0, 0), 0.08: ((0, 0, 2), "hit"), 0.6: ((0, 0, 0), "inout")})
    a.keys("body", "rot", {0: (0, 0, 0), 0.08: ((9, 0, -4), "hit"), 0.25: ((3, 0, 2), "out"), 0.6: ((0, 0, 0), "inout")})
    a.keys("abdomen", "scale", {0: (1, 1, 1), 0.06: ((0.95, 0.95, 1.05), "hit"), 0.3: ((1, 1, 1), "settle")})
    for s, sg in SIDE.items():
        a.keys(f"arm_{s}", "rot", {0: (0, 0, 0), 0.08: ((22, 10 * sg, 0), "hit"), 0.6: ((0, 0, 0), "inout")})
        a.keys(f"claw_{s}_finger", "rot", {0: (0, 0, 0), 0.08: ((0, -20 * sg, 0), "hit"), 0.3: ((0, 0, 0), "out")})
        for i in range(1, 5):
            a.keys(f"leg_{s}{i}", "rot", {0: (0, 0, 0), 0.08: ((0, 0, 10 * sg), "hit"), 0.4: ((0, 0, 0), "inout")})
    flinch = lambda t: np.array([-25 * math.exp(-t * 7) * math.sin(t * 20), 20 * math.exp(-t * 6) * math.sin(t * 16), 0])
    follow_through(a, TAIL, flinch, stiffness=90, damping=7, gain=1.0, lag=0.03)
