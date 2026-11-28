"""Wendigo A3 v3. Validação da forja V3 (docs/FORJA_MOBS_V3.md) sobre o wendigo_a3.

Mesma geometria e mesmas animações de ação do A3 (importadas de wendigo_a3.py, que não muda); o que
muda é o motor:
- Frente 1, cor livre: pele, pelo, osso e sangue em rampas derivadas da casa (Terra, Pergaminho e Corpo
  dessaturadas, como a referência do wendigo-kit); pele e pelo misturados na borda, AO multiplicativo,
  osso sujo com fissuras, filetes de sangue seco na boca e nas mãos. Pelo em fios (strands), não em veio.
- Frente 2, marchas: walk refeita com step_cycle (passada proporcional à perna) e uma marcha run nova
  (corrida de quatro, as mãos tocam o chão), as duas medidas e escritas no JSON (gaits).
- Frente 3, autoria: olhos com eye() (ponto focal), prévias de cabeça e silhueta, avisos.

Lore (GDD 9.1, bestial/espiritual): o Véu/Lume continua só no fundo das órbitas e nas frestas da goela.
As rampas derivadas guardam a base (Terra, Pergaminho, Corpo), então a regra de lore vale igual.
"""
import math

import numpy as np

from forge.core import (Paint, edge_ao, face_shade, grain, fbm3, noise3, worley3, smoothstep, cell_rand,
                        seam_distance, ragged, ramp_color, mix, shade, tint, lab_of, to_rgb, strands, drips,
                        TAU, FK, step_cycle, eye)
from forge.mobs import wendigo_a3 as A3

REF = "../wendigo-kit/wendigo-kit/previews/three_quarter.png"     # relativo a art/


def build(ident="wendigo", name="Wendigo"):
    m = A3.build(ident, name)
    m.color = "free"
    m.face_paints.clear()
    m.reference = REF
    m.body = "biped"
    m.waive = {
        "skull_block": "geometria do A3 reaproveitada de propósito (a validação V3 troca cor e marcha); "
                       "quebrar o crânio em mais peças fica para a próxima versão de forma",
        "thin_front": "geometria do A3 reaproveitada de propósito (forma aprovada pelo usuário); engrossar "
                      "a frente fica para a próxima versão de forma",
    }
    # rampas derivadas: a referência tem croma ~0,02-0,04 (a Terra da casa vai a 0,09)
    m.ramp("pele", "terra", chroma=0.5, hue=-10)            # pele seca, puxada para o malva
    m.ramp("pelo", "terra", chroma=0.45, light=-0.06)       # pelo escuro
    m.ramp("osso_sujo", "pergaminho", chroma=0.55, light=-0.12)
    m.ramp("sangue_seco", "corpo", chroma=0.8, light=-0.12)
    paint(m)
    walk(m)
    run(m)
    m.gait("walk")
    m.gait("run")
    return m


# ==================================================================== texture (OKLab)

FROST = lab_of((70, 72, 92))         # necrose de frio: cinza azulado
BRUISE = lab_of((88, 58, 74))        # manchas arroxeadas
DIRT = lab_of((74, 62, 50))          # terra seca no osso


def _ao(c, strength=0.22, width=0.75):
    """Multiplicative contact shadow + face direction, as a shade() amount."""
    return 1.6 * edge_ao(c, strength / 1.6, width) + face_shade(c, 0.05, -0.20)


def cold(c):
    """0 high on the body, 1 near the ground (hands, shins, feet): frostbite."""
    return 1 - smoothstep(2, 18, c["wy"])


def skin_lab(c, base=0.52):
    """Dried skin stretched over bone: mottled tone (tint between bruise and dry), streaks along the
    limb, wrinkles at the joints, frostbite towards the ground; AO multiplies."""
    X, Y, Z = c["X"], c["Y"], c["Z"]
    wx, wy, wz = c["wx"], c["wy"], c["wz"]
    mott = fbm3(wx, wy, wz, 0.32, 3, seed=1)
    stretch = noise3(X, Y, Z, (2.2, 0.18, 2.2), seed=2)
    fine = noise3(X, Y, Z, (3.5, 0.6, 3.5), seed=4)
    size = max(c["cube"].size[1], 1e-6)
    end = np.minimum(c["fy"], 1 - c["fy"]) * size
    wrinkle = np.sin(Y * 5.5 + 2 * noise3(X, Y, Z, 0.8, seed=5)) * (1 - smoothstep(0.0, 1.6, end))
    speck = cell_rand(wx, wy, wz, 0.5, 9)
    v = (base + 0.12 * (mott - 0.5) + 0.10 * (stretch - 0.5) + 0.08 * (fine - 0.5) - 0.05 * wrinkle
         + grain(c, 3, 0.03) - 0.10 * (speck < 0.06) + 0.06 * (speck > 0.96))
    col = ramp_color(c, "pele", v)
    blot = fbm3(wx, wy, wz, 0.22, 2, seed=7)
    col = tint(col, BRUISE, 0.55 * smoothstep(0.55, 0.75, blot))
    cd = cold(c)
    f1, f2, cid = worley3(wx, wy, wz, 0.5, seed=6)
    col = tint(col, FROST, 0.35 * cd + 0.3 * (cid < 0.2) * cd)
    col = shade(col, -0.16 * cd - 0.10 * (cid < 0.18) * cd + _ao(c))
    return col


def fur_lab(c, along=1, base=0.36, hang=True, length=2.5, seed=11):
    """Strands, not grain: each strand its own tone and length, dark gaps between them, lighter tips.
    On the faces that look down the strand axis, the strands lie across them (along local Z or Y) instead
    of showing their cut ends as cells."""
    face_axis = {"north": 2, "south": 2, "east": 0, "west": 0, "up": 1, "down": 1}[c["face"]]
    if face_axis == along:
        along = 2 if along != 2 else 1
    s = strands(c, axis=along, freq=1.1, length=length, length_var=0.6, seed=seed, hang=hang)
    v = base + 0.22 * (s["tone"] - 0.5) + 0.12 * s["tip"] - 0.18 * s["gap"] + grain(c, seed + 1, 0.015)
    col = ramp_color(c, "pelo", v)
    # rare pale guard hairs (the kit's specks), and frost at the tips near the ground
    pale = (s["id"] > 0.965) & (s["tip"] > 0.3)
    col = mix(col, ramp_color(c, "osso_sujo", 0.55), 0.6 * pale)
    col = tint(col, FROST, 0.25 * cold(c) * s["tip"])
    return shade(col, 0.8 * _ao(c, 0.12, 0.5))


def bone_lab(c, base=0.72, dirt=1.0):
    """Dirty bone: plates (Worley) with their own tone, dirt in the hollows, thin dark cracks."""
    wx, wy, wz = c["wx"], c["wy"], c["wz"]
    f1, f2, cid = worley3(wx, wy, wz, 0.45, seed=21)
    n = fbm3(wx, wy, wz, 0.5, 3, seed=22)
    v = base + 0.10 * (n - 0.5) + 0.05 * (cid - 0.5) + grain(c, 23, 0.02)
    col = ramp_color(c, "osso_sujo", v)
    if dirt:
        d = fbm3(wx, wy, wz, 0.45, 3, seed=25)
        col = tint(col, DIRT, dirt * 0.8 * smoothstep(0.52, 0.72, d), light=0.6)
    d = seam_distance(c, f2 - f1)
    crack = (d < 0.6) & (noise3(wx, wy, wz, 0.35, seed=24) > 0.55)
    col = shade(col, -0.45 * crack + _ao(c, 0.25, 0.75))
    return col


def blood_lab(c, v=0.55, seed=0):
    n = noise3(c["wx"], c["wy"], c["wz"], 1.3, seed)
    return ramp_color(c, "sangue_seco", v + 0.18 * (n - 0.5) + grain(c, seed + 1, 0.03))


def rgb(col):
    return to_rgb(col)


def eye_centres(m):
    """World rest position of each eye: the middle of the outer face of the orbit box, half a pixel in."""
    fk = FK(m)
    M = fk.mat(fk.chain("head"), {})
    out = {}
    for s, sg in (("r", 1), ("l", -1)):
        c = next(c for c in m.cubes if c.name == f"head:orbit_{s}")
        x = (c.to[0] if sg > 0 else c.frm[0]) - sg * 0.5
        p = np.array([x, (c.frm[1] + c.to[1]) / 2, (c.frm[2] + c.to[2]) / 2, 1.0])
        out[s] = (M @ p)[:3]
    return out


def paint(m):
    fm = m.face_material
    EYES = eye_centres(m)

    def eyes(c, around):
        """Both eyes as 3D fields: the dark of the orbit also shades the bone around it."""
        return [eye(c, EYES[s], radius=1.8, depth=0.9, pupil=0.75, color="w", around=around) for s in "rl"]

    def skin_mat(base, blood=0.0):
        def fn(c):
            col = skin_lab(c, base)
            out = [Paint(rgb=rgb(col))]
            if blood:
                # soaked from the claws up: solid near the tips, broken streaks above
                fy = c["fy"]
                src = noise3(c["X"], c["Y"] * 0.4, c["Z"], (1.8, 0.4, 1.8), seed=41) > 0.62 - 0.25 * blood * (1 - fy)
                wet = drips(c, src, length=1.5, seed=42, density=0.7) & (fy < 0.55 + 0.4 * blood)
                out.append(Paint(rgb=rgb(shade(blood_lab(c, 0.5, 43), _ao(c))), mask=wet))
            return out
        return fn

    fm("skin")(skin_mat(0.52))
    fm("skin_leg")(skin_mat(0.42))
    fm("skin_hand")(skin_mat(0.42, blood=1.0))
    fm("skin_finger")(skin_mat(0.38, blood=1.4))

    @fm("flesh")
    def _(c):
        return Paint(rgb=rgb(shade(skin_lab(c, 0.32), -0.15)))

    @fm("sinew")
    def _(c):
        n = noise3(c["X"], c["Y"], c["Z"], (3.0, 0.25, 3.0), seed=51)
        col = ramp_color(c, "pele", 0.50 + 0.14 * (n - 0.5))
        col = tint(col, BRUISE, 0.3)
        return Paint(rgb=rgb(shade(col, _ao(c, 0.15, 0.5) - 0.3 * cold(c))))

    def hide(coord, thr, along=1):
        def fn(c):
            # fur over skin: the border is cut by the strands themselves (each strand its own length)
            s = strands(c, axis=along, freq=1.1, length=1.5, length_var=0.8, seed=61)
            fur = ragged(c, c[coord] + 0.25 * (s["tone"] - 0.5), thr, seed=61, roughness=0.12, freq=1.6)
            skin = skin_lab(c, 0.50)
            near = smoothstep(0.0, 0.25, thr - c[coord])          # skin darkens under the fur's edge
            return [Paint(rgb=rgb(shade(skin, -0.25 * near))), Paint(rgb=rgb(fur_lab(c, along)), mask=fur)]
        return fn

    @fm("fur_box")
    def _(c):
        return Paint(rgb=rgb(fur_lab(c, 1, base=0.30)))
    fm("hide_neck")(hide("fz", 0.55))
    fm("hide_arm")(hide("fy", 0.35))
    fm("hide_thigh")(hide("fy", 0.8))

    @fm("bone")
    def _(c):
        return Paint(rgb=rgb(bone_lab(c, 0.68)))

    @fm("bone_skin")
    def _(c):
        # bone pushing through taut skin: shiny worn skin, bone where it split
        n = fbm3(c["wx"], c["wy"], c["wz"], 0.9, 2, seed=28)
        skin = shade(skin_lab(c, 0.60), 0.08 * (float(c["n"][1]) > 0.3))
        split = (n > 0.60) & (c["edge"] >= 1)
        return [Paint(rgb=rgb(skin)), Paint(rgb=rgb(bone_lab(c, 0.62, 0.6)), mask=split)]

    @fm("rib")
    def _(c):
        return Paint(rgb=rgb(bone_lab(c, 0.74, 0.5)))

    @fm("skull")
    def _(c):
        col = bone_lab(c, 0.78, 0.6)
        out = [Paint(rgb=rgb(col))]
        name, bone = c["cube"].name, c["cube"].bone
        if bone == "head":
            out += eyes(c, col)
        # dried blood around the mouth: soaked lower muzzle and jaw, running down
        if bone == "jaw" or "muzzle" in name or "premax" in name or "face" in name:
            low = c["fy"] < (0.6 if bone != "jaw" else 1.1)
            streak = noise3(c["X"], c["Y"] * 0.3, c["Z"], (2.0, 0.5, 1.2), seed=71) > 0.58
            src = low & streak
            if bone != "jaw":
                src = src & (c["fy"] < 0.35)
            wet = drips(c, src, length=1.5, seed=72, density=0.8)
            out.append(Paint(rgb=rgb(shade(blood_lab(c, 0.48, 73), _ao(c))), mask=wet))
        return out

    @fm("socket")
    def _(c):
        # the orbit: black, with the eye (a Lume pupil with a halo and a catch light) as the focal point
        return [Paint(0.0, chain="veu")] + eyes(c, None)

    @fm("maw")
    def _(c):
        slit = (noise3(c["X"], c["Y"], c["Z"], (0.4, 0.4, 2.2), seed=81) > 0.72) & (c["py"] % 2 == 0)
        return [Paint(0.04, chain="veu"), Paint(0.55, chain="veu", mask=slit)]

    @fm("tongue")
    def _(c):
        return Paint(rgb=rgb(shade(blood_lab(c, 0.62 + 0.15 * c["fz"], 91), -0.1)))

    @fm("tooth")
    def _(c):
        root = c["fy"] if c["cube"].bone != "jaw" else 1 - c["fy"]
        col = ramp_color(c, "osso_sujo", 0.70 + 0.22 * (1 - root) + grain(c, 92, 0.02))
        col = tint(col, DIRT, 0.5 * root)
        return [Paint(rgb=rgb(shade(col, face_shade(c, 0.04, -0.1)))),
                Paint(rgb=rgb(blood_lab(c, 0.4, 93)), mask=root > 0.75)]

    @fm("ear")
    def _(c):
        d = 1 - c["fy"]
        edge = np.minimum(c["fz"], 1 - c["fz"])
        a = ragged(c, edge * 2.2 - d * 0.6, 0.05, seed=95, roughness=0.3, freq=1.8)
        col = skin_lab(c, 0.40 - 0.10 * d)
        col = tint(col, BRUISE, 0.4 * d)
        return Paint(rgb=rgb(col), alpha=a.astype(float))

    ANT_T = {"antler_r1": (0.0, 0.3), "antler_r2": (0.3, 0.55), "antler_r3": (0.55, 0.8), "antler_r4": (0.8, 1.0)}

    @fm("antler")
    def _(c):
        b = c["cube"].bone.replace("_l", "_r")
        if b.startswith("tine"):
            t0 = {"brow": 0.15, "bez": 0.45, "trez": 0.7, "inner": 0.75, "back": 0.5}[b.split("_")[-1]]
            t1 = 1.0
        else:
            t0, t1 = ANT_T.get(b, (0.5, 1.0))
        t = t0 + (t1 - t0) * c["fy"]
        groove = noise3(c["X"], c["Y"], c["Z"], (3.0, 0.22, 3.0), seed=101)
        # velvet-dark at the burr, bleached at the tips; grooves along the beam
        v = 0.42 + 0.40 * t + 0.10 * (groove - 0.5) + grain(c, 102, 0.02)
        col = ramp_color(c, "osso_sujo", v)
        col = tint(col, DIRT, 0.7 * (1 - t), light=0.5)
        if c["cube"].name.endswith("burr"):
            col = ramp_color(c, "pelo", 0.35 + 0.2 * cell_rand(c["wx"], c["wy"], c["wz"], 0.5, 103))
        return Paint(rgb=rgb(shade(col, _ao(c, 0.18, 0.5))))

    @fm("claw")
    def _(c):
        tip = c["fy"] if c["cube"].bone.startswith(("foot", "hock")) else 1 - c["fy"]
        col = ramp_color(c, "pelo", 0.05 + 0.25 * (1 - tip) + grain(c, 111, 0.02))
        col = shade(col, 0.25 * (float(c["n"][1]) > 0.5))
        return Paint(rgb=rgb(col))

    def card(hang, length, seed, along_z=None):
        def fn(c):
            if along_z is None:
                d = (1 - c["fy"]) if hang else c["fy"]          # 0 at the root, 1 at the tip
            else:
                z0, z1 = (c["cube"].to[2], c["cube"].frm[2]) if along_z == "down" else (c["cube"].frm[2], c["cube"].to[2])
                d = (c["Z"] - z0) / (z1 - z0)
            # a strand per texel column: own length and tone; tips thin out
            if along_z is None:
                colr = cell_rand(c["X"], c["Y"] * 0, c["Z"], 0.5, seed)
                n = noise3(c["X"], c["Y"], c["Z"], (2.2, 0.25, 2.2), seed + 1)
            else:
                colr = cell_rand(c["X"] * 0, c["Y"], c["Z"] * 0, 0.5, seed)
                n = noise3(c["X"], c["Y"], c["Z"], (0.0, 2.2, 0.0), seed + 1)
            ln = length[0] + (length[1] - length[0]) * (0.55 * n + 0.45 * colr)
            a = (d < ln).astype(float)
            v = 0.20 + 0.16 * d + 0.22 * (colr - 0.5) + 0.10 * (n - 0.5) + grain(c, seed + 2, 0.015)
            col = ramp_color(c, "pelo", v)
            col = shade(col, -0.25 * (1 - d))
            col = tint(col, FROST, 0.3 * cold(c) * d)
            return Paint(rgb=rgb(col), alpha=a)
        return fn

    fm("fur_card")(card(True, (0.35, 1.0), 121))
    fm("fur_crest")(card(False, (0.25, 1.0), 141))
    fm("fur_card_neck")(card(None, (0.35, 1.0), 131, along_z="down"))
    fm("fur_crest_neck")(card(None, (0.25, 1.0), 151, along_z="up"))


# ==================================================================== locomotion (Frente 2)
# The walk is rebuilt with the engine's step_cycle (feet glued to the ground while they slide back at
# the body's speed) and a new quadrupedal run: the wendigo drops onto its knuckles and bounds.

LEG = ["thigh", "shin", "hock", "foot"]
ARM = ["arm", "forearm", "hand"]
WALK = dict(L=1.0, stride=28.0, lift=4.0, stance=0.62)          # 1.75 blocks per cycle
RUN = dict(L=0.7, stride=44.0, lift=5.0, stance=0.38)           # 2.75 blocks per cycle


def legs(phases, **kw):
    return [dict(chain=[f"{b}_{s}" for b in LEG], phase=ph, **kw) for s, ph in phases.items()]


def walk(m):
    """Stalking digitigrade walk, longer stride and quicker than the A3 (the A3 promised 0.7 blocks per
    1.6 s and slid): the hips bob and roll over the stance leg, the trunk counter-twists, the arms swing
    late and loose, the head stays level on the prey. Feet by step_cycle: toes only a little down in the
    swing, so the claws clear the ground."""
    L, S, H, ST = WALK["L"], WALK["stride"], WALK["lift"], WALK["stance"]
    a = m.anim("walk", L, loop=True)
    A3.breathe(a, 2.0, 0.6)
    w = lambda t, k=1, p=0.0: math.sin(TAU * (k * t / L) + p)
    c2 = lambda t, p=0.0: math.cos(TAU * 2 * t / L - p)
    # right foot contact at t=0, left at L/2. Hips lowest just after each contact, a little lower overall
    # (a longer stride needs the reach)
    a.add("hips", "pos", lambda t: (0.6 * w(t, 1, math.pi / 2), -1.3 + 0.6 * c2(t, 0.9), 0))
    a.add("pelvis", "rot", lambda t: (0, -4 * w(t, 1, math.pi / 2), 0))
    a.add("spine_low", "rot", lambda t: (0, 6 * w(t, 1, math.pi / 2), 3 * w(t, 1, math.pi / 2)))
    a.add("chest", "rot", lambda t: (-2 * c2(t, 1.3), 0, 0))
    a.add("neck_1", "rot", lambda t: (2 * c2(t, 1.0), -4 * w(t, 1, math.pi / 2), 0))
    a.add("head", "rot", lambda t: (1.5 * c2(t, 0.6), -2 * w(t, 1, math.pi / 2 - 0.4), 0))
    for s, ph in (("r", math.pi), ("l", 0.0)):
        a.add(f"arm_{s}", "rot", lambda t, ph=ph: (16 * w(t, 1, ph + math.pi / 2), 0, 0))
        a.add(f"forearm_{s}", "rot", lambda t, ph=ph: (10 + 10 * w(t, 1, ph + math.pi / 2 - 0.9), 0, 0))
        a.add(f"hand_{s}", "rot", lambda t, ph=ph: (8 * w(t, 1, ph + math.pi / 2 - 1.5), 0, 0))
        a.add([f"{f}_{s}{j}" for f in A3.FINGERS for j in (1, 2, 3)], "rot",
              lambda t, ph=ph: (6 + 8 * w(t, 1, ph + math.pi / 2 - 2.0), 0, 0))
    a.add("jaw", "rot", lambda t: (-3 - 2 * c2(t), 0, 0))
    A3.secondary(a, 1.3)
    step_cycle(a, legs({"r": 0.0, "l": 0.5}), stride=S, lift=H, stance=ST, toe_pitch=-8)


def run(m):
    """Quadrupedal bound: the trunk drops forward, the hands fold into fists and the wendigo runs on its
    knuckles. Hind feet land together (a little apart), then the fists: a bound with a flight phase. The
    spine flexes and extends with the bound, the neck stays level, the jaw hangs open."""
    L, S, H, ST = RUN["L"], RUN["stride"], RUN["lift"], RUN["stance"]
    a = m.anim("run", L, loop=True)
    w = lambda t, p=0.0: math.sin(TAU * t / L + p)
    # base pose: lower, trunk pitched down onto the arms
    flex = lambda t: math.sin(TAU * t / L - 0.6)            # + = spine gathered (hind legs under), - = stretched
    a.add("hips", "pos", lambda t: (0, -4.0 + 1.2 * math.cos(TAU * 2 * t / L - 0.4), 0.6 * flex(t)))
    a.add("pelvis", "rot", lambda t: (-6 + 6 * flex(t), 0, 0))
    a.add("spine_low", "rot", lambda t: (-8 + 5 * flex(t), 0, 0))
    a.add("spine_mid", "rot", lambda t: (-8 + 5 * flex(t), 0, 0))
    a.add("chest", "rot", lambda t: (-10 + 4 * flex(t), 0, 0))
    # the head keeps level: undo the trunk pitch (gaze), then a little bob
    a.add("neck_1", "rot", lambda t: (14 - 6 * flex(t), 0, 0))
    a.add("neck_2", "rot", lambda t: (8, 0, 0))
    a.add("head", "rot", lambda t: (10 + 3 * math.cos(TAU * 2 * t / L), 0, 0))
    a.add("jaw", "rot", lambda t: (-14 - 6 * math.cos(TAU * 2 * t / L - 0.5), 0, 0))
    # fists: fingers curled under the palm (knuckle walk), thumb tucked
    for s in "rl":
        a.add([f"{f}_{s}1" for f in A3.FINGERS], "rot", lambda t: (55, 0, 0))
        a.add([f"{f}_{s}2" for f in A3.FINGERS], "rot", lambda t: (80, 0, 0))
        a.add([f"{f}_{s}3" for f in A3.FINGERS], "rot", lambda t: (70, 0, 0))
        a.add(f"thumb_{s}1", "rot", lambda t: (40, 0, 0))
        a.add(f"arm_{s}", "rot", lambda t: (-10, 0, 0))
        a.add(f"forearm_{s}", "rot", lambda t: (20, 0, 0))
    A3.secondary(a, 1.6)
    fk = FK(m)
    hind = legs({"r": 0.0, "l": 0.08}, toe_pitch=-10)
    fore = []
    for s, ph in (("r", 0.5), ("l", 0.58)):
        knuckle = np.array(m.bones[f"hand_{s}"].pivot) + np.array([0.0, -4.0, 0.0])
        base = fk.mat(fk.chain(f"hand_{s}"), {}) @ np.r_[knuckle, 1]
        # neutral stance point of the fist: under the shoulder, a little forward, on the ground
        fore.append(dict(chain=[f"{b}_{s}" for b in ARM], phase=ph, end=knuckle,
                         base=(base[0], FIST_GROUND, base[2] - 6.0), pitch=None,
                         dofs=[(f"arm_{s}", "rot", 0), (f"arm_{s}", "rot", 2), (f"forearm_{s}", "rot", 0),
                               (f"hand_{s}", "rot", 0)]))
    step_cycle(a, hind + fore, stride=S, lift=H, stance=ST)


# height of the knuckle point above the ground when the curled fist rests on it (solved with the
# renderer: the folded middle phalanges are the lowest point)
FIST_GROUND = 2.5
