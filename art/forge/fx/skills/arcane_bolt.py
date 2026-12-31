"""Projétil Arcano (`arcane_bolt`), C4 da reforma do Mago (docs/CLASSES_MAGO.md 6.1; ficha em
`art/forge/fichas/skill_arcane_bolt.md`): uma **seta rúnica**. A própria runa, branca com sombra lilás, gira no ar
puxando um fio fino de luz; no alvo se parte em lascas e carimba um círculo rúnico no plano atingido. Paleta da
família arcana (2026-12-21): branco com violeta pálido, sem azul.

Jogo (`skill()`), por rank (calibrado na C3, `art/forge/lab/propostas/mage.json`): dano 40 → 52% do Poder Mágico,
mana 7 → 9, recarga 2,0 → 1,8 s, alcance 6 → 14; rank 3: 2 cargas; rank 5: atravessa 1 alvo.

Visual (`fx()`), tudo luz somada, sem `light` grande no voo (o jab é usado muito):
- `arcane_bolt_cast` (na mão): lascas brancas para a frente e um anel lilás pequeno.
- `arcane_bolt_flight` (preso ao projétil): a runa girando (`light` com `spin`), o fio fino, glifos no caminho.
- `arcane_bolt_impact` (virado pela face): carimbo rúnico no plano, lascas da runa, clarão curto.
- `arcane_bolt_pierce` (rank 5, o acerto que atravessa): lascas passando pelo alvo, sem carimbo.
- `arcane_bolt_charge` (rank 3+, preso ao conjurador enquanto as cargas estão cheias): uma runa pequena orbitando.
"""
from __future__ import annotations

import math

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

from forge.fx.skills import arcane_legacy
from forge.fx.v2 import Fx, cone, ring, smooth, sphere
from forge.sound import Sound

CONST = {
    "speed": 0.9,           # blocos/tick: 18 blocos/s (era 1,4: rápido demais para o olho, pedido do usuário)
    "range": [6, 8, 10, 12, 14],          # alcance por rank (seção 6.3: nunca além da atenção do mob)
    "power": [40, 44, 48, 49, 52],        # % do Poder Mágico por rank (C3, fim baixado)
    "mana": [7, 7, 8, 8, 9],
    "cooldown": [40, 38, 36, 36, 36],     # ticks; com cargas, o tempo de encher cada uma
    "charges_rank": 3,      # a partir deste rank: 2 cargas
    "pierce_rank": 5,       # a partir deste rank: atravessa 1 alvo
    "rune_spin": 0.55,      # radianos por tick (a runa dá uma volta em ~11 ticks)
    "rune_size": 0.62,      # diâmetro da runa em blocos
    "trail_age": 3.0,       # ticks de caminho no fio (~2,7 blocos a 0,9/tick)
    "trail_len": 2.6,
    "stamp_life": 12,       # o carimbo rúnico no plano atingido
    "charge_loop": 40,      # laço da runa da carga
    "charge_spin": 0.157,   # radianos por tick: uma volta a cada 40 ticks (2 s), emendando no laço
    "muzzle": (0.5, 0.32, 0.32),
    "eye": 1.62,
    "preview_ticks": 7,     # na prévia o projétil voa 7 ticks (~6 blocos, o rank 1) e acerta
}

GLOW = "oldstories:fx_glow"
SPARK = "oldstories:arcane_spark"          # estrela branca de 4 pontas (a cor vem da camada)
SHARD = "oldstories:rune_shard"
MOTE = "oldstories:rune_mote"
RUNE_TEX = "oldstories:rune_bolt"          # textures/fx/rune_bolt.png (a runa do voo, na `light`)
THREAD = "oldstories:rune_thread"
STAMP = "oldstories:rune_stamp"
BAND = "oldstories:rune_band"              # a faixa da runa da carga

HOT = "#f6f3ff"         # miolo quase branco
LILAC = "#cbb8f0"       # corpo
VIOLET = "#8a74c9"      # sombra
DEEP = "#4b3d7a"        # fundo


# ================================================================================================== efeitos


def fx():
    return [cast(), flight(), impact(), pierce(), charge()]


def _hand():
    m = CONST["muzzle"]
    return (m[0], CONST["eye"] - m[1], m[2])


def cast():
    """Disparo (pontual, desenhado na mão): lascas brancas para a frente e um anel lilás pequeno."""
    f = Fx("arcane_bolt_cast", name="Projétil Arcano: disparo", radius=0.5, length=7)
    f.particle("lascas", at=0, burst=7, essential=True, sprite=SHARD, frames="random", blend="additive", bright=True,
               shape=cone(22, 0.15), offset=_hand(), life=(4, 7), dir="away", speed=(0.12, 0.28), drag=0.85,
               spin=(-0.5, 0.5), size=[[0, 0.06], [1, 0.02]], size_var=0.3, color=[[0, HOT], [1, LILAC]],
               alpha=[[0, 0.85], [1, 0]])
    f.particle("anel", at=0, burst=10, sprite=SPARK, frames="random", blend="additive", bright=True,
               shape=ring(0.06), offset=_hand(), life=(4, 6), dir="out", speed=(0.05, 0.07), drag=0.85,
               size=[[0, 0.035], [1, 0.012]], color=[[0, LILAC], [1, VIOLET]], alpha=[[0, 0.8], [1, 0]])
    f.sound("som_disparo", at=0, sound="oldstories:fx.arcane_bolt_shot", volume=0.38, pitch_var=0.06)
    return f


def flight():
    """Voo (preso ao projétil): a runa girando, o fio fino, glifos minúsculos que ficam no caminho."""
    c = CONST
    f = Fx("arcane_bolt_flight", name="Projétil Arcano: voo", radius=0.3, length=4, sustain=(0, 2),
           hold=c["preview_ticks"])
    f.ribbon("fio", at=(0, 1), essential=True, blend="additive", bright=True, age=c["trail_age"],
             max_length=c["trail_len"], min_step=0.2,
             width=smooth([[0, 0.05], [0.1, 0.13], [1, 0.02]]),
             color=[[0, HOT], [0.35, LILAC], [0.8, VIOLET], [1, DEEP]], alpha=smooth([[0, 1], [0.6, 0.7], [1, 0]]),
             texture=THREAD, uv_length=1.0, scroll=0.8)
    #  a runa: um quadro só que acompanha o projétil e gira (partícula renasce a cada tick e não giraria contínuo)
    f.light("runa", at=(0, 1), essential=True, texture=RUNE_TEX, size=c["rune_size"], spin=c["rune_spin"],
            color=[[0, "#ece6ff"], [1, "#ece6ff"]], alpha=0.95)
    f.particle("miolo", at=(0, 1), rate=1, sprite=GLOW, blend="additive", bright=True, shape=sphere(0.01),
               life=(2, 2), size=[[0, 0.42], [1, 0.36]], color=VIOLET, alpha=[[0, 0.45], [1, 0.3]])
    f.particle("glifos", at=(0, 1), rate=1.5, along_path=True, inherit=0.0, sprite=MOTE, frames="random",
               blend="additive", bright=True, shape=sphere(0.12), life=(5, 8), spin=(-0.15, 0.15), roll=True,
               size=[[0, 0.11], [1, 0.08]], color=[[0, LILAC], [1, VIOLET]],
               alpha=smooth([[0, 0], [0.15, 0.85], [1, 0]]))
    f.sound("som_zumbido", at=(0, 1), loop=True, sound="oldstories:fx.arcane_bolt_hum", volume=0.18)
    return f


def impact():
    """Acerto (pontual, virado pelo ricochete): carimbo rúnico no plano, lascas da runa, clarão curto."""
    c = CONST
    g = c["stamp_life"]
    T = lambda tick: round(tick / (g - 1), 4)
    f = Fx("arcane_bolt_impact", name="Projétil Arcano: acerto", radius=1.0, length=g)
    f.particle("clarao", at=0, burst=1, sprite=GLOW, blend="additive", bright=True, shape=sphere(0.01),
               life=(4, 4), size=[[0, 0.25], [0.3, 0.5], [1, 0.15]], color=[[0, HOT], [1, LILAC]],
               alpha=[[0, 0.9], [1, 0]])
    f.particle("lascas", at=0, burst=12, essential=True, sprite=SHARD, frames="random", blend="additive",
               bright=True, shape=cone(60, 0.1), offset=(0, 0.06, 0), life=(7, 12), dir="away", speed=(0.12, 0.3),
               drag=0.9, gravity=0.015, spin=(-0.6, 0.6), size=[[0, 0.07], [1, 0.03]], size_var=0.3,
               color=[[0, HOT], [0.5, LILAC], [1, VIOLET]], alpha=[[0, 1], [0.6, 0.8], [1, 0]])
    f.particle("faiscas", at=0, burst=10, sprite=SPARK, frames="random", blend="additive", bright=True,
               shape=ring(0.08), offset=(0, 0.08, 0), life=(5, 8), dir="out", speed=(0.1, 0.14), drag=0.88,
               size=[[0, 0.04], [1, 0.015]], color=[[0, HOT], [1, LILAC]], alpha=[[0, 0.9], [1, 0]])
    f.decal("carimbo", at=(0, g - 1), essential=True, search=3, lift=0.015, subdiv=4,
            radius=smooth([[0, 0.3], [T(2), 0.72], [T(5), 0.8], [1, 0.82]]), edge={"noise": 0.0, "soft": 0.1},
            passes=[{"texture": STAMP, "map": "local", "tile": 1.0, "spin": 0.08, "blend": "additive",
                     "color": [[0, HOT], [T(4), LILAC], [1, DEEP]], "alpha": smooth([[0, 1], [0.5, 0.9], [1, 0]])},
                    {"texture": "oldstories:soft_glow", "map": "local", "tile": 1.0, "blend": "additive",
                     "color": [[0, LILAC], [1, DEEP]], "alpha": smooth([[0, 0.35], [1, 0]])}])
    f.sound("som_estalo", at=0, sound="oldstories:fx.arcane_bolt_hit", volume=0.45, pitch_var=0.07)
    return f


def pierce():
    """O acerto que atravessa (rank 5): lascas passando pelo alvo, sem carimbo (o tiro segue)."""
    f = Fx("arcane_bolt_pierce", name="Projétil Arcano: atravessa", radius=0.5, length=9)
    f.particle("lascas", at=0, burst=8, essential=True, sprite=SHARD, frames="random", blend="additive", bright=True,
               shape=sphere(0.15), life=(5, 9), dir="out", speed=(0.06, 0.16), drag=0.88, spin=(-0.6, 0.6),
               size=[[0, 0.06], [1, 0.02]], size_var=0.3, color=[[0, HOT], [1, VIOLET]], alpha=[[0, 1], [1, 0]])
    f.particle("clarao", at=0, burst=1, sprite=GLOW, blend="additive", bright=True, shape=sphere(0.01),
               life=(3, 3), size=[[0, 0.3], [1, 0.12]], color=LILAC, alpha=[[0, 0.6], [1, 0]])
    f.sound("som_estalo", at=0, sound="oldstories:fx.arcane_bolt_hit", volume=0.25, pitch=1.15, pitch_var=0.05)
    return f


def charge():
    """Carga guardada (rank 3+, preso ao conjurador enquanto as cargas estão cheias): uma runa pequena dando a volta
    na altura da mão, devagar. Some quando uma carga é gasta (o servidor solta o efeito)."""
    c = CONST
    L = c["charge_loop"]
    f = Fx("arcane_bolt_charge", name="Projétil Arcano: carga guardada", radius=0.6, length=L + 8, sustain=(0, L),
           hold=L * 2)
    #  uma runa só dando a volta: faixa cilíndrica girando com a runa desenhada num trecho (o resto é preto = nada)
    f.mesh("runa", at=(0, L - 1), essential=True, form="cylinder", segments=24, radius=0.5, height=0.2,
           offset=(0, 0.9, 0), texture=BAND, repeat=(1, 1), spin=c["charge_spin"], blend="additive", bright=True,
           color=HOT, alpha=smooth([[0, 0], [0.1, 0.85], [1, 0.85]]))
    f.particle("poeira", at=(0, L - 1), rate=0.4, sprite=SPARK, frames="random", blend="additive", bright=True,
               shape=ring(0.5), offset=(0, 1.0, 0), life=(6, 9), vortex={"spin": 0.12, "pull": 0.0, "lift": 0.0},
               size=[[0, 0.025], [1, 0.01]], color=LILAC, alpha=[[0, 0.6], [1, 0]])
    f.sound("som_carga", at=0, sound="oldstories:fx.arcane_bolt_charge", volume=0.16, pitch_var=0.04)
    return f


# ================================================================================================== jogo


def skill():
    c = CONST
    return {
        "name": "Projétil Arcano",
        "description": "Uma runa de magia pura, sem elemento: voa reto e passa por qualquer afinidade.",
        "icon": "oldstories:skill_arcane_bolt",
        "cast_style": "oldstories:thrust",
        "cost": {"mana": c["mana"][0]},
        "cooldown_ticks": c["cooldown"][0],
        "charge_fx": "oldstories:arcane_bolt_charge",
        "target": {"type": "self"},
        "phases": {"active": {"ticks": 1}},
        "events": [
            {"phase": "active", "tick": 0, "type": "fx", "fx": "oldstories:arcane_bolt_cast", "at": "caster"},
            {"id": "bolt", "phase": "active", "tick": 0, "type": "projectile", "element": "arcane",
             "damage": {"power": c["power"][0]}, "speed": c["speed"],
             "muzzle": list(c["muzzle"]), "range": c["range"][0],
             "fx": "oldstories:arcane_bolt_flight", "fx_impact": "oldstories:arcane_bolt_impact",
             "fx_pierce": "oldstories:arcane_bolt_pierce"},
        ],
        #  árvore do Mago (docs/CLASSES_MAGO.md 6.1; números da C3)
        "ranks": {
            "max": 5,
            "values": {
                "events.bolt.damage.power": c["power"],
                "cost.mana": c["mana"],
                "cooldown_ticks": c["cooldown"],
                "events.bolt.range": c["range"],
            },
            "milestones": {
                str(c["charges_rank"]): {"charges": 2},
                str(c["pierce_rank"]): {"events.bolt.pierce": 1},
            },
            "notes": {
                str(c["charges_rank"]): "Duas cargas: guarda um segundo disparo (a recarga enche uma por vez).",
                str(c["pierce_rank"]): "Atravessa o primeiro alvo e segue até o próximo.",
            },
        },
    }


def sounds():
    #  soft=1: o usuário achou o cristal estridente (2026-12-21); tinidos mais graves, estalo abafado
    return [
        Sound("arcane_bolt_shot", "arcane", kind="shot", variants=4, brightness=0.7, soft=1.0, gain_db=4.0,
              subtitle=("Runa arcana dispara", "Arcane rune fires")),
        Sound("arcane_bolt_hum", "arcane", kind="loop", variants=1, seconds=2.0, brightness=0.6, soft=1.0,
              subtitle=("Runa arcana zumbe", "Arcane rune hums")),
        Sound("arcane_bolt_hit", "arcane", kind="hit", variants=4, brightness=0.7, soft=1.0,
              subtitle=("Runa arcana se parte", "Arcane rune shatters")),
        Sound("arcane_bolt_charge", "arcane", kind="shot", variants=2, brightness=0.9, soft=1.0, seed=7, gain_db=1.5,
              subtitle=("Carga arcana guardada", "Arcane charge stored")),
    ]


_V = CONST["speed"]
PREVIEW = {
    "arcane_bolt_flight": {"seed": 5, "motion": {"start": (-6.3, 1.4, 0.0), "velocity": (_V, 0.0, 0.0),
                                                 "ticks": CONST["preview_ticks"]},
                           "view": {"yaw": 24, "pitch": 18, "ppb": 34, "center": (0.0, 1.0, 0.0)}},
    "arcane_bolt_impact": {"seed": 5, "view": {"yaw": 32, "pitch": 24, "ppb": 60, "center": (0.0, 0.4, 0.0)},
                           "ground": "#6f8a4a"},
    "arcane_bolt_pierce": {"seed": 5, "view": {"yaw": 30, "pitch": 16, "ppb": 70, "center": (0.0, 0.3, 0.0)}},
    "arcane_bolt_cast": {"seed": 5, "view": {"yaw": 30, "pitch": 16, "ppb": 60, "center": (0.6, 1.3, 0.0)}},
    "arcane_bolt_charge": {"seed": 5, "view": {"yaw": 20, "pitch": 22, "ppb": 70, "center": (0.0, 1.0, 0.0)}},
}


# ================================================================================================== texturas


def _additive(v, rgb_core=(1.0, 1.0, 1.0), rgb_halo=None, halo=None):
    """Máscaras 0..1 -> RGBA aditivo (preto onde é transparente): o traço em `rgb_core`, o halo em `rgb_halo`."""
    out = np.zeros(v.shape + (3,), np.float32)
    if halo is not None:
        out += halo[..., None] * np.asarray(rgb_halo, np.float32)
    out = np.maximum(out, v[..., None] * np.asarray(rgb_core, np.float32))
    arr = (np.clip(out, 0, 1) * 255).round().astype(np.uint8)
    return Image.fromarray(np.dstack([arr, np.full(v.shape, 255, np.uint8)]), "RGBA")


def _sprite(v):
    """Máscara 0..1 -> RGBA branco com alfa = máscara (sprite de partícula; a cor vem da camada)."""
    a = (np.clip(v, 0, 1) * 255).round().astype(np.uint8)
    return Image.fromarray(np.dstack([np.full(v.shape, 255, np.uint8)] * 3 + [a]), "RGBA")


def _strokes(size, lines, width, scale=8):
    """Desenha traços (lista de polilinhas em coordenadas 0..1) grandes e reduz: máscara 0..1 lisa."""
    S = size * scale
    img = Image.new("L", (S, S), 0)
    d = ImageDraw.Draw(img)
    for pts in lines:
        d.line([(x * S, y * S) for x, y in pts], fill=255, width=int(width * S), joint="curve")
        for x, y in (pts[0], pts[-1]):
            r = width * S / 2
            d.ellipse((x * S - r, y * S - r, x * S + r, y * S + r), fill=255)
    return np.asarray(img.resize((size, size), Image.LANCZOS), np.float32) / 255.0


#  a runa do voo: um esteio vertical, um losango atravessado e dois ganchos (lê "escrita" de longe, sem letra real)
RUNE_BOLT = [
    [(0.5, 0.12), (0.5, 0.88)],
    [(0.5, 0.3), (0.72, 0.5), (0.5, 0.7), (0.28, 0.5), (0.5, 0.3)],
    [(0.28, 0.5), (0.18, 0.36)],
    [(0.72, 0.5), (0.82, 0.64)],
]

#  runas pequenas (glifos do caminho, carimbo, carga): variações de traço reto
RUNES = [
    [[(0.5, 0.15), (0.5, 0.85)], [(0.5, 0.35), (0.78, 0.18)], [(0.5, 0.55), (0.22, 0.38)]],
    [[(0.3, 0.15), (0.3, 0.85)], [(0.3, 0.15), (0.72, 0.45), (0.3, 0.6)]],
    [[(0.25, 0.2), (0.75, 0.8)], [(0.75, 0.2), (0.25, 0.8)], [(0.5, 0.1), (0.5, 0.9)]],
    [[(0.5, 0.15), (0.8, 0.5), (0.5, 0.85), (0.2, 0.5), (0.5, 0.15)], [(0.5, 0.15), (0.5, 0.85)]],
]


def rune_bolt_texture(n=64):
    """A runa do voo (aditiva, para a `light`): traço branco grosso e um halo lilás em volta."""
    v = _strokes(n, RUNE_BOLT, 0.09)
    halo = np.asarray(Image.fromarray((v * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(n * 0.06)),
                      np.float32) / 255.0
    halo = np.clip(halo * 2.4, 0, 1) * 0.95
    lilac = tuple(int(LILAC[i:i + 2], 16) / 255 for i in (1, 3, 5))
    y, x = np.mgrid[0:n, 0:n] + 0.5
    edge = np.clip((0.5 - np.hypot(x - n / 2, y - n / 2) / n) / 0.06, 0, 1)    # nada encostando na borda do quadro
    return _additive(v * edge, (1.0, 1.0, 1.0), lilac, halo * edge)


def mote_frames(s=16):
    """Glifos pequenos (sprites): as runas de `RUNES`, traço médio."""
    return [_sprite(np.clip(_strokes(s, r, 0.13) * 1.2, 0, 1)) for r in RUNES]


def shard_frames(n=4, s=12, seed=11):
    """Lascas da runa: triângulos finos e angulosos, cada um com um corte."""
    rng = np.random.default_rng(seed)
    out = []
    for _ in range(n):
        S = s * 8
        img = Image.new("L", (S, S), 0)
        d = ImageDraw.Draw(img)
        a0 = rng.uniform(0, math.tau)
        pts = []
        for k, r in enumerate((0.46, 0.18, 0.4)):
            a = a0 + k * math.tau / 3 + rng.uniform(-0.3, 0.3)
            pts.append((S / 2 + math.cos(a) * r * S, S / 2 + math.sin(a) * r * S))
        d.polygon(pts, fill=255)
        v = np.asarray(img.resize((s, s), Image.LANCZOS), np.float32) / 255.0
        out.append(_sprite(np.clip(v * 1.2, 0, 1)))
    return out


def thread_texture(w=16, h=32):
    """O fio (aditivo; u atravessa, v corre): miolo fino e liso, um brilho largo e fraco e um pulso suave."""
    u = (np.arange(w) + 0.5) / w
    v = (np.arange(h) + 0.5) / h
    U, V = np.meshgrid(u, v)
    line = np.clip(1 - np.abs(U - 0.5) / 0.1, 0, 1)
    glow = np.clip(1 - np.abs(U - 0.5) / 0.5, 0, 1) ** 2 * 0.3
    pulse = 0.75 + 0.25 * np.sin(2 * math.pi * V)
    a = np.clip((line * 1.1 + glow) * pulse, 0, 1)
    return _additive(a, (1.0, 0.97, 1.0))


def stamp_texture(n=128):
    """O carimbo rúnico (aditivo, para o decalque): aro duplo, oito runas pequenas entre os aros, a runa do voo no
    centro."""
    S = n * 4
    img = Image.new("L", (S, S), 0)
    d = ImageDraw.Draw(img)
    c = S / 2
    for fr, w in ((0.95, 0.04), (0.72, 0.03)):
        r = c * fr
        d.ellipse((c - r, c - r, c + r, c + r), outline=255, width=int(w * S))
    big = np.asarray(img, np.float32) / 255.0
    rune_px = int(S * 0.15)
    for k in range(8):
        a = k * math.tau / 8
        m = _strokes(rune_px, RUNES[k % len(RUNES)], 0.17, scale=2)
        tile = Image.fromarray((m * 255).astype(np.uint8)).rotate(-math.degrees(a) - 90, resample=Image.BILINEAR)
        m = np.asarray(tile, np.float32) / 255.0
        cx, cy = c + math.cos(a) * c * 0.835, c + math.sin(a) * c * 0.835
        x0, y0 = int(cx - rune_px / 2), int(cy - rune_px / 2)
        big[y0:y0 + rune_px, x0:x0 + rune_px] = np.maximum(big[y0:y0 + rune_px, x0:x0 + rune_px], m)
    center = _strokes(int(S * 0.5), RUNE_BOLT, 0.1, scale=2)
    o = int(S * 0.25)
    big[o:o + center.shape[0], o:o + center.shape[1]] = np.maximum(big[o:o + center.shape[0], o:o + center.shape[1]],
                                                                   center)
    v = np.asarray(Image.fromarray((big * 255).astype(np.uint8)).resize((n, n), Image.LANCZOS), np.float32) / 255.0
    halo = np.asarray(Image.fromarray((v * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(n * 0.02)),
                      np.float32) / 255.0 * 0.5
    y, x = np.mgrid[0:n, 0:n] + 0.5
    v = np.where(np.hypot(x - n / 2, y - n / 2) / (n / 2) > 0.995, 0, v)
    return _additive(np.clip(v * 1.15, 0, 1), (1.0, 1.0, 1.0), (1.0, 1.0, 1.0), halo)


def band_texture(w=128, h=16):
    """A faixa da runa da carga (aditiva; u dá a volta, v sobe): uma runa só num trecho, com halo lilás."""
    m = _strokes(h, RUNES[3], 0.16)
    v = np.zeros((h, w), np.float32)
    v[:, 8:8 + h] = m
    halo = np.asarray(Image.fromarray((v * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(1.5)),
                      np.float32) / 255.0
    lilac = tuple(int(LILAC[i:i + 2], 16) / 255 for i in (1, 3, 5))
    return _additive(v, (1.0, 1.0, 1.0), lilac, np.clip(halo * 2.0, 0, 1) * 0.8)


def textures():
    #  os sprites antigos continuam saindo daqui (a Explosão e a Barreira também os usam, até a vez delas)
    return {"rune_shard": shard_frames(), "rune_mote": mote_frames(), "arcane_spark": arcane_legacy.spark_frames(),
            "arcane_core": arcane_legacy.core_frames(), "arcane_rune": arcane_legacy.rune_frames()}


def world_textures():
    return {"fx/rune_bolt": rune_bolt_texture(), "fx/rune_thread": thread_texture(), "fx/rune_stamp": stamp_texture(),
            "fx/rune_band": band_texture()}
