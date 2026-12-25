"""Tremor (`tremor`), migração V2 (seção 11 da FORJA_EFEITOS_V2; ficha em `art/forge/fichas/skill_tremor.md`): o
Elementalista bate o pé e uma onda de terra corre à frente dele em linha, erguendo o chão de verdade e jogando para
cima quem estiver no caminho.

Jogo (`skill()`, o mesmo do Tremor antigo): 30 de mana, recarga de 12 s, conjuração de 1 s interrompível. A zona nasce
aos pés do conjurador e anda reto (`speed` blocos/tick por `active` ticks, ~10 blocos) na direção da mira do começo
da conjuração; parede ou buraco fundo: para ali. Dano 10 + 2 por INT uma vez por alvo, elemento terra (alvo Molhado
vira Lamaçal pela reação `mud`); cada alvo é jogado para cima e para a frente uma vez (`push` com `hit_interval` e
`forward`).

Visual (`fx()`), tudo das mesmas constantes:
- `tremor_cast` (no conjurador, durante a conjuração): poeira e pedrinhas tremendo no chão ao longo do caminho que a
  onda vai seguir (a telegrafia em linha, todos veem) e terra subindo pelas pernas; ronco grave crescendo.
- `tremor_wave` (pontual, nos pés, no começo da fase ativa): a batida (poeira em anel, lascas, tremor de câmera curto,
  pancada) e a **onda de chão** (`ground_wave`): os blocos reais do chão sobem numa crista que corre a `speed`
  blocos/tick, 3 de largura, com as laterais um pouco atrasadas (forma de seta), tombam para a frente e assentam,
  deixando uma rachadura que some em 2 s.
- `tremor_zone` (presa à zona que anda): poeira da cor do chão e pedrinhas saltando na crista, tremor leve perto,
  estalos de pedra. Para onde a zona para.
"""
from __future__ import annotations

import math

import numpy as np
from PIL import Image

from forge.fx.v2 import Fx, disc, line, point, ring, smooth
from forge.sound import Sound

CONST = {
    "cast": 20,             # conjuração: 1 s (o mesmo de hoje)
    "active": 10,           # a onda anda por 10 ticks
    "recover": 6,
    "speed": 1.0,           # blocos/tick: zona e crista no mesmo passo
    "radius": 1.5,          # meia largura da faixa (3 blocos) = raio da zona
    "start": 1.0,           # a crista começa 1 bloco à frente dos pés (a zona está nos pés no tick 0)
    "hit_from": 2,          # primeiro tick de dano: a zona já não alcança atrás do conjurador
    "rise_life": 6,         # ticks que cada coluna fica no ar (a 1 bloco/tick: ~6 fileiras erguidas, a crista na frente)
    "crack_life": 40,       # rachadura: 2 s
    "knockup": 0.45,        # para cima (o mesmo de hoje)
    "shove": 0.2,           # para a frente (o mesmo de hoje)
    # --- ranks (`docs`/ficha `mago_lote.md`): o visual não muda, só o tamanho
    "airborne": [30, 30, 30, 30, 40],        # No ar: 1,5 s; 2 s no rank 5
    "power": [170, 190, 210, 216, 230], "mana": [32, 34, 36, 38, 40], "cooldown": [240, 240, 220, 220, 220],
    "distance": [10, 11, 12, 13, 14],        # blocos
    "actives": [10, 11, 12, 13, 14],         # ticks em que a zona anda (1 bloco/tick)
    "radii": [1.5, 1.5, 2.0, 2.0, 2.0],      # meia largura = raio da zona
    "suffix": ["", "_r2", "_r3", "_r4", "_r5"],     # `tremor_cast`, `tremor_wave`: um efeito por rank
}

DUST = "oldstories:dust_puff"
CHIP = "oldstories:stone_chip"
CRACK = "oldstories:tremor_crack"


def _reach(rank=1):
    """Até onde a crista vai: onde a zona está no último tick ativo, mais a meia largura dela, menos um pouco."""
    c = CONST
    return c["speed"] * (c["actives"][rank - 1] - 1) + 1.0


def _nome(base, rank):
    """(id, texto) do efeito daquele rank."""
    return base + CONST["suffix"][rank - 1], "" if rank == 1 else f" (rank {rank})"


# ================================================================================================== efeitos


def fx():
    return [cast(), wave(), zone()] + [f(r) for r in (2, 3, 4, 5) for f in (cast, wave)]


def cast(rank=1):
    """Conjuração (preso ao conjurador): o caminho tremendo no chão e terra subindo pelas pernas."""
    c = CONST
    n = c["cast"]
    k = n + 6
    reach, radius = _reach(rank), c["radii"][rank - 1]
    mid = (c["start"] + reach) / 2
    span = reach - c["start"]
    cheio = round(span / 9, 3)     # a mesma densidade de poeira num caminho maior
    T = lambda tick: round(tick / (k - 1), 4)
    #  segurado até o servidor soltar (fim da conjuração) ou parar (interrompida); "hold" é a reserva se o pacote não
    #  chegar e o que a prévia segura
    ident, extra = _nome("tremor_cast", rank)
    f = Fx(ident, name="Tremor: conjuração" + extra, radius=1.0, length=k, sustain=(10, n), hold=20)
    for side, name in ((0.0, "caminho"), (-radius * 0.7, "caminho_e"), (radius * 0.7, "caminho_d")):
        #  a forma "line" reparte as partículas do tick por igual; taxa fracionária que sobe faz a contagem (e os
        #  pontos) mudarem a cada tick, e a linha se enche
        f.particle(name, at=(0, n - 1), rate=_vezes([[0, 2.5], [1, 9.5]] if side == 0 else [[0, 1.5], [1, 6.5]], cheio),
                   essential=side == 0, sprite=DUST, frames="random", shape=line(span),
                   offset=(mid, 0.08, side), life=(8, 12), dir="up", speed=(0.0, 0.03), drag=0.85,
                   turbulence={"strength": 0.02, "scale": 0.6, "speed": 0.4},
                   size=[[0, 0.2], [1, 0.4]], size_var=0.3, color="#ffffff", ground_tint=0.9,
                   alpha=smooth([[0, 0], [0.3, 0.65], [1, 0]]))
    f.particle("pedrinhas", at=(4, n - 1), rate=_vezes([[0, 1.5], [1, 5.5]], cheio), sprite=CHIP, frames="random",
               shape=line(span), offset=(mid, 0.05, 0), life=(6, 9), dir="up", speed=(0.08, 0.14), spread=0.25,
               gravity=0.04, collide=True, size=[[0, 0.06], [1, 0.05]], size_var=0.3, color="#ffffff",
               ground_tint=1.0, alpha=[[0, 1], [0.8, 1], [1, 0]])
    f.particle("pernas", at=(0, n - 1), rate=[[0, 1], [1, 3]], sprite=DUST, frames="random",
               shape=ring(0.45), offset=(0, 0.05, 0), life=(10, 16), vortex={"spin": 0.12, "pull": 0.01, "lift": 0.05},
               size=[[0, 0.1], [1, 0.2]], color="#ffffff", ground_tint=0.9, alpha=smooth([[0, 0], [0.3, 0.6], [1, 0]]))
    f.camera_shake("ronco", at=(0, k - 1), intensity=smooth([[0, 0], [T(n), 0.12], [1, 0]]), range=(1.5, 6), freq=9,
                   roll=0.1)
    f.sound("som_ronco", at=(0, n - 1), loop=True, sound="oldstories:fx.tremor_rumble", volume=0.9)
    return f


def _vezes(curva, k):
    return [[t, round(v * k, 3)] for t, v in curva]


def wave(rank=1):
    """A batida nos pés e a onda de chão (pontual, no começo da fase ativa)."""
    c = CONST
    tail = 20
    radius = c["radii"][rank - 1]
    ident, extra = _nome("tremor_wave", rank)
    f = Fx(ident, name="Tremor: onda" + extra, radius=radius, length=tail)
    f.ground_wave("onda", at=0, essential=True, speed=c["speed"], start=c["start"], length=_reach(rank),
                  width=1.95 if radius > 1.5 else radius, search=2, lag=0.6, life=c["rise_life"],
                  rise=smooth([[0, 0], [0.28, 1], [1, 0]]), height=0.6, jitter=0.3, tilt=0.16,
                  crack={"texture": CRACK, "life": c["crack_life"], "alpha": smooth([[0, 0.9], [0.6, 0.8], [1, 0]])})
    f.particle("batida", at=0, burst=26, essential=True, sprite=DUST, frames="random", shape=ring(0.6),
               offset=(0, 0.1, 0), life=(14, 22), dir="out", speed=(0.12, 0.2), drag=0.88,
               size=[[0, 0.25], [1, 0.6]], size_var=0.3, color="#ffffff", ground_tint=0.9,
               alpha=smooth([[0, 0.6], [1, 0]]))
    f.particle("lascas", at=0, burst=14, sprite=CHIP, frames="random", shape=disc(0.7), offset=(0, 0.1, 0),
               life=(10, 16), dir="up", speed=(0.18, 0.3), spread=0.6, gravity=0.05, collide=True,
               size=[[0, 0.08], [1, 0.07]], size_var=0.35, color="#ffffff", ground_tint=1.0,
               alpha=[[0, 1], [0.85, 1], [1, 0]])
    f.camera_shake("tremor_batida", at=(0, 12), intensity=smooth([[0, 1.1], [0.35, 0.5], [1, 0]]), range=(3, 12), freq=11,
                   roll=0.3)
    f.sound("som_batida", at=0, sound="oldstories:fx.tremor_slam", volume=1.0, pitch_var=0.05)
    f.sound("som_terra", at=0, sound="minecraft:block.rooted_dirt.break", volume=1.0, pitch=0.6)
    return f


def zone():
    """Presa à zona que anda: o que acontece na crista (poeira, pedrinhas, tremor perto, estalos). O raio da zona do rank
    escala tudo: um efeito só."""
    c = CONST
    a = c["active"]
    r = c["radius"]
    z = Fx("tremor_zone", name="Tremor: crista", radius=r, length=a + 4, sustain=(0, a), hold=0)
    z.particle("poeira", at=(0, a - 1), rate=6, essential=True, sprite=DUST, frames="random",
               shape=disc(r * 0.65), offset=(0.4, 0.15, 0), life=(12, 18), dir="up", speed=(0.03, 0.06), drag=0.88,
               size=[[0, 0.28], [1, 0.6]], size_var=0.3, color="#ffffff", ground_tint=0.9,
               alpha=smooth([[0, 0], [0.2, 0.55], [1, 0]]))
    z.particle("pedrinhas", at=(0, a - 1), rate=5, sprite=CHIP, frames="random", shape=disc(r * 0.8),
               offset=(0.5, 0.1, 0), life=(8, 13), dir="up", speed=(0.16, 0.28), spread=0.3, gravity=0.05,
               collide=True, size=[[0, 0.07], [1, 0.06]], size_var=0.35, color="#ffffff", ground_tint=1.0,
               alpha=[[0, 1], [0.85, 1], [1, 0]])
    z.camera_shake("perto", at=(0, a + 3), intensity=smooth([[0, 0.45], [0.7, 0.45], [1, 0]]), range=(2, 7), freq=13,
                   roll=0.2)
    z.sound("som_pedras", at=(0, a - 1), every=3, sound="oldstories:fx.tremor_clatter", volume=0.8, pitch_var=0.12)
    z.sound("som_terra", at=(1, a - 1), every=2, sound="minecraft:block.rooted_dirt.break", volume=0.7, pitch=0.6,
            pitch_var=0.08)
    return z


def skill():
    from . import _mage_skills
    return _mage_skills.tremor(CONST)


def sounds():
    return [
        Sound("tremor_rumble", "thunder_roll", kind="loop", variants=1, seconds=4.0, distance=0.1,
              subtitle=("Chão ronca", "Ground rumbles")),
        Sound("tremor_slam", "impact_heavy", kind="hit", variants=4, weight=1.3,
              subtitle=("Pé bate no chão", "Ground slam")),
        Sound("tremor_clatter", "debris", kind="clatter", variants=4, rate=14.0,
              subtitle=("Pedras saltam", "Stones clatter")),
    ]


PREVIEW = {
    "tremor_wave": {"seed": 3, "view": {"yaw": 28, "pitch": 26, "ppb": 26, "center": (5.0, 0.4, 0.0)},
                    "ground": "#8a6a4a"},
    "tremor_zone": {"seed": 3, "view": {"height": 0.8, "pitch": 20, "ppb": 40}, "area": CONST["radius"],
                    "ground": "#8a6a4a"},
    "tremor_cast": {"seed": 3, "view": {"yaw": 28, "pitch": 26, "ppb": 26, "center": (4.0, 0.4, 0.0)},
                    "ground": "#8a6a4a"},
}
for _r in ("_r2", "_r3", "_r4", "_r5"):
    PREVIEW["tremor_cast" + _r], PREVIEW["tremor_wave" + _r] = PREVIEW["tremor_cast"], PREVIEW["tremor_wave"]


# ================================================================================================== texturas


def stone_chip_frames(n=4, s=8, seed=31):
    """Lascas de pedra: polígonos irregulares brancos (a cor vem do chão pelo `ground_tint`), com face clara em cima e
    sombra embaixo, em pixel duro."""
    rng = np.random.default_rng(seed)
    out = []
    y, x = np.mgrid[0:s, 0:s] + 0.5
    for _ in range(n):
        k = rng.integers(5, 8)
        ang = np.sort(rng.uniform(0, 2 * math.pi, k))
        rad = rng.uniform(1.8, 3.4, k)
        th = np.arctan2(y - s / 2, x - s / 2)
        d = np.hypot(x - s / 2, y - s / 2)
        edge = np.interp(th, np.concatenate([ang - 2 * math.pi, ang, ang + 2 * math.pi]),
                         np.concatenate([rad, rad, rad]))
        a = (d <= edge).astype(np.float32)
        light = np.where(y < s / 2 - 0.5, 1.0, np.where(y < s / 2 + 1, 0.82, 0.62))
        rgb = np.dstack([light * 255, light * 250, light * 244])
        arr = np.dstack([rgb, a * 255]).round().astype(np.uint8)
        out.append(Image.fromarray(arr, "RGBA"))
    return out


def tremor_crack(s=32, seed=41):
    """Rachadura no topo de um bloco: uma fenda principal de borda a borda (pelo meio de dois lados opostos, para
    emendar com a vizinha) com ramos curtos; escura no fundo, com a borda um pouco mais clara (terra levantada)."""
    rng = np.random.default_rng(seed)
    a = np.zeros((s, s), np.float32)
    rgb = np.zeros((s, s, 3), np.float32)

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
                                a[qy, qx] = 0.45          # borda: terra levantada, mais clara

    main = [(0, s / 2)]
    x = 0.0
    y = s / 2
    while x < s:
        x = min(s, x + rng.uniform(3, 6))
        y = float(np.clip(y + rng.uniform(-3, 3), s * 0.3, s * 0.7))
        main.append((x, y if x < s else s / 2))
    stroke(main, 1.1)
    for _ in range(3):
        i = rng.integers(1, len(main) - 1)
        bx, by = main[i]
        dirn = rng.choice([-1, 1])
        pts = [(bx, by)]
        for _ in range(2):
            bx += rng.uniform(-3, 3)
            by += dirn * rng.uniform(2.5, 4.5)
            pts.append((bx, by))
        stroke(pts, 0.6)
    deep = a >= 0.99
    rgb[deep] = (34, 24, 18)
    rgb[~deep] = (120, 96, 72)
    alpha = np.where(deep, 0.92, a * 0.6)
    arr = np.dstack([rgb, alpha * 255]).round().astype(np.uint8)
    return Image.fromarray(arr, "RGBA")


def textures():
    return {"stone_chip": stone_chip_frames()}


def world_textures():
    return {"fx/tremor_crack": tremor_crack()}
