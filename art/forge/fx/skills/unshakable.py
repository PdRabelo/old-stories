"""Inabalável (`unshakable`), skill-chave do Guerreiro (ficha em `art/forge/fichas/guerreiro_lote.md`): nada empurra, atordoa
nem deixa lento. O dano entra; ele é que não sai do lugar. O momento é a pancada que bate e morre no corpo: o "tum", a poeira
que estala dos dois pés e o vapor que o corpo solta.

Aço, poeira e vapor; a brasa só nos olhos. Frente = +X.
- `unshakable_stomp` (nos pés, tick `stomp`): o pisão.
- `unshakable_body` (o estado: preso ao corpo, laço): vapor dos ombros, vapor na borda da tela do dono, o som baixo.
- `unshakable_eye` (um olho; tocado duas vezes, preso à cabeça, laço): ver `EYES`.
- `unshakable_refuse` (nos pés, a cada controle recusado).
- `unshakable_wave` (rank 5, nos pés, tick `stomp`): o empurrão, raio 4.
Prévia com o jogador: `python -m forge.melee.skills.unshakable`.
"""
from __future__ import annotations

import math

import numpy as np
from PIL import Image

from forge.fx.v2 import Fx, disc, ring, smooth, sphere
from forge.sound import Sound

from .crushing_blow import CHIPS, PUFF, _Canvas, _ground, _stop_at, _vanilla

CONST = {
    "stomp": 2,             # a bota chega ao chão; o estado já vale desde o tick 0
    "free": 11,             # o tranco do corpo acaba (não trava nada)
    "crack": 60,
    "duration": [100, 110, 120, 130, 140], "cooldown": [1200, 1120, 1040, 960, 900], "stamina": 20,
    "attack_speed": 0.10,   # rank 3
    "push": 2.0, "push_radius": 4.0,        # rank 5
}
#: os olhos no espaço da cabeça do modelo (px, y para baixo, −z = rosto): onde prender os dois `unshakable_eye`
EYES = ((-2.0, -3.5, -4.25), (2.0, -3.5, -4.25))
STEAM = dict(sprite="oldstories:dust_puff", frames="random", gravity=0.0, collide=False, size_var=0.35,
             color=[[0, "#e4deda"], [1, "#b9b4b4"]])


def fx():
    return [stomp(), body(), eye(), refuse(), wave()]


def stomp():
    n = CONST["crack"]
    f = Fx("unshakable_stomp", name="Inabalável: pisão", radius=1.5, length=n)
    f.decal("racha", at=(0, n - 1), essential=True, search=2, lift=0.014, subdiv=4, radius=[[0, 0.55], [0.03, 1], [1, 1]],
            edge={"noise": 0.0, "soft": 0.1},
            passes=[{"texture": "oldstories:unshaken_crack", "map": "local", "tile": 1.0, "color": "#ffffff",
                     "alpha": smooth([[0, 1.0], [0.6, 0.85], [1, 0]])}])
    v = _stop_at(1.3, 0.8)
    f.particle("sopro", at=0, burst=26, essential=True, shape=ring(0.3), offset=(0.12, 0.08, 0.1), life=(8, 14), dir="out",
               speed=(v * 0.5, v), drag=0.8, size=[[0, 0.13], [1, 0.4]], **PUFF)
    f.particle("lascas", at=0, burst=16, shape=ring(0.45), offset=(0.12, 0.06, 0.1), life=(7, 12), dir="up", speed=(0.12, 0.26),
               spread=0.3, **CHIPS)
    #  o corpo aquece de uma vez: um só bafo dos ombros
    f.particle("bafo", at=(0, 2), rate=[[0, 7], [1, 3]], shape=sphere(0.3), offset=(-0.05, 1.42, 0), life=(10, 17), dir="up",
               speed=(0.03, 0.09), spread=0.04, drag=0.94, size=[[0, 0.12], [1, 0.42]],
               alpha=smooth([[0, 0], [0.15, 0.6], [1, 0]]), own_view=False, **STEAM)
    f.camera_shake("tremor", at=(0, 5), intensity=smooth([[0, 1.3], [1, 0]]), range=(2.5, 8), freq=10, roll=0.3)
    f.sound("som_pisao", at=0, sound="oldstories:fx.unshakable_stomp", volume=0.9, pitch_var=0.04, source="player")
    _vanilla(f, "som_placa", 0, "item.armor.equip_iron", 0.55, 0.65)
    _vanilla(f, "som_bota", 0, "entity.iron_golem.step", 0.8, 0.75)
    _ground(f, "som_chao", 0, 0.8, 0.65)
    return f


def body():
    """O estado. Nasce em esfera: o efeito preso não gira com o corpo, então nada aqui pode ter lado."""
    f = Fx("unshakable_body", name="Inabalável", radius=1.0, length=44, sustain=(6, 30))
    f.particle("vapor", at=(0, 32), rate=1.5, essential=True, shape=sphere(0.44), offset=(0, 1.32, 0), life=(14, 24), dir="up",
               speed=(0.022, 0.05), spread=0.012, drag=0.985, turbulence={"strength": 0.004, "scale": 0.8, "speed": 0.05},
               size=[[0, 0.1], [0.5, 0.24], [1, 0.4]], alpha=smooth([[0, 0], [0.2, 0.5], [0.6, 0.28], [1, 0]]), own_view=False,
               **STEAM)
    #  só o dono está a menos de 1,7 da própria origem (os pés): a borda da tela é dele
    for nome, at, alfa in (("borda_entra", (0, 5), smooth([[0, 0], [1, 0.4]])), ("borda", (6, 29), 0.4),
                           ("borda_sai", (30, 43), smooth([[0, 0.4], [1, 0]]))):
        f.screen(nome, at=at, texture="oldstories:unshaken_steam", vignette=1.0, range=(1.7, 2.1), color="#d8d2cf", alpha=alfa)
    f.sound("som_vapor", at=(0, 36), sound="oldstories:fx.unshakable_steam", volume=0.55, loop=True, source="player")
    return f


def eye():
    """Um olho: um ponto quase branco com a borda de brasa escura. Preso à cabeça; `depth`: a nuca o esconde."""
    f = Fx("unshakable_eye", name="Inabalável: olho", radius=0.3, length=24, sustain=(4, 14))
    for nome, at, k in (("acende", (0, 3), smooth([[0, 0], [1, 1]])), ("aceso", (4, 13), 1.0),
                        ("apaga", (14, 23), smooth([[0, 1], [1, 0]]))):
        f.light(nome, at=at, essential=True, texture="oldstories:unshaken_eye", size=0.21, color="#ffffff", alpha=k, flicker=0.12,
                depth=True)
    return f


def refuse():
    """A força morre no corpo: desce pelos pés. Dois estalos rentes ao chão, um de cada pé, e o vapor sai num sopro."""
    f = Fx("unshakable_refuse", name="Inabalável: recusa", radius=1.0, length=12)
    v = _stop_at(0.85, 0.72)
    for lado, z in (("e", -0.18), ("d", 0.18)):
        f.particle(f"estalo_{lado}", at=0, burst=13, essential=True, shape=ring(0.1), offset=(0, 0.05, z), life=(6, 11), dir="out",
                   speed=(v * 0.75, v), drag=0.72, size=[[0, 0.12], [1, 0.34]], **PUFF)
    f.particle("pedrinhas", at=0, burst=9, shape=disc(0.4), offset=(0, 0.05, 0), life=(6, 10), dir="up", speed=(0.08, 0.17),
               spread=0.12, **CHIPS)
    f.particle("sopro", at=(0, 1), rate=9, essential=True, shape=sphere(0.3), offset=(0, 1.4, 0), life=(8, 14), dir="away",
               speed=(0.05, 0.12), spread=0.03, drag=0.86, size=[[0, 0.12], [1, 0.42]],
               alpha=smooth([[0, 0], [0.12, 0.6], [1, 0]]), own_view=False, **STEAM)
    f.decal("marca", at=(0, 11), search=2, lift=0.016, subdiv=4, radius=[[0, 0.35], [0.15, 0.62], [1, 0.62]],
            edge={"noise": 0.0, "soft": 0.15},
            passes=[{"texture": "oldstories:unshaken_crack", "map": "local", "tile": 1.0, "color": "#ffffff",
                     "alpha": smooth([[0, 0.9], [0.4, 0.7], [1, 0]])}])
    f.sound("som_tum", at=0, sound="oldstories:fx.unshakable_refuse", volume=0.85, pitch_var=0.05, source="player")
    _ground(f, "som_chao", 0, 0.45, 0.8)
    return f


def wave():
    """O empurrão do rank 5: ar rente ao chão que varre a poeira e para no raio exato. Baixo e rápido; o chão não sobe."""
    r = CONST["push_radius"]
    f = Fx("unshakable_wave", name="Inabalável: empurrão", radius=r, length=16)
    v = _stop_at(r - 0.75, 0.74)
    f.particle("varre", at=0, burst=96, essential=True, shape=ring(0.6), offset=(0, 0.12, 0), life=(9, 15), dir="out",
               speed=(v * 0.9, v), drag=0.74, size=[[0, 0.16], [1, 0.52]], **PUFF)
    f.particle("arrasta", at=(1, 3), rate=[[0, 16], [1, 8]], shape=ring(1.6), offset=(0, 0.08, 0), life=(7, 12), dir="out",
               speed=(0.2, 0.42), drag=0.8, size=[[0, 0.1], [1, 0.32]], **PUFF)
    f.particle("ciscos", at=0, burst=26, shape=ring(0.9), offset=(0, 0.06, 0), life=(8, 13), dir="out", speed=(0.25, 0.5),
               spread=0.08, **{**CHIPS, "size": [[0, 0.07], [1, 0.055]]})
    f.decal("alcance", at=(0, 15), essential=True, search=2, lift=0.018, subdiv=2, radius=[[0, 0.2], [0.22, 1], [1, 1]],
            edge={"noise": 0.0, "soft": 0.02},
            passes=[{"texture": "oldstories:unshaken_reach", "map": "local", "tile": 1.0, "color": "#ffffff",
                     "alpha": smooth([[0, 0.9], [0.4, 0.8], [1, 0]])}])
    f.camera_shake("tremor", at=(0, 6), intensity=smooth([[0, 1.1], [1, 0]]), range=(4, 10), freq=9, roll=0.3)
    f.sound("som_onda", at=0, sound="oldstories:fx.unshakable_wave", volume=0.85, pitch_var=0.04, source="player")
    return f


def status_fx():
    """`unshakable`: o vapor no corpo. Os olhos vão à parte (`EYES`): o `fx` do status prende na origem, não na cabeça."""
    return {"unshakable": {"fx": "oldstories:unshakable_body"}}


def skill():
    from . import _warrior_skills as w
    return w.unshakable(CONST)


def sounds():
    k = {"variants": 3}
    return [
        Sound("unshakable_stomp", "unshaken", kind="stomp", gain_db=-4.0, subtitle=("Bota racha o chão", "Boot cracks the ground"), **k),
        Sound("unshakable_steam", "unshaken", kind="steam", variants=1, gain_db=-16.0, subtitle=("Vapor chia", "Steam hisses")),
        Sound("unshakable_refuse", "unshaken", kind="refuse", variants=4, gain_db=-5.0,
              subtitle=("Guerreiro não cede", "Warrior stands firm")),
        Sound("unshakable_wave", "unshaken", kind="wave", gain_db=-5.0, subtitle=("Ar é empurrado", "Air is pushed"), **k),
    ]


# ================================================================================================== texturas


def crack_texture(seed=6):
    """A rachadura do pisão: uma pegada funda e poucos riscos tortos, desiguais, saindo dela."""
    rng, r = np.random.default_rng(seed), 1.5
    c = _Canvas(2 * r)
    a = rng.uniform(0, 6.28)
    for i in range(7):
        a += 2 * math.pi / 7 * rng.uniform(0.5, 1.5)
        fim, ang, d = r * (rng.uniform(0.75, 0.96) if i % 2 else rng.uniform(0.4, 0.6)), a, 0.12
        pts = [(d * math.cos(a), d * math.sin(a))]
        while d < fim:
            d = min(fim, d + rng.uniform(0.15, 0.32))
            ang = a + (ang - a) * 0.5 + rng.uniform(-0.28, 0.28)
            pts.append((d * math.cos(ang), d * math.sin(ang)))
        c.stroke(pts, 0.11 * (1 - np.linspace(0, 1, len(pts))) ** 0.8 + 0.012, 1.1)
    c.stroke([(-0.16, 0.1), (0.3, 0.1)], [0.2, 0.2], 1.2)
    return c.image(rng)


def reach_texture(s=128, seed=8):
    """O alcance do empurrão: poeira clara varrida para a borda, falhada; a borda acaba no raio exato."""
    rng = np.random.default_rng(seed)
    y, x = (np.mgrid[0:s, 0:s] + 0.5) / s * 2 - 1
    d, a = np.hypot(x, y), np.arctan2(y, x)
    risco = sum(np.sin(a * n + rng.uniform(0, 6.28)) for n in (7, 13, 23, 37)) / 4
    forte = np.clip((d - 0.78 + 0.1 * risco) / 0.2, 0, 1) * (d <= 1)
    al = np.where(rng.random((s, s)) < 0.35 + 0.6 * forte, forte, 0) * 0.75
    rgb = np.array([188, 166, 126]) * rng.uniform(0.85, 1.12, (s, s, 1))
    return Image.fromarray(np.dstack([rgb, np.round(al * 8) / 8 * 255]).clip(0, 255).astype(np.uint8), "RGBA")


def eye_texture():
    """8×8 de propósito: pixel do tamanho da pele, e não um brilho redondo. Preto = transparente (soma)."""
    out = np.zeros((8, 8, 3), np.uint8)
    out[2:6, 1:7] = (70, 16, 2)
    out[3:5, 1:7] = (150, 46, 10)
    out[3:5, 2:6] = (235, 104, 32)
    out[3:5, 3:5] = (255, 226, 176)
    return Image.fromarray(out, "RGB").resize((32, 32), Image.NEAREST).convert("RGBA")


def steam_texture(w=256, h=144, seed=12):
    """Vapor só na borda de baixo e nos cantos da tela, em degraus; o meio fica limpo."""
    rng = np.random.default_rng(seed)
    y, x = np.mgrid[0:h, 0:w]
    X, Y = np.abs(x / w * 2 - 1), y / h * 2 - 1
    n = np.zeros((h, w))
    for f, k in ((4, 1.0), (9, 0.5), (19, 0.25)):
        g = Image.fromarray(rng.random((f, f * 2)).astype(np.float32)).resize((w, h), Image.BICUBIC)
        n += np.asarray(g) * k
    n /= 1.75
    lado = np.clip((X - 0.72) / 0.28, 0, 1) * np.clip(0.75 + 0.5 * Y, 0.12, 1)
    baixo = np.clip((Y - 0.72) / 0.28, 0, 1) * np.clip(0.35 + X, 0, 1)
    a = np.clip(np.maximum(lado, baixo) * 1.5 * n, 0, 0.8)
    return Image.fromarray(np.dstack([np.full((h, w, 3), 255), np.round(a * 10) / 10 * 255]).astype(np.uint8), "RGBA")


def unshakable_icon():
    """O estado: o elmo do ícone da skill, de frente e fechado, dois olhos em brasa e um fio de vapor de cada lado."""
    y, x = np.mgrid[0:18, 0:18]
    d = np.abs(x - 8.5)
    elmo = (y >= 3) & (y <= 15) & (d <= np.select([y == 3, y == 4, y <= 12, y == 13, y == 14], [2.5, 3.5, 4.5, 3.5, 2.5], 1.5))
    luz = np.clip(1.0 - 0.045 * (y - 3) - 0.05 * (x - 4), 0.35, 1)[..., None]
    rgb = np.where(elmo[..., None], luz * np.array([140, 148, 164]), 0)
    vao = elmo & (((y >= 8) & (y <= 9) & (d <= 3.5)) | ((y >= 8) & (y <= 14) & (d <= 0.5)))
    rgb[vao] = (16, 13, 16)
    crista = elmo & (d <= 0.5) & (y < 8)
    rgb[crista] = rgb[crista] * 1.35
    for c in (6, 11):                                        # simétricos em volta do meio (8,5)
        rgb[8, c], rgb[9, c] = (255, 226, 176), (226, 92, 28)
        fora = c - 1 if c < 8 else c + 1
        rgb[8, fora], rgb[9, fora] = (226, 92, 28), (150, 40, 14)
    al = elmo.copy()
    pad = np.pad(elmo, 1)
    rim = (pad[:-2, 1:-1] | pad[2:, 1:-1] | pad[1:-1, :-2] | pad[1:-1, 2:]) & ~elmo
    rgb[rim], al = (26, 20, 24), al | rim
    for lado in (0, 1):
        for i, yy in enumerate(range(12, 2, -1)):
            xx = 1 + (1 if (i // 2) % 2 else 0)
            xx = 17 - xx if lado else xx
            if not al[yy, xx]:
                rgb[yy, xx], al[yy, xx] = np.array([232, 228, 224]) * (1 - i * 0.045), True
    return Image.fromarray(np.dstack([rgb.clip(0, 255), al * 255]).astype(np.uint8), "RGBA").resize((36, 36), Image.NEAREST)


def world_textures():
    return {"fx/unshaken_crack": crack_texture(), "fx/unshaken_reach": reach_texture(), "fx/unshaken_eye": eye_texture(),
            "fx/unshaken_steam": steam_texture(), "mob_effect/unshakable": unshakable_icon()}


_G = "#7d6a48"
_P = {"yaw": 24, "pitch": 18, "ppb": 70, "center": (0, 0.9, 0)}
PREVIEW = {
    "unshakable_stomp": {"seed": 5, "ground": _G, "view": {**_P, "pitch": 30}},
    "unshakable_body": {"seed": 5, "ground": _G, "view": _P},
    "unshakable_eye": {"seed": 5, "ground": _G, "view": {"yaw": 24, "pitch": 10, "ppb": 180, "center": (0, 0, 0)}},
    "unshakable_refuse": {"seed": 5, "ground": _G, "view": _P},
    "unshakable_wave": {"seed": 5, "ground": _G, "view": {"yaw": 24, "pitch": 34, "ppb": 40, "center": (0, 0.3, 0)}},
}
