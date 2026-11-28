"""Projétil Arcano (`arcane_bolt`), migração V2 (seção 11 da FORJA_EFEITOS_V2; ficha em `art/forge/fichas/skill_arcane_bolt.md`):
uma centelha arcana instável, esfera de luz fria e rápida que risca o ar com um fio de luz tremido e se desfaz num
estalo geométrico (anel + runa de luz) no alvo.

Jogo (`skill()`, o mesmo do projétil antigo): 4 de mana, sem recarga, instantâneo. Projétil sem gravidade a `speed`
blocos/tick (2,0), vida de 40 ticks, acerta um alvo: dano 5 + 1,0 por INT, elemento arcano.

Visual (`fx()`), tudo luz somada (arcano brilha):
- `arcane_bolt_cast` (pontual, na mão): faísca curta e um anel pequeno.
- `arcane_bolt_flight` (preso ao projétil): núcleo pulsante, fio de luz tremido (`ribbon` com textura em zigue-zague
  rolando), runas girando em volta, faíscas ao longo do caminho que somem no ar, luz pontual.
- `arcane_bolt_impact` (pontual, virado pela face atingida): clarão, anel, runa de luz no plano, estilhaços, poeira.
"""
from __future__ import annotations

import math

import numpy as np
from PIL import Image, ImageDraw

from forge.fx.v2 import Fx, cone, ring, smooth, sphere
from forge.sound import Sound

CONST = {
    "speed": 1.4,           # blocos/tick (a mesma do projétil antigo)
    "life": 40,             # ticks de voo no máximo
    "trail_age": 2.1,       # ticks de caminho no fio (4 blocos a 2/tick)
    "trail_len": 3.0,
    "glyph_life": 10,       # runa de luz no plano atingido
    "range": 6.0,           # alcance em blocos no nível 1 (a árvore de skills sobe isso depois; lido pelo `skill()`)
    "muzzle": (0.5, 0.32, 0.32),
    "eye": 1.62,
    "preview_ticks": 4,     # na prévia o projétil voa 3 ticks (6 blocos) e acerta
}

GLOW = "oldstories:fx_glow"
CORE = "oldstories:arcane_core"
RUNE = "oldstories:arcane_rune"
SPARK = "oldstories:arcane_spark"
DUST = "oldstories:dust_puff"
TRAIL = "oldstories:arcane_bolt_trail"
GLYPH = "oldstories:arcane_glyph"

LIGHT = "#9be3d6"
BODY = "#4fb0b3"
DEEP = "#2a6f7f"
HOT = "#eafffb"


# ================================================================================================== efeitos


def fx():
    return [cast(), flight(), impact()]


def cast():
    """Disparo (pontual, aos pés do conjurador, desenhado na mão): faíscas para a frente e um anel pequeno."""
    m = CONST["muzzle"]
    h = (m[0], CONST["eye"] - m[1], m[2])
    f = Fx("arcane_bolt_cast", name="Projétil Arcano: disparo", radius=0.5, length=6)
    f.particle("faiscas", at=0, burst=9, essential=True, sprite=SPARK, frames="random", blend="additive", bright=True,
               shape=cone(25, 0.2), offset=h, life=(4, 8), dir="away", speed=(0.12, 0.3), drag=0.85,
               size=[[0, 0.04], [1, 0.01]], size_var=0.3, color=[[0, HOT], [1, BODY]], alpha=[[0, 0.8], [1, 0]])
    f.sound("som_disparo", at=0, sound="oldstories:fx.arcane_bolt_shot", volume=0.4, pitch_var=0.06)
    return f


def flight():
    """Voo (preso ao projétil): núcleo, fio tremido, runas, faíscas, luz."""
    c = CONST
    f = Fx("arcane_bolt_flight", name="Projétil Arcano: voo", radius=0.3, length=4, sustain=(0, 2),
           hold=c["preview_ticks"])
    f.ribbon("fio", at=(0, 1), essential=True, blend="additive", bright=True, age=c["trail_age"],
             max_length=c["trail_len"], min_step=0.2,
             width=smooth([[0, 0.05], [0.08, 0.15], [1, 0.02]]),
             color=[[0, HOT], [0.2, LIGHT], [0.7, BODY], [1, DEEP]], alpha=smooth([[0, 1], [0.7, 0.75], [1, 0]]),
             texture=TRAIL, uv_length=1.0, scroll=1.2)
    f.particle("nucleo", at=(0, 1), rate=1, essential=True, sprite=CORE, frames="random", blend="additive",
               bright=True, shape=sphere(0.01), life=(2, 2), size=[[0, 0.17], [1, 0.14]], color=[[0, HOT], [1, LIGHT]],
               alpha=[[0, 1], [1, 0.9]])
    f.particle("halo", at=(0, 1), rate=1, sprite=GLOW, blend="additive", bright=True, shape=sphere(0.01),
               life=(2, 2), size=[[0, 0.4], [1, 0.34]], color=BODY, alpha=[[0, 0.35], [1, 0.25]])
    f.particle("runas", at=(0, 1), rate=1.2, sprite=RUNE, frames="random", blend="additive", bright=True,
               shape=sphere(0.1), life=(5, 8), spin=(-0.35, 0.35), roll=True, inherit=0.9,
               size=[[0, 0.07], [1, 0.04]], color=LIGHT, alpha=smooth([[0, 0], [0.2, 0.9], [1, 0]]))
    f.particle("faiscas", at=(0, 1), rate=5, along_path=True, inherit=0.05, sprite=SPARK, frames="random",
               blend="additive", bright=True, shape=sphere(0.14), life=(6, 12), dir="away", speed=(0.01, 0.05),
               drag=0.9, size=[[0, 0.04], [1, 0.01]], size_var=0.35, color=[[0, HOT], [1, BODY]],
               alpha=[[0, 1], [0.7, 0.8], [1, 0]])
    f.sound("som_zumbido", at=(0, 1), loop=True, sound="oldstories:fx.arcane_bolt_hum", volume=0.2)
    return f


def impact():
    """Acerto (pontual, virado pelo ricochete): clarão, anel, runa de luz, estilhaços, poeira."""
    c = CONST
    g = c["glyph_life"]
    T = lambda tick: round(tick / (g - 1), 4)
    f = Fx("arcane_bolt_impact", name="Projétil Arcano: acerto", radius=0.7, length=g)
    f.particle("clarao", at=0, burst=1, sprite=GLOW, blend="additive", bright=True, shape=sphere(0.01),
               life=(5, 5), size=[[0, 0.2], [0.3, 0.45], [1, 0.15]], color=[[0, HOT], [1, BODY]],
               alpha=[[0, 1], [1, 0]])
    f.particle("anel", at=0, burst=22, essential=True, sprite=SPARK, frames="random", blend="additive", bright=True,
               shape=ring(0.1), offset=(0, 0.1, 0), life=(6, 9), dir="out", speed=(0.14, 0.18), drag=0.9,
               size=[[0, 0.05], [1, 0.02]], color=[[0, HOT], [1, LIGHT]], alpha=[[0, 1], [1, 0]])
    f.particle("estilhacos", at=0, burst=18, sprite=SPARK, frames="random", blend="additive", bright=True,
               shape=cone(55, 0.12), offset=(0, 0.05, 0), life=(8, 14), dir="away", speed=(0.15, 0.38), drag=0.92,
               gravity=0.01, size=[[0, 0.05], [1, 0.01]], size_var=0.3, color=[[0, HOT], [1, BODY]],
               alpha=[[0, 1], [1, 0]])
    f.particle("runas", at=0, burst=5, sprite=RUNE, frames="random", blend="additive", bright=True,
               shape=sphere(0.2), life=(8, 12), dir="away", speed=(0.03, 0.07), drag=0.9, spin=(-0.3, 0.3), roll=True,
               size=[[0, 0.12], [1, 0.06]], color=LIGHT, alpha=[[0, 1], [1, 0]])
    f.particle("poeira", at=0, burst=6, sprite=DUST, frames="random", shape=sphere(0.15), life=(8, 12), dir="away",
               speed=(0.02, 0.06), drag=0.85, size=[[0, 0.15], [1, 0.4]], color=DEEP, alpha=smooth([[0, 0.45], [1, 0]]))
    f.decal("runa", at=(0, g - 1), search=3, lift=0.015, subdiv=4,
            radius=smooth([[0, 0.3], [T(3), 0.85], [1, 0.9]]), edge={"noise": 0.0, "soft": 0.2},
            passes=[{"texture": GLYPH, "map": "local", "tile": 1.0, "spin": 0.05, "blend": "additive",
                     "color": [[0, HOT], [T(3), LIGHT], [1, DEEP]], "alpha": smooth([[0, 1], [0.4, 0.8], [1, 0]])}])
    f.sound("som_estalo", at=0, sound="oldstories:fx.arcane_bolt_hit", volume=0.5, pitch_var=0.07)
    f.sound("som_xp", at=0, sound="minecraft:entity.experience_orb.pickup", volume=0.1, pitch=0.7)
    return f


def skill():
    c = CONST
    return {
        "name": "Projétil Arcano",
        "icon": "oldstories:skill_arcane_bolt",
        "cost": {"mana": 4},
        "target": {"type": "self"},
        "phases": {"active": {"ticks": 1}},
        "events": [
            {"phase": "active", "tick": 0, "type": "fx", "fx": "oldstories:arcane_bolt_cast", "at": "caster"},
            {"phase": "active", "tick": 0, "type": "projectile", "element": "arcane",
             "damage": {"base": 5, "per_int": 1.0}, "speed": c["speed"],
             "muzzle": list(c["muzzle"]), "range": c["range"],
             "fx": "oldstories:arcane_bolt_flight", "fx_impact": "oldstories:arcane_bolt_impact"},
        ],
    }


def sounds():
    return [
        Sound("arcane_bolt_shot", "arcane", kind="shot", variants=4, brightness=0.7, subtitle=("Centelha arcana dispara", "Arcane spark fires")),
        Sound("arcane_bolt_hum", "arcane", kind="loop", variants=1, seconds=2.0, brightness=0.7,
              subtitle=("Centelha arcana zumbe", "Arcane spark hums")),
        Sound("arcane_bolt_hit", "arcane", kind="hit", variants=4, brightness=0.7,
              subtitle=("Centelha arcana estala", "Arcane spark cracks")),
    ]


_V = CONST["speed"]
PREVIEW = {
    "arcane_bolt_flight": {"seed": 5, "motion": {"start": (-6.0, 1.4, 0.0), "velocity": (_V, 0.0, 0.0),
                                                 "ticks": CONST["preview_ticks"]},
                           "view": {"yaw": 24, "pitch": 18, "ppb": 34, "center": (0.0, 1.0, 0.0)}},
    "arcane_bolt_impact": {"seed": 5, "view": {"yaw": 32, "pitch": 24, "ppb": 60, "center": (0.0, 0.4, 0.0)},
                           "ground": "#6f8a4a"},
    "arcane_bolt_cast": {"seed": 5, "view": {"yaw": 30, "pitch": 16, "ppb": 60, "center": (0.6, 1.3, 0.0)}},
}


# ================================================================================================== texturas


def _img(v, rgb=(255, 255, 255)):
    """Máscara 0..1 -> RGBA branco (ou `rgb`) com alfa = máscara."""
    a = (np.clip(v, 0, 1) * 255).round().astype(np.uint8)
    arr = np.dstack([np.full(v.shape + (1,), c, np.uint8)[..., 0] for c in rgb] + [a])
    return Image.fromarray(arr, "RGBA")


def core_frames(n=2, s=16):
    """Núcleo: disco de borda dura com miolo quase branco e uma coroa fina de pontas (a 2ª quadro, girada)."""
    out = []
    y, x = np.mgrid[0:s, 0:s] + 0.5
    d = np.hypot(x - s / 2, y - s / 2) / (s / 2)
    ang = np.arctan2(y - s / 2, x - s / 2)
    for k in range(n):
        spikes = 1 + 0.18 * np.cos(4 * (ang + k * math.pi / 4))
        disc = np.clip((0.72 * spikes - d) / 0.1, 0, 1)
        core = np.clip(1 - d / 0.4, 0, 1) ** 0.7
        halo = np.clip(1 - d, 0, 1) ** 2 * 0.5
        a = np.clip(np.maximum(disc * 0.8, halo) + core * 0.4, 0, 1)
        out.append(_img(a))
    return out


def rune_frames(n=4, s=16, seed=41):
    """Runas pequenas e angulosas: três a cinco traços retos num quadrado, sempre com um traço maior."""
    rng = np.random.default_rng(seed)
    out = []
    for _ in range(n):
        big = Image.new("L", (s * 8, s * 8), 0)
        d = ImageDraw.Draw(big)
        pts = [(rng.integers(2, 6) * s, rng.integers(1, 7) * s) for _ in range(2)]
        pts = [(rng.integers(2, 14), rng.integers(1, 15)) for _ in range(5)]
        cur = pts[0]
        d.line([(cur[0] * 8, cur[1] * 8)], fill=255)
        for p in pts[1:rng.integers(3, 6)]:
            if rng.random() < 0.5:
                p = (p[0], cur[1])                      # só traços retos: horizontais, verticais, diagonais
            elif rng.random() < 0.5:
                p = (cur[0], p[1])
            d.line([(cur[0] * 8, cur[1] * 8), (p[0] * 8, p[1] * 8)], fill=255, width=9)
            cur = p
        d.line([(s * 4, s * 1), (s * 4, s * 7)], fill=180, width=7)   # espinha vertical, mais fraca
        img = big.resize((s, s), Image.LANCZOS)
        v = np.asarray(img, np.float32) / 255.0
        out.append(_img(np.clip(v * 1.3, 0, 1)))
    return out


def spark_frames(n=3, s=8):
    """Estrela de quatro pontas (a segunda e a terceira, mais finas e inclinadas)."""
    out = []
    y, x = np.mgrid[0:s, 0:s] + 0.5
    dx, dy = (x - s / 2) / (s / 2), (y - s / 2) / (s / 2)
    for k in range(n):
        th = k * math.pi / 8
        u = dx * math.cos(th) + dy * math.sin(th)
        v = -dx * math.sin(th) + dy * math.cos(th)
        arm = np.maximum(np.clip(1 - np.abs(v) / (0.16 - 0.03 * k), 0, 1) * np.clip(1 - np.abs(u), 0, 1),
                         np.clip(1 - np.abs(u) / (0.16 - 0.03 * k), 0, 1) * np.clip(1 - np.abs(v), 0, 1))
        out.append(_img(np.clip(arm * 1.2 + np.clip(1 - np.hypot(dx, dy) / 0.3, 0, 1) * 0.6, 0, 1)))
    return out


def trail_texture(w=16, h=32):
    """Fio de luz (aditivo: preto onde é transparente): u atravessa, v corre ao longo. Um fio fino de miolo claro que
    zigueza de lado a lado (ciclo inteiro em `h`, emenda ao rolar), mais um brilho largo e fraco em volta."""
    u = (np.arange(w) + 0.5) / w
    v = (np.arange(h) + 0.5) / h
    U, V = np.meshgrid(u, v)
    tri = np.abs(((V * 3) % 1) * 2 - 1)                       # triângulo 0..1, três zigues por volta
    cx = 0.5 + (tri - 0.5) * 0.45
    line = np.clip(1 - np.abs(U - cx) / 0.09, 0, 1)
    glow = np.clip(1 - np.abs(U - 0.5) / 0.5, 0, 1) ** 2 * 0.35
    pulse = 0.65 + 0.35 * np.sin(2 * math.pi * V)
    a = np.clip((line * 1.1 + glow) * pulse, 0, 1)
    rgb = np.dstack([a * 235, a * 255, a * 250])
    return Image.fromarray(np.dstack([rgb, np.full_like(a, 255)]).round().astype(np.uint8), "RGBA")


def glyph_texture(n=128):
    """Círculo arcano pequeno (aditivo: branco no preto): aro duplo com cortes, triângulo e quadrado girados e um
    ponto central."""
    s = n * 2
    img = Image.new("L", (s, s), 0)
    d = ImageDraw.Draw(img)
    c = s / 2
    R = s / 2

    def circ(fr, w):
        r = R * fr
        d.ellipse((c - r, c - r, c + r, c + r), outline=255, width=w)

    circ(0.94, 9)
    circ(0.8, 6)
    for k in range(3):                                          # cortes no aro de fora (apaga trechos)
        a = k * math.tau / 3 + 0.4
        d.arc((c - R * 0.94, c - R * 0.94, c + R * 0.94, c + R * 0.94), math.degrees(a) - 8, math.degrees(a) + 8,
              fill=0, width=9)
    for sides, rot, r in ((3, -math.pi / 2, 0.8), (4, math.pi / 4, 0.8)):
        pts = [(c + math.cos(rot + k * math.tau / sides) * R * r, c + math.sin(rot + k * math.tau / sides) * R * r)
               for k in range(sides)]
        d.line(pts + pts[:1], fill=255, width=7)
    d.ellipse((c - R * 0.07, c - R * 0.07, c + R * 0.07, c + R * 0.07), fill=255)
    img = img.resize((n, n), Image.LANCZOS)
    v = np.asarray(img, np.float32) / 255.0
    y, x = np.mgrid[0:n, 0:n] + 0.5
    dist = np.hypot(x - n / 2, y - n / 2) / (n / 2)
    v = np.where(dist > 0.99, 0, np.maximum(v, 0.15 * np.clip(1 - np.abs(dist - 0.9) / 0.06, 0, 1)))
    rgb = np.dstack([v * 235, v * 255, v * 250])
    return Image.fromarray(np.dstack([rgb, np.full_like(v, 255)]).round().astype(np.uint8), "RGBA")


def textures():
    return {"arcane_core": core_frames(), "arcane_rune": rune_frames(), "arcane_spark": spark_frames()}


def world_textures():
    return {"fx/arcane_bolt_trail": trail_texture(), "fx/arcane_glyph": glyph_texture()}
