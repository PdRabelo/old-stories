"""Vento do mundo (`wind_field`, `wind_sea`), migração V2 dos ambientes do V1 (data/.../ambient/*.json): a rajada que
atravessa o jogador. Não é skill (sem `skill()`): o `AmbientEffect` toca o efeito pelo `FxNet`, com a origem **a
barlavento** do jogador (`distance` do JSON, 7 blocos) e a frente na direção do vento do mundo.

Nada acende: é o ar. Uma coluna de partículas nasce na origem e corre para a frente; a palha/pólen (campo) ou o sal e
as gotas (mar) viajam os ~9 blocos até o jogador, com turbulência, e um sopro de vento chega junto. Orçamento baixo
(raro e de fundo; nenhuma camada `essential`: em qualidade baixa some inteiro).
"""
from __future__ import annotations

import numpy as np
from PIL import Image

from forge.fx.v2 import Fx, column, smooth
from forge.sound import Sound

CONST = {
    "emit": 10,             # ticks emitindo (o V1 emitia 14)
    "life": (18, 26),       # vida das partículas: a ~0,45 bloco/tick, ~10 blocos (a origem fica a 7 do jogador)
    "speed": (0.38, 0.55),
    "width": 3.2,           # raio da coluna (largura da cortina ~6,4 blocos)
    "height": 2.0,
}

STRAW = "oldstories:wind_straw"
DUST = "oldstories:dust_puff"
SPRAY = "oldstories:water_spray"
DRIP = "oldstories:water_drip"


def fx():
    return [field(), sea()]


def _gust(f, name, sound, volume):
    f.sound(name, at=0, sound=sound, volume=volume, offset=(5.0, 1.2, 0.0), pitch_var=0.05)


def field():
    c = CONST
    f = Fx("wind_field", name="Vento do campo", radius=4.0, length=c["emit"] + c["life"][1] + 4)
    f.particle("palha", at=(0, c["emit"] - 1), rate=5, sprite=STRAW, frames="random",
               shape=column(c["width"], c["height"]), offset=(0, 0.2, 0), life=c["life"], dir="forward",
               speed=c["speed"], spread=0.05, drag=0.99, gravity=-0.0005,
               turbulence={"strength": 0.03, "scale": 0.8, "speed": 0.3}, spin=(-0.2, 0.2),
               size=[[0, 0.07], [1, 0.07]], size_var=0.3, color="#cdbb7a",
               alpha=smooth([[0, 0], [0.15, 0.85], [0.8, 0.85], [1, 0]]))
    f.particle("polen", at=(0, c["emit"] - 1), rate=3, sprite=DUST, frames="random",
               shape=column(c["width"] * 0.9, c["height"] * 0.8), offset=(-0.4, 0.2, 0), life=c["life"],
               dir="forward", speed=(c["speed"][0] * 0.8, c["speed"][1] * 0.8), drag=0.99,
               turbulence={"strength": 0.02, "scale": 0.7, "speed": 0.3},
               size=[[0, 0.25], [1, 0.5]], size_var=0.3, color="#e8e2b0",
               alpha=smooth([[0, 0], [0.2, 0.2], [0.8, 0.2], [1, 0]]))
    _gust(f, "som_vento", "oldstories:fx.wind_field_gust", 0.45)
    return f


def sea():
    c = CONST
    f = Fx("wind_sea", name="Brisa do mar", radius=4.0, length=c["emit"] + c["life"][1] + 4)
    f.particle("sal", at=(0, c["emit"] - 1), rate=5, sprite=SPRAY, frames="random",
               shape=column(c["width"], c["height"] * 0.9), offset=(0, 0.2, 0), life=c["life"], dir="forward",
               speed=(c["speed"][0] * 1.1, c["speed"][1] * 1.1), drag=0.99,
               turbulence={"strength": 0.03, "scale": 0.8, "speed": 0.3},
               size=[[0, 0.14], [1, 0.3]], size_var=0.3, color="#cfeaf0",
               alpha=smooth([[0, 0], [0.15, 0.5], [0.8, 0.45], [1, 0]]))
    f.particle("gotas", at=(0, c["emit"] - 1), rate=3, sprite=DRIP, frames="random",
               shape=column(c["width"], c["height"]), offset=(0, 0.4, 0), life=c["life"], dir="forward",
               speed=(c["speed"][0] * 1.2, c["speed"][1] * 1.2), drag=0.99, gravity=0.004,
               size=[[0, 0.04], [1, 0.035]], size_var=0.3, color="#ffffff",
               alpha=smooth([[0, 0], [0.15, 0.9], [0.8, 0.9], [1, 0]]))
    f.particle("bruma", at=(0, c["emit"] - 1), rate=2, sprite=DUST, frames="random",
               shape=column(c["width"] * 0.9, 1.2), offset=(-0.6, 0.1, 0), life=c["life"], dir="forward",
               speed=(c["speed"][0] * 0.8, c["speed"][1] * 0.8), drag=0.99,
               size=[[0, 0.3], [1, 0.6]], size_var=0.3, color="#d6eaf2",
               alpha=smooth([[0, 0], [0.2, 0.16], [0.8, 0.16], [1, 0]]))
    _gust(f, "som_brisa", "oldstories:fx.wind_sea_gust", 0.5)
    return f


def sounds():
    return [
        Sound("wind_field_gust", "wind", kind="gust", variants=3, speed=0.8, size=1.0,
              subtitle=("Vento sopra", "Wind gusts")),
        Sound("wind_sea_gust", "wind", kind="gust", variants=3, speed=1.15, size=0.85,
              subtitle=("Brisa do mar", "Sea breeze")),
    ]


PREVIEW = {
    "wind_field": {"seed": 4, "view": {"yaw": 55, "pitch": 16, "ppb": 38, "center": (6.0, 0.6, 0.0)},
                   "ground": "#6f8a4a"},
    "wind_sea": {"seed": 4, "view": {"yaw": 55, "pitch": 16, "ppb": 38, "center": (6.0, 0.6, 0.0)},
                 "ground": "#d8c89a"},
}


def straw_frames(n=4, s=8, seed=71):
    """Palha e folha seca: um traço fino torto de 5 a 7 pixels (a cor vem da camada), claro numa ponta."""
    rng = np.random.default_rng(seed)
    out = []
    for _ in range(n):
        a = np.zeros((s, s, 4), np.uint8)
        x, y = rng.integers(1, 3), rng.integers(1, s - 1)
        dy = rng.choice([-1, 0, 0, 1])
        for i in range(rng.integers(5, 7)):
            if 0 <= y < s and x < s:
                light = 255 if i < 2 else 215
                a[int(y), int(x)] = (light, light, light, 255)
            x += 1
            if rng.random() < 0.45:
                y += dy
        out.append(Image.fromarray(a, "RGBA"))
    return out


def textures():
    return {"wind_straw": straw_frames()}
