"""Último Suspiro (`last_breath`), Guerreiro, ramo do Sacrifício (ficha: `art/forge/fichas/guerreiro_lote.md`, V3): por alguns
segundos nenhum golpe o mata; no fim, a conta. Para quem usa, a tela desbota e o roxo fica; para quem olha, uns poucos fiapos
escuros sobem dos ombros. O corpo e a arma ficam à vista.

Paleta em `_shadow.py`. Frente = +X.
- `last_breath_enter` (nos pés, na ativação): poeira do tranco e o som. O tranco do corpo é `breath_<família>`.
- `last_breath_rim` (laço do estado, preso ao corpo e virado com ele): a tela (`hue_keep` parcial e os cantos escuros), os fiapos e o
  coração. A **saída** (20 ticks) é o último segundo: a cor volta em dois pulsos suaves e o coração acelera. O Java solta o laço 20
  ticks antes de o estado acabar.
- `last_breath_deny` (preso ao corpo, no golpe que mataria): um baque escuro no peito, com uma onda quebrada.
- `last_breath_toll` (no corpo): a conta final, um fiapo que sai do peito. Quem mata no fim (rank 5) não paga: ele não toca.
Prévia: `python -m forge.melee.skills.last_breath`.
"""
from __future__ import annotations

import math

import numpy as np

from forge.fx.skills import _shadow as Z
from forge.fx.skills.crushing_blow import PUFF, _vanilla
from forge.fx.v2 import Fx, cone, ring, smooth, sphere
from forge.sound import Sound

CONST = {
    "jolt": 8,              # o tranco do corpo; não trava nada
    "fade_in": 8, "beat": 24, "last": 20,
    "duration": [80, 90, 100, 110, 120], "toll": [50, 45, 40, 35, 30], "cooldown": [2400, 2240, 2100, 1940, 1800],
    "power": 15,            # rank 3
}
FRAME = dict(texture="oldstories:last_breath_frame", vignette=1.0, own_only=True, color="#ffffff", essential=True)
#  o que sobra de cor: só a paleta do ramo (matiz 267 a 271) e os roxos do mundo; azul de céu e rosa saem
SEM_COR = dict(hue=(255, 300), soft=14, min_sat=0.2, essential=True)
DESBOTA, CANTOS = 0.68, 0.6   # quanto da cor sai, e o alfa da moldura
FIAPO = {**Z.RAGS, "size_var": 0.35, "own_view": False}


def fx():
    return [enter(), rim(), deny(), toll()]


def enter():
    f = Fx("last_breath_enter", name="Último Suspiro: prende o ar", radius=1.0, length=14)
    f.particle("poeira", at=2, burst=10, shape=ring(0.3), offset=(0.1, 0.08, 0), life=(7, 12), dir="out", speed=(0.05, 0.14), drag=0.84,
               size=[[0, 0.13], [1, 0.36]], **PUFF)
    f.camera_shake("tremor", at=(1, 4), intensity=[[0, 0.7], [1, 0]], range=(2, 5), freq=5, roll=0.4)
    f.sound("som_entra", at=0, sound="oldstories:fx.last_breath_enter", volume=0.7, pitch_var=0.03, source="player")
    _vanilla(f, "som_couro", 1, "item.armor.equip_leather", 0.7, 0.65)
    return f


def _coracao(f, nome, at, volume, tom=1.0):
    f.sound(nome, at=at, sound="oldstories:fx.last_breath_heart", volume=volume, pitch=tom, pitch_var=0.02, source="player")


def rim():
    a, b, fim = CONST["fade_in"], CONST["beat"], CONST["last"]
    ate = a + 2 * b
    todo = ate + fim - 1
    f = Fx("last_breath_rim", name="Último Suspiro: o estado", radius=1.0, length=ate + fim + 1, sustain=(a, ate), hold=2 * b, turn=True)
    v = lambda t: round((ate + t) / todo, 4)                                                  # noqa: E731
    d, c = DESBOTA, CANTOS
    f.hue_keep("sem_cor", at=(0, todo), strength=smooth([[0, 0], [round(a / todo, 4), d], [v(0), d], [v(5), d * 0.6], [v(9), d * 0.9], [1, 0]]), **SEM_COR)
    f.screen("moldura_entra", at=(0, a - 1), alpha=smooth([[0, 0], [1, c]]), **FRAME)
    f.screen("moldura", at=(a, ate - 1), alpha=c, **FRAME)
    f.screen("moldura_volta", at=(ate, todo), alpha=smooth([[0, c], [0.25, c * 0.6], [0.45, c * 0.9], [1, 0]]), **FRAME)
    for lado, z in (("d", 0.4), ("e", -0.4)):
        f.particle(f"ombro_{lado}", at=(0, ate + 8), rate=0.2, essential=True, shape=sphere(0.08), offset=(-0.54, 1.26, z), life=(9, 15), dir="up",
                   speed=(0.035, 0.07), drag=0.98, spin=(-0.08, 0.08), size=[[0, 0.09], [0.4, 0.12], [1, 0.04]], **FIAPO)
    for i in range(2):
        _coracao(f, f"coracao_{i}", a + i * b, 0.3)
    for i, (t, vol) in enumerate(((0, 0.34), (7, 0.4), (14, 0.46))):
        _coracao(f, f"coracao_fim_{i}", ate + t, vol, round(1.0 + 0.05 * i, 2))
    return f


def deny():
    """O golpe bate num ponto do peito e para: um baque escuro de 3 ticks e uma onda quebrada que abre em 4."""
    f = Fx("last_breath_deny", name="Último Suspiro: a morte bate e para", radius=1.0, length=8, turn=True)
    peito = (0.56, 1.0, 0)           # à frente do peito dobrado: mais atrás, o corpo o esconde
    f.particle("baque", at=0, burst=1, essential=True, shape=sphere(0.01), offset=peito, life=3, dir="none", speed=0, sprite="oldstories:last_breath_thump",
               frames="life", blend="translucent", bright=True, color="#ffffff", roll=False, size=[[0, 0.18], [1, 0.25]], alpha=1.0, own_view=False)
    f.particle("anel", at=1, burst=1, essential=True, shape=sphere(0.01), offset=peito, life=4, dir="none", speed=0, sprite="oldstories:last_breath_ring",
               frames="life", blend="translucent", bright=True, color="#ffffff", roll=False, size=[[0, 0.34], [0.5, 0.56], [1, 0.66]], alpha=1.0, own_view=False)
    f.particle("lascas", at=0, burst=4, essential=True, shape=cone(70, 0.1), offset=peito, life=(5, 8), dir="away", speed=(0.08, 0.18), drag=0.87, gravity=0.02,
               spin=(-0.2, 0.2), size=[[0, 0.15], [1, 0.06]], **FIAPO)
    f.screen("fecha", at=(0, 6), alpha=smooth([[0, 0.7], [0.3, 0.6], [1, 0]]), texture="oldstories:last_breath_shut", vignette=1.0, own_only=True, flash=True,
             color="#ffffff")
    f.camera_shake("tremor", at=(0, 5), intensity=smooth([[0, 1.8], [0.4, 0.6], [1, 0]]), range=(2, 6), freq=8, roll=0.5)
    f.sound("som_nega", at=0, sound="oldstories:fx.last_breath_deny", volume=0.9, pitch_var=0.04, source="player")
    _vanilla(f, "som_corpo", 0, "item.shield.block", 0.4, 0.5)
    return f


def toll():
    """Um fiapo comprido sai do peito e sobe: três trapos em fila, um atrás do outro."""
    f = Fx("last_breath_toll", name="Último Suspiro: a conta", radius=1.0, length=18)
    for i in range(3):
        f.particle(f"sai_{i}", at=2 + 2 * i, burst=1, essential=True, shape=sphere(0.02), offset=(0.4, 1.1, 0), life=(12, 13), dir="up",
                   speed=0.075, spread=0.06, drag=0.97, spin=(-0.06, 0.06), size=[[0, round(0.15 - 0.03 * i, 2)], [1, 0.05]], **FIAPO)
    f.screen("conta", at=(0, 8), alpha=smooth([[0, 0.2], [0.3, 0.75], [1, 0]]), texture="oldstories:last_breath_shut", vignette=1.0, own_only=True, flash=True,
             color="#ffffff")
    f.camera_shake("tremor", at=(2, 6), intensity=[[0, 1.2], [1, 0]], range=(2, 5), freq=7, roll=0.5)
    f.sound("som_conta", at=0, sound="oldstories:fx.last_breath_toll", volume=0.75, pitch_var=0.03, source="player")
    return f


def skill():
    from . import _warrior_skills as w
    return w.last_breath(CONST)


def sounds():
    k = {"variants": 4, "gain_db": -3.0}
    return [
        Sound("last_breath_enter", "blood", kind="enter", subtitle=("Guerreiro prende o último ar", "Warrior holds a last breath"), **k),
        Sound("last_breath_heart", "blood", kind="heart", subtitle=("Coração bate", "Heart beats"), **k),
        Sound("last_breath_deny", "blood", kind="deny", subtitle=("A morte bate e para", "Death strikes and stops"), **k),
        Sound("last_breath_toll", "blood", kind="toll", subtitle=("A conta chega", "The toll comes due"), **k),
    ]


# ================================================================================================== texturas


def frame_texture(seed=5, w=192, h=108, fecha=0.0):
    """Os cantos escurecem: véu preto em degraus que vem de fora, com fiapos roxos só na beira dele. O meio e os lados ficam limpos.
    `fecha`: um pouco mais para dentro, no golpe negado e na conta."""
    rng = np.random.default_rng(seed)
    y, x = np.mgrid[0:h, 0:w] + 0.5
    d = np.hypot(x / w * 2 - 1, y / h * 2 - 1) / 2 ** 0.5
    n = 0.6 * Z.ruido(rng, h, w, 14, 20) + 0.4 * Z.ruido(rng, h, w, 5, 7) - 0.5
    q = np.clip((d + 0.14 * n - (0.7 - 0.08 * fecha)) / 0.3, 0, 1)
    rgb = Z.PRETO + (Z.ROXO - Z.PRETO) * np.clip(1 - np.abs(q - 0.55) / 0.25, 0, 1)[..., None]
    return Z.rgba(rgb, np.round(q ** 1.1 * 12) / 12)


def thump_frames(n=3, s=16):
    """O baque: um buraco preto de beira lascada, com o roxo vivo só no primeiro quadro; murcha em 3 ticks."""
    y, x = np.mgrid[0:s, 0:s] + 0.5 - s / 2
    ang, out = np.arctan2(y, x), []
    for k in range(n):
        raio = (5.4, 4.6, 2.8)[k] + 1.8 * np.sign(np.sin(ang * 5 + 0.6)) * np.abs(np.sin(ang * 5 + 0.6)) ** 0.7
        r = np.hypot(x, y)
        rgb = np.where((r > raio - 1.3)[..., None], Z.VIVO if k == 0 else Z.BORDA, Z.PRETO)
        out.append(Z.rgba(rgb, (r < raio) * 1.0))
    return out


def ring_frames(n=4, s=40):
    """A onda: três arcos desiguais, tortos, grossos no meio e em ponta nas pontas; a cada quadro sobra menos de cada um."""
    y, x = np.mgrid[0:s, 0:s] + 0.5 - s / 2
    r, ang, out = np.hypot(x, y), np.arctan2(y, x), []
    for k in range(n):
        a, dentro = np.zeros((s, s), bool), np.zeros((s, s), bool)
        for c, meio, grosso, raio, torce in ((0.5, 0.95, 2.6, 16.5, 1.6), (2.5, 0.62, 1.7, 14.0, -2.2), (-1.7, 0.8, 2.2, 15.5, 2.4)):
            q = (ang - c + math.pi) % (2 * math.pi) - math.pi
            u = np.abs(q) / (meio * (1 - 0.16 * k))
            g = grosso * (1 - 0.17 * k) * np.sqrt(np.clip(1 - u * u, 0, 1)) * (0.8 + 0.3 * np.sin(ang * 9 + c))
            onde = r - raio - torce * q - 0.7 * np.sin(ang * 6 + 2 * c)
            a |= (np.abs(onde) < g) & (u < 1)
            dentro |= (onde < -g * 0.15) & (np.abs(onde) < g) & (u < 0.8)
        out.append(Z.rgba(np.where(dentro[..., None], Z.VIVO if k == 0 else Z.BORDA, Z.PRETO), a * 1.0))
    return out


def textures():
    return {**Z.textures(), "last_breath_thump": thump_frames(), "last_breath_ring": ring_frames()}


def world_textures():
    return {"fx/last_breath_frame": frame_texture(), "fx/last_breath_shut": frame_texture(6, fecha=1.0)}


_G = "#7d6a48"
_CORPO = {"yaw": 24, "pitch": 14, "ppb": 80, "center": (0.0, 0.8, 0.0)}
PREVIEW = {f"last_breath_{k}": {"seed": 5, "ground": _G, "view": {**_CORPO}}
           for k in ("enter", "rim", "deny", "toll")}
