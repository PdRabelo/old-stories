"""Grito de chamada da Gárgula de Torre (`rally_cry`): o visual que o jogador lê como "ela chamou o bando".
Não é skill (sem `skill()`): o JSON do mob aponta o anel no campo `"fx"` do `rally_cry` e o bufe no `"effect"`
(`oldstories:ember_call`, com o visual do corpo em `status_fx`). Dano, alerta e coleira são do Java
(`RallyCryAbility`, `GeoRpgMob`); aqui só o que se vê.

1. `gargoyle_rally` (tocado no impacto do grito, ROAR_H da animação `roar`): do peito da grande sai um anel de brasa
   que corre pelo chão até o raio do grito (28 blocos) em 0,7 s, com um segundo anel branco-quente mais fino logo
   atrás, uma explosão de brasas, um clarão no peito, um clarão curto na tela de quem está perto e um tremor.
2. `ember_call_body` (status Brasa chamada, preso ao corpo de quem atendeu): brasas subindo do corpo todo e uma luz
   laranja em volta, enquanto durar o bufe (8 s); quando acaba, as últimas brasas sobem e a luz apaga.
3. A linha de brasa da grande até cada atendida NÃO é efeito V2 (o motor não tem camada que ligue duas entidades):
   sai do servidor como poeira e faíscas (`link` do `rally_cry`).
"""
from __future__ import annotations

import numpy as np
from PIL import Image

from forge.fx.v2 import Fx, column, sphere

CONST = {
    "reach": 28.0,          # raio do grito de jogo (RallyCryAbility.radius): o anel corre até aqui
    "ring": 14,             # ticks do anel de fora até o raio (0,7 s)
    "length": 28,           # duração do efeito do grito (a cauda das brasas)
    "aura": 30,             # duração do efeito do corpo, com o trecho que se repete (0..19)
    "chest": 1.3,           # altura do peito da grande (blocos, a partir dos pés)
}

GLOW = "oldstories:fx_glow"
RING = "oldstories:gargoyle_ring"
EMBER = "#ff8a3a"
HOT = "#ffd9a0"


def fx():
    return [rally(), body()]


def rally():
    c = CONST
    ring, chest = c["ring"], c["chest"]
    f = Fx("gargoyle_rally", name="Gárgula: grito de chamada", radius=c["reach"], length=c["length"])
    # o anel de brasa que corre até o fim do alcance do grito: é ele que diz "chamou todos num raio"
    f.mesh("anel", at=(0, ring + 4), essential=True, form="ring", segments=56, rings=2, inner=0.9,
           radius=[[0, 0.02], [ring / (ring + 4), 1.0], [1, 1.0]], offset=(0, chest, 0), texture=RING,
           repeat=(1, 1), blend="additive", color=EMBER, alpha=[[0, 1], [0.7, 0.9], [1, 0]])
    f.mesh("anel_quente", at=(2, ring + 6), form="ring", segments=56, rings=2, inner=0.94,
           radius=[[0, 0.02], [ring / (ring + 4), 0.96], [1, 0.98]], offset=(0, chest + 0.05, 0), texture=RING,
           repeat=(1, 1), blend="additive", color=HOT, alpha=[[0, 1], [0.6, 0.8], [1, 0]])
    f.particle("explosao", at=0, burst=110, sprite=GLOW, frames="random", blend="additive", shape=sphere(0.25),
               offset=(0, chest, 0), life=(14, 24), dir="out", speed=(0.45, 1.1), spread=0.15, drag=0.06,
               size=[[0, 0.2], [1, 0.04]], size_var=0.4, color=EMBER, alpha=[[0, 1], [0.7, 0.8], [1, 0]])
    f.particle("brasas", at=(2, ring + 8), rate=[[0, 6], [1, 0]], sprite=GLOW, frames="random", blend="additive",
               shape=sphere(0.5), offset=(0, chest, 0), life=(16, 26), dir="up", speed=(0.04, 0.12), spread=0.5,
               gravity=-0.004, turbulence={"strength": 0.01, "scale": 1.2, "speed": 0.05},
               size=[[0, 0.1], [1, 0.02]], size_var=0.4, color=EMBER, alpha=[[0, 1], [0.8, 0.8], [1, 0]])
    f.light("clarao", at=(0, 16), size=[[0, 3.0], [0.15, 11.0], [1, 4.0]], offset=(0, chest, 0), color=EMBER,
            alpha=[[0, 0.9], [0.2, 0.9], [1, 0]], flicker=0.15)
    f.screen("clarao_tela", at=(0, 8), flash=True, range=(6.0, 24.0), color="#ff9a40", alpha=[[0, 0.3], [1, 0]])
    f.camera_shake("tremor", at=(0, 14), intensity=[[0, 1.6], [0.4, 0.8], [1, 0]], range=(4.0, 26.0), freq=1.0)
    return f


def body():
    c = CONST
    f = Fx("ember_call_body", name="Brasa chamada (corpo)", radius=1.0, length=c["aura"], sustain=(0, 20))
    f.particle("brasas", at=(0, 19), essential=True, rate=3.0, sprite=GLOW, frames="random", blend="additive",
               shape=column(0.35, 1.1), offset=(0, 0.05, 0), life=(14, 22), dir="up", speed=(0.015, 0.04),
               turbulence={"strength": 0.004, "scale": 1.0, "speed": 0.05},
               size=[[0, 0.11], [1, 0.03]], size_var=0.35, color=EMBER, alpha=[[0, 0], [0.2, 1], [1, 0]])
    f.light("brilho", at=(0, 19), size=2.8, offset=(0, 0.55, 0), color="#ff7a2a", alpha=[[0, 0.42], [1, 0.42]],
            flicker=0.25)
    f.particle("ultimas", at=(20, 29), rate=[[0, 1.2], [1, 0]], sprite=GLOW, frames="random", blend="additive",
               shape=column(0.3, 1.0), offset=(0, 0.05, 0), life=(12, 18), dir="up", speed=(0.015, 0.035),
               size=0.05, color=EMBER, alpha=[[0, 1], [1, 0]])
    return f


def status_fx():
    return {"ember_call": {"tint": {"color": "#ff7a2a", "alpha": 0.3, "below": 1.0, "fade": 0.05},
                           "fx": "oldstories:ember_call_body"}}


# ================================================================================================== texturas

def ring_texture():
    """Faixa de brasa para o anel deitado (aditiva: preto = nada). O `v` corre do raio de dentro ao de fora: núcleo
    quente no meio, brasa nas bordas, bem macia, com variação ao longo do anel para não parecer um aro liso."""
    w, h = 32, 64
    v = (np.arange(h) + 0.5) / h
    band = np.exp(-(((v - 0.55) / 0.2) ** 2)) ** 1.5
    core = np.exp(-(((v - 0.58) / 0.07) ** 2))
    u = (np.arange(w) + 0.5) / w
    rng = np.random.default_rng(11)
    wobble = 0.8 + 0.2 * np.sin(u * 2 * np.pi * 6)[None, :] + 0.08 * rng.random((1, w))
    ember = np.array([1.0, 0.55, 0.22])
    hot = np.array([1.0, 0.92, 0.7])
    rgb = (band[:, None, None] * wobble[..., None] * ember[None, None, :]
           + core[:, None, None] * wobble[..., None] * hot[None, None, :] * 0.8)
    out = np.clip(rgb, 0, 1)
    return Image.fromarray((out * 255).astype(np.uint8), "RGB").convert("RGBA")


def ember_icon():
    """Ícone do efeito Brasa chamada (36x36, desenhado em 18 e dobrado): uma brasa acesa com uma chama."""
    s = 18
    y, x = np.mgrid[0:s, 0:s] + 0.5
    coal = ((x - 9) / 5.2) ** 2 + ((y - 11) / 4.4) ** 2 <= 1
    flame = (np.abs(x - 9) < 3.2 - 0.5 * np.maximum(0, 9 - y)) & (y > 4) & (y < 11)
    shape = coal | flame
    rgb = np.zeros((s, s, 3), np.float32)
    t = np.clip((y - 4) / 10, 0, 1)
    rgb[...] = (np.array([1.0, 0.85, 0.45]) * (1 - t)[..., None] + np.array([0.75, 0.22, 0.08]) * t[..., None])
    pad = np.pad(shape, 1)
    edge = pad[:-2, 1:-1] | pad[2:, 1:-1] | pad[1:-1, :-2] | pad[1:-1, 2:]
    rim = edge & ~shape
    rgba = np.zeros((s, s, 4), np.uint8)
    rgba[shape, :3] = (rgb[shape] * 255).astype(np.uint8)
    rgba[shape, 3] = 255
    rgba[rim] = (60, 20, 10, 255)
    return Image.fromarray(rgba, "RGBA").resize((36, 36), Image.NEAREST)


def world_textures():
    return {"fx/gargoyle_ring": ring_texture(), "mob_effect/ember_call": ember_icon()}


PREVIEW = {
    "gargoyle_rally": {"seed": 4, "view": {"yaw": 28, "pitch": 38, "ppb": 11, "center": (0.0, 0.8, 0.0)},
                       "ground": "#6f7f5a", "radius": CONST["reach"]},
    "ember_call_body": {"seed": 4, "view": {"yaw": 28, "pitch": 12, "ppb": 90, "center": (0.0, 0.6, 0.0)},
                        "ground": "#6f7f5a"},
}
