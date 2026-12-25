"""Avanço de Muralha (`bulwark_advance`), Guerreiro (ficha em `art/forge/fichas/guerreiro_lote.md`): escudo erguido, passo
pesado, levando o bando; quem fica entre o escudo e uma parede é esmagado.

Madeira, ferro, terra e pedra; nenhuma cor de magia. Frente = +X.
- `bulwark_advance_start` (nos pés, tick 0): planta o pé e ergue o escudo.
- `bulwark_advance_push` (**preso ao jogador**, laço de 5 ticks, do tick `plant` até acabar; o servidor solta): a cunha de poeira na
  largura exata, o passo e o aro raspando.
- `bulwark_advance_furrow` (nos pés, parado no chão, a cada 1 bloco andado): um trecho dos dois sulcos.
- `bulwark_advance_hit` (no peito de quem o escudo encontra).
- `bulwark_advance_press` (**na parede**): origem no ponto da face, na altura do pé do mob, frente = a normal da face (para fora da
  parede, na direção do jogador). A rachadura é uma malha em pé.
- `bulwark_advance_stop` (nos pés): o fim sem parede.
Prévia: `python -m forge.melee.skills.bulwark_advance`.

A face em pé: `mesh` `cylinder` com `segments=3` é um prisma; a face do meio (u de 1/3 a 2/3) é um retângulo vertical a r/2 atrás do
centro, com r·√3 de largura, virado para trás. Só ela tem desenho. `essential` obrigatório: sem ele a qualidade baixa sobe para 6 lados.
"""
from __future__ import annotations

import math

import numpy as np
from PIL import Image

from forge.fx.v2 import Fx, cone, disc, line, ring, smooth, sphere
from forge.sound import Sound

from .crushing_blow import CHIPS, DUST_ALPHA, PUFF, SPARKS, _Canvas

CONST = {
    "plant": 3, "push": 20, "press_freeze": 4, "recover": 8, "width": 2.0, "stride": 5,       # `stride`: ticks por passo
    "distance": [4, 4.5, 5, 5.5, 6], "power": 60, "press": [150, 175, 200, 225, 250], "stun": [20, 25, 30, 35, 40],
    "stamina": [30, 30, 30, 32, 32], "cooldown": [280, 260, 240, 220, 200],
    "gap": 1.1,             # do centro do jogador ao centro do mob levado
    "furrow": 1.0,          # blocos entre um trecho de sulco e o outro
    "crack": 60, "crack_size": 3.0, "crack_y": 1.35,      # diâmetro e altura do centro da rachadura
}
STONE = {**CHIPS, "ground_tint": 0.0, "color": "#a8a39c"}
STONE_DUST = {**PUFF, "ground_tint": 0.0, "color": "#a39d94"}


def _vanilla(f, name, at, sound, volume, pitch, **kw):
    f.sound(name, at=at, sound="minecraft:" + sound, volume=volume, pitch=pitch, pitch_var=0.05, source="player", **kw)


def _step(f, at, volume, pitch):
    for i, tom in enumerate((1.0, 0.8)):                # a sola e o peso, os dois do bloco pisado
        _vanilla(f, f"som_passo_{at}_{i}", at, "block.grass.step", volume, round(pitch * tom, 2), surface="step")


def fx():
    return [start(), push(), furrow(), hit(), press(), stop()]


def start():
    f = Fx("bulwark_advance_start", name="Avanço de Muralha: planta", radius=1.0, length=4)
    f.particle("pe", at=2, burst=20, essential=True, shape=ring(0.35), offset=(0.1, 0.08, 0), life=(8, 13), dir="out", speed=(0.08, 0.2),
               drag=0.84, size=[[0, 0.13], [1, 0.4]], **PUFF)
    _step(f, 2, 1.0, 0.7)
    _vanilla(f, "som_correia", 0, "item.armor.equip_leather", 0.9, 0.7)
    _vanilla(f, "som_ferro", 1, "item.armor.equip_chain", 0.5, 0.7)
    return f


def push():
    n, w = CONST["stride"], CONST["width"]
    f = Fx("bulwark_advance_push", name="Avanço de Muralha: empurra", radius=1.0, length=n + 6, sustain=(0, n), hold=60)
    #  a proa: uma quina de terra revolvida, `width` de largura exata na base, que abre para os lados como água num casco
    cunha = dict(form="cylinder", segments=4, rings=3, offset=(0.35, 0, 0), texture="oldstories:bulwark_wedge", repeat=(1, 1),
                 essential=True, blend="translucent", color="#ffffff", ground_tint=0.8, fade=(0, 0.45))
    f.mesh("proa", at=(0, n - 1), radius=w / 2, height=0.8, alpha=0.9, scroll=(0, 0), **cunha)
    f.mesh("proa_fim", at=(n, n + 5), radius=[[0, w / 2], [1, w / 2 * 1.12]], height=[[0, 0.8], [1, 0.3]],
           alpha=smooth([[0, 0.9], [1, 0]]), **cunha)
    ang = math.degrees(math.atan2(w / 2, w / 2))
    for lado, s in (("e", -1), ("d", 1)):
        f.particle(f"rolo_{lado}", at=(0, n - 1), rate=5, essential=True, shape=line(1.3, yaw=s * (180 - ang)), offset=(0.85, 0.12, s * 0.5),
                   life=(8, 14), dir="away", speed=(0.02, 0.09), spread=0.03, inherit=0.5, drag=0.86,
                   size=[[0, 0.14], [1, 0.42]], **PUFF)
        f.particle(f"torroes_{lado}", at=(0, n - 1), rate=1.2, shape=line(1.2, yaw=s * (180 - ang)), offset=(0.85, 0.1, s * 0.5),
                   life=(8, 13), dir="up", speed=(0.09, 0.2), spread=0.12, inherit=0.8, **CHIPS)
    f.camera_shake("passo", at=(0, 3), intensity=[[0, 0.5], [1, 0]], range=(2, 6), freq=8, roll=0.5)
    _step(f, 0, 1.0, 0.68)
    f.sound("som_aro", at=0, sound="oldstories:fx.bulwark_advance_scrape", volume=0.55, pitch_var=0.07, source="player")
    return f


def furrow():
    end = 59
    f = Fx("bulwark_advance_furrow", name="Avanço de Muralha: sulco", radius=0.75, length=end + 1)
    f.decal("sulco", at=(0, end), essential=True, search=2, lift=0.012, subdiv=4, radius=1.0, edge={"noise": 0.0, "soft": 0.05},
            passes=[{"texture": "oldstories:bulwark_furrow", "map": "forward", "tile": 1.0, "color": "#ffffff",
                     "alpha": smooth([[0, 0.9], [0.6, 0.75], [1, 0]])}])
    f.particle("terra", at=0, burst=5, shape=disc(0.35), offset=(0, 0.08, 0), life=(9, 15), dir="up", speed=(0.02, 0.07), drag=0.88,
               size=[[0, 0.13], [1, 0.36]], **PUFF)
    return f


def hit():
    f = Fx("bulwark_advance_hit", name="Avanço de Muralha: o escudo encontra", radius=0.8, length=5)
    f.particle("faiscas", at=0, burst=12, essential=True, shape=cone(75, 0.12), life=(4, 7), dir="away", speed=(0.1, 0.24), spread=0.05,
               **{**SPARKS, "drag": 0.86})
    f.particle("ar", at=0, burst=10, shape=sphere(0.25), life=(5, 9), dir="away", speed=(0.08, 0.16), drag=0.8, size=[[0, 0.1], [1, 0.3]],
               **{**PUFF, "ground_tint": 0.0, "color": "#efe9de", "alpha": smooth([[0, 0.5], [1, 0]])})
    f.camera_shake("tremor", at=(0, 3), intensity=[[0, 0.8], [1, 0]], range=(2, 6), freq=9, roll=0.3)
    f.sound("som_encontro", at=0, sound="oldstories:fx.bulwark_advance_bump", volume=0.9, pitch_var=0.06, source="player")
    _vanilla(f, "som_madeira", 0, "item.shield.block", 0.5, 0.65)
    return f


def press():
    s, end = CONST["crack_size"], CONST["crack"] - 1
    r = s / math.sqrt(3)
    f = Fx("bulwark_advance_press", name="Avanço de Muralha: a prensa", radius=s / 2, length=CONST["crack"])
    f.mesh("rachadura", at=(0, end), essential=True, form="cylinder", segments=3, rings=1, radius=round(r / (s / 2), 5), height=s,
           offset=(round(r / 2 + 0.03, 4), round(CONST["crack_y"] - s / 2, 3), 0), texture="oldstories:bulwark_crack", blend="translucent", color="#ffffff",
           alpha=smooth([[0, 1], [0.7, 0.95], [1, 0]]))
    #  a pedra cospe para fora, dos dois lados do corpo prensado
    for i, z in enumerate((-0.85, 0.85)):       # rente à parede: na frente do corpo a poeira taparia a prensa e a mira
        f.particle(f"estouro_{i}", at=0, burst=13, essential=True, shape=cone(26, 0.5, yaw=60 if z > 0 else -60), offset=(0.2, 1.1, z),
                   life=(6, 12), dir="away", speed=(0.08, 0.3), spread=0.02, drag=0.82, size=[[0, 0.14], [1, 0.42]],
                   **STONE_DUST)
        f.particle(f"lascas_{i}", at=0, burst=16, essential=True, shape=cone(32, 0.2, yaw=52 if z > 0 else -52), offset=(0.12, 1.3, z),
                   life=(9, 17), dir="away", speed=(0.12, 0.26), spread=0.03,
                   **{**STONE, "size": [[0, 0.11], [1, 0.09]]})
    #  e a poeira continua caindo da parede
    for i, (y, z, w) in enumerate(((2.1, -0.35, 0.9), (1.7, 0.5, 1.0), (1.25, -0.75, 0.6))):
        f.particle(f"cai_{i}", at=(1, 26), rate=[[0, 1.6], [1, 0.15]], shape=line(w, yaw=90), offset=(0.08, y, z), life=(10, 18),
                   dir="down", speed=(0.01, 0.05), size=[[0, 0.07], [1, 0.2]],
                   **{**STONE_DUST, "gravity": 0.006, "alpha": smooth([[0, 0], [0.15, 0.7], [1, 0]])})
        f.particle(f"pedrisco_{i}", at=(1, 18), rate=[[0, 0.8], [1, 0]], shape=line(w, yaw=90), offset=(0.1, y, z), life=(12, 20),
                   dir="down", speed=(0.0, 0.03), **{**STONE, "size": [[0, 0.055], [1, 0.05]]})
    f.camera_shake("tremor", at=(0, 9), intensity=smooth([[0, 2.6], [0.35, 1.1], [1, 0]]), range=(4, 12), freq=8, roll=0.5)
    f.sound("som_prensa", at=0, sound="oldstories:fx.bulwark_advance_press", volume=1.0, pitch_var=0.04, source="player")
    _vanilla(f, "som_peso", 0, "item.mace.smash_ground_heavy", 0.7, 0.65)
    _vanilla(f, "som_pedra", 0, "block.deepslate.break", 1.0, 0.6)
    _vanilla(f, "som_escudo", 0, "item.shield.block", 0.6, 0.6)
    _vanilla(f, "som_resto", 6, "block.gravel.break", 0.4, 0.8)
    return f


def stop():
    w = CONST["width"]
    f = Fx("bulwark_advance_stop", name="Avanço de Muralha: fim", radius=1.0, length=5)
    f.particle("passa", at=0, burst=30, essential=True, shape=line(w - 0.2, yaw=90), offset=(0.95, 0.18, 0), life=(9, 16), dir="forward",
               speed=(0.08, 0.34), drag=0.84, size=[[0, 0.16], [1, 0.52]], **PUFF)
    f.particle("torroes", at=0, burst=10, shape=line(w - 0.2, yaw=90), offset=(0.95, 0.12, 0), life=(9, 15), dir="up", speed=(0.1, 0.2),
               spread=0.2, **CHIPS)
    f.camera_shake("tremor", at=(0, 3), intensity=[[0, 0.7], [1, 0]], range=(2, 6), freq=8, roll=0.3)
    _step(f, 0, 1.0, 0.7)
    _vanilla(f, "som_correia", 1, "item.armor.equip_leather", 0.7, 0.8)
    return f


def skill():
    from . import _warrior_skills as w
    return w.bulwark_advance(CONST)


def sounds():
    k = {"variants": 4, "gain_db": -6.0}
    return [
        Sound("bulwark_advance_scrape", "shield", kind="scrape", subtitle=("Escudo raspa", "Shield scrapes"), **k),
        Sound("bulwark_advance_bump", "shield", kind="bump", subtitle=("Escudo empurra", "Shield shoves"), **k),
        Sound("bulwark_advance_press", "shield", kind="press", subtitle=("Esmagado na parede", "Crushed against the wall"),
              variants=4, gain_db=-4.0),
    ]


# ================================================================================================== texturas


def wedge_texture(seed=6):
    """Terra revolvida nas duas faces da frente (u perto de 0 e de 1); as de trás, vazias. Moitas cheias embaixo, rasgadas em cima."""
    rng, w, h = np.random.default_rng(seed), 96, 14
    y, x = np.mgrid[0:h, 0:w] + 0.5
    a = np.zeros((h, w))
    for _ in range(60):
        cx, cy, r = rng.uniform(-22, 22) % w, h - rng.exponential(2.6), rng.uniform(1.6, 4.2)
        dx = np.abs(x - cx)
        a = np.maximum(a, np.clip(1.2 - np.hypot(np.minimum(dx, w - dx), (y - cy) * 1.1) / r, 0, 1) * rng.uniform(0.5, 1.0))
    u = np.minimum(x, w - x)
    a = np.round(a * np.clip((25 - u) / 5, 0, 1) * 5) / 5
    tone = 205 + 45 * a[..., None] + rng.uniform(-26, 10, (h, w, 1))
    return Image.fromarray(np.dstack([np.clip(tone * np.array([1.0, 0.95, 0.88]), 0, 255), a * 240]).round().astype(np.uint8), "RGBA")


def furrow_texture(s=24, seed=9):
    """Um trecho de 1 bloco dos dois sulcos (o quadrado tem 1,5): fundo escuro e a terra empurrada para fora, com as pontas gastas
    para emendar com o próximo."""
    rng = np.random.default_rng(seed)
    v, u = ((np.mgrid[0:s, 0:s] + 0.5) / s - 0.5) * 1.5
    rgb, a = np.zeros((s, s, 3)), np.zeros((s, s))
    for c in (-0.2, 0.2):
        d = np.abs(v - c - 0.025 * np.sin(u * 9 + c * 20))
        fora = (np.sign(c) * (v - c) > 0)
        lip = (d < 0.17) & fora & (rng.random((s, s)) < 0.7)
        rgb[lip], a[lip] = (134, 108, 78), 0.7
        fundo = d < 0.085
        rgb[fundo], a[fundo] = (44, 32, 23), 0.9
    a *= (np.abs(u) < 0.5 + rng.uniform(-0.03, 0.06, (s, 1)))
    rgb *= rng.uniform(0.85, 1.12, (s, s, 1))
    return Image.fromarray(np.dstack([np.clip(rgb, 0, 255), a * 255]).round().astype(np.uint8), "RGBA")


def crack_face(seed=15):
    """A estrela na parede: o miolo afundado do corpo e raios desiguais aos trancos. Escuro de pedra, quina clara."""
    rng, s = np.random.default_rng(seed), CONST["crack_size"]
    c = _Canvas(s)
    a, k = rng.uniform(0, 6.28), 10
    for i in range(k):
        a += 2 * math.pi / k * rng.uniform(0.55, 1.45)
        end = s / 2 * (rng.uniform(0.82, 0.97) if i % 2 == 0 else rng.uniform(0.42, 0.66))
        ang, d, pts = a, 0.12, [(0.12 * math.cos(a), 0.12 * math.sin(a))]
        while d < end:
            d = min(end, d + rng.uniform(0.14, 0.34))
            ang = a + (ang - a) * 0.5 + rng.uniform(-0.24, 0.24)
            pts.append((d * math.cos(ang), d * math.sin(ang)))
        c.stroke(pts, 0.14 * (1 - np.linspace(0, 1, len(pts))) ** 0.7 + 0.02, 0.95)
        if len(pts) > 3 and rng.random() < 0.75:
            x, z = pts[len(pts) // 2]
            b = a + rng.choice([-1, 1]) * rng.uniform(0.6, 1.0)
            L = rng.uniform(0.2, 0.42)
            c.stroke([(x, z), (x + L * math.cos(b), z + L * math.sin(b))], [0.045, 0.0], 0.6)
    for _ in range(6):                                                  # placas soltas em volta do miolo
        b, d = rng.uniform(0, 6.28), rng.uniform(0.18, 0.42)
        t = b + rng.uniform(1.0, 2.0)
        x, z = d * math.cos(b), d * math.sin(b)
        c.stroke([(x, z), (x + 0.28 * math.cos(t), z + 0.28 * math.sin(t))], [0.06, 0.02], 0.8)
    rgb, al = np.zeros((c.s, c.s, 3)), np.zeros((c.s, c.s))
    for level, cor, alfa in ((1, (214, 210, 203), 0.95), (2, (66, 63, 62), 0.95), (3, (24, 22, 23), 1.0)):
        m = c.depth == level
        rgb[m], al[m] = cor, alfa
    al[(c.depth == 1) & (rng.random(al.shape) < 0.25)] = 0
    rgb *= rng.uniform(0.9, 1.08, (c.s, c.s, 1))
    return np.dstack([np.clip(rgb, 0, 255), al * 255]).round().astype(np.uint8)


def crack_texture():
    """A face do meio do prisma de 3 lados; as outras duas ficam vazias."""
    face = crack_face()
    vazio = np.zeros_like(face)
    return Image.fromarray(np.hstack([vazio, face, vazio]), "RGBA")


def world_textures():
    return {"fx/bulwark_wedge": wedge_texture(), "fx/bulwark_furrow": furrow_texture(), "fx/bulwark_crack": crack_texture()}


_G = "#7d6a48"
_V = {"yaw": 24, "pitch": 22, "ppb": 70, "center": (0.4, 0.5, 0.0)}
PREVIEW = {
    "bulwark_advance_start": {"seed": 5, "ground": _G, "view": _V},
    "bulwark_advance_push": {"seed": 5, "ground": _G, "view": {**_V, "ppb": 56},
                             "motion": {"start": (-2, 0, 0), "velocity": (0.2, 0, 0), "ticks": 60}},
    "bulwark_advance_furrow": {"seed": 5, "ground": _G, "view": {**_V, "pitch": 45}},
    "bulwark_advance_hit": {"seed": 5, "ground": _G, "view": {**_V, "center": (0, 0.2, 0)}},
    "bulwark_advance_press": {"seed": 5, "ground": _G, "view": {**_V, "yaw": 60}},
    "bulwark_advance_stop": {"seed": 5, "ground": _G, "view": _V},
}
