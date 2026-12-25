"""Redemoinho (`whirlwind`), lote do Mago (ficha em `art/forge/fichas/mago_lote.md`): um ciclone baixo e limpo, parado onde o Mago mirou, que
puxa e levanta. Se pega alguém Queimando, engole o fogo e vira fogo até o fim. Aqui também mora o estado No ar no corpo (`airborne_body`).

Visual (`fx()`): da família da Lâmina de Vento (correntes que afinam nas pontas, volutas, palha, pó do chão). O Furacão é uma parede
escura e alta, cheia de blocos; este tem 3 blocos de altura e **vãos**: poucas correntes claras e afiadas subindo em espiral, e o que está
dentro se vê entre elas.
- `whirlwind_cast` (preso ao conjurador, 10 ticks): o ar se enrola na ponta do cajado e sai para a frente.
- `whirlwind_mark` (telegrafia): o chão se mexe em arcos que giram, a borda no raio exato.
- `whirlwind_zone` (raio 2,5) e `whirlwind_zone_wide` (raio 3,5): duas espirais encaixadas e a saia no raio exato. A larga é outro efeito
  porque a escala esticaria a altura junto (3 blocos viram 4,2).
- `whirlwind_ignite` (pontual, na troca): o fogo sobe pela espiral, do chão ao topo, e cobre a troca.
- `whirlwind_fire_zone` e `_fire_zone_wide`: a mesma espiral, com labaredas somadas (o fogo da Bola de Fogo) girando nela.
A troca não pisca porque a saída do ar (6 ticks) e a entrada do fogo (6 ticks) se cruzam na mesma forma.
"""
from __future__ import annotations

import math

import numpy as np
from PIL import Image

from forge.fx.skills import _mage_skills
from forge.fx.skills import fireball as ball
from forge.fx.skills import tornado
from forge.fx.skills import wildfire as fire
from forge.fx.skills import wind_blade as wind
from forge.fx.skills.tornado import _periodic, _quant, _rgba
from forge.fx.v2 import Fx, column, cone, ring, smooth, sphere
from forge.sound import Sound

CONST = {
    "radius": 2.5,
    "radius_wide": 3.5,                         # rank 5
    "height": 3.0,
    "cast": 10,
    "range": 12.0,
    "active": [80, 90, 100, 110, 120],
    "power": [12, 13, 14, 14, 15],
    "every": 10,
    "mana": [35, 36, 37, 38, 40],
    "cooldown": [360, 340, 320, 320, 320],
    "move_rank": 3,
    "move_speed": 0.06,                         # blocos/tick até o inimigo mais perto
    "wide_rank": 5,
    "form": 8,                                  # o ciclone se levanta
    "sustain": (10, 40),
    "out": 12,
    "swap": 6,                                  # troca de ar para fogo: os dois juntos
    "eye": 1.62,
    "tip": (0.62, -0.05, 0.36),                 # a ponta do cajado: frente, baixo do olho, direita
}

SPIRAL, CORE_, RING, EMBER, HEAT = (f"oldstories:whirl_{n}" for n in ("spiral", "core", "ring", "ember", "heat"))
LEAF, FLAME = "oldstories:whirl_leaf", "oldstories:whirl_flame"
WHITE, AIR, MOSS = wind.WHITE, wind.AIR, wind.MOSS


def fx():
    c = CONST
    return [cast(), mark(), zone("whirlwind_zone", c["radius"]), zone("whirlwind_zone_wide", c["radius_wide"]), ignite(),
            fire_zone("whirlwind_fire_zone", c["radius"]), fire_zone("whirlwind_fire_zone_wide", c["radius_wide"]), airborne()]


def cast():
    c = CONST
    n = c["cast"]
    m = c["tip"]
    hand = (m[0], c["eye"] - m[1], m[2])
    f = Fx("whirlwind_cast", name="Redemoinho: conjuração", radius=1.0, length=n + 3, sustain=(n - 3, n - 1), hold=2)
    grow = smooth([[0, 0.07], [1, 0.2]])                   # pequeno: em primeira pessoa ele fica ao lado do olho
    f.mesh("rolo", at=(0, n - 1), essential=True, form="funnel", segments=24, rings=8, radius=grow, height=smooth([[0, 0.12], [1, 0.36]]),
           profile=[[0, 0.3], [1, 1.0]], offset=(hand[0], hand[1] - 0.18, hand[2]), spin=0.75, twist=1.2, texture=SPIRAL, repeat=(1, 1),
           blend="translucent", color=WHITE, alpha=smooth([[0, 0], [0.4, 0.5], [1, 0.6]]), fade=(0.15, 0.2))
    f.particle("puxa", at=(0, n - 3), rate=2.5, essential=True, sprite=wind.WISP, frames="random", roll=False, shape=sphere(0.8, inner=0.55), offset=hand,
               life=(6, 8), dir="in", speed=(0.07, 0.1), size=[[0, 0.1], [1, 0.2]], size_var=0.35, color=[[0, MOSS], [1, WHITE]],
               alpha=smooth([[0, 0], [0.4, 0.7], [1, 0]]))
    f.sound("som_junta", at=0, sound="oldstories:fx.whirlwind_cast", volume=0.6, pitch_var=0.05, source="player")
    #  solta: um sopro para a frente e para cima
    f.particle("sopro", at=n, burst=9, sprite=wind.WISP, frames="random", roll=False, shape=cone(26, 0.3), offset=hand, life=(6, 10), dir="away",
               speed=(0.15, 0.4), drag=0.86, size=[[0, 0.18], [1, 0.42]], size_var=0.35, color=[[0, WHITE], [1, MOSS]], alpha=smooth([[0, 0.75], [1, 0]]))
    wind._curls(f, "voluta", n, (hand[0] + 0.3, hand[1], hand[2]), sphere(0.25), burst=1, dir="forward", speed=(0.08, 0.2))
    return f


def mark(r=CONST["radius"]):
    """`r`: só a prévia muda (o jogo escala o decalque pelo raio da skill; a cena, não)."""
    c = CONST
    n = c["cast"]
    end = n + 5
    T = lambda t: round(t / (end - 1), 4)                       # noqa: E731
    f = Fx("whirlwind_mark", name="Redemoinho: onde nasce", radius=r, length=end, sustain=(n - 2, n), hold=2)
    f.decal("arcos", at=(0, end - 1), essential=True, radius=smooth([[0, 1.0], [1, 1.0]]), search=3, lift=0.02, subdiv=4, edge={"noise": 0.0, "soft": 0.03},
            passes=[{"texture": RING, "map": "local", "tile": 1.0, "spin": 0.16, "color": WHITE,
                     "alpha": smooth([[0, 0], [T(3), 0.75], [T(n), 0.95], [1, 0]])}])
    for i in range(2):
        f.particle(f"po_{i}", at=(0, n - 1), rate=4, essential=i == 0, sprite=wind.DUST, frames="random", shape=ring(r * (0.95 - 0.35 * i), yaw=45 * i),
                   offset=(0, 0.08, 0), life=(8, 12), vortex={"spin": 0.14, "pull": 0.05 * i, "lift": 0.012}, size=[[0, 0.1], [1, 0.26]], size_var=0.35,
                   color="#ffffff", ground_tint=0.55, alpha=smooth([[0, 0], [0.3, 0.45], [1, 0]]))
    return f


def _times():
    c = CONST
    a, b = c["sustain"]
    end = b + c["out"]
    return a, b, end, (lambda t: round(t / (end - 1), 4))


def _skirt(f, r, end, T, b, level, color):
    """A saia: arcos no chão com a borda no raio exato (segue o relevo)."""
    f.decal("saia", at=(0, end - 1), essential=True, radius=smooth([[0, 0.5], [T(5), 1.0], [T(b), 1.0], [1, 0.9]]), search=3, lift=0.02, subdiv=4,
            edge={"noise": 0.0, "soft": 0.03},
            passes=[{"texture": RING, "map": "local", "tile": 1.0, "spin": 0.2, "color": color,
                     "alpha": smooth([[0, 0], [T(5), level], [T(b), level], [T(b + 6), 0], [1, 0]])}])


def _dust(f, r, b, tint=0.6, level=0.55):
    for i in range(3):
        f.particle(f"po_{i}", at=(0, b - 1), rate=1.5, essential=i == 0, sprite=wind.DUST, frames="random", shape=ring(r * (0.94 - 0.14 * i), yaw=70 * i),
                   offset=(0, 0.1, 0), life=(12, 18), vortex={"spin": 0.17, "pull": 0.045, "lift": 0.022}, size=[[0, 0.16], [1, 0.5]], size_var=0.35,
                   color="#ffffff", ground_tint=tint, alpha=smooth([[0, 0], [0.25, level], [1, 0]]))


def _litter(f, r, b, burnt=False):
    """Folhas e capim levados na espiral. Uma por tick no máximo nasceria sempre no mesmo lado: três bocas em ângulos diferentes."""
    H = CONST["height"]
    for i in range(3):
        kw = dict(at=(2 + i, b - 1), shape=column(r * 0.8, 0.5, inner=r * 0.35, yaw=120 * i + 40), offset=(0, 0.1, 0),
                  turbulence={"strength": 0.012, "scale": 0.8, "speed": 0.3}, drag=0.95)
        f.particle(f"folha_{i}", rate=0.34, essential=i == 0, sprite=LEAF, frames="random", life=(26, 38),
                   vortex={"spin": 0.24 + 0.03 * i, "pull": 0.012, "lift": H / 38}, spin=(-0.35, 0.35), size=[[0, 0.13], [1, 0.11]], size_var=0.3,
                   color="#5a4030" if burnt else "#ffffff", alpha=[[0, 0], [0.1, 1], [0.85, 0.95], [1, 0]], **kw)
        f.particle(f"palha_{i}", rate=0.8, sprite=wind.STRAW, frames="random", life=(16, 26), vortex={"spin": 0.28, "pull": 0.02, "lift": H / 34},
                   spin=(-0.5, 0.5), size=[[0, 0.07], [1, 0.05]], size_var=0.35, color="#6a4a30" if burnt else "#c4bd86",
                   alpha=[[0, 0], [0.1, 0.9], [0.8, 0.8], [1, 0]], **kw)


def _spirals(f, r, a, b, end, T, color, inner, level, fast=False):
    """As duas espirais encaixadas: a de fora aberta em taça, a de dentro estreita e mais rápida."""
    H, form = CONST["height"], CONST["swap"] if fast else CONST["form"]
    size = smooth([[0, 1.0 if fast else 0.35], [T(form), 1.0], [T(b), 1.0], [T(b + 8), 0.75], [1, 0.6]])
    tall = smooth([[0, H if fast else 0.5], [T(form), H], [T(b), H], [1, H * 1.35]])

    def life(v):
        return smooth([[0, 0], [T(form - 1), v], [T(b), v], [T(b + 6), v * 0.25], [1, 0]])
    sway = {"amp": 0.22, "freq": 0.35, "speed": 0.13}
    f.mesh("espiral", at=(0, end - 1), essential=True, form="funnel", segments=48, rings=16, radius=size, height=tall,
           profile=smooth([[0, 0.5], [0.3, 0.52], [1, 0.9]]), spin=0.34, sway=sway, ripple={"amp": 0.03, "lobes": 3, "speed": 0.4},
           texture=SPIRAL, repeat=(1, 1), blend="translucent", bright=fast, color=color, alpha=life(level), fade=(0.03, 0.08))
    f.mesh("miolo", at=(0, end - 1), essential=True, form="funnel", segments=36, rings=16, radius=size, height=tall,
           profile=smooth([[0, 0.14], [0.4, 0.24], [1, 0.52]]), spin=0.52, sway=sway, texture=CORE_, repeat=(1, 1), blend="translucent", bright=fast,
           color=inner, alpha=life(level * 0.8), fade=(0.03, 0.1))


def zone(ident, r):
    a, b, end, T = _times()
    H = CONST["height"]
    f = Fx(ident, name="Redemoinho", radius=r, length=end, sustain=(a, b), hold=CONST["active"][0] - b)
    _skirt(f, r, end, T, b, 0.85, WHITE)
    _spirals(f, r, a, b, end, T, WHITE, AIR, 0.95)
    _dust(f, r, b)
    #  volutas e fiapos que se soltam da espiral
    for i in range(3):
        for tag, sprite in zip("ab", wind.CURL):
            f.particle(f"voluta_{i}{tag}", at=(3, b - 1), rate=0.09, sprite=sprite, frames="life", roll=False,
                       shape=column(r * 0.75, H * 0.8, inner=r * 0.4, yaw=120 * i + (60 if tag == "b" else 0)), offset=(0, 0.3, 0), life=(9, 13),
                       vortex={"spin": 0.16, "pull": 0.0, "lift": 0.03}, size=[[0, 0.3], [1, 0.62]], size_var=0.3, color=[[0, WHITE], [1, AIR]],
                       alpha=smooth([[0, 0.6], [0.7, 0.5], [1, 0]]))
    _litter(f, r, b)
    f.particle("nasce", at=0, burst=22, sprite=wind.DUST, frames="random", shape=ring(r * 0.35), offset=(0, 0.12, 0), life=(9, 15), dir="out",
               speed=(0.08, 0.2), drag=0.87, vortex={"spin": 0.12, "pull": 0, "lift": 0.01}, size=[[0, 0.18], [1, 0.5]], size_var=0.35, color="#ffffff",
               ground_tint=0.6, alpha=smooth([[0, 0.5], [1, 0]]))
    #  fim: a folhagem se solta para fora e cai
    f.particle("larga", at=b + 2, burst=12, sprite=LEAF, frames="random", shape=ring(r * 0.45), offset=(0, H * 0.6, 0), life=(20, 30), dir="out",
               speed=(0.05, 0.13), spread=0.03, drag=0.94, gravity=0.006, spin=(-0.3, 0.3), collide=True, size=[[0, 0.1], [1, 0.09]], size_var=0.3,
               color="#ffffff", alpha=[[0, 1], [0.8, 0.9], [1, 0]])
    f.sound("som_nasce", at=0, sound="oldstories:fx.whirlwind_form", volume=0.9, pitch_var=0.05, source="player")
    f.sound("som_laco", at=(4, b - 1), loop=True, sound="oldstories:fx.whirlwind_loop", volume=0.8)
    f.sound("som_fim", at=b, sound="oldstories:fx.whirlwind_end", volume=0.5, pitch_var=0.05)
    return f


#  esfria pela vida; o laranja está pintado no quadro (`flame_frames`)
HOT = [[0, "#ffffff"], [0.5, "#fff0dc"], [1, "#d89a70"]]


def _flames(f, name, at, size, shape, offset, life, essential=True, level=0.4, **kw):
    """A labareda da Bola de Fogo (mesma forma, girada), mas translúcida e com brilho próprio: somada ao céu azul ela ficava rosa."""
    f.particle(name, at=at, essential=essential, sprite=FLAME, frames="life", blend="translucent", bright=True, shape=shape, offset=offset, life=life,
               dir="up", drag=0.93, turbulence={"strength": 0.01, "scale": 1.2, "speed": 0.15}, size=[[0, size * 0.55], [0.35, size], [1, size * 0.45]],
               size_var=0.35, color=HOT, alpha=[[0, level], [0.6, 0.85 * level], [1, 0]], **kw)


def _swirl_fire(f, r, at, rate, level=0.5, lead="fogo"):
    """Labaredas em focos presos à espiral: cada boca fica um pouco mais alta e virada que a anterior, e o giro as arrasta."""
    H = CONST["height"]
    prof = [(0.05, 0.62), (0.2, 0.55), (0.36, 0.55), (0.52, 0.62), (0.68, 0.7), (0.84, 0.78)]
    for i, (h, p) in enumerate(prof):
        for lado in (0, 1):
            ang = math.radians(180 * lado + 150 * h * 2 + 23 * i)
            x, z = r * p * math.cos(ang), r * p * math.sin(ang)
            _flames(f, f"{lead}_{i}{lado}", at, (0.8 - 0.26 * h) * (r / 2.5) ** 0.5 * (1.15 if lado else 0.85), sphere(0.2), (x, 0.2 + H * h, z), (8, 14), rate=rate,
                         level=level, essential=i % 2 == 0, speed=(0.02, 0.06), vortex={"spin": 0.24, "pull": 0.0, "lift": 0.035})


def fire_zone(ident, r):
    c = CONST
    a, b, end, T = _times()
    H = c["height"]
    f = Fx(ident, name="Redemoinho de fogo", radius=r, length=end, sustain=(a, b), hold=60 - b)
    pulse = [[0, 0], [T(c["swap"]), 0.6], [T(b), 0.6], [T(b + 8), 0], [1, 0]]
    f.decal("brasa", at=(0, end - 1), essential=True, radius=0.96, search=3, lift=0.016, subdiv=4, edge={"noise": 0.03, "scale": 0.9, "soft": 0.08},
            passes=[{"texture": ball.LIT, "tile": 3, "color": "#2a1408", "alpha": smooth([[t, v * 0.7] for t, v in pulse])},     # chão chamuscado: laranja somado a capim claro vira amarelo
                    {"texture": ball.LIT, "tile": 3, "scroll": (0.012, 0.008), "blend": "additive", "color": "#dc420a",
                     "alpha": smooth(pulse), "flicker": 0.25}])
    f.decal("saia", at=(0, end - 1), essential=True, radius=1.0, search=3, lift=0.022, subdiv=4, edge={"noise": 0.0, "soft": 0.03},
            passes=[{"texture": HEAT, "map": "local", "tile": 1.0, "spin": 0.2, "blend": "additive", "color": "#f0560e",
                     "alpha": smooth([[t, v * 1.5] for t, v in pulse])}])
    _spirals(f, r, a, b, end, T, "#ec6a22", "#d85014", 0.3, fast=True)
    size = smooth([[0, 1.0], [T(b), 1.0], [1, 0.7]])
    f.mesh("corrente", at=(0, end - 1), essential=True, form="funnel", segments=48, rings=16, radius=size, height=smooth([[0, H], [T(b), H], [1, H * 1.3]]),
           profile=smooth([[0, 0.46], [0.3, 0.48], [1, 0.84]]), spin=0.34, sway={"amp": 0.22, "freq": 0.35, "speed": 0.13}, texture=EMBER, repeat=(1, 1),
           blend="translucent", bright=True, color="#ffffff", alpha=smooth([[0, 0], [T(c["swap"]), 0.9], [T(b), 0.9], [T(b + 7), 0], [1, 0]]), fade=(0.03, 0.1))
    _swirl_fire(f, r, (0, b - 1), [[0, 0.15], [0.2, 0.5], [1, 0.5]], level=0.72)
    f.light("luz", at=(0, b + 8), texture="oldstories:fire_flash", offset=(0, 0.6, 0), size=r * 1.2, color="#d85010", depth=False,
            alpha=smooth([[0, 0], [0.2, 0.2], [0.8, 0.2], [1, 0]]), flicker=0.2)
    f.particle("fagulhas", at=(0, b - 1), rate=3, sprite=ball.GLOW, bright=True, shape=column(r * 0.75, 1.6, inner=r * 0.3), offset=(0, 0.2, 0), life=(14, 24),
               vortex={"spin": 0.26, "pull": 0.0, "lift": 0.09}, turbulence={"strength": 0.02, "scale": 0.7, "speed": 0.3}, size=[[0, 0.06], [1, 0.018]],
               size_var=0.45, color=[[0, ball.YELLOW], [0.6, ball.ORANGE], [1, ball.RED]], alpha=[[0, 1], [0.7, 0.9], [1, 0]])
    f.particle("fumaca", at=(4, b + 4), rate=0.9, sprite=wind.DUST, frames="random", shape=sphere(r * 0.4), offset=(0, H * 0.95, 0), life=(16, 26), dir="up",
               speed=(0.03, 0.07), drag=0.97, vortex={"spin": 0.1, "pull": 0, "lift": 0.01}, size=[[0, 0.25], [1, 0.75]], size_var=0.35, color=ball.SMOKE,
               alpha=smooth([[0, 0], [0.25, 0.3], [1, 0]]))
    _litter(f, r, b, burnt=True)
    f.sound("som_vento", at=(0, b - 1), loop=True, sound="oldstories:fx.whirlwind_loop", volume=0.5)
    f.sound("som_fogo", at=(0, b - 1), loop=True, sound="oldstories:fx.whirlwind_fire", volume=0.95)
    f.sound("som_fim", at=b, sound="oldstories:fx.whirlwind_end", volume=0.5, pitch=0.85, pitch_var=0.05)
    return f


def ignite():
    """O instante da troca, no centro da zona: o fogo entra pelo chão e sobe pela espiral em 6 ticks."""
    c = CONST
    r, H = c["radius"], c["height"]
    f = Fx("whirlwind_ignite", name="Redemoinho pega fogo", radius=r, length=12)
    f.light("clarao", at=(0, 7), essential=True, texture="oldstories:fire_flash", offset=(0, 0.6, 0), depth=False, size=[[0, 1.4], [0.4, 2.6], [1, 3.0]],
            color=[[0, "#d8500e"], [1, "#8c2408"]], alpha=smooth([[0, 0.3], [1, 0]]))
    f.decal("chao", at=(0, 11), radius=smooth([[0, 0.3], [0.4, 1.0], [1, 1.0]]), search=3, lift=0.025, subdiv=4, edge={"noise": 0.08, "scale": 0.8, "soft": 0.15},
            passes=[{"texture": "oldstories:fire_ground", "map": "local", "blend": "additive", "color": "#d0420a",
                     "alpha": smooth([[0, 0.45], [0.4, 0.4], [1, 0]])}])
    for i in range(6):
        h = i / 5
        f_r = 0.5 + 0.18 * h                                    # a labareda tem meio bloco de lado: cabe dentro do raio
        _flames(f, f"sobe_{i}", i, 0.85 - 0.25 * h, ring(r * f_r, yaw=47 * i), (0, 0.25 + H * 0.72 * h, 0), (8, 13), burst=7, essential=i % 2 == 0, level=0.75,
                     speed=(0.03, 0.1), vortex={"spin": 0.3, "pull": 0.0, "lift": 0.03})
    fire._embers(f, (0, 4), 14, 5, ring(r * 0.5), (0, 0.5, 0), dir="up", speed=(0.05, 0.2), spread=0.03, drag=0.92, gravity=-0.006)
    f.sound("som_acende", at=0, sound="oldstories:fx.whirlwind_ignite", volume=1.0, pitch_var=0.04, source="player")
    return f


def airborne():
    """No ar: fiapos de ar que passam por baixo dos pés, um ou dois por vez. Nada em volta do corpo (anel lê como bufe) nem som."""
    f = Fx("airborne_body", name="No ar (corpo)", radius=1.0, length=30, sustain=(4, 24))
    f.particle("fiapo", at=(0, 23), rate=0.32, essential=True, sprite=wind.WISP, frames="random", roll=False, shape=sphere(0.36), offset=(0, -0.2, 0),
               life=(7, 11), dir="down", speed=(0.01, 0.03), drag=0.95, size=[[0, 0.14], [1, 0.27]], size_var=0.35, color=[[0, WHITE], [1, AIR]],
               alpha=smooth([[0, 0], [0.3, 0.6], [1, 0]]))
    for tag, sprite in zip("ab", wind.CURL):
        f.particle(f"voluta_{tag}", at=(2, 23), rate=0.07, sprite=sprite, frames="life", roll=False, shape=sphere(0.3), offset=(0, -0.22, 0), life=(9, 13),
                   dir="up", speed=(0.0, 0.012), size=[[0, 0.18], [1, 0.32]], size_var=0.25, color=[[0, WHITE], [1, AIR]],
                   alpha=smooth([[0, 0.55], [0.7, 0.45], [1, 0]]))
    return f


def status_fx():
    return {"airborne": {"fx": "oldstories:airborne_body"}}


def skill():
    return _mage_skills.whirlwind(CONST, wildfire=fire.CONST["power"])


def sounds():
    k = {"gain_db": -6.0}
    return [
        Sound("whirlwind_cast", "whirl", kind="cast", variants=3, subtitle=("Vento se enrola", "Wind coils"), **k),
        Sound("whirlwind_form", "whirl", kind="form", variants=3, subtitle=("Redemoinho se levanta", "Whirlwind rises"), **k),
        Sound("whirlwind_loop", "whirl", kind="loop", variants=1, subtitle=("Redemoinho gira", "Whirlwind spins")),
        Sound("whirlwind_fire", "whirl", kind="fire", variants=1, subtitle=("Redemoinho de fogo ruge", "Fire whirlwind roars")),
        Sound("whirlwind_ignite", "whirl", kind="ignite", variants=3, gain_db=-3.0, subtitle=("Redemoinho pega fogo", "Whirlwind ignites")),
        Sound("whirlwind_end", "whirl", kind="end", variants=3, subtitle=("Redemoinho se desfaz", "Whirlwind fades"), **k),
    ]


_V = {"yaw": 30, "pitch": 18, "ppb": 56, "center": (0.0, 0.9, 0.0)}
_W = {**_V, "ppb": 44}
_Z = {"seed": 9, "ground": "#6f8a4a"}
PREVIEW = {
    "whirlwind_cast": {"seed": 5, "view": {"yaw": 30, "pitch": 14, "ppb": 100, "center": (0.4, 1.4, 0.0)}},
    "whirlwind_mark": {**_Z, "area": 2.5, "view": _V}, "whirlwind_ignite": {**_Z, "area": 2.5, "view": _V},
    "whirlwind_zone": {**_Z, "area": 2.5, "view": _V}, "whirlwind_zone_wide": {**_Z, "area": 3.5, "view": _W},
    "whirlwind_fire_zone": {**_Z, "area": 2.5, "view": _V}, "whirlwind_fire_zone_wide": {**_Z, "area": 3.5, "view": _W},
    "airborne_body": {"seed": 5, "view": {"height": 0.9}, "radius": 1.0},
}


# ================================================================================================== texturas

#  voltas da corrente na altura. Com ~1 volta a inclinação da hélice bate com a da câmera de terceira pessoa e as fitas parecem cortadas
TURNS = -1.65


def _bands(w, h, strands, seed):
    """Correntes em espiral (v = 0 no alto): cada uma nasce afilada, engrossa e afina de novo, com fios finos ao lado."""
    rng = np.random.default_rng(seed)
    U, V = np.meshgrid((np.arange(w) + 0.5) / w, (np.arange(h) + 0.5) / h)
    y = 1 - V
    body, thread = np.zeros_like(U), np.zeros_like(U)

    def one(u0, y0, y1, slope, width):
        t = np.clip((y - y0) / (y1 - y0), 0, 1)
        d = (U - u0 - slope * y + 0.5) % 1.0 - 0.5
        taper = np.clip(np.sin(np.pi * t), 0, 1) ** 0.7 * ((y > y0) & (y < y1))
        #  borda de cima afiada e clara, a de baixo desfiada
        q = d / (width * taper + 1e-6)
        return np.where(np.abs(q) < 1, np.clip(1 - np.abs(q), 0, 1) ** 0.5 * (0.55 + 0.45 * np.clip(q + 0.4, 0, 1)), 0) * np.clip(taper * 2, 0, 1)
    for i in range(strands):
        u0 = (i + rng.uniform(-0.12, 0.12)) / strands
        body = np.maximum(body, one(u0, rng.uniform(-0.05, 0.08), rng.uniform(0.86, 1.05), TURNS, rng.uniform(0.09, 0.13)))
        for _ in range(4):
            y0 = rng.uniform(0, 0.55)
            thread = np.maximum(thread, rng.uniform(0.5, 1) * one(u0 + rng.uniform(-0.2, 0.2), y0, y0 + rng.uniform(0.25, 0.45), TURNS, rng.uniform(0.02, 0.045)))
    n = _periodic(w, h, 10, 12, rng)
    return body * (0.72 + 0.28 * n), thread


def spiral_texture(w=192, h=96, seed=17, strands=3):
    body, thread = _bands(w, h, strands, seed)
    a = _quant(np.clip(np.maximum(body * 0.85, thread * 0.8), 0, 1), 9)
    v = 226 + 29 * np.clip(body * 1.2, 0, 1)
    return _rgba(np.dstack([v, v, v * 0.985]), a)


def ember_texture(w=192, h=96, seed=17):
    """A mesma espiral em fogo, translúcida: núcleo fino amarelo-laranja, corpo laranja, beirada vermelha, comida pelo ruído."""
    body, thread = _bands(w, h, 3, seed)
    rng = np.random.default_rng(5)
    n = _periodic(w, h, 12, 16, rng) + 0.5 * _periodic(w, h, 24, 32, rng)
    k = np.clip(np.maximum(body, thread * 0.7) * (0.12 + 0.95 * n), 0, 1)
    k = _quant(k, 9)
    return _rgba(_heat(k), np.clip(k * 1.5, 0, 1) ** 1.2)


def _heat(k):
    """Calor (0 a 1) em cor de fogo cheia: vermelho-escuro, laranja, amarelo-laranja só no alto."""
    p = (0, 0.3, 0.6, 0.85, 1)
    return np.dstack([np.interp(k, p, c) for c in ((150, 214, 244, 255, 255), (28, 62, 110, 160, 196), (4, 8, 18, 44, 84))])


def flame_frames():
    """A labareda do Incêndio (`billow_frames`) com o volume pintado: miolo quente, beirada vermelha que some."""
    rng = np.random.default_rng(8)
    n = _periodic(32, 32, 3, 5, rng) + 0.6 * _periodic(32, 32, 7, 10, rng)
    n = (n - n.min()) / (n.max() - n.min())
    out = []
    for i, q in enumerate(fire.billow_frames()):
        a = np.asarray(q, float)[..., 3] / 255
        #  o calor vem em veios do ruído, não do centro: miolo claro no meio de cada lóbulo lia como flor
        k = 0.24 + a * (0.26 + 0.55 * np.roll(n, -3 * i, axis=0) ** 1.2)
        out.append(_rgba(_heat(_quant(k, 9)), a * 0.95))
    return out


def ring_texture(n=256, seed=44, additive=False):
    """A saia no chão: arcos de ar que afinam, o último encostado na borda exata; os de dentro mais curtos e fracos."""
    rng = np.random.default_rng(seed)
    y, x = (np.mgrid[0:n, 0:n] + 0.5) / n * 2 - 1
    r, a = np.hypot(x, y), np.arctan2(y, x)
    v = np.zeros((n, n))

    def arc(a0, length, r0, curl, width, level):
        d = (a - a0) % math.tau / length                        # 0 na cabeça, 1 na cauda
        taper = np.clip(np.minimum(d / 0.12, (1 - d) / 0.6), 0, 1)
        return level * np.clip((width * taper - np.abs(r - r0 + curl * d)) / 0.01, 0, 1) * (d < 1)
    for i in range(5):
        v = np.maximum(v, arc(math.tau * i / 5 + rng.uniform(-0.2, 0.2), rng.uniform(1.25, 1.7), 0.962, rng.uniform(0.0, 0.02), 0.024, 1.0))
    for _ in range(15):
        v = np.maximum(v, arc(rng.uniform(0, 6.28), rng.uniform(0.5, 1.4), rng.uniform(0.42, 0.9), rng.uniform(0.0, 0.1), rng.uniform(0.007, 0.018), rng.uniform(0.25, 0.65)))
    if additive:
        return _rgba(np.dstack([v * 255] * 3), np.ones((n, n)))
    return _rgba(np.full((n, n, 3), 250.0), _quant(v, 7))


def leaf_frames(s=8):
    """Folhas pequenas em quatro posições: verde da campina, verde seco e palha."""
    y, x = np.mgrid[0:s, 0:s] + 0.5
    out = []
    for i, (deg, thin, base) in enumerate(((35, 0.42, (112, 150, 62)), (100, 0.3, (146, 160, 74)), (155, 0.46, (88, 126, 54)), (10, 0.2, (190, 164, 90)))):
        c, q = math.cos(math.radians(deg)), math.sin(math.radians(deg))
        u, v = ((x - s / 2) * c + (y - s / 2) * q) / 3.7, (-(x - s / 2) * q + (y - s / 2) * c) / 3.7
        inside = np.abs(v) < thin * (1 - u ** 2) + 0.06
        inside &= np.abs(u) < 1
        shade = np.where(np.abs(v) < 0.12, 0.78, np.where(v < 0, 1.15, 0.95))
        out.append(_rgba(np.dstack([b * shade for b in base]), inside * 1.0))
    return out


def textures():
    from forge.fx.skills.wind import straw_frames
    return {**wind.textures(), "wind_straw": straw_frames(), "dust_puff": tornado.dust_frames(), "fire_billow": fire.billow_frames(), "whirl_leaf": leaf_frames(), "whirl_flame": flame_frames()}


def world_textures():
    f, b = fire.world_textures(), ball.world_textures()
    return {"fx/whirl_spiral": spiral_texture(), "fx/whirl_core": spiral_texture(128, 96, 23, 2), "fx/whirl_ring": ring_texture(), "fx/whirl_ember": ember_texture(),
            "fx/whirl_heat": ring_texture(additive=True), "fx/fireball_lit": b["fx/fireball_lit"], **f}
