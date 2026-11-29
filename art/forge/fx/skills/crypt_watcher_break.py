"""Estouro da segunda fase do Vigia do Sepulcro (`crypt_watcher`): o sinal visual de que a luta mudou.

Não é skill: o JSON do mob aponta este efeito em `model.phases.burst_fx` (`art/forge/mobs/crypt_watcher.py`) e o
Java o toca no tick do estouro (`GeoRpgMob.burst`), junto com o grito, o empurrão e a textura rachada.

O que se vê: clarão violeta na tela, tremor forte, uma luz que estoura no olho, uma casca de energia que cresce em
volta do corpo, dois anéis que correm pelo ar até o raio do empurrão e uma chuva de brasas violeta.
"""
from __future__ import annotations

from PIL import Image

from forge.fx.skills.gargoyle_rally import ring_texture
from forge.fx.v2 import Fx, sphere

CONST = {
    "reach": 7.0,        # o mesmo raio do empurrão (model.phases.push_radius)
    "ring": 12,          # ticks do anel até o raio
    "length": 40,
    "eye": 1.95,         # altura do olho do Vigia, em blocos a partir dos pés
}

GLOW = "oldstories:fx_glow"
RING = "oldstories:crypt_ring"
PINK = "#ff4fb4"
HOT = "#ffd6f0"
DEEP = "#7a1c8c"


def fx():
    return [burst()]


def burst():
    c = CONST
    ring, eye = c["ring"], c["eye"]
    f = Fx("crypt_watcher_break", name="Vigia do Sepulcro: segunda fase", radius=c["reach"], length=c["length"])
    f.mesh("anel", at=(0, ring + 5), essential=True, form="ring", segments=56, rings=2, inner=0.86,
           radius=[[0, 0.05], [ring / (ring + 5), 1.0], [1, 1.04]], offset=(0, eye, 0), texture=RING,
           repeat=(1, 1), blend="additive", color=PINK, alpha=[[0, 1], [0.7, 0.85], [1, 0]])
    f.mesh("anel_quente", at=(3, ring + 8), form="ring", segments=56, rings=2, inner=0.92,
           radius=[[0, 0.05], [ring / (ring + 5), 0.92], [1, 0.95]], offset=(0, eye - 0.5, 0), texture=RING,
           repeat=(1, 1), blend="additive", color=HOT, alpha=[[0, 1], [0.6, 0.75], [1, 0]])
    f.mesh("casca", at=(0, 12), essential=True, form="sphere", segments=28, rings=14,
           radius=[[0, 0.12], [0.45, 0.42], [1, 0.55]], offset=(0, eye, 0), texture=RING, repeat=(3, 2),
           scroll=(0.02, 0.04), blend="additive", color=DEEP, alpha=[[0, 0.9], [0.4, 0.55], [1, 0]])
    f.particle("explosao", at=0, burst=130, essential=True, sprite=GLOW, frames="random", blend="additive",
               shape=sphere(0.6), offset=(0, eye, 0), life=(14, 26), dir="out", speed=(0.35, 0.9), spread=0.2,
               drag=0.07, size=[[0, 0.22], [1, 0.04]], size_var=0.4, color=PINK, alpha=[[0, 1], [0.7, 0.8], [1, 0]])
    f.particle("brasas", at=(4, 30), rate=[[0, 7], [1, 0]], sprite=GLOW, frames="random", blend="additive",
               shape=sphere(1.4), offset=(0, eye, 0), life=(18, 30), dir="up", speed=(0.02, 0.09), spread=0.7,
               gravity=0.006, turbulence={"strength": 0.012, "scale": 1.2, "speed": 0.05},
               size=[[0, 0.11], [1, 0.02]], size_var=0.4, color=PINK, alpha=[[0, 1], [0.8, 0.8], [1, 0]])
    f.light("clarao", at=(0, 22), size=[[0, 3.0], [0.12, 12.0], [1, 4.0]], offset=(0, eye, 0),
            color=[[0, "#ffffff"], [0.3, HOT], [1, PINK]], alpha=[[0, 1], [0.25, 0.85], [1, 0]], flicker=0.15)
    f.screen("clarao_tela", at=(0, 10), flash=True, range=(8.0, 26.0),
             color=[[0, "#ffd6f0"], [1, "#b2308c"]], alpha=[[0, 0.5], [0.35, 0.28], [1, 0]])
    f.camera_shake("tremor", at=(0, 26), intensity=[[0, 3.0], [0.4, 1.5], [1, 0]], range=(8.0, 28.0), freq=8,
                   roll=0.5)
    return f


def world_textures():
    r, g, b, a = ring_texture().split()
    return {"fx/crypt_ring": Image.merge("RGBA", (r, b, g, a))}      # a brasa laranja vira violeta


PREVIEW = {
    "crypt_watcher_break": {"seed": 4, "view": {"yaw": 28, "pitch": 28, "ppb": 28, "center": (0.0, 1.6, 0.0)},
                            "ground": "#4d4a52"},
}
