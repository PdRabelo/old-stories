"""Skill de teste do passo 4 da FORJA_EFEITOS_V2 (skills no servidor): uma zona que nasce no chão da mira, anda
devagar (errante), puxa de leve, deixa lento e fere a cada 5 ticks quem está dentro. Não é skill de classe:
conjura-se com `/oldstories skill test oldstories:v2_test_zone`.

O que ela confere no jogo:
- linha do tempo (conjuração de 1 s com telegrafia, fase ativa de 5 s, recuperação);
- zona (`SpellZone`) sincronizada, com visual de sustentação que dura o que a zona durar e toca a saída quando
  ela some; zona que anda (o visual desliza junto);
- dano por tick com o tipo `oldstories:vortex` (tag `bypasses_cooldown`: 4 acertos por segundo, que o jogo
  ignoraria sem a tag) e cadência por alvo (`hit_interval`);
- puxão (com giro) e status (lentidão);
- regra de afetar: o conjurador e outros jogadores não são afetados; mobs sim.

Visual e comportamento saem das mesmas constantes (`CONST`): o dano começa no tick em que a zona nasce.
"""
from forge.fx.v2 import Fx, disc, ring, smooth

CONST = {
    "radius": 3.0,         # área de jogo = raio de projeto dos visuais
    "cast": 20,            # conjuração (telegrafia no chão)
    "active": 100,         # zona viva
    "recover": 10,
    "hit_every": 5,        # dano e cadência por alvo
    "pull_every": 2,
    # visual da zona: nasce (0..9), trecho que se repete enquanto a zona existe (10..49), saída (50..59)
    "zone_sustain": (10, 50),
    "zone_length": 60,
    "telegraph_sustain": (0, 20),
}

SPARK = "oldstories:veil_spark"
GLOW = "oldstories:fx_glow"


def fx():
    c = CONST
    r = c["radius"]
    a, b = c["zone_sustain"]
    z = Fx("v2_test_zone", name="Teste V2: zona", radius=r, length=c["zone_length"], sustain=(a, b))
    z.particle("brota", at=0, burst=40, sprite=GLOW, blend="additive", frames="random",
               shape=ring(0.3), offset=(0, 0.1, 0), life=(14, 18), dir="out", speed=(0.38, 0.44), drag=0.85,
               size=[[0, 0.3], [1, 0.1]], color=[[0, "#ffffff"], [1, "#7fd8ff"]], alpha=[[0, 1], [1, 0]])
    z.particle("borda", at=(4, b - 1), rate=8, essential=True, sprite=GLOW, blend="additive", frames="random",
               shape=ring(r), offset=(0, 0.1, 0), life=(10, 14), dir="up", speed=(0.015, 0.03),
               size=[[0, 0.1], [0.3, 0.28], [1, 0.08]],
               color=[[0, "#c8f4ff"], [1, "#7a5cff"]], alpha=smooth([[0, 0], [0.25, 0.85], [1, 0]]))
    z.particle("dentro", at=(4, b - 1), rate=3, sprite=SPARK, blend="additive", frames="life",
               shape=disc(r * 0.92), offset=(0, 0.1, 0), life=(16, 22), dir="up", speed=(0.03, 0.06),
               vortex={"spin": 0.05, "pull": 0.0, "lift": 0.0}, drag=0.97,
               size=[[0, 0.14], [1, 0.05]], color=[[0, "#ffffff"], [1, "#6fb6ff"]], alpha=[[0, 1], [1, 0]])
    z.particle("saida", at=b, burst=32, sprite=GLOW, blend="additive", frames="random",
               shape=ring(r), offset=(0, 0.1, 0), life=(10, 12), dir="in", speed=(0.2, 0.26), drag=0.88,
               size=[[0, 0.25], [1, 0.05]], color=[[0, "#c8f4ff"], [1, "#4f3cff"]], alpha=[[0, 0.9], [1, 0]])
    z.sound("som_brota", at=0, sound="minecraft:block.respawn_anchor.charge", volume=0.7, pitch=1.3,
            pitch_var=0.05)
    z.sound("som_zumbido", at=(a, b - 1), every=20, sound="minecraft:block.beacon.ambient", volume=0.6,
            pitch=1.4, pitch_var=0.05)
    z.sound("som_saida", at=b, sound="minecraft:block.beacon.deactivate", volume=0.6, pitch=1.5)

    ta, tb = c["telegraph_sustain"]
    t = Fx("v2_test_telegraph", name="Teste V2: telegrafia", radius=r, length=tb + 4, sustain=(ta, tb))
    t.particle("anel", at=(ta, tb - 1), rate=6, essential=True, sprite=GLOW, blend="additive", frames="random",
               shape=ring(r), offset=(0, 0.05, 0), life=(8, 10),
               size=[[0, 0.12], [0.5, 0.2], [1, 0.12]], color="#ffe9a8", alpha=smooth([[0, 0], [0.3, 0.7], [1, 0]]))
    return [z, t]


def skill():
    c = CONST
    return {
        "name": "Teste V2: zona",
        "icon": "minecraft:amethyst_shard",
        "cost": {"mana": 0},
        "cooldown_ticks": 40,
        "target": {"type": "ground", "range": 16, "radius": c["radius"]},
        "telegraph": {"fx": "oldstories:v2_test_telegraph"},
        "phases": {
            "cast": {"ticks": c["cast"], "interruptible": True},
            "active": {"ticks": c["active"], "zone": "oldstories:v2_test_zone"},
            "recover": {"ticks": c["recover"]},
        },
        "events": [
            {"phase": "active", "tick": 0, "type": "fx", "fx": "oldstories:v2_test", "at": "target"},
            {"phase": "active", "tick": 0, "type": "move_zone", "mode": "wander", "speed": 0.04, "turn": 0.1},
            {"phase": "active", "every": c["hit_every"], "type": "damage", "shape": "zone",
             "amount": {"base": 2, "per": {"int": 0.3}}, "element": "wind", "damage_type": "oldstories:vortex",
             "hit_interval": c["hit_every"],
             "status": {"id": "minecraft:slowness", "ticks": 30, "amplifier": 1}},
            {"phase": "active", "every": c["pull_every"], "type": "pull", "shape": "zone",
             "strength": [[0, 0.0], [0.5, 0.03], [1, 0.07]], "swirl": 0.03, "max_speed": 0.35},
        ],
    }


PREVIEW = {
    "v2_test_zone": {"seed": 11, "view": {"height": 1.2}, "area": CONST["radius"]},
    "v2_test_telegraph": {"seed": 11, "view": {"height": 1.2}, "area": CONST["radius"]},
}
