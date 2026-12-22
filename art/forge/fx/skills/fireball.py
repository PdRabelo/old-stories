"""Bola de Fogo (`fireball`), C5 da reforma do Mago (docs/CLASSES_MAGO.md 6.1; ficha em `art/forge/fichas/skill_fireball.md`):
uma **bola de fogo puro**, sem pedra nem casca (a rocha incandescente é do Meteoro, skill futura do Elementalista). Sobe da
mão em arco, cai onde o Mago mirou e deixa o chão em chamas.

Jogo (`skill()`), por rank (C3, `art/forge/lab/propostas/mage.json`): estouro de 90 → 111% do Poder Mágico em raio 2 → 3,
Queimando por 4 s (8 → 11% por segundo), chão com 4% por segundo por 3 s (5 s do rank 3 em diante); no rank 5 o chão também
põe Queimando. A mira trava ao soltar (`target.lock`), o projétil vai em arco (`arc`) e a fase `land` começa onde ele cai.

Visual (`fx()`): o fogo é o da Ira de Thor (labareda aditiva que gira e se sobrepõe em focos: o miolo estoura em claro e a
beirada esfria), nunca língua recortada em pé, que de perto lê como adesivo 2D.
- `fireball_cast` (preso ao conjurador): a bola cresce acima da mão, puxando fagulhas para dentro.
- `fireball_flight` (preso ao projétil): miolo quente, camada de fogo que corre, véu rasgado e labaredas em volta.
- `fireball_mark` (telegrafia, do disparo à queda): o círculo do raio exato; o calor se espalha dele para dentro.
- `fireball_impact`: clarão, bolha de fogo que incha até a borda e se rasga em labaredas, fumaça escura.
- `fireball_ground` (zona): chão chamuscado e aceso, com focos de fogo **espalhados**; anel de fogo leria como proteção.
  A cada segundo, no tick do dano, o chão clareia e o fogo sobe.
"""
from __future__ import annotations

import math

import numpy as np
from PIL import Image

from forge.fx.skills import thor_wrath as thor
from forge.fx.skills import wildfire as fire
from forge.fx.skills.tornado import _periodic, _quant, _rgba
from forge.fx.v2 import Fx, cone, disc, ring, smooth, sphere
from forge.sound import Sound

CONST = {
    "radius": 2.0,                          # raio de projeto (rank 1)
    "radii": [2.0, 2.25, 2.5, 2.75, 3.0],
    "height": 3.0,
    "power": [90, 97, 104, 106, 111],
    "burn_amp": [7, 8, 9, 9, 10],           # Queimando: nível n+1 = n+1 % do Poder Mágico por segundo
    "burn_ticks": 80,
    "ground_power": 4,
    "ground_every": 20,
    "ground_ticks": 60,
    "ground_long": 100,                     # do rank 3 em diante
    "mana": [16, 17, 19, 20, 22],
    "cooldown": 100,
    "cast": 15,
    "range": 12.0,
    "arc_ticks": (10, 16),                  # voo: de perto, no alcance máximo
    "arc_height": (1.0, 3.0),               # topo do arco acima da reta
    "muzzle": (0.9, -0.3, 0.6),           # frente, baixo (negativo = acima do olho), direita
    "eye": 1.62,
    "ball": 0.36,                           # raio da bola no voo
    "hand_ball": 0.2,                       # na mão: menor, senão tapa a mira em primeira pessoa
    "mark_fill": 10,                        # o círculo se enche no voo mais curto
    "ground_in": 10,                        # laço do chão: (10, 30), então o tick 20 dele é sempre o do dano
}

DUST, GLOW = fire.DUST, fire.GLOW
FLAME = "oldstories:fire_billow"             # labareda aditiva como a da Ira de Thor, redesenhada para tamanho maior
BODY = "oldstories:fireball_body"
VEIL = "oldstories:fireball_veil"
TRAIL = "oldstories:fireball_trail"
MARK = "oldstories:fireball_mark"
SCORCH = thor.SCORCH
LIT = "oldstories:fireball_lit"
HEAT = "oldstories:arcane_wash"             # branco liso (do mod): a cor é do passe
HOT, YELLOW, ORANGE, RED, DARK = fire.HOT, fire.YELLOW, fire.ORANGE, fire.RED, fire.DARK
#  pouco azul e verde contido: três ou quatro somadas dão amarelo, não branco (na 1ª versão a área virou um borrão branco)
BURN = [[0, "#ffb448"], [0.3, "#fc7a20"], [0.7, "#c83c10"], [1, "#5c1208"]]
SMOKE = [[0, "#6a4a3c"], [0.3, "#3e3734"], [1, "#2c2928"]]


def fx():
    return [cast(), flight(), mark(), impact(), ground()]


def _flames(f, name, at, size, shape, offset, life, essential=True, level=0.62, **kw):
    """Labaredas da Ira de Thor: aditivas e giradas, somam onde se cobrem (miolo claro) e esfriam sozinhas na beirada."""
    kw = {"dir": "up", "speed": (0.03, 0.06), "drag": 0.93, "gravity": -0.004,
          "turbulence": {"strength": 0.012, "scale": 1.2, "speed": 0.15}, **kw}
    f.particle(name, at=at, essential=essential, sprite=FLAME, frames="life", blend="additive", bright=True, shape=shape,
               offset=offset, life=life, size=[[0, size * 0.55], [0.35, size], [1, size * 0.45]], size_var=0.35, color=BURN,
               alpha=[[0, level], [0.6, 0.85 * level], [1, 0]], **kw)


def _ball(f, at, size, offset=(0, 0, 0), name="bola", radius=None):
    """A bola de fogo: corpo quente que corre por dentro e um véu rasgado, maior, girando ao contrário.
    `size` em blocos (o efeito tem raio 1)."""
    r0 = radius or CONST["ball"]
    grow = size if isinstance(size, list) else [[0, size], [1, size]]
    for tag, k, tex, blend, spin, scroll, ripple in (
            ("corpo", 0.68, BODY, "translucent", 0.16, (0.0, 0.05), 0.1), ("veu", 0.86, VEIL, "additive", -0.22, (0.02, 0.07), 0.16)):
        f.mesh(f"{name}_{tag}", at=at, essential=True, form="sphere", segments=24, rings=14, radius=[[t, v * k] for t, v in grow],
               offset=(offset[0], offset[1] - r0 * k, offset[2]), spin=spin, ripple={"amp": ripple, "lobes": 3, "speed": 0.7},
               texture=tex, repeat=(1, 1), scroll=scroll, blend=blend, bright=True, depth=True, color="#ffffff", alpha=1.0 if tag == "corpo" else 0.55)


def cast():
    c = CONST
    n, k = c["cast"], c["cast"] + 3
    m = c["muzzle"]
    hand = (m[0], c["eye"] - m[1], m[2])
    b = c["hand_ball"]
    f = Fx("fireball_cast", name="Bola de Fogo: conjuração", radius=1.0, length=k, sustain=(n - 3, n - 1), hold=2)
    f.light("calor", at=(0, n), texture="oldstories:fire_flash", offset=hand, size=smooth([[0, 0.3], [1, 1.5]]),
            color=[[0, RED], [1, ORANGE]], alpha=smooth([[0, 0], [1, 0.5]]), flicker=0.15)
    _ball(f, (0, n - 1), [[0, b * 0.15], [1, b]], hand, radius=b)
    _flames(f, "chama", (1, n - 1), 0.2, sphere(b * 0.85), hand, (4, 8), rate=[[0, 1], [1, 5]], level=0.5, speed=(0.02, 0.045))
    f.particle("puxa", at=(0, n - 3), rate=[[0, 1.5], [1, 5]], essential=True, sprite=GLOW, bright=True, shape=sphere(0.85, inner=0.6),
               offset=hand, life=(7, 9), dir="in", speed=(0.08, 0.11), drag=0.99, size=[[0, 0.04], [1, 0.075]], size_var=0.4,
               color=[[0, RED], [0.5, ORANGE], [1, YELLOW]], alpha=[[0, 0.2], [0.4, 1], [1, 0.9]])
    f.sound("som_enche", at=0, sound="oldstories:fx.fireball_charge", volume=0.7, pitch_var=0.04, source="player")
    #  ao soltar: sopro de fogo para a frente e para cima
    _flames(f, "sopro_fogo", n, 0.24, cone(30, 0.35), hand, (6, 10), burst=16, dir="away", speed=(0.08, 0.24), drag=0.84)
    f.particle("fumo", at=n, burst=6, sprite=DUST, frames="random", shape=sphere(0.2), offset=hand, life=(12, 18), dir="up",
               speed=(0.02, 0.06), drag=0.94, size=[[0, 0.14], [1, 0.42]], size_var=0.3, color=SMOKE,
               alpha=smooth([[0, 0], [0.2, 0.35], [1, 0]]))
    f.sound("som_sai", at=n, sound="oldstories:fx.fireball_shot", volume=0.9, pitch_var=0.05, source="player")
    f.sound("som_sai_jogo", at=n, sound="minecraft:entity.blaze.shoot", volume=0.28, pitch=0.7, pitch_var=0.05, source="player")
    return f


def flight():
    c = CONST
    b = c["ball"]
    a, z = 2, 6
    out = z + 3
    f = Fx("fireball_flight", name="Bola de Fogo: voo", radius=1.0, length=out, sustain=(a, z), hold=c["arc_ticks"][1] - z)
    on = (0, z - 1)
    f.light("calor", at=on, texture="oldstories:fire_flash", size=1.7, color=ORANGE, alpha=0.5, flicker=0.12)
    #  o rastro: fita escura e larga, fita clara e estreita
    f.ribbon("rastro_fora", at=on, essential=True, age=6.5, max_length=5.0, min_step=0.12, width=smooth([[0, 0.7], [0.35, 0.56], [1, 0.03]]),
             color=[[0, ORANGE], [0.5, RED], [1, DARK]], alpha=smooth([[0, 0.85], [0.5, 0.6], [1, 0]]), texture=TRAIL,
             uv_length=1.6, scroll=0.16, bright=True)
    f.ribbon("rastro_dentro", at=on, essential=True, age=3.6, max_length=2.8, min_step=0.12, width=smooth([[0, 0.42], [1, 0.02]]),
             color=[[0, HOT], [0.4, YELLOW], [1, ORANGE]], alpha=smooth([[0, 1.0], [1, 0]]), texture=TRAIL, uv_length=1.1,
             scroll=0.24, bright=True)
    #  o fogo que se solta: golfadas grandes e escuras atrás, pequenas e claras na frente, encolhendo no caminho
    _flames(f, "chama_corpo", on, 0.36, sphere(b * 0.85, inner=b * 0.6), (0, 0, 0), (4, 7), rate=8, level=0.45, along_path=True, inherit=0.88, speed=(0.0, 0.03),
            drag=0.9)
    _flames(f, "chama_solta", on, 0.36, sphere(b * 0.5), (-0.15, 0, 0), (6, 12), rate=5, along_path=True, inherit=0.2, speed=(0.0, 0.03),
            drag=0.9)
    _ball(f, (0, a - 1), [[0, c["hand_ball"]], [1, b * 0.85]], name="bola_nasce")
    _ball(f, (a, z - 1), b)
    #  os pingos: gotas de fogo que caem do arco
    f.particle("pingos", at=on, rate=1.2, along_path=True, sprite=GLOW, frames="random", blend="additive", bright=True, shape=sphere(0.16),
               life=(12, 20), inherit=0.25, dir="down", speed=(0.0, 0.03), gravity=0.03, drag=0.98, collide=True,
               size=[[0, 0.1], [1, 0.03]], size_var=0.4, color=[[0, "#ffd070"], [1, "#ff4a10"]], alpha=[[0, 1], [0.8, 0.8], [1, 0]])
    f.particle("fagulhas", at=on, rate=3, along_path=True, sprite=GLOW, bright=True, shape=sphere(0.2), inherit=0.15, life=(8, 16),
               turbulence={"strength": 0.02, "scale": 0.7, "speed": 0.3}, size=[[0, 0.06], [1, 0.015]], size_var=0.4,
               color=[[0, YELLOW], [0.5, ORANGE], [1, RED]], alpha=[[0, 1], [0.7, 0.9], [1, 0]])
    f.particle("fumaca", at=on, rate=0.7, along_path=True, sprite=DUST, frames="random", shape=sphere(0.12), offset=(0, 0.1, 0),
               life=(14, 22), dir="up", speed=(0.01, 0.03), drag=0.96, size=[[0, 0.14], [1, 0.44]], size_var=0.3, color=SMOKE,
               alpha=smooth([[0, 0], [0.25, 0.36], [1, 0]]))
    f.sound("som_voo", at=(0, z - 1), loop=True, sound="oldstories:fx.fireball_loop", volume=0.45)
    return f


def mark():
    """O círculo no chão, do disparo à queda: a borda é a área exata; o calor corre da borda para o meio."""
    c = CONST
    n = c["mark_fill"]
    end = n + 6
    T = lambda t: round(t / (end - 1), 4)            # noqa: E731
    f = Fx("fireball_mark", name="Bola de Fogo: onde cai", radius=c["radius"], length=end, sustain=(n, n + 4), hold=2)
    f.decal("borda", at=(0, end - 1), essential=True, radius=smooth([[0, 0.6], [T(4), 1.0], [1, 1.0]]), search=3, lift=0.02,
            subdiv=4, edge={"noise": 0.0, "soft": 0.04},
            passes=[{"texture": MARK, "map": "local", "tile": 1.0, "blend": "additive", "spin": 0.015,
                     "color": [[0, RED], [T(n), ORANGE], [1, ORANGE]],
                     "alpha": smooth([[0, 0], [T(3), 0.8], [T(n), 1.0], [T(n + 3), 1.0], [1, 0]])}])
    f.decal("calor", at=(0, end - 1), radius=smooth([[0, 0.05], [T(n), 0.95], [1, 0.95]]), search=3, lift=0.018, subdiv=4,
            edge={"noise": 0.12, "scale": 0.7, "soft": 0.5},
            passes=[{"texture": HEAT, "map": "local", "tile": 1.0, "blend": "additive", "color": [[0, DARK], [1, RED]],
                     "alpha": smooth([[0, 0.1], [T(n), 0.42], [T(n + 3), 0.42], [1, 0]])}])
    f.particle("sobe", at=(2, n + 3), rate=3, sprite=GLOW, bright=True, shape=ring(c["radius"] * 0.95), offset=(0, 0.06, 0), life=(8, 13),
               dir="up", speed=(0.02, 0.06), size=[[0, 0.05], [1, 0.015]], size_var=0.4, color=[[0, YELLOW], [1, RED]],
               alpha=[[0, 1], [0.6, 0.8], [1, 0]])
    return f


def impact():
    c = CONST
    r = c["radius"]
    f = Fx("fireball_impact", name="Bola de Fogo: estouro", radius=r, length=20)
    f.light("clarao", at=(0, 5), essential=True, texture="oldstories:fire_flash", offset=(0, 0.7, 0), depth=False,
            size=[[0, 2.6], [0.3, 4.4], [1, 5.0]], color=[[0, HOT], [0.4, YELLOW], [1, RED]], alpha=smooth([[0, 0.9], [1, 0]]))
    f.decal("chao", at=(0, 16), essential=True, radius=smooth([[0, 0.45], [0.2, 1.0], [1, 1.0]]), search=3, lift=0.025, subdiv=4,
            edge={"noise": 0.08, "scale": 0.8, "soft": 0.15},
            passes=[{"texture": "oldstories:fire_ground", "map": "local", "blend": "additive",
                     "color": [[0, HOT], [0.4, ORANGE], [1, RED]], "alpha": smooth([[0, 1.0], [0.35, 0.7], [1, 0]])}])
    #  labaredas: umas correm rente ao chão até a borda, outras sobem no meio
    _flames(f, "corre", 0, 0.9, sphere(0.4), (0, 0.35, 0), (9, 16), burst=34, dir="out", speed=(0.12, 0.34), spread=0.05, drag=0.84)
    _flames(f, "sobe", (0, 2), 1.05, sphere(0.6), (0, 0.6, 0), (10, 18), burst=16, rate=3, speed=(0.05, 0.22), spread=0.05, drag=0.88)
    fire._embers(f, (0, 3), 26, 6, sphere(0.4), (0, 0.5, 0), dir="out", speed=(0.08, 0.34), spread=0.12, drag=0.92, gravity=-0.004)
    f.particle("fumaca", at=(1, 5), rate=6, sprite=DUST, frames="random", shape=disc(r * 0.55), offset=(0, 0.6, 0), life=(22, 36),
               dir="up", speed=(0.05, 0.13), drag=0.94, size=[[0, 0.4], [1, 1.1]], size_var=0.35, color=SMOKE,
               alpha=smooth([[0, 0], [0.15, 0.5], [1, 0]]))
    f.particle("poeira", at=0, burst=16, sprite=DUST, frames="random", shape=ring(r * 0.35), offset=(0, 0.1, 0), life=(10, 16), dir="out",
               speed=(0.1, 0.22), drag=0.84, size=[[0, 0.2], [1, 0.6]], size_var=0.3, color="#ffffff", ground_tint=0.6,
               alpha=smooth([[0, 0.5], [1, 0]]))
    f.camera_shake("tranco", at=(0, 8), intensity=smooth([[0, 0.9], [1, 0]]), range=(3, 14), freq=9, roll=0.15)
    f.sound("som_estouro", at=0, sound="oldstories:fx.fireball_blast", volume=1.0, pitch_var=0.04, source="player")
    f.sound("som_estouro_jogo", at=0, sound="minecraft:entity.generic.explode", volume=0.3, pitch=0.85, pitch_var=0.05, source="player")
    return f


def ground():
    c = CONST
    r = c["radius"]
    a = c["ground_in"]
    e = c["ground_every"]
    b = a + e
    end = b + 26
    T = lambda t: round(t / (end - 1), 4)            # noqa: E731
    pulse = [[0, 0], [T(4), 0.55], [T(e - 2), 0.4], [T(e), 0.85], [T(e + 6), 0.5], [T(b), 0.4], [T(b + 14), 0.2], [1, 0]]
    f = Fx("fireball_ground", name="Bola de Fogo: chão em chamas", radius=r, length=end, sustain=(a, b), hold=c["ground_ticks"] - b)
    f.decal("chao", at=(0, end - 1), essential=True, radius=smooth([[0, 0.7], [T(5), 1.0], [1, 1.0]]), search=3, lift=0.015, subdiv=4,
            edge={"noise": 0.1, "scale": 0.9, "soft": 0.22}, rim={"width": 0.3, "color": "#ff9a50"},
            passes=[{"texture": SCORCH, "tile": 3, "color": "#ffffff",
                     "alpha": smooth([[0, 0], [T(5), 0.8], [T(b + 10), 0.75], [1, 0]]), "rim": "fade"},
                    {"texture": LIT, "tile": 3, "scroll": (0.006, 0.004), "blend": "additive", "rim": "tint", "flicker": 0.3,
                     "color": [[0, "#ffa050"], [T(b), "#f06a24"], [1, RED]], "alpha": pulse}])
    #  focos de fogo espalhados e de tamanhos diferentes, como na Ira de Thor: labaredas sobrepostas em poucos pontos, não
    #  línguas soltas numa grade. O ângulo do lugar vem da camada (`offset`), a forma só espalha dentro do foco
    for i, (ang, far, size) in enumerate(((20, 0.12, 0.74), (75, 0.66, 0.54), (140, 0.5, 0.64), (172, 0.86, 0.42), (228, 0.7, 0.7),
                                          (285, 0.45, 0.46), (318, 0.82, 0.62), (30, 0.8, 0.5), (108, 0.88, 0.4), (262, 0.84, 0.44))):
        x, z = r * far * math.cos(math.radians(ang)), r * far * math.sin(math.radians(ang))
        _flames(f, f"foco_{i}", (1 + i % 3, b - 1), size, sphere(0.08 + 0.3 * size), (x, 0.14, z), (10, 16), rate=0.75 if size > 0.5 else 0.55,
                essential=i < 6)
    f.light("luz", at=(0, b + 10), texture="oldstories:fire_flash", offset=(0, 0.4, 0), size=r * 2.1, color=ORANGE, depth=False,
            alpha=smooth([[0, 0], [0.15, 0.28], [0.8, 0.28], [1, 0]]), flicker=0.25)
    #  no tick do dano o fogo sobe
    for i in range(3):
        _flames(f, f"golfada_{i}", e, 0.5, disc(r * 0.75, yaw=20 + 50 * i), (0, 0.2, 0), (9, 14), burst=3, speed=(0.06, 0.12), essential=i == 0)
    f.particle("fagulhas", at=(2, b - 1), rate=1.6, sprite=GLOW, bright=True, shape=sphere(r * 0.8), offset=(0, 0.25, 0),
               life=(14, 24), dir="up", speed=(0.02, 0.07), turbulence={"strength": 0.02, "scale": 0.7, "speed": 0.3},
               size=[[0, 0.055], [1, 0.015]], size_var=0.4, color=[[0, YELLOW], [0.6, ORANGE], [1, RED]], alpha=[[0, 1], [0.7, 0.9], [1, 0]])
    f.particle("fumaca", at=(4, b + 12), rate=0.8, sprite=DUST, frames="random", shape=sphere(r * 0.6), offset=(0, 0.5, 0),
               life=(20, 32), dir="up", speed=(0.03, 0.06), drag=0.97, size=[[0, 0.2], [1, 0.6]], size_var=0.35, color=SMOKE,
               alpha=smooth([[0, 0], [0.25, 0.26], [1, 0]]))
    f.sound("som_chao", at=(3, b - 1), loop=True, sound="oldstories:fx.fireball_ground", volume=0.6, source="block")
    return f


# ================================================================================================== jogo


def skill():
    c = CONST
    burn = {"id": "oldstories:burning", "ticks": c["burn_ticks"], "amplifier": c["burn_amp"][0]}
    return {
        "name": "Bola de Fogo",
        "description": "Uma bola de fogo que voa em arco, estoura onde você mirou e deixa o chão em chamas. Quem está no estouro "
                       "fica Queimando.",
        "icon": "oldstories:skill_fireball",
        "cost": {"mana": c["mana"][0]},
        "cooldown_ticks": c["cooldown"],
        "target": {"type": "ground", "range": c["range"], "radius": c["radii"][0], "lock": "release"},
        "telegraph": {"fx": "oldstories:fireball_mark"},
        "phases": {
            "cast": {"ticks": c["cast"], "interruptible": True, "fx": "oldstories:fireball_cast", "on": "caster"},
            "active": {"ticks": 1},
            "land": {"ticks": c["ground_ticks"] + 1},
        },
        "events": [
            {"id": "ball", "phase": "active", "tick": 0, "type": "projectile", "element": "fire", "range": c["range"],
             "muzzle": list(c["muzzle"]), "arc": {"ticks": list(c["arc_ticks"]), "height": list(c["arc_height"])},
             "fx": "oldstories:fireball_flight"},
            {"id": "blast_fx", "phase": "land", "tick": 0, "type": "fx", "fx": "oldstories:fireball_impact", "at": "target"},
            {"id": "blast", "phase": "land", "tick": 0, "type": "damage", "shape": "area", "height": c["height"],
             "amount": {"power": c["power"][0]}, "element": "fire", "damage_type": "oldstories:spell", "status": burn},
            {"id": "fire", "phase": "land", "tick": 0, "type": "spawn_zone", "fx": "oldstories:fireball_ground", "at": "target"},
            {"id": "ground", "phase": "land", "tick": c["ground_every"], "every": c["ground_every"], "type": "damage",
             "shape": "zone", "height": 1.5, "amount": {"power": c["ground_power"]}, "element": "fire",
             "damage_type": "oldstories:burn"},
        ],
        "ranks": {
            "max": 5,
            "values": {
                "events.blast.amount.power": c["power"],
                "events.blast.status.amplifier": c["burn_amp"],
                "cost.mana": c["mana"],
                "target.radius": c["radii"],
            },
            "milestones": {
                "3": {"phases.land.ticks": c["ground_long"] + 1},
                "5": {"events.ground.status": {**burn, "amplifier": c["burn_amp"][4]}},
            },
            "notes": {
                "3": "O chão queima por 5 s.",
                "5": "Quem pisa no chão em chamas fica Queimando.",
            },
        },
    }


def sounds():
    k = {"variants": 4, "gain_db": -5.0}
    return [
        Sound("fireball_charge", "fireball", kind="charge", variants=3, gain_db=-6.0, subtitle=("Fogo se junta", "Fire gathers")),
        Sound("fireball_shot", "fireball", kind="shot", subtitle=("Bola de fogo sai", "Fireball launches"), **k),
        Sound("fireball_loop", "fire_roar", kind="loop", variants=1, size=0.7, subtitle=("Bola de fogo voa", "Fireball flies")),
        Sound("fireball_blast", "fireball", kind="blast", subtitle=("Bola de fogo estoura", "Fireball bursts"), **k),
        Sound("fireball_ground", "fire_roar", kind="loop", variants=1, seconds=4.0, size=1.1, subtitle=("Chão em chamas", "Ground burns")),
    ]


_LAND = {"yaw": 30, "pitch": 28, "ppb": 78, "center": (0.0, 0.7, 0.0)}
PREVIEW = {
    "fireball_cast": {"seed": 5, "view": {"yaw": 30, "pitch": 14, "ppb": 110, "center": (0.4, 1.4, 0.0)}},
    "fireball_flight": {"seed": 5, "motion": {"start": (-6.0, 1.8, 0.0), "to": (6.0, 0.0, 0.0), "arc": CONST["arc_height"][1],
                                              "ticks": CONST["arc_ticks"][1]},
                        "view": {"yaw": 20, "pitch": 14, "ppb": 40, "center": (0.0, 2.2, 0.0)}},
    "fireball_mark": {"seed": 5, "area": CONST["radius"], "ground": "#6f8a4a", "view": _LAND},
    "fireball_impact": {"seed": 5, "area": CONST["radius"], "ground": "#6f8a4a", "view": _LAND},
    "fireball_ground": {"seed": 5, "area": CONST["radius"], "ground": "#6f8a4a", "view": _LAND},
}


# ================================================================================================== texturas


def _grid(w, h):
    return np.meshgrid((np.arange(w) + 0.5) / w, (np.arange(h) + 0.5) / h)


def _churn(w, h, seed):
    """Fogo que se revira (emenda em u e v): ruído dobrado em volta do meio, que dá veios sinuosos em vez de manchas."""
    rng = np.random.default_rng(seed)
    n = _periodic(w, h, 4, 3, rng) + 0.55 * _periodic(w, h, 8, 6, rng) + 0.3 * _periodic(w, h, 16, 12, rng)
    n = (n - n.min()) / (n.max() - n.min())
    return 1 - np.abs(n - 0.5) * 2


def body_texture(w=64, h=32, seed=23):
    """Corpo da bola: fogo do laranja ao quase branco, sem um texel escuro (escuro lia como pedra)."""
    return fire._fire(0.24 + 0.64 * _churn(w, h, seed) ** 1.7, np.ones((h, w)))


def veil_texture(w=64, h=32, seed=31):
    """Véu de fogo em volta (aditivo: preto = nada): veios que se rasgam."""
    v = np.clip((_churn(w, h, seed) - 0.45) / 0.55, 0, 1)
    rgb = np.asarray(fire._fire(0.25 + 0.55 * v, np.ones_like(v))).astype(float)[..., :3] * _quant(v, 5)[..., None]
    return _rgba(rgb, np.ones_like(v))


def lit_texture(n=64, seed=59):
    """Chão aceso (aditivo, repete): manchas macias de calor, sem rachadura."""
    rng = np.random.default_rng(seed)
    v = _periodic(n, n, 4, 4, rng) + 0.5 * _periodic(n, n, 9, 9, rng) + 0.25 * _periodic(n, n, 18, 18, rng)
    v = (v - v.min()) / (v.max() - v.min())
    v = _quant(np.clip((v - 0.3) / 0.6, 0, 1) ** 1.3, 7) * 255
    return _rgba(np.dstack([v, v, v]), np.ones((n, n)))


def trail_texture(w=16, h=64, seed=29):
    """Fogo que fica para trás (u atravessa, v corre e emenda): cheio no meio, rasgado nas beiradas."""
    rng = np.random.default_rng(seed)
    U, V = _grid(w, h)
    edge = np.full_like(U, 0.62)
    for k in (1, 2, 3, 5):
        edge += rng.uniform(0.06, 0.16) * np.sin(2 * math.pi * (k * V + rng.random()) + (U > 0.5) * rng.uniform(1, 4))
    d = np.abs(U - 0.5) * 2
    v = np.clip((edge - d) / 0.28, 0, 1)
    v = np.floor(v * 5) / 5
    g = (np.clip(0.72 + 0.28 * (1 - d), 0, 1) * 255)
    return Image.fromarray(np.dstack([g, g, g, v * 255]).round().astype(np.uint8), "RGBA")


def mark_texture(n=256, seed=41):
    """Círculo da queda (aditivo): o aro na borda exata, queimado e irregular por dentro, e farpas curtas para o meio."""
    rng = np.random.default_rng(seed)
    y, x = (np.mgrid[0:n, 0:n] + 0.5) / n * 2 - 1
    r, a = np.hypot(x, y), np.arctan2(y, x)
    wob = sum(rng.uniform(0.3, 1) * np.sin(k * a + rng.uniform(0, 6)) for k in (5, 8, 13, 21)) / 2.6
    inner = 0.90 + 0.018 * wob
    rim = np.clip((r - inner) / 0.012, 0, 1) * np.clip((0.985 - r) / 0.012, 0, 1)
    v = rim * (0.8 + 0.2 * wob)
    for i in range(8):
        c0 = i * math.tau / 8
        da = (a - c0 + math.pi) % math.tau - math.pi
        reach = 0.24 if i % 2 == 0 else 0.13
        w = 0.05 * np.clip((r - (0.92 - reach)) / reach, 0, 1)
        v = np.maximum(v, np.clip((w - np.abs(da) * r) / 0.012, 0, 1) * (r < 0.93))
    halo = np.exp(-((r - 0.93) / 0.07) ** 2) * 0.28 * (r < 0.99)
    v = np.clip(np.maximum(v, halo), 0, 1) * 255
    return Image.fromarray(np.dstack([v, v, v, np.full((n, n), 255.0)]).round().astype(np.uint8), "RGBA")


def billow_frames(n=8, s=32, seed=61):
    """Labareda que se revira (branca; a cor vem da camada): corpo de lóbulos que o ruído come de fora para dentro, até
    sobrarem farrapos. Sem ponta nem pé: girada e somada com outras, não mostra o recorte."""
    rng = np.random.default_rng(seed)
    y, x = (np.mgrid[0:s, 0:s] + 0.5) / s * 2 - 1
    #  lóbulos sem ordem: em volta de um miolo e a passo igual, a labareda sozinha lia como flor
    lobes = [(0.05, 0.12, 0.46), (-0.3, 0.2, 0.36), (0.36, 0.3, 0.27), (0.22, -0.28, 0.36), (-0.2, -0.38, 0.24), (0.0, -0.6, 0.17),
             (-0.52, -0.08, 0.2)]
    out = []
    noise = _periodic(s, s, 4, 4, rng) + 0.6 * _periodic(s, s, 8, 8, rng) + 0.3 * _periodic(s, s, 15, 15, rng)
    noise = (noise - noise.min()) / (noise.max() - noise.min())
    for i in range(n):
        k = i / (n - 1)
        wide = 0.85 + 0.25 * k
        depth = np.max([rad - np.hypot(x / wide - cx, y / wide - cy) for cx, cy, rad in lobes], 0)
        drift = np.roll(noise, -2 * i, axis=0)                          # o ruído sobe por dentro: o fogo se revira
        a = np.clip((depth + 0.04 - (0.15 + 0.52 * k) * drift) / 0.3, 0, 1) * (np.hypot(x, y) < 0.97)
        a = _quant(a ** 0.8, 6)
        out.append(_rgba(np.full((s, s, 3), 255.0), a))
    return out


def textures():
    return {"fire_billow": billow_frames()}


def world_textures():
    from forge.fx.skills import arcane_legacy
    return {**fire.world_textures(), "fx/fireball_body": body_texture(), "fx/fireball_veil": veil_texture(),
            "fx/fireball_trail": trail_texture(), "fx/fireball_mark": mark_texture(), "fx/fireball_lit": lit_texture(),
            "fx/storm_scorch": thor.storm_scorch(), "fx/arcane_wash": arcane_legacy.wash_texture()}
