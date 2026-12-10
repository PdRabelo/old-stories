"""A sombra solta do Campeão Caído (`champion_shade`): a fase 3 da luta, ficha art/forge/fichas/fallen_champion.md.

Kit, não cópia (lições, "minion da mesma família"): a geometria e a pintura são as da sombra do `fallen_champion.py`
(`shadow`, `ramps`, `paint`), sem o homem. Voa (o motor: `model.flight`) e some quando ele cai de joelhos.

R4 da reforma (docs/CAMPEAO_REFORMA.md): parceira dele, não revezamento (`boss.partner`, o `ShadeCombatGoal` no Java).
Corta a rota de fuga enquanto ele arma, faz duplas (ele avisa, ela fecha o lado), puxa o jogador até ele, grita em quem
chega perto e morde a memória; a regra de justiça separa os perigos dos dois. Nunca morre (D2): golpe forte ou skill a
empurra e atordoa (`shade_reel`), golpe comum a deixa lenta (`boss.minion.stagger`). Golpes: o corte de cima com a
espada da estátua (`shade_cleave`), a mordida da memória (`memory_bite`, Esquecimento), o mergulho cortante
(`dive_cut`), a garra que puxa (`claw_pull`), o grito que empurra (`shade_scream`) e a varrida de farrapos
(`rag_sweep`).
"""
import math

import numpy as np

from forge.core import Model, TAU
from forge.mobs import fallen_champion as fc
from forge.mobs import fallen_macula as MAC
from forge.mobs import fallen_shade as FS
from forge.mobs import fallen_swords as SW
from forge.mobs.fallen_champion import V, pulse, posekeys, hit_tick, ticks, snd, dust, hit, swept, smooth
from forge.mobs.fallen_shade import shade_wave

MOB_NAME = "Sombra do Campeão"
CLEAVE = dict(L=1.8, hit=1.00)
BITE = dict(L=1.5, hit=0.90)
# R4: o mergulho (a linha aparece em "line", trava em "lock", o passo vai de dash0 a dash1, o corte da linha em "cut"),
# a garra, o grito, a varrida (janela de 4 ticks da direita para a esquerda) e o cambaleio (atordoada)
DIVE = dict(L=1.6, line=0.15, lock=0.45, dash0=0.60, dash1=0.80, cut=0.82)
CLAW = dict(L=1.4, hit=0.60)
SCREAM = dict(L=1.5, hit=0.75)
RAG = dict(L=1.6, hit=0.80)
REEL_LEN = 1.5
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


# ---- R4: o repertório de parceira


def dive_cut(m):
    """O mergulho cortante: sobe e se arqueia para trás com a espada acima do elmo (a linha já está no chão), treme no
    alto, e se joga de frente, o corpo deitado no ar e a lâmina rente ao chão; o servidor leva o corpo pela linha (o
    passo) e o corte cai no fim dela; a lâmina passa do ponto e ela volta a se erguer."""
    D = DIVE
    a = m.anim("dive_cut", D["L"])
    rest = {"shade_root": {"rot": V(0, 0, 0), "pos": V(0, 0, 0)}, "shade_body": {"rot": V(0, 0, 0)},
            "shade_neck": {"rot": V(0, 0, 0)}, "shade_arm_r": {"rot": V(0, 0, 0)},
            "shade_forearm_r": {"rot": V(0, 0, 0)}, "shade_sword": {"rot": V(0, 0, 0)},
            "shade_arm_l": {"rot": V(0, 0, 0)}, "shade_forearm_l": {"rot": V(0, 0, 0)}}
    rise = {"shade_root": {"rot": V(18, -10, 0), "pos": V(0, 5.0, 3.0)}, "shade_body": {"rot": V(14, -8, 0)},
            "shade_neck": {"rot": V(-16, 10, 0)}, "shade_arm_r": {"rot": V(165, 0, 14)},
            "shade_forearm_r": {"rot": V(20, 0, 0)}, "shade_sword": {"rot": V(40, 0, 0)},
            "shade_arm_l": {"rot": V(-20, 0, -45)}, "shade_forearm_l": {"rot": V(30, 0, 0)}}
    dive = {"shade_root": {"rot": V(-46, 0, 0), "pos": V(0, 6.0, -6.0)}, "shade_body": {"rot": V(-10, 0, 0)},
            "shade_neck": {"rot": V(34, 0, 0)}, "shade_arm_r": {"rot": V(128, 0, -8)},
            "shade_forearm_r": {"rot": V(-6, 0, 0)}, "shade_sword": {"rot": V(12, 0, 0)},
            "shade_arm_l": {"rot": V(-60, 0, -20)}, "shade_forearm_l": {"rot": V(10, 0, 0)}}
    cut = {"shade_root": {"rot": V(-34, 18, 0), "pos": V(0, 4.5, -7.0)}, "shade_body": {"rot": V(-10, 22, 0)},
           "shade_neck": {"rot": V(30, -14, 0)}, "shade_arm_r": {"rot": V(70, 0, -70)},
           "shade_forearm_r": {"rot": V(-10, 0, 0)}, "shade_sword": {"rot": V(10, 0, 0)},
           "shade_arm_l": {"rot": V(-50, 0, -30)}, "shade_forearm_l": {"rot": V(15, 0, 0)}}
    settle = {b: {c: v * 0.4 for c, v in ch.items()} for b, ch in cut.items()}
    posekeys(a, {0.0: rest, D["lock"]: (rise, "windup"), D["dash0"] - 0.03: (rise, "out"),
                 D["dash0"] + 0.05: (dive, "snap"), D["dash1"]: (dive, "linear"), D["cut"] + 0.05: (cut, "snap"),
                 D["cut"] + 0.35: (settle, "inout"), D["L"]: (rest, "inout")})
    a.add(CLAWS["l"], "rot", lambda t, i: V(-35 * pulse(t, 0.1, D["lock"], D["dash0"], D["dash0"] + 0.1), 0, 0))
    shiver(a, 2.5, lambda t: pulse(t, D["lock"] - 0.1, D["lock"], D["dash0"] - 0.08, D["dash0"]))
    shade_wave(a, D["L"], 1.6)
    fc.rune_pattern(a, fc.runes(m, "shade_sword"), [("fill_rev", D["line"], D["dash0"], None),
                                                     ("blink", D["dash0"], D["cut"] + 0.1, None)])


def claw_pull(m):
    """A garra que puxa: o braço esquerdo vai para trás e a garra se abre, o corpo torce, a cabeça aponta; arremessa a
    garra estendida com um bote da raiz, fecha no impacto (agarrou) e dá um tranco para trás puxando com o corpo
    inteiro (o jogador vem junto, para ELE); a garra solta com um sacudir."""
    L, h = CLAW["L"], CLAW["hit"]
    a = m.anim("claw_pull", L)
    rest = {"shade_root": {"rot": V(0, 0, 0), "pos": V(0, 0, 0)}, "shade_body": {"rot": V(0, 0, 0)},
            "shade_neck": {"rot": V(0, 0, 0)}, "shade_arm_l": {"rot": V(0, 0, 0)},
            "shade_forearm_l": {"rot": V(0, 0, 0)}, "shade_hand_l": {"rot": V(0, 0, 0)},
            "shade_arm_r": {"rot": V(0, 0, 0)}}
    draw = {"shade_root": {"rot": V(8, 24, 0), "pos": V(0, 1.0, 2.5)}, "shade_body": {"rot": V(6, 20, 0)},
            "shade_neck": {"rot": V(-10, -26, 0)}, "shade_arm_l": {"rot": V(-50, 0, -40)},
            "shade_forearm_l": {"rot": V(60, 0, 0)}, "shade_hand_l": {"rot": V(20, 0, 0)},
            "shade_arm_r": {"rot": V(20, 0, 25)}}
    throw = {"shade_root": {"rot": V(-12, -12, 0), "pos": V(0, -0.5, -6.0)}, "shade_body": {"rot": V(-10, -14, 0)},
             "shade_neck": {"rot": V(-14, 12, 0)}, "shade_arm_l": {"rot": V(92, 0, -4)},
             "shade_forearm_l": {"rot": V(-4, 0, 0)}, "shade_hand_l": {"rot": V(-10, 0, 0)},
             "shade_arm_r": {"rot": V(-25, 0, 20)}}
    yank = {"shade_root": {"rot": V(18, 16, 0), "pos": V(0, 1.5, 4.0)}, "shade_body": {"rot": V(16, 18, 0)},
            "shade_neck": {"rot": V(10, -10, 0)}, "shade_arm_l": {"rot": V(20, 0, -20)},
            "shade_forearm_l": {"rot": V(70, 0, 0)}, "shade_hand_l": {"rot": V(30, 0, 0)},
            "shade_arm_r": {"rot": V(30, 0, 30)}}
    posekeys(a, {0.0: rest, h - 0.2: (draw, "windup"), h - 0.06: (draw, "out"), h: (throw, "easeInCubic"),
                 h + 0.06: (throw, "snap"), h + 0.32: (yank, "snap"), h + 0.5: (yank, "out"), L: (rest, "inout")})
    # garra: abre na armação, fecha num estalo no impacto e segura até soltar
    a.add(CLAWS["l"], "rot", lambda t, i: V(-40 * pulse(t, h - 0.35, h - 0.1, h - 0.02, h)
                                            + 45 * pulse(t, h, h + 0.04, h + 0.5, h + 0.7), 0, 0))
    a.add("shade_hand_l", "rot", lambda t: V(0, 0, 12 * math.sin(TAU * 9 * (t - h - 0.5)))
          * pulse(t, h + 0.5, h + 0.55, h + 0.65, h + 0.75))
    shiver(a, 2.0, lambda t: pulse(t, h + 0.06, h + 0.1, h + 0.3, h + 0.36))
    shade_wave(a, L, 1.2)
    fc.rune_pattern(a, fc.runes(m, "shade_sword"), [("tip", h - 0.4, h + 0.3, None)])


def scream(m):
    """O grito que empurra: encolhe e puxa o ar (os braços se cruzam na frente, a cabeça desce, os farrapos se
    recolhem), segura, e abre tudo de uma vez: arqueia para trás, braços e garras escancarados, a mandíbula no máximo,
    o corpo vibrando com o grito sem voz; volta devagar."""
    L, h = SCREAM["L"], SCREAM["hit"]
    a = m.anim("shade_scream", L)
    rest = {"shade_root": {"rot": V(0, 0, 0), "pos": V(0, 0, 0)}, "shade_body": {"rot": V(0, 0, 0)},
            "shade_neck": {"rot": V(0, 0, 0)}, "shade_arm_r": {"rot": V(0, 0, 0)},
            "shade_arm_l": {"rot": V(0, 0, 0)}, "shade_forearm_r": {"rot": V(0, 0, 0)},
            "shade_forearm_l": {"rot": V(0, 0, 0)}}
    curl = {"shade_root": {"rot": V(10, 0, 0), "pos": V(0, -2.0, 0)}, "shade_body": {"rot": V(22, 0, 0)},
            "shade_neck": {"rot": V(24, 0, 0)}, "shade_arm_r": {"rot": V(45, 0, 35)},
            "shade_arm_l": {"rot": V(45, 0, -35)}, "shade_forearm_r": {"rot": V(70, 0, 0)},
            "shade_forearm_l": {"rot": V(70, 0, 0)}}
    burst = {"shade_root": {"rot": V(-10, 0, 0), "pos": V(0, 2.5, 1.0)}, "shade_body": {"rot": V(-20, 0, 0)},
             "shade_neck": {"rot": V(-28, 0, 0)}, "shade_arm_r": {"rot": V(-15, 0, 85)},
             "shade_arm_l": {"rot": V(-15, 0, -85)}, "shade_forearm_r": {"rot": V(-15, 0, 0)},
             "shade_forearm_l": {"rot": V(-15, 0, 0)}}
    hold = {b: {c: v * 0.8 for c, v in ch.items()} for b, ch in burst.items()}
    posekeys(a, {0.0: rest, h - 0.12: (curl, "windup"), h - 0.04: (curl, "out"), h + 0.04: (burst, "snap"),
                 h + 0.4: (hold, "out"), L: (rest, "inout")})
    a.add("shade_jaw", "rot", lambda t: V(-8 * pulse(t, 0.0, h - 0.2, h - 0.08, h) + 62 * pulse(t, h - 0.04, h + 0.04,
                                                                                               h + 0.4, h + 0.6), 0, 0))
    for s_ in ("l", "r"):
        a.add(CLAWS[s_], "rot", lambda t, i: V(30 * pulse(t, 0.1, h - 0.15, h - 0.05, h)
                                               - 40 * pulse(t, h, h + 0.05, h + 0.4, h + 0.6), 0, 0))
    shiver(a, 4.5, lambda t: pulse(t, h, h + 0.03, h + 0.45, h + 0.6), hz=(13.0, 17.0))
    shade_wave(a, L, 1.5)
    quiet_jaw(a, lambda t: pulse(t, 0.05, 0.2, h + 0.55, h + 0.7))
    fc.rune_pattern(a, fc.runes(m, "shade_sword"), [("strobe", h - 0.5, h + 0.45, None)])


def rag_sweep(m):
    """A varrida de farrapos: afunda e torce para a direita, os braços recolhidos atrás do quadril, e gira para a
    esquerda rente ao chão com os braços abertos; a capa e os tentáculos vêm atrás em leque (a onda dobrada); passa do
    ponto e desenrola de volta."""
    L, h = RAG["L"], RAG["hit"]
    a = m.anim("rag_sweep", L)
    rest = {"shade_root": {"rot": V(0, 0, 0), "pos": V(0, 0, 0)}, "shade_body": {"rot": V(0, 0, 0)},
            "shade_neck": {"rot": V(0, 0, 0)}, "shade_arm_r": {"rot": V(0, 0, 0)},
            "shade_arm_l": {"rot": V(0, 0, 0)}, "shade_sword": {"rot": V(0, 0, 0)}}
    coil = {"shade_root": {"rot": V(14, -55, 0), "pos": V(0, -2.0, 1.0)}, "shade_body": {"rot": V(10, -25, 0)},
            "shade_neck": {"rot": V(-6, 60, 0)}, "shade_arm_r": {"rot": V(-35, 0, 60)},
            "shade_arm_l": {"rot": V(20, 0, 30)}, "shade_sword": {"rot": V(30, 0, 0)}}
    spin = {"shade_root": {"rot": V(-6, 75, 0), "pos": V(0, -1.5, -1.5)}, "shade_body": {"rot": V(-6, 30, 0)},
            "shade_neck": {"rot": V(0, -55, 0)}, "shade_arm_r": {"rot": V(10, 0, 82)},
            "shade_arm_l": {"rot": V(10, 0, -70)}, "shade_sword": {"rot": V(20, 0, 0)}}
    over = {b: {c: v * 1.12 for c, v in ch.items()} for b, ch in spin.items()}
    posekeys(a, {0.0: rest, h - 0.1: (coil, "windup"), h - 0.04: (coil, "out"), h + 0.2: (spin, "easeInCubic"),
                 h + 0.3: (over, "snap"), h + 0.55: (spin, "inout"), L: (rest, "inout")})
    a.add(CLAWS["l"] + CLAWS["r"], "rot", lambda t, i: V(-30 * pulse(t, h - 0.2, h, h + 0.3, h + 0.5), 0, 0))
    fc.enveloped(a, lambda t: 1.0 + 1.2 * pulse(t, h - 0.05, h + 0.15, h + 0.4, h + 0.7),
                 lambda: shade_wave(a, L, 1.0))
    fc.rune_pattern(a, fc.runes(m, "shade_sword"), [("alt", h - 0.5, h + 0.2, None)])


def reel(m):
    """Atordoada (D2): o golpe a joga para trás de estalo (a cabeça vira, os braços se abrem), e ela fica pendurada no
    ar, curvada, os braços caídos, tremendo em fios; as runas apagam e voltam piscando antes de ela se endireitar."""
    L = REEL_LEN
    a = m.anim("shade_reel", L)
    rest = {"shade_root": {"rot": V(0, 0, 0), "pos": V(0, 0, 0)}, "shade_body": {"rot": V(0, 0, 0)},
            "shade_neck": {"rot": V(0, 0, 0)}, "shade_arm_r": {"rot": V(0, 0, 0)},
            "shade_arm_l": {"rot": V(0, 0, 0)}, "shade_forearm_r": {"rot": V(0, 0, 0)},
            "shade_forearm_l": {"rot": V(0, 0, 0)}}
    thrown = {"shade_root": {"rot": V(-28, 8, 6), "pos": V(0, 1.5, 3.5)}, "shade_body": {"rot": V(-16, 0, 0)},
              "shade_neck": {"rot": V(-30, 24, 10)}, "shade_arm_r": {"rot": V(-30, 0, 60)},
              "shade_arm_l": {"rot": V(-30, 0, -60)}, "shade_forearm_r": {"rot": V(-10, 0, 0)},
              "shade_forearm_l": {"rot": V(-10, 0, 0)}}
    droop = {"shade_root": {"rot": V(14, 4, -4), "pos": V(0, -2.0, 1.5)}, "shade_body": {"rot": V(18, 0, 0)},
             "shade_neck": {"rot": V(34, -10, -12)}, "shade_arm_r": {"rot": V(-32, 0, 6)},
             "shade_arm_l": {"rot": V(-32, 0, -6)}, "shade_forearm_r": {"rot": V(8, 0, 0)},
             "shade_forearm_l": {"rot": V(8, 0, 0)}}
    posekeys(a, {0.0: rest, 0.1: (thrown, "snap"), 0.4: (droop, "inout"), 1.15: (droop, "linear"),
                 L: (rest, "inout")})
    shiver(a, 3.5, lambda t: pulse(t, 0.05, 0.12, 0.3, 0.5) + 0.6 * pulse(t, 0.4, 0.6, 1.0, 1.2), hz=(10.0, 7.0))
    a.add("shade_jaw", "rot", lambda t: V(28 * pulse(t, 0.0, 0.08, 0.2, 0.5), 0, 0))
    fc.enveloped(a, lambda t: 0.4 + 0.6 * smooth((t - 1.0) / 0.5), lambda: shade_wave(a, L, 1.0))
    quiet_jaw(a, lambda t: pulse(t, 0.0, 0.02, 0.6, 0.9))
    fc.rune_pattern(a, fc.runes(m, "shade_sword"), [("off", 0.05, 1.0, None), ("strobe", 1.0, 1.35, None)])


# ---- R4: o JSON de parceira (boss.partner, boss.ai, golpes novos)

SMOKE = lambda n=14, y=1.2: [{"particle": dust((120, 70, 130), 1.4), "count": n, "offset": [0, y, -1.0],
                              "spread": [1.0, 0.5, 1.0]}]

# a regra de justiça e os papéis (o Java: GeoRpgMob.partnerConflict, ShadeCombatGoal)
PARTNER = {
    "gap_ticks": 8,                              # os perigos dela e dele nunca a menos de 0,4 s
    "cut_distance": 3.5, "cut_height": 0.6, "cut_lead": 0.5,
    "orbit_radius": 4.5, "orbit_height": 1.0,
    # ele avisa, ela fecha: o primeiro perigo dela cai "after" ticks depois do último dele
    "duos": [
        {"owner": "delayed_cut", "answer": "dive_cut", "after": 10},     # a linha dele, depois a dela cruzando a fuga
        {"owner": "wind_fan", "answer": "dive_cut", "after": 12},        # o leque, e ela mergulha em quem passou
        {"owner": "combo_thrust", "answer": "rag_sweep", "after": 10},   # o combo, e a varrida atrás de quem recuou
        {"owner": "combo_sweep", "answer": "claw_pull", "after": 12},    # a varrida dele afasta, a garra traz de volta
    ],
    "quiet": ["iai"],                            # o Iai é dele: ela se afasta e espera
    "after_pull": ["combo_sweep", "combo_thrust"],   # puxado até ele, ele emenda
    "repel": "shade_scream", "repel_range": 1.5,
}

# a curva dela (uma fase só: ela só existe na fase 3) e o que cada golpe pune (hábitos lidos em relação a ELE)
AI = {
    "read": {"window_ticks": 60, "threshold": 0.45},
    "phases": [{"anticipation": 0.6, "windup_rate": 1.0, "recovery": 1.0, "patience_min": 15, "patience_max": 40,
                "punish": 1.0}],
    "tactics": {
        "claw_pull": {"punish": ["flee"]},                                   # quem foge dele é trazido de volta
        "dive_cut": {"punish": ["strafe", "flee"], "lead": 0.8, "closer": True},
        "rag_sweep": {"punish": ["close", "strafe"]},                        # colado nele: a varrida por trás
        "memory_bite": {"punish": ["heal"]},                                  # quem se cura perde as skills
        "shade_scream": {"reactive": True},                                   # só em quem chega perto dela
    },
}


def partner_attacks(whisper):
    D = DIVE
    return [
        # o mergulho: o esbarrão do passo é pouco; o dano é o corte da linha (boss.moves)
        {"anim": "dive_cut", "weight": 1.6, "min_range": 2.0, "max_range": 9.0, "length_ticks": ticks(D["L"]),
         "cooldown_ticks": 60, "recharge_ticks": 120, "turn_speed": 30, "sound": whisper,
         "hits": [hit(D["dash0"] + 0.05, 0.3, 0.6, 360, 0.3, once=True)]},
        {"anim": "claw_pull", "weight": 1.2, "min_range": 0.0, "max_range": 4.0, "length_ticks": ticks(CLAW["L"]),
         "cooldown_ticks": 60, "recharge_ticks": 160, "turn_speed": 26, "track": True, "sound": whisper,
         "hits": [hit(CLAW["hit"], 0.3, 4.0, 60, 0.0, snd("oldstories:fx.champion_whisper", 1.4, 0.7),
                      SMOKE(10, 1.4))]},
        {"anim": "shade_scream", "weight": 1.0, "min_range": 0.0, "max_range": 3.0,
         "length_ticks": ticks(SCREAM["L"]), "cooldown_ticks": 40, "recharge_ticks": 100, "turn_speed": 20,
         "sound": snd("oldstories:fx.champion_whispers", 2.0, 1.2),
         "hits": [hit(SCREAM["hit"], 0.25, 3.5, 360, 0.0, None, SMOKE(30, 1.8), aoe=True)]},
        {"anim": "rag_sweep", "weight": 1.4, "min_range": 0.0, "max_range": 2.6, "length_ticks": ticks(RAG["L"]),
         "cooldown_ticks": 50, "turn_speed": 24, "track": True, "sound": whisper,
         "hits": [swept(RAG["hit"], 0.8, 3.0, 300, 0.4, snd("oldstories:fx.champion_whisper", 1.4, 1.3),
                        SMOKE(16, 0.6), 4, 1, aoe=True)]},
    ]


def partner_moves():
    D = DIVE
    return {
        "memory_bite": {"hit_effect": {"effect": "oldstories:forgetting", "duration": 100, "repeat_ticks": 300}},
        "dive_cut": {"dash": {"lock_tick": hit_tick(D["lock"]), "start_tick": hit_tick(D["dash0"]),
                              "end_tick": hit_tick(D["dash1"]), "distance": 10.0, "overshoot": 2.5},
                     "line_marker": {"from_tick": hit_tick(D["line"]), "to_tick": hit_tick(D["cut"]),
                                     "particle": dust((150, 90, 150), 0.8), "spacing": 0.5, "every_ticks": 2},
                     "line_hits": [{"tick": hit_tick(D["cut"]), "dash": 0, "width": 1.0, "damage": 1.3,
                                    "knockback": 0.4,
                                    "sound": snd("oldstories:fx.champion_whisper", 1.6, 1.4),
                                    "particles": SMOKE(8, 0.8)}],
                     "sounds": [{"tick": hit_tick(D["line"]), **snd("oldstories:fx.champion_whispers", 1.6, 1.3)}]},
        # a garra traz o jogador para ELE (até 2 blocos dele); acertou, ele emenda (partner.after_pull)
        "claw_pull": {"pull": {"toward": "owner", "strength": 1.2, "up": 0.35, "stop": 2.0}},
        # o grito empurra para longe dela (ela está atrás do jogador: de volta para ele)
        "shade_scream": {"pull": {"toward": "self", "strength": -1.1, "up": 0.3}},
    }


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
                *partner_attacks(whisper),
            ],
            "boss": {
                "minion": {"invulnerable": True,
                           "vanish_particles": [{"particle": dust((90, 40, 90), 2.2), "count": 60,
                                                 "offset": [0, 2.5, 0], "spread": [1.0, 1.6, 1.0], "speed": 0.15}],
                           "vanish_sound": snd("oldstories:fx.champion_whispers", 2.0, 0.8),
                           # D2: nunca morre; golpe forte, crítico ou skill empurra e atordoa, golpe comum deixa lenta
                           "stagger": {"strong": 6.0, "push": 0.9, "stun_ticks": ticks(REEL_LEN), "anim": "shade_reel",
                                       "stun_cooldown": 80, "slow_per_hit": 0.12, "slow_max": 0.6, "slow_ticks": 60,
                                       "sound": snd("oldstories:fx.champion_whisper", 1.6, 0.6)}},
                "moves": partner_moves(),
                "partner": PARTNER,
                "ai": AI,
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
    dive_cut(m)
    claw_pull(m)
    scream(m)
    rag_sweep(m)
    reel(m)
    # parada antes de acordar (o tick em que nasce): a pose de repouso, igual ao fim do phase_break3 do campeão
    m.anim("perch", 1.0, loop=True).keys("shade_root", "scale", {0.0: 1.0, 1.0: 1.0})
    m.gait("walk", stride=6.0)
    m.mob_json = mob_json(ident)
    m.preview = {"center": (0, 40, 6), "scale": 2.4}
    return m
