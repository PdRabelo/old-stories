"""Enxame Rúnico (`rune_swarm`), Mago, ramo arcano (ficha em `art/forge/fichas/skill_rune_swarm.md`): setas de runa em leque nas costas
que voam sozinhas, em curva, cada uma num mob.

- `rune_swarm_open` (no Mago): o leque abrindo, só o som e um sopro de runas.
- `rune_swarm_dart` (preso a cada seta, do leque ao alvo): ponta fina e o fio violeta longo, que desenha a curva.
- `rune_swarm_master` (rank 5, a última): a mesma, maior.
- `rune_swarm_go` (onde cada seta sai) e `rune_swarm_hit` / `rune_swarm_hit_master` (no alvo).

`flight()` é a conta do voo: vira até `turn` radianos por tick, e cada vez mais. O Java terá de fazer a mesma."""
from __future__ import annotations

import math
import os

import numpy as np

from forge.fx.skills import arcane_bolt as bolt
from forge.fx.v2 import Fx, point, smooth, sphere
from forge.sound import Sound

CONST = {
    "darts": [5, 5, 6, 7, 8],
    "power": [16, 17, 16, 15, 15],
    "range": [10, 11, 12, 13, 14],
    "mana": [16, 17, 18, 19, 20],
    "cooldown": [160, 160, 150, 150, 140],
    "cone": 35,                             # graus em volta da mira
    "cast": 8,
    "every": 2,                             # ticks entre uma seta e a seguinte
    "speed": (0.45, 1.0),                   # blocos/tick: sai devagar, chega rápido
    "speed_ticks": 7,
    "turn": (0.08, 0.045),                  # radianos por tick: base e quanto cresce a cada tick
    "fan": (0.5, 1.45, 0.95),              # o leque: à frente, altura do centro, raio
    "master_rank": 5,
    "master_power": 2,
    "open": 6,                              # em quantos ticks o leque se completa
}

HOT, LILAC, VIOLET, DEEP, ARC = bolt.HOT, bolt.LILAC, bolt.VIOLET, bolt.DEEP, "#a98be6"
SOUND_STYLE = os.environ.get("FORGE_SOM", "canto")          # a variável troca o estilo só na prévia
HIT_STYLE = os.environ.get("FORGE_ACERTO", "talho")
DART = "oldstories:swarm_dart"


def slots(n):
    """O leque: `n` lugares num arco por cima dos ombros, de um lado ao outro. (frente, altura, lado) e o rumo de saída."""
    f, y, r = CONST["fan"]
    out = []
    for i in range(n):
        a = math.radians(-105 + 210 * i / max(1, n - 1))
        p = (f, y + math.cos(a) * r * 0.75, math.sin(a) * r)
        d = np.array([0.75, 0.25 + 0.55 * math.cos(a), 1.05 * math.sin(a)])
        out.append((p, tuple(d / np.linalg.norm(d))))
    return out


def order(n):
    """As de fora saem primeiro, alternando os lados; a do meio (a mestra, no rank 5) por último."""
    return sorted(range(n), key=lambda i: (-abs(i - (n - 1) / 2), i))


def flight(start, heading, target, wait=0, reach=0.45, limit=60):
    """Posição por tick: parada no leque `wait` ticks e então o voo que persegue `target` (função do tick ou ponto)."""
    c = CONST
    p, v = np.array(start, float), np.array(heading, float)
    path = [tuple(p)] * (wait + 1)
    for k in range(limit):
        goal = np.asarray(target(k) if callable(target) else target, float)
        to = goal - p
        dist = np.linalg.norm(to)
        if dist <= reach:
            break
        to = to / dist
        ang = math.acos(float(np.clip(v @ to, -1, 1)))
        step = min(ang, c["turn"][0] + c["turn"][1] * k)
        if ang > 1e-4:
            side = to - v * float(v @ to)
            side /= max(np.linalg.norm(side), 1e-9)
            v = v * math.cos(step) + side * math.sin(step)
        s = c["speed"][0] + (c["speed"][1] - c["speed"][0]) * min(1.0, k / c["speed_ticks"])
        p = p + v * min(s, dist)
        path.append(tuple(p))
    return path


def fx():
    return [open_(), dart(), dart(True), go(), hit(), hit(True)]


def open_():
    f = Fx("rune_swarm_open", name="Enxame Rúnico: leque", radius=1.0, length=10)
    f.particle("runas", at=(0, 7), rate=1.2, sprite=bolt.MOTE, frames="random", blend="additive", bright=True, shape=sphere(0.7), own_view=False,
               offset=(-0.2, 1.5, 0), life=(6, 10), dir="up", speed=(0.01, 0.03), roll=False, size=[[0, 0.07], [1, 0.05]],
               color=[[0, ARC], [1, VIOLET]], alpha=smooth([[0, 0], [0.3, 0.8], [1, 0]]))
    f.sound("som_leque", at=0, sound="oldstories:fx.rune_swarm_fan", volume=0.5, pitch_var=0.04)
    return f


def dart(master=False):
    """A seta: ponta de quatro faces, comprida, e dois fios: o branco curto e o violeta longo."""
    k = 1.55 if master else 1.0
    f = Fx("rune_swarm_master" if master else "rune_swarm_dart", name="Enxame Rúnico: " + ("runa mestra" if master else "seta"),
           radius=0.07 * k, length=4, sustain=(0, 2), hold=16)
    common = dict(at=(0, 3), essential=True, segments=4, rings=1, aim=True, texture=DART, blend="additive", bright=True)
    f.mesh("ponta", form="cone", height=0.36 * k, along=0.05, color=[[0, LILAC], [1, LILAC]], alpha=0.8, **common)
    f.mesh("cabo", form="cone", height=-0.24 * k, along=0.05, color=VIOLET, alpha=0.75, **common)
    f.ribbon("fio_longo", at=(0, 3), essential=True, blend="additive", bright=True, age=7, max_length=6, min_step=0.1,
             width=smooth([[0, 0.12 * k], [0.3, 0.1 * k], [1, 0.01]]), color=[[0, ARC], [0.6, VIOLET], [1, DEEP]],
             alpha=smooth([[0, 0.95], [0.6, 0.6], [1, 0]]), texture=bolt.THREAD, uv_length=2.0)
    f.ribbon("fio_curto", at=(0, 3), blend="additive", bright=True, age=2, max_length=1.6, min_step=0.1,
             width=smooth([[0, 0.07 * k], [1, 0.01]]), color=[[0, HOT], [1, LILAC]], alpha=[[0, 1], [1, 0]], texture=bolt.THREAD,
             uv_length=1.0)
    if master:
        f.light("runa", at=(0, 3), texture=bolt.RUNE_TEX, size=0.5, spin=0.4, color=ARC, alpha=0.9)
    return f


def go():
    f = Fx("rune_swarm_go", name="Enxame Rúnico: sai", radius=0.3, length=6)
    f.particle("sopro", at=0, burst=4, sprite=bolt.SPARK, frames="random", blend="additive", bright=True, shape=point(), life=(4, 6),
               dir="back", speed=(0.03, 0.09), spread=0.03, drag=0.85, size=[[0, 0.045], [1, 0.01]], color=[[0, LILAC], [1, VIOLET]],
               alpha=[[0, 0.9], [1, 0]])
    f.sound("som_seta", at=0, sound="oldstories:fx.rune_swarm_dart", volume=0.3, pitch_var=0.08)
    return f


def hit(master=False):
    k = 1.7 if master else 1.0
    f = Fx("rune_swarm_hit" + ("_master" if master else ""), name="Enxame Rúnico: " + ("acerto da mestra" if master else "acerto"),
           radius=0.4 * k, length=9)
    f.particle("clarao", at=0, burst=1, sprite=bolt.GLOW, blend="additive", bright=True, shape=sphere(0.01), life=(3, 3),
               size=[[0, 0.16 * k], [0.4, 0.3 * k], [1, 0.08]], color=[[0, HOT], [1, ARC]], alpha=[[0, 0.9], [1, 0]])
    f.particle("lascas", at=0, burst=12 if master else 6, essential=True, sprite=bolt.SHARD, frames="random", blend="additive",
               bright=True, shape=sphere(0.08), life=(5, 9), dir="away", speed=(0.05 * k, 0.15 * k), drag=0.86, gravity=0.012,
               spin=(-0.6, 0.6), size=[[0, 0.07 * k], [1, 0.02]], size_var=0.3, color=[[0, HOT], [0.5, ARC], [1, VIOLET]],
               alpha=[[0, 1], [0.6, 0.8], [1, 0]])
    if master:
        f.light("runa", at=(0, 7), texture=bolt.RUNE_TEX, size=[[0, 0.6], [0.3, 1.3], [1, 1.5]], color=[[0, HOT], [1, VIOLET]],
                alpha=[[0, 1], [0.4, 0.8], [1, 0]])
    f.sound("som_acerto", at=0, sound="oldstories:fx.rune_swarm_hit", volume=0.9 if master else 0.55, pitch=0.8 if master else 1.0,
            pitch_var=0.1)
    return f


def sounds(style=None, hit=None):
    k = dict(style=style or SOUND_STYLE, gain_db=-4)
    return [
        Sound("rune_swarm_fan", "swarm", kind="fan", variants=2, subtitle=("Runas se abrem em leque", "Runes fan out"), **k),
        Sound("rune_swarm_dart", "swarm", kind="dart", variants=5, subtitle=("Seta rúnica voa", "Rune dart flies"), **k),
        Sound("rune_swarm_hit", "swarm", kind="hit", variants=5, subtitle=("Seta rúnica acerta", "Rune dart hits"), hit=hit or HIT_STYLE, **{**k, "gain_db": -8}),
    ]


def _demo():
    return flight((-3, 1.6, -1), (0.5, 0.5, -0.7), (3.5, 1.0, 1.0))


_P = {"seed": 5, "motion": {"path": _demo(), "ticks": len(_demo()) - 1}, "view": {"yaw": 24, "pitch": 24, "ppb": 55, "center": (0, 0.8, 0)}}
_H = {"seed": 5, "view": {"yaw": 30, "pitch": 16, "ppb": 90, "center": (0.0, 0.0, 0.0)}}
PREVIEW = {"rune_swarm_dart": _P, "rune_swarm_master": _P, "rune_swarm_go": _H, "rune_swarm_hit": _H, "rune_swarm_hit_master": _H,
           "rune_swarm_open": {"seed": 5, "view": {"yaw": 30, "pitch": 16, "ppb": 70, "center": (0.0, 1.0, 0.0)}}}


def dart_texture(w=32, h=32):
    """As quatro faces da seta: beiras acesas e o meio violeta, para ler como pedra lascada e não como risco."""
    x, y = np.meshgrid((np.arange(w) + 0.5) / w * 4 % 1, (np.arange(h) + 0.5) / h)
    edge = np.clip(1 - np.minimum(x, 1 - x) / 0.2, 0, 1)
    return bolt._additive(np.clip(edge + 0.25 * (1 - y), 0, 1), (1, 1, 1), (0.55, 0.36, 0.95), np.full_like(edge, 0.6))


def textures():
    t = bolt.textures()
    return {k: t[k] for k in ("rune_shard", "arcane_spark", "rune_mote")}


def world_textures():
    return {"fx/swarm_dart": dart_texture(), "fx/rune_thread": bolt.thread_texture(), "fx/rune_bolt": bolt.rune_bolt_texture()}


# ================================================================================================== jogo


def skill():
    c = CONST
    k = lambda n: f"oldstories:rune_swarm_{n}"                                        # noqa: E731
    return {
        "name": "Enxame Rúnico",
        "description": "Setas de runa se abrem em leque às suas costas e voam sozinhas, em curva, para quem está perto da mira.",
        "icon": "oldstories:skill_rune_swarm",
        "cast_style": "oldstories:raise",
        "cost": {"mana": c["mana"][0]},
        "cooldown_ticks": c["cooldown"][0],
        "target": {"type": "self"},
        "phases": {
            "cast": {"ticks": c["cast"], "interruptible": True, "free_walk": True, "fx": k("open"), "on": "caster"},
            "active": {"ticks": 1},
        },
        "events": [
            {"id": "darts", "phase": "active", "tick": 0, "type": "swarm", "count": c["darts"][0], "amount": {"power": c["power"][0]},
             "range": c["range"][0], "cone": c["cone"], "open": c["open"], "gap": c["every"], "speed": list(c["speed"]),
             "speed_ticks": c["speed_ticks"], "turn": list(c["turn"]), "fan": list(c["fan"]), "element": "arcane",
             "damage_type": "oldstories:swarm", "fx": k("dart"), "fx_go": k("go"), "fx_hit": k("hit")},
        ],
        "ranks": {
            "max": 5,
            "values": {"events.darts.amount.power": c["power"], "events.darts.count": c["darts"], "events.darts.range": c["range"],
                       "cost.mana": c["mana"], "cooldown_ticks": c["cooldown"]},
            "milestones": {
                "3": {"events.darts.retarget": True},
                str(c["master_rank"]): {"events.darts.master": {"power": c["master_power"], "fx": k("master"), "fx_hit": k("hit_master")}},
            },
            "notes": {"3": "Seta cujo alvo morreu no caminho procura outro.",
                      str(c["master_rank"]): "A última seta é a runa mestra: bate em dobro."},
        },
    }


# ================================================================================================== palco


def stage(which="all", suffix=""):
    from forge.fx.v2.stage import MAGE, Figure, Play, Stage, View
    c = CONST
    group = [(8.0, -2.6), (7.0, -0.9), (9.2, 0.4), (7.4, 1.9), (8.6, 3.2)]
    scenes = {
        "um_alvo": (1, [(8.0, 0.4)], "fp", False),
        "grupo": (3, group, "fp", False),
        "fugindo": (5, group[:3], "side", True),
        "rank5": (5, group, "fp", False),
    }
    st = Stage("rune_swarm")
    for name, (rank, mobs, cam, run) in scenes.items():
        if which not in ("all", name):
            continue
        n = c["darts"][rank - 1]
        press, walk = 4, (0.13 if run else 0.0)
        at = lambda t: -walk * max(0, t - press)                      # noqa: E731,B023  o Mago recua de frente para o grupo
        mob = lambda m, t: (m[0] - (0.09 * t if run else 0), m[1])          # noqa: E731,B023
        by_aim = sorted(mobs, key=lambda m: abs(math.atan2(m[1], m[0])))
        plays = [Play("rune_swarm_open", press, (at(press + 4), 0, 0))]
        hurts = {m: [] for m in mobs}
        place = slots(n)
        for j, i in enumerate(order(n)):
            born, leave = press + 1 + i * 6 // n, press + c["cast"] + j * c["every"]
            m = by_aim[j % len(by_aim)]
            master = rank >= c["master_rank"] and j == n - 1
            (sx, sy, sz), d = place[i]
            wait = leave - born
            still = [(sx + at(born + k), sy, sz) for k in range(wait + 1)]
            goal = lambda k, m=m, leave=leave: (mob(m, leave + k)[0], 1.15, mob(m, leave + k)[1])       # noqa: E731,B023
            fly = flight(still[-1], d, goal)
            path = still + fly[1:]
            T = len(path) - 1
            plays.append(Play("rune_swarm_master" if master else "rune_swarm_dart", born, hold=T - 2,
                              motion={"path": path, "ticks": T, "aim": lambda k, path=path, wait=wait, d=d: d if k < wait else tuple(
                                  np.subtract(path[min(k + 1, len(path) - 1)], path[min(k, len(path) - 2)]))}))
            plays.append(Play("rune_swarm_go", leave, still[-1]))
            plays.append(Play("rune_swarm_hit_master" if master else "rune_swarm_hit", born + T, path[-1]))
            hurts[m].append(born + T)
        end = max(max(v) for v in hurts.values() if v)

        def figures(t, hurts=hurts, cam=cam):
            out = []
            for m, hs in hurts.items():
                since = min((t - h for h in hs if t >= h), default=99)
                x, z = mob(m, t)                                                # noqa: B023
                out.append(Figure((x, 0, z), hurt=max(0.0, 1 - since / 6)))
            return out + ([Figure((at(t), 0, 0), MAGE)] if cam == "side" else [])            # noqa: B023

        def view(t, cam=cam):
            if cam == "side":
                return View((-3.2 + at(t) * 0.6, 3.4, 6.2), (3.2 + at(t) * 0.8, 1.0, 0.0), 62)            # noqa: B023
            return View((at(t), 1.62, 0), (at(t) + 8, 1.25, 0.2), 70)                                        # noqa: B023
        st.render(end + 14, view, figures, plays, name + suffix, crosshair=cam == "fp",
                  label=lambda t: f"rank {rank}: {n} setas   {max(0, t - press) / 20:.2f} s",                     # noqa: B023
                  picks=(press + 6, press + 11, press + 14, press + 17, press + 20, press + 23, press + 26, end, end + 2))
