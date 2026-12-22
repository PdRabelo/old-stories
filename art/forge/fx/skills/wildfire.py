"""Incêndio (`wildfire`): a reação Queimando + ar (docs/CLASSES_MAGO.md 6.2). O vento sopra o fogo do corpo e ele salta
para quem está em volta. Também mora aqui o estado Queimando no corpo (`burning_body`).

Jogo (`skill()`): não se aprende; a `reaction/wildfire.json` a conjura no lugar do alvo quando um golpe de ar acerta quem
está Queimando (e consome o estado). 3 ticks depois: 36% do Poder Mágico (C3) em 3 blocos, e quem levou fica Queimando por
1,2 s. É menos que a recarga da Lâmina de Vento (1,5 s) de propósito: o fogo pula uma vez, mas a Lâmina sozinha não o
mantém aceso para sempre; quem põe fogo é a Bola de Fogo. `merge_distance` 3: a fila inteira queimando faz um Incêndio só
por lugar, não um em cima do outro.

O dano por segundo do Queimando vem do nível do efeito: nível n = n% do Poder Mágico de quem pôs (`BurningEffect`), então
cada skill escolhe o seu pelo `amplifier` (aqui 7 = 8% por segundo).

Visual (`fx()`): fogo com volume (a primeira versão, línguas chapadas viradas para a câmera, foi "muito 2d").
- **Parede de fogo** (`_wall`): duas malhas em pé, uma dentro da outra, a de fora mais escura e a de dentro mais clara,
  girando ao contrário. São geometria: andando em volta, uma passa na frente da outra.
- **Línguas** com o calor pintado dentro do desenho (miolo quase branco, beirada vermelha), em duas camadas: a escura
  e grande atrás, a clara e pequena na frente. A cor da camada só escurece no fim da vida.
- **Luz e fumaça:** o fogo clareia o chão em volta e termina em fumaça escura, que dá corpo por contraste.
"""
from __future__ import annotations

import math

import numpy as np
from PIL import Image

from forge.fx.v2 import Fx, body_skin, ring, smooth, sphere
from forge.sound import Sound

CONST = {
    "radius": 3.0,
    "power": 36,
    "hit": 3,               # tick do dano: quando o anel chega na metade do raio
    "active": 10,
    "burn_ticks": 24,       # 1,2 s: abaixo da recarga da Lâmina (30)
    "burn_amp": 7,          # 8% do Poder Mágico por segundo
    "merge": 3.0,
}

TONGUE = "oldstories:fire_tongue"
GLOW = "oldstories:fx_glow"
DUST = "oldstories:dust_puff"
CURL = ("oldstories:wind_curl_a", "oldstories:wind_curl_b")

HOT, YELLOW, ORANGE, RED, DARK = "#fff6d0", "#ffd25a", "#ff8f2a", "#d8401a", "#5a1a12"
FIRE = [[0, HOT], [0.2, YELLOW], [0.5, ORANGE], [0.8, RED], [1, DARK]]
#  as línguas e as paredes já trazem a cor na textura: a camada só esfria
COOL = [[0, "#ffffff"], [0.55, "#ffe2c8"], [1, "#a8564a"]]
COOL_BACK = [[0, "#f4b088"], [0.6, "#d88058"], [1, "#7a3428"]]
WALL = "oldstories:fire_wall"
GROUND = "oldstories:fire_ground"


def fx():
    return [burst(), catch(), body()]


def _wall(f, name, at, radius, height, alpha, repeat, spin, inner=0.8, lean=1.25, offset=(0, 0, 0), hot=1.15):
    """Fogo em pé com espessura: a parede de fora (escura, alta) e a de dentro (clara, baixa), girando ao contrário.
    `radius` é fração do raio do efeito; `lean` abre (> 1) ou fecha (< 1) o topo."""
    sides = (("fora", 1.0, 1.0, COOL_BACK, spin, 1.0), ("dentro", inner, 0.78, COOL, -spin * 1.4, hot))
    for tag, k, tall, color, turn, level in sides:
        f.mesh(f"{name}_{tag}", at=at, essential=True, form="funnel", segments=48, rings=6,
               radius=[[t, v * k] for t, v in radius], height=[[t, v * tall] for t, v in height],
               profile=[[0, 1.0], [0.5, (1 + lean) / 2 * 0.98], [1, lean]], offset=offset, spin=turn,
               ripple={"amp": 0.07, "lobes": 5, "speed": 0.5}, texture=WALL, repeat=(repeat, 1), blend="translucent",
               bright=True, color=color, alpha=smooth([[t, min(1, v * level)] for t, v in alpha]))


def _tongues(f, name, at, size, shape, offset, life, back=1.45, fade=0.65, **kw):
    """Línguas em duas camadas: a grande e escura atrás, a pequena e quente na frente."""
    for tag, k, color, level in (("sombra", back, COOL_BACK, 0.8), ("quente", 1.0, COOL, 1.0)):
        f.particle(f"{name}_{tag}", at=at, essential=tag == "quente", sprite=TONGUE, frames="life", bright=True, roll=False,
                   shape=shape, offset=offset, life=life, size=[[0, size * k * 0.5], [0.35, size * k], [1, size * k * 0.45]],
                   size_var=0.4, color=color, alpha=[[0, level], [fade, level * 0.9], [1, 0]], **kw)


def _embers(f, at, burst, rate, shape, offset, **kw):
    f.particle("fagulhas", at=at, burst=burst, rate=rate, sprite=GLOW, frames="random", bright=True, shape=shape, offset=offset,
               life=(12, 24), turbulence={"strength": 0.02, "scale": 0.7, "speed": 0.3}, size=[[0, 0.065], [1, 0.02]],
               size_var=0.45, color=[[0, YELLOW], [0.6, ORANGE], [1, RED]], alpha=[[0, 1], [0.7, 0.9], [1, 0]], **kw)


def burst():
    r = CONST["radius"]
    f = Fx("wildfire_burst", name="Incêndio", radius=r, length=16)
    f.light("clarao", at=(0, 6), essential=True, texture="oldstories:fire_flash", offset=(0, 0.9, 0),
            size=[[0, 1.4], [0.3, 2.6], [1, 3.2]], color=[[0, YELLOW], [1, RED]], alpha=smooth([[0, 0.7], [1, 0]]))
    #  a luz do fogo no chão
    f.decal("chao", at=(0, 15), radius=smooth([[0, 0.3], [0.3, 1.0], [1, 1.0]]), search=2, lift=0.02,
            passes=[{"texture": GROUND, "map": "local", "blend": "additive", "color": [[0, YELLOW], [0.5, ORANGE], [1, RED]],
                     "alpha": smooth([[0, 0.75], [0.4, 0.6], [1, 0]]), "rim": "fade"}])
    #  a frente de fogo: nasce no corpo e corre, em pé, até a borda
    _wall(f, "frente", (0, 11), radius=[[0, 0.14], [0.35, 0.62], [1, 0.9]], height=[[0, 1.5], [0.35, 1.35], [1, 0.5]],
          alpha=[[0, 1.0], [0.5, 0.9], [1, 0]], repeat=4, spin=0.05)
    _tongues(f, "salto", 0, 0.5, sphere(0.4), (0, 0.9, 0), (8, 14), burst=9, dir="out", speed=(0.28, 0.52), drag=0.87,
             gravity=0.012)
    _embers(f, (0, 3), 18, 6, sphere(0.4), (0, 0.8, 0), dir="out", speed=(0.12, 0.4), spread=0.08, drag=0.92, gravity=-0.004)
    for tag, sprite in zip("ab", CURL):
        f.particle(f"vento_{tag}", at=0, burst=2, sprite=sprite, frames="life", roll=False, shape=ring(0.6),
                   offset=(0, 0.8, 0), life=(9, 13), dir="out", speed=(0.1, 0.2), drag=0.9, size=[[0, 0.4], [1, 0.8]],
                   size_var=0.3, color=[[0, "#fff2d8"], [1, ORANGE]], alpha=smooth([[0, 0.6], [1, 0]]))
    f.sound("som_fogo", at=0, sound="oldstories:fx.wildfire_burst", volume=1.0, pitch_var=0.05, source="player")
    f.sound("som_sopro", at=0, sound="minecraft:entity.breeze.shoot", volume=0.3, pitch=0.85, pitch_var=0.05, source="player")
    return f


def catch():
    """O tick do dano: o fogo pega no chão da área toda, em línguas de pé que viram fumaça."""
    r = CONST["radius"]
    f = Fx("wildfire_catch", name="Incêndio: pega", radius=r, length=14)
    _tongues(f, "borda", 0, 0.62, ring(r * 0.84), (0, 0.28, 0), (9, 18), burst=15, dir="up", speed=(0.02, 0.07), drag=0.95)
    _tongues(f, "meio", 0, 0.5, ring(r * 0.45), (0, 0.24, 0), (8, 15), burst=7, dir="up", speed=(0.02, 0.07), drag=0.95)
    _embers(f, (0, 4), 8, 3, ring(r * 0.8), (0, 0.3, 0), dir="up", speed=(0.04, 0.12), drag=0.96)
    f.particle("fumaca", at=(3, 9), rate=4, sprite=DUST, frames="random", shape=ring(r * 0.75), offset=(0, 0.5, 0),
               life=(16, 26), dir="up", speed=(0.03, 0.08), drag=0.96, size=[[0, 0.22], [1, 0.62]], size_var=0.35,
               color=[[0, "#6a4a3c"], [0.3, "#3e3734"], [1, "#2c2928"]], alpha=smooth([[0, 0], [0.2, 0.4], [1, 0]]))
    return f


def body():
    """Queimando no corpo: foguinhos na pele (forma `body`: o modelo de verdade, do peixe ao gigante) e um fio de fumaça.
    Já teve uma gola de fogo em volta: anel que cerca o corpo lê como buff (escudo), não como dano."""
    f = Fx("burning_body", name="Queimando (corpo)", radius=1.0, length=30, sustain=(4, 24))
    _tongues(f, "lingua", (0, 23), 0.17, body_skin(), (0, 0.07, 0), (9, 14), back=1.3, fade=0.4, rate=0.7,
             dir="up", speed=(0.01, 0.035), drag=0.95, inherit=0.6)
    _embers(f, (0, 23), 0, 0.25, body_skin(), (0, 0.1, 0), dir="up", speed=(0.03, 0.09), drag=0.97)
    f.particle("fumaca", at=(2, 28), rate=0.35, sprite=DUST, frames="random", shape=body_skin(), offset=(0, 0.35, 0),
               life=(18, 28), dir="up", speed=(0.03, 0.06), drag=0.98, size=[[0, 0.1], [1, 0.3]], size_var=0.3,
               color=[[0, "#5a4a42"], [0.3, "#3e3937"], [1, "#2e2c2b"]], alpha=smooth([[0, 0], [0.2, 0.45], [1, 0]]))
    f.sound("som_brasa", at=(4, 23), loop=True, sound="oldstories:fx.burning_loop", volume=0.5)
    return f


def status_fx():
    return {"burning": {"tint": {"color": "#ff7a2a", "alpha": 0.24, "below": 1.0, "fade": 0.05},
                        "fx": "oldstories:burning_body"}}


def reactions():
    return {"wildfire": {"when": {"status": "oldstories:burning", "element": "wind"}, "consume": True,
                         "cast": "oldstories:wildfire", "merge_distance": CONST["merge"]}}


def skill():
    c = CONST
    return {
        "name": "Incêndio",
        "description": "O ar leva o fogo de quem está Queimando para todos em volta.",
        "icon": "minecraft:blaze_powder",
        "cost": {"mana": 0},
        "cooldown_ticks": 20,
        "target": {"type": "ground", "range": 16, "radius": c["radius"]},
        "phases": {"active": {"ticks": c["active"]}},
        "events": [
            {"phase": "active", "tick": 0, "type": "fx", "fx": "oldstories:wildfire_burst", "at": "target"},
            {"phase": "active", "tick": c["hit"], "type": "fx", "fx": "oldstories:wildfire_catch", "at": "target"},
            {"phase": "active", "tick": c["hit"], "type": "damage", "shape": "area", "height": 3.0,
             "amount": {"power": c["power"]}, "element": "fire", "damage_type": "oldstories:burn",
             "status": {"id": "oldstories:burning", "ticks": c["burn_ticks"], "amplifier": c["burn_amp"]}},
        ],
    }


def sounds():
    return [
        Sound("wildfire_burst", "fire_roar", kind="burst", variants=3, size=0.8, gain_db=-6.0, subtitle=("Fogo se espalha", "Fire spreads")),
        Sound("burning_loop", "fire_roar", kind="loop", variants=1, seconds=4.0, size=0.6, subtitle=("Corpo em chamas", "Body burns")),
    ]


PREVIEW = {
    "wildfire_burst": {"seed": 5, "area": CONST["radius"], "ground": "#6f8a4a", "view": {"yaw": 30, "pitch": 26, "ppb": 72, "center": (0.0, 0.5, 0.0)}},
    "wildfire_catch": {"seed": 6, "area": CONST["radius"], "ground": "#6f8a4a", "view": {"yaw": 30, "pitch": 26, "ppb": 72, "center": (0.0, 0.5, 0.0)}},
    "burning_body": {"seed": 5, "view": {"height": 0.9}, "radius": 1.0},
}


# ================================================================================================== texturas


#  calor -> cor (0 = beirada fria, 1 = miolo)
HEAT = np.array([(96, 16, 16), (186, 50, 18), (234, 98, 24), (253, 150, 40), (255, 186, 66), (255, 228, 132), (255, 252, 222)],
                float)


def _fire(heat, alpha):
    """Pinta um campo de calor 0..1 com a rampa do fogo, em degraus (pixel art), com alfa."""
    k = np.clip(np.floor(np.clip(heat, 0, 1) * len(HEAT)), 0, len(HEAT) - 1).astype(int)
    return Image.fromarray(np.dstack([HEAT[k], np.clip(alpha, 0, 1) * 255]).round().astype(np.uint8), "RGBA")


def _lick(x, y, cx, base, height, half, bend, phase, foot=0.0):
    """Uma língua: (calor, dentro). Corpo redondo (miolo claro), mais fria para a ponta, que se curva. `foot`: fração
    do pé que arredonda (língua solta; cortada reta, a base lia como cartão)."""
    t = np.clip((base - y) / height, 0, 1)
    mid = cx + bend * t ** 1.5 + 0.18 * half * np.sin(t * 5 + phase)
    w = half * np.where(t < 0.22, 0.75 + 1.14 * t, 1 - np.clip((t - 0.22) / 0.78, 0, 1) ** 1.3) + 1e-6
    if foot:
        w = w * np.sqrt(np.clip(1 - (1 - np.clip(t / foot, 0, 1)) ** 2, 0, 1)) + 1e-6
    d = np.abs(x - mid) / w
    inside = (d <= 1) & (y <= base) & (t < 1)
    return (0.16 + 0.86 * np.sqrt(np.clip(1 - d ** 2, 0, 1))) * (1.1 - 0.72 * t), inside


def tongue_frames(n=8, s=32):
    """Língua solta pela vida: três corpos que se cobrem, esticam, ondulam e se soltam do pé."""
    y, x = (np.mgrid[0:s, 0:s] + 0.5) / s
    out = []
    for i in range(n):
        k = i / (n - 1)
        up, base = 0.55 + 0.38 * math.sin(math.pi * min(1, k * 1.15 + 0.12)), 0.96 - 0.3 * k ** 2
        thin = 1 - 0.45 * k
        heat, cover = np.zeros((s, s)), np.zeros((s, s), bool)
        for cx, tall, half, bend, hot, ph in ((0.36, 0.66, 0.17, -0.1, 0.62, 0.4), (0.66, 0.74, 0.16, 0.12, 0.6, 2.1),
                                              (0.5, 1.0, 0.25, 0.07, 1.0, 1.0)):
            sway = 0.1 * math.sin(k * 5.5 + ph)
            h, m = _lick(x, y, cx, base, up * tall, half * thin, bend + sway, ph + i * 0.9, foot=0.2)
            heat, cover = np.where(m, h * hot, heat), cover | m
        out.append(_fire(heat * (1.0 - 0.25 * k), cover * 1.0))
    return out


def wall_texture(w=128, h=64, seed=91):
    """A parede de fogo (emenda em u; o pé é a base da imagem): línguas de alturas diferentes, de trás para a frente."""
    rng = np.random.default_rng(seed)
    X, Y = np.meshgrid((np.arange(w) + 0.5) / w, (np.arange(h) + 0.5) / h)
    heat, cover = np.zeros_like(X), np.zeros_like(X, bool)
    for hot, count, tall, half in ((0.5, 5, (0.72, 0.97), 0.1), (0.75, 6, (0.5, 0.78), 0.085), (1.0, 7, (0.28, 0.52), 0.07)):
        start = rng.random()
        for i in range(count):
            cx = start + (i + rng.uniform(-0.25, 0.25)) / count
            height, half_i = rng.uniform(*tall), half * rng.uniform(0.8, 1.2)
            bend, ph = rng.uniform(-0.07, 0.07), rng.uniform(0, 6)
            x = (X - cx + 0.5) % 1.0 - 0.5
            a, m = _lick(x, Y, 0.0, 1.0, height, half_i, bend, ph)
            heat, cover = np.where(m, a * hot, heat), cover | m
    foot = Y > 0.93                                          # o pé é contínuo: brasa clara, sem vão entre as línguas
    return _fire(np.where(foot, np.maximum(heat, 0.6), heat), np.where(foot | cover, 1.0, 0.0))


def flash_texture(s=64):
    """Clarão (aditivo: preto = nada)."""
    y, x = (np.mgrid[0:s, 0:s] + 0.5) / s * 2 - 1
    v = np.clip(1 - np.hypot(x, y), 0, 1) ** 2 * 200
    return Image.fromarray(np.dstack([v, v, v, np.full((s, s), 255.0)]).round().astype(np.uint8), "RGBA")


def textures():
    return {"fire_tongue": tongue_frames()}


def world_textures():
    return {"fx/fire_wall": wall_texture(), "fx/fire_flash": flash_texture(), "fx/fire_ground": flash_texture()}
