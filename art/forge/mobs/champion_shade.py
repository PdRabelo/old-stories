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

from forge.core import Model, TAU, follow_through
from forge.mobs import fallen_champion as fc
from forge.mobs import fallen_macula as MAC
from forge.mobs import fallen_shade as FS
from forge.mobs import fallen_swords as SW
from forge.mobs.fallen_champion import V, pulse, posekeys, hit_tick, ticks, snd, hit, swept, smooth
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
# a saída no fim da luta (R5, efeito 9): o gancho pega, ela se agarra ao mundo, três puxões, e o rasgo para cima
TORN = dict(L=1.9, hook=0.12, cling=0.55, pulls=(0.8, 1.0, 1.16), rip=1.3, gone=1.6)
EMERGE_LEN = 1.5
IDLE_LEN = 2.8
FLY_LEN = 1.4


def geometry(m):
    m.bone("root", None, (0, 0, 0))
    FS.shadow(m, m.box, bites=True)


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


def maw_open(a, gape, teeth, jaw):
    """A boca da sombra em curvas: `gape` (0 fechada, 1 as metades do elmo escancaradas de lado), `teeth` (0 a 1: dentes e goela
    crescem) e `jaw` (0 repouso, 1 queixo desencaixado e caído, -1 fechado com as presas por cima do rosto). Um lado abre um pouco depois do outro: rasgo, não portinhola."""
    for s_, sg, late in (("r", 1, 0.0), ("l", -1, 0.018)):
        a.add(f"shade_face_{s_}", "rot", lambda t, sg=sg, late=late: V(-10, -72 * sg, 16 * sg) * gape(max(0.0, t - late)))
        a.add(f"shade_face_{s_}", "pos", lambda t, sg=sg, late=late: V(1.6 * sg, 0.4, 0.6) * gape(max(0.0, t - late)))
        a.add(f"shade_teeth_{s_}", "scale", lambda t, late=late: V(1, 1, 1) * (teeth(max(0.0, t - late)) - 1))
    a.add("shade_teeth_jaw", "scale", lambda t: V(0, teeth(t) - 1, 0) + V(1, 0, 1) * (min(1.0, 3 * teeth(t)) - 1))
    a.add("shade_gullet", "scale", lambda t: V(1, 1, 1) * (min(1.0, 1.4 * teeth(t)) - 1))
    a.add("shade_eyes", "scale", lambda t: V(-1, -1, -1) * smooth(2.2 * teeth(t) - 0.4))
    #  rot X + leva o queixo para a frente e para cima (fecha); a boca aberta é o contrário, e o queixo ainda desce do encaixe
    a.add("shade_jaw", "rot", lambda t: V(-40 * jaw(t), 0, 0))
    a.add("shade_jaw", "pos", lambda t: V(0, -2.6, -0.4) * max(0.0, jaw(t)))


def stretch(a, reach):
    """O pescoço estica `reach(t)` px no próprio eixo: a cabeça sai do lugar e a corda de vértebras preenche o vão."""
    a.add("shade_head", "pos", lambda t: V(0, reach(t), 0))
    a.add("shade_gorge", "scale", lambda t: V(0, 0, 0) if reach(t) < 0.3 else
          V(1.0 - 0.018 * reach(t), (reach(t) + 1.0) / FS.GORGE, 1.0 - 0.018 * reach(t)))
    a.add("shade_gorge", "scale", lambda t: V(-1, -1, -1))


def curve(*pts):
    """Curva por pontos (t, valor, forma do trecho que chega): "s" suave, "in" acelera, "out" freia, "l" reta."""
    f = {"s": smooth, "in": lambda u: u ** 3, "out": lambda u: 1 - (1 - u) ** 3, "l": lambda u: u}

    def at(t):
        if t <= pts[0][0]:
            return pts[0][1]
        for (t0, v0, *_), (t1, v1, e) in zip(pts, pts[1:]):
            if t <= t1:
                return v0 + (v1 - v0) * f[e]((t - t0) / max(1e-6, t1 - t0))
        return pts[-1][1]
    return at


def head_at(root, pos, body, at, face, side=(0, 0), **rest):
    """Pose em que a CABEÇA está num lugar: `at` = (altura, z) do pescoço em px do modelo (z menor = à frente) e `face` = para onde
    ela olha (graus, 0 = reta, negativo = para baixo). O pescoço estica o que faltar (devolve em "_reach"). Conta no plano do meio."""
    turn = lambda th, y, z: (y * math.cos(math.radians(th)) - z * math.sin(math.radians(th)),                # noqa: E731
                             y * math.sin(math.radians(th)) + z * math.cos(math.radians(th)))
    y, z = 22 + pos[1], 3 + pos[2]
    dy, dz = turn(root[0], 6, 3)
    th = root[0] + body[0] - 14
    ey, ez = turn(th, 18.5, -1)
    y, z = y + dy + ey, z + dz + ez
    al = math.degrees(math.atan2(at[1] - z, at[0] - y))
    P = {"shade_root": {"rot": V(*root), "pos": V(*pos)}, "shade_body": {"rot": V(*body)}, "shade_neck": {"rot": V(al - th, 0, 0)},
         "shade_head": {"rot": V(face - al - 20, side[0], side[1])}, "_reach": math.hypot(at[0] - y, at[1] - z)}
    for b, v in rest.items():
        P[f"shade_{b}"] = {"rot": V(*v)}
    return P


def memory_bite(m):
    """A mordida (refeita em 2026-12-25: "não se parece em nada com uma mordida"). Uma cobra de armadura: a cabeça desce até o seu
    rosto na ponta de um pescoço que não devia ser tão comprido, o elmo rachado se abre ao meio com a goela acesa atrás e incha (o
    aviso é a boca, nada no chão); recua de estalo, e dá o bote: a cabeça vira UM BORRÃO comprido por dois quadros (o quadro
    distorcido de animação de luta), as metades batem uma na outra na sua frente, a cabeça amassa contra o golpe, e ela sacode e
    arranca antes de o pescoço recolher como elástico. O corpo fica para trás: quem está na frente vê a boca, não a couraça."""
    L, h = BITE["L"], BITE["hit"]
    a = m.anim("memory_bite", L, fps=60)
    rest = {b: {"rot": V(0, 0, 0)} for b in ("shade_body", "shade_neck", "shade_head", "shade_arm_r", "shade_arm_l",
                                             "shade_forearm_r", "shade_forearm_l")}
    rest["shade_root"] = {"rot": V(0, 0, 0), "pos": V(0, 0, 0)}
    wide = dict(arm_r=(-18, 0, 40), arm_l=(-14, 0, -46), forearm_r=(26, 0, 0), forearm_l=(30, 0, 0))
    back = dict(arm_r=(-40, 0, 46), arm_l=(-38, 0, -52), forearm_r=(40, 0, 0), forearm_l=(44, 0, 0))
    grab = dict(arm_r=(-52, 0, 30), arm_l=(52, 0, -34), forearm_r=(10, 0, 0), forearm_l=(24, 0, 0))
    hold = dict(arm_r=(-44, 0, 34), arm_l=(66, 0, -22), forearm_r=(14, 0, 0), forearm_l=(34, 0, 0))
    near = head_at((-4, 0, 0), (0, -5.0, 2.5), (-8, 0, 0), (32, -7.5), -14, (-10, -18), **wide)          # desce e olha, torta
    loom = head_at((-6, 0, 0), (0, -9.0, 3.0), (-12, 0, 0), (21.5, -9.5), -2, (0, 6), **wide)              # na sua cara, aberta
    linger = head_at((-7, 0, 0), (0, -9.6, 3.0), (-13, 0, 0), (20.5, -10.5), 0, (0, -5), **wide)
    cock = head_at((10, 0, 0), (0, -6.5, 7.5), (6, 0, 0), (31, 1.5), -10, (0, 0), **back)             # recua de estalo
    smear = head_at((-8, 0, 0), (0, -8.0, -1.0), (-16, 0, 0), (21, -15.0), -2, (0, 0), **back)
    snap = head_at((-9, 0, 0), (0, -8.5, -2.0), (-20, 0, 0), (18, -18.5), 2, (0, 0), **grab)
    press = head_at((-10, 0, 0), (0, -8.8, -2.5), (-22, 0, 0), (17, -19.0), -2, (0, 0), **hold)
    tear = head_at((12, 6, 0), (0, 1.0, 4.0), (14, 6, 0), (36, -3.0), 16, (10, 20), arm_r=(-10, 0, 24), arm_l=(30, 0, -30),
                   forearm_r=(26, 0, 0), forearm_l=(60, 0, 0))
    over = head_at((6, 2, 0), (0, 1.0, 1.5), (6, 2, 0), (47, 6.5), 10, (0, 6), arm_r=(4, 0, 10), arm_l=(10, 0, -12),
                   forearm_r=(10, 0, 0), forearm_l=(20, 0, 0))
    b0, b1 = h - 0.055, h + 0.28                                     # começa o bote; solta o que mordeu
    frames = {0.0: (rest, "inout"), 0.30: (near, "inout"), 0.52: (loom, "inout"), 0.68: (linger, "inout"), b0 - 0.02: (cock, "out"),
              b0: (cock, "linear"), h - 0.014: (smear, "in"), h + 0.010: (snap, "linear"), h + 0.08: (press, "out"), b1: (press, "inout"),
              b1 + 0.10: (tear, "snap"), b1 + 0.22: (over, "inout"), L: (rest, "inout")}
    posekeys(a, {t: ({b: v for b, v in P.items() if b != "_reach"}, e) for t, (P, e) in frames.items()})
    ease = {"inout": "s", "linear": "l", "snap": "out"}
    stretch(a, curve(*[(t, P.get("_reach", 0.0), ease.get(e, e)) for t, (P, e) in frames.items()]))
    # a boca: uma fresta que se abre devagar, escancara, fica (o convite), passa do aberto no bote e bate
    gape = curve((0.14, 0, "s"), (0.32, 0.24, "s"), (0.54, 0.92, "s"), (b0, 1.0, "s"), (h - 0.014, 1.2, "l"), (h + 0.012, -0.05, "in"),
                 (h + 0.045, 0.16, "out"), (h + 0.08, 0.0, "s"), (b1 + 0.02, 0.0, "s"), (b1 + 0.10, 0.4, "out"), (L - 0.06, 0.0, "s"))
    teeth = curve((0.18, 0, "s"), (0.50, 1.0, "out"), (b1 + 0.10, 1.0, "s"), (L - 0.10, 0.0, "s"))
    jaw = curve((0.10, 0, "s"), (0.32, 0.25, "s"), (0.54, 0.95, "s"), (b0, 1.05, "s"), (h - 0.014, 1.3, "l"), (h + 0.012, -0.85, "in"),
                (h + 0.045, -0.3, "out"), (h + 0.08, -0.8, "s"), (b1 + 0.02, -0.8, "s"), (b1 + 0.10, 0.5, "out"), (L - 0.05, 0, "s"))
    maw_open(a, gape, teeth, jaw)
    # a cabeça distorcida: incha enquanto se abre, vira borrão no bote (comprida no rumo do golpe), amassa no impacto e assenta
    sx = curve((0.2, 1, "s"), (0.54, 1.5, "s"), (b0 - 0.04, 1.6, "s"), (b0, 1.35, "s"), (h - 0.014, 1.02, "l"), (h + 0.012, 1.95, "l"),
               (h + 0.06, 1.4, "out"), (h + 0.11, 1.5, "s"), (b1, 1.45, "s"), (b1 + 0.2, 1.0, "s"), (L, 1.0, "s"))
    sz = curve((0.2, 1, "s"), (0.54, 1.4, "s"), (b0 - 0.04, 1.5, "s"), (b0, 1.0, "s"), (h - 0.014, 3.0, "l"), (h + 0.012, 0.85, "l"),
               (h + 0.06, 1.55, "out"), (h + 0.11, 1.4, "s"), (b1, 1.4, "s"), (b1 + 0.2, 1.0, "s"), (L, 1.0, "s"))
    a.add("shade_head", "scale", lambda t: V(sx(t) - 1, sx(t) - 1, sz(t) - 1))
    # arranca: sacode com a boca fechada, cada puxão mais largo, e o corpo vai atrás
    worry = lambda t: pulse(t, h + 0.08, h + 0.11, b1 - 0.04, b1 + 0.03)
    a.add("shade_neck", "rot", lambda t: V(3 * math.sin(TAU * 11 * (t - h)), 0, 12 * math.sin(TAU * 7 * (t - h - 0.08))) * worry(t))
    a.add("shade_head", "rot", lambda t: V(0, 12 * math.sin(TAU * 7 * (t - h - 0.05)), 24 * math.sin(TAU * 7 * (t - h - 0.08) + 0.9)) * worry(t))
    a.add("shade_root", "rot", lambda t: V(0, 4 * math.sin(TAU * 7 * (t - h - 0.11)), 0) * worry(t))
    # de fome: treme no lugar, a cabeça mais que o corpo
    hunger = lambda t: pulse(t, 0.40, 0.56, b0 - 0.08, b0 - 0.02)
    shiver(a, 1.4, hunger, hz=(9.0, 12.0))
    a.add("shade_head", "rot", lambda t: V(2.0 * math.sin(TAU * 13 * t), 0, 3.0 * math.sin(TAU * 10 * t + 1.0)) * hunger(t))
    for s_ in ("l", "r"):
        a.add(CLAWS[s_], "rot", lambda t, i: V(-34 * pulse(t, 0.2, 0.5, b0, h) + 40 * pulse(t, h, h + 0.04, b1, b1 + 0.15), 0, 0))
    alive(a, L, 1.2, 1.1)
    quiet_jaw(a, lambda t: 1.0)
    tr = a.track("shade_head", "rotation")                           # o tique da cabeça da sombra viva não disputa com a mordida
    wave_head = tr.layers[-1]
    tr.layers[-1] = lambda t: np.asarray(wave_head(t), float) * (1 - pulse(t, 0.1, 0.3, L - 0.2, L))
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
    cry = lambda t: pulse(t, 0.70, 0.80, 1.0, 1.16)                                                      # noqa: E731
    maw_open(a, lambda t: 0.9 * cry(t) * (1 + 0.1 * math.sin(TAU * 18 * t)), cry, lambda t: 1.0 * cry(t))        # o elmo se rasga: a boca que ela não tinha
    for s_ in ("l", "r"):
        a.add(CLAWS[s_], "rot", lambda t, i: V(30 * pulse(t, 0.1, 0.4, 0.5, 0.65) - 35 * pulse(t, 0.68, 0.76, 1.0, 1.3),
                                               0, 0))
    shiver(a, 4.0, lambda t: pulse(t, 0.0, 0.4, 0.45, 0.55) + 0.6 * pulse(t, 0.76, 0.8, 0.95, 1.1))
    fc.enveloped(a, lambda t: smooth(t / L), lambda: shade_wave(a, L, 1.5))
    fc.rune_pattern(a, fc.runes(m, "shade_sword"), [("strobe", 0.1, 0.75, None)])


# ---- R4: o repertório de parceira


# Refeitas em 2026-12-10 (a primeira versão foi reprovada como "travada"): pose a pose, com o corpo inteiro chegando
# junto em cada chave, parando congelado nos picos e os farrapos só no seno de sempre. Agora, nas cinco:
#   - ação sobreposta: a raiz puxa, o tronco e a cabeça vêm logo, os braços depois; antebraço, mão, garras e lâmina
#     ficam no tempo da chave (chegam por último, como chicote) (`LEAD`, `whip`);
#   - nenhuma pausa parada: a segunda chave de uma "pausa" é a mesma pose um pouco mais fundo (`deeper`), então o
#     corpo segue indo para lá enquanto treme;
#   - antecipação pequena ao contrário antes de cada armação, e sobra depois do golpe (passa do ponto e volta);
#   - arrasto: farrapos, capa, tentáculos e penacho levam uma mola que reage à velocidade do corpo (`drag`): ficam
#     para trás no bote e chicoteiam depois que ele para. O seno da sombra viva continua por baixo.

LEAD = {"shade_root": 0.08, "shade_body": 0.06, "shade_neck": 0.07, "shade_arm_r": 0.03, "shade_arm_l": 0.03}


def deeper(P, k=1.08, drift=None):
    """A mesma pose um pouco mais fundo (a pausa que continua indo); drift: {osso: {canal: soma}}."""
    out = {b: {c: v * k for c, v in ch.items()} for b, ch in P.items()}
    for b, ch in (drift or {}).items():
        for c, v in ch.items():
            out.setdefault(b, {})[c] = out.get(b, {}).get(c, V(0, 0, 0)) + v
    return out


def mixed(A, B, u):
    """Entre duas poses (osso que falta numa = zero)."""
    out = {}
    for b in set(A) | set(B):
        for c in set(A.get(b, {})) | set(B.get(b, {})):
            va = A.get(b, {}).get(c, V(0, 0, 0))
            vb = B.get(b, {}).get(c, V(0, 0, 0))
            out.setdefault(b, {})[c] = va + (vb - va) * u
    return out


def _vel(a, bone, ch, t, dt=1.0 / 60):
    tr = a.track(bone, ch)
    t0, t1 = max(0.0, t - dt), min(a.length, t + dt)
    return (np.asarray(tr.value(t1), float) - np.asarray(tr.value(t0), float)) / max(1e-6, t1 - t0)


def _cached(fn):
    """O sinal da mola é lido milhares de vezes por simulação: guarda por instante (1/240 s)."""
    memo = {}

    def f(t):
        k = round(t * 240)
        if k not in memo:
            memo[k] = np.asarray(fn(k / 240.0), float)
        return memo[k]
    return f


def _soft(x, cap):
    return cap * math.tanh(x / cap)


STRIPS = ([[f"shade_cloak_c{i}" for i in range(1, 6)], [f"shade_cloak_l{i}" for i in range(1, 5)],
           [f"shade_cloak_r{i}" for i in range(1, 5)]]
          + [[f"shade_tatter_{j}_{i}" for i in range(1, 4)] for j in range(1, 4)]
          + [[f"shade_tendril_{j}_{i}" for i in range(1, 6)] for j in range(1, 5)]
          + [[f"shade_rag_{j}"] for j in range(1, 10)])


def drag(a, gain=1.0):
    """Os pedaços soltos atrasam o corpo: uma mola em cada tira, puxada pela velocidade da raiz e do tronco. Andar
    para a frente (z menor) e tombar para a frente (x menor) jogam as pontas para trás (+x, a convenção da capa do
    campeão); girar torce as tiras ao contrário. Quando o corpo para, a mola passa do ponto e volta (o chicote)."""
    def drv(t):
        vp = _vel(a, "shade_root", "position", t)
        vr = _vel(a, "shade_root", "rotation", t) + _vel(a, "shade_body", "rotation", t)
        return V(_soft(-vp[2] * 0.45 - vr[0] * 0.06, 40), _soft(-vr[1] * 0.05, 30), _soft(-vr[2] * 0.05, 25))
    drv = _cached(drv)
    for chain in STRIPS:
        follow_through(a, chain, drv, stiffness=48, damping=7, gain=gain, lag=0.05, axis=(1, 1, 1))
    plume = lambda t: V(_soft(-(_vel(a, "shade_neck", "rotation", t)[0] + _vel(a, "shade_root", "rotation", t)[0])
                              * 0.05 - _vel(a, "shade_root", "position", t)[2] * 0.3, 35), 0, 0)
    plume = _cached(plume)
    follow_through(a, [f"shade_plume_{i}" for i in range(1, 5)], plume, stiffness=55, damping=7, gain=gain, lag=0.04)


def whip(a, side, gain=1.0):
    """O antebraço, a mão e as garras de um lado atrasam o braço (o cotovelo dobra no bote e estala depois)."""
    up = f"shade_arm_{side}"
    drv = lambda t: V(_soft(-_vel(a, up, "rotation", t)[0] * 0.035, 30), 0, _soft(-_vel(a, up, "rotation", t)[2]
                                                                                    * 0.03, 25))
    drv = _cached(drv)
    follow_through(a, [f"shade_forearm_{side}", f"shade_hand_{side}"], drv, stiffness=70, damping=9, gain=gain,
                   lag=0.03, axis=(1, 0, 1))
    for j in range(1, 5):
        follow_through(a, [f"shade_claw_{side}{j}_{i}" for i in range(1, 4)], drv, stiffness=80, damping=9,
                       gain=0.5 * gain, lag=0.02, axis=(1, 0, 0))


def alive(a, L, gain=1.0, wave=1.0):
    """O que toda animação de golpe da sombra leva por cima das chaves."""
    shade_wave(a, L, wave)
    drag(a, gain)
    whip(a, "r", gain)
    whip(a, "l", gain)


def dive_cut(m):
    """O mergulho cortante: um afundar curto (antecipação), sobe e se arqueia para trás com a espada acima do elmo (a
    linha já está no chão), continua subindo e tremendo no alto, e se joga de frente, o corpo deitado no ar e a
    lâmina rente ao chão; o servidor leva o corpo pela linha (o passo) e o corte cai no fim dela; a lâmina passa do
    ponto, o corpo quica e ela volta a se erguer, os farrapos chicoteando por cima."""
    D = DIVE
    a = m.anim("dive_cut", D["L"])
    rest = {"shade_root": {"rot": V(0, 0, 0), "pos": V(0, 0, 0)}, "shade_body": {"rot": V(0, 0, 0)},
            "shade_neck": {"rot": V(0, 0, 0)}, "shade_arm_r": {"rot": V(0, 0, 0)},
            "shade_forearm_r": {"rot": V(0, 0, 0)}, "shade_sword": {"rot": V(0, 0, 0)},
            "shade_arm_l": {"rot": V(0, 0, 0)}, "shade_forearm_l": {"rot": V(0, 0, 0)}}
    dip = {"shade_root": {"rot": V(-8, 4, 0), "pos": V(0, -2.0, -0.5)}, "shade_body": {"rot": V(-8, 3, 0)},
           "shade_neck": {"rot": V(10, -6, 0)}, "shade_arm_r": {"rot": V(20, 0, 6)},
           "shade_forearm_r": {"rot": V(25, 0, 0)}, "shade_sword": {"rot": V(-10, 0, 0)},
           "shade_arm_l": {"rot": V(15, 0, -12)}, "shade_forearm_l": {"rot": V(20, 0, 0)}}
    rise = {"shade_root": {"rot": V(18, -10, 0), "pos": V(0, 5.0, 3.0)}, "shade_body": {"rot": V(14, -8, 0)},
            "shade_neck": {"rot": V(-16, 10, 0)}, "shade_arm_r": {"rot": V(165, 0, 14)},
            "shade_forearm_r": {"rot": V(20, 0, 0)}, "shade_sword": {"rot": V(40, 0, 0)},
            "shade_arm_l": {"rot": V(-20, 0, -45)}, "shade_forearm_l": {"rot": V(30, 0, 0)}}
    top = deeper(rise, 1.1, {"shade_root": {"pos": V(0, 1.2, 0.8)}, "shade_neck": {"rot": V(-6, 0, 0)}})
    dive = {"shade_root": {"rot": V(-46, 0, 0), "pos": V(0, 6.0, -6.0)}, "shade_body": {"rot": V(-10, 0, 0)},
            "shade_neck": {"rot": V(34, 0, 0)}, "shade_arm_r": {"rot": V(128, 0, -8)},
            "shade_forearm_r": {"rot": V(-6, 0, 0)}, "shade_sword": {"rot": V(12, 0, 0)},
            "shade_arm_l": {"rot": V(-60, 0, -20)}, "shade_forearm_l": {"rot": V(10, 0, 0)}}
    stretch = deeper(dive, 1.08, {"shade_root": {"pos": V(0, -1.0, -1.5)}, "shade_arm_r": {"rot": V(-12, 0, -10)}})
    cut = {"shade_root": {"rot": V(-34, 18, 0), "pos": V(0, 4.5, -7.0)}, "shade_body": {"rot": V(-10, 22, 0)},
           "shade_neck": {"rot": V(30, -14, 0)}, "shade_arm_r": {"rot": V(70, 0, -70)},
           "shade_forearm_r": {"rot": V(-10, 0, 0)}, "shade_sword": {"rot": V(10, 0, 0)},
           "shade_arm_l": {"rot": V(-50, 0, -30)}, "shade_forearm_l": {"rot": V(15, 0, 0)}}
    over = deeper(cut, 1.15, {"shade_root": {"pos": V(0, -1.2, -0.8)}})
    rebound = mixed(cut, rest, 0.55)
    rebound["shade_root"]["pos"] = rebound["shade_root"]["pos"] + V(0, 1.5, 0)
    settle = mixed(cut, rest, 0.8)
    posekeys(a, {0.0: rest, 0.12: (dip, "inout"), D["lock"]: (rise, "windup"), D["dash0"] - 0.03: (top, "out"),
                 D["dash0"] + 0.05: (dive, "snap"), D["dash1"]: (stretch, "linear"), D["cut"] + 0.05: (cut, "snap"),
                 D["cut"] + 0.13: (over, "out"), D["cut"] + 0.38: (rebound, "inout"),
                 D["cut"] + 0.58: (settle, "inout"), D["L"]: (rest, "inout")}, lead=LEAD)
    a.add(CLAWS["l"], "rot", lambda t, i: V(-35 * pulse(t, 0.1, D["lock"], D["dash0"], D["dash0"] + 0.1), 0, 0))
    shiver(a, 2.5, lambda t: pulse(t, D["lock"] - 0.1, D["lock"], D["dash0"] - 0.08, D["dash0"]))
    alive(a, D["L"], 1.3, 1.2)
    fc.rune_pattern(a, fc.runes(m, "shade_sword"), [("fill_rev", D["line"], D["dash0"], None),
                                                     ("blink", D["dash0"], D["cut"] + 0.1, None)])


def claw_pull(m):
    """A garra que puxa: um tranco curto para a frente (antecipação), o braço esquerdo vai para trás e a garra se
    abre, o corpo torce e continua torcendo, a cabeça aponta; arremessa a garra com um bote da raiz (o braço vem
    depois do corpo, a mão por último), fecha no impacto (agarrou) e dá um tranco para trás puxando com o corpo
    inteiro (o jogador vem junto, para ELE); a garra solta com um sacudir e o corpo assenta."""
    L, h = CLAW["L"], CLAW["hit"]
    a = m.anim("claw_pull", L)
    rest = {"shade_root": {"rot": V(0, 0, 0), "pos": V(0, 0, 0)}, "shade_body": {"rot": V(0, 0, 0)},
            "shade_neck": {"rot": V(0, 0, 0)}, "shade_arm_l": {"rot": V(0, 0, 0)},
            "shade_forearm_l": {"rot": V(0, 0, 0)}, "shade_hand_l": {"rot": V(0, 0, 0)},
            "shade_arm_r": {"rot": V(0, 0, 0)}}
    twitch = {"shade_root": {"rot": V(-5, -6, 0), "pos": V(0, -0.5, -1.0)}, "shade_body": {"rot": V(-4, -6, 0)},
              "shade_neck": {"rot": V(-8, 8, 0)}, "shade_arm_l": {"rot": V(18, 0, -8)},
              "shade_forearm_l": {"rot": V(-10, 0, 0)}, "shade_hand_l": {"rot": V(0, 0, 0)},
              "shade_arm_r": {"rot": V(-8, 0, 6)}}
    draw = {"shade_root": {"rot": V(8, 24, 0), "pos": V(0, 1.0, 2.5)}, "shade_body": {"rot": V(6, 20, 0)},
            "shade_neck": {"rot": V(-10, -26, 0)}, "shade_arm_l": {"rot": V(-50, 0, -40)},
            "shade_forearm_l": {"rot": V(60, 0, 0)}, "shade_hand_l": {"rot": V(20, 0, 0)},
            "shade_arm_r": {"rot": V(20, 0, 25)}}
    cocked = deeper(draw, 1.1, {"shade_root": {"pos": V(0, 0.6, 0.6)}})
    throw = {"shade_root": {"rot": V(-12, -12, 0), "pos": V(0, -0.5, -6.0)}, "shade_body": {"rot": V(-10, -14, 0)},
             "shade_neck": {"rot": V(-14, 12, 0)}, "shade_arm_l": {"rot": V(92, 0, -4)},
             "shade_forearm_l": {"rot": V(-4, 0, 0)}, "shade_hand_l": {"rot": V(-10, 0, 0)},
             "shade_arm_r": {"rot": V(-25, 0, 20)}}
    reach = deeper(throw, 1.1, {"shade_root": {"pos": V(0, -0.3, -1.0)}})
    yank = {"shade_root": {"rot": V(18, 16, 0), "pos": V(0, 1.5, 4.0)}, "shade_body": {"rot": V(16, 18, 0)},
            "shade_neck": {"rot": V(10, -10, 0)}, "shade_arm_l": {"rot": V(20, 0, -20)},
            "shade_forearm_l": {"rot": V(70, 0, 0)}, "shade_hand_l": {"rot": V(30, 0, 0)},
            "shade_arm_r": {"rot": V(30, 0, 30)}}
    heave = deeper(yank, 1.12, {"shade_root": {"pos": V(0, 0.5, 0.8)}})
    settle = mixed(yank, rest, 0.6)
    posekeys(a, {0.0: rest, 0.14: (twitch, "inout"), h - 0.2: (draw, "windup"), h - 0.05: (cocked, "out"),
                 h: (throw, "easeInCubic"), h + 0.07: (reach, "snap"), h + 0.3: (yank, "snap"),
                 h + 0.45: (heave, "out"), h + 0.62: (settle, "inout"), L: (rest, "inout")}, lead=LEAD)
    # garra: abre na armação, fecha num estalo no impacto e segura até soltar
    a.add(CLAWS["l"], "rot", lambda t, i: V(-40 * pulse(t, h - 0.35, h - 0.1, h - 0.02, h)
                                            + 45 * pulse(t, h, h + 0.04, h + 0.5, h + 0.7), 0, 0))
    a.add("shade_hand_l", "rot", lambda t: V(0, 0, 12 * math.sin(TAU * 9 * (t - h - 0.5)))
          * pulse(t, h + 0.5, h + 0.55, h + 0.65, h + 0.75))
    shiver(a, 2.0, lambda t: pulse(t, h + 0.06, h + 0.1, h + 0.3, h + 0.36))
    alive(a, L, 1.2, 1.1)
    fc.rune_pattern(a, fc.runes(m, "shade_sword"), [("tip", h - 0.4, h + 0.3, None)])


def scream(m):
    """O grito que empurra: puxa o ar devagar (encolhe em duas tomadas, os braços se cruzando na frente, a cabeça
    descendo, os farrapos se recolhendo e apertando), e abre tudo de uma vez: a cabeça vem para a frente na ponta do pescoço, o elmo se
    parte e a goela fica virada para você (2026-12-25: antes ela gritava de boca fechada, olhando para o chão); os braços e as garras
    escancaram por último e passam do ponto. Enquanto dura o grito o contorno dela não para no lugar: a cabeça estica e engorda a cada
    quadro (borrão de grito). Depois afrouxa e cai um pouco para a frente, esvaziada, antes de voltar."""
    L, h = SCREAM["L"], SCREAM["hit"]
    a = m.anim("shade_scream", L, fps=60)
    rest = {"shade_root": {"rot": V(0, 0, 0), "pos": V(0, 0, 0)}, "shade_body": {"rot": V(0, 0, 0)},
            "shade_neck": {"rot": V(0, 0, 0)}, "shade_arm_r": {"rot": V(0, 0, 0)},
            "shade_arm_l": {"rot": V(0, 0, 0)}, "shade_forearm_r": {"rot": V(0, 0, 0)},
            "shade_forearm_l": {"rot": V(0, 0, 0)}}
    curl = {"shade_root": {"rot": V(10, 0, 0), "pos": V(0, -2.0, 0)}, "shade_body": {"rot": V(22, 0, 0)},
            "shade_neck": {"rot": V(24, 0, 0)}, "shade_arm_r": {"rot": V(45, 0, 35)},
            "shade_arm_l": {"rot": V(45, 0, -35)}, "shade_forearm_r": {"rot": V(70, 0, 0)},
            "shade_forearm_l": {"rot": V(70, 0, 0)}}
    breath = mixed(rest, curl, 0.55)
    breath["shade_root"]["pos"] = breath["shade_root"]["pos"] + V(0, 0.8, 0)       # a primeira tomada sobe um pouco
    tight = deeper(curl, 1.1, {"shade_root": {"pos": V(0, -0.6, 0)}})
    for P in (rest, breath, curl, tight):
        P["shade_head"] = {"rot": V(0, 0, 0)}
    open_ = dict(arm_r=(-15, 0, 85), arm_l=(-15, 0, -85), forearm_r=(-15, 0, 0), forearm_l=(-15, 0, 0))
    more = dict(arm_r=(-20, 0, 98), arm_l=(-20, 0, -98), forearm_r=(-22, 0, 0), forearm_l=(-22, 0, 0))
    less = dict(arm_r=(-12, 0, 72), arm_l=(-12, 0, -72), forearm_r=(-10, 0, 0), forearm_l=(-10, 0, 0))
    burst = head_at((-7, 0, 0), (0, 1.0, 1.0), (-14, 0, 0), (36, -9.0), -10, (0, -4), **open_)
    wide = head_at((-9, 0, 0), (0, 0.6, 0.0), (-17, 0, 0), (33, -11.5), -12, (0, 7), **more)
    hold = head_at((-7, 0, 0), (0, 0.4, 0.4), (-13, 0, 0), (35, -9.5), -8, (0, -9), **less)
    spent = {"shade_root": {"rot": V(8, 0, 0), "pos": V(0, -0.8, -0.5)}, "shade_body": {"rot": V(10, 0, 0)},
             "shade_neck": {"rot": V(14, 0, 4)}, "shade_arm_r": {"rot": V(-8, 0, 20)},
             "shade_arm_l": {"rot": V(-8, 0, -20)}, "shade_forearm_r": {"rot": V(15, 0, 0)},
             "shade_forearm_l": {"rot": V(15, 0, 0)}, "shade_head": {"rot": V(-10, 0, -6)}}
    frames = {0.0: (rest, "linear"), h - 0.45: (breath, "inout"), h - 0.12: (curl, "windup"), h - 0.03: (tight, "out"),
              h + 0.04: (burst, "snap"), h + 0.14: (wide, "out"), h + 0.42: (hold, "inout"), h + 0.6: (spent, "inout"), L: (rest, "inout")}
    posekeys(a, {t: ({b: v for b, v in P.items() if b != "_reach"}, e) for t, (P, e) in frames.items()},
             lead={"shade_root": 0.05, "shade_body": 0.06, "shade_neck": 0.03, "shade_arm_r": 0.01, "shade_arm_l": 0.01})
    stretch(a, curve(*[(t, P.get("_reach", 0.0), {"snap": "out", "linear": "l", "out": "out"}.get(e, "s")) for t, (P, e) in frames.items()]))
    # a boca: aperta enquanto puxa o ar, rasga no grito e treme aberta; fecha torta
    cry = lambda t: pulse(t, h - 0.02, h + 0.05, h + 0.40, h + 0.56)                                    # noqa: E731
    buzz = lambda t, hz, ph=0.0: math.sin(TAU * hz * (t - h) + ph)                                      # noqa: E731
    maw_open(a, lambda t: (1.05 + 0.12 * buzz(t, 19.0)) * cry(t), curve((h - 0.10, 0, "s"), (h + 0.03, 1.0, "out"), (h + 0.42, 1.0, "s"), (h + 0.6, 0, "s")),
             lambda t: -0.25 * pulse(t, 0.05, h - 0.2, h - 0.08, h - 0.02) + (1.1 + 0.16 * buzz(t, 23.0, 1.0)) * cry(t))
    # o borrão do grito: a cabeça nunca tem a mesma forma em dois quadros
    swell = lambda t: 0.34 * cry(t)                                                                       # noqa: E731
    a.add("shade_head", "scale", lambda t: V(swell(t) + 0.10 * buzz(t, 17.0) * cry(t), swell(t) - 0.10 * buzz(t, 17.0, 0.8) * cry(t),
                                             swell(t) + 0.16 * buzz(t, 21.0, 2.0) * cry(t) + 0.9 * pulse(t, h - 0.03, h + 0.01, h + 0.03, h + 0.09)))
    a.add("shade_head", "rot", lambda t: V(2.5 * buzz(t, 23.0), 3.0 * buzz(t, 19.0, 1.2), 4.0 * buzz(t, 14.0, 0.4)) * cry(t))
    for s_ in ("l", "r"):
        a.add(CLAWS[s_], "rot", lambda t, i: V(30 * pulse(t, 0.1, h - 0.15, h - 0.05, h)
                                               - 40 * pulse(t, h, h + 0.05, h + 0.4, h + 0.6), 0, 0))
    shiver(a, 4.5, lambda t: pulse(t, h, h + 0.03, h + 0.45, h + 0.6), hz=(13.0, 17.0))
    alive(a, L, 1.4, 1.3)
    quiet_jaw(a, lambda t: pulse(t, 0.05, 0.2, h + 0.55, h + 0.7))
    fc.rune_pattern(a, fc.runes(m, "shade_sword"), [("strobe", h - 0.5, h + 0.45, None)])


def rag_sweep(m):
    """A varrida de farrapos: um meio giro curto para a esquerda (antecipação), afunda e torce para a direita com os
    braços recolhidos atrás do quadril (continua torcendo, mola armada), e gira para a esquerda rente ao chão: o
    quadril vai primeiro, o tronco e a cabeça depois, os braços abertos por último; a capa e os tentáculos vêm atrás em
    leque; passa do ponto, desenrola em duas voltas e assenta."""
    L, h = RAG["L"], RAG["hit"]
    a = m.anim("rag_sweep", L)
    rest = {"shade_root": {"rot": V(0, 0, 0), "pos": V(0, 0, 0)}, "shade_body": {"rot": V(0, 0, 0)},
            "shade_neck": {"rot": V(0, 0, 0)}, "shade_arm_r": {"rot": V(0, 0, 0)},
            "shade_arm_l": {"rot": V(0, 0, 0)}, "shade_sword": {"rot": V(0, 0, 0)}}
    antic = {"shade_root": {"rot": V(-4, 14, 0), "pos": V(0, 0.6, 0)}, "shade_body": {"rot": V(-3, 8, 0)},
             "shade_neck": {"rot": V(0, -10, 0)}, "shade_arm_r": {"rot": V(10, 0, 15)},
             "shade_arm_l": {"rot": V(5, 0, -12)}, "shade_sword": {"rot": V(5, 0, 0)}}
    coil = {"shade_root": {"rot": V(14, -55, 0), "pos": V(0, -2.0, 1.0)}, "shade_body": {"rot": V(10, -25, 0)},
            "shade_neck": {"rot": V(-6, 60, 0)}, "shade_arm_r": {"rot": V(-35, 0, 60)},
            "shade_arm_l": {"rot": V(20, 0, 30)}, "shade_sword": {"rot": V(30, 0, 0)}}
    wound = deeper(coil, 1.08, {"shade_root": {"pos": V(0, -0.5, 0)}})
    spin = {"shade_root": {"rot": V(-6, 75, 0), "pos": V(0, -1.5, -1.5)}, "shade_body": {"rot": V(-6, 30, 0)},
            "shade_neck": {"rot": V(0, -55, 0)}, "shade_arm_r": {"rot": V(10, 0, 82)},
            "shade_arm_l": {"rot": V(10, 0, -70)}, "shade_sword": {"rot": V(20, 0, 0)}}
    over = deeper(spin, 1.15)
    back = deeper(spin, 0.7)
    settle = deeper(spin, 0.85)
    posekeys(a, {0.0: rest, 0.2: (antic, "inout"), h - 0.1: (coil, "windup"), h - 0.03: (wound, "out"),
                 h + 0.2: (spin, "easeInCubic"), h + 0.3: (over, "snap"), h + 0.48: (back, "inout"),
                 h + 0.62: (settle, "inout"), L: (rest, "inout")},
            lead={"shade_root": 0.1, "shade_body": 0.06, "shade_neck": 0.05, "shade_arm_r": 0.02,
                  "shade_arm_l": 0.02})
    a.add(CLAWS["l"] + CLAWS["r"], "rot", lambda t, i: V(-30 * pulse(t, h - 0.2, h, h + 0.3, h + 0.5), 0, 0))
    fc.enveloped(a, lambda t: 1.0 + 1.2 * pulse(t, h - 0.05, h + 0.15, h + 0.4, h + 0.7),
                 lambda: shade_wave(a, L, 1.0))
    drag(a, 1.5)
    whip(a, "r", 1.3)
    whip(a, "l", 1.3)
    fc.rune_pattern(a, fc.runes(m, "shade_sword"), [("alt", h - 0.5, h + 0.2, None)])


def reel(m):
    """Atordoada (D2): o golpe a joga para trás de estalo; a raiz vai primeiro e a cabeça e os braços chicoteiam
    depois (passam do ponto); ela fica pendurada no ar, curvada, os braços caídos, balançando nos fios de um lado para
    o outro e tremendo; as runas apagam e voltam piscando antes de ela se endireitar."""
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
    flung = deeper(thrown, 1.15, {"shade_root": {"pos": V(0, 0.4, 0.8)}})
    droop = {"shade_root": {"rot": V(14, 4, -4), "pos": V(0, -2.0, 1.5)}, "shade_body": {"rot": V(18, 0, 0)},
             "shade_neck": {"rot": V(34, -10, -12)}, "shade_arm_r": {"rot": V(-32, 0, 6)},
             "shade_arm_l": {"rot": V(-32, 0, -6)}, "shade_forearm_r": {"rot": V(8, 0, 0)},
             "shade_forearm_l": {"rot": V(8, 0, 0)}}
    sway = deeper(droop, 1.05, {"shade_root": {"rot": V(-3, -8, 9), "pos": V(0, -0.4, 0)},
                                "shade_neck": {"rot": V(4, 18, 22)}})
    sway2 = deeper(droop, 0.95, {"shade_root": {"rot": V(2, 4, -3)}, "shade_neck": {"rot": V(0, -6, -8)}})
    lift = mixed(droop, rest, 0.6)
    lift["shade_neck"]["rot"] = lift["shade_neck"]["rot"] + V(-12, 0, 0)    # a cabeça sobe antes do corpo
    posekeys(a, {0.0: rest, 0.08: (thrown, "snap"), 0.17: (flung, "out"), 0.42: (droop, "inout"),
                 0.75: (sway, "inout"), 1.05: (sway2, "inout"), 1.27: (lift, "inout"), L: (rest, "inout")},
            lead={"shade_root": 0.04, "shade_body": 0.02})
    shiver(a, 3.5, lambda t: pulse(t, 0.05, 0.12, 0.3, 0.5) + 0.6 * pulse(t, 0.4, 0.6, 1.0, 1.2), hz=(10.0, 7.0))
    a.add("shade_jaw", "rot", lambda t: V(-28 * pulse(t, 0.0, 0.08, 0.2, 0.5), 0, 0))
    fc.enveloped(a, lambda t: 0.4 + 0.6 * smooth((t - 1.0) / 0.5), lambda: shade_wave(a, L, 1.0))
    drag(a, 1.5)
    whip(a, "r", 1.4)
    whip(a, "l", 1.4)
    quiet_jaw(a, lambda t: pulse(t, 0.0, 0.02, 0.6, 0.9))
    fc.rune_pattern(a, fc.runes(m, "shade_sword"), [("off", 0.05, 1.0, None), ("strobe", 1.0, 1.35, None)])


def torn(m):
    """Arrancada (o fim da luta): sem ele de pé, o que a prendia ao mundo a puxa para cima pelas costas. O gancho a
    arqueia de estalo; ela briga: dobra-se para a frente e para baixo, a garra esquerda esticada para ele, a espada
    arrastando; três puxões curtos a levantam, cada um mais alto, e ela volta um pouco entre eles; no grito o corpo
    estica, fino e comprido, braços e farrapos ficando para baixo, e some para o teto."""
    T = TORN
    L = T["L"]
    a = m.anim("torn", L)
    P = lambda root, pos, body, neck, ar, al, fr=0, fl=0: {                      # noqa: E731
        "shade_root": {"rot": V(*root), "pos": V(*pos)}, "shade_body": {"rot": V(*body)}, "shade_neck": {"rot": V(*neck)},
        "shade_arm_r": {"rot": V(*ar)}, "shade_arm_l": {"rot": V(*al)}, "shade_forearm_r": {"rot": V(fr, 0, 0)},
        "shade_forearm_l": {"rot": V(fl, 0, 0)}}
    O = (0, 0, 0)
    rest = P(O, O, O, O, O, O)
    hook = P((22, 0, 5), (0, 5, 3), (20, 0, 0), (34, 10, 8), (-30, 0, 62), (-34, 0, -70), -15, -15)
    held = deeper(hook, 1.1, {"shade_root": {"pos": V(0, 0.8, 0.4)}})
    cling = P((-34, -8, -6), (0, -5, -4), (-22, -10, 0), (26, 6, -8), (-8, 0, 26), (96, 0, -10), 10, 6)
    grip = deeper(cling, 1.06, {"shade_root": {"pos": V(0, -1, -1.5)}})
    p1 = P((10, 4, 8), (0, 9, 1), (10, 6, 0), (30, -12, 14), (-22, 0, 30), (70, 0, -22), -10, 14)
    b1 = P((-6, 2, 2), (0, 5, -1), (-6, 0, 0), (18, -4, 4), (-26, 0, 16), (78, 0, -14), 6, 8)
    p2 = P((14, -8, -10), (0, 19, 2), (12, -8, 0), (22, 14, -14), (-36, 0, 20), (40, 0, -30), -10, 10)
    b2 = P((0, -4, -2), (0, 15, 0), (0, 0, 0), (26, 4, -4), (-38, 0, 10), (34, 0, -16), 4, 4)
    p3 = P((8, 6, 6), (0, 30, 1), (4, 4, 0), (6, 8, 10), (-44, 0, 10), (-30, 0, -14), 0, 0)
    up = P((0, 0, 0), (0, 58, 0), (4, 0, 0), (16, 0, 0), (-52, 0, 4), (-52, 0, -4), 4, 4)
    q1, q2, q3 = T["pulls"]
    posekeys(a, {0.0: rest, T["hook"]: (hook, "snap"), 0.26: (held, "out"), T["cling"]: (cling, "inout"),
                 q1 - 0.07: (grip, "inout"), q1: (p1, "snap"), q1 + 0.13: (b1, "inout"), q2: (p2, "snap"),
                 q2 + 0.1: (b2, "inout"), q3: (p3, "snap"), T["rip"]: (deeper(p3, 1.05), "out"), T["gone"]: (up, "in"),
                 L: (up, "linear")}, lead={"shade_root": 0.03, "shade_body": 0.02})
    a.keys("shade_root", "scale", {0.0: V(1, 1, 1), T["rip"]: V(1, 1, 1), T["rip"] + 0.12: (V(0.8, 1.35, 0.8), "in"),
                                   T["gone"] - 0.03: (V(0.22, 2.6, 0.22), "in"), T["gone"]: (V(0, 0, 0), "step"),
                                   L: (V(0, 0, 0), "step")})
    shiver(a, 4.5, lambda t: pulse(t, 0.02, 0.1, 0.2, 0.35) + 0.7 * pulse(t, 0.4, 0.6, 1.1, 1.3), hz=(11.0, 8.0))
    a.add("shade_jaw", "rot", lambda t: V(-34 * pulse(t, 0.02, 0.1, 0.25, 0.45) - 46 * pulse(t, 1.05, 1.18, 1.9, 2.0), 0, 0))
    a.add(CLAWS["l"], "rot", lambda t, i: V(-34 * pulse(t, 0.0, 0.1, 0.2, 0.4) + 26 * pulse(t, 0.4, 0.55, 0.75, 0.85)
                                             - 30 * pulse(t, 0.8, 0.9, 1.9, 2.0), 0, 0))
    a.add(CLAWS["r"], "rot", lambda t, i: V(-30 * pulse(t, 0.0, 0.1, 0.25, 0.5), 0, 0))
    alive(a, L, 1.05, 0.9)
    quiet_jaw(a, lambda t: 1.0)
    fc.rune_pattern(a, fc.runes(m, "shade_sword"), [("strobe", 0.05, 1.25, None), ("off", 1.25, L, None)])


# ---- R4: o JSON de parceira (boss.partner, boss.ai, golpes novos)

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


def OWN(kind, volume=1.0, jitter=0.03):
    """Os sons dela (art/forge/sound/mobs/champion_shade.py)."""
    return snd(f"oldstories:fx.mob_champion_shade_{kind}", volume, 1.0, jitter)


WIDTH = 1.2


def edge(blocks):
    """Borda da área que se desenha no chão (blocos do meio do corpo) -> "reach" do JSON (fx.skills.shade_blows.area). Antes o
    "reach" era o número do desenho, e o golpe pegava 1,4 bloco além da marca."""
    return round(blocks - WIDTH / 2 - 0.828, 3)


def partner_attacks():
    D = DIVE
    return [
        # o mergulho: o esbarrão do passo é pouco; o dano é o corte da linha (boss.moves)
        {"anim": "dive_cut", "weight": 1.6, "min_range": 2.0, "max_range": 9.0, "length_ticks": ticks(D["L"]),
         "cooldown_ticks": 60, "recharge_ticks": 120, "turn_speed": 30, "sound": OWN("dive_warn", 1.5),
         "hits": [hit(D["dash0"] + 0.05, 0.3, 0.6, 360, 0.3, once=True)]},
        {"anim": "claw_pull", "weight": 1.2, "min_range": 0.0, "max_range": 3.7, "length_ticks": ticks(CLAW["L"]),
         "cooldown_ticks": 60, "recharge_ticks": 160, "turn_speed": 26, "track": True,
         "hits": [hit(CLAW["hit"], 0.3, edge(4.6), 60, 0.0)]},                # som: os fios (fx.skills.shade_blows)
        {"anim": "shade_scream", "weight": 1.0, "min_range": 0.0, "max_range": 3.0,
         "length_ticks": ticks(SCREAM["L"]), "cooldown_ticks": 40, "recharge_ticks": 100, "turn_speed": 20,
         # som: ela puxa o ar e grita (fx.skills.shade_blows: inhale, burst)
         "hits": [hit(SCREAM["hit"], 0.25, edge(4.2), 360, 0.0, None, aoe=True)]},
        {"anim": "rag_sweep", "weight": 1.4, "min_range": 0.0, "max_range": 2.6, "length_ticks": ticks(RAG["L"]),
         "cooldown_ticks": 50, "turn_speed": 24, "track": True, "sound": OWN("rag_warn", 1.5),
         "hits": [swept(RAG["hit"], 0.8, edge(4.0), 300, 0.4, OWN("rag_hit"), 4, 1, aoe=True)]},
    ]


def partner_moves():
    D = DIVE
    return {
        "memory_bite": {"hit_effect": {"effect": "oldstories:forgetting", "duration": 100, "repeat_ticks": 300}},
        "dive_cut": {"dash": {"lock_tick": hit_tick(D["lock"]), "start_tick": hit_tick(D["dash0"]),
                              "end_tick": hit_tick(D["dash1"]), "distance": 10.0, "overshoot": 2.5},
                     "line_marker": {"from_tick": hit_tick(D["line"]), "to_tick": hit_tick(D["cut"]),
                                     "spacing": 0.5, "every_ticks": 2},
                     "line_hits": [{"tick": hit_tick(D["cut"]), "dash": 0, "width": 1.0, "damage": 1.3,
                                    "knockback": 0.4,
                                    "sound": snd("oldstories:fx.champion_whisper", 1.6, 1.4)}],
                     "sounds": []},                                         # o raspado entra pelo champion_hazards
        # a garra traz o jogador para ELE (até 2 blocos dele); acertou, ele emenda (partner.after_pull)
        "claw_pull": {"pull": {"toward": "owner", "strength": 1.2, "up": 0.35, "stop": 2.0}},
        # o grito empurra para longe dela (ela está atrás do jogador: de volta para ele)
        "shade_scream": {"pull": {"toward": "self", "strength": -1.1, "up": 0.3}},
    }


def mob_json(ident):
    """O JSON do mob com os efeitos V2 dos golpes dela (R5; fx/skills/champion_strikes.py)."""
    from forge.fx.skills import champion_hazards as CH, champion_rites as CR, champion_steel as ST, champion_strikes as CS, shade_blows as SB
    return ST.apply_shade(SB.apply_shade(CR.apply_shade(CH.apply_shade(CS.apply_shade(_mob_json(ident))))))


def _mob_json(ident):
    return {
        "name": MOB_NAME, "level": 20, "behavior": "melee", "scale": 1.0,
        "texture": f"oldstories:textures/entity/{ident}.png",
        "size": "boss", "health": 200, "damage": 20, "defense": 0, "speed": 0.3, "follow_range": 40, "xp": 0,
        "sounds": {"hurt": OWN("hurt", 1.0, 0.06), "death": OWN("vanish", 1.5, 0.0)},
        "model": {
            "geo": f"oldstories:{ident}", "width": WIDTH, "height": 3.4, "hurt_ticks": 10,
            "flight": {"hover_height": 0.3, "max_height": 4.0, "combat_height": 0.5, "cruise_speed": 4.5, "accel": 14,
                       "turn_rate": 12,
                       "combat": {"orbit_radius": 5.0, "orbit_height": 1.0, "orbit_min_ticks": 60,
                                  "orbit_max_ticks": 100, "engage_speed": 1.2, "recover_ticks": 30,
                                  "recover_distance": 4.0}},
            "attacks": [
                {"anim": "shade_cleave", "weight": 2.0, "min_range": 0.0, "max_range": 2.8,
                 "length_ticks": ticks(CLEAVE["L"]), "cooldown_ticks": 80, "turn_speed": 20, "track": True,
                 "sound": OWN("cleave_warn", 1.5),
                 "hits": [hit(CLEAVE["hit"], 1.0, edge(3.6), 150, 0.6, None, aoe=True)]},
                {"anim": "memory_bite", "weight": 1.0, "min_range": 0.0, "max_range": 1.8,
                 "length_ticks": ticks(BITE["L"]), "cooldown_ticks": 80, "recharge_ticks": 300, "turn_speed": 24,
                 "track": True,                               # som: a goela e os dentes (fx.skills.shade_blows)
                 "hits": [hit(BITE["hit"], 0.4, edge(2.6), 90, 0.2)]},
                *partner_attacks(),
            ],
            "boss": {
                "minion": {"invulnerable": True,
                           "vanish_anim": "torn", "vanish_ticks": ticks(TORN["L"]),
                           "vanish_sound": OWN("vanish", 2.0, 0.0),
                           # D2: nunca morre; golpe forte, crítico ou skill empurra e atordoa, golpe comum deixa lenta
                           "stagger": {"strong": 6.0, "push": 0.9, "stun_ticks": ticks(REEL_LEN), "anim": "shade_reel",
                                       "stun_cooldown": 80, "slow_per_hit": 0.12, "slow_max": 0.6, "slow_ticks": 60,
                                       "sound": OWN("hurt", 1.5, 0.06)}},
                "moves": partner_moves(),
                "partner": PARTNER,
                "ai": AI,
            },
            "dormant": {"wake_range": 64, "wake_on_damage": False, "wake_anim": "emerge",
                        "wake_ticks": ticks(EMERGE_LEN), "leash_range": 64,
                        "wake_sound": OWN("emerge", 1.5, 0.0)},
        },
    }


def build(ident="champion_shade"):
    m = Model(ident, texture=256, nature="abissal", k=2, color="free", body="floating", focus="shade_head",
              waive={"mira claw_pull": "a mão fecha em você antes; o acerto é o puxão, e quem mostra é o fio"})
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
    torn(m)
    # parada antes de acordar (o tick em que nasce): a pose de repouso, igual ao fim do phase_break3 do campeão
    m.anim("perch", 1.0, loop=True).keys("shade_root", "scale", {0.0: 1.0, 1.0: 1.0})
    for a in m.anims.values() if isinstance(m.anims, dict) else m.anims:
        FS.hush_maw(a)
    m.gait("walk", stride=6.0)
    m.zfight_until = {"torn": TORN["rip"]}
    m.mob_json = mob_json(ident)
    m.preview = {"center": (0, 40, 6), "scale": 2.4}
    return m
