"""Esmagar (`crush`), a reação No ar + terra (ficha em `art/forge/fichas/mago_lote.md`): dois punhos de pedra batem no mob no ar,
um de cada lado, descem com ele e o pregam no chão. É a recompensa do combo Tremor -> Lança.

Um efeito pontual só, no **chão embaixo do mob** (não nos pés dele), frente (+X) = de quem lançou para o mob. Os punhos vêm pelos
lados (±Z), então o Mago vê o mob entre eles. Origem fixa: o mob desce, o efeito não o segue.
- tick 0: os punhos surgem abertos e ficam à vista por 3 ticks; batem no 4 (`CONST["close"]`), com o mob parado a ~1 bloco do chão.
- ticks 4 a 7 (`drop` = 3): descem juntos.
- tick 7 (`land`): pregado. Dano, atordoamento, estrondo, chão que afunda e estoura em volta.
- tick 11 (`burst`): os punhos quebram.
`crush` serve a corpo de até 1,2 de largura; `crush_large` (raio 1,7) ao porte `large`: o `ground_wave` mede em blocos.
Tudo é terra: luz do mundo e cor do chão. Prévia: `python -m forge.melee.skills.crush`.
"""
from __future__ import annotations

import math

import numpy as np
from PIL import Image

from forge.fx.v2 import Fx, cone, disc, ring, smooth, sphere
from forge.sound import Sound

from . import _mage_skills
from .crushing_blow import _Canvas
from .stone_lance import CHIPS, FADE, PUFF, ROCK, STONE, rock_texture

CONST = {
    "close": 4, "drop": 3, "land": 7, "burst": 11, "mark": 60,
    "lift": 1.0,                # altura do mob quando as mãos fecham
    "power": 60,                # % do Poder Mágico a mais
    "stun": 13,                 # 0,5 s no chão: conta da batida dos punhos, e a descida (drop) leva 3
    "radius": 1.0, "radius_large": 1.7,
}
SIZES = {"": 1.0, "_large": 1.7}


def fx():
    return [crush(), crush("_large")]


def _curve(pontos, fim):
    return [[round(t / fim, 4), round(v, 3)] for t, v in pontos]


def _hands(f, k):
    """Dois punhos cerrados, um de cada lado (±Z), com os nós dos dedos virados para o mob. O lado de quem lançou (-X) mostra os
    quatro dedos dobrados e o polegar por cima; o outro, o dorso. O mob fica à vista entre os dois. `k`: tamanho."""
    c = CONST
    fim, bate = c["burst"], c["close"]
    kr = k / f.radius                                             # o raio da malha já vem vezes o raio do efeito; a altura, não
    y = _curve([(0, c["lift"] - 0.1), (bate - 1, c["lift"] + 0.06), (bate, c["lift"]), (bate + 1, c["lift"] - 0.12),
                (bate + 2, c["lift"] * 0.5), (c["land"], -0.16), (fim, -0.2)], fim)
    for lado, s in (("d", 1), ("e", -1)):
        #  parados e abertos por 3 ticks (recuam um pouco), e o golpe num tick só
        z = _curve([(0, s * 1.05), (bate - 2, s * 1.2), (bate - 1, s * 0.95), (bate, -s * 0.05), (bate + 1, 0), (fim, 0)], fim)

        def peca(nome, comp, raio, onde, eixo, faces=5, perfil=None):
            f.mesh(f"{nome}_{lado}", at=(0, fim), essential=True, form="cylinder", segments=faces, rings=6, height=round(comp * k, 3),     # noqa: B023
                   radius=_curve([(0, raio * kr * 0.7), (1, raio * kr), (fim, raio * kr)], fim),
                   profile=perfil or [[0, 0], [0.12, 0.88], [0.5, 1], [0.88, 0.88], [1, 0]], ripple={"amp": 0.05, "lobes": 2, "speed": 0.0},
                   twist=0.15, texture=ROCK, repeat=[faces / 6, max(0.4, round(comp / 1.1, 2))], color=STONE, ground_tint=0.62, depth=True,
                   offset=tuple(round(v * k, 3) for v in (onde[0], onde[1], onde[2] * s)), axis=(eixo[0], eixo[1], eixo[2] * s),            # noqa: B023
                   move={"y": y, "z": z})                                                                                                    # noqa: B023
        #  o dorso, o miolo do punho e o antebraço que sai para fora
        peca("dorso", 1.36, 0.36, (0.16, 0.14, 0.86), (0, 1, 0), 6)
        peca("braco", 1.05, 0.36, (0.02, 0.78, 1.0), (0, -0.1, 1), 6, [[0, 0.8], [0.3, 0.84], [0.62, 1.05], [0.88, 1.2], [1, 0]])
        for i, h in enumerate((0.27, 0.6, 0.93, 1.25)):
            g = (0.165, 0.18, 0.19, 0.18)[i]
            peca(f"dedo{i}", 0.92, g, (0.46, h, 0.5 - 0.03 * (i in (1, 2))), (-1, 0, 0.03))                # dos nós até a dobra, na frente
            peca(f"ponta{i}", 0.62, g * 0.96, (-0.36, h - 0.01, 0.42), (-0.1, -0.03, 1))                   # dobrado para trás, do lado do Mago
        peca("polegar", 0.8, 0.17, (-0.52, 1.36, 0.98), (-0.12, -0.8, -0.5))
    return f


def crush(tag=""):
    c, k = CONST, SIZES[tag]
    r, e = k, c["mark"] - 1
    land, q = c["land"], c["burst"]
    n = 1 + (k - 1) * 0.8                                         # quantidade de terra
    f = Fx("crush" + tag, name="Esmagar" + (" (porte grande)" if tag else ""), radius=r, length=c["mark"])
    _hands(f, 1.0 if not tag else 1.6)
    #  as mãos nascem da terra dos lados e batem uma na outra
    for lado, s in (("d", 1), ("e", -1)):
        f.particle(f"brota_{lado}", at=0, burst=int(12 * n), shape=sphere(0.5 * k), offset=(-0.1, round((c["lift"] + 0.8) * k ** 0.5, 2), round(1.9 * k * s, 2)),
                   life=(7, 12), dir="away", speed=(0.03, 0.12), drag=0.84, size=[[0, 0.2], [1, 0.5]], alpha=FADE, **PUFF)
    f.particle("choque", at=c["close"], burst=int(18 * n), essential=True, shape=ring(0.35 * k), offset=(0.35 * k, c["lift"] + 0.9 * k, 0), life=(7, 12),
               dir="away", speed=(0.1, 0.24), spread=0.05, drag=0.8, size=[[0, 0.15], [1, 0.4]], alpha=FADE, **PUFF)
    f.particle("faisca_pedra", at=c["close"], burst=int(16 * n), shape=sphere(0.4 * k), offset=(0.35 * k, c["lift"] + 0.9 * k, 0), life=(8, 13), dir="away",
               speed=(0.12, 0.28), size=[[0, 0.09], [1, 0.07]], **CHIPS)
    f.particle("cai", at=(c["close"], land - 1), rate=7 * n, shape=disc(0.7 * k), offset=(0, c["lift"], 0), life=(6, 10), dir="up", speed=(0.02, 0.1),
               drag=0.86, size=[[0, 0.14], [1, 0.36]], alpha=FADE, **PUFF)
    #  o chão: afunda no tamanho do corpo e a borda estoura para cima e para fora
    T = lambda t: round((t - land) / (e - land), 4)                                       # noqa: E731
    f.decal("cova", at=(land, e), essential=True, search=2, lift=0.014, subdiv=4, radius=[[0, 0.7], [T(land + 2), 2.0], [1, 2.0]],
            edge={"noise": 0.0, "soft": 0.1},
            passes=[{"texture": "oldstories:crush_pit", "map": "local", "tile": 2.0, "color": "#ffffff",
                     "alpha": smooth([[0, 1.0], [0.6, 0.9], [1, 0]])}])
    sobe = smooth([[0, 0.25], [0.2, 1.0], [0.5, 0.8], [1, 0]])
    lado = 1.0 if not tag else 1.25
    #  o lábio da cova, alto e tombado para fora, e uma segunda fileira mais baixa: degrau, não laje
    f.ground_wave("labio", at=land, essential=True, mode="ring", speed=3.0, start=round(0.75 * r + 0.4, 2), length=round(r + 0.75, 2), search=2,
                  life=12, rise=sobe, height=round(0.56 * lado, 2), edge=1.0, jitter=0.5, tilt=0.5)
    f.ground_wave("borda", at=land + 1, essential=True, mode="ring", speed=3.0, start=round(r + 0.95, 2), length=round(r + 1.45, 2), search=2,
                  life=9, rise=sobe, height=round(0.22 * lado, 2), edge=1.0, jitter=0.9, tilt=0.3)
    alto = [[0, 0.0], [0.2, 0.6], [0.42, 1.0], [0.55, 0.96], [0.75, 0.6], [1, 0.0]]
    f.block_debris("torroes", at=land, burst=int(11 * n), essential=True, pick={"radius": 1.4 * k, "search": 2}, life=(9, 13), size=(0.13, 0.27),
                   radius=[[0, 0.5], [0.4, 1.4], [1, 2.3]], height=[[t, round(1.5 * v, 3)] for t, v in alto], spin=(0, 0), tumble=(0.15, 0.45),
                   alpha=[[0, 1], [0.95, 1], [1, 0]])
    f.particle("anel", at=land, burst=int(40 * n), essential=True, shape=ring(0.6 * k), offset=(0, 0.12, 0), life=(11, 18), dir="out",
               speed=(0.2 * k ** 0.5, 0.42 * k ** 0.5), drag=0.8, size=[[0, 0.22], [1, 0.68]], alpha=FADE, **PUFF)
    f.particle("coluna", at=(land, land + 1), burst=int(13 * n), shape=ring(0.75 * k), offset=(0, 0.15, 0), life=(12, 20), dir="up", speed=(0.08, 0.34),
               spread=0.08, drag=0.86, size=[[0, 0.24], [1, 0.7]], alpha=FADE, **PUFF)
    f.particle("lascas", at=land, burst=int(26 * n), essential=True, shape=ring(0.6 * k), offset=(0, 0.1, 0), life=(10, 17), dir="up", speed=(0.18, 0.42),
               spread=0.45, size=[[0, 0.13], [1, 0.1]], **CHIPS)
    #  as mãos partem: pedaços grandes que rolam para os lados, e o mob fica à vista
    f.particle("parte", at=q, burst=int(34 * n), essential=True, shape=sphere(0.75 * k), offset=(0, 0.65 * k, 0), life=(9, 15), dir="away",
               speed=(0.12, 0.28), size=[[0, 0.19], [0.8, 0.17], [1, 0.12]], **CHIPS)
    f.particle("po_final", at=q, burst=int(12 * n), shape=ring(0.8 * k), offset=(0, 0.3, 0), life=(9, 15), dir="out", speed=(0.08, 0.2), drag=0.84,
               size=[[0, 0.2], [1, 0.55]], alpha=smooth([[0, 0.55], [1, 0]]), **PUFF)
    f.camera_shake("fecha", at=(c["close"], c["close"] + 2), intensity=[[0, 0.6], [1, 0.2]], range=(3, 9), freq=12, roll=0.2)
    f.camera_shake("prega", at=(land, land + 10), intensity=smooth([[0, 2.2], [0.3, 1.0], [0.65, 0.35], [1, 0]]), range=(5, 15), freq=8, roll=0.5)
    #  a pedra fechando é um degrau; o chão é o topo: duas camadas nossas e duas gravações
    f.sound("som_fecha", at=c["close"], sound="oldstories:fx.crush_close", volume=0.85, pitch_var=0.03)
    f.sound("som_fecha_pedra", at=c["close"], sound="minecraft:block.deepslate.place", volume=0.9, pitch=0.55, pitch_var=0.03)
    f.sound("som_prega", at=land, sound="oldstories:fx.crush_slam", volume=1.0, pitch_var=0.03)
    f.sound("som_peso", at=land, sound="oldstories:fx.crush_weight", volume=1.0, pitch_var=0.03)
    f.sound("som_ardosia", at=land, sound="minecraft:block.deepslate.break", volume=1.0, pitch=0.55, pitch_var=0.04)
    f.sound("som_chao", at=land, sound="minecraft:block.rooted_dirt.break", volume=0.9, pitch=0.55, surface="break")
    f.sound("som_parte", at=q, sound="oldstories:fx.crush_break", volume=0.7, pitch=0.85, pitch_var=0.05)
    return f


def skill():
    return _mage_skills.crush(CONST)


def reactions():
    return _mage_skills.crush_reactions()


def sounds():
    return [
        Sound("crush_close", "stone", kind="close", variants=3, gain_db=-5.5, subtitle=("Pedras se fecham", "Stones clamp shut")),
        Sound("crush_slam", "stone", kind="slam", variants=4, gain_db=-2.5, subtitle=("Corpo é esmagado no chão", "Body is crushed into the ground")),
        Sound("crush_break", "stone", kind="crumble", variants=3, gain_db=-9.0, seed=4, subtitle=("Pedra se parte", "Stone breaks apart")),
        Sound("crush_weight", "leap", kind="weight", variants=3, gain_db=-3.5, seed=5, subtitle=("O chão afunda", "The ground caves in")),
    ]


_G = "#7d6a48"
PREVIEW = {f"crush{t}": {"seed": 5, "ground": _G, "view": {"yaw": 24, "pitch": 18, "ppb": round(70 / k), "center": (0, 0.9, 0)}} for t, k in SIZES.items()}


# ================================================================================================== texturas


def pit_texture(seed=8, r=2.0):
    """A cova: o fundo do tamanho do corpo, com parede e beira, e rachaduras que saem dela até a borda."""
    rng = np.random.default_rng(seed)
    c = _Canvas(2 * r)
    a = rng.uniform(0, 6.28)
    for i in range(11):
        a += 2 * math.pi / 11 * rng.uniform(0.6, 1.4)
        fim, ang, d = r * (rng.uniform(0.86, 0.97) if i % 2 else rng.uniform(0.6, 0.75)), a, 0.7
        pts = [(d * math.cos(a), d * math.sin(a))]
        while d < fim:
            d = min(fim, d + rng.uniform(0.18, 0.42))
            ang = a + (ang - a) * 0.6 + rng.uniform(-0.18, 0.18)
            pts.append((d * math.cos(ang), d * math.sin(ang)))
        c.stroke(pts, 0.13 * (1 - np.linspace(0, 1, len(pts))) ** 0.7 + 0.015, 1.2)
    im = np.array(c.image(rng)).astype(float)
    x, y = (c.xx - c.s / 2) / 16, (c.yy - c.s / 2) / 16
    d, ang = np.hypot(x, y), np.arctan2(y, x)
    b = 0.92 + 0.09 * np.sin(3 * ang + 1) + 0.06 * np.sin(7 * ang)
    base, al = np.zeros((c.s, c.s, 3)), np.zeros((c.s, c.s))
    fundo = d < b
    base[fundo], al[fundo] = (44, 31, 21), 0.95
    miolo = fundo & (rng.random(d.shape) < 0.3)
    base[miolo] = (62, 45, 31)
    parede = fundo & (d > b - 0.2)
    base[parede] = np.array([26, 18, 12]) + np.clip(np.sin(ang[parede] + 0.6), 0, 1)[:, None] * np.array([70, 54, 38])
    beira = ~fundo & (d < b + 0.13) & (rng.random(d.shape) > 0.3)
    base[beira], al[beira] = (150, 122, 90), 0.75
    solto = ~fundo & (al == 0) & (d < r) & (rng.random(d.shape) < np.clip(1 - (d - b) / (r - b), 0, 1) * 0.45)
    base[solto], al[solto] = (112, 88, 62), 0.55
    ia = im[..., 3:4] / 255
    rgb = im[..., :3] * ia + base * rng.uniform(0.88, 1.1, d.shape)[..., None] * (1 - ia)
    return Image.fromarray(np.dstack([rgb.clip(0, 255), np.maximum(im[..., 3] / 255, al) * 255]).round().astype(np.uint8), "RGBA")


def textures():
    from .tremor import stone_chip_frames
    return {"stone_chip": stone_chip_frames()}


def world_textures():
    return {"fx/crush_pit": pit_texture(), "fx/stone_lance_rock": rock_texture()}
