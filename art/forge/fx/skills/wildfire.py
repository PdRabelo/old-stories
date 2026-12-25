"""Incêndio (`wildfire`): a reação Queimando + ar (docs/CLASSES_MAGO.md 6.2). O vento sopra o fogo do corpo e ele salta
para quem está em volta. Também mora aqui o estado Queimando no corpo (`burning_body`).

Jogo (`skill()`): não se aprende; a `reaction/wildfire.json` a conjura no lugar do alvo quando um golpe de ar acerta quem
está Queimando (e consome o estado). 3 ticks depois: 36% do Poder Mágico (C3) em 3 blocos, e quem levou fica Queimando por
1,2 s. É menos que a recarga da Lâmina de Vento (1,5 s) de propósito: o fogo pula uma vez, mas a Lâmina sozinha não o
mantém aceso para sempre; quem põe fogo é a Bola de Fogo. `merge_distance` 3: a fila inteira queimando faz um Incêndio só
por lugar, não um em cima do outro.

O dano por segundo do Queimando vem do nível do efeito: nível n = n% do Poder Mágico de quem pôs (`BurningEffect`), então
cada skill escolhe o seu pelo `amplifier` (aqui 7 = 8% por segundo).

Visual (`fx()`): o fogo da Ira de Thor e da Bola de Fogo (`_flames`: labaredas aditivas que se somam). As versões com línguas
recortadas e paredes de fogo foram reprovadas ("muito 2d", "muito feio").
- `wildfire_burst`: o vento arranca o fogo do corpo e as labaredas correm rente ao chão, para todos os lados, até a borda.
- `wildfire_catch` (o tick do dano): o fogo pega em focos espalhados pela área e se apaga em fumaça.
- `burning_body` (o estado Queimando): a mesma labareda em focos desiguais na pele do modelo. As línguas recortadas que ficaram nele na
  1ª versão liam como gotas coladas e foram reprovadas também.
"""
from __future__ import annotations

import math

import numpy as np
from PIL import Image

from forge.fx.skills.tornado import _periodic, _quant, _rgba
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

FLAME = "oldstories:fire_billow"             # labareda aditiva como a da Ira de Thor, redesenhada para tamanho maior
BODY_FLAME = "oldstories:body_flame"         # a mesma labareda, menor e com o calor pintado: translúcida, lê laranja no céu e no capim
GLOW = "oldstories:fx_glow"
DUST = "oldstories:dust_puff"
CURL = ("oldstories:wind_curl_a", "oldstories:wind_curl_b")

HOT, YELLOW, ORANGE, RED, DARK = "#fff6d0", "#ffd25a", "#ff8f2a", "#d8401a", "#5a1a12"
FIRE = [[0, HOT], [0.2, YELLOW], [0.5, ORANGE], [0.8, RED], [1, DARK]]
GROUND = "oldstories:fire_ground"
#  pouco azul e verde contido: três ou quatro somadas dão amarelo, não branco (na 1ª versão a área virou um borrão branco)
BURN = [[0, "#ffb448"], [0.3, "#fc7a20"], [0.7, "#c83c10"], [1, "#5c1208"]]


def fx():
    return [burst(), catch(), body()]


def _flames(f, name, at, size, shape, offset, life, essential=True, level=0.62, **kw):
    """Labaredas da Ira de Thor: aditivas e giradas, somam onde se cobrem (miolo claro) e esfriam sozinhas na beirada."""
    kw = {"dir": "up", "speed": (0.03, 0.06), "drag": 0.93, "gravity": -0.004,
          "turbulence": {"strength": 0.012, "scale": 1.2, "speed": 0.15}, **kw}
    f.particle(name, at=at, essential=essential, sprite=FLAME, frames="life", blend="additive", bright=True, shape=shape,
               offset=offset, life=life, size=[[0, size * 0.55], [0.35, size], [1, size * 0.45]], size_var=0.35, color=BURN,
               alpha=[[0, level], [0.6, 0.85 * level], [1, 0]], **kw)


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
    #  a frente: labaredas que correm do corpo até a borda; umas ficam pelo caminho, então a área toda acende
    _flames(f, "frente", 0, 0.8, ring(0.45), (0, 0.4, 0), (9, 14), burst=34, dir="out", speed=(0.4, 0.5), spread=0.03, drag=0.84)
    _flames(f, "meio", (0, 1), 0.85, sphere(0.5), (0, 0.6, 0), (8, 14), burst=14, rate=6, dir="out", speed=(0.1, 0.36), spread=0.05,
            drag=0.85)
    _flames(f, "sobe", 0, 0.7, sphere(0.4), (0, 1.0, 0), (8, 13), burst=8, speed=(0.06, 0.18), spread=0.04, drag=0.88)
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
    #  focos espalhados e desiguais (não um anel: anel lê como proteção); cada um arde uns ticks
    for i, (ang, far, size, late) in enumerate(((10, 0.84, 0.62, 0), (52, 0.55, 0.5, 1), (88, 0.86, 0.46, 0), (131, 0.78, 0.66, 0),
                                                (168, 0.42, 0.44, 1), (204, 0.87, 0.52, 0), (243, 0.62, 0.6, 0), (281, 0.88, 0.42, 1),
                                                (322, 0.72, 0.56, 0), (300, 0.3, 0.48, 1))):
        x, z = r * far * math.cos(math.radians(ang)), r * far * math.sin(math.radians(ang))
        _flames(f, f"foco_{i}", (late, 5 + late), size, sphere(0.1 + 0.35 * size), (x, 0.18, z), (8, 14), rate=[[0, 1.6], [1, 0.6]],
                essential=i < 7)
    _embers(f, (0, 4), 8, 3, ring(r * 0.8), (0, 0.3, 0), dir="up", speed=(0.04, 0.12), drag=0.96)
    f.particle("fumaca", at=(3, 9), rate=4, sprite=DUST, frames="random", shape=ring(r * 0.75), offset=(0, 0.5, 0),
               life=(16, 26), dir="up", speed=(0.03, 0.08), drag=0.96, size=[[0, 0.22], [1, 0.62]], size_var=0.35,
               color=[[0, "#6a4a3c"], [0.3, "#3e3734"], [1, "#2c2928"]], alpha=smooth([[0, 0], [0.2, 0.4], [1, 0]]))
    return f


def _focus(f, at, rate):
    """Um foco: três labaredas que nascem no MESMO ponto da pele (camadas de mesmo nome sorteiam igual; a QA avisa, e aqui é de
    propósito), a de baixo larga e quente, as de cima menores e mais ligeiras. Soltas, liam como pipoca. Translúcida com brilho
    próprio: somada, ela fica rosa contra o céu e amarela sobre o capim. A cor está na textura; a camada só esfria."""
    for up, size, life, speed, spin, cor, level in ((0.03, 0.34, (15, 21), (0.004, 0.008), (-0.03, 0.03), "#ffffff", 1.0),
                                                    (0.15, 0.29, (13, 18), (0.008, 0.014), (0.05, 0.1), "#fff0e4", 0.95),
                                                    (0.28, 0.2, (11, 16), (0.013, 0.021), (-0.13, -0.07), "#ffd8c4", 0.9)):
        f.particle("foco", at=at, rate=rate, essential=True, sprite=BODY_FLAME, frames="life", bright=True, shape=body_skin(), offset=(0, up, 0),
                   life=life, dir="up", speed=speed, drag=0.96, gravity=-0.001, inherit=0.8, spin=spin,
                   turbulence={"strength": 0.004, "scale": 1.4, "speed": 0.2},
                   size=[[0, size * 0.6], [0.3, size], [0.7, size * 0.9], [1, size * 0.4]], size_var=0.22,
                   color=[[0, cor], [0.55, cor], [1, "#c05a40"]], alpha=[[0, level * 0.4], [0.15, level], [0.65, level * 0.9], [1, 0]])


def body():
    """Queimando no corpo: poucos focos acesos em pontos desiguais da pele (forma `body`: o modelo de verdade, do peixe ao gigante), que se
    apagam e pegam em outro lugar; um fio de fumaça e raras brasas. Já teve uma gola de fogo em volta: anel que cerca o corpo lê
    como buff (escudo), não como dano."""
    f = Fx("burning_body", name="Queimando (corpo)", radius=1.0, length=30, sustain=(4, 24))
    _focus(f, (0, 23), 0.36)
    _embers(f, (0, 23), 0, 0.2, body_skin(), (0, 0.1, 0), dir="up", speed=(0.03, 0.09), drag=0.97)
    f.particle("fumaca", at=(2, 28), rate=0.3, sprite=DUST, frames="random", shape=body_skin(), offset=(0, 0.35, 0),
               life=(18, 28), dir="up", speed=(0.03, 0.06), drag=0.98, size=[[0, 0.1], [1, 0.3]], size_var=0.3,
               color=[[0, "#5a4a42"], [0.3, "#3e3937"], [1, "#2e2c2b"]], alpha=smooth([[0, 0], [0.2, 0.42], [1, 0]]))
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


#  calor -> cor (0 = beirada fria, 1 = miolo); a Bola de Fogo também usa
HEAT = np.array([(96, 16, 16), (186, 50, 18), (234, 98, 24), (253, 150, 40), (255, 186, 66), (255, 228, 132), (255, 252, 222)],
                float)


def _fire(heat, alpha):
    """Pinta um campo de calor 0..1 com a rampa do fogo, em degraus (pixel art), com alfa."""
    k = np.clip(np.floor(np.clip(heat, 0, 1) * len(HEAT)), 0, len(HEAT) - 1).astype(int)
    return Image.fromarray(np.dstack([HEAT[k], np.clip(alpha, 0, 1) * 255]).round().astype(np.uint8), "RGBA")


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


def body_flame_frames(n=8, s=24, seed=23):
    """A labareda da pele: massa de lóbulos que se afina para cima e se desfia, sem contorno. O calor vem em veios do ruído, mais
    quente no pé: vermelho na beirada, laranja no corpo, amarelo só nos veios."""
    rng = np.random.default_rng(seed)
    y, x = (np.mgrid[0:s, 0:s] + 0.5) / s * 2 - 1
    big = _periodic(s, s, 3, 3, rng) + 0.6 * _periodic(s, s, 6, 5, rng)
    fine = _periodic(s, s, 5, 4, rng) + 0.7 * _periodic(s, s, 9, 7, rng)
    big, fine = ((v - v.min()) / (v.max() - v.min()) for v in (big, fine))
    lobes = [(0.0, 0.3, 0.44), (-0.3, 0.42, 0.3), (0.32, 0.36, 0.28), (0.12, -0.1, 0.34), (-0.18, -0.16, 0.27), (0.02, -0.46, 0.2), (0.3, -0.36, 0.13)]
    out = []
    for i in range(n):
        k = i / (n - 1)
        sway = 0.12 * np.sin(2.2 * y + 5 * k)
        d = np.max([q - np.hypot(x - sway - cx, (y - cy) * (0.95 - 0.1 * k)) for cx, cy, q in lobes], 0)
        a = np.clip((d + 0.06 - (0.12 + 0.46 * k) * np.roll(big, -3 * i, axis=0)) / 0.2, 0, 1) * (np.hypot(x, y) < 0.98)
        heat = 0.14 + a * (0.32 + 0.62 * np.roll(fine, -3 * i, axis=0)) + 0.1 * np.clip(y, -1, 1) * a
        heat = _quant(np.clip(heat, 0, 1), 9)
        p = (0, 0.3, 0.6, 0.85, 1)
        rgb = np.dstack([np.interp(heat, p, v) for v in ((140, 206, 242, 255, 255), (22, 56, 108, 164, 204), (6, 10, 18, 46, 92))])
        out.append(_rgba(rgb, _quant(a ** 0.8, 6) * 0.95))
    return out


def flash_texture(s=64):
    """Clarão (aditivo: preto = nada)."""
    y, x = (np.mgrid[0:s, 0:s] + 0.5) / s * 2 - 1
    v = np.clip(1 - np.hypot(x, y), 0, 1) ** 2 * 200
    return Image.fromarray(np.dstack([v, v, v, np.full((s, s), 255.0)]).round().astype(np.uint8), "RGBA")


def textures():
    return {"fire_billow": billow_frames(), "body_flame": body_flame_frames()}


def world_textures():
    return {"fx/fire_flash": flash_texture(), "fx/fire_ground": flash_texture()}
