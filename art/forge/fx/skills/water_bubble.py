"""Bolha d'Água (`water_bubble`), lote do Mago (ficha em `art/forge/fichas/mago_lote.md`): uma bolha que sai da mão, engole o
primeiro mob, o ergue 1 bloco e, no fim, estoura e molha todos em volta.

Visual (`fx()`): água funda e esverdeada, translúcida, com a luz do mundo. O que a separa do escudo arcano e da bola de vidro é a
parede que ondula em lóbulos, os veios de luz que correm nela, o reflexo claro no alto e as bolhinhas subindo por dentro.
A borda lê mais escura porque são duas esferas: a de fora funda, a de dentro (0,87 do raio) clara; na silhueta só sobra a de fora.
Partícula não cresce com o corpo e luz virada para a câmera corta o mob ao meio, então a borda não sai por nenhuma das duas.
- `water_bubble_cast` (na mão): a água se solta num anel de pingos.
- `water_bubble_flight` (preso ao projétil): a bolha pequena, mole, com cauda de água e pingos.
- `water_bubble_hold` (laço preso ao mob; raio de projeto 1 = corpo de 1,8): nasce igual à bolha do voo, onde ela encostou (-x = o lado de
  onde veio: o jogo vira o efeito), estica pelo corpo e fecha em 9 ticks. O corpo só sobe do tick 5 em diante (`rise_at`).
- `water_bubble_tremble` (preso ao mob, por cima do laço, nos últimos 10 ticks): a parede treme e larga água.
- `water_bubble_burst` (raio 2, ranks 1 e 2) e `water_bubble_burst_wide` (raio 3, ranks 3 a 5): a água cai em peso, a coroa abre até o
  raio exato e o chão fica molhado. Nasce no CHÃO embaixo do mob.
"""
from __future__ import annotations

import math

import numpy as np
from PIL import Image

from forge.fx.skills import _mage_skills
from forge.fx.skills.tornado import _periodic, _quant, _rgba
from forge.fx.v2 import Fx, cone, disc, ring, smooth, sphere
from forge.sound import Sound

CONST = {
    "hold": [40, 45, 50, 55, 60],               # já boiando (ticks), fora engolir e subir; 1 s no rank 1 pareceu curto (parada 2)
    "grow": 9,                                  # do contato até a água fechar
    "rise_at": 5,                               # quando a subida começa (já fechou mais da metade)
    "contact": (-0.57, 0.86),                   # onde a bolha do voo encosta, no raio de projeto: para trás e na altura do meio do corpo
    "power": [40, 45, 50, 52, 55],
    "radii": [2.0, 2.25, 2.5, 2.75, 3.0],
    "cooldown": [200, 190, 180, 180, 180],
    "mana": 18,
    "range": 10.0,
    "speed": 0.7,
    "muzzle": (0.7, 0.36, 0.3),                 # frente, baixo do olho, direita
    "eye": 1.62,
    "ball": 0.32,                               # raio da bolha no voo
    "wet_ticks": 160,
    "lift": 1.0,
    "rise": 10,                                 # ticks para erguer o mob
    "tremble": 10,                              # o último meio segundo
    "shell": 1.12,                              # raio da bolha num corpo de 1,8 (o centro dela na metade do corpo)
    "middle": 0.92,
    "recast_rank": 3,
    "second_rank": 5,
    "second_range": 3.0,
    "boss_slow": 20,
    "wide_from": 3,                             # deste rank em diante o estouro é o `_wide`
    "wide_radius": 3.0,
}

DROP, AIRB, CHUNK = "oldstories:water_bubble_drop", "oldstories:water_bubble_air", "oldstories:water_bubble_chunk"
SKIN, DEEP, SHINE = (f"oldstories:water_bubble_{n}" for n in ("skin", "deep", "shine"))
CROWN, WET, FOAMT, TAIL = (f"oldstories:water_bubble_{n}" for n in ("crown", "wet", "foam", "tail"))
MIST = "oldstories:dust_puff"
WATER, LIGHT, FOAM = "#3f9c8c", "#a4e6d2", "#e6fbf2"


def fx():
    c = CONST
    return [cast(), flight(), hold(), tremble(), burst("water_bubble_burst", c["radii"][0]),
            burst("water_bubble_burst_wide", c["wide_radius"])]


def _shell(f, tag, at, radius, middle, level=1.0, wobble=1.0, essential=True):
    """A parede: duas esferas que ondulam e giram ao contrário. `radius` = número ou curva (blocos, com o efeito de raio 1)."""
    pts = radius if isinstance(radius, list) else [[0, radius], [1, radius]]
    top = max(v for _, v in pts)
    lv = level if isinstance(level, list) else [[0, level], [1, level]]
    for name, k, tex, spin, amp, lobes, speed in (("miolo", 0.87, DEEP, -0.03, 0.05, 2, -0.21), ("parede", 1.0, SKIN, 0.045, 0.06, 3, 0.3)):
        f.mesh(f"{tag}_{name}", at=at, essential=essential, form="sphere", segments=28, rings=16, radius=smooth([[t, v * k] for t, v in pts]),
               offset=(0, middle - top * k, 0), spin=spin, ripple={"amp": amp * wobble, "lobes": lobes, "speed": speed * wobble},
               sway={"amp": 0.07 * wobble, "freq": 0.4, "speed": 0.17}, texture=tex, repeat=(1, 1), scroll=(0.004, 0.0),
               blend="translucent", color="#ffffff", alpha=smooth(lv))


def _drops(f, name, at, shape, offset, essential=False, size=0.06, life=(9, 15), gravity=0.045, **kw):
    f.particle(name, at=at, essential=essential, sprite=DROP, frames="random", shape=shape, offset=offset, life=life, gravity=gravity,
               drag=kw.pop("drag", 0.95), collide=True, size=[[0, size], [1, size * 0.7]], size_var=0.45, color="#ffffff",
               alpha=[[0, 1], [0.8, 0.9], [1, 0]], **kw)


def cast():
    m = CONST["muzzle"]
    hand = (m[0], CONST["eye"] - m[1], m[2])
    f = Fx("water_bubble_cast", name="Bolha d'Água: sai da mão", radius=0.6, length=4)
    _drops(f, "anel", 0, cone(55, 0.2), hand, burst=16, essential=True, dir="away", speed=(0.08, 0.2), size=0.045, drag=0.88)
    _drops(f, "escorre", (0, 3), sphere(0.14), hand, rate=2.5, dir="down", speed=(0.0, 0.03), size=0.04)
    f.particle("folha", at=0, burst=6, essential=True, sprite=CHUNK, frames="life", shape=cone(40, 0.2), offset=hand, life=(5, 8), dir="away",
               speed=(0.06, 0.14), drag=0.84, size=[[0, 0.1], [1, 0.2]], size_var=0.3, color="#ffffff", alpha=[[0, 0.85], [0.6, 0.6], [1, 0]])
    f.sound("som_sai", at=0, sound="oldstories:fx.water_bubble_cast", volume=0.8, pitch_var=0.05, source="player")
    return f


def flight():
    """Voo: 0,7 bloco/tick. A bolha abre em 3 ticks, ondula como coisa mole e larga água."""
    b = CONST["ball"]
    a, z = 4, 6
    f = Fx("water_bubble_flight", name="Bolha d'Água: voo", radius=1.0, length=z + 1, sustain=(a, z), hold=10)
    on = (0, z - 1)
    f.ribbon("cauda", at=on, age=4.5, max_length=2.4, min_step=0.12, width=smooth([[0, 0.42], [0.4, 0.26], [1, 0.02]]),
             color=[[0, LIGHT], [0.5, WATER], [1, WATER]], alpha=smooth([[0, 0.85], [0.5, 0.6], [1, 0]]), texture=TAIL, uv_length=1.2, scroll=0.2)
    _shell(f, "bolha", on, [[0, b * 0.45], [(a - 1) / (z - 1), b], [1, b]], 0.0, wobble=1.7)
    f.light("reflexo", at=on, essential=True, texture=SHINE, size=2.1 * b, color="#eafff6", alpha=0.95)
    _drops(f, "pingos", on, sphere(b * 0.7), (-0.1, -0.05, 0), rate=2.6, along_path=True, inherit=0.25, dir="down", speed=(0.0, 0.03), size=0.05)
    f.particle("bolhinhas", at=(2, z - 1), rate=1.2, along_path=True, inherit=0.1, sprite=AIRB, frames="random", roll=False, shape=sphere(b * 0.6), life=(8, 14),
               dir="up", speed=(0.01, 0.03), drag=0.96, size=[[0, 0.03], [1, 0.05]], size_var=0.4, color=FOAM, alpha=[[0, 0.9], [0.8, 0.7], [1, 0]])
    f.sound("som_voo", at=on, loop=True, sound="oldstories:fx.water_bubble_loop", volume=0.45, pitch=1.25)
    return f


def _engulf(t):
    """A bolha no tick `t` desde o contato: (x do centro, y do centro, raio, quanto estica para cima). Nasce igual à do voo, amassa,
    corre pelo corpo esticando, passa um pouco do tamanho e assenta balançando."""
    c = CONST
    R, mid, n, (x0, y0) = c["shell"], c["middle"], c["grow"], c["contact"]
    b = c["ball"] / 1.05                                        # 1,05 = o raio que o jogo passa num corpo de 1,8
    u = min(1.0, max(0.0, (t - 0.5) / n))
    e = u * u * (3 - 2 * u)
    k = max(0.0, t - n)
    swing = math.exp(-k / 3.2) * math.sin(k * 0.95) if t > n else 0.0
    r = b + (R - b) * e
    return x0 * (1 - min(1.0, u * 1.12) ** 1.6), y0 + (mid - y0) * e, r * (1 + 0.055 * swing), 0.42 * math.sin(math.pi * u) ** 1.5 * r - 0.09 * swing


def hold():
    c = CONST
    R, mid, n = c["shell"], c["middle"], c["grow"]
    a, b = 22, 42                                               # o balanço já morreu: daqui em diante nada depende do tick, e a volta não tem emenda
    f = Fx("water_bubble_hold", name="Bolha d'Água: presa no corpo", radius=1.0, length=b + 2, sustain=(a, b), hold=80)      # quem para é o jogo
    #  uma malha só, do contato ao laço: em duas camadas encostadas, a primeira voltava por um quadro a cada volta do laço
    keys = [(t, _engulf(t)) for t in range(a + 1)] + [(b - 1, _engulf(99))]
    T = lambda t: round(t / (b - 1), 5)                         # noqa: E731
    for name, k, tex, spin, amp, lobes, speed in (("miolo", 0.87, DEEP, -0.03, 0.055, 2, -0.24), ("parede", 1.0, SKIN, 0.045, 0.066, 3, 0.34)):
        curve = lambda g: [[T(t), round(g(*v), 4)] for t, v in keys]                    # noqa: E731, B023
        f.mesh(f"bolha_{name}", at=(0, b - 1), essential=True, form="sphere", segments=28, rings=16, radius=curve(lambda x, y, r, h: r * k),
               height=curve(lambda x, y, r, h: h * k),
               move={"x": curve(lambda x, y, r, h: x), "y": curve(lambda x, y, r, h: y - (r + h / 2) * k), "z": 0}, spin=spin,
               ripple={"amp": amp, "lobes": lobes, "speed": speed}, sway={"amp": 0.08, "freq": 0.4, "speed": 0.18}, texture=tex, repeat=(1, 1),
               scroll=(0.004, 0.0), blend="translucent", color="#ffffff", alpha=1.0)
    #  o brilho da bolha do voo se apaga enquanto o da grande acende
    f.light("reflexo_chega", at=(0, 4), essential=True, texture=SHINE, offset=(c["contact"][0] + 0.06, c["contact"][1], 0), size=[[0, 0.64], [1, 0.95]],
            color="#eafff6", alpha=smooth([[0, 0.95], [1, 0]]))
    f.light("reflexo", at=(4, b - 1), essential=True, texture=SHINE, offset=(0, mid, 0), size=[[0, 1.5], [5 / (b - 5), 2.06 * R], [1, 2.06 * R]],
            color="#eafff6", alpha=smooth([[0, 0], [5 / (b - 5), 0.9], [1, 0.9]]))
    f.particle("bolhinhas", at=(5, b - 1), rate=1.3, essential=True, sprite=AIRB, frames="random", roll=False, shape=sphere(R * 0.62), offset=(0, mid - 0.4, 0),
               life=(9, 14), dir="up", speed=(0.035, 0.07), drag=0.99, turbulence={"strength": 0.006, "scale": 0.5, "speed": 0.3},
               size=[[0, 0.028], [1, 0.055]], size_var=0.5, color=FOAM, alpha=[[0, 0], [0.15, 0.95], [0.85, 0.9], [1, 0]])
    #  o contato: uns poucos pingos do lado de onde veio, e a borda que corre pelo corpo larga alguns
    _drops(f, "encosta", 0, sphere(0.2), (c["contact"][0] + 0.1, c["contact"][1], 0), burst=6, essential=True, dir="away", speed=(0.03, 0.07), size=0.045)
    _drops(f, "corre", (2, n), sphere(R * 0.75, inner=R * 0.6), (0, mid - 0.2, 0), rate=0.9, dir="down", speed=(0.01, 0.04), size=0.05)
    _drops(f, "pinga", (a, b - 1), sphere(0.22), (0, mid - R * 0.95, 0), rate=0.25, dir="down", speed=(0.0, 0.02), size=0.055, life=(12, 18))
    f.sound("som_engole", at=0, sound="oldstories:fx.water_bubble_gulp", volume=1.0, pitch_var=0.05, source="player")
    f.sound("som_borbulha", at=(n - 1, b - 1), loop=True, sound="oldstories:fx.water_bubble_loop", volume=0.6)
    return f


def tremble():
    """Por cima do laço, nos últimos 10 ticks: uma segunda parede, frouxa, que salta para fora e volta cada vez mais."""
    c = CONST
    R, mid, n = c["shell"], c["middle"], c["tremble"]
    f = Fx("water_bubble_tremble", name="Bolha d'Água: treme", radius=1.0, length=n)
    pulse = [[0, R], [0.18, R * 1.07], [0.34, R * 0.99], [0.52, R * 1.11], [0.68, R * 1.0], [0.86, R * 1.16], [1, R * 1.1]]
    f.mesh("frouxa", at=(0, n - 1), essential=True, form="sphere", segments=36, rings=16, radius=[[t, v] for t, v in pulse], offset=(0, mid - R * 1.06, 0),
           ripple={"amp": 0.1, "lobes": 5, "speed": 1.7}, sway={"amp": 0.16, "freq": 0.6, "speed": 1.1}, texture=SKIN, repeat=(1, 1),
           scroll=(0.03, 0), blend="translucent", color="#ffffff", alpha=smooth([[0, 0], [0.2, 0.12], [1, 0.2]]))     # fraca: soma com o laço, e o mob tem de aparecer
    _drops(f, "solta", (0, n - 1), sphere(R), (0, mid, 0), rate=[[0, 2], [1, 7]], essential=True, dir="away", speed=(0.03, 0.09), size=0.055)
    f.particle("ferve", at=(0, n - 1), rate=[[0, 2], [1, 5]], sprite=AIRB, frames="random", roll=False, shape=sphere(R * 0.7), offset=(0, mid - 0.2, 0),
               life=(5, 8), dir="up", speed=(0.06, 0.12), size=[[0, 0.03], [1, 0.07]], size_var=0.5, color=FOAM, alpha=[[0, 0.9], [0.8, 0.8], [1, 0]])
    f.sound("som_treme", at=0, sound="oldstories:fx.water_bubble_tremble", volume=0.6, pitch_var=0.04, source="player")
    return f


def burst(ident, r):
    """Estouro, com a origem no chão. O raio exato é da coroa, da espuma e do molhado; o peso é da água que cai do alto."""
    end = 60
    T = lambda t: round(t / (end - 1), 4)                       # noqa: E731
    f = Fx(ident, name="Bolha d'Água: estouro", radius=r, length=end)
    k = r / 2.0
    y0 = 1.7                                                    # o meio do corpo erguido
    #  a casca abre
    f.mesh("casca", at=(0, 3), essential=True, form="sphere", segments=28, rings=14, radius=[[0, 1.15 / r], [1, 1.75 / r]], offset=(0, y0 - 1.3, 0),
           ripple={"amp": 0.16, "lobes": 5, "speed": 1.2}, texture=SKIN, repeat=(1, 1), blend="translucent", color="#ffffff",
           alpha=[[0, 0.9], [0.5, 0.45], [1, 0]])
    #  chão: molhado que fica, espuma que corre até a borda
    f.decal("molhado", at=(0, end - 1), radius=smooth([[0, 0.3], [T(6), 1.0], [1, 1.0]]), search=4, lift=0.012, subdiv=4,
            edge={"noise": 0.07, "scale": 0.8, "soft": 0.14},
            passes=[{"texture": WET, "tile": 2.0, "rim": "none", "color": "#ffffff", "alpha": smooth([[0, 0.2], [T(6), 0.85], [0.6, 0.7], [1, 0]])}])
    f.decal("espuma", at=(0, 15), essential=True, radius=smooth([[0, 0.3], [0.4, 1.0], [1, 1.0]]), search=4, lift=0.02, subdiv=4,
            edge={"noise": 0.0, "soft": 0.03},
            passes=[{"texture": FOAMT, "map": "local", "tile": 1.0, "color": FOAM, "alpha": smooth([[0, 0.3], [0.3, 0.95], [0.6, 0.6], [1, 0]])}])
    #  coroa: duas paredes de água, a de fora vai até o raio
    f.mesh("coroa", at=(0, 12), essential=True, form="funnel", segments=48, rings=8, radius=smooth([[0, 0.4], [0.45, 0.94], [1, 1.0]]),
           height=smooth([[0, 0.35], [0.3, 1.25], [0.65, 0.75], [1, 0.1]]), profile=[[0, 0.86], [0.5, 0.92], [1, 1.0]],
           ripple={"amp": 0.03, "lobes": 7, "speed": 0.2}, spin=0.012, texture=CROWN, repeat=(1, 1), blend="translucent", color="#ffffff",
           alpha=smooth([[0, 0.5], [0.2, 0.95], [0.6, 0.85], [1, 0]]), fade=(0.04, 0.0))
    f.mesh("coroa_dentro", at=(2, 13), form="funnel", segments=40, rings=8, radius=smooth([[0, 0.14], [0.6, 0.55], [1, 0.62]]),
           height=smooth([[0, 0.6], [0.35, 1.5], [1, 0.1]]), profile=[[0, 0.75], [1, 1.0]], ripple={"amp": 0.05, "lobes": 5, "speed": -0.25},
           spin=-0.02, texture=CROWN, repeat=(1, 1), blend="translucent", color=LIGHT, alpha=smooth([[0, 0.9], [0.6, 0.7], [1, 0]]), fade=(0.04, 0.0))
    #  o peso: massas de água que caem do corpo erguido e se abrem no chão
    f.particle("massas", at=0, burst=int(20 * k), essential=True, sprite=CHUNK, frames="life", shape=sphere(0.75), offset=(0, y0, 0), life=(9, 14),
               dir="away", speed=(0.03, 0.12), gravity=0.055, drag=0.95, collide=True, size=[[0, 0.3], [0.7, 0.34], [1, 0.2]], size_var=0.35,
               color="#ffffff", alpha=[[0, 0.95], [0.7, 0.8], [1, 0]])
    _drops(f, "pingos", 0, sphere(0.9), (0, y0, 0), burst=int(44 * k), essential=True, dir="away", speed=(0.08 * k, 0.24 * k), spread=0.03, size=0.075,
           life=(12, 20), gravity=0.05, drag=0.93)
    reach = r * 0.6
    _drops(f, "saltam", (3, 5), ring(r * 0.4), (0, 0.1, 0), rate=int(11 * k), dir="out", speed=(reach * 0.05, reach * 0.1), spread=0.035, size=0.06, life=(10, 16),
           gravity=0.02, drag=0.92)
    f.particle("sobe", at=(2, 4), rate=int(8 * k), sprite=DROP, frames="random", shape=ring(r * 0.75), offset=(0, 0.1, 0), life=(10, 14), dir="up",
               speed=(0.12, 0.26), spread=0.02, gravity=0.04, drag=0.97, collide=True, size=[[0, 0.07], [1, 0.045]], size_var=0.4, color="#ffffff",
               alpha=[[0, 1], [0.8, 0.9], [1, 0]])
    f.particle("nevoa", at=(0, 3), burst=8, rate=4, sprite=MIST, frames="random", shape=disc(r * 0.6), offset=(0, 0.35, 0), life=(12, 20), dir="out",
               speed=(0.02, 0.06), drag=0.9, size=[[0, 0.25], [1, 0.65]], size_var=0.35, color="#bfe6da", alpha=smooth([[0, 0], [0.2, 0.32], [1, 0]]))
    f.camera_shake("tranco", at=(0, 6), intensity=smooth([[0, 0.5], [1, 0]]), range=(3, 10), freq=8, roll=0.1)
    f.sound("som_estouro", at=0, sound="oldstories:fx.water_bubble_burst", volume=1.0, pitch_var=0.05, source="player")
    f.sound("som_estouro_jogo", at=0, sound="minecraft:entity.player.splash.high_speed", volume=0.35, pitch=0.8, pitch_var=0.05, source="player")
    return f


def skill():
    return _mage_skills.water_bubble(CONST)


def sounds():
    return [
        Sound("water_bubble_cast", "bubble", kind="cast", variants=3, gain_db=-5.0, subtitle=("Bolha d'água sai", "Water bubble launches")),
        Sound("water_bubble_gulp", "bubble", kind="gulp", variants=4, gain_db=-4.0, subtitle=("Bolha engole", "Bubble engulfs")),
        Sound("water_bubble_loop", "bubble", kind="loop", variants=1, gain_db=-2.0, subtitle=("Bolha borbulha", "Bubble burbles")),
        Sound("water_bubble_tremble", "bubble", kind="tremble", variants=2, gain_db=-7.0, subtitle=("Bolha treme", "Bubble trembles")),
        Sound("water_bubble_burst", "bubble", kind="burst", variants=4, gain_db=-3.0, subtitle=("Bolha estoura", "Bubble bursts")),
    ]


_BODY = {"yaw": 30, "pitch": 14, "ppb": 90, "center": (0.0, 0.8, 0.0)}
PREVIEW = {
    "water_bubble_cast": {"seed": 5, "view": {"yaw": 30, "pitch": 16, "ppb": 80, "center": (0.6, 1.2, 0.0)}},
    "water_bubble_flight": {"seed": 5, "motion": {"start": (-3.5, 1.2, 0.0), "velocity": (CONST["speed"], 0.0, 0.0), "ticks": 10},
                            "view": {"yaw": 24, "pitch": 14, "ppb": 60, "center": (0.0, 1.0, 0.0)}},
    "water_bubble_hold": {"seed": 5, "view": _BODY},
    "water_bubble_tremble": {"seed": 5, "view": _BODY},
    "water_bubble_burst": {"seed": 5, "area": 2.0, "ground": "#6f8a4a", "view": {"yaw": 30, "pitch": 26, "ppb": 62, "center": (0.0, 0.8, 0.0)}},
    "water_bubble_burst_wide": {"seed": 5, "area": 3.0, "ground": "#6f8a4a", "view": {"yaw": 30, "pitch": 26, "ppb": 48, "center": (0.0, 0.8, 0.0)}},
}


# ================================================================================================== texturas

#  profundidade -> cor (0 = fundo, 1 = espuma)
RAMP = np.array([(14, 62, 60), (22, 86, 80), (34, 116, 104), (56, 150, 130), (104, 194, 168), (168, 230, 208), (232, 252, 242)], float)


def _water(k, alpha):
    i = np.clip(np.floor(np.clip(k, 0, 1) * len(RAMP)), 0, len(RAMP) - 1).astype(int)
    return _rgba(RAMP[i], alpha)


def _grid(w, h):
    return np.meshgrid((np.arange(w) + 0.5) / w, (np.arange(h) + 0.5) / h)


def _norm(n):
    return (n - n.min()) / (n.max() - n.min())


def skin_texture(w=128, h=64, seed=7):
    """A parede (v = 0 no alto): véu fundo com veios de luz tortos, mais claros em cima, como o sol no fundo de um rio."""
    rng = np.random.default_rng(seed)
    U, V = _grid(w, h)
    n = _norm(_periodic(w, h, 7, 4, rng) + 0.5 * _periodic(w, h, 14, 8, rng))
    vein = np.clip(1 - np.abs(n - 0.5) / 0.055, 0, 1)
    m = _norm(_periodic(w, h, 5, 3, rng) + 0.4 * _periodic(w, h, 11, 6, rng))
    vein = np.maximum(vein, 0.6 * np.clip(1 - np.abs(m - 0.5) / 0.04, 0, 1)) * np.clip(1.25 - V, 0.25, 1)
    low = np.clip((V - 0.45) / 0.55, 0, 1)
    return _water(0.30 - 0.18 * low + 0.6 * vein, _quant(0.26 + 0.14 * low + 0.55 * vein, 10))


def deep_texture(w=64, h=32, seed=12):
    """A luz de dentro: manchas largas de água mais clara que passam devagar."""
    rng = np.random.default_rng(seed)
    n = _norm(_periodic(w, h, 3, 2, rng) + 0.5 * _periodic(w, h, 6, 4, rng))
    return _water(0.5 + 0.22 * n, _quant(0.1 + 0.14 * n, 7))


def shine_texture(s=64):
    """Reflexo (aditivo, preto = nada): a janela de luz curva no alto à esquerda, um ponto, e a luz que volta por baixo."""
    y, x = (np.mgrid[0:s, 0:s] + 0.5) / s * 2 - 1
    r, a = np.hypot(x, y), np.degrees(np.arctan2(-y, x))
    da = np.abs((a - 122 + 180) % 360 - 180)
    v = np.clip((0.085 * np.clip(1 - (da / 34) ** 2, 0, 1) - np.abs(r - 0.76)) / 0.03, 0, 1)
    db = np.abs((a - 72 + 180) % 360 - 180)
    v = np.maximum(v, 0.8 * np.clip((0.045 * np.clip(1 - (db / 9) ** 2, 0, 1) - np.abs(r - 0.77)) / 0.03, 0, 1))
    dc = np.abs((a + 62 + 180) % 360 - 180)
    v = np.maximum(v, 0.32 * np.clip((0.05 * np.clip(1 - (dc / 46) ** 2, 0, 1) - np.abs(r - 0.86)) / 0.04, 0, 1))
    #  a água ondula: a janela sai rasgada em pedaços, senão lê como bola de vidro
    n = _norm(_periodic(s, s, 9, 9, np.random.default_rng(3)) + 0.5 * _periodic(s, s, 18, 18, np.random.default_rng(4)))
    v = _quant(v * np.clip((n - 0.3) / 0.22, 0, 1), 6) * 255
    return _rgba(np.dstack([v * 0.93, v, v * 0.97]), np.ones((s, s)))


def crown_texture(w=192, h=48, seed=21):
    """A coroa (v = 0 no alto): parede de água com pontas desiguais e pingos que se soltam delas."""
    rng = np.random.default_rng(seed)
    U, V = _grid(w, h)
    y = 1 - V
    top = np.full_like(U, 0.34)
    for _ in range(22):
        c0, hw, tall = rng.random(), rng.uniform(0.012, 0.03), rng.uniform(0.15, 0.62)
        d = np.abs((U - c0 + 0.5) % 1.0 - 0.5) / hw
        top = np.maximum(top, 0.3 + tall * np.clip(1 - d, 0, 1) ** 0.8)
    inside = y < top
    n = _norm(_periodic(w, h, 16, 3, rng) + 0.5 * _periodic(w, h, 32, 6, rng))
    edge = np.clip(1 - (top - y) / 0.09, 0, 1)
    k = 0.28 + 0.3 * n * y + 0.75 * edge ** 1.5 + 0.35 * np.clip(1 - np.abs(n - 0.5) / 0.05, 0, 1)
    alpha = np.where(inside, 0.5 + 0.25 * n + 0.5 * edge, 0)
    for _ in range(26):
        cx, cy, rr = rng.random(), rng.uniform(0.02, 0.4), rng.uniform(1.0, 2.0)
        hit = np.hypot(((U - cx + 0.5) % 1.0 - 0.5) * w, (V - cy) * h) < rr
        alpha, k = np.where(hit, 0.95, alpha), np.where(hit, 0.8, k)
    return _water(k, _quant(np.clip(alpha, 0, 1), 8))


def foam_texture(n=192, seed=33):
    """A espuma que corre (decalque local): o aro irregular na borda exata e rasgos de espuma atrás dele."""
    rng = np.random.default_rng(seed)
    y, x = (np.mgrid[0:n, 0:n] + 0.5) / n * 2 - 1
    r, a = np.hypot(x, y), np.arctan2(y, x)
    wob = sum(rng.uniform(0.4, 1) * np.sin(q * a + rng.uniform(0, 6)) for q in (6, 9, 14, 23)) / 2.5
    noise = _norm(_periodic(n, n, 14, 14, rng) + 0.6 * _periodic(n, n, 28, 28, rng))
    rim = np.clip((r - (0.9 + 0.035 * wob)) / 0.02, 0, 1) * np.clip((0.99 - r) / 0.012, 0, 1)
    lace = np.clip(1 - np.abs(noise - 0.5) / 0.05, 0, 1) * np.clip((r - 0.35) / 0.5, 0, 1) * (r < 0.95)
    v = np.maximum(rim, 0.75 * lace)
    return _rgba(np.full((n, n, 3), 255.0), _quant(v, 6))


def wet_texture(s=32, seed=29):
    """Chão molhado: escurece e puxa para o verde, com poças mais lisas e um brilho raro."""
    rng = np.random.default_rng(seed)
    n = _norm(_periodic(s, s, 3, 3, rng) + 0.5 * _periodic(s, s, 7, 7, rng))
    pool = n > 0.62
    rgb = np.where(pool[..., None], (18, 58, 54), (12, 30, 26)).astype(float)
    glint = np.clip(1 - np.abs(n - 0.8) / 0.03, 0, 1) > 0.4
    rgb[glint] = (150, 214, 196)
    return _rgba(rgb, np.where(glint, 0.55, 0.42 + 0.22 * _quant(n, 5)))


def tail_texture(w=16, h=32, seed=23):
    """A água que fica para trás (u atravessa, v corre): borda clara, miolo fundo, fios."""
    rng = np.random.default_rng(seed)
    U, V = _grid(w, h)
    d = np.abs(U - 0.5) * 2
    edge = 0.78 + 0.16 * np.sin(2 * math.pi * (V + rng.random())) * np.where(U > 0.5, 1, -1)
    k = 0.72 + 0.3 * np.clip(1 - np.abs(d - 0.7) / 0.18, 0, 1) + 0.14 * np.sin(2 * math.pi * (2 * V + U * 2))
    v = np.clip(k, 0, 1) * 255
    return _rgba(np.dstack([v, v, v]), np.clip((edge - d) / 0.2, 0, 1) * 0.8)


def drop_frames(s=8, seed=5):
    """Pingo de água funda: contorno escuro, corpo verde, um brilho."""
    rng = np.random.default_rng(seed)
    y, x = np.mgrid[0:s, 0:s] + 0.5
    out = []
    for i in range(4):
        rx, ry = rng.uniform(2.0, 2.8), rng.uniform(2.4, 3.6)
        d = np.hypot((x - s / 2) / rx, (y - s / 2) / ry)
        k = 0.62 - 0.35 * d ** 2 + 0.1 * (y < s / 2)
        glint = np.hypot(x - s / 2 + rx * 0.35, y - s / 2 + ry * 0.4) < 0.9
        out.append(_water(np.where(glint, 1.0, k), np.where(d <= 1, 0.92, 0)))
    return out


def air_frames(s=8):
    """Bolhinha de ar dentro d'água: anel claro, miolo quase vazio, brilho no canto."""
    y, x = np.mgrid[0:s, 0:s] + 0.5
    out = []
    for r in (3.4, 2.7, 3.0):
        d = np.hypot(x - s / 2, y - s / 2)
        a = np.where(np.abs(d - r + 0.5) < 0.62, 0.9, np.where(d < r, 0.16, 0))
        a[(np.hypot(x - s / 2 + 1.1, y - s / 2 + 1.1) < 0.8)] = 1.0
        out.append(_rgba(np.full((s, s, 3), 255.0), a))
    return out


def chunk_frames(n=8, s=32, seed=41):
    """Massa de água que se rasga pela vida: contorno torto pelo ruído, sombreada como volume (claro no alto à esquerda, fundo
    embaixo). Sem beirada clara em volta: contorno inteiro lia como trevo recortado."""
    rng = np.random.default_rng(seed)
    y, x = (np.mgrid[0:s, 0:s] + 0.5) / s * 2 - 1
    wx, wy = (_norm(_periodic(s, s, 3, 3, rng)) - 0.5 for _ in range(2))
    noise = _norm(_periodic(s, s, 5, 5, rng) + 0.6 * _periodic(s, s, 10, 10, rng))
    out = []
    for i in range(n):
        q = i / (n - 1)
        px, py = (x + 0.7 * wx) / (0.62 + 0.2 * q), (y + 0.7 * wy) / (0.5 + 0.14 * q)
        d = 1 - np.hypot(px, py) - (0.25 + 1.0 * q) * np.roll(noise, i, axis=0) + 0.12
        gy, gx = np.gradient(d)
        light = np.clip((gx + 1.4 * gy) * 5, -1, 1)
        inside = np.clip(d / 0.1, 0, 1)
        spark = np.clip(1 - np.abs(noise - 0.42) / 0.05, 0, 1) * (d > 0.15)
        out.append(_water(0.52 + 0.24 * light + 0.35 * spark, _quant(inside * (0.62 + 0.25 * np.abs(light)), 6)))
    return out


def textures():
    from forge.fx.skills.tornado import dust_frames
    return {"water_bubble_drop": drop_frames(), "water_bubble_air": air_frames(), "water_bubble_chunk": chunk_frames(), "dust_puff": dust_frames()}


def world_textures():
    return {"fx/water_bubble_skin": skin_texture(), "fx/water_bubble_deep": deep_texture(), "fx/water_bubble_shine": shine_texture(),
            "fx/water_bubble_crown": crown_texture(), "fx/water_bubble_foam": foam_texture(),
            "fx/water_bubble_wet": wet_texture(), "fx/water_bubble_tail": tail_texture()}
