"""Barreira Arcana (`arcane_barrier`), migração V2 (seção 11 da FORJA_EFEITOS_V2; ficha em
`art/forge/fichas/skill_arcane_barrier.md`): o Mago fecha em volta de si uma casca de luz facetada que absorve dano;
quando o dano a quebra, ela estilhaça e o pulso dos cacos afasta quem está colado nele.

Jogo (`skill()`): 25 de mana, recarga de 15 s, instantânea. O evento `shield` (Java novo: `spell.ShieldFx`) liga o
escudo (absorve 20 + 4 por INT por `duration` ticks) e conta ao jogo qual visual segurar, qual tocar a cada golpe
absorvido e qual, com o empurrão (`break_push`, sem dano), quando o dano zera o escudo. Se o escudo só expira, a casca
se apaga sem cacos nem empurrão.

Visual (`fx()`), tudo luz somada (arcano brilha):
- `arcane_barrier_shell` (preso ao conjurador, segurado até o servidor soltar): o círculo nos pés que abre e some, a
  casca de facetas que fecha de baixo para cima, runas em órbita e faíscas lentas.
- `arcane_barrier_hit` (pontual preso ao conjurador, a cada golpe absorvido): a casca lampeja e solta faíscas.
- `arcane_barrier_break` (pontual, na quebra): cacos de luz, o anel que abre até o raio do empurrão e um clarão.
"""
from __future__ import annotations

import math

import numpy as np
from PIL import Image, ImageDraw

from forge.fx.skills import arcane_blast as blast
from forge.fx.skills import arcane_bolt as bolt
from forge.fx.v2 import Fx, disc, point, ring, smooth, sphere
from forge.sound import Sound

CONST = {
    "radius": 0.6,          # raio da casca em volta do corpo (a do corpo do jogador é 0,3: um mob de corpo a corpo
                            # para a ~0,6 do eixo, então não entra na casca)
    "height": 2.0,          # altura da casca: o corpo (1,8) com folga
    "close": 6,             # ticks que a casca leva para fechar
    "duration": 160,        # ticks de escudo (8 s): o jogo e a casca seguram o mesmo tempo
    "exit": 10,             # ticks da saída quando expira sem quebrar
    "push_radius": 3.0,     # raio do pulso dos cacos (o do `break_push` e do anel)
    "push_ticks": 5,        # o anel chega à borda em tantos ticks
    "break_length": 22,
}

GLOW = "oldstories:fx_glow"
RUNE = bolt.RUNE
SPARK = bolt.SPARK
DUST = bolt.DUST
SHARD = "oldstories:arcane_shard"
SHELL = "oldstories:arcane_shell"
GLYPH = "oldstories:arcane_glyph"
CIRCLE = "oldstories:arcane_circle"
WASH = "oldstories:arcane_wash"

LIGHT = bolt.LIGHT
BODY = bolt.BODY
DEEP = bolt.DEEP
HOT = bolt.HOT


# ================================================================================================== efeitos


def fx():
    return [shell(), hit(), shatter()]


def shell():
    """A casca presa ao conjurador: fecha, sustenta, e toca a saída quando o servidor solta (expirou)."""
    c = CONST
    r = c["radius"]
    g = c["close"]
    d = c["duration"]
    k = d + c["exit"]
    T = lambda tick: round(tick / (k - 1), 4)
    #  segurado até o servidor soltar (a quebra para na hora, a expiração toca a saída); `hold` é a reserva se o pacote
    #  não chegar e o que a prévia segura
    f = Fx("arcane_barrier_shell", name="Barreira Arcana: casca", radius=r, length=k, sustain=(g, d), hold=d + 4)
    grow = smooth([[0, 0.25], [T(g), 1.0], [1, 1.0]])
    #  a esfera esticada vira o contorno do corpo: raio `radius`, altura `height` (y = R(sen+1) + H*h)
    stretch = c["height"] - 2 * r
    #  em primeira pessoa a câmera fica dentro da casca, no alto: topo bem macio e alfa baixo para não tapar a vista
    f.mesh("casca", at=(0, k - 1), essential=True, form="sphere", segments=16, rings=10, radius=grow,
           height=stretch, offset=(0, -0.08, 0), spin=0.012, texture=SHELL, repeat=(4, 2), scroll=(0.002, 0),
           blend="additive", bright=True, color=[[0, HOT], [T(g), LIGHT], [1, BODY]],
           alpha=smooth([[0, 0], [T(g), 0.45], [T(d), 0.45], [1, 0]]), fade=(0.06, 0.4))
    f.decal("circulo", at=(0, 12), essential=False, radius=smooth([[0, 0.3], [0.4, 1.0], [1, 1.15]]),
            edge={"noise": 0.0, "soft": 0.1}, subdiv=4,
            passes=[{"texture": CIRCLE, "map": "local", "tile": 1.0, "spin": 0.08, "blend": "additive",
                     "color": [[0, HOT], [1, LIGHT]], "alpha": smooth([[0, 0], [0.2, 0.9], [1, 0]])}])
    #  runas girando na casca, baixas (abaixo do peito) para não tapar o rosto em primeira pessoa; sem faíscas, que
    #  viravam bolas brancas na vista (as brancas do jogo eram as END_ROD do escudo legado no SkillManager)
    f.particle("runas", at=(g, d - 1), rate=0.8, sprite=RUNE, frames="random", blend="additive", bright=True,
               shape=ring(r), offset=(0, 0.75, 0), life=(16, 24), dir="none",
               vortex={"spin": 0.06, "pull": 0.0, "lift": 0.0}, spin=(-0.2, 0.2), roll=True,
               size=[[0, 0.1], [1, 0.07]], color=LIGHT, alpha=smooth([[0, 0], [0.25, 0.7], [1, 0]]))
    f.sound("som_sobe", at=0, sound="oldstories:fx.arcane_barrier_up", volume=0.35, pitch_var=0.04)
    f.sound("som_zumbido", at=(g, d), loop=True, sound="oldstories:fx.arcane_barrier_hum", volume=0.12)
    return f


def hit():
    """Um golpe absorvido (pontual, preso ao conjurador): a casca lampeja e solta faíscas pela superfície."""
    r = CONST["radius"]
    f = Fx("arcane_barrier_hit", name="Barreira Arcana: golpe", radius=r, length=8)
    f.mesh("lampejo", at=(0, 5), essential=True, form="sphere", segments=16, rings=8, radius=1.04,
           height=CONST["height"] - 2 * r, offset=(0, -0.08, 0), texture=SHELL, repeat=(4, 2), blend="additive",
           bright=True, color=[[0, HOT], [1, LIGHT]], alpha=smooth([[0, 0.75], [1, 0]]), fade=(0.06, 0.4))
    f.sound("som_golpe", at=0, sound="oldstories:fx.arcane_barrier_hit", volume=0.3, pitch_var=0.08)
    return f


def shatter():
    """A quebra (pontual): cacos de luz, o anel que abre até o raio do empurrão e um clarão."""
    c = CONST
    r = c["push_radius"]
    p = c["push_ticks"]
    n = c["break_length"]
    f = Fx("arcane_barrier_break", name="Barreira Arcana: quebra", radius=r, length=n)
    f.decal("anel", at=(0, p + 2), essential=True,
            radius=smooth([[0, 0.1], [round(p / (p + 2), 4), 1.04], [1, 1.04]]),
            edge={"noise": 0.0, "soft": 0.1}, rim={"width": 0.5, "color": HOT}, subdiv=4,
            passes=[{"texture": WASH, "map": "local", "tile": 1.0, "blend": "additive", "color": LIGHT,
                     "alpha": smooth([[0, 0.25], [0.7, 0.18], [1, 0]])},
                    {"texture": WASH, "map": "local", "tile": 1.0, "blend": "additive", "color": "#000000",
                     "rim": "tint", "alpha": smooth([[0, 1], [0.75, 1], [1, 0]])}])
    f.particle("cacos", at=0, burst=38, essential=True, sprite=SHARD, frames="random", blend="additive", bright=True,
               shape=sphere(0.85), offset=(0, 1.0, 0), life=(12, 20), dir="out", speed=(0.12, 0.42), drag=0.93,
               gravity=0.022, spin=(-0.5, 0.5), roll=True, size=[[0, 0.14], [1, 0.07]], size_var=0.35,
               color=[[0, HOT], [1, BODY]], alpha=smooth([[0, 1], [0.7, 0.9], [1, 0]]))
    f.particle("pulso", at=0, burst=34, sprite=SPARK, frames="random", blend="additive", bright=True,
               shape=ring(0.5), offset=(0, 0.15, 0), life=(p, p + 1), dir="out", speed=((r - 0.5) / p,) * 2,
               drag=1.0, size=[[0, 0.08], [1, 0.035]], color=[[0, HOT], [1, LIGHT]], alpha=[[0, 1], [0.8, 0.9], [1, 0]])
    f.particle("clarao", at=0, burst=1, sprite=GLOW, blend="additive", bright=True, shape=point(),
               offset=(0, 1.0, 0), life=(6, 6), size=[[0, 0.6], [0.25, 2.2], [1, 0.4]], color=[[0, HOT], [1, BODY]],
               alpha=[[0, 1], [1, 0]])
    f.particle("poeira", at=0, burst=12, sprite=DUST, frames="random", shape=sphere(0.7), offset=(0, 0.9, 0),
               life=(10, 16), dir="out", speed=(0.05, 0.16), drag=0.88, size=[[0, 0.18], [1, 0.45]], color=DEEP,
               alpha=smooth([[0, 0.4], [1, 0]]))
    f.sound("som_quebra", at=0, sound="oldstories:fx.arcane_barrier_shatter", volume=0.6, pitch_var=0.05)
    return f


def skill():
    c = CONST
    return {
        "name": "Barreira Arcana",
        "icon": "oldstories:skill_arcane_barrier",
        "cost": {"mana": 25},
        "cooldown_ticks": 300,
        "target": {"type": "self", "radius": c["push_radius"]},
        "phases": {"active": {"ticks": 1}},
        "events": [
            {"phase": "active", "tick": 0, "type": "shield", "amount": {"base": 20, "per": {"int": 4}},
             "duration_ticks": c["duration"],
             "fx": "oldstories:arcane_barrier_shell", "fx_hit": "oldstories:arcane_barrier_hit",
             "fx_break": "oldstories:arcane_barrier_break",
             "break_push": {"radius": c["push_radius"], "strength": [[0, 0.5], [1, 0.15]], "lift": 0.1,
                            "max_speed": 0.5}},
        ],
    }


def sounds():
    return [
        Sound("arcane_barrier_up", "arcane", kind="shot", variants=4, brightness=0.45,
              subtitle=("Barreira arcana fecha", "Arcane barrier closes")),
        Sound("arcane_barrier_hum", "arcane", kind="hum", variants=1, seconds=2.0, brightness=1.0,
              subtitle=("Barreira arcana zumbe", "Arcane barrier hums")),
        Sound("arcane_barrier_hit", "arcane", kind="hit", variants=4, brightness=0.55,
              subtitle=("Barreira arcana absorve", "Arcane barrier absorbs")),
        Sound("arcane_barrier_shatter", "arcane", kind="hit", variants=4, brightness=0.42,
              subtitle=("Barreira arcana estilhaça", "Arcane barrier shatters")),
    ]


_VIEW = {"yaw": 30, "pitch": 14, "ppb": 90, "center": (0.0, 1.0, 0.0)}
PREVIEW = {
    "arcane_barrier_shell": {"seed": 9, "view": _VIEW, "ground": "#6f8a4a"},
    "arcane_barrier_hit": {"seed": 9, "view": _VIEW, "ground": "#6f8a4a"},
    "arcane_barrier_break": {"seed": 9, "view": {"yaw": 30, "pitch": 40, "ppb": 38, "center": (0.0, 0.0, 0.5)},
                             "ground": "#6f8a4a", "area": CONST["push_radius"]},
}


# ================================================================================================== texturas


def shell_texture(w=128, h=64, nx=8, ny=4, seed=81):
    """Facetas triangulares (aditivo, preto onde é transparente), emendando em volta: cada triângulo com um brilho
    seu, arestas claras e nítidas. `nx` células em volta; `ny` na altura."""
    rng = np.random.default_rng(seed)
    cell = rng.uniform(0.02, 0.3, (ny + 1, nx, 2))
    u = (np.arange(w) + 0.5) / w * nx
    v = (np.arange(h) + 0.5) / h * ny
    U, V = np.meshgrid(u, v)
    i = np.floor(U).astype(int)
    j = np.floor(V).astype(int)
    fx_ = U - i
    fy_ = V - j
    tri = ((fx_ + fy_) >= 1.0).astype(int)
    fill = cell[j % (ny + 1), i % nx, tri]
    d_edge = np.minimum.reduce([fx_, 1 - fx_, fy_, 1 - fy_, np.abs(fx_ + fy_ - 1.0) / math.sqrt(2)])
    edge = np.clip(1 - d_edge / 0.045, 0, 1)
    a = np.clip(np.maximum(fill * 0.7, edge), 0, 1)
    rgb = np.dstack([a * 235, a * 255, a * 250])
    return Image.fromarray(np.dstack([rgb, np.full_like(a, 255)]).round().astype(np.uint8), "RGBA")


def shard_frames(n=3, s=8, seed=83):
    """Cacos: triângulos finos e angulosos, a ponta clara."""
    rng = np.random.default_rng(seed)
    out = []
    for _ in range(n):
        big = Image.new("L", (s * 8, s * 8), 0)
        d = ImageDraw.Draw(big)
        a = rng.uniform(0, math.tau)
        L = rng.uniform(0.38, 0.5) * s * 8
        wd = rng.uniform(0.1, 0.2) * s * 8
        c = s * 4
        tip = (c + math.cos(a) * L, c + math.sin(a) * L)
        tail = (c - math.cos(a) * L * 0.5, c - math.sin(a) * L * 0.5)
        n1 = (tail[0] + math.cos(a + math.pi / 2) * wd, tail[1] + math.sin(a + math.pi / 2) * wd)
        n2 = (tail[0] - math.cos(a + math.pi / 2) * wd, tail[1] - math.sin(a + math.pi / 2) * wd)
        d.polygon([tip, n1, n2], fill=255)
        img = big.resize((s, s), Image.LANCZOS)
        v = np.asarray(img, np.float32) / 255.0
        out.append(bolt._img(np.clip(v * 1.2, 0, 1)))
    return out


def textures():
    return {**bolt.textures(), "arcane_shard": shard_frames()}


def world_textures():
    return {"fx/arcane_glyph": bolt.glyph_texture(), "fx/arcane_circle": blast.circle_texture(),
            "fx/arcane_wash": blast.wash_texture(), "fx/arcane_shell": shell_texture()}
