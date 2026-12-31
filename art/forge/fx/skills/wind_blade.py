"""Lâmina de Vento (`wind_blade`), C5 da reforma do Mago (docs/CLASSES_MAGO.md 6.1; ficha em
`art/forge/fichas/skill_wind_blade.md`): uma meia-lua de ar comprimido, deitada e afiada, que atravessa a fila.

Jogo (`skill()`), por rank (C3, `art/forge/lab/propostas/mage.json`): dano 40 → 52% do Poder Mágico, mana 7 → 8,
recarga 1,5 s, alcance 12 → 16 (o maior da árvore), atravessa 3 alvos.

Visual (`fx()`): ar não é energia, então o corpo é translúcido com a luz do mundo e só o fio tem brilho próprio.
- `wind_blade_cast` (na mão): o ar abre em leque deitado.
- `wind_blade_flight` (preso ao projétil): a lâmina nasce pequena e abre em 3 ticks. É uma lua crescente deitada (folha)
  com o ar correndo do fio para trás, e uma cunha de pé por cima (tubo de perfil afiado, textura só no arco da frente):
  em primeira pessoa a câmera está no plano do voo e só a cunha se lê. Atrás, arcos finos de esteira e um risco em cada
  ponta. Na saída ela alarga e se desfaz.
- `wind_blade_pierce` (acerto que atravessa): risco horizontal, e o corte continua num arco que abre para a frente.
- `wind_blade_impact` (acerto final): o risco, e a lâmina se abre num disco de ar com poeira.
Tudo no acerto é deitado, como a lâmina: fiapo em toda direção lia como asterisco.

O vento em volta: correntes compridas atrás da lâmina, volutas (o traço que se enrola), pó levantado do chão e palha.

Som: rajada, sem estalo nem metal: receita `airblade` e gravações do Breeze (`SONS`, pelo id, nunca acima do tom).
"""
from __future__ import annotations

import math

import numpy as np
from PIL import Image

from forge.fx.v2 import Fx, cone, ring, smooth, sphere
from forge.sound import Sound

CONST = {
    "speed": 1.1,           # blocos/tick (acima de 1,2 o olho perde o projétil)
    "range": [12, 13, 14, 15, 16],
    "power": [40, 44, 48, 49, 52],
    "mana": [7, 7, 8, 8, 8],
    "cooldown": 30,
    "falloff": 0.2,         # dano perdido a cada mob atravessado, até o rank 5
    "knockback": 0.5,       # empurrão a mais, do rank 3 em diante
    "pierce": 3,            # atravessa 3 e para no 4º
    "radius": 0.76,         # raio do arco (blocos)
    "half_arc": 74,         # meia abertura do arco (graus)
    "thick": 0.3,           # altura da cunha no meio (blocos)
    "form": 3,              # ticks para a lâmina abrir ao sair da mão
    "fade": 5,              # ticks para se desfazer no fim do alcance
    "muzzle": (0.6, 0.38, 0.2),
    "eye": 1.62,
    "preview_ticks": 11,    # 12 blocos: o alcance do rank 1
}
TIP = CONST["radius"] * math.sin(math.radians(CONST["half_arc"]))      # meia largura
BACK = -CONST["radius"] * 0.9       # centro do arco; o fio fica logo à frente do projétil

#  som aprovado em 2026-12-22 ("ventania"): efeito -> [(evento, volume, tom)]. O nosso é `oldstories:fx.*`.
#  Fora de propósito: `item.trident.hit` (metal) e `player.attack.sweep` (pico e queda em 50 ms: tapa).
SONS = {
    "cast": [("minecraft:entity.breeze.shoot", 0.42, 0.95), ("oldstories:fx.wind_blade_shot", 1.0, 1.0)],
    "pierce": [("oldstories:fx.wind_blade_pierce", 0.8, 1.0), ("minecraft:entity.wind_charge.throw", 0.5, 0.9)],
    "impact": [("minecraft:entity.breeze.wind_burst", 0.4, 0.95), ("oldstories:fx.wind_blade_burst", 1.0, 1.0)],
}

BLADE = "oldstories:wind_blade"
EDGE = "oldstories:wind_blade_edge"
FLAT = "oldstories:wind_blade_flat"
FLOW = "oldstories:wind_blade_flow"
ARC = "oldstories:wind_blade_arc"
GUST = "oldstories:wind_blade_gust"
CUT = "oldstories:wind_blade_cut"
TRAIL = "oldstories:wind_tip"
WISP = "oldstories:wind_wisp"
CURL = ("oldstories:wind_curl_a", "oldstories:wind_curl_b")
STREAM = "oldstories:wind_stream"
STRAW = "oldstories:wind_straw"
DUST = "oldstories:dust_puff"

WHITE = "#f7fbf4"
AIR = "#dbe8d9"
MOSS = "#93c2a8"


def fx():
    return [cast(), flight(), pierce(), impact()]


def _sons(f, which):
    for i, (ident, volume, pitch) in enumerate(SONS[which]):
        f.sound(f"som_{i}", at=0, sound=ident, volume=volume, pitch=pitch, pitch_var=0.05, source="player")


def _fan(f, name, burst, offset=(0, 0, 0), speed=(0.14, 0.34), life=(5, 9), size=(0.18, 0.5), arc=100,
         essential=True):
    """Fiapos deitados abrindo em leque no plano da lâmina."""
    f.particle(name, at=0, burst=burst, essential=essential, sprite=WISP, frames="random", roll=False,
               shape=ring(0.18, arc=arc), offset=offset, life=life, dir="out", speed=speed, drag=0.82,
               size=[[0, size[0]], [1, size[1]]], size_var=0.35, color=[[0, WHITE], [1, MOSS]],
               alpha=smooth([[0, 0.8], [1, 0]]))


def _curls(f, name, at, offset, area, level=0.6, size=(0.34, 0.62), life=(8, 12), **kw):
    """Volutas: o traço de vento que corre e se enrola na ponta (o quadro segue a vida), nas duas mãos."""
    for tag, sprite in zip("ab", CURL):
        f.particle(f"{name}_{tag}", at=at, sprite=sprite, frames="life", roll=False, shape=area, offset=offset, life=life,
                   drag=0.9, size=[[0, size[0]], [1, size[1]]], size_var=0.3, color=[[0, WHITE], [1, AIR]],
                   alpha=smooth([[0, level], [0.7, level * 0.8], [1, 0]]), **kw)


def cast():
    """Disparo (pontual, na mão): o ar abre em leque deitado para a frente."""
    m = CONST["muzzle"]
    hand = (m[0], CONST["eye"] - m[1], m[2])
    f = Fx("wind_blade_cast", name="Lâmina de Vento: disparo", radius=0.6, length=3)
    _fan(f, "leque", 12, offset=hand, arc=100)
    f.particle("sopro", at=0, burst=9, sprite=DUST, frames="random", shape=cone(20, 0.2), offset=hand, life=(5, 9),
               dir="away", speed=(0.08, 0.2), drag=0.82, size=[[0, 0.08], [1, 0.26]], size_var=0.3, color=AIR,
               alpha=smooth([[0, 0.4], [1, 0]]))
    f.particle("jato", at=(0, 2), rate=5, sprite=WISP, frames="random", roll=False, shape=cone(16, 0.3), offset=hand,
               life=(6, 10), dir="away", speed=(0.25, 0.55), drag=0.86, size=[[0, 0.2], [1, 0.5]], size_var=0.35,
               color=[[0, WHITE], [1, MOSS]], alpha=smooth([[0, 0.7], [1, 0]]))
    _curls(f, "voluta", 0, (hand[0] + 0.3, hand[1], hand[2]), sphere(0.35), burst=1, dir="forward", speed=(0.08, 0.2))
    _sons(f, "cast")
    return f


def flight():
    c = CONST
    a, b = c["form"], c["form"] + 2
    out = b + c["fade"]
    T = lambda tick: round(tick / out, 4)      # noqa: E731
    f = Fx("wind_blade_flight", name="Lâmina de Vento: voo", radius=1.0, length=out + 1, sustain=(a, b),
           hold=c["preview_ticks"] - b)
    R = c["radius"]
    size = smooth([[0, R * 0.3], [T(a), R], [T(b), R], [1, R * 1.7]])

    def life(level):
        return smooth([[0, level * 0.5], [T(1), level], [T(b), level], [T(b + 2), level * 0.35], [1, 0]])

    def flat(name, tex, inner, back=0.0, **kw):
        f.mesh(name, at=(0, out), form="ring", segments=48, rings=5, inner=inner, radius=size,
               offset=(BACK - back, 0, 0), texture=tex, blend="translucent", **kw)

    def wedge(name, tex, thick, **kw):
        f.mesh(name, at=(0, out), form="funnel", segments=48, rings=6, radius=size, height=thick,
               profile=[[0, 0.84], [0.5, 1.0], [1, 0.84]], offset=(BACK, -thick / 2, 0), texture=tex,
               blend="translucent", **kw)

    #  da mais longe para a mais perto: esteira, folha, ar correndo, cunha, fio
    for i, (back, level) in enumerate(((1.25, 0.16), (0.82, 0.28), (0.42, 0.45))):
        flat(f"esteira_{3 - i}", ARC, 0.8, back=back, color=MOSS if i < 2 else AIR, alpha=life(level))
    flat("folha", FLAT, 0.45, essential=True, color=AIR, alpha=life(0.85))
    flat("ar", FLOW, 0.45, color=WHITE, alpha=life(0.8), repeat=(1, 1), scroll=(0, 0.17), fade=(0.35, 0.12))
    wedge("cunha", BLADE, c["thick"], essential=True, color=WHITE, alpha=life(0.8))
    wedge("fio", EDGE, c["thick"], essential=True, bright=True, color="#ffffff", alpha=life(1.0))
    x_tip = BACK + R * math.cos(math.radians(c["half_arc"]))
    for lado, z in (("esq", -TIP), ("dir", TIP)):
        f.ribbon(f"ponta_{lado}", at=(2, b - 1), age=3.6, max_length=3.6, min_step=0.15, offset=(x_tip, 0, z),
                 width=smooth([[0, 0.03], [0.12, 0.1], [1, 0.01]]), color=[[0, WHITE], [1, MOSS]],
                 alpha=smooth([[0, 0.9], [1, 0]]), texture=TRAIL, uv_length=1.5, scroll=0.4)
    #  o vento que a lâmina arrasta: correntes compridas de tamanhos diferentes, volutas que ficam para trás e o pó do chão
    for i, (dy, z, age, wide, level) in enumerate(((0.2, -0.42, 6.5, 0.09, 0.5), (-0.24, 0.3, 5.0, 0.12, 0.42),
                                                   (0.3, 0.16, 4.2, 0.07, 0.5), (-0.12, -0.14, 7.5, 0.1, 0.36),
                                                   (0.05, 0.56, 5.6, 0.08, 0.42))):
        f.ribbon(f"corrente_{i}", at=(1, b - 1), age=age, max_length=age * 1.1, min_step=0.15, offset=(-0.35 - 0.1 * i, dy, z),
                 width=smooth([[0, 0.01], [0.3, wide], [1, 0.02]]), color=[[0, WHITE], [1, MOSS]],
                 alpha=smooth([[0, 0], [0.2, level], [1, 0]]), texture=STREAM, uv_length=2.6, scroll=0.22 + 0.05 * i)
    _curls(f, "voluta", (1, b - 1), (-1.0, 0.0, 0.0), sphere(0.6), level=0.5, rate=0.3, along_path=True, inherit=0.22)
    f.particle("chao", at=(0, b - 1), rate=1.6, along_path=True, inherit=0.25, sprite=DUST, frames="random",
               shape=ring(0.45), offset=(-0.7, -1.1, 0), life=(8, 14), dir="out", speed=(0.03, 0.1), drag=0.9,
               size=[[0, 0.12], [1, 0.42]], size_var=0.35, color="#ffffff", ground_tint=0.6,
               alpha=smooth([[0, 0], [0.2, 0.34], [1, 0]]))
    f.particle("fiapos", at=(0, b - 1), rate=2.4, along_path=True, inherit=0.15, sprite=WISP, frames="random", roll=False,
               shape=ring(0.5), offset=(-0.8, 0, 0), life=(5, 9), drag=0.9, size=[[0, 0.16], [1, 0.36]],
               size_var=0.35, color=[[0, AIR], [1, MOSS]], alpha=smooth([[0, 0], [0.2, 0.5], [1, 0]]))
    f.particle("palha", at=(0, b - 1), rate=1.6, along_path=True, inherit=0.3, sprite=STRAW, frames="random",
               shape=sphere(0.5), offset=(-0.6, -0.1, 0), life=(9, 15), dir="up", speed=(0.01, 0.05), drag=0.93,
               gravity=0.012, spin=(-0.4, 0.4), turbulence={"strength": 0.03, "scale": 0.8, "speed": 0.3},
               size=[[0, 0.06], [1, 0.05]], size_var=0.3, color="#c4bd86", alpha=[[0, 0.9], [0.7, 0.8], [1, 0]])
    #  sem laço de som: o voo dura meio segundo, e um chiado contínuo só cobria o disparo e o corte
    return f


def _cut(f, size):
    """O risco no corpo: horizontal, fino, 4 ticks."""
    f.light("risco", at=(0, 4), essential=True, texture=CUT, size=[[0, size * 0.7], [0.25, size], [1, size * 1.15]],
            color=[[0, "#ffffff"], [1, AIR]], alpha=smooth([[0, 1.0], [0.35, 0.8], [1, 0]]))


def pierce():
    """O acerto que atravessa (virado pelo voo): o risco, e o corte continua num arco que abre para a frente."""
    f = Fx("wind_blade_pierce", name="Lâmina de Vento: atravessa", radius=1.0, length=7)
    _cut(f, 1.8)
    f.mesh("arco", at=(0, 5), essential=True, form="ring", segments=48, rings=3, inner=0.72,
           radius=smooth([[0, 0.35], [0.4, 0.95], [1, 1.25]]), texture=ARC, blend="translucent", color=WHITE,
           alpha=smooth([[0, 0.8], [0.4, 0.45], [1, 0]]))
    _fan(f, "leque", 9, arc=80, speed=(0.2, 0.5))
    _curls(f, "voluta", 0, (0.5, 0.0, 0.0), sphere(0.4), burst=1, dir="forward", speed=(0.1, 0.22))
    _sons(f, "pierce")
    return f


def impact():
    """Acerto final (virado pelo ricochete): a lâmina se abre num disco de ar e levanta poeira."""
    f = Fx("wind_blade_impact", name="Lâmina de Vento: acerto", radius=1.0, length=8)
    _cut(f, 2.1)
    f.mesh("disco", at=(0, 6), essential=True, form="ring", segments=48, rings=3, inner=0.7,
           radius=smooth([[0, 0.25], [0.35, 1.0], [1, 1.45]]), texture=GUST, blend="translucent", color=WHITE,
           alpha=smooth([[0, 0.8], [0.35, 0.5], [1, 0]]))
    _fan(f, "leque", 14, arc=360, speed=(0.16, 0.4), life=(6, 11), size=(0.2, 0.6))
    _curls(f, "voluta", 0, (0, 0.1, 0), ring(0.5), burst=2, dir="out", speed=(0.06, 0.16), size=(0.4, 0.8), life=(9, 14))
    f.particle("poeira", at=0, burst=18, sprite=DUST, frames="random", shape=ring(0.15), life=(8, 14), dir="out",
               speed=(0.1, 0.24), drag=0.84, collide=True, size=[[0, 0.12], [1, 0.4]], size_var=0.35,
               color="#ffffff", ground_tint=0.6, alpha=smooth([[0, 0.5], [1, 0]]))
    f.particle("palha", at=0, burst=11, sprite=STRAW, frames="random", shape=sphere(0.2), life=(10, 16), dir="up",
               speed=(0.06, 0.16), spread=0.08, gravity=0.02, drag=0.93, spin=(-0.5, 0.5), collide=True,
               size=[[0, 0.06], [1, 0.05]], size_var=0.3, color="#c4bd86", alpha=[[0, 0.9], [0.7, 0.8], [1, 0]])
    _sons(f, "impact")
    return f


# ================================================================================================== jogo


def skill():
    c = CONST
    return {
        "name": "Lâmina de Vento",
        "description": "Uma meia-lua de ar que corta a fila: o maior alcance do Mago, com dano baixo. Perde um pouco de força a cada alvo.",
        "icon": "oldstories:skill_wind_blade",
        "cast_style": "oldstories:swing",
        "cost": {"mana": c["mana"][0]},
        "cooldown_ticks": c["cooldown"],
        "target": {"type": "self"},
        "phases": {"active": {"ticks": 1}},
        "events": [
            {"phase": "active", "tick": 0, "type": "fx", "fx": "oldstories:wind_blade_cast", "at": "caster"},
            {"id": "blade", "phase": "active", "tick": 0, "type": "projectile", "element": "wind",
             "damage": {"power": c["power"][0]}, "speed": c["speed"], "muzzle": list(c["muzzle"]),
             "range": c["range"][0], "pierce": c["pierce"],
             "pierce_falloff": c["falloff"],
             "fx": "oldstories:wind_blade_flight", "fx_impact": "oldstories:wind_blade_impact",
             "fx_pierce": "oldstories:wind_blade_pierce"},
        ],
        "ranks": {
            "max": 5,
            "values": {
                "events.blade.damage.power": c["power"],
                "cost.mana": c["mana"],
                "events.blade.range": c["range"],
            },
            "milestones": {
                "3": {"events.blade.knockback": c["knockback"]},
                "5": {"events.blade.pierce_falloff": 0.0},
            },
            "notes": {
                "3": "A lâmina empurra quem ela corta.",
                "5": "Não perde força ao atravessar: o último da fila leva o mesmo dano que o primeiro.",
            },
        },
    }


def sounds():
    #  `gain_db` negativo: o ataque não bate no limitador (gravação tem ~20 dB de crista); a camada compensa
    k = {"variants": 5, "gain_db": -8.0}
    return [
        Sound("wind_blade_shot", "airblade", kind="shot",
              subtitle=("Lâmina de vento dispara", "Wind blade fires"), **k),
        Sound("wind_blade_pierce", "airblade", kind="pierce",
              subtitle=("Lâmina de vento corta", "Wind blade cuts"), **k),
        Sound("wind_blade_burst", "airblade", kind="burst",
              subtitle=("Lâmina de vento se desfaz", "Wind blade bursts"), **k),
    ]


_V = CONST["speed"]
PREVIEW = {
    "wind_blade_flight": {"seed": 5, "motion": {"start": (-6.0, 1.3, 0.0), "velocity": (_V, 0.0, 0.0),
                                                "ticks": CONST["preview_ticks"]},
                          "view": {"yaw": 28, "pitch": 24, "ppb": 42, "center": (0.0, 1.0, 0.0)}},
    "wind_blade_cast": {"seed": 5, "view": {"yaw": 30, "pitch": 16, "ppb": 60, "center": (0.6, 1.3, 0.0)}},
    "wind_blade_pierce": {"seed": 5, "view": {"yaw": 30, "pitch": 16, "ppb": 70, "center": (0.0, 0.3, 0.0)}},
    "wind_blade_impact": {"seed": 5, "ground": "#6f8a4a",
                          "view": {"yaw": 32, "pitch": 24, "ppb": 60, "center": (0.0, 0.4, 0.0)}},
}


# ================================================================================================== texturas


def _rgba(light, alpha):
    v = (np.clip(light, 0, 1) * 255).round().astype(np.uint8)
    return Image.fromarray(np.dstack([v, v, v, (np.clip(alpha, 0, 1) * 255).round().astype(np.uint8)]), "RGBA")


def _arc(w, h):
    """Grade da malha: `a` = posição no arco (-1..1 dentro da meia-lua; a frente é u = 0, na emenda), `v` 0..1."""
    u = (np.arange(w) + 0.5) / w
    a = ((u + 0.5) % 1.0 - 0.5) * 360 / CONST["half_arc"]
    v = (np.arange(h) + 0.5) / h
    return np.meshgrid(a, v)


def _strands(a, v, seed, n=9):
    """Fios de ar que correm ao longo do arco, afinando para as pontas."""
    rng = np.random.default_rng(seed)
    out = np.zeros_like(a)
    for _ in range(n):
        c0, w = rng.uniform(0.08, 0.92), rng.uniform(0.025, 0.07)
        x0, x1 = rng.uniform(-0.5, 0.5), rng.uniform(0.35, 0.8)
        bend = rng.uniform(-0.12, 0.12)
        out += rng.uniform(0.4, 1.0) * np.exp(-((v - c0 - bend * a) / w) ** 2) * np.exp(-((a - x0) / x1) ** 2)
    return np.clip(out, 0, 1)


def blade_texture(w=256, h=32):
    """A cunha de pé: cheia perto do fio (meio da altura), afinando muito cedo para as pontas."""
    a, v = _arc(w, h)
    taper = np.clip(1 - np.abs(a) ** 1.5, 0, 1)
    off = np.abs(v - 0.5) * 2
    lens = np.clip((taper - off) / 0.3, 0, 1)
    s = _strands(a, v, 31)
    return _rgba(0.8 + 0.2 * s, lens * (0.22 + 0.45 * s + 0.4 * (1 - off) ** 2) * (np.abs(a) < 1))


def edge_texture(w=256, h=32):
    """O fio: uma linha no meio da altura, grossa na frente e nula nas pontas."""
    a, v = _arc(w, h)
    taper = np.clip(1 - np.abs(a) ** 1.7, 0, 1)
    off = np.abs(v - 0.5) * 2
    core = np.clip(1 - off / (0.12 * taper + 1e-6), 0, 1) ** 0.6
    halo = np.clip(1 - off / (0.4 * taper + 1e-6), 0, 1) ** 2 * 0.3
    return _rgba(np.ones_like(a), np.clip(core + halo, 0, 1) * (np.abs(a) < 1) * np.clip(taper * 2, 0, 1))


def flat_texture(w=256, h=48):
    """A folha deitada (v = 0 no fio): lua crescente com chifres afiados, borda de dentro nítida e fio claro."""
    a, v = _arc(w, h)
    depth = 0.92 * np.clip(1 - np.abs(a) ** 1.9, 0, 1)          # espessura da lua em cada ponto do arco
    inside = np.clip((depth - v) / 0.09, 0, 1) * (np.abs(a) < 1)
    k = np.clip(v / np.maximum(depth, 1e-3), 0, 1)
    s = _strands(a, v, 47, 12)
    rim = np.exp(-(v / 0.07) ** 2) + 0.35 * np.exp(-((k - 0.93) / 0.07) ** 2)
    return _rgba(0.7 + 0.3 * np.clip(s + rim, 0, 1), inside * np.clip(0.55 * (1 - k) + 0.12 + 0.45 * s * (1 - 0.5 * k)
                                                                      + 0.7 * rim, 0, 1))


def flow_texture(w=256, h=64, seed=61):
    """O ar saindo do fio para trás: riscos no sentido do voo, repetindo em v (a textura corre)."""
    rng = np.random.default_rng(seed)
    a, v = _arc(w, h)
    out = np.zeros_like(a)
    for _ in range(26):
        c0, w0 = rng.uniform(-0.85, 0.85), rng.uniform(0.012, 0.035)
        v0, l0 = rng.random(), rng.uniform(0.12, 0.3)
        dv = (v - v0 + 0.5) % 1.0 - 0.5
        out += rng.uniform(0.4, 1.0) * np.exp(-((a - c0) / w0) ** 2) * np.exp(-(dv / l0) ** 2)
    return _rgba(np.ones_like(a), np.clip(out, 0, 1) * np.clip(1 - np.abs(a) ** 2.5, 0, 1) * (np.abs(a) < 1))


def arc_texture(w=256, h=16):
    """Arco fino (esteira e corte que continua): uma linha macia que afina até as pontas."""
    a, v = _arc(w, h)
    taper = np.clip(1 - np.abs(a) ** 2, 0, 1)
    line = np.clip(1 - np.abs(v - 0.35) / (0.33 * taper + 1e-6), 0, 1)
    return _rgba(np.ones_like(a), line * taper ** 0.5 * (np.abs(a) < 1))


def gust_texture(w=256, h=16, seed=67):
    """Disco de ar do acerto: o anel inteiro em arcos desencontrados, com falhas."""
    rng = np.random.default_rng(seed)
    u, v = np.meshgrid((np.arange(w) + 0.5) / w, (np.arange(h) + 0.5) / h)
    out = np.zeros_like(u)
    for _ in range(11):
        c0, l0, v0 = rng.random(), rng.uniform(0.05, 0.13), rng.uniform(0.15, 0.75)
        d = ((u - c0 + 0.5) % 1.0 - 0.5) / l0
        taper = np.clip(1 - d ** 2, 0, 1)
        out = np.maximum(out, np.clip(1 - np.abs(v - v0 - 0.12 * d) / (0.2 * taper + 1e-6), 0, 1) * taper)
    return _rgba(np.ones_like(u), out)


def cut_texture(s=64):
    """O risco (aditivo: preto = nada): fio horizontal levemente curvo, afinando nas duas pontas."""
    y, x = (np.mgrid[0:s, 0:s] + 0.5) / s * 2 - 1
    y = y + 0.09 * (1 - x ** 2) - 0.05
    taper = np.clip(1 - np.abs(x) / 0.95, 0, 1) ** 0.6
    core = np.clip(1 - np.abs(y) / (0.035 * taper + 1e-6), 0, 1)
    halo = np.clip(1 - np.abs(y) / (0.13 * taper + 1e-6), 0, 1) ** 2 * 0.35
    val = np.clip(core + halo, 0, 1) * (taper > 0)
    rgb = np.dstack([val * 244, val * 255, val * 244])
    return Image.fromarray(np.dstack([rgb, np.full((s, s), 255.0)]).round().astype(np.uint8), "RGBA")


def tip_texture(w=16, h=32):
    """O risco das pontas (u atravessa, v corre): fio macio com falhas compridas."""
    u, v = (np.arange(w) + 0.5) / w, (np.arange(h) + 0.5) / h
    U, V = np.meshgrid(u, v)
    body = np.clip(1 - np.abs(U - 0.5) / 0.42, 0, 1) ** 0.8
    return _rgba(np.ones_like(U), body * (0.72 + 0.28 * np.sin(2 * math.pi * V)))


def wisp_frames(n=4, s=16, seed=19):
    """Fiapos de ar: um traço só, macio, quase reto e quase deitado (sem giro, acompanham o plano da lâmina)."""
    rng = np.random.default_rng(seed)
    y, x = (np.mgrid[0:s, 0:s] + 0.5) / s * 2 - 1
    out = []
    for i in range(n):
        tilt, bend = rng.uniform(-0.3, 0.3), rng.uniform(-0.25, 0.25)
        taper = np.clip(1 - np.abs(x) / 0.95, 0, 1) ** 0.7
        d = np.abs(y - tilt * x - bend * (x ** 2 - 0.3))
        out.append(_rgba(np.ones((s, s)), np.clip(1 - d / (0.2 * taper + 1e-6), 0, 1) * taper * 1.1))
    return out


def curl_frames(n=8, s=32, flip=False):
    """Voluta de vento: um traço que entra reto, sobe e se enrola; cada quadro mostra o pedaço que passou agora."""
    y, x = (np.mgrid[0:s, 0:s] + 0.5) / s * 2 - 1
    y = -y if flip else y
    k = np.linspace(0, 1, 60)
    line = np.stack([-0.95 + 1.15 * k, 0.42 + 0.1 * np.sin(k * math.pi * 1.2) - 0.02 * k], 1)
    turn = np.linspace(0, 1, 110)
    ang, rad = math.pi / 2 - turn * math.tau * 1.2, 0.44 * (1 - turn) ** 0.8 + 0.07
    c = line[-1] - np.array([0.0, rad[0]])
    path = np.concatenate([line, np.stack([c[0] + rad * np.cos(ang), c[1] + rad * np.sin(ang)], 1)[1:]])
    pos = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(path, axis=0).T))]); pos /= pos[-1]
    out = []
    for i in range(n):
        head = 0.3 + 0.78 * i / (n - 1)
        tail = head - 0.85
        w = np.clip(pos / 0.25, 0, 1) * np.clip((pos - tail) / 0.35, 0, 1) * np.clip((head - pos) / 0.12, 0, 1)      # afina na cauda, curto na cabeça
        d = np.hypot(x[..., None] - path[:, 0], y[..., None] - path[:, 1])
        val = np.where(w > 0.02, np.clip(1.25 - d / (0.02 + 0.075 * w), 0, 1) * (0.25 + 0.75 * w), 0).max(-1)
        out.append(_rgba(np.ones((s, s)), val))
    return out


def stream_texture(w=16, h=64, seed=73):
    """Corrente de ar (u atravessa, v corre): fios compridos que aparecem e somem, sem contorno."""
    rng = np.random.default_rng(seed)
    U, V = np.meshgrid((np.arange(w) + 0.5) / w, (np.arange(h) + 0.5) / h)
    out = np.zeros_like(U)
    for _ in range(7):
        c0, v0, l0 = rng.uniform(0.2, 0.8), rng.random(), rng.uniform(0.14, 0.34)
        dv = (V - v0 + 0.5) % 1.0 - 0.5
        out += rng.uniform(0.5, 1.0) * np.exp(-((U - c0 - 0.3 * dv) / 0.09) ** 2) * np.exp(-(dv / l0) ** 2)
    return _rgba(np.ones_like(U), np.clip(out, 0, 1) * np.clip(np.minimum(U, 1 - U) / 0.15, 0, 1))


def textures():
    return {"wind_wisp": wisp_frames(), "wind_curl_a": curl_frames(), "wind_curl_b": curl_frames(flip=True)}


def world_textures():
    return {"fx/wind_blade": blade_texture(), "fx/wind_blade_edge": edge_texture(),
            "fx/wind_blade_flow": flow_texture(), "fx/wind_blade_arc": arc_texture(), "fx/wind_blade_gust": gust_texture(),
            "fx/wind_blade_flat": flat_texture(), "fx/wind_blade_cut": cut_texture(), "fx/wind_tip": tip_texture(),
            "fx/wind_stream": stream_texture()}
