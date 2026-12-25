"""Golpe de Escudo (`shield_bash`), Guerreiro (ficha em `art/forge/fichas/guerreiro_lote.md`): um passo curto e o escudo na
cara do mob; corta o golpe que ele estiver armando.

Madeira, ferro, poeira e faísca; nenhuma cor de magia. Frente = +X. Tudo toca no tick `hit`.
- `shield_bash_fan` (nos pés, já depois do passo): o ar empurrado e as faíscas em leque, no arco exato (90° × 3,5).
  `shield_bash_fan_wide`: o do rank 5 (180°).
- `shield_bash_hit` (no peito de cada atingido): o acerto comum.
- `shield_bash_cut` (na cabeça de quem armava um golpe, **junto** com o `_hit`): o segundo estalo, branco e maior, 1 tick depois.
O Revide (`riposte.py`) usa estas animações e soma o clarão dele. Prévia: `python -m forge.melee.skills.shield_bash`.
"""
from __future__ import annotations

import math

import numpy as np
from PIL import Image

from forge.fx.v2 import Fx, cone, ring, smooth, sphere
from forge.sound import Sound

from .crushing_blow import CHIPS, PUFF, SPARKS

CONST = {
    "windup": 3, "hit": 4, "freeze": 3, "free": 12, "step": 1.0,
    "range": 3.5, "arc": 90, "arc_wide": 180, "push": 1.5,              # rank 5: `arc_wide`
    "power": [80, 100, 120, 140, 160], "stun": [6, 8, 10, 12, 15], "cooldown": [120, 110, 100, 90, 80],
    "stamina": 10, "no_attack": 40,                                      # rank 3: quem foi cortado não ataca por 2 s
}
WHITE = [[0, "#fffaf4"], [0.5, "#ece6e2"], [1, "#8c8683"]]
#: faísca com a cor de verdade: somada, ela pega o verde da grama e vira amarelo. `bright` = acesa no escuro.
FAISCA = {**SPARKS, "sprite": "oldstories:hot_chip", "blend": "translucent", "bright": True, "color": [[0, "#fff4ea"], [0.3, "#ffa468"], [1, "#8c3a22"]]}
AR = {**{k: v for k, v in PUFF.items() if k != "alpha"}, "ground_tint": 0.0, "color": "#efe9de"}


def _vanilla(f, name, at, sound, volume, pitch, **kw):
    f.sound(name, at=at, sound="minecraft:" + sound, volume=volume, pitch=pitch, pitch_var=0.05, source="player", **kw)


def _reach(dist, drag):
    """Velocidade para parar a `dist` blocos (o arrasto vem antes do passo)."""
    return dist * (1 - drag) / drag


def fx():
    return [fan(False), fan(True), hit(), cut()]


def fan(wide):
    r, arc = CONST["range"], CONST["arc_wide"] if wide else CONST["arc"]
    k = arc / 90
    f = Fx("shield_bash_fan" + ("_wide" if wide else ""), radius=r, length=8,
           name="Golpe de Escudo: leque" + (" (rank 5)" if wide else ""))
    #  o ar que a chapa empurra: uma parede curva e baixa que corre até a borda do arco e se desfaz lá
    f.mesh("ar", at=(0, 5), form="cylinder", segments=48, rings=4, essential=True, radius=[[0, 0.27], [0.7, 0.97], [1, 1.0]],
           height=smooth([[0, 1.0], [1, 0.55]]), offset=(0, 0.35, 0), texture=f"oldstories:bash_air_{arc}", blend="translucent",
           color="#f4efe6", alpha=smooth([[0, 0.85], [0.6, 0.6], [1, 0]]), fade=(0.35, 0.35))
    v = _reach(r - 0.9, 0.8)
    f.particle("faiscas", at=0, burst=int(46 * k), essential=True, shape=ring(0.85, arc=arc - 4), offset=(0, 1.05, 0), life=(6, 10),
               dir="out", speed=(v * 0.45, v * 1.0), spread=0.03, **{**FAISCA, "drag": 0.8, "size": [[0, 0.075], [1, 0.03]]})
    v = _reach(r - 0.7, 0.76)
    f.particle("poeira", at=0, burst=int(34 * k), essential=True, shape=ring(0.6, arc=arc - 8), offset=(0, 0.14, 0), life=(8, 13),
               dir="out", speed=(v * 0.55, v * 0.98), drag=0.76, size=[[0, 0.14], [1, 0.42]], **PUFF)
    #  o pé da frente crava
    f.particle("pe", at=0, burst=10, shape=ring(0.2), offset=(0.45, 0.08, -0.15), life=(7, 11), dir="out", speed=(0.05, 0.14),
               drag=0.84, size=[[0, 0.1], [1, 0.3]], **PUFF)
    f.particle("torroes", at=0, burst=6, shape=ring(0.2), offset=(0.45, 0.08, -0.15), life=(7, 12), dir="up", speed=(0.1, 0.2),
               spread=0.25, **CHIPS)
    _vanilla(f, "som_ar", 0, "entity.player.attack.sweep", 0.5, 0.6)
    _vanilla(f, "som_pe", 0, "block.grass.step", 1.0, 0.75, surface="step")
    return f


def hit():
    f = Fx("shield_bash_hit", name="Golpe de Escudo: acerto", radius=0.8, length=6)
    f.particle("faiscas", at=0, burst=24, essential=True, shape=cone(75, 0.15), life=(4, 8), dir="away", speed=(0.14, 0.34),
               spread=0.05, **{**FAISCA, "drag": 0.86})
    f.particle("ar", at=0, burst=14, shape=sphere(0.25), life=(5, 9), dir="away", speed=(0.12, 0.22), drag=0.8,
               size=[[0, 0.1], [1, 0.32]], alpha=smooth([[0, 0.6], [1, 0]]), **AR)
    f.light("luz", at=(0, 1), size=[[0, 1.4], [1, 0.8]], color="#fff1d6", alpha=[[0, 0.35], [1, 0]])
    f.camera_shake("tremor", at=(0, 4), intensity=[[0, 1.5], [1, 0]], range=(3, 8), freq=9, roll=0.4)
    f.sound("som_escudo", at=0, sound="oldstories:fx.shield_bash_hit", volume=1.0, pitch_var=0.05, source="player")
    _vanilla(f, "som_madeira", 0, "item.shield.block", 0.9, 0.72)
    _vanilla(f, "som_porta", 0, "entity.zombie.attack_wooden_door", 0.3, 0.8)
    return f


def cut():
    """O golpe do mob morre no meio: uma estrela de aço branca, lascas brancas em volta e o tinido. Só neste caso."""
    f = Fx("shield_bash_cut", name="Golpe de Escudo: cortou o golpe", radius=1.2, length=12)
    f.light("estrela", at=(1, 1), texture="oldstories:bash_star", essential=True, depth=False,
            size=[[0, 1.05], [1, 0.8]], color="#ffdcee", alpha=[[0, 1], [1, 0.6]])
    f.particle("lascas", at=1, burst=18, essential=True, shape=sphere(0.12), life=(6, 11), dir="away", speed=(0.2, 0.42),
               spread=0.03, **{**FAISCA, "color": WHITE, "drag": 0.84, "gravity": 0.03, "size": [[0, 0.075], [1, 0.03]]})
    f.camera_shake("tremor", at=(1, 5), intensity=[[0, 1.2], [1, 0]], range=(3, 8), freq=12, roll=0.2)
    f.sound("som_corte", at=1, sound="oldstories:fx.shield_bash_cut", volume=1.0, pitch_var=0.03, source="player")
    _vanilla(f, "som_aco", 1, "item.trident.hit_ground", 0.8, 1.0)
    return f


def skill():
    from . import _warrior_skills as w
    return w.shield_bash(CONST)


def sounds():
    k = {"variants": 4, "gain_db": -6.0}
    return [
        Sound("shield_bash_hit", "shield", kind="bash", subtitle=("Escudo golpeia", "Shield bashes"), **k),
        Sound("shield_bash_cut", "shield", kind="cut", subtitle=("Golpe cortado", "Attack interrupted"), **k),
    ]


# ================================================================================================== texturas


def air_texture(arc, seed=3):
    """Riscos de ar deitados, em trechos, só no arco da frente (u = 0 é a frente, na emenda); as pontas do arco se desfazem."""
    rng, w, h = np.random.default_rng(seed), 256, 16
    a = np.zeros((h, w))
    half = arc / 360 / 2
    for _ in range(int(arc * 0.42)):
        c, y, L = rng.uniform(-half, half) * w, int(rng.integers(1, h - 1)), rng.uniform(4, 15)
        for x in range(int(c - L / 2), int(c + L / 2) + 1):
            if abs(x + 0.5) <= half * w:
                t = 1 - abs(x - c) / (L / 2 + 1)
                a[y, x % w] = max(a[y, x % w], 0.35 + 0.65 * t)
    u = (np.arange(w) + 0.5) / w
    u = np.where(u > 0.5, u - 1, u)
    a = np.maximum(a, 0.16 * (np.abs(u) < half))
    rgb = np.full((h, w, 3), 255.0) * rng.uniform(0.9, 1.0, (h, w, 1))
    return Image.fromarray(np.dstack([rgb, a * 255]).round().astype(np.uint8), "RGBA")


def star_texture(s=64, seed=4):
    """O estalo do corte: raios desiguais de aço, uns compridos, outros curtos (somado: preto = nada). Nunca uma estrela parelha."""
    rng = np.random.default_rng(seed)
    y, x = (np.mgrid[0:s, 0:s] + 0.5) / s * 2 - 1
    v = np.clip(1 - np.hypot(x, y) / 0.22, 0, 1) ** 1.4
    ang = 0.35
    for i in range(9):
        L = rng.uniform(0.75, 0.98) if i % 3 == 0 else rng.uniform(0.35, 0.62)
        c, sn = math.cos(ang), math.sin(ang)
        along, side = x * c + y * sn, -x * sn + y * c
        t = np.clip(1 - along / L, 0, 1) * (along > 0)
        v = np.maximum(v, np.clip(1 - np.abs(side) / (0.11 * t + 1e-6), 0, 1) * t ** 0.5)
        ang += 2 * math.pi / 9 * rng.uniform(0.7, 1.3)
    v = np.clip(v, 0, 1)
    return Image.fromarray(np.dstack([v * 250, v * 253, v * 255, np.full((s, s), 255.0)]).round().astype(np.uint8), "RGBA")


def chip_frames(s=8, n=4, seed=2):
    """Fagulha de alfa de verdade (a `steel_spark` é preta em volta, só serve somada): lasca de poucos pixels, miolo claro, beira gasta."""
    rng, out = np.random.default_rng(seed), []
    y, x = np.mgrid[0:s, 0:s] + 0.5 - s / 2
    for i in range(n):
        t = rng.uniform(0, math.pi)
        a, b = x * math.cos(t) + y * math.sin(t), -x * math.sin(t) + y * math.cos(t)
        d = np.hypot(a / rng.uniform(2.6, 3.6), b / rng.uniform(1.4, 2.0))
        tom, alfa = np.where(d < 0.55, 255, 205), np.where(d < 0.75, 255, np.where(d < 1.1, 130, 0))
        out.append(Image.fromarray(np.dstack([tom] * 3 + [alfa]).astype(np.uint8), "RGBA"))
    return out


def textures():
    return {"hot_chip": chip_frames()}


def world_textures():
    return {"fx/bash_air_90": air_texture(90), "fx/bash_air_180": air_texture(180), "fx/bash_star": star_texture()}


_G = "#7d6a48"
_VIEW = {"yaw": 24, "pitch": 26, "ppb": 62, "center": (1.4, 0.6, 0.0)}
_ALVO = {"yaw": 24, "pitch": 20, "ppb": 70, "center": (0.0, 0.2, 0.0)}
PREVIEW = {
    "shield_bash_fan": {"seed": 5, "ground": _G, "view": _VIEW}, "shield_bash_fan_wide": {"seed": 5, "ground": _G, "view": _VIEW},
    "shield_bash_hit": {"seed": 5, "ground": _G, "view": _ALVO}, "shield_bash_cut": {"seed": 5, "ground": _G, "view": _ALVO},
}
