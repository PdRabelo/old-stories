"""Salto Esmagador (`crushing_leap`), Guerreiro (ficha em `art/forge/fichas/guerreiro_lote.md`): salta até o ponto marcado e
cai com a arma. O Golpe Esmagador da maça é um anel que sai do pé; aqui algo **cai de cima**: a sombra cresce no alvo, tudo
cala, e o chão quebra debaixo da arma. Pulo curto e seco: não pode chamar mais atenção que o Arrastão.

Aço, poeira e pedra; nenhuma cor de magia. Frente = +X. O corpo e a trava estão em `melee/golpes/leap.py`.
- `crushing_leap_mark` (no ponto marcado, tick 0): o círculo no raio exato e a sombra. Dura até o impacto.
- `crushing_leap_jump` (nos pés, tick `crouch`): os dois pés empurram o chão.
- `crushing_leap_air` (preso ao jogador, do tick `crouch` ao `impact`): poeira que ele arranca, vento, riscos na queda.
- `crushing_leap_impact` (no ponto da queda, tick `impact`): raio 2,5. `_r2` 2,6, `_wide` 2,75 (rank 3), `_r4` 2,9, `_max` 3.
- `crushing_leap_hit` (no peito de cada mob atingido).
Prévia com o jogador: `python -m forge.melee.skills.crushing_leap`.
"""
from __future__ import annotations

import math

import numpy as np
from PIL import Image

from forge.fx.v2 import Fx, cone, disc, ring, smooth, sphere
from forge.sound import Sound

from .crushing_blow import CHIPS, PUFF, SPARKS, _Canvas, _ground, _stop_at, _vanilla, _walk  # noqa: F401

CONST = {
    "crouch": 3,            # agacha 0–3; no tick 4 já está no ar
    "impact": 16, "freeze": 4, "free": 29,
    "distance": 4.0, "radius": 2.5, "push": 1.5, "down": 10,       # rank 1
    #  por tick, 0 a 16: altura dos pés (blocos) e fração do caminho até o alvo. Sobe em 6, segura 2 no alto, cai em 6.
    "height": [0, 0, 0, 0, 0.62, 1.10, 1.47, 1.73, 1.90, 1.98, 2.00, 1.95, 1.78, 1.47, 1.04, 0.54, 0],
    "path": [0, 0, 0, 0, 0.09, 0.18, 0.28, 0.38, 0.48, 0.58, 0.67, 0.75, 0.82, 0.885, 0.94, 0.98, 1.0],
    "mark": 30,             # a rachadura no chão (1,5 s)
    #  por rank
    "distances": [4, 4.25, 4.5, 4.75, 5], "radii": [2.5, 2.6, 2.75, 2.9, 3], "heavy": [1.5, 1.7, 1.9, 2.1, 2.3],
    "stamina": [35, 35, 37, 37, 40], "cooldown": [360, 340, 320, 300, 280], "again": 60,
}
FALL = 11                   # o tick em que a queda começa
SIZES = dict(zip(("", "_r2", "_wide", "_r4", "_max"), CONST["radii"]))      # um impacto por rank


def fx():
    return [mark(), jump(), air()] + [impact(s) for s in SIZES] + [hit()]


def mark():
    """O círculo: a borda exata (`essential`), o chão que escurece e a sombra do corpo, que cresce com a chegada."""
    n, r = CONST["impact"], CONST["radius"]
    f = Fx("crushing_leap_mark", name="Salto Esmagador: alvo", radius=r, length=n)
    f.decal("circulo", at=(0, n - 1), essential=True, search=3, lift=0.02, subdiv=2, radius=1.0,
            edge={"noise": 0.0, "soft": 0.02},
            passes=[{"texture": "oldstories:leap_shade", "map": "local", "tile": 1.0, "color": "#ffffff",
                     "alpha": [[0, 0.06], [0.6, 0.18], [0.78, 0.28], [1, 0.6]]},
                    {"texture": "oldstories:leap_ring", "map": "local", "tile": 1.0, "color": "#ffffff",
                     "alpha": [[0, 0.5], [0.75, 0.6], [1, 0.8]]}])
    f.decal("sombra", at=(3, n - 1), essential=True, search=3, lift=0.026, subdiv=4,
            radius=[[0, 0.1], [0.65, 0.17], [1, 0.32]], edge={"noise": 0.05, "scale": 0.8, "soft": 0.35},
            passes=[{"texture": "oldstories:leap_flat", "map": "world", "tile": 1.0, "color": "#0c0a08",
                     "alpha": [[0, 0.0], [0.2, 0.3], [0.72, 0.5], [1, 0.85]]}])
    #  o ar que ele empurra na frente: a poeira foge do ponto antes de ele chegar
    f.particle("foge", at=(n - 3, n - 1), rate=[[0, 2], [1, 7]], shape=ring(0.6), offset=(0, 0.06, 0), life=(5, 9), dir="out",
               speed=(0.1, 0.22), drag=0.84, size=[[0, 0.07], [1, 0.2]], **PUFF)
    return f


def jump():
    f = Fx("crushing_leap_jump", name="Salto Esmagador: arranque", radius=1.0, length=6)
    f.particle("coice", at=0, burst=16, essential=True, shape=ring(0.3), offset=(0, 0.08, 0), life=(7, 12), dir="out",
               speed=(0.08, 0.22), drag=0.84, size=[[0, 0.13], [1, 0.38]], **PUFF)
    f.particle("torroes", at=0, burst=7, shape=disc(0.35), offset=(-0.1, 0.08, 0), life=(7, 11), dir="up", speed=(0.1, 0.2),
               spread=0.35, **CHIPS)
    f.camera_shake("tremor", at=(0, 3), intensity=[[0, 0.5], [1, 0]], range=(2, 6), freq=9, roll=0.2)
    f.sound("som_arranque", at=0, sound="oldstories:fx.crushing_leap_jump", volume=0.6, pitch_var=0.05, source="player")
    _ground(f, "som_chao", 0, 0.6, 0.85)
    return f


def air():
    """Preso ao jogador. O tick 0 deste efeito é o `crouch` da skill. Pouca coisa: o pulo é de 2 blocos."""
    n, q = CONST["impact"] - CONST["crouch"], FALL - CONST["crouch"]
    f = Fx("crushing_leap_air", name="Salto Esmagador: no ar", radius=1.0, length=n)
    f.particle("rasto", at=(1, 4), rate=[[0, 4], [1, 1]], along_path=True, essential=True, shape=sphere(0.14), offset=(0, 0.1, 0),
               life=(7, 11), dir="down", speed=(0.005, 0.03), spread=0.02, drag=0.9, size=[[0, 0.11], [1, 0.28]], **PUFF)
    for lado, z, y in (("e", -0.4, 1.0), ("d", 0.4, 1.2)):
        f.ribbon(f"risco_{lado}", at=(q + 2, n - 1), age=2.0, max_length=1.4, min_step=0.05, offset=(-0.15, y, z),
                 width=smooth([[0, 0.02], [0.3, 0.05], [1, 0.0]]), color="#f1ece2", alpha=smooth([[0, 0.1], [0.25, 0.4], [1, 0]]),
                 texture="oldstories:thrust_streak", uv_length=2.0)
    f.sound("som_vento", at=1, sound="oldstories:fx.crushing_leap_rise", volume=0.4, pitch_var=0.03, source="player")
    f.sound("som_queda", at=q + 1, sound="oldstories:fx.crushing_leap_fall", volume=0.6, pitch_var=0.03, source="player")
    return f


def impact(tag=""):
    """A arma entra no chão: ele quebra debaixo dela e a poeira corre baixa até o raio exato. O chão não levanta."""
    r, e = SIZES[tag], CONST["mark"] - 1
    k = (r / CONST["radius"]) ** 2                           # a área cresce: a mesma densidade de poeira
    f = Fx("crushing_leap_impact" + tag, name="Salto Esmagador: impacto" + (f" (raio {r:g})" if tag else ""), radius=r,
           length=CONST["mark"])
    f.decal("cratera", at=(0, e), essential=True, search=2, lift=0.014, subdiv=2, radius=[[0, 0.6], [round(1 / e, 4), 1], [1, 1]],
            edge={"noise": 0.0, "soft": 0.1},
            passes=[{"texture": "oldstories:leap_crater", "map": "local", "tile": 1.0, "color": "#ffffff",
                     "alpha": smooth([[0, 1.0], [0.5, 0.85], [1, 0]])}])
    alto = [[0, 0.0], [0.2, 0.62], [0.42, 1.0], [0.55, 0.96], [0.75, 0.6], [1, 0.0]]
    f.block_debris("torroes", at=0, burst=round(6 * k), essential=True, pick={"radius": 1.0, "search": 2}, life=(6, 9),
                   size=(0.08, 0.16), radius=[[0, 0.4], [0.4, 0.68], [1, 0.85]], height=[[t, round(0.7 * v, 3)] for t, v in alto],
                   spin=(0, 0), tumble=(0.12, 0.4), alpha=[[0, 1], [0.95, 1], [1, 0]])
    #  quem mostra o raio: um sopro rente ao chão que para na borda
    v = _stop_at(r - 0.75, 0.74)
    f.particle("sopro", at=0, burst=int(36 * k), essential=True, shape=ring(0.5), offset=(0, 0.1, 0), life=(8, 12), dir="out",
               speed=(v * 0.8, v * 1.0), drag=0.74, size=[[0, 0.15], [1, 0.42]], **PUFF)
    rng = np.random.default_rng(9)
    for i in range(5):                                       # poeira baixa em volta do golpe, em tufos desiguais
        a, forca = 360 * i / 5 + float(rng.uniform(-24, 24)), float(rng.uniform(0.6, 1.25))
        x, z = 0.85 * math.cos(math.radians(a)), 0.85 * math.sin(math.radians(a))
        f.particle(f"tufo_{i}", at=i % 2, burst=4, essential=True, shape=disc(0.35), offset=(round(x, 2), 0.12, round(z, 2)),
                   life=(8, 13), dir="up", speed=(round(0.03 * forca, 3), round(0.11 * forca, 3)), spread=0.05, drag=0.87,
                   size=[[0, 0.16], [1, round(0.46 * forca ** 0.5, 2)]], **PUFF)
    f.particle("lascas", at=0, burst=13, shape=ring(0.5), offset=(0, 0.08, 0), life=(7, 11), dir="up", speed=(0.1, 0.22),
               spread=0.4, **CHIPS)
    f.particle("faiscas", at=0, burst=9, shape=cone(70, 0.1), offset=(0.95, 0.12, 0), life=(4, 7), dir="away", speed=(0.1, 0.24),
               spread=0.08, drag=0.88, **SPARKS)
    f.camera_shake("tremor", at=(0, 6), intensity=smooth([[0, 1.5], [0.4, 0.6], [1, 0]]), range=(4, 10), freq=9, roll=0.4)
    f.sound("som_estrondo", at=0, sound="oldstories:fx.crushing_leap_crush", volume=0.72, pitch_var=0.04, source="player")
    f.sound("som_peso", at=0, sound="oldstories:fx.crushing_leap_weight", volume=0.7, pitch_var=0.03, source="player")
    _vanilla(f, "som_pedra", 0, "block.deepslate.break", 0.42, 0.75)
    _ground(f, "som_chao", 0, 0.48, 0.7)
    return f


def hit():
    f = Fx("crushing_leap_hit", name="Salto Esmagador: acerto", radius=0.8, length=8)
    f.particle("terra", at=0, burst=8, essential=True, shape=sphere(0.3), life=(7, 12), dir="away", speed=(0.1, 0.24), drag=0.84,
               size=[[0, 0.14], [1, 0.42]], **PUFF)
    f.particle("pedras", at=0, burst=4, shape=cone(60, 0.2), life=(8, 13), dir="up", speed=(0.1, 0.24), spread=0.12, **CHIPS)
    _vanilla(f, "som_corpo", 0, "entity.player.attack.knockback", 0.6, 0.75)
    return f


def skill():
    from . import _warrior_skills as w
    return w.crushing_leap(CONST)


def sounds():
    k = {"variants": 3}
    return [
        Sound("crushing_leap_jump", "leap", kind="jump", gain_db=-9.0, subtitle=("Guerreiro salta", "Warrior leaps"), **k),
        Sound("crushing_leap_rise", "leap", kind="rise", gain_db=-12.0, subtitle=("Vento sobe", "Wind rises"), **k),
        Sound("crushing_leap_fall", "leap", kind="fall", gain_db=-10.0, subtitle=("Guerreiro despenca", "Warrior plummets"), **k),
        Sound("crushing_leap_crush", "leap", kind="crush", variants=4, gain_db=-8.0,
              subtitle=("Chão é esmagado", "Ground is crushed")),
        Sound("crushing_leap_weight", "leap", kind="weight", variants=4, gain_db=-8.0, subtitle=("O chão geme", "The ground groans")),
    ]


# ================================================================================================== texturas


def _polar(s):
    y, x = (np.mgrid[0:s, 0:s] + 0.5) / s * 2 - 1
    return np.hypot(x, y), np.arctan2(y, x)


def _wob(ang, rng, terms=5, amp=0.03):
    return sum(rng.uniform(0.4, 1) * np.sin(ang * n + rng.uniform(0, 6.28)) for n in range(2, 2 + terms)) * amp / terms


def ring_texture(s=128, seed=3):
    """O círculo: um sulco escuro no raio exato, riscado à mão (grossura desigual), com a terra clara virada para dentro."""
    rng = np.random.default_rng(seed)
    d, a = _polar(s)
    d = d * CONST["radius"]                                  # em blocos
    r = CONST["radius"]
    larg = 0.1 + _wob(a, rng, 9, 0.1)
    rgb, al = np.zeros((s, s, 3)), np.zeros((s, s))
    lip = (d > r - larg - 0.09) & (d <= r - larg)
    rgb[lip], al[lip] = (196, 172, 128), 0.6
    al[lip & (rng.random((s, s)) < 0.3)] = 0
    sulco = (d > r - larg) & (d <= r)
    rgb[sulco], al[sulco] = (26, 17, 11), 0.95
    return Image.fromarray(np.dstack([rgb * rng.uniform(0.9, 1.1, (s, s, 1)), al * 255]).clip(0, 255).round().astype(np.uint8), "RGBA")


def shade_texture(s=64):
    """O chão que escurece: mais forte na borda e no miolo, em degraus de pixel."""
    d, _ = _polar(s)
    a = np.where(d < 1, 0.34 + 0.22 * np.clip((d - 0.6) / 0.4, 0, 1) + 0.24 * np.clip(1 - d / 0.45, 0, 1), 0)
    return Image.fromarray(np.dstack([np.full((s, s, 3), (18, 12, 8)), np.round(a * 12) / 12 * 255]).round().astype(np.uint8), "RGBA")


def crater_texture(seed=14):
    """A cratera: o miolo afundado e moído, e poucas rachaduras curtas e desiguais: tudo debaixo do golpe."""
    rng, r = np.random.default_rng(seed), CONST["radius"]
    c = _Canvas(2 * r)
    a = rng.uniform(0, 6.28)
    pontas = []
    for i in range(7):
        a += 2 * math.pi / 7 * rng.uniform(0.55, 1.45)
        fim = r * (rng.uniform(0.5, 0.68) if i % 3 else rng.uniform(0.34, 0.46))
        ang, d, pts = a, 0.3, [(0.3 * math.cos(a), 0.3 * math.sin(a))]
        while d < fim:
            d = min(fim, d + rng.uniform(0.16, 0.4))
            ang = a + (ang - a) * 0.6 + rng.uniform(-0.15, 0.15)
            pts.append((d * math.cos(ang), d * math.sin(ang)))
        c.stroke(pts, 0.12 * (1 - np.linspace(0, 1, len(pts))) ** 0.7 + 0.015, 1.3)
        pontas.append(pts)
    for p, q in zip(pontas, pontas[1:] + pontas[:1]):        # as placas: um raio liga no outro, em alturas diferentes
        for alvo in rng.choice([0.85, 1.1, 1.35], 1):
            if rng.random() < 0.65:
                continue
            u = min(p, key=lambda v: abs(math.hypot(*v) - alvo))
            v = min(q, key=lambda w: abs(math.hypot(*w) - alvo * rng.uniform(0.85, 1.15)))
            meio = ((u[0] + v[0]) / 2 * rng.uniform(0.9, 1.08), (u[1] + v[1]) / 2 * rng.uniform(0.9, 1.08))
            c.stroke([u, meio, v], [0.06, 0.05, 0.02], 0.9)
    im = np.array(c.image(rng)).astype(float)
    #  o fundo: escuro no meio, uma parede em sombra e a beira clara, com contorno rasgado
    d = np.hypot(c.xx - c.s / 2, c.yy - c.s / 2) / 16
    ang = np.arctan2(c.yy - c.s / 2, c.xx - c.s / 2)
    b = 0.62 + _wob(ang, rng, 9, 0.4)
    base, al = np.zeros((c.s, c.s, 3)), np.zeros((c.s, c.s))
    luz = np.sin(ang + 0.6)                                  # a parede do lado da luz fica em sombra
    fundo = d < b
    base[fundo], al[fundo] = (40, 28, 19), 0.92
    parede = (d >= b - 0.16) & (d < b)
    base[parede] = (np.array([30, 21, 14]) + np.clip(luz[parede], 0, 1)[:, None] * np.array([70, 54, 38]))
    al[parede] = 0.95
    beira = (d >= b) & (d < b + 0.14) & (rng.random(d.shape) > 0.35)
    base[beira], al[beira] = (150, 122, 90), 0.7
    solo = (d >= b) & (d < r) & (al == 0)                    # terra revolvida até a borda, falhando para fora
    chance = np.clip(1 - (d - b) / (0.6 * r - b), 0, 1) * 0.45
    solto = solo & (rng.random(d.shape) < chance)
    base[solto], al[solto] = (112, 88, 62), 0.55
    ia = im[..., 3:4] / 255
    rgb = im[..., :3] * ia + base * rng.uniform(0.86, 1.12, d.shape)[..., None] * (1 - ia)
    a_ = np.maximum(im[..., 3] / 255, al)
    return Image.fromarray(np.dstack([rgb.clip(0, 255), a_ * 255]).round().astype(np.uint8), "RGBA")


def world_textures():
    return {"fx/leap_ring": ring_texture(), "fx/leap_shade": shade_texture(), "fx/leap_crater": crater_texture(),
            "fx/leap_flat": Image.new("RGBA", (16, 16), (255, 255, 255, 255))}


_G = "#7d6a48"
_V = {"yaw": 24, "pitch": 34, "ppb": 62, "center": (0, 0.3, 0)}
PREVIEW = {
    "crushing_leap_mark": {"seed": 5, "ground": _G, "view": _V},
    "crushing_leap_jump": {"seed": 5, "ground": _G, "view": {"yaw": 24, "pitch": 20, "ppb": 60, "center": (0, 0.3, 0)}},
    "crushing_leap_air": {"seed": 5, "ground": _G, "view": {"yaw": 24, "pitch": 16, "ppb": 40, "center": (2, 1.0, 0)},
                          "motion": {"ticks": CONST["impact"] - CONST["crouch"],
                                     "path": [(CONST["distance"] * p, h, 0) for p, h in
                                              zip(CONST["path"][CONST["crouch"]:], CONST["height"][CONST["crouch"]:])]}},
    **{f"crushing_leap_impact{t}": {"seed": 5, "ground": _G, "view": {**_V, "ppb": round(155 / r)}} for t, r in SIZES.items()},
    "crushing_leap_hit": {"seed": 5, "ground": _G, "view": {"yaw": 24, "pitch": 20, "ppb": 70, "center": (0, 0.3, 0)}},
}
