"""A sombra solta do Campeão Caído (`champion_shade`): a fase 3 da luta, ficha art/forge/fichas/fallen_champion.md.

Kit, não cópia (lições, "minion da mesma família"): a geometria e a pintura são as da sombra do `fallen_champion.py`
(`shadow`, `ramps`, `paint`), sem o homem. Voa (o motor: `model.flight`), não leva dano, alterna a vez de atacar com o
campeão (`boss.minion.alternate`) e some quando ele cai de joelhos. Dois golpes: o corte de cima com a espada da
estátua (`shade_cleave`) e a mordida da memória (`memory_bite`, Esquecimento: os ícones das skills somem).
"""
import math

from forge.core import Model, TAU
from forge.mobs import fallen_champion as fc
from forge.mobs import fallen_macula as MAC
from forge.mobs import fallen_shade as FS
from forge.mobs.fallen_champion import V, pulse, posekeys, hit_tick, ticks, snd, dust, hit, smooth
from forge.mobs.fallen_shade import shade_wave

MOB_NAME = "Sombra do Campeão"
CLEAVE = dict(L=1.8, hit=1.00)
BITE = dict(L=1.5, hit=0.90)
EMERGE_LEN = 1.5
IDLE_LEN = 2.8
FLY_LEN = 1.4


def geometry(m):
    m.bone("root", None, (0, 0, 0))
    FS.shadow(m, m.box)


def idle(m):
    a = m.anim("idle", IDLE_LEN, loop=True)
    shade_wave(a, IDLE_LEN)
    a.add(["shade_arm_r", "shade_arm_l"], "rot", lambda t, i: V(3 * math.sin(TAU * t / IDLE_LEN + i), 0, 0))


def fly(m):
    """Deriva inclinada para a frente; os farrapos e o penacho ficam para trás."""
    a = m.anim("walk", FLY_LEN, loop=True)
    shade_wave(a, FLY_LEN, 1.4)
    a.add("shade_body", "rot", lambda t: V(-12 + 2 * math.sin(TAU * t / FLY_LEN), 0, 0))
    a.add(["shade_arm_r", "shade_arm_l"], "rot", lambda t, i: V(-18, 0, 0))


def cleave(m):
    """Ergue a espada da estátua acima do elmo (o sussurro toca antes) e corta de cima para baixo, maior que ele."""
    L, h = CLEAVE["L"], CLEAVE["hit"]
    a = m.anim("shade_cleave", L)
    rest = {"shade_body": {"rot": V(0, 0, 0)}, "shade_arm_r": {"rot": V(0, 0, 0)},
            "shade_forearm_r": {"rot": V(0, 0, 0)}, "shade_sword": {"rot": V(0, 0, 0)},
            "shade_head": {"rot": V(0, 0, 0)}}
    up = {"shade_body": {"rot": V(10, -15, 0)}, "shade_arm_r": {"rot": V(170, 0, 10)},
          "shade_forearm_r": {"rot": V(20, 0, 0)}, "shade_sword": {"rot": V(30, 0, 0)},
          "shade_head": {"rot": V(-10, 0, 0)}}
    down = {"shade_body": {"rot": V(-25, 10, 0)}, "shade_arm_r": {"rot": V(60, 0, -10)},
            "shade_forearm_r": {"rot": V(-10, 0, 0)}, "shade_sword": {"rot": V(-10, 0, 0)},
            "shade_head": {"rot": V(15, 0, 0)}}
    posekeys(a, {0.0: rest, h - 0.35: up, h - 0.12: up, h: down, h + 0.3: down, L: rest})
    shade_wave(a, L, 1.3)


def memory_bite(m):
    """A mão esquerda abre, a fresta do elmo acende (halo) e ela agarra para a frente."""
    L, h = BITE["L"], BITE["hit"]
    a = m.anim("memory_bite", L)
    rest = {"shade_body": {"rot": V(0, 0, 0)}, "shade_arm_l": {"rot": V(0, 0, 0)},
            "shade_forearm_l": {"rot": V(0, 0, 0)}, "shade_head": {"rot": V(0, 0, 0)}}
    reach = {"shade_body": {"rot": V(-5, 20, 0)}, "shade_arm_l": {"rot": V(40, 0, -30)},
             "shade_forearm_l": {"rot": V(30, 0, 0)}, "shade_head": {"rot": V(-12, -10, 0)}}
    grab = {"shade_body": {"rot": V(-25, -10, 0)}, "shade_arm_l": {"rot": V(95, 0, -5)},
            "shade_forearm_l": {"rot": V(5, 0, 0)}, "shade_head": {"rot": V(10, 0, 0)}}
    posekeys(a, {0.0: rest, h - 0.4: reach, h - 0.1: reach, h: grab, h + 0.3: grab, L: rest})
    a.add("shade_hand_l", "scale", lambda t: V(0.25, 0.25, 0.25) * pulse(t, h - 0.5, h - 0.1, h, h + 0.1))
    shade_wave(a, L, 1.2)


def emerge(m):
    """Nasce onde a sombra do campeão estava, na mesma pose (repouso, parada: o fim do phase_break3 dele), então
    a troca não pula. Daí se sacode: o corpo se endireita e se abre, os braços se espalham com as garras, a
    cabeça se joga para trás num grito mudo e a onda dos farrapos volta aos poucos."""
    L = EMERGE_LEN
    a = m.anim("emerge", L)
    rest = {"shade_body": {"rot": V(0, 0, 0)}, "shade_head": {"rot": V(0, 0, 0)},
            "shade_arm_r": {"rot": V(0, 0, 0)}, "shade_arm_l": {"rot": V(0, 0, 0)},
            "shade_forearm_r": {"rot": V(0, 0, 0)}, "shade_forearm_l": {"rot": V(0, 0, 0)},
            "shade_root": {"pos": V(0, 0, 0)}}
    coil = {"shade_body": {"rot": V(-18, 0, 0)}, "shade_head": {"rot": V(-20, 0, 0)},
            "shade_arm_r": {"rot": V(30, 0, -10)}, "shade_arm_l": {"rot": V(30, 0, 10)},
            "shade_forearm_r": {"rot": V(40, 0, 0)}, "shade_forearm_l": {"rot": V(40, 0, 0)},
            "shade_root": {"pos": V(0, -1.5, 0)}}
    spread = {"shade_body": {"rot": V(14, 0, 0)}, "shade_head": {"rot": V(32, 0, 0)},
              "shade_arm_r": {"rot": V(-10, 0, 75)}, "shade_arm_l": {"rot": V(-10, 0, -75)},
              "shade_forearm_r": {"rot": V(-20, 0, 0)}, "shade_forearm_l": {"rot": V(-20, 0, 0)},
              "shade_root": {"pos": V(0, 2.5, 0)}}
    posekeys(a, {0.0: rest, 0.45: (coil, "windup"), 0.75: (spread, "snap"), 1.05: (spread, "out"),
                 L: (rest, "inout")})
    a.add("shade_jaw", "rot", lambda t: V(35 * pulse(t, 0.7, 0.8, 1.05, 1.3), 0, 0))
    fc.enveloped(a, lambda t: smooth(t / L), lambda: shade_wave(a, L, 1.5))


def mob_json(ident):
    whisper = snd("oldstories:fx.champion_whisper", 1.4, 1.0, 0.05)
    return {
        "name": MOB_NAME, "level": 15, "behavior": "melee", "scale": 1.0,
        "texture": f"oldstories:textures/entity/{ident}.png",
        "health": 200, "damage": 20, "defense": 0, "speed": 0.3, "follow_range": 40, "xp": 0,
        "model": {
            "geo": f"oldstories:{ident}", "width": 1.2, "height": 3.4, "hurt_ticks": 10,
            "flight": {"hover_height": 0.3, "max_height": 4.0, "combat_height": 0.5, "cruise_speed": 4.5, "accel": 14,
                       "turn_rate": 12,
                       "combat": {"orbit_radius": 5.0, "orbit_height": 1.0, "orbit_min_ticks": 60,
                                  "orbit_max_ticks": 100, "engage_speed": 1.2, "recover_ticks": 30,
                                  "recover_distance": 4.0}},
            "attacks": [
                {"anim": "shade_cleave", "weight": 2.0, "min_range": 0.0, "max_range": 3.5,
                 "length_ticks": ticks(CLEAVE["L"]), "cooldown_ticks": 80, "turn_speed": 20, "track": True,
                 "sound": whisper,
                 "hits": [hit(CLEAVE["hit"], 1.0, 3.0, 150, 0.6, snd("entity.warden.attack_impact", 1.2, 1.2),
                              [{"particle": dust((150, 90, 150), 1.6), "count": 20, "offset": [0, 1.5, -1.5],
                                "spread": [1.2, 0.8, 1.2]}], aoe=True)]},
                {"anim": "memory_bite", "weight": 1.0, "min_range": 0.0, "max_range": 2.5,
                 "length_ticks": ticks(BITE["L"]), "cooldown_ticks": 80, "recharge_ticks": 300, "turn_speed": 24,
                 "track": True, "sound": whisper,
                 "hits": [hit(BITE["hit"], 0.4, 2.0, 90, 0.2, snd("entity.vex.charge", 1.2, 0.5),
                              [{"particle": dust((200, 90, 170), 1.2), "count": 16, "anchor": "target",
                                "offset": [0, 1.6, 0], "spread": [0.3, 0.3, 0.3]}])]},
            ],
            "boss": {
                "minion": {"invulnerable": True, "alternate": True,
                           "vanish_particles": [{"particle": dust((90, 40, 90), 2.2), "count": 60,
                                                 "offset": [0, 2.5, 0], "spread": [1.0, 1.6, 1.0], "speed": 0.15}],
                           "vanish_sound": snd("oldstories:fx.champion_whispers", 2.0, 0.8)},
                "moves": {"memory_bite": {"hit_effect": {"effect": "oldstories:forgetting", "duration": 100,
                                                         "repeat_ticks": 300}}},
            },
            "dormant": {"wake_range": 64, "wake_on_damage": False, "wake_anim": "emerge",
                        "wake_ticks": ticks(EMERGE_LEN), "leash_range": 64},
        },
    }


def build(ident="champion_shade"):
    m = Model(ident, texture=256, nature="abissal", k=2, color="free", body="floating", focus="shade_head")
    FS.ramps(m)
    MAC.ramps(m)
    geometry(m)
    FS.paint(m)
    MAC.paint_crystal(m)
    FS.halos(m)
    idle(m)
    fly(m)
    cleave(m)
    memory_bite(m)
    emerge(m)
    # parada antes de acordar (o tick em que nasce): a pose de repouso, igual ao fim do phase_break3 do campeão
    m.anim("perch", 1.0, loop=True).keys("shade_root", "scale", {0.0: 1.0, 1.0: 1.0})
    m.gait("walk", stride=6.0)
    m.mob_json = mob_json(ident)
    m.preview = {"center": (0, 40, 6), "scale": 2.4}
    return m
