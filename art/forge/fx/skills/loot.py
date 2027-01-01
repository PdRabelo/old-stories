"""A peça boa caída no chão (docs/REFINO.md 6.1): não é skill. `client/LootLight.java` acende o laço em cima do item e o solta quando alguém pega.

A cor é a da qualidade, a mesma das cantoneiras da mochila; a forma cresce com ela, para se ler sem depender de cor:
- boa (`loot_fine`): só umas fagulhas verdes subindo do chão;
- excelente (`loot_excellent`): um fio de luz azul da altura de uma pessoa, com fagulhas;
- obra-prima (`loot_masterwork`): a coluna ocre mais alta, o chão aceso em volta e brasas.
`*_drop`: o instante em que ela cai (clarão curto e o som da peça batendo no chão, com o sino por cima).
"""
from __future__ import annotations

import numpy as np
from PIL import Image

from forge.fx.v2 import Fx, disc, ring, smooth
from forge.sound import Sound

CONST = {"from": 10, "to": 50, "end": 62}

GLOW, BEAM, POOL = "oldstories:fx_glow", "oldstories:loot_beam", "oldstories:light_glow"
GREEN, BLUE, OCHRE = "#8fce6a", "#4c86f0", "#f0b552"


def world_textures():
    """O fio de luz: forte no pé e sumindo para cima, com veios verticais quase parados. Preto = nada (a luz soma)."""
    h, w = 64, 32
    y = (np.arange(h) + 0.5) / h                       # 0 em cima
    rng = np.random.default_rng(5)
    veins = 0.82 + 0.18 * np.convolve(np.tile(rng.random(w), 3), np.ones(3) / 3, "same")[w:2 * w]
    v = np.clip((y ** 1.7) * np.clip((1 - y) / 0.06, 0.55, 1), 0, 1)[:, None] * veins[None, :]
    rgba = np.zeros((h, w, 4), np.uint8)
    rgba[..., :3] = np.round(v * 255).astype(np.uint8)[..., None]
    rgba[..., 3] = 255
    return {"fx/loot_beam": Image.fromarray(rgba, "RGBA")}


def breath(peak, low=0.72):
    """Entra, respira no laço (o fim do laço é igual ao começo) e sai."""
    c = CONST
    return smooth([[0, 0], [c["from"] / c["end"], peak], [(c["from"] + c["to"]) / 2 / c["end"], peak * low], [c["to"] / c["end"], peak], [1, 0]])


def held(ident, name, color, beam=None, motes=0.2, pool=0.5, embers=0.0):
    c = CONST
    f = Fx(ident, name=name, radius=0.5, length=c["end"], sustain=(c["from"], c["to"]))
    f.light("chao", at=(0, c["end"]), essential=True, texture=POOL, size=pool, offset=(0, 0.12, 0), color=color, alpha=breath(0.55))
    f.particle("fagulhas", at=(0, c["to"]), rate=motes, essential=True, sprite=GLOW, blend="additive", bright=True, shape=disc(0.3), offset=(0, 0.06, 0),
               life=(22, 34), dir="up", speed=(0.014, 0.03), size=[[0, 0.05], [0.3, 0.065], [1, 0.02]], size_var=0.3, color=color,
               alpha=smooth([[0, 0], [0.15, 1], [1, 0]]))
    if beam:
        height, radius = beam
        for part, k, a in (("fio", 0.38, 0.95), ("luz", 1.0, 0.5)):
            f.mesh(part, at=(0, c["end"]), essential=True, form="cylinder", segments=10, rings=4, radius=radius * k, height=height * (1 if k == 1 else 0.86),
                   profile=[[0, 1], [0.5, 0.8], [1, 0.45]], texture=BEAM, blend="additive", bright=True, color=color, soft=0.9, alpha=breath(a),
                   offset=(0, 0.02, 0))
    if embers:
        f.particle("brasas", at=(0, c["to"]), rate=embers, sprite=GLOW, blend="additive", bright=True, shape=disc(0.62), offset=(0, 0.1, 0), life=(26, 40),
                   dir="up", speed=(0.02, 0.045), size=[[0, 0.06], [1, 0.02]], size_var=0.4, color="#ffe2a0", alpha=smooth([[0, 0], [0.15, 1], [1, 0]]))
    return f


def drop(ident, name, color, sound, size):
    f = Fx(ident, name=name, radius=0.8, length=16)
    f.light("clarao", at=(0, 9), essential=True, texture=POOL, size=[[0, size * 0.5], [0.25, size], [1, size * 0.7]], offset=(0, 0.25, 0), color=color,
            alpha=smooth([[0, 0.9], [1, 0]]))
    f.particle("estouro", at=0, burst=14, essential=True, sprite=GLOW, blend="additive", bright=True, shape=ring(0.1), offset=(0, 0.1, 0), life=(8, 15), dir="out",
               speed=(0.05, 0.12), drag=0.86, size=[[0, 0.075], [1, 0.02]], size_var=0.3, color=color, alpha=[[0, 1], [0.6, 0.8], [1, 0]])
    f.sound("som", at=0, sound=f"oldstories:fx.{sound}", volume=1.0, pitch_var=0.03)
    return f


def fx():
    return [
        held("loot_fine", "Peça boa no chão", GREEN, motes=0.28, pool=0.9),
        held("loot_excellent", "Peça excelente no chão", BLUE, beam=(1.9, 0.11), motes=0.3, pool=1.3),
        held("loot_masterwork", "Obra-prima no chão", OCHRE, beam=(3.0, 0.16), motes=0.3, pool=2.0, embers=0.45),
        drop("loot_excellent_drop", "Peça excelente cai", BLUE, "loot_excellent", 1.6),
        drop("loot_masterwork_drop", "Obra-prima cai", OCHRE, "loot_masterwork", 2.4),
    ]


def sounds():
    return [
        Sound("loot_excellent", "loot", kind="excellent", variants=3, gain_db=-7.0, subtitle=("Uma peça rara cai", "A rare piece falls")),
        Sound("loot_masterwork", "loot", kind="masterwork", variants=2, gain_db=-5.0, subtitle=("Uma obra-prima cai", "A masterwork falls")),
    ]


_VIEW = {"yaw": 30, "pitch": 14, "ppb": 60, "center": (0.0, 1.1, 0.0)}
PREVIEW = {k: {"seed": 6, "view": _VIEW, "ground": "#6f8a55"}
           for k in ("loot_fine", "loot_excellent", "loot_masterwork", "loot_excellent_drop", "loot_masterwork_drop")}
