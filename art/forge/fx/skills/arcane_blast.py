"""Explosão Arcana (`arcane_blast`), C4 da reforma do Mago (docs/CLASSES_MAGO.md 6.1; ficha em
`art/forge/fichas/skill_arcane_blast.md`): um **selo rúnico**. O Mago carimba no chão um selo grande, com o traço
do carimbo do Projétil, e o detona em dois tempos. No **pulso** o selo se parte em lascas rúnicas que correm até a
borda empurrando o enxame; no **eco** as lascas voltam ao centro, puxam de leve e o selo se fecha num clarão.

Jogo (`skill()`), por rank (calibrado na C3, `art/forge/lab/propostas/mage.json`): dois golpes em área de 35 → 44%
do Poder Mágico, mana 14 → 16, recarga 7 → 6 s, raio 4 → 4,5 → 5 nos ranks 4 e 5; rank 3: empurra mais e o eco
quase não puxa; rank 5: Lento II por 1,5 s em quem o pulso pegou.

Visual (`fx()`), tudo luz somada, paleta do Projétil, tudo das mesmas constantes:
- `arcane_blast_cast` (preso ao conjurador, durante a conjuração): o selo abrindo no chão com o raio exato (a
  telegrafia), a faixa de runas da borda girando, poeira rúnica subindo.
- `arcane_blast_pulse` (pontual, no começo da fase ativa): o selo se parte (clarão, rachaduras), anel e lascas até a
  borda, as lascas pairando lá; o selo reacende e, no fim do eco, se fecha num clarão.
- `arcane_blast_echo` (pontual, no tick `echo`): as lascas voltam da borda ao centro com um anel lilás fechando.
"""
from __future__ import annotations

import math

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

from forge.fx.skills import arcane_bolt as bolt
from forge.fx.skills import arcane_legacy
from forge.fx.v2 import Fx, disc, point, ring, smooth
from forge.sound import Sound

CONST = {
    "radius": 4.0,          # raio de projeto (rank 1): o dos efeitos; os ranks 4 e 5 escalam pelo `radii`
    "radii": [4.0, 4.0, 4.0, 4.5, 5.0],   # raio por rank (fim baixado: os ranks 4 e 5 dão área, não dano)
    "height": 3.0,
    "power": [35, 38, 41, 42, 44],        # % do Poder Mágico por golpe (são dois), por rank
    "mana": [14, 14, 15, 15, 16],
    "cooldown": [140, 130, 120, 120, 120],
    "push_rank": 3,         # a partir deste rank: empurra mais e o eco quase não puxa
    "slow_rank": 5,         # a partir deste rank: Lento II em quem o pulso pegou
    "slow_ticks": 30,
    "cast": 10,             # conjuração
    "echo": 12,             # tick do eco na fase ativa (acima da invulnerabilidade de 10 ticks: o dano acerta de novo)
    "active": 16,           # fase ativa: o eco ainda corre 4 ticks
    "recover": 8,
    "pulse_ticks": 5,       # o anel do pulso leva isso para chegar à borda
    "echo_ticks": 4,        # o do eco, da borda ao centro (o selo se fecha no fim)
    "seal_grow": 6,         # o selo da telegrafia abre em tantos ticks
    "cast_tail": 2,         # o selo da conjuração se apaga e o do pulso assume
    "crack_ticks": 3,       # as rachaduras do pulso ficam acesas
    "shard_drag": 0.62,     # as lascas do pulso freiam e param na borda
}

GLOW = "oldstories:fx_glow"
SPARK = bolt.SPARK
SHARD = bolt.SHARD
MOTE = bolt.MOTE
SEAL = "oldstories:rune_seal"            # textures/fx/rune_seal.png (aros, estrela, runa do centro)
SEAL_BAND = "oldstories:rune_seal_band"  # a faixa de runas entre os aros (gira)
CRACKS = "oldstories:rune_seal_cracks"   # as rachaduras do pulso
WASH = "oldstories:arcane_wash"          # branco liso: o decalque do anel só revela o disco e acende a borda

HOT = bolt.HOT
LILAC = bolt.LILAC
VIOLET = bolt.VIOLET
DEEP = bolt.DEEP


# ================================================================================================== efeitos


def fx():
    return [cast(), pulse(), echo()]


def _shard_speed():
    """Velocidade inicial das lascas do pulso: com o arrasto, chegam a ~0,95 do raio e param lá."""
    c = CONST
    d = c["shard_drag"]
    return (c["radius"] * 0.95 - 0.35) * (1 - d) / d          # o arrasto vem antes do passo: soma v·d/(1-d)


def cast():
    """Conjuração (preso ao conjurador): o selo com o raio exato abrindo e acendendo, a faixa de runas girando."""
    c = CONST
    n = c["cast"]
    g = c["seal_grow"]
    k = n + c["cast_tail"]
    r = c["radius"]
    T = lambda tick: round(tick / (k - 1), 4)
    #  segurado até o servidor soltar (fim da conjuração) ou parar (interrompida); `hold` é a reserva
    f = Fx("arcane_blast_cast", name="Explosão Arcana: conjuração", radius=r, length=k, sustain=(g, n), hold=20)
    f.decal("selo", at=(0, k - 1), essential=True, radius=smooth([[0, 0.12], [T(g), 1.0], [1, 1.0]]),
            edge={"noise": 0.0, "soft": 0.06}, subdiv=4,
            passes=[{"texture": SEAL, "map": "local", "tile": 1.0, "blend": "additive",
                     "color": [[0, DEEP], [T(g), VIOLET], [T(n), LILAC], [1, LILAC]],
                     "alpha": smooth([[0, 0], [T(2), 0.7], [T(n - 1), 0.9], [1, 0.2]])},
                    {"texture": SEAL_BAND, "map": "local", "tile": 1.0, "spin": 0.03, "blend": "additive",
                     "color": [[0, VIOLET], [T(n), LILAC], [1, LILAC]],
                     "alpha": smooth([[0, 0], [T(g), 0.8], [T(n - 1), 0.95], [1, 0.2]])},
                    {"texture": WASH, "map": "local", "tile": 1.0, "blend": "additive", "color": DEEP,
                     "alpha": smooth([[0, 0], [T(g), 0.18], [T(n - 1), 0.25], [1, 0]])}])
    f.particle("poeira_borda", at=(2, n - 1), rate=[[0, 1], [1, 5]], sprite=MOTE, frames="random", blend="additive",
               bright=True, shape=ring(r * 0.93), offset=(0, 0.1, 0), life=(8, 12), dir="up", speed=(0.03, 0.07),
               drag=0.92, spin=(-0.2, 0.2), roll=True, size=[[0, 0.13], [1, 0.07]], color=[[0, HOT], [1, LILAC]],
               alpha=smooth([[0, 0], [0.2, 0.9], [1, 0]]))
    f.particle("lascas_pernas", at=(0, n - 1), rate=[[0, 0.6], [1, 2.4]], sprite=SHARD, frames="random",
               blend="additive", bright=True, shape=disc(0.45), offset=(0, 0.1, 0), life=(12, 18), dir="up",
               speed=(0.04, 0.08), spin=(-0.3, 0.3), size=[[0, 0.07], [1, 0.03]], color=[[0, HOT], [1, LILAC]],
               alpha=smooth([[0, 0], [0.25, 0.9], [1, 0]]))
    f.particle("faiscas", at=(g, n - 1), rate=2, sprite=SPARK, frames="random", blend="additive", bright=True,
               shape=disc(r * 0.8), offset=(0, 0.1, 0), life=(10, 14), dir="up", speed=(0.02, 0.05),
               size=[[0, 0.05], [1, 0.02]], color=[[0, HOT], [1, VIOLET]], alpha=smooth([[0, 0], [0.3, 0.7], [1, 0]]))
    f.sound("som_carga", at=(0, n - 1), loop=True, sound="oldstories:fx.arcane_blast_charge", volume=0.5)
    return f


def pulse():
    """Pulso (pontual, começo da fase ativa): o selo se parte, anel e lascas até a borda, lascas pairando; o selo
    reacende entre os golpes e se fecha num clarão no fim do eco."""
    c = CONST
    r = c["radius"]
    e = c["echo"]
    p = c["pulse_ticks"]
    q = c["echo_ticks"]
    ck = c["crack_ticks"]
    close = e + q                                                   # o selo se fecha aqui
    k = close + 8
    T = lambda tick: round(tick / (k - 1), 4)
    f = Fx("arcane_blast_pulse", name="Explosão Arcana: pulso", radius=r, length=k)

    #  o selo: estoura (traço some, rachaduras acendem), reacende lilás, fecha num clarão branco e apaga
    f.decal("selo", at=(0, k - 1), essential=True, radius=1.0, edge={"noise": 0.0, "soft": 0.06}, subdiv=4,
            passes=[{"texture": SEAL, "map": "local", "tile": 1.0, "blend": "additive",
                     "color": [[0, HOT], [T(2), DEEP], [T(e), VIOLET], [T(close - 1), LILAC], [T(close), HOT],
                               [1, VIOLET]],
                     "alpha": smooth([[0, 1.0], [T(1), 0.15], [T(p + 2), 0.2], [T(e), 0.6], [T(close - 1), 0.7],
                                      [T(close), 1.0], [T(close + 2), 0.8], [1, 0]])},
                    {"texture": SEAL_BAND, "map": "local", "tile": 1.0, "spin": 0.07, "blend": "additive",
                     "color": [[0, HOT], [T(2), DEEP], [T(e), VIOLET], [T(close - 1), LILAC], [T(close), HOT],
                               [1, VIOLET]],
                     "alpha": smooth([[0, 0.9], [T(1), 0.1], [T(p + 2), 0.2], [T(e), 0.65], [T(close), 1.0],
                                      [1, 0]])},
                    {"texture": CRACKS, "map": "local", "tile": 1.0, "blend": "additive",
                     "color": [[0, HOT], [T(ck), LILAC], [1, VIOLET]],
                     "alpha": smooth([[0, 1.0], [T(ck), 0.9], [T(ck + 4), 0], [1, 0]])}])

    # ---------------------------------------------------------------- pulso (tick 0): para fora
    #  o decalque não escala a textura, só a máscara: o anel é a borda da máscara (`rim`) enquanto o raio cresce
    f.decal("anel_pulso", at=(0, p + 2), essential=True,
            radius=smooth([[0, 0.1], [round(p / (p + 2), 4), 1.03], [1, 1.03]]),
            edge={"noise": 0.0, "soft": 0.1}, rim={"width": 0.5, "color": HOT}, subdiv=4,
            passes=[{"texture": WASH, "map": "local", "tile": 1.0, "blend": "additive", "color": VIOLET,
                     "alpha": smooth([[0, 0.3], [0.7, 0.18], [1, 0]])},
                    {"texture": WASH, "map": "local", "tile": 1.0, "blend": "additive", "color": "#000000",
                     "rim": "tint", "alpha": smooth([[0, 1], [0.75, 1], [1, 0]])}])
    f.particle("clarao", at=0, burst=1, sprite=GLOW, blend="additive", bright=True, shape=point(),
               offset=(0, 0.3, 0), life=(6, 6), size=[[0, 0.8], [0.25, 2.4], [1, 0.5]],
               color=[[0, HOT], [1, LILAC]], alpha=[[0, 0.95], [1, 0]])
    #  as lascas do selo: correm com o anel, freiam na borda e pairam girando até o eco as trazer de volta
    v = round(_shard_speed(), 3)
    f.particle("lascas", at=0, burst=40, essential=True, sprite=SHARD, frames="random", blend="additive",
               bright=True, shape=ring(0.35), offset=(0, 0.35, 0), life=(e + 1, e + 3), dir="out",
               speed=(v * 0.96, v * 1.04), drag=c["shard_drag"], spin=(-0.35, 0.35),
               size=[[0, 0.26], [0.4, 0.2], [1, 0.17]], size_var=0.25, color=[[0, HOT], [0.3, LILAC], [1, VIOLET]],
               alpha=[[0, 1], [0.85, 0.9], [1, 0]])
    f.particle("leque", at=0, burst=18, sprite=SHARD, frames="random", blend="additive", bright=True,
               shape=ring(0.4), offset=(0, 0.3, 0), life=(10, 16), dir="up", spread=0.9, speed=(0.15, 0.4),
               drag=0.88, gravity=0.02, spin=(-0.5, 0.5), size=[[0, 0.1], [1, 0.04]], size_var=0.3,
               color=[[0, HOT], [1, VIOLET]], alpha=[[0, 1], [1, 0]])
    f.particle("faiscas", at=0, burst=24, sprite=SPARK, frames="random", blend="additive", bright=True,
               shape=ring(0.4), offset=(0, 0.2, 0), life=(8, 12), dir="out", speed=(0.2, 0.5), drag=0.85,
               size=[[0, 0.06], [1, 0.015]], color=[[0, HOT], [1, LILAC]], alpha=[[0, 1], [1, 0]])
    f.camera_shake("batida", at=(0, 8), intensity=smooth([[0, 0.5], [1, 0]]), range=(2, 8), freq=10, roll=0.1)
    f.sound("som_pulso", at=0, sound="oldstories:fx.arcane_blast_pulse", volume=0.75, pitch_var=0.05)
    f.sound("som_sino", at=0, sound="minecraft:block.amethyst_block.chime", volume=0.25, pitch=0.5)

    # ---------------------------------------------------------------- entre os golpes: poeira rúnica puxada para dentro
    f.particle("puxa", at=(p + 1, e - 1), rate=[[0, 1], [1, 4]], sprite=MOTE, frames="random", blend="additive",
               bright=True, shape=ring(r * 0.9), offset=(0, 0.15, 0), life=(7, 10), dir="in", speed=(0.06, 0.14),
               drag=0.95, spin=(-0.2, 0.2), roll=True, size=[[0, 0.1], [1, 0.05]], color=[[0, LILAC], [1, VIOLET]],
               alpha=smooth([[0, 0], [0.3, 0.8], [1, 0]]))

    # ---------------------------------------------------------------- o selo se fecha (fim do eco)
    f.particle("fecha", at=close, burst=1, sprite=GLOW, blend="additive", bright=True, shape=point(),
               offset=(0, 0.3, 0), life=(5, 5), size=[[0, 0.4], [0.3, 1.4], [1, 0.3]],
               color=[[0, HOT], [1, LILAC]], alpha=[[0, 1], [1, 0]])
    f.particle("runas_sobem", at=close, burst=10, sprite=MOTE, frames="random", blend="additive", bright=True,
               shape=disc(0.6), offset=(0, 0.2, 0), life=(12, 18), dir="up", speed=(0.05, 0.12), drag=0.94,
               spin=(-0.2, 0.2), roll=True, size=[[0, 0.14], [1, 0.07]], color=[[0, HOT], [1, LILAC]],
               alpha=smooth([[0, 1], [1, 0]]))
    return f


def echo():
    """Eco (pontual, no tick `echo` da fase ativa): as lascas voltam da borda ao centro com um anel lilás fechando."""
    c = CONST
    r = c["radius"]
    q = c["echo_ticks"]
    f = Fx("arcane_blast_echo", name="Explosão Arcana: eco", radius=r, length=q + 6)
    f.decal("anel_eco", at=(0, q + 1), essential=True,
            radius=smooth([[0, 1.03], [round(q / (q + 1), 4), 0.08], [1, 0.08]]),
            edge={"noise": 0.0, "soft": 0.1}, rim={"width": 0.45, "color": LILAC}, subdiv=4,
            passes=[{"texture": WASH, "map": "local", "tile": 1.0, "blend": "additive", "color": DEEP,
                     "alpha": smooth([[0, 0.05], [0.4, 0.22], [1, 0]])},
                    {"texture": WASH, "map": "local", "tile": 1.0, "blend": "additive", "color": "#000000",
                     "rim": "tint", "alpha": smooth([[0, 0.9], [0.7, 1], [1, 0]])}])
    f.particle("lascas", at=0, burst=36, essential=True, sprite=SHARD, frames="random", blend="additive",
               bright=True, shape=ring(r * 0.95), offset=(0, 0.35, 0), life=(q, q), dir="in",
               speed=(r * 0.92 / q, r * 0.92 / q), drag=1.0, spin=(-0.5, 0.5),
               size=[[0, 0.17], [1, 0.24]], size_var=0.25, color=[[0, VIOLET], [0.5, LILAC], [1, HOT]],
               alpha=[[0, 0.9], [0.8, 1], [1, 0]])
    f.particle("rastro", at=0, burst=20, sprite=SPARK, frames="random", blend="additive", bright=True,
               shape=ring(r * 0.9), offset=(0, 0.25, 0), life=(6, 9), dir="in", speed=(0.25, 0.5), drag=0.9,
               size=[[0, 0.05], [1, 0.015]], color=[[0, LILAC], [1, VIOLET]], alpha=[[0, 0.9], [1, 0]])
    f.sound("som_eco", at=0, sound="oldstories:fx.arcane_blast_echo", volume=0.6, pitch_var=0.05)
    return f


# ================================================================================================== jogo


def skill():
    c = CONST
    h = c["height"]
    r0 = c["radii"][0]
    pw = c["power"][0]
    return {
        "name": "Explosão Arcana",
        "description": "Um selo rúnico aos pés que estoura em dois tempos: empurra quem encostou e o eco puxa de volta.",
        "icon": "oldstories:skill_arcane_blast",
        "cast_style": "oldstories:slam",
        "cost": {"mana": c["mana"][0]},
        "cooldown_ticks": c["cooldown"][0],
        "target": {"type": "self", "radius": r0, "height": h},
        "phases": {
            "cast": {"ticks": c["cast"], "interruptible": True, "fx": "oldstories:arcane_blast_cast", "on": "caster",
                     "radius": r0},
            "active": {"ticks": c["active"]},
            "recover": {"ticks": c["recover"]},
        },
        "events": [
            {"id": "pulse_fx", "phase": "active", "tick": 0, "type": "fx", "fx": "oldstories:arcane_blast_pulse",
             "at": "caster", "radius": r0},
            #  pulso: dano e empurrão para fora, mais forte perto do centro, uma vez por alvo
            {"id": "pulse_hit", "phase": "active", "tick": 0, "type": "damage", "shape": "area", "height": h,
             "amount": {"power": pw}, "element": "arcane", "damage_type": "oldstories:spell", "hit_interval": 200},
            {"id": "pulse_push", "phase": "active", "tick": 0, "type": "push", "shape": "area", "height": h,
             "strength": [[0, 0.5], [1, 0.2]], "lift": [[0, 0.12], [1, 0.05]], "max_speed": 0.55,
             "hit_interval": 200},
            {"id": "echo_fx", "phase": "active", "tick": c["echo"], "type": "fx", "fx": "oldstories:arcane_blast_echo",
             "at": "caster", "radius": r0},
            #  eco: o mesmo dano e puxão para o centro, zero junto do conjurador
            {"id": "echo_hit", "phase": "active", "tick": c["echo"], "type": "damage", "shape": "area", "height": h,
             "amount": {"power": pw}, "element": "arcane", "damage_type": "oldstories:spell", "hit_interval": 200},
            {"id": "echo_pull", "phase": "active", "tick": c["echo"], "type": "pull", "shape": "area", "height": h,
             "strength": [[0, 0.0], [0.4, 0.1], [1, 0.2]], "max_speed": 0.35, "hit_interval": 200},
        ],
        #  árvore do Mago (docs/CLASSES_MAGO.md 6.1; números da C3)
        "ranks": {
            "max": 5,
            "values": {
                "events.pulse_hit.amount.power": c["power"],
                "events.echo_hit.amount.power": c["power"],
                "cost.mana": c["mana"],
                "cooldown_ticks": c["cooldown"],
                "target.radius": c["radii"],
                "phases.cast.radius": c["radii"],
                "events.pulse_fx.radius": c["radii"],
                "events.echo_fx.radius": c["radii"],
            },
            "milestones": {
                str(c["push_rank"]): {
                    "events.pulse_push.strength": [[0, 0.75], [1, 0.35]],
                    "events.pulse_push.lift": [[0, 0.15], [1, 0.08]],
                    "events.pulse_push.max_speed": 0.8,
                    "events.echo_pull.strength": [[0, 0.0], [0.4, 0.04], [1, 0.08]],
                },
                str(c["slow_rank"]): {
                    "events.pulse_hit.status": {"id": "minecraft:slowness", "ticks": c["slow_ticks"], "amplifier": 1},
                },
            },
            "notes": {
                str(c["push_rank"]): "O pulso empurra mais longe e o eco quase não puxa de volta: afasta de verdade.",
                str(c["slow_rank"]): "Quem o pulso empurra fica com Lento II por 1,5 s.",
            },
        },
    }


def sounds():
    #  soft=1 como o Projétil: o usuário achou o cristal arcano estridente (2026-12-21)
    return [
        Sound("arcane_blast_charge", "arcane", kind="loop", variants=1, seconds=2.0, brightness=0.45, soft=1.0,
              subtitle=("Selo rúnico zumbe", "Rune seal hums")),
        Sound("arcane_blast_pulse", "arcane", kind="hit", variants=4, brightness=0.5, soft=1.0,
              subtitle=("Selo rúnico estoura", "Rune seal bursts")),
        Sound("arcane_blast_echo", "arcane", kind="shot", variants=4, brightness=0.6, soft=1.0, gain_db=6.0,
              subtitle=("Eco rúnico retorna", "Rune echo returns")),
    ]


_VIEW = {"yaw": 30, "pitch": 48, "ppb": 30, "center": (0.0, 0.0, 0.5)}
PREVIEW = {
    "arcane_blast_cast": {"seed": 7, "view": _VIEW, "ground": "#6f8a4a", "area": CONST["radius"]},
    "arcane_blast_pulse": {"seed": 7, "view": _VIEW, "ground": "#6f8a4a", "area": CONST["radius"]},
    "arcane_blast_echo": {"seed": 7, "view": _VIEW, "ground": "#6f8a4a", "area": CONST["radius"]},
}


# ================================================================================================== texturas


def _halo(v, blur, gain):
    img = Image.fromarray((np.clip(v, 0, 1) * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(blur))
    return np.clip(np.asarray(img, np.float32) / 255.0 * gain, 0, 1)


def _finish(big, n, halo_gain=0.45):
    """Máscara grande -> textura aditiva n×n com halo leve, nada encostando na borda do disco."""
    v = np.asarray(Image.fromarray((np.clip(big, 0, 1) * 255).astype(np.uint8)).resize((n, n), Image.LANCZOS),
                   np.float32) / 255.0
    halo = _halo(v, n * 0.008, 1.0) * halo_gain
    y, x = np.mgrid[0:n, 0:n] + 0.5
    out = np.hypot(x - n / 2, y - n / 2) / (n / 2) > 0.995
    v = np.where(out, 0, v)
    halo = np.where(out, 0, halo)
    lilac = tuple(int(LILAC[i:i + 2], 16) / 255 for i in (1, 3, 5))      # traço branco, halo lilás (como a runa)
    return bolt._additive(np.clip(v * 1.15, 0, 1), (1.0, 1.0, 1.0), lilac, halo)


def seal_texture(n=512):
    """O selo (aditivo): aro grosso na borda exata do raio (0,97), aro fino em 0,93 e 0,80 (a faixa de runas mora
    entre eles, textura própria), estrela de seis pontas inscrita, círculo interno e a runa do Projétil no centro."""
    S = n * 2
    img = Image.new("L", (S, S), 0)
    d = ImageDraw.Draw(img)
    c = S / 2

    def circ(fr, w):
        rr = c * fr
        d.ellipse((c - rr, c - rr, c + rr, c + rr), outline=255, width=max(1, int(w * S)))

    circ(0.975, 0.011)
    circ(0.93, 0.005)
    circ(0.80, 0.006)
    circ(0.40, 0.006)
    for rot in (-math.pi / 2, math.pi / 2):                 # estrela de seis pontas = dois triângulos
        pts = [(c + math.cos(rot + k * math.tau / 3) * c * 0.80, c + math.sin(rot + k * math.tau / 3) * c * 0.80)
               for k in range(3)]
        d.line(pts + pts[:1], fill=255, width=int(0.006 * S))
    for k in range(6):                                      # um ponto em cada ponta da estrela
        a = -math.pi / 2 + k * math.tau / 6
        x, y = c + math.cos(a) * c * 0.80, c + math.sin(a) * c * 0.80
        rr = S * 0.012
        d.ellipse((x - rr, y - rr, x + rr, y + rr), fill=255)
    big = np.asarray(img, np.float32) / 255.0
    cs = int(S * 0.32)                                      # a runa do voo, grande, no centro
    m = bolt._strokes(cs, bolt.RUNE_BOLT, 0.075, scale=2)
    o = int(c - cs / 2)
    big[o:o + cs, o:o + cs] = np.maximum(big[o:o + cs, o:o + cs], m)
    for k in range(3):                                      # três runas entre o círculo interno e a estrela
        a = math.pi / 6 + k * math.tau / 3
        rp = int(S * 0.1)
        mm = bolt._strokes(rp, bolt.RUNES[k], 0.14, scale=2)
        tile = Image.fromarray((mm * 255).astype(np.uint8)).rotate(-math.degrees(a) - 90, resample=Image.BILINEAR)
        mm = np.asarray(tile, np.float32) / 255.0
        cx, cy = c + math.cos(a) * c * 0.53, c + math.sin(a) * c * 0.53
        x0, y0 = int(cx - rp / 2), int(cy - rp / 2)
        big[y0:y0 + rp, x0:x0 + rp] = np.maximum(big[y0:y0 + rp, x0:x0 + rp], mm)
    return _finish(big, n)


def seal_band_texture(n=512, count=18):
    """A faixa de runas do selo (aditiva): `count` runas pequenas viradas para o centro, entre os aros 0,80 e 0,93."""
    S = n * 2
    big = np.zeros((S, S), np.float32)
    c = S / 2
    rp = int(S * 0.055)
    for k in range(count):
        a = k * math.tau / count
        mm = bolt._strokes(rp, bolt.RUNES[k % len(bolt.RUNES)], 0.15, scale=2)
        tile = Image.fromarray((mm * 255).astype(np.uint8)).rotate(-math.degrees(a) - 90, resample=Image.BILINEAR)
        mm = np.asarray(tile, np.float32) / 255.0
        cx, cy = c + math.cos(a) * c * 0.865, c + math.sin(a) * c * 0.865
        x0, y0 = int(cx - rp / 2), int(cy - rp / 2)
        big[y0:y0 + rp, x0:x0 + rp] = np.maximum(big[y0:y0 + rp, x0:x0 + rp], mm)
    return _finish(big, n)


def cracks_texture(n=512, count=9, seed=23):
    """As rachaduras do pulso (aditivas): `count` riscos quebrados do centro até a borda, com galhos curtos."""
    rng = np.random.default_rng(seed)
    S = n * 2
    img = Image.new("L", (S, S), 0)
    d = ImageDraw.Draw(img)
    c = S / 2
    for k in range(count):
        a = k * math.tau / count + rng.uniform(-0.2, 0.2)
        pts = [(c + math.cos(a) * c * 0.1, c + math.sin(a) * c * 0.1)]
        rr = 0.1
        while rr < 0.95:
            rr = min(0.96, rr + rng.uniform(0.08, 0.16))
            a += rng.uniform(-0.18, 0.18)
            pts.append((c + math.cos(a) * c * rr, c + math.sin(a) * c * rr))
            if rng.random() < 0.35:                         # galho curto
                b = a + rng.choice((-1, 1)) * rng.uniform(0.3, 0.6)
                rb = rr + rng.uniform(0.06, 0.12)
                d.line([pts[-1], (c + math.cos(b) * c * rb, c + math.sin(b) * c * rb)], fill=200,
                       width=int(0.004 * S))
        w = int(0.007 * S)
        d.line(pts, fill=255, width=w, joint="curve")
    big = np.asarray(img, np.float32) / 255.0
    return _finish(big, n, halo_gain=0.6)


def textures():
    #  sprites do Projétil (o mesmo arquivo; quem instala por último escreve igual)
    return {"rune_shard": bolt.shard_frames(), "rune_mote": bolt.mote_frames(),
            "arcane_spark": arcane_legacy.spark_frames()}


def world_textures():
    return {"fx/rune_seal": seal_texture(), "fx/rune_seal_band": seal_band_texture(),
            "fx/rune_seal_cracks": cracks_texture(), "fx/arcane_wash": arcane_legacy.wash_texture()}
