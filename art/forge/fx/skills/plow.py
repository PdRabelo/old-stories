"""Arrastão (`plow`), ramo do Ímpeto do Guerreiro (ficha em `art/forge/fichas/guerreiro_lote.md`): crava a arma, empurra com o corpo
inteiro rasgando o chão e, no fim, arranca para cima com a terra e o mob junto.

Terra, ferro e faísca. O que fica no chão são **trechos** soltos no mundo, um por bloco andado: nada do rastro anda com o jogador, e o
sulco para onde ele parar. Frente = +X.
- `plow_plant` (na ponta da arma, no chão, tick `plant`): a arma entra.
- `plow_drag` (preso ao jogador, nos pés; laço): os pés empurrando, o ferro raspando, o tremor.
- `plow_tip` (preso à ponta da arma, no chão; laço; uma por mão nas armas em par): faíscas e a terra que ela levanta.
- `plow_furrow_0`, `_1`, `_2` (no chão, na ponta, um a cada bloco andado, em rodízio): o sulco e a terra virada dos dois lados.
- `plow_furrow_deep_0`... (rank 3): o mesmo, que fica 3 segundos.
- `plow_rip` (no chão, na ponta do fim, tick `rip`): o jorro que sobe com o mob. `plow_rip_wide`: o cone do rank 5.
- `plow_land` (onde o mob cai).
Prévia com o jogador: `python -m forge.melee.skills.plow`.
"""
from __future__ import annotations

import numpy as np
from PIL import Image

from forge.fx.v2 import Fx, cone, disc, ring, smooth, sphere
from forge.sound import Sound

CONST = {
    "plant": 2,             # a arma entra no chão
    "drag": 15,             # ticks andando (3 a 17)
    "rip": 19,              # arranca
    "freeze": 3,
    "free": 29,
    "width": 1.5,
    "step": 1.0,            # um trecho de sulco a cada bloco
    "toss": 1.5,            # altura do lançamento
    "stun": 10,
    "cone": (60, 3.5),      # rank 5
    "furrow": 26,           # o sulco comum some nisto
    "furrow_deep": 60,      # rank 3: fica 3 s e deixa lento
    #  por rank
    "distance": [5, 5, 5.5, 5.5, 6], "pass": [60, 70, 80, 90, 100], "heavy": [0.8, 0.9, 1.0, 1.15, 1.3],
    "stamina": [25, 25, 27, 27, 30], "cooldown": [240, 220, 210, 200, 180],
}

DUST, CHIP, SPARK = "oldstories:dust_puff", "oldstories:stone_chip", "oldstories:steel_spark"
HOT, WARM, COOL = "#fff1d6", "#ffb35a", "#b0502a"
DUST_ALPHA = smooth([[0, 0.0], [0.1, 0.9], [0.5, 0.55], [1, 0]])
PUFF = dict(sprite=DUST, frames="random", gravity=-0.002, collide=True, size_var=0.35, color="#ffffff", ground_tint=0.8,
            alpha=DUST_ALPHA)
CLODS = dict(sprite=CHIP, frames="random", gravity=0.045, drag=0.97, collide=True, size_var=0.5, color="#ffffff",
             ground_tint=1.0, alpha=[[0, 1], [0.85, 1], [1, 0]])
SPARKS = dict(sprite=SPARK, frames="random", blend="additive", gravity=0.035, drag=0.9, collide=True, size_var=0.35,
              size=[[0, 0.065], [1, 0.025]], color=[[0, HOT], [0.5, WARM], [1, COOL]], alpha=[[0, 1], [0.7, 0.9], [1, 0]])


def fx():
    return [plant(), drag(), tip(), *(furrow(i) for i in range(3)), *(furrow(i, True) for i in range(3)), rip(), rip(True), land()]


def _game(f, name, at, sound, volume, pitch, **kw):
    f.sound(name, at=at, sound="minecraft:" + sound, volume=volume, pitch=pitch, pitch_var=0.05, source="player", **kw)


def _own(f, name, at, volume=1.0, **kw):
    f.sound("som_" + name, at=at, sound=f"oldstories:fx.plow_{name}", volume=volume, pitch_var=0.05, source="player", **kw)


def plant():
    f = Fx("plow_plant", name="Arrastão: crava", radius=0.75, length=4)
    f.particle("torroes", at=0, burst=16, essential=True, shape=disc(0.25), offset=(0, 0.06, 0), life=(8, 13), dir="up",
               speed=(0.1, 0.22), spread=0.2, size=[[0, 0.1], [1, 0.08]], **CLODS)
    f.particle("poeira", at=0, burst=16, shape=ring(0.2), offset=(0, 0.08, 0), life=(7, 12), dir="out", speed=(0.06, 0.14),
               drag=0.84, size=[[0, 0.12], [1, 0.36]], **PUFF)
    f.particle("faiscas", at=0, burst=8, shape=cone(60, 0.1, yaw=180), offset=(0, 0.08, 0), life=(4, 8), dir="away",
               speed=(0.1, 0.24), spread=0.05, **SPARKS)
    f.camera_shake("tranco", at=(0, 3), intensity=[[0, 0.8], [1, 0]], range=(2, 6), freq=9, roll=0.3)
    _own(f, "plant", 0)
    _game(f, "som_chao", 0, "block.rooted_dirt.break", 0.9, 0.75, surface="break")
    return f


def drag():
    f = Fx("plow_drag", name="Arrastão: empurra", radius=0.75, length=9, sustain=(0, 6), hold=15)
    for lado, z, at in (("d", 0.16, 0), ("e", -0.16, 3)):                # um pé a cada 3 ticks, como na animação
        f.particle(f"pe_{lado}", at=at, burst=9, shape=cone(34, 0.25, yaw=180), offset=(-0.35, 0.1, z), life=(9, 14), dir="away",
                   speed=(0.05, 0.16), drag=0.84, size=[[0, 0.13], [1, 0.4]], essential=True, **PUFF)
        _game(f, f"som_pe_{lado}", at, "block.grass.step", 0.8, 0.68, surface="step")
        _game(f, f"som_terra_{lado}", at + 1, "block.rooted_dirt.break", 0.4, 0.8, surface="break")
    _own(f, "scrape", (0, 5), 0.7, loop=True)
    f.camera_shake("tremor", at=(0, 5), intensity=0.35, range=(2, 6), freq=7, roll=0.3)
    return f


def tip():
    """O que nasce onde o ferro abre a terra. A onda de poeira vai na frente dele; as faíscas saem para trás, rentes."""
    f = Fx("plow_tip", name="Arrastão: ponta da arma", radius=0.75, length=9, sustain=(0, 3), hold=15)
    f.particle("faiscas", at=(0, 2), rate=4, essential=True, along_path=True, shape=cone(40, 0.08, yaw=180), offset=(0, 0.07, 0),
               life=(4, 8), dir="away", speed=(0.06, 0.2), spread=0.06, **SPARKS)
    f.particle("proa", at=(0, 2), rate=2.5, essential=True, along_path=True, shape=cone(75, 0.3), offset=(0.08, 0.1, 0), life=(7, 12),
               dir="away", speed=(0.05, 0.12), inherit=0.5, size=[[0, 0.1], [1, 0.28]], drag=0.88, **PUFF)
    f.particle("torroes", at=(0, 2), rate=2.5, essential=True, along_path=True, shape=sphere(0.12), offset=(0.05, 0.12, 0), life=(7, 12),
               dir="up", speed=(0.09, 0.2), spread=0.09, inherit=0.5, size=[[0, 0.1], [1, 0.08]], **CLODS)
    return f


def furrow(i, deep=False):
    fim = CONST["furrow_deep" if deep else "furrow"]
    f = Fx(f"plow_furrow_{'deep_' if deep else ''}{i}", radius=1.0, length=fim,
           name=f"Arrastão: sulco {i + 1}" + (" (rank 3)" if deep else ""))
    f.decal("sulco", at=(0, fim - 1), essential=True, search=2, lift=round(0.013 + 0.001 * i, 3), subdiv=4, radius=1.0,
            edge={"noise": 0.0, "soft": 0.06},
            passes=[{"texture": f"oldstories:plow_furrow_{i}", "map": "forward", "tile": 1.0, "color": "#ffffff",
                     "alpha": smooth([[0, 1.0], [0.75 if deep else 0.5, 0.9], [1, 0]])}])
    f.ground_wave("leiva", at=0, speed=0.5, start=0.0, length=0.5, width=0.6, search=1, life=8, jitter=0.8, tilt=0.2,
                  rise=smooth([[0, 0], [0.25, 1], [0.6, 0.7], [1, 0]]), height=0.1)
    for lado, yaw in (("e", -90), ("d", 90)):
        f.particle(f"vira_{lado}", at=(0, 1), rate=4, essential=True, shape=cone(26, 0.6, yaw=yaw), offset=(0, 0.1, 0), life=(8, 13),
                   dir="away", speed=(0.05, 0.11), spread=0.035, size=[[0, 0.12], [1, 0.1]], **{**CLODS, "gravity": 0.035})
        f.particle(f"po_{lado}", at=0, burst=3, shape=cone(34, 0.7, yaw=yaw), offset=(0, 0.1, 0), life=(9, 14), dir="away",
                   speed=(0.03, 0.08), drag=0.86, size=[[0, 0.14], [1, 0.36]], **PUFF)
    return f


def rip(wide=False):
    """A terra sobe em jorro, do tamanho do mob e no mesmo tick; no rank 5, uma fileira de jorros abre em leque."""
    ang, alc = CONST["cone"]
    r = alc if wide else 1.4
    f = Fx("plow_rip" + ("_wide" if wide else ""), name="Arrastão: arranca" + (" (rank 5)" if wide else ""), radius=r, length=40)
    f.decal("cova", at=(0, 39), search=2, lift=0.016, subdiv=4,
            radius=[[0, round(0.3 / r, 4)], [0.05, round(1.1 / r, 4)], [1, round(1.1 / r, 4)]], edge={"noise": 0.0, "soft": 0.1},
            passes=[{"texture": "oldstories:plow_pit", "map": "forward", "tile": round(1.1 / r, 4), "color": "#ffffff",
                     "alpha": smooth([[0, 1], [0.6, 0.85], [1, 0]])}])
    rise = smooth([[0, 0], [0.2, 1], [0.5, 0.8], [1, 0]])
    if wide:
        f.ground_wave("chao", at=0, speed=1.4, start=0.0, length=alc - 0.4, width=1.2, search=1, lag=0.5, life=10, jitter=0.5, tilt=0.2,
                      rise=rise, height=0.45)
    else:
        f.ground_wave("chao", at=0, mode="ring", speed=1.2, start=0.0, length=1.5, search=1, life=10, edge=0.4, jitter=0.5, tilt=0.22,
                      rise=rise, height=0.5)
    pontos = [(0.1, 0.0, 0, 1.0)]
    if wide:                                            # (x, z, tick, força): dentro do cone de 60°
        pontos += [(1.3, -0.35, 1, 0.8), (1.5, 0.5, 1, 0.75), (2.5, 0.0, 2, 0.65), (2.7, -1.1, 2, 0.55), (2.8, 1.15, 2, 0.5)]
    n = 0.55 if wide else 1.0
    for i, (x, z, t, k) in enumerate(pontos):
        f.particle(f"jorro_{i}", at=t, burst=int(30 * n), essential=True, shape=disc(0.4), offset=(x, 0.1, z), life=(12, 20), dir="up",
                   speed=(0.16 * k, 0.44 * k), spread=0.1, size=[[0, 0.17], [1, 0.13]], **CLODS)
        f.particle(f"cortina_{i}", at=(t, t + 1), rate=int(13 * n), essential=True, shape=disc(0.38), offset=(x, 0.15, z), life=(11, 18),
                   dir="up", speed=(0.06 * k, 0.3 * k), spread=0.04, drag=0.88, size=[[0, 0.2], [1, 0.6]], **PUFF)
    f.particle("faiscas", at=0, burst=14, shape=cone(45, 0.15), offset=(0, 0.15, 0), life=(5, 9), dir="up", speed=(0.14, 0.34),
               spread=0.12, **SPARKS)
    f.particle("rente", at=0, burst=22, shape=ring(0.4), offset=(0.1, 0.1, 0), life=(10, 16), dir="out", speed=(0.08, 0.18),
               drag=0.83, size=[[0, 0.16], [1, 0.5]], **PUFF)
    f.camera_shake("tremor", at=(0, 7), intensity=smooth([[0, 2.0], [0.4, 0.9], [1, 0]]), range=(4, 11), freq=9, roll=0.4)
    _own(f, "rip", 0)
    _game(f, "som_peso", 0, "item.mace.smash_ground", 0.6, 0.8)
    _game(f, "som_chao", 0, "block.rooted_dirt.break", 1.0, 0.6, surface="break")
    _game(f, "som_torroes", 6, "block.rooted_dirt.break", 0.45, 0.9, surface="break")
    return f


def land():
    f = Fx("plow_land", name="Arrastão: queda", radius=1.0, length=6)
    f.particle("anel", at=0, burst=30, essential=True, shape=ring(0.45), offset=(0, 0.1, 0), life=(9, 15), dir="out", speed=(0.07, 0.17),
               drag=0.83, size=[[0, 0.16], [1, 0.5]], **PUFF)
    f.particle("torroes", at=0, burst=12, shape=disc(0.6), offset=(0, 0.08, 0), life=(8, 13), dir="up", speed=(0.09, 0.2),
               spread=0.2, size=[[0, 0.1], [1, 0.08]], **CLODS)
    f.camera_shake("tremor", at=(0, 4), intensity=[[0, 0.9], [1, 0]], range=(3, 8), freq=8, roll=0.3)
    _own(f, "body", 0, 0.9)
    _game(f, "som_chao", 0, "block.rooted_dirt.break", 0.9, 0.65, surface="break")
    return f


def skill():
    from . import _warrior_skills as w
    return w.plow(CONST)


def sounds():
    k = {"variants": 4, "gain_db": -6.0}
    return [
        Sound("plow_plant", "furrow", kind="plant", subtitle=("Arma crava no chão", "Weapon bites the ground"), **k),
        Sound("plow_scrape", "furrow", kind="scrape", variants=2, subtitle=("Arma rasga o chão", "Weapon tears the ground")),
        Sound("plow_rip", "furrow", kind="rip", subtitle=("Terra é arrancada", "Earth is ripped up"), **k),
        Sound("plow_body", "impetus", kind="body", subtitle=("Corpo cai", "Body lands"), **k),
    ]


# ================================================================================================== texturas
# 16 pixels por bloco, a origem no centro, a frente em `u`.

DEEP, WALL, SOIL, LIT = (34, 25, 18), (62, 45, 32), (104, 78, 54), (146, 117, 84)


def furrow_texture(i, blocks=2.0):
    """Um trecho: a vala no meio (0,5 de largura), e a terra virada em torrões até a borda de 0,75, mais alta de um lado. As pontas
    acabam rasgadas e passam 0,2 do bloco, para emendar com os vizinhos."""
    rng = np.random.default_rng(31 + i)
    s = int(blocks * 16)
    z, x = (np.mgrid[0:s, 0:s] + 0.5) / 16 - blocks / 2
    rgb, a = np.zeros((s, s, 3)), np.zeros((s, s))
    col = np.interp(np.arange(s), np.linspace(0, s, 9), rng.uniform(-0.05, 0.05, 9))        # o eixo treme um pouco
    d = z - col
    dentro = 0.72 - np.abs(x) + rng.uniform(-0.1, 0.1, s)[:, None] > 0
    for lado in (-1, 1):                                # torrões soltos: discos de tamanhos diferentes, claros em cima
        for _ in range(26):
            cx, cz = rng.uniform(-0.7, 0.7), lado * rng.uniform(0.3, 0.7)
            r = rng.uniform(0.06, 0.15) * (1.15 if (lado > 0) == (i % 2 == 0) else 0.9)
            m = (np.hypot(x - cx, z - cz) < r) & (np.abs(z) < 0.78)
            rgb[m], a[m] = np.array(SOIL) * rng.uniform(0.8, 1.15), 0.95
            topo = m & (np.hypot(x - cx + 0.03, z - cz + 0.04) < r * 0.6)
            rgb[topo] = np.array(LIT) * rng.uniform(0.85, 1.1)
    for larg, cor, alfa in ((0.3, WALL, 0.95), (0.2, DEEP, 1.0)):
        m = (np.abs(d) < larg + rng.uniform(-0.03, 0.03, (s, s))) & dentro
        rgb[m], a[m] = cor, alfa
    for _ in range(3):                                  # riscos do ferro no fundo
        zz = rng.uniform(-0.14, 0.14)
        m = (np.abs(d - zz) < 0.03) & dentro & (rng.random((s, s)) < 0.7)
        rgb[m] = np.array(WALL) * 1.1
    rgb *= rng.uniform(0.88, 1.1, (s, s))[..., None]
    return Image.fromarray(np.dstack([np.clip(rgb, 0, 255), a * 255]).round().astype(np.uint8), "RGBA")


def pit_texture(s=36, seed=6):
    """A cova onde a arma saiu: funda no meio, a terra jogada para a frente."""
    rng = np.random.default_rng(seed)
    z, x = (np.mgrid[0:s, 0:s] + 0.5) / 16 - s / 32
    rgb, a = np.zeros((s, s, 3)), np.zeros((s, s))
    for _ in range(60):
        ang, d = rng.normal(0, 1.1), rng.uniform(0.45, 0.98)
        m = np.hypot(x - d * np.cos(ang), z - d * np.sin(ang)) < rng.uniform(0.05, 0.13)
        rgb[m], a[m] = np.array(LIT if rng.random() < 0.4 else SOIL) * rng.uniform(0.8, 1.1), 0.95
    borda = np.hypot((x + 0.05) / 0.62, z / 0.48) + rng.uniform(-0.12, 0.12, (s, s))
    for lim, cor in ((1.0, WALL), (0.7, DEEP)):
        m = borda < lim
        rgb[m], a[m] = cor, 1.0
    rgb *= rng.uniform(0.88, 1.1, (s, s))[..., None]
    return Image.fromarray(np.dstack([np.clip(rgb, 0, 255), a * 255]).round().astype(np.uint8), "RGBA")


def world_textures():
    return {**{f"fx/plow_furrow_{i}": furrow_texture(i) for i in range(3)}, "fx/plow_pit": pit_texture()}


_G = "#7d6a48"
_V = {"yaw": 24, "pitch": 28, "ppb": 60, "center": (0.0, 0.3, 0.0)}
_ANDA = {"seed": 5, "ground": _G, "view": {**_V, "ppb": 48}, "motion": {"start": (-2.5, 0, 0), "velocity": (1 / 3, 0, 0), "ticks": 15}}
PREVIEW = {n: {"seed": 5, "ground": _G, "view": _V} for n in
           ("plow_plant", "plow_rip", "plow_land", *(f"plow_furrow_{d}{i}" for d in ("", "deep_") for i in range(3)))}
PREVIEW.update({"plow_drag": _ANDA, "plow_tip": _ANDA,
                "plow_rip_wide": {"seed": 5, "ground": _G, "view": {**_V, "ppb": 44, "center": (1.5, 0.3, 0)}}})
