"""Explosão Arcana (`arcane_blast`), migração V2 (seção 11 da FORJA_EFEITOS_V2; ficha em
`art/forge/fichas/skill_arcane_blast.md`): o Mago desenha um círculo arcano aos pés e o detona em dois tempos. Um
**pulso** de luz afasta o enxame e, `echo` ticks depois, um **eco** volta e o junta de novo no centro.

Jogo (`skill()`): 14 de mana, recarga de 7 s, conjuração de 10 ticks interrompível. Alvo `self`, raio 4, cilindro de
3 blocos. Pulso: dano 3 + 0,6 por INT (arcano) e empurrão para fora, mais forte perto do centro. Eco: o mesmo dano e
um puxão para o centro, mais forte na borda (zero perto do conjurador). O eco vem em `echo` ticks (12), acima da
janela de invulnerabilidade de 10 ticks, então o tipo de dano comum acerta de novo.

Visual (`fx()`), tudo luz somada (arcano brilha), tudo das mesmas constantes:
- `arcane_blast_cast` (preso ao conjurador, durante a conjuração): o círculo arcano no chão com o raio exato (a
  telegrafia, todos veem), anel de faíscas na borda, runas subindo pelas pernas.
- `arcane_blast_wave` (pontual, no começo da fase ativa): pulso (clarão, anel que abre até a borda, estilhaços, runas),
  o círculo aceso entre os dois golpes, e o eco (anel que volta da borda ao centro, estilhaços para dentro, clarão
  pequeno no centro).
"""
from __future__ import annotations

import math

import numpy as np
from PIL import Image, ImageDraw

from forge.fx.v2 import Fx, cone, disc, point, ring, smooth, sphere
from forge.fx.skills import arcane_bolt as bolt
from forge.sound import Sound

CONST = {
    "radius": 4.0,          # raio da área: o da telegrafia, dos anéis e do jogo
    "height": 3.0,
    "cast": 10,             # conjuração
    "echo": 12,             # tick do eco na fase ativa (acima da invulnerabilidade de 10 ticks: o dano acerta de novo)
    "active": 16,           # fase ativa: o eco ainda corre ~4 ticks, o resto assenta
    "recover": 8,
    "pulse_ticks": 5,       # o anel do pulso leva isso para chegar à borda
    "echo_ticks": 4,        # o do eco, da borda ao centro
    "circle_grow": 6,       # o círculo de telegrafia abre em tantos ticks
    "cast_tail": 2,         # o círculo da conjuração se apaga e o da fase ativa assume
}

GLOW = "oldstories:fx_glow"
RUNE = bolt.RUNE
SPARK = bolt.SPARK
DUST = bolt.DUST
GLYPH = "oldstories:arcane_glyph"
CIRCLE = "oldstories:arcane_circle"
WASH = "oldstories:arcane_wash"          # branco liso: o decalque só revela o disco; a borda do disco é o anel

LIGHT = bolt.LIGHT
BODY = bolt.BODY
DEEP = bolt.DEEP
HOT = bolt.HOT


# ================================================================================================== efeitos


def fx():
    return [cast(), pulse(), echo()]


def cast():
    """Conjuração (preso ao conjurador): o círculo com o raio exato, anel de faíscas na borda, runas nas pernas."""
    c = CONST
    n = c["cast"]
    r = c["radius"]
    g = c["circle_grow"]
    tail = c["cast_tail"]
    k = n + tail
    T = lambda tick: round(tick / (k - 1), 4)
    #  segurado até o servidor soltar (fim da conjuração) ou parar (interrompida); `hold` é a reserva
    f = Fx("arcane_blast_cast", name="Explosão Arcana: conjuração", radius=r, length=k, sustain=(g, n), hold=20)
    f.decal("circulo", at=(0, k - 1), essential=True, radius=smooth([[0, 0.15], [T(g), 1.0], [1, 1.0]]),
            edge={"noise": 0.0, "soft": 0.1}, subdiv=4,
            passes=[{"texture": CIRCLE, "map": "local", "tile": 1.0, "spin": 0.0, "blend": "additive",
                     "color": [[0, BODY], [T(g), LIGHT], [T(n), HOT], [1, HOT]],
                     "alpha": smooth([[0, 0], [T(g), 0.9], [T(n - 1), 0.95], [1, 0]])},
                    {"texture": GLYPH, "map": "local", "tile": 0.8, "spin": 0.04, "blend": "additive",
                     "color": LIGHT, "alpha": smooth([[0, 0], [T(g), 0.6], [T(n - 1), 0.75], [1, 0]])}])
    f.particle("borda", at=(2, n - 1), rate=[[0, 2], [1, 8]], essential=True, sprite=SPARK, frames="life",
               blend="additive", bright=True, shape=ring(r * 0.97), offset=(0, 0.1, 0), life=(6, 10), dir="up",
               speed=(0.02, 0.06), drag=0.9, size=[[0, 0.08], [1, 0.03]], color=[[0, HOT], [1, LIGHT]],
               alpha=[[0, 1], [1, 0]])
    f.particle("runas_pernas", at=(0, n - 1), rate=[[0, 0.6], [1, 2.4]], sprite=RUNE, frames="random",
               blend="additive", bright=True, shape=disc(0.5), offset=(0, 0.1, 0), life=(14, 20), dir="up",
               speed=(0.04, 0.08), spin=(-0.25, 0.25), roll=True, size=[[0, 0.1], [1, 0.05]], color=LIGHT,
               alpha=smooth([[0, 0], [0.25, 0.9], [1, 0]]))
    f.particle("sobe", at=(g, n - 1), rate=3, sprite=SPARK, frames="random", blend="additive", bright=True,
               shape=disc(r * 0.8), offset=(0, 0.1, 0), life=(12, 18), dir="up", speed=(0.03, 0.07),
               size=[[0, 0.06], [1, 0.02]], color=[[0, HOT], [1, BODY]], alpha=smooth([[0, 0], [0.3, 0.8], [1, 0]]))
    f.particle("solta", at=n, burst=14, sprite=SPARK, frames="random", blend="additive", bright=True,
               shape=point(), offset=(0, 0.2, 0), life=(6, 10), dir="up", speed=(0.1, 0.25), spread=0.5,
               size=[[0, 0.1], [1, 0.03]], color=HOT, alpha=[[0, 1], [1, 0]])
    f.sound("som_carga", at=(0, n - 1), loop=True, sound="oldstories:fx.arcane_blast_charge", volume=0.6)
    return f


def pulse():
    """Pulso e o círculo aceso entre os golpes (pontual, no começo da fase ativa)."""
    c = CONST
    r = c["radius"]
    e = c["echo"]
    p = c["pulse_ticks"]
    q = c["echo_ticks"]
    k = e + q + 8                                                   # o fim assenta depois do eco
    T = lambda tick: round(tick / (k - 1), 4)
    f = Fx("arcane_blast_pulse", name="Explosão Arcana: pulso", radius=r, length=k)

    #  o círculo aceso entre os dois golpes (assume o da conjuração: nasce já aceso e se apaga depois do eco)
    f.decal("circulo", at=(0, k - 1), essential=True, radius=1.0, edge={"noise": 0.0, "soft": 0.1}, subdiv=4,
            passes=[{"texture": CIRCLE, "map": "local", "tile": 1.0, "spin": 0.0, "blend": "additive",
                     "color": [[0, HOT], [T(p), LIGHT], [T(e), HOT], [1, DEEP]],
                     "alpha": smooth([[0, 0.3], [T(1), 0.4], [T(p), 0.4], [T(p + 3), 0.95], [T(e), 0.95], [T(e + q), 0.7], [1, 0]])},
                    {"texture": GLYPH, "map": "local", "tile": 0.8, "spin": 0.09, "blend": "additive",
                     "color": LIGHT,
                     "alpha": smooth([[0, 0.5], [T(1), 0.35], [T(p), 0.35], [T(p + 3), 0.8], [T(e), 0.8], [T(e + q), 0.5], [1, 0]]),
                     "flicker": 0.1}])

    # ---------------------------------------------------------------- pulso (tick 0): para fora
    #  o decalque não escala a textura, só a máscara: o anel é a borda da máscara (`rim`) enquanto o raio cresce
    f.decal("anel_pulso", at=(0, p + 2), essential=True,
            radius=smooth([[0, 0.1], [round(p / (p + 2), 4), 1.04], [1, 1.04]]),
            edge={"noise": 0.0, "soft": 0.1}, rim={"width": 0.55, "color": HOT}, subdiv=4,
            passes=[{"texture": WASH, "map": "local", "tile": 1.0, "blend": "additive", "color": LIGHT,
                     "alpha": smooth([[0, 0.28], [0.7, 0.2], [1, 0]])},
                    {"texture": WASH, "map": "local", "tile": 1.0, "blend": "additive", "color": "#000000",
                     "rim": "tint", "alpha": smooth([[0, 1], [0.75, 1], [1, 0]])}])
    f.particle("clarao", at=0, burst=1, sprite=GLOW, blend="additive", bright=True, shape=point(),
               offset=(0, 0.25, 0), life=(6, 6), size=[[0, 0.7], [0.25, 2.2], [1, 0.5]], color=[[0, HOT], [1, BODY]],
               alpha=[[0, 1], [1, 0]])
    f.particle("pulso", at=0, burst=44, essential=True, sprite=SPARK, frames="random", blend="additive", bright=True,
               shape=ring(0.35), offset=(0, 0.15, 0), life=(p, p + 1), dir="out", speed=((r - 0.35) / p,) * 2,
               drag=1.0, size=[[0, 0.09], [1, 0.04]], color=[[0, HOT], [1, LIGHT]], alpha=[[0, 1], [0.8, 0.9], [1, 0]])
    f.particle("estilhacos", at=0, burst=22, sprite=SPARK, frames="random", blend="additive", bright=True,
               shape=ring(0.4), offset=(0, 0.2, 0), life=(10, 16), dir="out", speed=(0.15, 0.55), drag=0.9,
               gravity=0.012, size=[[0, 0.07], [1, 0.015]], size_var=0.3, color=[[0, HOT], [1, BODY]],
               alpha=[[0, 1], [1, 0]])
    f.particle("runas", at=0, burst=9, sprite=RUNE, frames="random", blend="additive", bright=True,
               shape=ring(0.5), offset=(0, 0.3, 0), life=(10, 14), dir="out", speed=(0.08, 0.22), drag=0.9,
               spin=(-0.3, 0.3), roll=True, size=[[0, 0.12], [1, 0.06]], color=LIGHT,
               alpha=smooth([[0, 1], [1, 0]]))
    f.particle("poeira", at=0, burst=16, sprite=DUST, frames="random", shape=ring(0.5), offset=(0, 0.1, 0),
               life=(10, 16), dir="out", speed=(0.12, 0.3), drag=0.85, size=[[0, 0.2], [1, 0.5]], color=DEEP,
               alpha=smooth([[0, 0.4], [1, 0]]))
    f.camera_shake("batida", at=(0, 8), intensity=smooth([[0, 0.5], [1, 0]]), range=(2, 8), freq=10, roll=0.1)
    f.sound("som_pulso", at=0, sound="oldstories:fx.arcane_blast_pulse", volume=0.8, pitch_var=0.05)
    f.sound("som_sino", at=0, sound="minecraft:block.amethyst_block.chime", volume=0.35, pitch=0.6)

    # ---------------------------------------------------------------- entre os golpes: faíscas puxadas para dentro
    f.particle("puxa", at=(3, e - 1), rate=[[0, 2], [1, 7]], sprite=SPARK, frames="random", blend="additive",
               bright=True, shape=ring(r * 0.9), offset=(0, 0.15, 0), life=(6, 9), dir="in", speed=(0.05, 0.14),
               drag=0.95, size=[[0, 0.06], [1, 0.02]], color=[[0, LIGHT], [1, BODY]],
               alpha=smooth([[0, 0], [0.3, 0.9], [1, 0]]))

    return f


def echo():
    """Eco (pontual, no tick `echo` da fase ativa): o anel volta da borda ao centro e fecha num clarão pequeno."""
    c = CONST
    r = c["radius"]
    q = c["echo_ticks"]
    f = Fx("arcane_blast_echo", name="Explosão Arcana: eco", radius=r, length=q + 8)
    f.decal("anel_eco", at=(0, q + 2), essential=True,
            radius=smooth([[0, 1.04], [round(q / (q + 2), 4), 0.1], [1, 0.1]]),
            edge={"noise": 0.0, "soft": 0.1}, rim={"width": 0.55, "color": HOT}, subdiv=4,
            passes=[{"texture": WASH, "map": "local", "tile": 1.0, "blend": "additive", "color": BODY,
                     "alpha": smooth([[0, 0.05], [0.4, 0.25], [1, 0]])},
                    {"texture": WASH, "map": "local", "tile": 1.0, "blend": "additive", "color": "#000000",
                     "rim": "tint", "alpha": smooth([[0, 0.9], [0.7, 1], [1, 0]])}])
    f.particle("eco", at=0, burst=40, essential=True, sprite=SPARK, frames="random", blend="additive", bright=True,
               shape=ring(r), offset=(0, 0.15, 0), life=(q, q), dir="in", speed=(r / q, r / q), drag=1.0,
               size=[[0, 0.07], [1, 0.1]], color=[[0, LIGHT], [1, HOT]], alpha=[[0, 0.8], [0.7, 1], [1, 0]])
    f.particle("eco_estilhacos", at=0, burst=16, sprite=SPARK, frames="random", blend="additive", bright=True,
               shape=ring(r * 0.9), offset=(0, 0.2, 0), life=(8, 12), dir="in", speed=(0.15, 0.4), drag=0.9,
               size=[[0, 0.06], [1, 0.015]], size_var=0.3, color=[[0, LIGHT], [1, BODY]], alpha=[[0, 1], [1, 0]])
    f.particle("fecha", at=q, burst=1, sprite=GLOW, blend="additive", bright=True, shape=point(),
               offset=(0, 0.25, 0), life=(5, 5), size=[[0, 0.3], [0.3, 1.1], [1, 0.2]],
               color=[[0, HOT], [1, LIGHT]], alpha=[[0, 1], [1, 0]])
    f.particle("fecha_faiscas", at=q, burst=12, sprite=SPARK, frames="random", blend="additive", bright=True,
               shape=point(), offset=(0, 0.3, 0), life=(8, 12), dir="up", speed=(0.08, 0.22), spread=0.7, gravity=0.01,
               size=[[0, 0.06], [1, 0.015]], color=HOT, alpha=[[0, 1], [1, 0]])
    f.sound("som_eco", at=0, sound="oldstories:fx.arcane_blast_echo", volume=0.7, pitch_var=0.05)
    f.sound("som_xp", at=0, sound="minecraft:entity.experience_orb.pickup", volume=0.12, pitch=0.7)
    return f


def skill():
    c = CONST
    dmg = {"base": 3, "per": {"int": 0.6}}
    return {
        "name": "Explosão Arcana",
        "icon": "oldstories:skill_arcane_blast",
        "cost": {"mana": 14},
        "cooldown_ticks": 140,
        "target": {"type": "self", "radius": c["radius"], "height": c["height"]},
        "phases": {
            "cast": {"ticks": c["cast"], "interruptible": True, "fx": "oldstories:arcane_blast_cast", "on": "caster"},
            "active": {"ticks": c["active"]},
            "recover": {"ticks": c["recover"]},
        },
        "events": [
            {"phase": "active", "tick": 0, "type": "fx", "fx": "oldstories:arcane_blast_pulse", "at": "caster"},
            #  pulso: dano e empurrão para fora, mais forte perto do centro, uma vez por alvo
            {"phase": "active", "tick": 0, "type": "damage", "shape": "area", "height": c["height"], "amount": dmg,
             "element": "arcane", "damage_type": "oldstories:spell", "hit_interval": 200},
            {"phase": "active", "tick": 0, "type": "push", "shape": "area", "height": c["height"],
             "strength": [[0, 0.5], [1, 0.2]], "lift": [[0, 0.12], [1, 0.05]], "max_speed": 0.55, "hit_interval": 200},
            {"phase": "active", "tick": c["echo"], "type": "fx", "fx": "oldstories:arcane_blast_echo", "at": "caster"},
            #  eco: o mesmo dano e puxão para o centro, quase zero junto do conjurador
            {"phase": "active", "tick": c["echo"], "type": "damage", "shape": "area", "height": c["height"],
             "amount": dmg, "element": "arcane", "damage_type": "oldstories:spell", "hit_interval": 200},
            {"phase": "active", "tick": c["echo"], "type": "pull", "shape": "area", "height": c["height"],
             "strength": [[0, 0.0], [0.4, 0.1], [1, 0.2]], "max_speed": 0.35, "hit_interval": 200},
        ],
    }


def sounds():
    return [
        Sound("arcane_blast_charge", "arcane", kind="loop", variants=1, seconds=2.0, brightness=0.55,
              subtitle=("Círculo arcano zumbe", "Arcane circle hums")),
        Sound("arcane_blast_pulse", "arcane", kind="hit", variants=4, brightness=0.55,
              subtitle=("Pulso arcano estoura", "Arcane pulse bursts")),
        Sound("arcane_blast_echo", "arcane", kind="shot", variants=4, brightness=0.8,
              subtitle=("Eco arcano retorna", "Arcane echo returns")),
    ]


PREVIEW = {
    "arcane_blast_cast": {"seed": 7, "view": {"yaw": 30, "pitch": 48, "ppb": 30, "center": (0.0, 0.0, 0.5)},
                          "ground": "#6f8a4a", "area": CONST["radius"]},
    "arcane_blast_pulse": {"seed": 7, "view": {"yaw": 30, "pitch": 48, "ppb": 30, "center": (0.0, 0.0, 0.5)},
                           "ground": "#6f8a4a", "area": CONST["radius"]},
    "arcane_blast_echo": {"seed": 7, "view": {"yaw": 30, "pitch": 48, "ppb": 30, "center": (0.0, 0.0, 0.5)},
                          "ground": "#6f8a4a", "area": CONST["radius"]},
}


# ================================================================================================== texturas


def _additive(v):
    """Máscara 0..1 -> RGBA aditivo (preto onde é transparente), tom frio como o `arcane_glyph`."""
    v = np.clip(v, 0, 1)
    rgb = np.dstack([v * 235, v * 255, v * 250])
    return Image.fromarray(np.dstack([rgb, np.full_like(v, 255)]).round().astype(np.uint8), "RGBA")


def _polar(n):
    y, x = np.mgrid[0:n, 0:n] + 0.5
    dx, dy = (x - n / 2) / (n / 2), (y - n / 2) / (n / 2)
    return np.hypot(dx, dy), np.arctan2(dy, dx)


def wash_texture(n=8):
    """Branco liso aditivo: o decalque do anel só revela o disco com ele e pinta a borda."""
    return _additive(np.ones((n, n), np.float32))


def circle_texture(n=256):
    """Círculo de telegrafia (aditivo): o aro fino de borda em 0,97 (a área exata do jogo), um aro interno com
    marcas, a estrela de oito pontas inscrita e quatro pontos cardeais."""
    s = n * 2
    img = Image.new("L", (s, s), 0)
    dr = ImageDraw.Draw(img)
    c = s / 2
    R = s / 2

    def circ(fr, w):
        r = R * fr
        dr.ellipse((c - r, c - r, c + r, c + r), outline=255, width=w)

    circ(0.97, 9)
    circ(0.9, 4)
    for k in range(48):                                    # marcas entre os dois aros
        t = k * math.tau / 48
        w = 5 if k % 4 else 8
        dr.line([(c + math.cos(t) * R * 0.9, c + math.sin(t) * R * 0.9),
                 (c + math.cos(t) * R * (0.97 if k % 4 else 0.945), c + math.sin(t) * R * (0.97 if k % 4 else 0.945))],
                fill=255, width=w)
    for rot in (0, math.pi / 4):                           # estrela de oito pontas = dois quadrados
        pts = [(c + math.cos(rot + k * math.pi / 2) * R * 0.72, c + math.sin(rot + k * math.pi / 2) * R * 0.72)
               for k in range(4)]
        dr.line(pts + pts[:1], fill=255, width=5)
    circ(0.46, 4)
    for k in range(4):
        t = k * math.pi / 2
        x, y = c + math.cos(t) * R * 0.55, c + math.sin(t) * R * 0.55
        dr.ellipse((x - 9, y - 9, x + 9, y + 9), fill=255)
    img = img.resize((n, n), Image.LANCZOS)
    v = np.asarray(img, np.float32) / 255.0
    d, _ = _polar(n)
    v = np.where(d > 0.995, 0, v)
    return _additive(v)


def textures():
    return bolt.textures()


def world_textures():
    return {"fx/arcane_glyph": bolt.glyph_texture(), "fx/arcane_circle": circle_texture(),
            "fx/arcane_wash": wash_texture()}
