"""Lança de Pedra (`stone_lance`), refeita com carga (ficha em `art/forge/fichas/mago_lote.md`): pedras saem do chão e montam a
lança acima do ombro direito, peça a peça; solta, ela voa como um modelo de pedra que gira e aponta para onde vai, e crava no
ângulo do voo e esfarela.

Tudo é terra: luz do mundo, cor do chão do lugar (`ground_tint`), nada somado. A lança são cinco malhas facetadas (`PIECES`, do
cabo à ponta) sobre o mesmo eixo, com `aim`: apontam para o olhar de quem carrega, para a velocidade do projétil ou para a
direção do golpe. Efeitos (frente = +X):
- `stone_lance_charge` (preso ao Mago, no primeiro tick da carga): escrito para 20 ticks (`CONST["charge_ref"]`). O Java toca com o
  relógio vezes `20 / ticks da carga` (o `timeScale` do `FxInstance`, que hoje só desacelera). Solto no meio: `stop()`.
- `stone_lance_hold` (preso ao Mago, no tick em que enche): o estalo de poeira e a lança travada, em laço até soltar (`stop()`).
- `stone_lance_throw` (pontual, nos pés do Mago, ao soltar): o coice.
- `stone_lance_flight` (preso ao projétil): raio = `flight_scale` pela carga. `muzzle` põe o projétil onde a lança já estava.
- `stone_lance_pierce` (pontual, em quem ela atravessa, direção = voo).
- `stone_lance_impact` (pontual, no bloco; lascas pelo ricochete, `aim` = o voo): cravada, racha o chão, esfarela da cauda à ponta.
- `stone_lance_body` (preso ao mob em que ela para): cravada nele, mais curta, sem rachar o chão.
Prévia inteira: `python -m forge.melee.skills.stone_lance`.
"""
from __future__ import annotations

import math

import numpy as np
from PIL import Image

from forge.fx.v2 import Fx, cone, disc, ring, smooth, sphere
from forge.sound import Sound

CONST = {
    # --- a carga
    "charge_ref": 20,                       # os ticks em que `stone_lance_charge` foi escrito
    "charge": [20, 19, 18, 17, 16],         # por rank, antes da velocidade de conjuração
    "charge_min": 5,                        # toque rápido: 0,25 s
    "hold_max": 60,                         # cheia, segura por mais 3 s e sai sozinha
    "power_min": 0.4,                       # dano com o toque rápido (fração do cheio); cresce por igual
    "range": 10.0, "range_min": 6.0,        # alcance (blocos) cheio e no toque rápido
    "flight_scale": [0.55, 1.0],            # raio do efeito de voo, pierce, impacto e body: do toque rápido ao cheio
    "power": [110, 120, 130, 133, 140], "mana": [14, 15, 16, 17, 18], "cooldown": [80, 80, 70, 70, 70],
    "pierce": [1, 1, 2, 2, 2],
    "crack_ticks": 100,                     # Rachado (rank 5, carga cheia)
    # --- a lança
    "speed": 1.3,                           # blocos/tick
    "life": 40,
    "eye": 1.62,
    "shoulder": (0.05, 2.12, 0.62),         # o meio da lança durante a carga: (frente, cima, direita) a partir dos pés
    "lance": 2.2,                           # comprimento
    "ahead": 0.45,                          # em voo a ponta passa isto do projétil: é o que entra no alvo
    # --- o que fica
    "stuck": 26,                            # cravada inteira; esfarela até o 36
    "crack_life": 60,
    "preview_ticks": 6,
}
#  de onde o projétil sai, a partir do olho (frente, baixo, direita): onde a lança carregada já está
CONST["muzzle"] = (round(CONST["shoulder"][0] + CONST["lance"] / 2 - CONST["ahead"], 3),
                   round(CONST["eye"] - CONST["shoulder"][1], 3), CONST["shoulder"][2])

DUST = "oldstories:dust_puff"
CHIP = "oldstories:stone_chip"
CRACKS = "oldstories:stone_lance_cracks"
ROCK = "oldstories:stone_lance_rock"

STONE = "#fbf4ea"
TINT = 0.62                     # quanto da cor do chão a pedra pega
PUFF = dict(sprite=DUST, frames="random", collide=True, size_var=0.35, color="#ffffff", ground_tint=0.85)
CHIPS = dict(sprite=CHIP, frames="random", gravity=0.045, drag=0.96, collide=True, size_var=0.45, color="#ffffff",
             ground_tint=1.0, alpha=[[0, 1], [0.85, 1], [1, 0]])
FADE = smooth([[0, 0.85], [0.45, 0.6], [1, 0]])

#  as peças, do cabo à ponta: (nome, começo e comprimento no eixo, raio, perfil, faces, torção, tick em que sai do chão, tick em que
#  encaixa, de onde sai (frente, direita))
PIECES = (
    ("cabo", 0.00, 0.52, 0.105, [[0, 0], [0.17, 0.8], [0.5, 1], [0.84, 0.9], [1, 0]], 5, 0.5, 14, 19, (-0.95, 0.95)),
    ("cauda", 0.31, 0.64, 0.155, [[0, 0], [0.17, 1], [0.5, 0.94], [0.84, 0.76], [1, 0]], 5, -0.4, 11, 16, (-0.25, 1.5)),
    ("corpo", 0.68, 0.64, 0.198, [[0, 0], [0.17, 1], [0.5, 0.96], [0.84, 0.8], [1, 0]], 6, 0.4, 7, 12, (0.55, 1.6)),
    ("colo", 1.06, 0.58, 0.235, [[0, 0], [0.17, 1], [0.5, 0.9], [0.84, 0.68], [1, 0]], 6, -0.5, 4, 9, (1.15, 1.15)),
    ("ponta", 1.36, 0.84, 0.205, [[0, 0], [0.17, 1], [0.34, 0.84], [0.67, 0.44], [1, 0]], 5, 0.3, 0, 5, (1.3, 0.6)),
)


# ================================================================================================== efeitos


def fx():
    return [charge(), hold(), throw(), flight(), pierce(), impact(), body()]


def _piece(f, p, at, base, along=None, **kw):
    """Uma peça da lança. `base`: onde o cabo fica no eixo, a partir da origem; `along`: curva no lugar do valor fixo."""
    nome, ini, comp, r, perfil, faces, torce = p[:7]
    f.mesh(nome, at=at, essential=True, form="cylinder", segments=faces, rings=6, height=comp, profile=perfil, twist=torce,
           ripple={"amp": 0.08, "lobes": 2, "speed": 0.0}, texture=ROCK, repeat=[faces / 6, round(comp / 0.84, 3)], color=STONE,
           ground_tint=TINT, depth=True, aim=True, along=round(ini + base, 3) if along is None else along,
           **{"radius": r, **kw})


def _gap(i):
    """Na carga as peças ficam um dedo afastadas; ao encher, a lança fecha."""
    return 0.05 * (i - 2)


def charge():
    """As pedras saem do chão do lado direito e encaixam da ponta ao cabo. Cada uma chega mais grave."""
    c, n = CONST, CONST["charge_ref"]
    sx, sy, sz = c["shoulder"]
    f = Fx("stone_lance_charge", name="Lança de Pedra: carga", radius=1.0, length=n, turn=True)
    for i, p in enumerate(PIECES):
        nome, ini, comp, r, *_, sai, chega, (px, pz) = p
        meio = ini + comp / 2 - c["lance"] / 2
        T = lambda t: round((t - sai) / (n - 1 - sai), 4) if n - 1 > sai else 1.0      # noqa: B023,E731
        q = [T(sai + (chega - sai) * k) for k in (0, 0.3, 0.55, 0.8, 1)]
        vai = lambda v, ks: [[0, round(v, 3)]] + [[a, round(v * k, 3)] for a, k in zip(q[1:], ks)] + [[1, 0]] * (q[4] < 1)  # noqa: B023,E731
        #  sobe depressa, passa um pouco do lugar e desce no encaixe
        alto = -(sy + 0.15)
        y = [[0, round(alto, 3)], [q[1], round(alto * 0.42, 3)], [q[2], 0.02], [q[3], 0.16], [q[4], 0]] + [[1, 0]] * (q[4] < 1)
        base = ini - c["lance"] / 2 + _gap(i)
        _piece(f, p, (sai, n - 1), 0, along=round(base, 3), offset=c["shoulder"],
               move={"x": vai(px - sx - meio, (0.86, 0.6, 0.24, 0)), "y": y, "z": vai(pz - sz, (0.92, 0.72, 0.3, 0))},
               radius=[[0, round(r * 0.8, 3)], [q[3], round(r * 0.95, 3)], [q[4], r]] + [[1, r]] * (q[4] < 1))
        #  o buraco que ela deixa, a terra que escorre e o encaixe
        f.particle(f"arranca_{nome}", at=sai, burst=12, essential=i == 4, shape=disc(0.24), offset=(px, 0.08, pz), life=(9, 15), dir="up",
                   speed=(0.05, 0.16), spread=0.08, drag=0.88, size=[[0, 0.16], [1, 0.46]], alpha=FADE, **PUFF)
        f.particle(f"torrao_{nome}", at=(sai, sai + 1), burst=6, shape=disc(0.2), offset=(px, 0.1, pz), life=(9, 14), dir="up",
                   speed=(0.12, 0.26), spread=0.3, size=[[0, 0.12], [1, 0.1]], **CHIPS)
        f.particle(f"encaixa_{nome}", at=chega, burst=8, shape=sphere(r * 0.9), offset=(sx + meio, sy, sz), life=(6, 10), dir="away",
                   speed=(0.04, 0.1), drag=0.84, size=[[0, 0.07], [1, 0.2]], own_scale=0.6, alpha=FADE, **PUFF)
        ordem = 4 - i
        kind, volume, tom = (("fit", 0.62, 1.1), ("fit", 0.7, 1.0), ("fit_heavy", 0.62, 1.1), ("fit_heavy", 0.75, 1.0), ("fit_heavy", 0.85, 0.92))[ordem]
        f.sound(f"som_{nome}", at=chega, sound=f"oldstories:fx.stone_lance_{kind}", volume=volume, pitch=tom, pitch_var=0.03, source="player")
        f.sound(f"som_terra_{nome}", at=sai, sound="minecraft:block.rooted_dirt.break", volume=0.3, pitch=round(1.0 - 0.06 * ordem, 2),
                pitch_var=0.05, source="player", surface="break")
    f.particle("escorre", at=(6, n - 1), rate=[[0, 0.3], [1, 1.1]], shape=sphere(0.45), offset=c["shoulder"], life=(10, 16), dir="down",
               speed=(0.0, 0.03), own_scale=0.7, size=[[0, 0.04], [1, 0.035]], **CHIPS)
    return f


def hold():
    """Encheu: a lança fecha num tranco, solta o pó das juntas e fica. O laço (4 a 24) só tem a lança e um fio de areia."""
    c = CONST
    f = Fx("stone_lance_hold", name="Lança de Pedra: cheia", radius=1.0, length=25, sustain=(4, 24), hold=30, turn=True)
    for i, p in enumerate(PIECES):
        b = p[1] - c["lance"] / 2
        _piece(f, p, (0, 24), 0, offset=c["shoulder"],
               along=[[0, round(b + _gap(i), 3)], [0.04, round(b - _gap(i) * 0.5, 3)], [0.09, round(b, 3)], [1, round(b, 3)]])
    for x, y in ((-0.75, 5), (-0.3, 8), (0.1, 9), (0.5, 7)):
        f.particle(f"estalo_{x}", at=0, burst=y, essential=True, shape=ring(0.16), offset=(c["shoulder"][0] + x, *c["shoulder"][1:]),
                   life=(7, 12), dir="away", speed=(0.07, 0.15), drag=0.8, own_scale=0.6, size=[[0, 0.09], [1, 0.27]], alpha=FADE, **PUFF)
    f.particle("lascas", at=0, burst=12, shape=sphere(0.5), offset=c["shoulder"], life=(9, 14), dir="away", speed=(0.04, 0.12),
               own_scale=0.7, size=[[0, 0.06], [1, 0.05]], **CHIPS)
    f.particle("areia", at=(4, 23), rate=0.5, shape=sphere(0.6), offset=c["shoulder"], life=(12, 18), dir="down", speed=(0.0, 0.02),
               own_scale=0.7, size=[[0, 0.035], [1, 0.03]], **CHIPS)
    f.sound("som_toc", at=0, sound="oldstories:fx.stone_lance_lock", volume=0.95, pitch_var=0.02, source="player")
    return f


def throw():
    """O coice: o pó que a lança deixa para trás no ombro e um sopro no chão."""
    c = CONST
    f = Fx("stone_lance_throw", name="Lança de Pedra: arremesso", radius=1.0, length=12)
    f.particle("rasgo", at=0, burst=16, essential=True, shape=cone(24, 0.3, yaw=180), offset=c["shoulder"], life=(9, 15), dir="away",
               speed=(0.08, 0.26), drag=0.84, own_scale=0.6, size=[[0, 0.13], [1, 0.42]], alpha=FADE, **PUFF)
    f.particle("areia", at=0, burst=12, shape=sphere(0.45), offset=c["shoulder"], life=(9, 15), dir="forward", speed=(0.05, 0.22),
               spread=0.06, own_scale=0.7, size=[[0, 0.06], [1, 0.05]], **CHIPS)
    f.particle("chao", at=0, burst=14, shape=ring(0.45), offset=(0, 0.07, 0), life=(8, 13), dir="out", speed=(0.07, 0.16), drag=0.84,
               size=[[0, 0.12], [1, 0.36]], alpha=FADE, **PUFF)
    f.camera_shake("coice", at=(0, 4), intensity=[[0, 0.5], [1, 0]], range=(1.5, 4), freq=10, roll=0.2)
    f.sound("som_arremesso", at=0, sound="oldstories:fx.stone_lance_throw", volume=0.85, pitch_var=0.04, source="player")
    return f


def flight():
    """Preso ao projétil: a lança girando no próprio eixo e a esteira de terra que ela larga."""
    c = CONST
    f = Fx("stone_lance_flight", name="Lança de Pedra: voo", radius=1.0, length=3, sustain=(0, 2), hold=c["preview_ticks"])
    for p in PIECES:
        _piece(f, p, (0, 1), c["ahead"] - c["lance"], spin=0.42)
    f.particle("esteira", at=(0, 1), rate=12, essential=True, along_path=True, inherit=0.12, shape=sphere(0.14), life=(9, 16), dir="away",
               speed=(0.01, 0.05), drag=0.88, size=[[0, 0.15], [1, 0.44]], alpha=smooth([[0, 0.72], [1, 0]]), **PUFF)
    f.particle("lascas", at=(0, 1), rate=3.5, along_path=True, inherit=0.3, shape=sphere(0.18), life=(10, 16), dir="away",
               speed=(0.02, 0.07), size=[[0, 0.07], [1, 0.055]], **CHIPS)
    f.sound("som_rolar", at=(0, 1), loop=True, sound="oldstories:fx.stone_lance_roll", volume=0.45)
    return f


def pierce():
    """Atravessou: a terra sai pelas costas do mob, na direção do voo."""
    f = Fx("stone_lance_pierce", name="Lança de Pedra: atravessa", radius=1.0, length=12)
    f.particle("saida", at=0, burst=32, essential=True, shape=cone(26, 0.4), offset=(0.3, 0, 0), life=(8, 14), dir="away",
               speed=(0.12, 0.38), drag=0.82, size=[[0, 0.12], [1, 0.42]], alpha=FADE, **PUFF)
    f.particle("lascas", at=0, burst=20, essential=True, shape=cone(38, 0.3), offset=(0.3, 0, 0), life=(9, 15), dir="away",
               speed=(0.16, 0.42), spread=0.05, size=[[0, 0.1], [1, 0.08]], **CHIPS)
    f.particle("rosca", at=0, burst=14, shape=sphere(0.35), life=(6, 10), dir="away", speed=(0.06, 0.13), drag=0.82,
               size=[[0, 0.12], [1, 0.3]], alpha=FADE, **PUFF)
    f.camera_shake("tremor", at=(0, 4), intensity=[[0, 0.45], [1, 0]], range=(2, 8), freq=12, roll=0.15)
    f.sound("som_atravessa", at=0, sound="oldstories:fx.stone_lance_pierce", volume=0.95, pitch_var=0.04)
    return f


def _stuck(f, st, passo=2.0):
    """A lança cravada: entra num tranco, treme e esfarela da cauda à ponta, uma peça a cada `passo` ticks."""
    c = CONST
    for i, p in enumerate(PIECES):
        fim = st + int(round(passo * (i + 1)))
        b = p[1] + c["ahead"] - c["lance"]
        T = lambda t: round(t / fim, 4)                                              # noqa: B023,E731
        _piece(f, p, (0, fim), 0, along=[[0, round(b - 0.3, 3)], [T(1), round(b + 0.07, 3)], [T(2), round(b, 3)], [1, round(b, 3)]],
               radius=[[0, p[3]], [T(fim - 2), p[3]], [1, round(p[3] * 0.25, 3)]])


def impact():
    """No bloco. Origem = a ponta do voo; +X = o ricochete; a malha usa `aim` = a direção do voo."""
    c, k, st = CONST, CONST["crack_life"], CONST["stuck"]
    T = lambda t: round(t / (k - 1), 4)                                                 # noqa: E731
    f = Fx("stone_lance_impact", name="Lança de Pedra: crava", radius=1.0, length=k)
    _stuck(f, st)
    f.decal("rachadura", at=(0, k - 1), essential=True, search=2, lift=0.015, subdiv=4, radius=[[0, 0.5], [T(2), 1.5], [1, 1.5]],
            edge={"noise": 0.2, "scale": 1.2, "soft": 0.2},
            passes=[{"texture": CRACKS, "map": "local", "tile": 1.5, "rim": "fade", "color": "#ffffff",
                     "alpha": smooth([[0, 0.95], [0.6, 0.85], [1, 0]])}])
    f.particle("lascas", at=0, burst=26, essential=True, shape=cone(62, 0.15), offset=(0, 0.08, 0), life=(10, 18), dir="away",
               speed=(0.13, 0.36), spread=0.08, size=[[0, 0.11], [1, 0.085]], **CHIPS)
    f.particle("jorro", at=0, burst=16, essential=True, shape=disc(0.25), offset=(0, 0.1, 0), life=(10, 17), dir="up", speed=(0.05, 0.24),
               spread=0.07, drag=0.86, size=[[0, 0.18], [1, 0.55]], alpha=FADE, **PUFF)
    f.particle("anel", at=0, burst=22, shape=ring(0.3), offset=(0, 0.1, 0), life=(10, 17), dir="out", speed=(0.12, 0.22), drag=0.84,
               size=[[0, 0.16], [1, 0.46]], alpha=FADE, **PUFF)
    f.block_debris("torroes", at=0, burst=6, pick={"radius": 0.8, "search": 2}, life=(8, 11), size=(0.1, 0.18),
                   radius=[[0, 0.25], [1, 1.25]], height=[[0, 0.05], [0.4, 0.75], [0.6, 0.7], [1, 0.0]], spin=(0, 0), tumble=(0.2, 0.5),
                   alpha=[[0, 1], [0.95, 1], [1, 0]])
    f.particle("esfarela", at=(st, st + 9), rate=2.2, essential=True, shape=sphere(0.45), offset=(0, 0.45, 0), life=(10, 16), dir="down",
               speed=(0.0, 0.05), size=[[0, 0.1], [1, 0.08]], **CHIPS)
    f.particle("po", at=(st, st + 10), rate=2.4, shape=sphere(0.45), offset=(0, 0.45, 0), life=(10, 17), dir="down", speed=(0.0, 0.03),
               drag=0.9, size=[[0, 0.14], [1, 0.42]], alpha=smooth([[0, 0], [0.2, 0.5], [1, 0]]), **PUFF)
    f.camera_shake("tremor", at=(0, 7), intensity=smooth([[0, 1.0], [0.4, 0.4], [1, 0]]), range=(2.5, 10), freq=11, roll=0.2)
    f.sound("som_crava", at=0, sound="oldstories:fx.stone_lance_hit", volume=1.0, pitch_var=0.04)
    f.sound("som_esfarela", at=st, sound="oldstories:fx.stone_lance_crumble", volume=0.5, pitch_var=0.05)
    return f


def body():
    """No último mob: presa a ele por pouco tempo (a origem é o ponto do acerto) e desmancha."""
    st = 9
    f = Fx("stone_lance_body", name="Lança de Pedra: crava no corpo", radius=1.0, length=30)
    _stuck(f, st, 1.5)
    f.particle("lascas", at=0, burst=24, essential=True, shape=cone(58, 0.2), life=(9, 16), dir="away", speed=(0.12, 0.34), spread=0.06,
               size=[[0, 0.1], [1, 0.08]], **CHIPS)
    f.particle("baque", at=0, burst=30, essential=True, shape=sphere(0.3), life=(8, 14), dir="away", speed=(0.08, 0.2), drag=0.82,
               size=[[0, 0.2], [1, 0.6]], alpha=FADE, **PUFF)
    f.particle("esfarela", at=(st, st + 7), rate=2.5, essential=True, shape=sphere(0.35), offset=(0.5, 0, 0), life=(9, 14), dir="down",
               speed=(0.0, 0.05), size=[[0, 0.09], [1, 0.075]], **CHIPS)
    f.particle("po", at=(st, st + 7), rate=2, shape=sphere(0.35), offset=(0.5, 0, 0), life=(9, 15), dir="down", speed=(0.0, 0.03),
               drag=0.9, size=[[0, 0.12], [1, 0.36]], alpha=smooth([[0, 0], [0.2, 0.5], [1, 0]]), **PUFF)
    f.camera_shake("tremor", at=(0, 5), intensity=[[0, 0.7], [1, 0]], range=(2, 8), freq=11, roll=0.2)
    f.sound("som_crava", at=0, sound="oldstories:fx.stone_lance_body", volume=1.0, pitch_var=0.04)
    f.sound("som_esfarela", at=st, sound="oldstories:fx.stone_lance_crumble", volume=0.4, pitch_var=0.06)
    return f


def status_fx():
    """Rachado: só a pele, em linhas de barro seco (`cracks`, a conta em `DirtTextures`)."""
    return {"cracked": {"tint": {"color": "#17110d", "alpha": 0.85, "below": 1.0, "fade": 0.05, "cracks": 0.95}}}


def skill():
    from . import _mage_skills
    return _mage_skills.stone_lance(CONST)


def sounds():
    """Receita `stone_lance` (`forge/sound/receitas/stone_lance.py`): gravações em camadas. `body` separa o acerto num alvo do acerto no bloco."""
    s = lambda kind, n, gain, pt, en: Sound(f"stone_lance_{kind}", "stone_lance", kind=kind, variants=n, gain_db=gain, subtitle=(pt, en))      # noqa: E731
    return [
        s("fit", 4, -15.0, "Pedra encaixa", "Stone clicks into place"),
        s("fit_heavy", 4, -13.5, "Pedra pesada encaixa", "Heavy stone locks in place"),
        s("lock", 3, -7.0, "Lança de pedra pronta", "Stone lance ready"),
        s("throw", 4, -7.0, "Lança de pedra arremessada", "Stone lance thrown"),
        s("roll", 1, 0.0, "Lança de pedra corta o ar", "Stone lance rushes by"),
        s("pierce", 4, -6.0, "Lança de pedra atravessa", "Stone lance pierces"),
        s("hit", 4, -4.0, "Lança de pedra crava", "Stone lance strikes"),
        s("body", 4, -5.0, "Lança de pedra crava no corpo", "Stone lance sinks in"),
        s("crumble", 3, -11.0, "Pedra esfarela", "Stone crumbles"),
    ]


_V, _G = CONST["speed"], "#7d6a48"
_BODY = {"yaw": 24, "pitch": 14, "ppb": 90, "center": (0.1, 1.2, 0.4)}
PREVIEW = {
    "stone_lance_charge": {"seed": 5, "ground": _G, "view": _BODY},
    "stone_lance_hold": {"seed": 5, "ground": _G, "view": _BODY},
    "stone_lance_throw": {"seed": 5, "ground": _G, "view": _BODY},
    "stone_lance_flight": {"seed": 5, "ground": _G, "motion": {"start": (-5.5, 1.4, 0.0), "velocity": (_V, 0.0, 0.0),
                                                               "ticks": CONST["preview_ticks"]},
                           "view": {"yaw": 24, "pitch": 18, "ppb": 40, "center": (0.0, 1.0, 0.0)}},
    "stone_lance_pierce": {"seed": 5, "ground": _G, "view": {"yaw": 24, "pitch": 16, "ppb": 80, "center": (0.8, 0.3, 0)}},
    "stone_lance_impact": {"seed": 5, "ground": _G, "motion": {"ticks": 0, "aim": (0.8, -0.6, 0.0)},
                           "view": {"yaw": 28, "pitch": 22, "ppb": 80, "center": (-0.3, 0.5, 0.0)}},
    "stone_lance_body": {"seed": 5, "ground": _G, "motion": {"ticks": 0, "aim": (1.0, 0.0, 0.0)},
                         "view": {"yaw": 28, "pitch": 16, "ppb": 80, "center": (-0.3, 0.3, 0.0)}},
}


# ================================================================================================== texturas


def rock_texture(faces=6, h=28, seed=52):
    """Pedra lascada: uma coluna de 8 texels por face da malha, cada face num tom (o facetado não depende da luz), aresta clara de um
    lado e escura do outro, planos de lasca. Quase branca: a cor vem do chão."""
    rng = np.random.default_rng(seed)
    w = faces * 8
    tom = np.array([1.0, 0.8, 0.92, 0.66, 0.86, 0.73])[:faces]
    y, x = np.mgrid[0:h, 0:w]
    face, u = x // 8, x % 8
    base = tom[face] * rng.uniform(0.97, 1.03, (h, w))
    for _ in range(faces * 2):                                   # planos de lasca: um degrau de tom com beira torta
        f0, y0, alt, inc = rng.integers(0, faces), rng.integers(0, h), rng.integers(4, 10), rng.uniform(-0.8, 0.8)
        k = (face == f0) & (((y - y0 + inc * u) % h) < alt)
        base[k] *= rng.choice([0.86, 0.9, 1.08])
        base[(face == f0) & (np.floor((y - y0 + inc * u) % h) == 0)] *= 1.12
    base[u == 0] *= 1.16
    base[u == 7] *= 0.72
    v = np.round(np.clip(base, 0.2, 1) * 12) / 12
    return Image.fromarray(np.dstack([v * 255, v * 250, v * 242, np.full((h, w), 255.0)]).round().astype(np.uint8), "RGBA")


def cracks_texture(s=48, seed=61):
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

    n = 9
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
    from .tremor import stone_chip_frames
    return {"stone_chip": stone_chip_frames()}


def world_textures():
    return {"fx/stone_lance_rock": rock_texture(), "fx/stone_lance_cracks": cracks_texture()}
