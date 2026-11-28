"""Lança de Pedra (`stone_lance`), migração V2 (seção 11 da FORJA_EFEITOS_V2; ficha em
`art/forge/fichas/skill_stone_lance.md`): o Elementalista arranca uma estaca de pedra do ar e a arremessa; ela voa
reta largando poeira e lascas e crava no que encontrar, rachando o chão em volta.

Jogo (`skill()`, os números de hoje, menos a velocidade e o alcance): 14 de mana, recarga de 4 s, instantâneo.
Projétil sem gravidade a `speed` blocos/tick (1,3; era 1,6), alcance `range` (8 blocos no nível 1), sai da mão
(`muzzle`). Acerta um alvo: dano 12 + 2 por INT, elemento terra. Sem status.

Visual (`fx()`), tudo das mesmas constantes:
- `stone_lance_cast` (pontual, na mão, no disparo): pedrinhas e poeira se juntando e saindo para a frente.
- `stone_lance_flight` (preso ao projétil, segurado enquanto ele existe): a **lança** (uma `ribbon` curta e grossa de
  pedra, ponta na frente, que acompanha a direção real do voo, inclusive para cima e para baixo), poeira ao longo do
  caminho (`along_path`) e lascas soltas que caem e quicam.
- `stone_lance_impact` (pontual, no acerto, virado pela face atingida): lança cravada (cone de pedra que sobe e depois
  desmancha em pó), leque de lascas, anel de poeira, rachadura radial no chão que some em 2 s, tremor curto.

Desvios da ficha (o motor não tem malha inclinada nem ribbon que gira): a lança em voo é uma tira virada para a
câmera (não gira no eixo), e a cravada é um espeto na vertical (só lê bem no chão). Ver a ficha.
"""
from __future__ import annotations

import math

import numpy as np
from PIL import Image

from forge.fx.v2 import Fx, cone, disc, ring, smooth, sphere
from forge.sound import Sound

CONST = {
    "speed": 1.3,           # blocos/tick (era 1,6): mais pesada e legível
    "range": 8.0,           # alcance em blocos no nível 1
    "life": 40,             # voo no máximo (SpellProjectile.MAX_LIFETIME_TICKS)
    "muzzle": (0.5, 0.32, 0.32),   # de onde sai, a partir do olho: (frente, baixo, direita)
    "eye": 1.62,
    "shaft_len": 2.0,       # comprimento da lança em voo (blocos)
    "shaft_width": 0.3,     # largura máxima da haste
    "stuck": 30,            # lança cravada: 1,5 s
    "crack_life": 40,       # rachadura: 2 s
    "stuck_height": 1.15,    # altura do espeto cravado
    "preview_ticks": 6,     # 8 blocos a 1,3/tick
}

DUST = "oldstories:dust_puff"
CHIP = "oldstories:stone_chip"
SHAFT = "oldstories:stone_lance_shaft"
CRACKS = "oldstories:stone_lance_cracks"

STONE = "#9a968e"


# ================================================================================================== efeitos


def fx():
    return [cast(), flight(), impact()]


def cast():
    """Disparo (pontual, aos pés do conjurador, desenhado na mão): pedras se juntando e poeira para a frente."""
    m = CONST["muzzle"]
    h = (m[0], CONST["eye"] - m[1], m[2])
    f = Fx("stone_lance_cast", name="Lança de Pedra: disparo", radius=0.5, length=14)
    f.particle("pedrinhas", at=0, burst=9, essential=True, sprite=CHIP, frames="random", shape=sphere(0.28),
               offset=h, life=(8, 12), dir="forward", speed=(0.02, 0.1), drag=0.88, gravity=0.02,
               size=[[0, 0.07], [1, 0.05]], size_var=0.3, color="#ffffff", ground_tint=1.0,
               alpha=[[0, 1], [0.8, 1], [1, 0]])
    f.particle("poeira", at=0, burst=8, sprite=DUST, frames="random", shape=cone(30, 0.25), offset=h,
               life=(10, 16), dir="away", speed=(0.03, 0.09), drag=0.85, size=[[0, 0.1], [1, 0.3]], size_var=0.3,
               color="#ffffff", ground_tint=0.9, alpha=smooth([[0, 0.55], [1, 0]]))
    f.sound("som_arremesso", at=0, sound="oldstories:fx.stone_lance_throw", volume=0.8, pitch_var=0.05)
    f.sound("som_pedra", at=0, sound="minecraft:block.stone.break", volume=0.45, pitch=0.8, pitch_var=0.06)
    return f


def flight():
    """Voo (preso ao projétil): a lança, poeira no caminho, lascas, laço grave de pedra."""
    c = CONST
    spd = c["speed"]
    #  segurado enquanto o projétil existe (trecho 0..2 em laço); depois a tira encolhe para o ponto final
    f = Fx("stone_lance_flight", name="Lança de Pedra: voo", radius=0.3, length=4, sustain=(0, 2),
           hold=c["preview_ticks"])
    #  a haste: ponta aguda na frente (início da tira), larga e cega atrás
    f.ribbon("lanca", at=(0, 1), essential=True, age=c["shaft_len"] / spd, max_length=c["shaft_len"], min_step=0.08,
             width=[[0, 0.0], [0.04, 0.08], [0.2, c["shaft_width"]], [0.7, c["shaft_width"] * 0.9],
                    [1, c["shaft_width"] * 0.75]],
             color=STONE, alpha=1.0, texture=SHAFT, uv_length=c["shaft_len"], scroll=0.0)
    f.particle("poeira", at=(0, 1), rate=5, along_path=True, inherit=0.1, sprite=DUST, frames="random",
               shape=sphere(0.1), life=(10, 16), dir="away", speed=(0.01, 0.04), drag=0.88,
               size=[[0, 0.14], [1, 0.34]], size_var=0.3, color="#ffffff", ground_tint=0.9,
               alpha=smooth([[0, 0.5], [1, 0]]))
    f.particle("lascas", at=(0, 1), rate=5, along_path=True, inherit=0.12, sprite=CHIP, frames="random",
               shape=sphere(0.14), life=(10, 16), dir="away", speed=(0.01, 0.05), gravity=0.05, collide=True,
               size=[[0, 0.055], [1, 0.045]], size_var=0.3, color="#ffffff", ground_tint=1.0,
               alpha=[[0, 1], [0.8, 1], [1, 0]])
    f.sound("som_rolar", at=(0, 1), loop=True, sound="oldstories:fx.stone_lance_roll", volume=0.45)
    return f


def impact():
    """Acerto (pontual, virado pela face): lança cravada, lascas, anel de poeira, rachadura, tremor, batida."""
    c = CONST
    k = c["crack_life"]
    T = lambda tick: round(tick / (k - 1), 4)
    st = c["stuck"]
    f = Fx("stone_lance_impact", name="Lança de Pedra: acerto", radius=0.9, length=k)
    #  a lança cravada: espeto de pedra que sobe de um golpe, fica, e afunda desmanchando
    f.mesh("cravada", at=(0, st), essential=True, form="cone", segments=7, rings=5,
           radius=0.26, height=[[0, 0.0], [0.04, c["stuck_height"]], [0.8, c["stuck_height"]], [1, 0.0]],
           profile=[[0, 1.0], [0.35, 0.7], [1, 0.0]],
           ripple={"amp": 0.05, "lobes": 5, "speed": 0.0}, texture=SHAFT, repeat=[2, 2],
           color="#ffffff", alpha=1.0, ground_tint=0.35, offset=(0, 0.0, 0))
    f.particle("lascas", at=0, burst=20, essential=True, sprite=CHIP, frames="random", shape=cone(70, 0.15),
               offset=(0, 0.05, 0), life=(10, 18), dir="away", speed=(0.14, 0.3), spread=0.05, drag=0.93,
               gravity=0.05, collide=True, size=[[0, 0.075], [1, 0.06]], size_var=0.35, color="#ffffff",
               ground_tint=1.0, alpha=[[0, 1], [0.85, 1], [1, 0]])
    f.particle("estilhacos", at=0, burst=10, sprite=CHIP, frames="random", shape=sphere(0.2), offset=(0, 0.1, 0),
               life=(10, 16), dir="up", speed=(0.16, 0.3), spread=0.15, gravity=0.05, collide=True,
               size=[[0, 0.065], [1, 0.05]], size_var=0.3, color="#ffffff", ground_tint=1.0,
               alpha=[[0, 1], [0.85, 1], [1, 0]])
    f.particle("anel", at=0, burst=18, sprite=DUST, frames="random", shape=ring(0.3), offset=(0, 0.08, 0),
               life=(12, 20), dir="out", speed=(0.1, 0.18), drag=0.88, size=[[0, 0.2], [1, 0.5]], size_var=0.3,
               color="#ffffff", ground_tint=0.9, alpha=smooth([[0, 0.55], [1, 0]]))
    f.particle("po", at=(st - 4, st - 1), rate=3, sprite=DUST, frames="random", shape=disc(0.2),
               offset=(0, 0.1, 0), life=(10, 16), dir="up", speed=(0.02, 0.05), drag=0.9,
               size=[[0, 0.15], [1, 0.4]], size_var=0.3, color="#ffffff", ground_tint=0.9,
               alpha=smooth([[0, 0.45], [1, 0]]))
    f.decal("rachadura", at=(0, k - 1), search=3, lift=0.015, subdiv=4,
            radius=smooth([[0, 0.5], [T(3), 1.4], [1, 1.4]]),
            edge={"noise": 0.25, "scale": 1.2, "soft": 0.3},
            passes=[{"texture": CRACKS, "map": "local", "rim": "fade", "color": "#ffffff",
                     "alpha": smooth([[0, 0.95], [0.55, 0.85], [1, 0]])}])
    f.camera_shake("tremor", at=(0, 6), intensity=smooth([[0, 0.55], [0.4, 0.25], [1, 0]]), range=(2, 8), freq=12,
                   roll=0.15)
    f.sound("som_batida", at=0, sound="oldstories:fx.stone_lance_hit", volume=1.0, pitch_var=0.05)
    f.sound("som_pedras", at=1, sound="oldstories:fx.tremor_clatter", volume=0.6, pitch_var=0.1)
    f.sound("som_estilhaco", at=0, sound="minecraft:block.stone.break", volume=0.8, pitch=0.6, pitch_var=0.06)
    return f


def skill():
    c = CONST
    return {
        "name": "Lança de Pedra",
        "icon": "oldstories:skill_stone_lance",
        "cost": {"mana": 14},
        "cooldown_ticks": 80,
        "target": {"type": "self"},
        "phases": {"active": {"ticks": 1}},
        "events": [
            {"phase": "active", "tick": 0, "type": "fx", "fx": "oldstories:stone_lance_cast", "at": "caster"},
            {"phase": "active", "tick": 0, "type": "projectile", "element": "earth",
             "damage": {"base": 12, "per_int": 2.0}, "speed": c["speed"],
             "muzzle": list(c["muzzle"]), "range": c["range"],
             "fx": "oldstories:stone_lance_flight", "fx_impact": "oldstories:stone_lance_impact"},
        ],
    }


def sounds():
    return [
        Sound("stone_lance_throw", "whoosh", kind="pass", variants=4, speed=0.6, pitch=0.7,
              subtitle=("Pedra arremessada", "Stone thrown")),
        Sound("stone_lance_roll", "debris", kind="loop", variants=1, seconds=2.0, rate=6.0,
              subtitle=("Pedra rola", "Stone rumbles")),
        Sound("stone_lance_hit", "impact_heavy", kind="hit", variants=4, weight=1.2,
              subtitle=("Lança de pedra crava", "Stone lance strikes")),
    ]


_V = CONST["speed"]
PREVIEW = {
    "stone_lance_flight": {"seed": 5, "motion": {"start": (-5.5, 1.4, 0.0), "velocity": (_V, 0.0, 0.0),
                                                 "ticks": CONST["preview_ticks"]},
                           "view": {"yaw": 24, "pitch": 18, "ppb": 34, "center": (0.0, 1.0, 0.0)}},
    "stone_lance_impact": {"seed": 5, "view": {"yaw": 32, "pitch": 24, "ppb": 60, "center": (0.0, 0.5, 0.0)},
                           "ground": "#8a6a4a"},
    "stone_lance_cast": {"seed": 5, "view": {"yaw": 30, "pitch": 16, "ppb": 60, "center": (0.6, 1.3, 0.0)},
                         "ground": "#8a6a4a"},
}


# ================================================================================================== texturas


def shaft_texture(w=16, h=32, seed=51):
    """Pedra bruta: manchas cinza em pixel duro com a face da esquerda clara e a da direita na sombra (lê como
    volume na tira e no cone), lascas escuras e veios; sem transparência (a forma vem da largura da camada)."""
    rng = np.random.default_rng(seed)
    base = rng.uniform(0.62, 0.9, (h, w))
    for _ in range(20):                                         # manchas
        cx, cy = rng.integers(0, w), rng.integers(0, h)
        r = rng.integers(1, 3)
        base[max(0, cy - r):cy + r + 1, max(0, cx - r):cx + r + 1] *= rng.uniform(0.82, 1.1)
    for _ in range(5):                                          # veios escuros longitudinais
        cx = rng.integers(2, w - 2)
        y0 = rng.integers(0, h - 6)
        for y in range(y0, y0 + rng.integers(4, 10)):
            if y < h:
                base[y, cx] *= 0.62
                cx = int(np.clip(cx + rng.integers(-1, 2), 1, w - 2))
    u = (np.arange(w) + 0.5) / w
    shade = np.where(u < 0.4, 1.12, np.where(u < 0.7, 0.96, 0.7))[None, :]
    light = np.clip(base * shade, 0, 1)
    light = np.round(light * 5) / 5                               # poucos tons: pixel duro
    rgb = np.dstack([light * 255, light * 250, light * 242])
    arr = np.dstack([rgb, np.full((h, w), 255.0)]).round().astype(np.uint8)
    return Image.fromarray(arr, "RGBA")


def cracks_texture(s=32, seed=61):
    """Rachadura radial (mapa `local`: a textura inteira cobre o disco do decalque): fendas que saem do centro, com
    ramos, escuras no fundo e a borda um pouco mais clara; a máscara do decalque apaga as pontas."""
    rng = np.random.default_rng(seed)
    a = np.zeros((s, s), np.float32)
    c = s / 2

    def stroke(points, w):
        for (x0, y0), (x1, y1) in zip(points, points[1:]):
            steps = int(max(abs(x1 - x0), abs(y1 - y0)) * 3) + 1
            for t in np.linspace(0, 1, steps):
                px, py = x0 + (x1 - x0) * t, y0 + (y1 - y0) * t
                for oy in range(-2, 3):
                    for ox in range(-2, 3):
                        qx, qy = int(px + ox), int(py + oy)
                        if 0 <= qx < s and 0 <= qy < s:
                            dd = math.hypot(qx + 0.5 - px, qy + 0.5 - py)
                            if dd <= w:
                                a[qy, qx] = max(a[qy, qx], 1.0)
                            elif dd <= w + 1.0 and a[qy, qx] < 0.5:
                                a[qy, qx] = 0.45

    n = 7
    for i in range(n):
        ang = 2 * math.pi * i / n + rng.uniform(-0.25, 0.25)
        length = rng.uniform(0.62, 0.95) * c
        pts = [(c, c)]
        r = 0.0
        while r < length:
            r += rng.uniform(2.5, 4.5)
            ang += rng.uniform(-0.25, 0.25)
            pts.append((c + math.cos(ang) * r, c + math.sin(ang) * r))
        stroke(pts, 1.1 if i % 2 == 0 else 0.8)
        if len(pts) > 3 and rng.random() < 0.8:                     # um ramo
            bx, by = pts[len(pts) // 2]
            ba = ang + rng.choice([-1, 1]) * rng.uniform(0.6, 1.0)
            stroke([(bx, by), (bx + math.cos(ba) * 5, by + math.sin(ba) * 5),
                    (bx + math.cos(ba + 0.2) * 9, by + math.sin(ba + 0.2) * 9)], 0.6)
    deep = a >= 0.99
    rgb = np.zeros((s, s, 3), np.float32)
    rgb[deep] = (30, 22, 17)
    rgb[~deep] = (118, 94, 70)
    alpha = np.where(deep, 0.95, a * 0.6)
    arr = np.dstack([rgb, alpha * 255]).round().astype(np.uint8)
    return Image.fromarray(arr, "RGBA")


def textures():
    return {}


def world_textures():
    return {"fx/stone_lance_shaft": shaft_texture(), "fx/stone_lance_cracks": cracks_texture()}
