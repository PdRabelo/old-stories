"""Jato d'Água (`water_jet`), migração V2 (seção 11 da FORJA_EFEITOS_V2; ficha em `art/forge/fichas/skill_water_jet.md`):
o Elementalista estende a mão e dispara um jato de água comprimida que corre reto, deixando uma fita d'água no ar, e
estoura num respingo que encharca o alvo.

Jogo (`skill()`, o mesmo do Jato antigo): 8 de mana, recarga de 2 s, instantâneo. Projétil sem gravidade a
`speed` blocos/tick (1,2; o antigo era 1,8, rápido demais para acompanhar; vida de 40 ticks), acerta um alvo: dano 6 + 1,2 por INT, elemento água, Molhado por 160 ticks
(prepara a reação do Lamaçal).

Visual (`fx()`), tudo das mesmas constantes:
- `water_jet_cast` (pontual, na mão, no disparo): borrifo de gotas e névoa saindo para a frente; o som do disparo.
- `water_jet_flight` (preso ao projétil, segurado enquanto ele existe): a **fita d'água** (duas camadas `ribbon`: o
  corpo e o veio claro), a cabeça com névoa, gotas soltas ao longo de todo o caminho (`along_path`) que caem e quicam,
  e o laço de água correndo. Quando o projétil some, a fita encolhe para o ponto final em `age` ticks.
- `water_jet_impact` (pontual, no acerto, virado pela face atingida): leque de gotas na direção do ricochete, coroa
  subindo, névoa, respingos, mancha molhada no chão que seca em ~3 s, e o respingo.
O corpo do alvo molhado já tem visual V2 (`wet_body`, do Lamaçal).
"""
from __future__ import annotations

import math

import numpy as np
from PIL import Image

from forge.fx.v2 import Fx, cone, ring, smooth, sphere
from forge.sound import Sound

CONST = {
    "speed": 1.2,           # blocos/tick (era 1,8: rápido demais para acompanhar com o olho; alcance 48 blocos)
    "range": 6.0,           # alcance em blocos no nível 1 (a árvore de skills sobe isso depois)
    "life": 40,             # ticks de voo no máximo (SpellProjectile.MAX_LIFETIME_TICKS)
    "wet": 160,             # Molhado (o mesmo de hoje)
    "trail_age": 3.0,       # ticks de caminho na fita (3,6 blocos a 1,2/tick = trail_len / speed)
    "trail_len": 3.6,       # comprimento máximo da fita (blocos)
    "wet_spot": 60,         # mancha molhada no chão: 3 s
    #  de onde o jato sai, a partir do olho: (frente, baixo, direita). Do olho, a fita ficava colada na câmera (borrão
    #  na tela, faixa larga quando vista de ponta) e o jato já ia longe quando o borrão passava
    "muzzle": (0.5, 0.32, 0.32),
    "eye": 1.62,            # altura do olho do jogador (para pôr o borrifo do disparo no mesmo ponto)
    "preview_ticks": 9,     # na prévia: o jato voa 9 ticks (~11 blocos) e acerta
}

DRIP = "oldstories:water_drip"
SPRAY = "oldstories:water_spray"
STREAM = "oldstories:water_jet_stream"
WET = "oldstories:water_jet_wet"

WATER = "#3f9fb5"
WATER_DEEP = "#1f5f78"
WATER_LIGHT = "#bfeff0"
FOAM = "#e6fbff"


# ================================================================================================== efeitos


def fx():
    return [cast(), flight(), impact()]


def cast():
    """Disparo (pontual, aos pés do conjurador, desenhado na mão): borrifo e névoa saindo para a frente."""
    m = CONST["muzzle"]
    h = (m[0], CONST["eye"] - m[1], m[2])      # a mão, a partir dos pés (frente, cima, direita)
    f = Fx("water_jet_cast", name="Jato d'Água: disparo", radius=0.5, length=2)
    f.particle("borrifo", at=0, burst=16, essential=True, sprite=DRIP, frames="random",
               shape=cone(16, 0.35), offset=h, life=(6, 10), dir="away", speed=(0.14, 0.28), drag=0.86,
               gravity=0.03, size=[[0, 0.04], [1, 0.03]], size_var=0.3, color="#ffffff",
               alpha=[[0, 0.95], [0.75, 0.9], [1, 0]])
    f.particle("nevoa", at=0, burst=9, sprite=SPRAY, frames="random", shape=cone(22, 0.25), offset=h,
               life=(7, 11), dir="away", speed=(0.05, 0.12), drag=0.8, size=[[0, 0.1], [1, 0.3]], size_var=0.3,
               color=WATER_LIGHT, alpha=smooth([[0, 0.65], [1, 0]]))
    f.sound("som_disparo", at=0, sound="oldstories:fx.water_jet_shot", volume=0.9, pitch_var=0.06)
    f.sound("som_balde", at=0, sound="minecraft:item.bucket.empty", volume=0.35, pitch=1.4)
    return f


def flight():
    """Voo (preso ao projétil): fita d'água, cabeça com névoa, gotas no caminho, laço de água."""
    c = CONST
    #  segurado enquanto o projétil existe (trecho 0..2 em laço); depois, a fita encolhe (cauda desenhada)
    f = Fx("water_jet_flight", name="Jato d'Água: voo", radius=0.3, length=4, sustain=(0, 2),
           hold=c["preview_ticks"])
    f.ribbon("fita", at=(0, 1), essential=True, age=c["trail_age"], max_length=c["trail_len"], min_step=0.2,
             width=smooth([[0, 0.1], [0.05, 0.32], [0.3, 0.27], [1, 0.05]]),
             color=[[0, FOAM], [0.25, WATER_LIGHT], [0.7, WATER], [1, WATER_DEEP]],
             alpha=smooth([[0, 0.95], [0.4, 0.8], [1, 0]]),
             texture=STREAM, uv_length=1.4, scroll=0.55)
    f.ribbon("veio", at=(0, 1), age=c["trail_age"] * 0.6, max_length=c["trail_len"] * 0.6, min_step=0.2,
             width=smooth([[0, 0.05], [0.1, 0.12], [1, 0.02]]), color="#ffffff",
             alpha=smooth([[0, 0.75], [1, 0]]), texture=STREAM, uv_length=0.9, scroll=0.9)
    f.particle("cabeca", at=(0, 1), rate=3, sprite=SPRAY, frames="random", shape=sphere(0.1), life=(3, 5),
               dir="away", speed=(0.02, 0.05), inherit=0.35, drag=0.8, size=[[0, 0.1], [1, 0.2]], size_var=0.3,
               color=FOAM, alpha=smooth([[0, 0.7], [1, 0]]))
    f.particle("gotas", at=(0, 1), rate=5, along_path=True, inherit=0.12, sprite=DRIP, frames="random",
               shape=sphere(0.12), life=(10, 16), dir="away", speed=(0.01, 0.04), gravity=0.045, collide=True,
               size=[[0, 0.035], [1, 0.03]], size_var=0.25, color="#ffffff", alpha=[[0, 0.95], [0.8, 0.9], [1, 0]])
    f.particle("nevoa", at=(0, 1), rate=2, along_path=True, inherit=0.05, sprite=SPRAY, frames="random",
               shape=sphere(0.1), life=(6, 10), drag=0.9, size=[[0, 0.1], [1, 0.24]], size_var=0.3,
               color=WATER_LIGHT, alpha=smooth([[0, 0.35], [1, 0]]))
    f.sound("som_jato", at=(0, 1), loop=True, sound="oldstories:fx.water_jet_rush", volume=0.55)
    return f


def impact():
    """Acerto (pontual, virado pelo ricochete): leque, coroa, névoa, respingos, mancha molhada, respingo."""
    c = CONST
    end = c["wet_spot"] - 1
    T = lambda tick: round(tick / end, 4)
    f = Fx("water_jet_impact", name="Jato d'Água: acerto", radius=0.6, length=c["wet_spot"])
    f.particle("folha", at=0, burst=16, essential=True, sprite=SPRAY, frames="random", shape=ring(0.12),
               offset=(0, 0.08, 0), life=(4, 7), dir="out", speed=(0.12, 0.2), drag=0.8,
               size=[[0, 0.12], [1, 0.3]], size_var=0.3, color=FOAM, alpha=smooth([[0, 0.8], [1, 0]]))
    f.particle("leque", at=0, burst=30, essential=True, sprite=DRIP, frames="random", shape=cone(60, 0.15),
               offset=(0, 0.05, 0), life=(10, 16), dir="away", speed=(0.18, 0.38), spread=0.03, drag=0.95,
               gravity=0.05, collide=True, size=[[0, 0.045], [1, 0.035]], size_var=0.3, color="#ffffff",
               alpha=[[0, 1], [0.8, 0.9], [1, 0]])
    f.particle("coroa", at=0, burst=14, sprite=DRIP, frames="random", shape=sphere(0.2), life=(10, 15),
               dir="up", speed=(0.18, 0.3), spread=0.08, gravity=0.05, collide=True,
               size=[[0, 0.04], [1, 0.03]], size_var=0.3, color="#ffffff", alpha=[[0, 1], [0.8, 0.9], [1, 0]])
    f.particle("nevoa", at=0, burst=12, sprite=SPRAY, frames="random", shape=sphere(0.3), life=(9, 15),
               dir="away", speed=(0.03, 0.07), drag=0.85, size=[[0, 0.2], [1, 0.6]], size_var=0.3,
               color=WATER_LIGHT, alpha=smooth([[0, 0.6], [1, 0]]))
    f.particle("respingos", at=0, burst=10, sprite=SPRAY, frames="random", shape=sphere(0.15), life=(6, 10),
               dir="away", speed=(0.08, 0.18), gravity=0.035, drag=0.92, size=[[0, 0.12], [1, 0.06]], size_var=0.3,
               color=FOAM, alpha=[[0, 0.85], [1, 0]])
    f.decal("mancha", at=(0, end), search=3, lift=0.012, subdiv=4,
            radius=smooth([[0, 0.4], [T(3), 1.5], [1, 1.2]]),
            edge={"noise": 0.2, "scale": 1.1, "soft": 0.45},
            passes=[{"texture": WET, "tile": 1.5, "rim": "fade", "color": "#ffffff",
                     "alpha": smooth([[0, 0.95], [0.55, 0.8], [1, 0]])}])
    f.sound("som_respingo", at=0, sound="oldstories:fx.water_jet_splash", volume=1.0, pitch_var=0.08)
    f.sound("som_splash", at=0, sound="minecraft:entity.generic.splash", volume=0.5, pitch=1.4)
    return f


def skill():
    c = CONST
    return {
        "name": "Jato d'Água",
        "icon": "oldstories:skill_water_jet",
        "cast_style": "oldstories:thrust",
        "cost": {"mana": 8},
        "cooldown_ticks": 40,
        "target": {"type": "self"},
        "phases": {"active": {"ticks": 1}},
        "events": [
            {"phase": "active", "tick": 0, "type": "fx", "fx": "oldstories:water_jet_cast", "at": "caster"},
            {"phase": "active", "tick": 0, "type": "projectile", "element": "water",
             "damage": {"base": 6, "per_int": 1.2}, "speed": c["speed"], "wet_ticks": c["wet"],
             "muzzle": list(c["muzzle"]), "range": c["range"],
             "fx": "oldstories:water_jet_flight", "fx_impact": "oldstories:water_jet_impact"},
        ],
    }


def sounds():
    return [
        Sound("water_jet_shot", "water", kind="shot", variants=4, subtitle=("Jato d'água dispara", "Water jet fires")),
        Sound("water_jet_rush", "water", kind="loop", variants=1, seconds=2.0,
              subtitle=("Água corre", "Water rushes")),
        Sound("water_jet_splash", "water", kind="splash", variants=4,
              subtitle=("Água respinga", "Water splashes")),
    ]


_V = CONST["speed"]
PREVIEW = {
    "water_jet_flight": {"seed": 5, "motion": {"start": (-5.5, 1.4, 0.0), "velocity": (_V, 0.0, 0.0),
                                               "ticks": CONST["preview_ticks"]},
                         "view": {"yaw": 24, "pitch": 18, "ppb": 34, "center": (0.0, 1.0, 0.0)}},
    "water_jet_impact": {"seed": 5, "view": {"yaw": 32, "pitch": 24, "ppb": 60, "center": (0.0, 0.4, 0.0)},
                         "ground": "#6f8a4a"},
    "water_jet_cast": {"seed": 5, "view": {"yaw": 30, "pitch": 16, "ppb": 60, "center": (0.6, 1.3, 0.0)}},
}


# ================================================================================================== texturas


def spray_frames(n=4, s=8, seed=17):
    """Névoa e respingo d'água: bolhas macias e irregulares, claras, com um ponto de brilho (a cor vem da camada)."""
    rng = np.random.default_rng(seed)
    out = []
    y, x = np.mgrid[0:s, 0:s] + 0.5
    for _ in range(n):
        a = np.zeros((s, s), np.float32)
        for _ in range(rng.integers(2, 4)):
            cx, cy = rng.uniform(2.6, s - 2.6, 2)
            r = rng.uniform(1.6, 2.8)
            d = np.hypot(x - cx, y - cy) / r
            a = np.maximum(a, np.clip(1 - d, 0, 1) ** 0.8)
        hx, hy = rng.uniform(2.5, 4.0, 2)
        hl = np.clip(1 - np.hypot(x - hx, y - hy) / 1.2, 0, 1)
        light = 0.82 + 0.18 * hl
        rgb = np.dstack([light * 232, light * 246, light * 255])
        arr = np.dstack([rgb, np.clip(a * 0.85 + hl * 0.2, 0, 1) * 255]).round().astype(np.uint8)
        out.append(Image.fromarray(arr, "RGBA"))
    return out


def stream_texture(w=16, h=32, seed=23):
    """Fita d'água: u atravessa (bordas com reflexo claro, miolo um pouco mais denso), v corre ao longo, com estrias
    longitudinais que se repetem a cada `h` (a rolagem mostra a água correndo). Branca: a cor vem da camada."""
    rng = np.random.default_rng(seed)
    u = (np.arange(w) + 0.5) / w
    v = (np.arange(h) + 0.5) / h
    U, V = np.meshgrid(u, v)
    edge = np.clip(np.minimum(U, 1 - U) / 0.1, 0, 1)                  # some nas pontas da largura
    core = 0.62 + 0.18 * (1 - np.abs(2 * U - 1))
    streak = np.zeros_like(U)
    for _ in range(7):
        c0 = rng.uniform(0.1, 0.9)
        wdt = rng.uniform(0.04, 0.1)
        k = rng.integers(1, 3)
        ph = rng.uniform(0, 2 * math.pi)
        amp = rng.uniform(0.12, 0.3)
        streak += amp * np.exp(-((U - c0) / wdt) ** 2) * (0.5 + 0.5 * np.sin(2 * math.pi * k * V + ph))
    rim = 0.55 * (np.exp(-((U - 0.16) / 0.05) ** 2) + 0.8 * np.exp(-((U - 0.8) / 0.045) ** 2))
    alpha = np.clip((core + streak * 0.6 + rim * 0.5) * edge, 0, 1)
    light = np.clip(0.8 + streak * 0.5 + rim, 0, 1)
    rgb = np.dstack([light * 235, light * 248, light * 255])
    arr = np.dstack([rgb, alpha * 255]).round().astype(np.uint8)
    return Image.fromarray(arr, "RGBA")


def wet_texture(s=32, seed=29):
    """Chão molhado: escurecido e levemente azulado, manchado (repete sem emenda: ruído em senos de ciclo inteiro)."""
    rng = np.random.default_rng(seed)
    y, x = (np.mgrid[0:s, 0:s] + 0.5) / s
    n = np.zeros((s, s))
    for _ in range(8):
        kx, ky = rng.integers(1, 4, 2)
        n += rng.uniform(0.3, 1.0) * np.sin(2 * math.pi * (kx * x + ky * y) + rng.uniform(0, 2 * math.pi))
    n = (n - n.min()) / (n.max() - n.min())
    alpha = 0.55 + 0.4 * n
    rgb = np.dstack([np.full((s, s), 12.0), np.full((s, s), 22.0), np.full((s, s), 32.0)])
    arr = np.dstack([rgb, alpha * 255]).round().astype(np.uint8)
    return Image.fromarray(arr, "RGBA")


def textures():
    return {"water_spray": spray_frames()}


def world_textures():
    return {"fx/water_jet_stream": stream_texture(), "fx/water_jet_wet": wet_texture()}
