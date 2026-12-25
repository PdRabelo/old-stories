"""Escorpião de Cinzas v3. Validação da forja V3 (docs/FORJA_MOBS_V3.md) sobre o ash_scorpion.

Mesma geometria e mesmas animações de ação do ash_scorpion (que não muda); walk refeita com
step_cycle em 8 patas, tetrápode duplo (Frente 2). Pintura da Frente 1, cor livre:
- Quitina: crosta de cinza escura (rampa derivada da Terra, menos croma) com placas de tom próprio,
  poros, e um REFLEXO nas bordas das placas (a quina de cima de cada placa clareia e esfria, como casca
  envernizada), que separa as placas à distância sem desenhar contorno.
- Juntas quentes com gradiente contínuo: o calor é mais forte no fundo da junta e esfria para as bordas
  (Brasa -> Chama -> Ouro velho), em vez de dois ou três degraus.
- Cinza (Ferro) assentada no que olha para cima, com borda mole.
"""
import math

import numpy as np

from forge.core import (Paint, edge_ao, face_shade, grain, fbm3, noise3, worley3, smoothstep, cell_rand,
                        seam_distance, ramp_color, mix, shade, tint, lab_of, to_rgb, TAU, follow_through,
                        step_cycle)
from forge.mobs.exemplos import ash_scorpion_base as S

CRACK_FREQ = 0.30
SEAM_TEXELS = 0.75
PORE_FREQ = 1.1
SHEEN = lab_of((150, 150, 160))      # reflexo frio nas quinas


def build(ident="ash_scorpion", name="Escorpião de Cinzas"):
    m = S.build()
    m.id = ident
    m.mob_json["name"] = name
    m.mob_json["texture"] = f"oldstories:textures/entity/{ident}.png"
    m.mob_json["model"]["geo"] = f"oldstories:{ident}"
    m.color = "free"
    m.face_paints.clear()
    m.body = "multileg"
    m.ramp("quitina", "terra", chroma=0.7, light=-0.03)
    m.ramp("cinza", "ferro", chroma=0.45, light=0.04, warm=0.1)
    sounds(m)
    paint(m)
    walk(m)
    m.gait("walk")
    return m


def sounds(m):
    """A voz (receita `forge/sound/receitas/ash_scorpion.py`). A ferroada: chocalho no começo, o chicote no tick 13 (toca
    sempre, até esquivada) e o ferrão só no acerto (tick 15)."""
    snd = lambda name, volume=1.0, pitch=1.0, jitter=0.05: {"sound": f"oldstories:fx.mob_ash_scorpion_{name}",
                                                            "volume": volume, "pitch": pitch, "pitch_jitter": jitter}
    m.mob_json["sounds"] = {"ambient": snd("ambient", 0.7), "ambient_interval_ticks": 180,
                            "hurt": snd("hurt", 0.9), "death": snd("death", 1.0)}
    attack = m.mob_json["model"]["attacks"][0]
    attack["sound"] = snd("sting_warn", 0.9, 1.0, 0.03)
    attack["sounds"] = [dict(snd("sting_swing", 1.0), tick=13)]
    attack["hits"][0]["sound"] = snd("sting_hit", 1.0)


def _ao(c, strength=0.22, width=0.75):
    up = float(c["n"][1])
    return 1.6 * edge_ao(c, strength / 1.6, width) * (1 - 0.7 * max(up, 0.0)) + face_shade(c, 0.06, -0.20)


def heat(c, t):
    return ramp_color(c, "chama", 0.22 + 0.62 * np.clip(t, 0, 1))


def sheen(c):
    """0..1: the upper rim of each plate catches the light (top rows of side faces, the border of the
    faces that look up)."""
    up = float(c["n"][1])
    k = c["k"]
    if up > 0.5:
        e = (c["edge"] + 0.5) / k
        return (1 - smoothstep(0.0, 0.9, e)) * 0.8
    if up < -0.3 or c["face"] == "down":
        return np.zeros((c["h"], c["w"]))
    row = (c["py"] + 0.5) / k
    return (1 - smoothstep(0.0, 0.8, row)) * (1 - abs(up))


def chitin(c, base=0.42, ash=1.0, hot=1.0, cracks=True):
    """-> (rgb). Plates of their own tone, porous, glossy rim, thin cracks hot in places, ash on top."""
    wx, wy, wz = c["wx"], c["wy"], c["wz"]
    f1, f2, cid = worley3(wx, wy, wz, CRACK_FREQ, seed=3)
    p1, p2, pid = worley3(wx, wy, wz, PORE_FREQ, seed=17)
    n = fbm3(wx, wy, wz, 0.45, 3, seed=9)
    v = (base + 0.14 * (cid - 0.5) + 0.08 * (n - 0.5) + 0.08 * (pid - 0.5) + 0.10 * (0.45 - p1)
         + grain(c, 5, 0.025) + 0.10 * (c["fy"] - 0.5))
    col = ramp_color(c, "quitina", v)
    up = float(c["n"][1])
    if ash > 0 and up > 0.35:
        patch = fbm3(wx, wy, wz, 0.32, 3, seed=21)
        a = smoothstep(0.55, 0.72, patch + 0.25 * (ash - 1) + 0.2 * (up - 0.8)) * min(ash, 1.0)
        col = mix(col, ramp_color(c, "cinza", 0.5 + 0.3 * (patch - 0.5) + grain(c, 6, 0.03)), a)
    s = sheen(c)
    col = tint(col, SHEEN, 0.35 * s, light=0.0)
    col = shade(col, 0.45 * s + _ao(c))
    if cracks:
        d = seam_distance(c, f2 - f1)
        seam = d < SEAM_TEXELS
        live = noise3(wx, wy, wz, 0.18, seed=12) * hot
        h = smoothstep(0.5, 0.8, live) * (up > -0.6)
        fire = heat(c, 0.2 + 0.6 * h)
        dark = shade(col, -0.65)
        col = np.where(seam[..., None], np.where((h > 0.05)[..., None], fire, dark), col)
    return col


def joint(c, depth, seed=0):
    """depth 0..1 (1 = the bottom of the joint): the heat is strongest deep in the gap."""
    live = noise3(c["wx"], c["wy"], c["wz"], 0.35, seed=seed)
    t = (0.15 + 0.85 * np.clip(depth, 0, 1)) * (0.6 + 0.4 * live) + grain(c, seed + 1, 0.03)
    return heat(c, t)


def rows_from_back(c, n_px):
    return c["fz"] > 1 - n_px / max(c["cube"].size[2], 1e-6) - 1e-6


def back_depth(c, n_px):
    """0 at n_px from the back face, 1 at the back face (the joint behind a tergite)."""
    size = max(c["cube"].size[2], 1e-6)
    return np.clip((c["fz"] - (1 - n_px / size)) / (n_px / size), 0, 1)


def P(col, mask=None, glow=None):
    return Paint(rgb=to_rgb(col), mask=mask, glow=glow)


def paint(m):
    fm = m.face_material

    @fm("carapace")
    def _(c):
        out = [P(chitin(c))]
        if abs(float(c["n"][1])) < 0.5:
            out.append(P(ramp_color(c, "quitina", 0.10), mask=c["fy"] < 0.5 / c["cube"].size[1] + 1e-6))
        return out

    @fm("plate")
    def _(c):
        up = float(c["n"][1])
        back = rows_from_back(c, 0.5)
        if up < -0.5:      # sternites: paler soft leather, banded by the cold gaps
            v = 0.62 + 0.10 * (fbm3(c["wx"], c["wy"], c["wz"], 0.6, 2, seed=31) - 0.5)
            col = shade(ramp_color(c, "quitina", v), _ao(c))
            return [P(col), P(ramp_color(c, "quitina", 0.14), mask=back)]
        out = [P(chitin(c))]
        if abs(float(c["n"][2])) < 0.5:
            belly = (c["fy"] < 0.3) & (abs(up) < 0.5)
            out.append(P(shade(ramp_color(c, "quitina", 0.58 + 0.12 * c["fy"] + grain(c, 32, 0.03)), _ao(c)),
                         mask=belly))
            out.append(P(joint(c, back_depth(c, 0.5), 33), mask=back & ~belly))
            out.append(P(ramp_color(c, "quitina", 0.12), mask=back & belly))
        return out

    @fm("ridge")
    def _(c):
        return P(chitin(c, base=0.50, ash=1.2, cracks=False))

    @fm("eye")
    def _(c):
        front = (float(c["n"][2]) < -0.5) or (float(c["n"][1]) > 0.5)
        pin = (c["px"] == 0) & (c["py"] == 0) if front else np.zeros_like(c["px"], bool)
        base = ramp_color(c, "quitina", 0.04 + 0.08 * (c["py"] == 0))
        return [P(base), P(heat(c, 0.75), mask=pin)]

    @fm("fang")
    def _(c):
        v = 0.55 - 0.35 * (1 - c["fy"]) + grain(c, 41, 0.03)
        return P(shade(ramp_color(c, "quitina", v), 0.4 * sheen(c) + face_shade(c)))

    @fm("tail")
    def _(c):
        return P(chitin(c))

    @fm("neck")
    def _(c):
        # the soft joint between two tail segments: deepest in the middle of its width
        across = 1 - 2 * np.abs(c["fx"] - 0.5) if c["face"] in ("up", "down", "north", "south") \
            else 1 - 2 * np.abs(c["fy"] - 0.5)
        return P(joint(c, 0.5 + 0.5 * across, 36))

    @fm("bulb")
    def _(c):
        out = [P(chitin(c, ash=0.6))]
        if c["face"] == "down":
            r = (c["fx"] - 0.5) ** 2 + (c["fz"] - 0.55) ** 2
            f = fbm3(c["wx"], c["wy"], c["wz"], 0.9, 2, seed=44)
            sac = r + 0.08 * (f - 0.5) < 0.09
            out.append(Paint(0.22 + 0.9 * (0.09 - r) + grain(c, 45, 0.03), chain=["0", "E"], mask=sac))
        return out

    @fm("barb")
    def _(c):
        t = 0.15 + 0.6 * (1 - c["fy"])
        return P(shade(heat(c, t), face_shade(c) + 0.3 * sheen(c)))

    @fm("limb")
    def _(c):
        out = [P(chitin(c, base=0.40, ash=0.8))]
        if abs(float(c["n"][2])) < 0.5 and c["cube"].name.endswith("knee"):
            size = max(c["cube"].size[2], 1e-6)
            fz = c["fz"]
            end = np.maximum(back_depth(c, 0.5), np.clip(1 - fz / (0.5 / size), 0, 1))
            ends = rows_from_back(c, 0.5) | (fz < 0.5 / size)
            out.append(P(joint(c, end, 38), mask=ends))
        return out

    @fm("leg")
    def _(c):
        out = [P(chitin(c, base=0.38, ash=0.4, hot=0.0))]
        out.append(P(ramp_color(c, "quitina", 0.08), mask=c["fy"] > 1 - 0.5 / c["cube"].size[1] - 1e-6))
        return out

    @fm("leg_tip")
    def _(c):
        fy = c["fy"]
        t = 0.6 * smoothstep(0.2, 0.75, fy) * (1 - smoothstep(0.8, 1.0, fy))
        return [P(heat(c, t)), P(ramp_color(c, "quitina", 0.05), mask=fy < 0.15)]

    @fm("palm")
    def _(c):
        return P(chitin(c, base=0.44))

    @fm("finger")
    def _(c):
        cube = c["cube"]
        tip = cube.name.endswith(("_tip", "_hook"))
        col = chitin(c, base=0.40, ash=0.6, hot=0.6)
        if tip:
            fz = c["fz"] if cube.name.endswith("_tip") else np.zeros_like(c["fz"])
            return P(shade(heat(c, 0.1 + 0.45 * (1 - fz)), face_shade(c) + 0.3 * sheen(c)))
        out = [P(col)]
        cx = (cube.frm[0] + cube.to[0]) / 2
        x0 = math.copysign(3.5, cx)
        d = {"east": 1, "west": -1}.get(c["face"], 0)
        if d * (x0 - cx) > 0:
            teeth = (c["fy"] < 0.5) & (cell_rand(c["wx"], c["wy"], c["wz"], 0.5, 63) > 0.3)
            out.append(Paint(0.70 + grain(c, 64, 0.04), chain="pergaminho", mask=teeth))
        return out


# ==================================================================== locomotion (Frente 2)
# Alternating tetrapod (r1, l2, r3, l4 together, the other four half a cycle later), feet glued to the
# ground by the IK: each leg swings its femur (yaw) and lifts it (roll), the tibia folds (knee). The end
# point is the tip of the tarsus.

WALK = dict(L=0.42, stride=15.0, lift=1.6, stance=0.55)      # 0.94 blocks per cycle


def walk(m):
    L, SD, H, ST = WALK["L"], WALK["stride"], WALK["lift"], WALK["stance"]
    a = m.anim("walk", L, loop=True)
    w = lambda t, p=0.0: math.sin(TAU * t / L + p)
    a.add("body", "pos", lambda t: (0, 0.2 * math.cos(TAU * 2 * t / L), 0))
    a.add("body", "rot", lambda t: (0, 2 * w(t), 1.2 * w(t)))
    a.add("abdomen", "rot", lambda t: (0, -2.5 * w(t, -0.5), 0))
    for s, sg in S.SIDE.items():
        a.add(f"arm_{s}", "rot", lambda t, sg=sg: (2.5 * math.cos(TAU * 2 * t / L), sg * 3 * w(t), 0))
    sway = lambda t: np.array([3 * math.cos(TAU * 2 * t / L), -5 * w(t), 0])
    follow_through(a, S.TAIL, sway, stiffness=60, damping=6, gain=1.4, lag=0.04)
    legs = []
    for s, sg in S.SIDE.items():
        for i, lz in enumerate(S.LEG_Z, 1):
            group = 0.0 if (i % 2 == 1) == (s == "r") else 0.5
            # a small ripple from the back legs forward inside each group reads less mechanical
            ph = (group + 0.04 * (4 - i)) % 1.0
            up, low = f"leg_{s}{i}", f"leg_{s}{i}_lower"
            legs.append(dict(chain=[up, low], phase=ph, end=(sg * 9.0, -5.5, lz), pitch=None,
                             dofs=[(up, "rot", 1), (up, "rot", 2), (low, "rot", 2)]))
    step_cycle(a, legs, stride=SD, lift=H, stance=ST)
