"""Coleta de minério (`iron_outcrop_harvest`, `veil_druse_harvest`), migração V2 dos efeitos de ponto de coleta
(`stone_burst` e `crystal_harvest` do V1; data/.../harvest_node/*.json, campo `"fx"`). Não é skill (sem `skill()`):
o `HarvestNodeBlock` toca o efeito pelo `FxNet` no centro do ponto, quando a canalização termina. O som do bloco
(`block.stone.break`, `amethyst_cluster.break`) continua vindo do JSON do ponto; o som novo (`ore`) é o das picaretadas
e da pedra esfarelando, por cima.

- Ferro: lascas de pedra e de ferrugem, poeira cinza, faíscas curtas de picareta; tinido metálico seco.
- Drusa de Corisco: a pedra escura racha e o raio preso sai num estalo curto (`corisco_harvest`); na chuva ela solta fagulhas sozinha
  (`corisco_awake`, tocado pelo próprio bloco quando a água cai nele: campo `rain` do ponto). Sons gravados, receita `corisco`.
- Druse do Véu: cacos roxos, poeira clara do Véu, brilho do Véu abrindo; tinido de vidro que demora a apagar.
"""
from __future__ import annotations

import numpy as np
from PIL import Image

from forge.fx.v2 import Fx, ring, smooth, sphere
from forge.sound import Sound

CONST = {"life": 26}

CHIP = "oldstories:stone_chip"
DUST = "oldstories:dust_puff"
SPARK = "oldstories:veil_spark"
GLOW = "oldstories:fx_glow"
ARC = "oldstories:corisco_arc"
STONE, AMBER, PALE = "#4a4b57", "#f0c470", "#fff3cf"


def fx():
    return [iron(), druse(), corisco(), awake()]


def arcs():
    """Raio miúdo: um risco quebrado de um pixel, o miolo claro e âmbar em volta, com ou sem forquilha. Preto fora: só serve somado."""
    out = []
    for n in range(4):
        rng = np.random.default_rng(70 + n)
        im = np.zeros((32, 32, 3), float)

        def line(x, y, steps, forks):
            for _ in range(steps):
                if not (0 <= y < 32 and 0 <= x < 32):
                    return
                im[y, x] = (255, 250, 228)
                for dx in (-1, 1):
                    if 0 <= x + dx < 32:
                        im[y, x + dx] = np.maximum(im[y, x + dx], (96, 58, 14))
                y += 1
                if rng.random() < 0.6:
                    x += int(rng.choice((-1, 1)) if rng.random() < 0.6 else (1 if x < 16 else -1) * 2)
                if forks and rng.random() < 0.12:
                    line(x + int(rng.choice((-1, 1))), y, int(rng.integers(5, 10)), False)
        line(int(rng.integers(10, 22)), 1, 30, True)
        out.append(Image.fromarray(np.dstack([im, np.full((32, 32), 255.0)]).astype(np.uint8), "RGBA"))
    return out


def textures():
    return {"corisco_arc": arcs()}


def corisco():
    f = Fx("corisco_harvest", name="Coleta de corisco", radius=0.8, length=CONST["life"])
    f.particle("lascas", at=0, burst=16, essential=True, sprite=CHIP, frames="random", shape=sphere(0.22), life=(10, 18), dir="out",
               speed=(0.08, 0.2), spread=0.2, gravity=0.05, collide=True, size=[[0, 0.075], [1, 0.055]], size_var=0.35, color=STONE,
               alpha=[[0, 1], [0.85, 1], [1, 0]])
    f.particle("poeira", at=0, burst=8, sprite=DUST, frames="random", shape=sphere(0.3), life=(12, 20), dir="out", speed=(0.02, 0.07), drag=0.88,
               size=[[0, 0.2], [1, 0.5]], size_var=0.3, color="#77757c", alpha=smooth([[0, 0.45], [1, 0]]))
    f.particle("clarao", at=0, burst=1, essential=True, sprite=GLOW, blend="additive", bright=True, shape=sphere(0.02), life=(3, 3), speed=(0, 0),
               size=[[0, 0.55], [1, 0.2]], color=AMBER, alpha=[[0, 0.9], [1, 0]])
    f.particle("raio", at=0, burst=4, essential=True, sprite=ARC, frames="random", blend="additive", bright=True, shape=sphere(0.16), life=(2, 5),
               dir="out", speed=(0.03, 0.08), size=[[0, 0.34], [1, 0.22]], size_var=0.35, color=PALE, alpha=[[0, 1], [0.6, 0.9], [1, 0]])
    f.particle("raio_resto", at=4, burst=2, sprite=ARC, frames="random", blend="additive", bright=True, shape=sphere(0.28), life=(2, 3),
               dir="out", speed=(0.01, 0.03), size=[[0, 0.2], [1, 0.16]], size_var=0.3, color=PALE, alpha=[[0, 0.9], [1, 0]])
    f.particle("faiscas", at=0, burst=10, sprite=GLOW, blend="additive", bright=True, shape=sphere(0.12), life=(5, 11), dir="out",
               speed=(0.1, 0.24), gravity=0.035, size=[[0, 0.06], [1, 0.02]], color=AMBER, alpha=[[0, 1], [1, 0]])
    f.sound("som_corisco", at=0, sound="oldstories:fx.corisco_harvest", volume=0.9, pitch_var=0.05)
    return f


def awake():
    f = Fx("corisco_awake", name="Corisco na chuva", radius=0.6, length=14)
    f.particle("raio", at=0, burst=2, essential=True, sprite=ARC, frames="random", blend="additive", bright=True, shape=sphere(0.24), life=(4, 7),
               dir="out", speed=(0.005, 0.02), size=[[0, 0.36], [1, 0.3]], size_var=0.35, color=PALE, alpha=[[0, 1], [0.6, 0.9], [1, 0]])
    f.particle("raio_dois", at=3, burst=1, sprite=ARC, frames="random", blend="additive", bright=True, shape=sphere(0.3), life=(3, 5), speed=(0, 0),
               size=[[0, 0.28], [1, 0.24]], color=PALE, alpha=[[0, 1], [1, 0]])
    f.particle("clarao", at=0, burst=1, sprite=GLOW, blend="additive", bright=True, shape=sphere(0.05), life=(6, 6), speed=(0, 0),
               size=[[0, 0.5], [1, 0.3]], color=AMBER, alpha=[[0, 0.4], [1, 0]])
    f.particle("faiscas", at=0, burst=4, sprite=GLOW, blend="additive", bright=True, shape=sphere(0.15), life=(5, 9), dir="out",
               speed=(0.05, 0.13), gravity=0.03, size=[[0, 0.045], [1, 0.015]], color=AMBER, alpha=[[0, 1], [1, 0]])
    f.sound("estalo", at=0, sound="oldstories:fx.corisco_awake", volume=0.55, pitch_var=0.1)
    return f


def iron():
    f = Fx("iron_outcrop_harvest", name="Coleta de ferro", radius=0.8, length=CONST["life"])
    f.particle("lascas", at=0, burst=14, essential=True, sprite=CHIP, frames="random", shape=sphere(0.22),
               life=(10, 18), dir="out", speed=(0.08, 0.2), spread=0.2, gravity=0.05, collide=True,
               size=[[0, 0.07], [1, 0.055]], size_var=0.35, color="#a9a69f", alpha=[[0, 1], [0.85, 1], [1, 0]])
    f.particle("ferrugem", at=0, burst=7, sprite=CHIP, frames="random", shape=sphere(0.2),
               life=(10, 16), dir="out", speed=(0.08, 0.18), gravity=0.05, collide=True,
               size=[[0, 0.06], [1, 0.05]], size_var=0.3, color="#b5603d", alpha=[[0, 1], [0.85, 1], [1, 0]])
    f.particle("poeira", at=0, burst=9, sprite=DUST, frames="random", shape=sphere(0.3),
               life=(12, 20), dir="out", speed=(0.02, 0.07), drag=0.88, size=[[0, 0.2], [1, 0.5]], size_var=0.3,
               color="#b9b6ae", alpha=smooth([[0, 0.5], [1, 0]]))
    f.particle("anel", at=1, burst=8, sprite=DUST, frames="random", shape=ring(0.3), offset=(0, -0.35, 0),
               life=(12, 18), dir="out", speed=(0.06, 0.12), drag=0.88, size=[[0, 0.15], [1, 0.4]], size_var=0.3,
               color="#c8c5bd", alpha=smooth([[0, 0.4], [1, 0]]))
    f.particle("faiscas", at=0, burst=7, sprite=GLOW, frames="random", blend="additive", bright=True,
               shape=sphere(0.12), life=(4, 8), dir="out", speed=(0.12, 0.26), gravity=0.03,
               size=[[0, 0.07], [1, 0.02]], color="#ffd9a0", alpha=[[0, 1], [1, 0]])
    f.sound("som_picareta", at=0, sound="oldstories:fx.iron_harvest", volume=0.9, pitch_var=0.05)
    return f


def druse():
    f = Fx("veil_druse_harvest", name="Coleta de druse do Véu", radius=0.8, length=CONST["life"])
    f.particle("cacos", at=0, burst=14, essential=True, sprite=CHIP, frames="random", shape=sphere(0.2),
               life=(10, 18), dir="out", speed=(0.08, 0.2), spread=0.2, gravity=0.05, collide=True,
               size=[[0, 0.065], [1, 0.05]], size_var=0.35, color="#9b72cf", alpha=[[0, 1], [0.85, 1], [1, 0]])
    f.particle("poeira", at=0, burst=9, sprite=DUST, frames="random", shape=sphere(0.3),
               life=(12, 20), dir="out", speed=(0.02, 0.06), drag=0.88, size=[[0, 0.2], [1, 0.5]], size_var=0.3,
               color="#cbb6ea", alpha=smooth([[0, 0.5], [1, 0]]))
    f.particle("brilho", at=0, burst=10, essential=True, sprite=SPARK, frames="life", blend="additive", bright=True,
               shape=sphere(0.2), life=(8, 16), dir="out", speed=(0.03, 0.09), drag=0.9,
               size=[[0, 0.09], [1, 0.03]], size_var=0.3, color="#c9a8ff", alpha=smooth([[0, 1], [1, 0]]))
    f.particle("anel", at=1, burst=8, sprite=DUST, frames="random", shape=ring(0.3), offset=(0, -0.3, 0),
               life=(12, 18), dir="out", speed=(0.06, 0.12), drag=0.88, size=[[0, 0.15], [1, 0.4]], size_var=0.3,
               color="#e1d4f5", alpha=smooth([[0, 0.4], [1, 0]]))
    f.sound("som_cristal", at=0, sound="oldstories:fx.veil_druse_harvest", volume=0.85, pitch_var=0.05)
    return f


def sounds():
    return [
        Sound("iron_harvest", "ore", kind="mine", variants=4, pitch=1.0, ring=0.12, partials=(1.0, 2.76, 5.4),
              subtitle=("Picareta no ferro", "Pick on iron")),
        Sound("veil_druse_harvest", "ore", kind="mine", variants=4, pitch=1.8, ring=0.55,
              partials=(1.0, 2.32, 4.25, 6.63), crumble=0.5,
              subtitle=("Cristal do Véu se parte", "Veil crystal breaks")),
        Sound("corisco_harvest", "corisco", kind="harvest", variants=4, gain_db=-6.0, subtitle=("O corisco racha", "Thunderstone cracks")),
        Sound("corisco_awake", "corisco", kind="awake", variants=5, gain_db=-9.0, subtitle=("Corisco estala na chuva", "Thunderstone crackles in the rain")),
    ]


PREVIEW = {
    "iron_outcrop_harvest": {"seed": 6, "view": {"yaw": 30, "pitch": 18, "ppb": 70, "center": (0.0, 0.2, 0.0)},
                             "ground": "#7a7872"},
    "veil_druse_harvest": {"seed": 6, "view": {"yaw": 30, "pitch": 18, "ppb": 70, "center": (0.0, 0.2, 0.0)},
                           "ground": "#7a7872"},
    "corisco_harvest": {"seed": 6, "view": {"yaw": 30, "pitch": 18, "ppb": 70, "center": (0.0, 0.2, 0.0)}, "ground": "#7a7872"},
    "corisco_awake": {"seed": 6, "view": {"yaw": 30, "pitch": 18, "ppb": 90, "center": (0.0, 0.2, 0.0)}, "ground": "#7a7872"},
}
