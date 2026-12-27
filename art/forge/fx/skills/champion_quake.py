"""O chão do Campeão (`champion_quake`): a fenda e o pouso do salto. Segunda volta do parecer (2026-12-26): a fenda corria sem dizer para onde e a
crista era um punhado de lascas; o pouso não tinha peso.

- `champion_fissure_warn_a/b` (gira com ele enquanto mira): três rachaduras crescem dos pés dele no rumo exato de cada fenda e acendem na hora de
  sair. `a` é a primeira salva (-30, 0, 30 graus), `b` a segunda, que entra nos vãos (-15, 15, 45). Fenda corre no chão, então o aviso é no chão.
- `champion_fissure_run` (na saída, um por fenda): as pedras do chão sobem em cunha e ficam rachadas.
- `champion_fissure_front` (preso à frente da fenda): a tinta que empurra a pedra por baixo. Braços curvados para trás pela velocidade, luz que
  vaza da rachadura, pedaços de pedra de verdade.
- `champion_crash_N`: o pouso. Riscos da queda, coroa de pedra, parede de poeira, cratera que fica."""
from __future__ import annotations

import math

import numpy as np

from forge.fx.skills import _ink as INK
from forge.fx.skills import champion_hazards as CH
from forge.fx.skills import champion_iai as CI
from forge.fx.skills import champion_rites as CR
from forge.fx.skills import champion_strikes as CS
from forge.fx.v2 import Fx, cone, disc, ring, smooth, sphere
from forge.sound import Sound

CONST = {
    "speed": 0.5, "range": 12.0,           # a fenda: blocos por tick, alcance
    "waves": ((18, 0), (28, 15)),          # saída e desvio (graus) das duas salvas; três fendas em 60 graus cada
    "warn": 11,                            # ticks de aviso antes de cada salva (a segunda: do estouro da primeira até ela)
    "warn_reach": 5.5,
    "land": 3.2,                           # até onde o chão quebra no pouso (o dano pega 2,4)
    "land_tick": 22, "jump": 7,
}
PHASES = (1, 2, 3)
SPARK, WISP, DUST, CHIP = CS.SPARK, CS.WISP, CH.DUST, CH.CHIP
HOT, GLOW, DEEP, VOID, WHITE = CI.EDGE_HOT, CI.GLOW, CI.DEEP, CI.VOID, CI.WHITE
PLAIN = "oldstories:iai_white"
_steps = CI._steps


def fx():
    return [warn("a"), warn("b"), run(), front()] + [crash(n) for n in PHASES]


def _stone(f, name, at, n, shape, *, up=(0.2, 0.42), size=0.17, offset=(0, 0.1, 0), life=(16, 28), dir="up", spread=0.45, **kw):
    """Pedaços do próprio chão: grandes, girando, com peso."""
    amount = {"rate": n} if isinstance(at, tuple) else {"burst": n}
    f.particle(name, at=at, sprite=CHIP, frames="random", shape=shape, offset=offset, life=life, dir=dir, speed=up, spread=spread, gravity=0.05, drag=0.97,
               collide=True, roll=True, spin=(-0.3, 0.3), size=[[0, size], [1, 0.8 * size]], size_var=0.55, color="#ffffff", ground_tint=1.0,
               alpha=[[0, 1], [0.85, 1], [1, 0]], **amount, **kw)


def _dust(f, name, at, n, shape, *, dir="out", speed=(0.1, 0.24), size=(0.3, 0.95), offset=(0, 0.12, 0), life=(16, 28), alpha=0.55, **kw):
    amount = {"rate": n} if isinstance(at, tuple) else {"burst": n}
    f.particle(name, at=at, sprite=DUST, frames="random", shape=shape, offset=offset, life=life, dir=dir, speed=speed, spread=0.3, drag=0.87,
               size=[[0, size[0]], [1, size[1]]], size_var=0.35, color="#ffffff", ground_tint=0.88, alpha=smooth([[0, alpha], [0.4, 0.8 * alpha], [1, 0]]), **amount, **kw)


# ================================================================================================== a fenda


def warn(k):
    W, L, R = CONST["warn"], CONST["warn"] + 12, CONST["warn_reach"]
    f = Fx(f"champion_fissure_warn_{k}", name="Campeão: o chão vai rachar", radius=1.0, length=L, turn=True)
    m = {"map": "forward", "tile": R}
    grow = _steps(L, [(0, 0.12 * R), (3, 0.45 * R), (W - 3, 0.85 * R), (W, R), (L, R)])
    f.decal("racha", at=(0, L), essential=True, search=2, lift=0.016, subdiv=2, radius=grow, edge={"noise": 0.08, "scale": 1.2, "soft": 0.35},
            passes=[{**m, "texture": f"oldstories:quake_rift_{k}_dark", "color": VOID, "alpha": _steps(L, [(0, 0.5), (4, 0.95), (W + 3, 0.95), (L, 0)])},
                    {**m, "texture": f"oldstories:quake_rift_{k}", "blend": "additive", "color": WHITE,
                     "alpha": _steps(L, [(0, 0.0), (4, 0.22), (W - 4, 0.45), (W - 1, 1), (W + 2, 0.8), (L, 0)])}])
    f.particle("treme", at=(1, W), rate=[[0, 1.5], [1, 6]], essential=True, sprite=CHIP, frames="random", shape=disc(2.0, arc=100),
               offset=(0.2, 0.05, 0), life=(6, 11), dir="up", speed=(0.04, 0.12), spread=0.3, gravity=0.035, collide=True, size=[[0, 0.07], [1, 0.05]], size_var=0.5,
               color="#ffffff", ground_tint=1.0, alpha=[[0, 1], [0.85, 1], [1, 0]])
    f.particle("vaza", at=(2, W), rate=[[0, 1], [1, 5]], sprite=WISP, frames="random", blend="additive", shape=disc(1.6, arc=90), offset=(0.2, 0.08, 0), life=(8, 14), dir="up",
               speed=(0.02, 0.07), drag=0.93, size=[[0, 0.1], [1, 0.3]], size_var=0.4, color=[[0, HOT], [0.4, GLOW], [1, DEEP]], alpha=smooth([[0, 0], [0.2, 0.6], [1, 0]]))
    f.camera_shake("ronco", at=(2, W), range=(3, 9), freq=16, roll=0.2, intensity=smooth([[0, 0.1], [1, 0.5]]))
    return f


def run():
    c = CONST
    tail = math.ceil((c["range"] - 0.5) / c["speed"] + 0.4 + 9 + 70)
    f = Fx("champion_fissure_run", name="Campeão: fenda", radius=1.0, length=tail)
    f.ground_wave("chao", at=0, essential=True, speed=c["speed"], start=0.5, length=c["range"], width=0.45, search=2, lag=0.3, life=9,
                  rise=smooth([[0, 0], [0.22, 1], [0.5, 0.75], [1, 0]]), height=0.62, jitter=0.55, tilt=0.5,
                  crack={"texture": CH.CRACK, "life": 70, "alpha": smooth([[0, 1], [0.6, 0.8], [1, 0]])})
    _stone(f, "arranca", 0, 14, cone(40, 0.3), up=(0.16, 0.36), offset=(0.6, 0.1, 0), size=0.14)
    _dust(f, "poeira", 0, 14, disc(0.5), speed=(0.08, 0.2), offset=(0.5, 0.12, 0))
    f.light("clarao", at=(0, 4), size=[[0, 2.6], [1, 0.8]], color=GLOW, offset=(0.6, 0.3, 0), alpha=[[0, 0.55], [1, 0]])
    f.camera_shake("estala", at=(0, 9), range=(3, 11), freq=11, roll=0.35, intensity=smooth([[0, 1.3], [0.3, 0.6], [1, 0]]))
    return f


def front():
    """A frente que corre. Sustenta enquanto a fenda anda; quando ela acaba, os braços afundam."""
    S, E = 3, 9
    f = Fx("champion_fissure_front", name="Campeão: frente da fenda", radius=0.5, length=E + 7, sustain=(S, E), hold=24)
    L = E + 6
    rng = np.random.default_rng(17)
    #  a barbatana: braços em fila, cada um mais baixo e mais deitado para trás
    for i, (x, h, z) in enumerate(((0.35, 1.9, 0.12), (0.0, 2.35, -0.2), (-0.35, 1.7, 0.28), (-0.7, 1.35, -0.1), (-1.05, 0.9, 0.2), (0.2, 1.2, -0.45), (0.1, 1.05, 0.5))):
        INK.tendril(f, f"braco{i + 1}", (0, L), (x, -0.1, z), [(0, 0.1), (2, h), (E, round(h * 0.92, 2)), (L, 0.05)],
                    (round(-0.42 - 0.05 * i, 2), round(0.35 * z + rng.uniform(-0.12, 0.12), 2)), radius=(0.15, 0.17, 0.14, 0.12, 0.09, 0.09, 0.08)[i], wave=0.16, freq=0.9 + 0.07 * i,
                    speed=0.9, flow=0.12, essential=i < 3, root=2.0)
    f.ribbon("rasgo", at=(0, E), essential=True, age=9.0, max_length=5.0, min_step=0.1, offset=(-0.1, 0.10, 0), width=smooth([[0, 0.12], [0.1, 0.42], [0.5, 0.26], [1, 0.02]]),
             color=[[0, "#ffffff"], [0.25, HOT], [0.6, GLOW], [1, DEEP]], alpha=smooth([[0, 1], [0.5, 0.7], [1, 0]]), texture=CS.STREAK, uv_length=1.1, scroll=0.2, blend="additive")
    f.light("vaza", at=(0, E), size=1.6, color=GLOW, offset=(-0.2, 0.25, 0), alpha=_steps(E, [(0, 0), (2, 0.55), (E, 0.5)]))
    path = {"along_path": True}
    _stone(f, "pedras", (0, E), 2.6, disc(0.4), up=(0.14, 0.34), size=0.13, essential=True, inherit=0.25, **path)
    _dust(f, "poeira", (0, E), 3.0, disc(0.45), dir="up", speed=(0.03, 0.1), size=(0.3, 0.85), inherit=0.1, **path)
    INK.fume(f, "fumo", (0, E), 2.4, disc(0.35), speed=(0.02, 0.07), size=(0.22, 0.75), life=(10, 18), inherit=0.12, alpha=0.7, **path)
    f.particle("faiscas", at=(0, E), rate=2.6, sprite=SPARK, frames="random", blend="additive", shape=disc(0.25), offset=(0, 0.15, 0), life=(7, 13), dir="up", speed=(0.1, 0.26),
               spread=0.5, drag=0.9, gravity=0.025, size=[[0, 0.09], [1, 0.02]], size_var=0.4, color=[[0, "#ffffff"], [0.4, HOT], [1, CS.VIOLET]], alpha=[[0, 1], [0.6, 0.9], [1, 0]],
               inherit=0.2, **path)
    return f


# ================================================================================================== o pouso


def crash(n):
    R, L = CONST["land"], 56
    glow = {1: "#ffe2b8", 2: HOT, 3: HOT}[n]
    f = Fx(f"champion_crash_{n}", name=f"Campeão: pouso (fase {n})", radius=1.0, length=L)
    # a queda: por três quadros o ar que ele rasgou ainda está riscado de cima a baixo
    rng = np.random.default_rng(29)
    for i in range(7):
        a, r = math.tau * (i + rng.uniform(-0.3, 0.3)) / 7, rng.uniform(0.25, 0.95)
        f.mesh(f"queda{i + 1}", at=(0, 5), form="cylinder", essential=i < 2, segments=6, rings=6, offset=(round(r * math.cos(a), 2), round(rng.uniform(0.3, 1.0), 2), round(r * math.sin(a), 2)),
               height=_steps(5, [(0, round(rng.uniform(2.2, 4.0), 2)), (5, 0.8)]), radius=round(rng.uniform(0.009, 0.017), 3), profile=[[0, 0.3], [0.15, 1], [1, 0]], texture=PLAIN, clear=(3.0, 4.5),
               blend="additive", color="#ffffff" if n == 1 else HOT, alpha=_steps(5, [(0, 0.6), (2, 0.35), (5, 0)]))
    f.decal("cratera", at=(0, L), essential=True, search=2, lift=0.016, subdiv=2, radius=_steps(L, [(0, 0.45 * R), (2, 0.95 * R), (L, 0.95 * R)]),
            edge={"noise": 0.07, "scale": 1.4, "soft": 0.3},
            passes=[{"map": "forward", "tile": R, "texture": "oldstories:quake_crater_dark", "color": "#14100e" if n == 1 else VOID, "alpha": _steps(L, [(0, 0.95), (32, 0.8), (L, 0)])},
                    {"map": "forward", "tile": R, "texture": "oldstories:quake_crater" + ("_hot" if n == 1 else ""), "blend": "additive", "color": glow,
                     "alpha": _steps(L, [(0, 0.9), (4, 0.4 if n == 1 else 0.85), (12, 0.0 if n == 1 else 0.45), (26, 0), (L, 0)])}])
    f.ground_wave("anel", at=0, essential=True, mode="ring", speed=1.1, start=0.6, length=R, search=2, life=11, rise=smooth([[0, 0], [0.2, 1], [0.5, 0.85], [1, 0]]),
                  height=0.95, edge=0.35, jitter=0.45, tilt=0.45)
    f.mesh("tranco", at=(0, 6), form="ring", essential=True, segments=56, rings=3, inner=0.80, offset=(0, 0.6, 0), radius=_steps(6, [(0, 0.6), (1, 0.55 * R), (6, 1.25 * R)]),
           ripple={"amp": 0.04, "lobes": 9, "speed": 0.5}, texture=INK.WAVE, repeat=(5, 1), blend="additive", color=glow if n > 1 else "#f3ede2",
           alpha=_steps(6, [(0, 0.9), (2, 0.5), (6, 0)]))
    #  a parede de poeira que corre para fora e a coluna que sobe no meio
    _dust(f, "parede", 0, 72, ring(0.9), speed=(0.18, 0.40), size=(0.6, 1.5), offset=(0, 0.35, 0), life=(16, 30), alpha=0.8, essential=True)
    _dust(f, "sobe", (0, 3), 9, disc(0.7), dir="up", speed=(0.08, 0.26), size=(0.4, 1.2), life=(18, 30), alpha=0.5)
    _stone(f, "blocos", 0, 16, ring(0.9), up=(0.26, 0.5), size=0.24, spread=0.55, life=(20, 32), essential=True)
    _stone(f, "lascas", 0, 30, disc(R - 0.8), up=(0.12, 0.34), size=0.11)
    f.particle("faiscas", at=0, burst=22, sprite=SPARK, frames="random", blend="additive", shape=ring(0.4), offset=(0.3, 0.12, 0), life=(7, 13), dir="out", speed=(0.2, 0.46), spread=0.4,
               drag=0.87, gravity=0.03, collide=True, size=[[0, 0.1], [1, 0.02]], size_var=0.45,
               color=[[0, "#ffffff"], [0.4, CS.SPARK_WARM if n == 1 else HOT], [1, "#a0502a" if n == 1 else CS.VIOLET]], alpha=[[0, 1], [0.6, 0.9], [1, 0]])
    if n >= 2:
        INK.drops(f, "gotas", 0, 14 if n == 2 else 26, ring(0.6), dir="up", speed=(0.16, 0.38), spread=0.5, size=0.1)
        INK.fume(f, "fumo", 0, 10 if n == 2 else 20, ring(1.0), dir="out", speed=(0.08, 0.22), size=(0.35, 1.1), life=(14, 24))
    if n == 3:
        INK.crown(f, "braco", (0, 15), 8, 1.5, [(0, 0.1), (2, 1.0), (6, 0.8), (15, 0.05)], seed=31, lean=0.95, curl=0.4, radius=0.13, late=1, wiggle=1.2)
    f.light("clarao", at=(0, 4), size=[[0, 4.2], [1, 1.2]], color=glow, offset=(0, 0.4, 0), alpha=[[0, 0.5], [1, 0]])
    f.camera_shake("tremor", at=(0, 13), range=(5, 15), freq=9, roll=0.45, intensity=smooth([[0, 2.6], [0.25, 1.2], [1, 0]]))
    f.sound("som_pouso", at=0, sound="oldstories:fx.champion_crash", volume=1.15, pitch_var=0.05, source="hostile")
    return f


def sounds():
    return [Sound("champion_crash", "champion_quake", kind="crash", variants=3, gain_db=-1.5, subtitle=("Pouso pesado", "Heavy landing")),
            Sound("champion_fissure", "champion_quake", kind="fissure", variants=3, gain_db=-2.0, subtitle=("O chão se abre", "The ground splits open"))]


# ================================================================================================== texturas

PX = 22


def _zig(d, rng, a, r0, r1, width, px, c, branch=0):
    """Uma rachadura de r0 a r1 (blocos) no ângulo a: passos curtos e desiguais, afina, solta ramos."""
    home, r, pts = a, r0, []
    while r < r1:
        pts.append((c + math.cos(a) * r * px, c + math.sin(a) * r * px))
        r += rng.uniform(0.12, 0.5)
        a = home + (a - home) * 0.6 + rng.normal(0, 0.09) / max(0.6, r * 0.6)
        if branch < 2 and rng.random() < 0.13 and r < r1 * 0.85:
            _zig(d, rng, a + rng.choice([-1, 1]) * rng.uniform(0.2, 0.5) / max(1, r * 0.5), r, min(r1, r + rng.uniform(0.4, 1.3)), width * 0.6, px, c, branch + 1)
    for k in range(len(pts) - 1):
        d.line((pts[k], pts[k + 1]), fill=255, width=max(1, int(round(width * (1 - 0.8 * k / max(1, len(pts) - 1)) * px))))


def _rift(k):
    """Três rachaduras no rumo das fendas: um tronco torto que afina, com ramos curtos."""
    R = CONST["warn_reach"]
    base = dict(zip("ab", (o for _, o in CONST["waves"])))[k]
    rng = np.random.default_rng(71 if k == "a" else 73)

    def draw(d, px, c):
        for a in (-30, 0, 30):
            t = math.radians(a + base)
            _zig(d, rng, t, 0.25, R * 0.97, 0.13, px, c)
            _zig(d, rng, t + rng.normal(0, 0.012), 0.35, R * 0.8, 0.09, px, c)
            for _ in range(4):
                r = rng.uniform(0.15, 0.7) * R
                _zig(d, rng, t + rng.choice((-1, 1)) * rng.uniform(0.09, 0.16), r, r + rng.uniform(0.4, 1.0), 0.05, px, c)
    return CR._crack_pair(f"quake_rift_{k}", CR._map(int(round(R * 2 * PX)), R, draw))


def _crater():
    """A cratera: rachaduras em volta inteira, de tamanhos bem diferentes, e pedaços de anel partido ligando umas às outras."""
    R = CONST["land"]
    rng = np.random.default_rng(79)

    def draw(d, px, c):
        n = 13
        angs = [math.tau * (i + rng.uniform(-0.32, 0.32)) / n for i in range(n)]
        for i, a in enumerate(angs):
            _zig(d, rng, a, rng.uniform(0.1, 0.5), R * (rng.uniform(0.75, 0.97) if i % 3 else rng.uniform(0.4, 0.6)), rng.uniform(0.05, 0.11), px, c)
        for i, a in enumerate(angs):
            b = angs[(i + 1) % n] + (math.tau if i == n - 1 else 0)
            for r0 in (0.24, 0.46, 0.7):
                if rng.random() < (0.85, 0.6, 0.35)[(0.24, 0.46, 0.7).index(r0)]:
                    r = R * (r0 + rng.uniform(-0.05, 0.05))
                    t = np.linspace(a, b, 6)
                    rr = r + rng.normal(0, 0.07, 6)
                    d.line([(c + q * math.cos(u) * px, c + q * math.sin(u) * px) for u, q in zip(t, rr)], fill=255, width=max(1, int(0.045 * px)))
    v = CR._map(int(round(R * 2 * PX)), R, draw)
    return {**CR._crack_pair("quake_crater", v), "fx/quake_crater_hot": CI._add(np.clip(v * 1.7 - 0.7, 0, 1))}


def world_textures():
    return {**_rift("a"), **_rift("b"), **_crater()}


_FLOOR = {"seed": 5, "ground": "#6f6b66", "view": {"yaw": 30, "pitch": 30, "ppb": 40, "center": (0.0, 0.8, 0.0)}}
PREVIEW = {i: _FLOOR for i in ("champion_fissure_warn_a", "champion_fissure_warn_b", "champion_fissure_run", *(f"champion_crash_{n}" for n in PHASES))}
PREVIEW["champion_fissure_front"] = {**_FLOOR, "motion": {"start": (-4, 0, 0), "velocity": (0.5, 0, 0), "ticks": 24}}


# ================================================================================================== nos mobs


def apply_champion(data):
    moves = data["model"]["boss"]["moves"]
    mv, W = moves["fissure"], CONST["warn"]
    CR._check("fenda: salvas", tuple((w["tick"], w["offset_deg"]) for w in mv["fissures"]), CONST["waves"])
    cues = []
    for w, k in zip(mv["fissures"], "ab"):
        CR._check("fenda: leque", (w["count"], w["spread_deg"], w["speed"], w["range"]), (3, 60, CONST["speed"] * 20, CONST["range"]))
        w["launch_fx"], w["fx"] = "champion_fissure_run", "champion_fissure_front"
        cues.append({"tick": max(0, w["tick"] - W), "id": f"champion_fissure_warn_{k}", "follow": True})
    mv["fx"] = sorted([*mv.get("fx", ()), *cues], key=lambda c: c["tick"])
    leap = moves["pillar_leap"]
    CR._check("salto", (leap["leap"]["start_tick"], leap["leap"]["land_tick"]), (CONST["jump"], CONST["land_tick"]))
    leap["leap"]["land_fx"] = "champion_crash_{phase}"
    return data
