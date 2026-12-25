"""Arremesso (`hurl`), ramo do Ímpeto do Guerreiro (ficha em `art/forge/fichas/guerreiro_lote.md`): agarra o mob da frente com a
mão esquerda, ergue acima do ombro, gira para a mira e joga. O corpo voa rodando e derruba quem ele acerta.

Peso de um corpo: poeira, terra e pano; nenhuma cor de magia e nenhuma faísca (ninguém bate metal aqui). Frente = +X.
- `hurl_grab` (nos pés do Guerreiro, tick `grab`): a mão fecha; o chão cede quando o peso sobe (tick `up`).
- `hurl_aim` (no ponto da queda, virado para a mira, só para quem usa; laço): o arco no chão que anda com a mira.
- `hurl_throw` (nos pés, tick `throw`): o pé de trás empurra o chão.
- `hurl_flight` (preso ao mob que voa; laço): a poeira que sai dele e o ar cortado.
- `hurl_hit` (no peito de quem ele atinge): corpo contra corpo.
- `hurl_land` (no chão onde cai, frente = o rumo do voo): terra no tamanho do corpo, e o raspão que ele deixa.
- `hurl_wall` (no ponto da parede, frente = para fora dela): a pancada do rank 3.
- `hurl_shoulder` (no chão, encostado no mob grande; o ar sai a 1,15 de altura): a ombrada.
Prévia com o jogador: `python -m forge.melee.skills.hurl`.
"""
from __future__ import annotations

import math

import numpy as np
from PIL import Image

from forge.fx.v2 import Fx, cone, disc, ring, smooth, sphere
from forge.sound import Sound

CONST = {
    "grab": 3,              # a mão fecha
    "up": 6,                # o corpo chega ao alto
    "throw": 12,            # sai da mão
    "free": 20,
    "reach": 3.5,           # do agarrão
    "gap": 1.3,             # o passo do agarrão para a esta distância do mob (blocos)
    "flight": 0.9,          # blocos por tick, na horizontal
    "arc": 0.55,            # altura do arco acima da reta
    "down": 10,             # ticks no chão: quem voou e quem ele atinge
    "wall_stun": 20,        # rank 3
    "shoulder": 4,          # ombrada: o tick da pancada
    "shoulder_push": 1.0,
    #  por rank
    "distance": [6, 6.5, 7, 7.5, 8],
    "thrown": [120, 140, 160, 180, 200], "struck": [80, 100, 120, 140, 160], "bash": [100, 120, 140, 160, 180],
    "stamina": [25, 25, 27, 27, 30], "cooldown": [240, 220, 210, 200, 180],
}

DUST, CHIP = "oldstories:dust_puff", "oldstories:stone_chip"
CLOTH = "#efe9de"
DUST_ALPHA = smooth([[0, 0.0], [0.1, 0.9], [0.5, 0.55], [1, 0]])
PUFF = dict(sprite=DUST, frames="random", gravity=-0.002, collide=True, size_var=0.35, color="#ffffff", ground_tint=0.85,
            alpha=DUST_ALPHA)
AIR = dict(sprite=DUST, frames="random", size_var=0.3, color=CLOTH, alpha=smooth([[0, 0.65], [1, 0]]))
CHIPS = dict(sprite=CHIP, frames="random", gravity=0.045, drag=0.96, collide=True, size_var=0.45, color="#ffffff",
             ground_tint=1.0, alpha=[[0, 1], [0.85, 1], [1, 0]])


def fx():
    return [grab(), aim(), throw(), flight(), hit(), land(), wall(), shoulder()]


def _game(f, name, at, sound, volume, pitch, **kw):
    f.sound(name, at=at, sound="minecraft:" + sound, volume=volume, pitch=pitch, pitch_var=0.05, source="player", **kw)


def _own(f, name, at, volume=1.0, **kw):
    f.sound("som_" + name, at=at, sound=f"oldstories:fx.hurl_{name}", volume=volume, pitch_var=0.05, source="player", **kw)


def grab():
    """Dois tempos: a mão fecha (couro) e, `up - grab` ticks depois, o peso inteiro chega aos pés."""
    peso = CONST["up"] - CONST["grab"] + 1
    f = Fx("hurl_grab", name="Arremesso: agarra e ergue", radius=1.0, length=peso + 2)
    f.particle("pe_firma", at=0, burst=10, shape=cone(40, 0.3), offset=(0.3, 0.1, 0), life=(7, 11), dir="away",
               speed=(0.06, 0.16), drag=0.85, size=[[0, 0.1], [1, 0.32]], **PUFF)
    f.particle("peso", at=peso, burst=34, essential=True, shape=ring(0.35), offset=(0, 0.08, 0), life=(9, 14), dir="out",
               speed=(0.1, 0.2), drag=0.82, size=[[0, 0.13], [1, 0.42]], **PUFF)
    f.particle("torroes", at=peso, burst=9, shape=disc(0.5), offset=(0, 0.06, 0), life=(8, 12), dir="up",
               speed=(0.08, 0.17), spread=0.12, size=[[0, 0.07], [1, 0.06]], **CHIPS)
    _own(f, "grab", 0)
    _game(f, "som_couro", 0, "item.armor.equip_leather", 0.9, 0.75)
    _game(f, "som_malha", 2, "item.armor.equip_chain", 0.35, 0.75)
    for i, tom in enumerate((0.8, 0.66)):
        _game(f, f"som_peso_{i}", peso, "block.grass.step", 1.0, tom, surface="step")
    return f


def aim():
    """O arco da queda. O cliente move a instância para o ponto da queda a cada quadro e a vira para a mira."""
    f = Fx("hurl_aim", name="Arremesso: onde ele vai cair", radius=1.05, length=11, sustain=(2, 8), hold=7)
    f.decal("arco", at=(0, 10), essential=True, search=3, lift=0.02, subdiv=4,
            radius=[[0, 0.75], [0.2, 1], [1, 1]], edge={"noise": 0.0, "soft": 0.1},
            passes=[{"texture": "oldstories:hurl_mark", "map": "forward", "tile": 1.0, "color": "#ffffff",
                     "alpha": [[0, 0.2], [0.2, 0.85], [0.8, 0.85], [1, 0]]}])
    return f


def throw():
    f = Fx("hurl_throw", name="Arremesso: joga", radius=1.0, length=5)
    f.particle("empurra", at=0, burst=30, essential=True, shape=cone(36, 0.4, yaw=180), offset=(-0.2, 0.18, 0), life=(9, 15),
               dir="away", speed=(0.12, 0.32), drag=0.84, size=[[0, 0.15], [1, 0.48]], **PUFF)
    f.particle("torroes", at=0, burst=10, shape=cone(34, 0.2, yaw=180), offset=(-0.2, 0.2, 0), life=(9, 15), dir="away",
               speed=(0.12, 0.26), size=[[0, 0.075], [1, 0.06]], **CHIPS)
    f.camera_shake("tranco", at=(0, 3), intensity=[[0, 0.6], [1, 0]], range=(2, 5), freq=8, roll=0.4)
    _own(f, "throw", 0)
    for i, tom in enumerate((0.85, 0.7)):
        _game(f, f"som_pe_{i}", 0, "block.grass.step", 0.9, tom, surface="step")
    return f


def flight():
    f = Fx("hurl_flight", name="Arremesso: corpo no ar", radius=1.0, length=6, sustain=(0, 3), hold=40)
    f.particle("rastro", at=(0, 2), rate=9, essential=True, along_path=True, shape=sphere(0.3), life=(8, 14), dir="away",
               speed=(0.005, 0.025), inherit=0.06, drag=0.9, size=[[0, 0.16], [1, 0.42]],
               **{**PUFF, "collide": False, "alpha": smooth([[0, 0], [0.12, 0.7], [0.5, 0.4], [1, 0]])})
    f.particle("terra_solta", at=(0, 2), rate=1.2, along_path=True, shape=sphere(0.35), life=(8, 13), dir="down",
               speed=(0.01, 0.05), inherit=0.25, size=[[0, 0.065], [1, 0.055]], **CHIPS)
    for lado, y, z in (("a", 0.3, -0.3), ("b", -0.22, 0.34)):
        f.ribbon(f"ar_{lado}", at=(0, 2), age=3.2, max_length=2.4, min_step=0.1, offset=(-0.2, y, z),
                 width=smooth([[0, 0.02], [0.3, 0.07], [1, 0.01]]), color="#ece7dc",
                 alpha=smooth([[0, 0.0], [0.2, 0.45], [1, 0]]), texture="oldstories:thrust_streak", uv_length=1.6)
    return f


def hit():
    f = Fx("hurl_hit", name="Arremesso: corpo contra corpo", radius=0.9, length=6)
    f.particle("frente", at=0, burst=30, essential=True, shape=cone(34, 0.35), offset=(0.1, 0, 0), life=(6, 11), dir="away",
               speed=(0.16, 0.42), drag=0.8, size=[[0, 0.1], [1, 0.34]], **{**AIR, "alpha": smooth([[0, 0.5], [1, 0]])})
    f.particle("terra_do_corpo", at=0, burst=16, essential=True, shape=cone(55, 0.3), life=(9, 15), dir="away",
               speed=(0.12, 0.3), size=[[0, 0.075], [1, 0.06]], **CHIPS)       # a terra que os dois traziam na roupa
    f.camera_shake("tremor", at=(0, 4), intensity=[[0, 1.2], [1, 0]], range=(4, 10), freq=8, roll=0.4)
    _own(f, "clash", 0)
    _game(f, "som_corpo", 0, "entity.player.attack.knockback", 0.8, 0.7)
    return f


def land():
    """A mancha tem o tamanho do corpo deitado (1,9 × 0,9), não um disco."""
    fim = 40
    f = Fx("hurl_land", name="Arremesso: queda", radius=1.1, length=fim)
    f.decal("raspao", at=(0, fim - 1), essential=True, search=2, lift=0.013, subdiv=4,
            radius=[[0, 0.5], [0.05, 1], [1, 1]], edge={"noise": 0.0, "soft": 0.15},
            passes=[{"texture": "oldstories:hurl_scuff", "map": "forward", "tile": 1.0, "color": "#ffffff",
                     "alpha": smooth([[0, 0.9], [0.6, 0.75], [1, 0]])}])
    for lado, yaw in (("e", -90), ("d", 90)):               # sai pelos dois lados do corpo, ao longo dele
        for i, x in enumerate((-0.6, 0.0, 0.6)):
            f.particle(f"cortina_{lado}{i}", at=0, burst=9, essential=True, shape=cone(50, 0.25, yaw=yaw),
                       offset=(x, 0.12, 0), life=(9, 16), dir="away", speed=(0.08, 0.22), drag=0.84,
                       size=[[0, 0.16], [1, 0.52]], **PUFF)
    f.particle("derrapa", at=(0, 1), rate=9, shape=cone(28, 0.4), offset=(0.6, 0.14, 0), life=(9, 15), dir="away",
               speed=(0.14, 0.3), drag=0.84, size=[[0, 0.14], [1, 0.45]], **PUFF)
    f.particle("torroes", at=0, burst=20, shape=disc(0.8), offset=(0.1, 0.1, 0), life=(9, 16), dir="up",
               speed=(0.12, 0.26), spread=0.28, size=[[0, 0.1], [1, 0.08]], **CHIPS)
    f.camera_shake("tremor", at=(0, 5), intensity=[[0, 1.1], [1, 0]], range=(4, 10), freq=8, roll=0.3)
    _own(f, "body", 0)
    _game(f, "som_chao", 0, "block.rooted_dirt.break", 1.0, 0.65, surface="break")
    _game(f, "som_queda", 0, "entity.player.big_fall", 0.7, 0.75)
    _game(f, "som_volta", 3, "block.grass.step", 0.6, 0.7, surface="step")
    return f


def wall():
    #  a origem é o ponto da parede na altura do meio do corpo, com a frente para fora dela: a rachadura do Avanço de Muralha,
    #  menor, do chão ao topo de uma parede de 2 blocos (`bulwark_advance.press`)
    alto, dura = 1.9, 60
    r = alto / math.sqrt(3)
    f = Fx("hurl_wall", name="Arremesso: bateu na parede", radius=1.0, length=dura)
    f.mesh("rachadura", at=(0, dura - 1), essential=True, form="cylinder", segments=3, rings=1, radius=round(r, 5), height=alto,
           offset=(round(r / 2 + 0.03, 4), round(-alto / 2, 3), 0), texture="oldstories:bulwark_crack", blend="translucent",
           color="#ffffff", alpha=smooth([[0, 1], [0.7, 0.95], [1, 0]]))
    f.particle("estouro", at=0, burst=34, essential=True, shape=sphere(0.4), life=(8, 14), dir="away", speed=(0.1, 0.3),
               spread=0.06, drag=0.8, size=[[0, 0.18], [1, 0.55]], sprite=DUST, frames="random", size_var=0.35,
               color="#cfc8bb", alpha=DUST_ALPHA)
    f.particle("sobe", at=0, burst=16, shape=sphere(0.35), life=(9, 15), dir="up", speed=(0.04, 0.16), spread=0.08, drag=0.86,
               size=[[0, 0.16], [1, 0.5]], sprite=DUST, frames="random", size_var=0.35, color="#cfc8bb", alpha=DUST_ALPHA)
    f.particle("lascas", at=0, burst=22, essential=True, shape=cone(62, 0.3), life=(10, 17), dir="away", speed=(0.08, 0.24),
               size=[[0, 0.1], [1, 0.08]], **{**CHIPS, "ground_tint": 0.0, "color": "#b9b2a6"})
    f.particle("escorre", at=(2, 11), rate=1.6, shape=disc(0.45), offset=(0.06, 0.2, 0), life=(9, 14), dir="down",
               speed=(0.0, 0.03), size=[[0, 0.06], [1, 0.05]], **{**CHIPS, "ground_tint": 0.0, "color": "#b9b2a6"})
    f.camera_shake("tremor", at=(0, 6), intensity=[[0, 1.9], [1, 0]], range=(4, 11), freq=9, roll=0.4)
    _own(f, "body", 0)
    _own(f, "wall", 0)
    _game(f, "som_pedra", 0, "block.deepslate.break", 0.9, 0.65)
    return f


def shoulder():
    """A ombrada: sai para a frente do ombro, larga e baixa. O mob grande só recua."""
    f = Fx("hurl_shoulder", name="Arremesso: ombrada", radius=1.0, length=7)
    f.particle("frente", at=0, burst=34, essential=True, shape=cone(42, 0.4), offset=(0, 1.15, 0), life=(7, 12), dir="away", speed=(0.16, 0.42),
               drag=0.8, size=[[0, 0.14], [1, 0.44]], **{**AIR, "alpha": smooth([[0, 0.55], [1, 0]])})
    f.particle("chao", at=1, burst=26, shape=cone(45, 0.5), offset=(0.1, 0.15, 0), life=(9, 15), dir="away",
               speed=(0.12, 0.28), drag=0.84, size=[[0, 0.16], [1, 0.5]], **PUFF)
    f.camera_shake("tremor", at=(0, 5), intensity=[[0, 1.7], [1, 0]], range=(3, 8), freq=8, roll=0.5)
    _own(f, "clash", 0)
    _game(f, "som_ferro", 0, "item.armor.equip_netherite", 1.0, 0.7)
    _game(f, "som_corpo", 0, "entity.player.attack.knockback", 0.9, 0.6)
    return f


def skill():
    from . import _warrior_skills as w
    return w.hurl(CONST)


def sounds():
    k = {"variants": 4, "gain_db": -6.0}
    return [
        Sound("hurl_grab", "impetus", kind="grab", subtitle=("Guerreiro agarra", "Warrior grabs"), **k),
        Sound("hurl_throw", "impetus", kind="throw", subtitle=("Corpo corta o ar", "Body flies"), **k),
        Sound("hurl_clash", "impetus", kind="clash", subtitle=("Corpos se chocam", "Bodies collide"), **k),
        Sound("hurl_body", "impetus", kind="body", subtitle=("Corpo cai", "Body lands"), **k),
        Sound("hurl_wall", "impetus", kind="wall", subtitle=("Parede estala", "Wall cracks"), **k),
    ]


# ================================================================================================== texturas


def mark_texture(s=90, seed=3):
    """O arco aberto para quem joga, com a sombra do corpo dentro e três traços que apontam de onde ele vem. Traço de cal
    com beira escura: precisa ler na grama e na areia, a oito blocos."""
    rng = np.random.default_rng(seed)
    R = 1.4
    z, x = (np.mgrid[0:s, 0:s] + 0.5) / s * 2 * R - R
    d, ang = np.hypot(x, z), np.abs(np.degrees(np.arctan2(z, x)))
    w = 0.13 * np.clip((112 - ang) / 60, 0, 1) ** 0.6
    cal = np.abs(d - 1.12) < w
    for x0, x1, h in ((-1.32, -1.08, 0.06), (-0.98, -0.72, 0.075), (-0.6, -0.3, 0.09)):
        cal |= (x > x0) & (x < x1) & (np.abs(z) < h)
    pad = np.pad(cal, 1)
    beira = (pad[:-2, 1:-1] | pad[2:, 1:-1] | pad[1:-1, :-2] | pad[1:-1, 2:]) & ~cal
    corpo = np.hypot(np.clip(np.abs(x - 0.25) - 0.45, 0, None) / 0.3, z / 0.34) < 1
    rgb, a = np.zeros((s, s, 3)), np.zeros((s, s))
    rgb[corpo], a[corpo] = (22, 17, 12), 0.34
    rgb[beira], a[beira] = (34, 27, 20), 0.6
    rgb[cal], a[cal] = (244, 236, 216), 0.95
    rgb *= rng.uniform(0.92, 1.04, (s, s))[..., None]
    return Image.fromarray(np.dstack([np.clip(rgb, 0, 255), a * 255]).round().astype(np.uint8), "RGBA")


def scuff_texture(s=36, seed=9):
    """Terra raspada no comprido do corpo, com a que ele empurrou acumulada na frente. 16 pixels por bloco."""
    rng = np.random.default_rng(seed)
    R = 1.1
    z, x = (np.mgrid[0:s, 0:s] + 0.5) / s * 2 * R - R
    fora = np.hypot(np.clip(np.abs(x) - 0.45, 0, None) / 0.48, z / 0.42) + rng.uniform(-0.2, 0.2, (s, s))
    a = np.where(fora < 1, 0.75, 0.0)
    rgb = np.zeros((s, s, 3)) + (72, 53, 37)
    fundo = fora < 0.55
    rgb[fundo], a[fundo] = (48, 35, 25), 0.9
    risco = (rng.random(s)[:, None] < 0.3) & (fora < 0.85)
    rgb[risco] = (92, 70, 49)
    monte = (np.hypot((x - 0.86) / 0.2, z / 0.5) < 1) & (rng.random((s, s)) < 0.75)
    rgb[monte], a[monte] = (138, 112, 82), 0.85
    rgb *= rng.uniform(0.86, 1.1, (s, s))[..., None]
    return Image.fromarray(np.dstack([np.clip(rgb, 0, 255), a * 255]).round().astype(np.uint8), "RGBA")


def world_textures():
    return {"fx/hurl_mark": mark_texture(), "fx/hurl_scuff": scuff_texture()}


def flight_ticks(dist):
    return max(1, int(math.ceil(dist / CONST["flight"])))


_G = "#7d6a48"
_V = {"yaw": 24, "pitch": 24, "ppb": 60, "center": (0.0, 0.3, 0.0)}
PREVIEW = {
    "hurl_grab": {"seed": 5, "ground": _G, "view": _V},
    "hurl_aim": {"seed": 5, "ground": _G, "view": {**_V, "pitch": 35}},
    "hurl_throw": {"seed": 5, "ground": _G, "view": _V},
    "hurl_flight": {"seed": 5, "ground": _G, "view": {**_V, "ppb": 48},
                    "motion": {"start": (-2.6, 1.6, 0), "to": (2.6, 0.3, 0), "arc": 0.55, "ticks": 6}},
    "hurl_hit": {"seed": 5, "ground": _G, "view": _V},
    "hurl_land": {"seed": 5, "ground": _G, "view": _V},
    "hurl_wall": {"seed": 5, "ground": _G, "view": _V},
    "hurl_shoulder": {"seed": 5, "ground": _G, "view": _V},
}
