"""A sombra solta do Campeão Caído (`champion_shade`): a fase 3 da luta, ficha art/forge/fichas/fallen_champion.md.

Kit, não cópia (lições, "minion da mesma família"): a geometria e a pintura são as da sombra do `fallen_champion.py`
(`shadow`, `ramps`, `paint`), sem o homem. Voa (o motor: `model.flight`), não leva dano, alterna a vez de atacar com o
campeão (`boss.minion.alternate`) e some quando ele cai de joelhos. Dois golpes: o corte de cima com a espada da
estátua (`shade_cleave`) e a mordida da memória (`memory_bite`, Esquecimento: os ícones das skills somem).
"""
import math

import numpy as np

from forge.core import Model, TAU
from forge.mobs import fallen_champion as fc
from forge.mobs import fallen_macula as MAC
from forge.mobs import fallen_shade as FS
from forge.mobs import fallen_swords as SW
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


CLAWS = {s: [f"shade_claw_{s}{j}_{i}" for j in range(1, 5) for i in range(1, 4)] for s in ("l", "r")}


def shiver(a, amp, env, hz=(8.0, 11.0)):
    """Tremor da sombra inteira pela raiz (fio puxado), multiplicado por env(t)."""
    a.add("shade_root", "rot", lambda t: V(amp * 0.6 * math.sin(TAU * hz[0] * t), 0,
                                           amp * math.sin(TAU * hz[1] * t + 1.0)) * env(t))


def quiet_jaw(a, env):
    """Tira a onda da mandíbula (a última camada dela) onde env(t) = 1: na mordida a boca é da animação."""
    tr = a.track("shade_jaw", "rotation")
    f = tr.layers[-1]
    tr.layers[-1] = lambda t, f=f: np.asarray(f(t), float) * (1.0 - env(t))


def cleave(m):
    """O talho com a espada da estátua, com o corpo inteiro: empina e torce para longe (a espada sobe acima do elmo,
    a garra esquerda abre de contrapeso, a cabeça mira o alvo por baixo do braço), segura tremendo, e cai em bote:
    a raiz mergulha para a frente e para baixo, a cabeça vai junto com a boca aberta, a garra é jogada para trás;
    passa do ponto, pesa no chão e volta com um tremor."""
    L, h = CLEAVE["L"], CLEAVE["hit"]
    a = m.anim("shade_cleave", L)
    rest = {"shade_root": {"rot": V(0, 0, 0), "pos": V(0, 0, 0)}, "shade_body": {"rot": V(0, 0, 0)},
            "shade_neck": {"rot": V(0, 0, 0)}, "shade_arm_r": {"rot": V(0, 0, 0)},
            "shade_forearm_r": {"rot": V(0, 0, 0)}, "shade_sword": {"rot": V(0, 0, 0)},
            "shade_arm_l": {"rot": V(0, 0, 0)}, "shade_forearm_l": {"rot": V(0, 0, 0)},
            "shade_jaw": {"rot": V(0, 0, 0)}}
    up = {"shade_root": {"rot": V(14, -22, 0), "pos": V(0, 2.5, 2.5)}, "shade_body": {"rot": V(12, -15, 0)},
          "shade_neck": {"rot": V(-8, 26, 4)}, "shade_arm_r": {"rot": V(172, 0, 10)},
          "shade_forearm_r": {"rot": V(24, 0, 0)}, "shade_sword": {"rot": V(32, 0, 0)},
          "shade_arm_l": {"rot": V(35, 0, -32)}, "shade_forearm_l": {"rot": V(35, 0, 0)},
          "shade_jaw": {"rot": V(8, 0, 0)}}
    down = {"shade_root": {"rot": V(-16, 14, 0), "pos": V(0, 0.0, -4.5)}, "shade_body": {"rot": V(-20, 10, 0)},
            "shade_neck": {"rot": V(-18, -8, 0)}, "shade_arm_r": {"rot": V(58, 0, -10)},
            "shade_forearm_r": {"rot": V(-10, 0, 0)}, "shade_sword": {"rot": V(-12, 0, 0)},
            "shade_arm_l": {"rot": V(-35, 0, -35)}, "shade_forearm_l": {"rot": V(10, 0, 0)},
            "shade_jaw": {"rot": V(32, 0, 0)}}
    heavy = {b: {c: v * 0.85 for c, v in ch.items()} for b, ch in down.items()}
    heavy["shade_jaw"] = {"rot": V(12, 0, 0)}
    over = {b: {c: v * 1.12 for c, v in ch.items()} for b, ch in down.items()}
    posekeys(a, {0.0: rest, h - 0.42: (up, "windup"), h - 0.12: (up, "out"), h: (down, "easeInCubic"),
                 h + 0.06: (over, "snap"), h + 0.35: (heavy, "inout"), L: (rest, "inout")})
    a.add(CLAWS["l"], "rot", lambda t, i: V(-30 * pulse(t, h - 0.42, h - 0.2, h - 0.05, h) +
                                            30 * pulse(t, h, h + 0.05, h + 0.3, h + 0.6), 0, 0))
    shiver(a, 2.5, lambda t: pulse(t, h - 0.25, h - 0.15, h - 0.08, h - 0.02) + 0.8 * pulse(t, h + 0.35, h + 0.45,
                                                                                          h + 0.6, L - 0.05))
    shade_wave(a, L, 1.3)
    fc.rune_pattern(a, fc.runes(m, "shade_sword"), [("fill", h - 0.45, h, None)])


def memory_bite(m):
    """A mordida da memória: a cabeça empina para trás e a mandíbula abre devagar até escancarar (a fresta do
    elmo acende), a garra esquerda já estendida para agarrar; o bote é da CABEÇA (a raiz e o corpo vão juntos para
    a frente), a mandíbula fecha num estalo no impacto (passa do fechado e quica), a garra agarra, e ela sacode a
    cabeça arrancando o que mordeu antes de recuar."""
    L, h = BITE["L"], BITE["hit"]
    a = m.anim("memory_bite", L)
    rest = {"shade_root": {"rot": V(0, 0, 0), "pos": V(0, 0, 0)}, "shade_body": {"rot": V(0, 0, 0)},
            "shade_neck": {"rot": V(0, 0, 0)}, "shade_jaw": {"rot": V(0, 0, 0)},
            "shade_arm_l": {"rot": V(0, 0, 0)}, "shade_forearm_l": {"rot": V(0, 0, 0)}}
    coil = {"shade_root": {"rot": V(12, 6, 0), "pos": V(0, 1.5, 3.0)}, "shade_body": {"rot": V(14, 0, 0)},
            "shade_neck": {"rot": V(26, -6, 12)}, "shade_jaw": {"rot": V(30, 0, 0)},
            "shade_arm_l": {"rot": V(45, 0, -30)}, "shade_forearm_l": {"rot": V(-15, 0, 0)}}
    gape = {"shade_root": {"rot": V(14, 6, 0), "pos": V(0, 2.0, 3.5)}, "shade_body": {"rot": V(16, 0, 0)},
            "shade_neck": {"rot": V(30, -4, 8)}, "shade_jaw": {"rot": V(55, 0, 0)},
            "shade_arm_l": {"rot": V(60, 0, -25)}, "shade_forearm_l": {"rot": V(-20, 0, 0)}}
    bite = {"shade_root": {"rot": V(-10, 0, 0), "pos": V(0, -1.5, -7.0)}, "shade_body": {"rot": V(-14, 0, 0)},
            "shade_neck": {"rot": V(-34, 0, 0)}, "shade_jaw": {"rot": V(-18, 0, 0)},
            "shade_arm_l": {"rot": V(95, 0, -5)}, "shade_forearm_l": {"rot": V(5, 0, 0)}}
    bounce = dict(bite, shade_jaw={"rot": V(6, 0, 0)})
    shut = dict(bite, shade_jaw={"rot": V(-16, 0, 0)})
    hold = {b: {c: v * 0.8 for c, v in ch.items()} for b, ch in bite.items()}
    hold["shade_jaw"] = {"rot": V(-14, 0, 0)}
    posekeys(a, {0.0: rest, h - 0.5: (coil, "windup"), h - 0.1: (gape, "inout"), h: (bite, "easeInCubic"),
                 h + 0.05: (bounce, "snap"), h + 0.1: (shut, "snap"), h + 0.4: (hold, "inout"),
                 L: (rest, "inout")})
    # arranca: sacode a cabeça (e a raiz de leve) de um lado para o outro com a boca fechada
    worry = lambda t: pulse(t, h + 0.08, h + 0.12, h + 0.3, h + 0.42)
    a.add("shade_neck", "rot", lambda t: V(0, 14 * math.sin(TAU * 7 * (t - h)), 8 * math.sin(TAU * 7 * (t - h) + 1.2))
          * worry(t))
    a.add("shade_root", "rot", lambda t: V(0, 4 * math.sin(TAU * 7 * (t - h) + 0.5), 0) * worry(t))
    a.add(CLAWS["l"], "rot", lambda t, i: V(-30 * pulse(t, h - 0.5, h - 0.2, h - 0.05, h) +
                                            35 * pulse(t, h, h + 0.04, h + 0.4, h + 0.55), 0, 0))
    shade_wave(a, L, 1.2)
    quiet_jaw(a, lambda t: pulse(t, h - 0.55, h - 0.45, h + 0.45, h + 0.6))
    fc.rune_pattern(a, fc.runes(m, "shade_sword"), [("center", h - 0.5, h, None)])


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
    look = {"shade_body": {"rot": V(-8, 6, 0)}, "shade_head": {"rot": V(0, 0, 0)},
            "shade_arm_r": {"rot": V(10, 0, 18)}, "shade_arm_l": {"rot": V(25, 0, -30)},
            "shade_forearm_r": {"rot": V(10, 0, 0)}, "shade_forearm_l": {"rot": V(-10, 0, 0)},
            "shade_root": {"pos": V(0, 0.5, -1.0)}}
    # parte do repouso, parada (o fim do phase_break3 dele): um tremor que cresce (ela se solta dos fios), o
    # corpo enrola com os punhos cerrados, abre tudo num grito mudo (garras espalmadas, a cabeça jogada para trás),
    # e então a cabeça desce de estalo e se vira para quem está ali, torta, antes do repouso de luta
    posekeys(a, {0.0: rest, 0.45: (coil, "windup"), 0.75: (spread, "snap"), 1.0: (spread, "out"),
                 1.18: (look, "snap"), L: (rest, "inout")})
    a.keys("shade_neck", "rot", {0.0: V(0, 0, 0), 0.45: (V(-18, 0, 0), "windup"), 0.75: (V(24, 0, 0), "snap"),
                                 1.0: (V(20, 0, 0), "out"), 1.18: (V(-12, 22, 14), "snap"),
                                 L: (V(0, 0, 0), "inout")})
    a.keys("shade_root", "rot", {0.0: V(0, 0, 0), 0.45: (V(-6, 0, 0), "windup"), 0.75: (V(12, 0, 0), "snap"),
                                 1.18: (V(-6, 10, 0), "snap"), L: (V(0, 0, 0), "inout")})
    a.add("shade_jaw", "rot", lambda t: V(45 * pulse(t, 0.7, 0.8, 1.0, 1.25), 0, 0))
    for s_ in ("l", "r"):
        a.add(CLAWS[s_], "rot", lambda t, i: V(30 * pulse(t, 0.1, 0.4, 0.5, 0.65) - 35 * pulse(t, 0.68, 0.76, 1.0, 1.3),
                                               0, 0))
    shiver(a, 4.0, lambda t: pulse(t, 0.0, 0.4, 0.45, 0.55) + 0.6 * pulse(t, 0.76, 0.8, 0.95, 1.1))
    fc.enveloped(a, lambda t: smooth(t / L), lambda: shade_wave(a, L, 1.5))
    fc.rune_pattern(a, fc.runes(m, "shade_sword"), [("strobe", 0.1, 0.75, None)])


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
    SW.ramps(m)
    geometry(m)
    FS.paint(m)
    SW.paint(m)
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
