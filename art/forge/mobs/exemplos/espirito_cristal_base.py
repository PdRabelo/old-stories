"""Espírito de cristal, versão v2 (engine nova: K=2, pintor contínuo). Espiritual.

Fase D (docs/FORJA_MOBS_PLANO.md): um mob inédito gerado duas vezes. A geometria, as animações e o JSON
de comportamento são compartilhados com a v1 (espirito_cristal_v1.py); o que muda é a engine: a v1
arredonda tudo para pixel inteiro, não tem cards (vira placa de 1 px) e pinta por texel com chave.

Conceito: a memória de um mineiro que morreu numa mina de cristais do Véu ficou presa no cristal.
Não é fantasma de gente: é um pedaço de Véu que tomou a forma de quem foi. Corpo de facetas de
cristal (Véu profundo -> Cristal), veios de Lume nas fendas, núcleo no peito aceso, dois olhos de Lume
e um véu de memória que cai até o chão (cards com a borda desfiada). Ataca com lâminas de cristal que
descem do braço; atrai-se para as cavernas de cristal (GDD, zona "Cavernas de cristal").

Silhueta: alto e magro, ombros de cristal, duas lâminas nas mãos, coroa de três estilhaços, véu
comprido que dá a forma do espírito. Sem pés: o véu é o que toca o chão.
"""
import math

import numpy as np

from forge.core import Model, Paint, edge_ao, face_shade, grain, worley3, seam_distance, ragged, TAU

SIDE = {"r": 1, "l": -1}
MOB_NAME = "Espírito de Cristal"

SEAM = 1.0            # meia-largura do veio de Lume, em texels (0,5 px com k=2)
FACET_FREQ = 0.33     # facetas de ~3 px


def round_half_up(x):
    return math.floor(x + 0.5)


def place(m, bone, name, frm, to, paint, rnd=None, **kw):
    """Uma caixa, ou um card se um eixo for zero. rnd=None: geometria densa (k=2, meio pixel).
    rnd: a v1 (engine antiga) — pixel inteiro, sem cards: o eixo plano vira placa de 1 px, e
    qualquer espessura menor que 1 px vira 1 px."""
    if rnd is None:
        return m.box(bone, name, tuple(frm), tuple(to), paint, **kw)
    f, t = [], []
    for a, b in zip(frm, to):
        if a == b:
            lo = rnd(a) - (1 if a < 0 else 0)          # placa de 1 px, para fora nos dois lados
            f.append(lo)
            t.append(lo + 1)
        else:
            qa, qb = rnd(a), rnd(b)
            if qb == qa:
                qb = qa + 1
            f.append(qa)
            t.append(qb)
    return m.box(bone, name, tuple(f), tuple(t), paint, **kw)


def geometry(m, rnd=None):
    """Esqueleto e cubos. Todos os valores são múltiplos de 0,5 (meio pixel), para a v2 cair em k=2 sem
    arredondar; a v1 passa rnd e arredonda."""
    P = lambda bone, name, frm, to, paint, **kw: place(m, bone, name, frm, to, paint, rnd, **kw)

    m.bone("root", None, (0, 0, 0))
    # ---- tronco de cristal e núcleo aceso
    m.bone("body", "root", (0, 16, 0))
    P("body", "torso", (-3, 12, -2), (3, 22, 2), "crystal")
    m.bone("core", "body", (0, 16, 0))
    P("core", "core", (-1.5, 14, -2.5), (1.5, 19, -2), "core")

    # ---- ombros e lâminas do braço direito (o esquerdo é espelhado)
    m.bone("shoulder_r", "body", (3, 20, 0))
    P("shoulder_r", "shoulder_r", (3, 18.5, -2), (5, 22.5, 2), "crystal")
    P("shoulder_r", "shard_sh_r", (4.5, 22, -0.5), (5, 28, 0.5), "shard",
      rot=(0, 0, -18), pivot=(4.75, 22, 0))
    m.bone("arm_r", "shoulder_r", (4, 19, 0))
    P("arm_r", "arm_r_upper", (3, 11, -1), (5, 19, 1), "crystal")
    m.bone("arm_r_lower", "arm_r", (4, 11, 0))
    P("arm_r_lower", "arm_r_fore", (3.5, 4, -1), (5.5, 11, 1), "crystal")
    m.bone("hand_r", "arm_r_lower", (4.5, 4, 0))
    P("hand_r", "blade_r_a", (3.5, 0.5, -0.5), (4, 4, 0.5), "shard")
    P("hand_r", "blade_r_b", (4.5, 1, -0.5), (5, 4, 0.5), "shard")

    # ---- cabeça de cristal, olhos de Lume, coroa de três estilhaços
    m.bone("head", "body", (0, 22, 0))
    P("head", "head", (-2, 22, -2), (2, 30, 2), "crystal")
    P("head", "eye_r", (0.5, 25, -2.5), (1.5, 26.5, -2), "eye")
    P("head", "eye_l", (-1.5, 25, -2.5), (-0.5, 26.5, -2), "eye")
    P("head", "crown_c", (-0.5, 30, -0.5), (0.5, 35, 0.5), "shard")
    P("head", "crown_r", (2, 27.5, -0.5), (2.5, 32, 0.5), "shard", rot=(0, 0, -25), pivot=(2.25, 27.5, 0))
    P("head", "crown_l", (-2.5, 27.5, -0.5), (-2, 32, 0.5), "shard", rot=(0, 0, 25), pivot=(-2.25, 27.5, 0))

    # ---- véu de memória: cards presos ao root (não ao tronco), para o bob do corpo não afundar a barra
    m.bone("veil", "root", (0, 22, 0))
    # duas camadas atrás do corpo (não nas laterais: os braços têm que aparecer por fora do véu)
    P("veil", "veil_back", (-5, 0, 2.5), (5, 22, 2.5), "veil")
    P("veil", "veil_mid", (-2.5, 0, 4), (2.5, 16, 4), "veil")

    mapping = {"shoulder_r": "shoulder_l", "arm_r": "arm_l", "arm_r_lower": "arm_l_lower", "hand_r": "hand_l"}
    m.mirror(mapping, rename=lambda n: n.replace("_r", "_l", 1))
    m.preview = {"view": (35, 12), "size": (300, 300), "scale": 4.0, "center": (0, 17, 0)}


def mob_json(m, name):
    return {
        "name": name, "level": 5, "behavior": "melee", "scale": 1.0,
        "texture": f"oldstories:textures/entity/{m.id}.png",
        "size": "small", "health": 70, "damage": 11, "defense": 4, "speed": 0.22, "follow_range": 14, "xp": 45,
        "coins_min": 2, "coins_max": 5,
        "model": {"geo": f"oldstories:{m.id}", "width": 0.9, "height": 2.2, "walk_anim_speed": 1.2,
                  "attacks": [{"anim": "attack", "max_range": 1.6, "length_ticks": 24, "cooldown_ticks": 30,
                               "turn_speed": 14, "hits": [{"tick": 10, "reach": 1.1}]}]},
    }


# ==================================================================== animação (compartilhada)

def animate(m):
    idle(m)
    walk(m)
    attack(m)
    hurt(m)


def idle(m):
    L = 3.0
    a = m.anim("idle", L, loop=True)
    w = lambda t: TAU * t / L
    s = lambda t: math.sin(w(t))
    a.add("body", "pos", lambda t: (0, 0.4 * s(t), 0))                         # paira
    a.add("head", "rot", lambda t: (1.5 * math.sin(w(t) + 0.8), 4 * s(t), 0))
    a.add("core", "scale", lambda t: (0.05 * s(t), 0.05 * s(t), 0.05 * s(t)))  # o núcleo respira
    a.add("veil", "rot", lambda t: (2.5 * math.sin(w(t) - 0.6), 0, 0))         # o véu balança
    for side, sg in SIDE.items():
        a.add(f"arm_{side}", "rot", _arm_idle(sg, w))


def _arm_idle(sg, w):
    # fábrica: a camada recebe só o tempo, sem valor padrão que o motor possa sobrescrever
    return lambda t: (2 * math.sin(w(t) + (0 if sg > 0 else 1.5)), 0, -sg * 2 * math.sin(w(t)))


def walk(m):
    L = 1.6
    a = m.anim("walk", L, loop=True)
    w = lambda t: TAU * t / L
    a.add("body", "pos", lambda t: (0, 0.3 + 0.3 * math.cos(2 * w(t)), 0))
    a.add("body", "rot", lambda t: (0, 4 * math.sin(w(t)), 0))
    a.add("head", "rot", lambda t: (0, -4 * math.sin(w(t)), 0))
    a.add("veil", "rot", lambda t: (4 * math.sin(w(t)), 0, 0))                # o véu vai atrás no passo (4°: a barra não afunda)
    for side, sg in SIDE.items():
        a.add(f"arm_{side}", "rot", _arm_walk(sg, w))


def _arm_walk(sg, w):
    ph = 0 if sg > 0 else math.pi
    return lambda t: (12 * math.sin(w(t) + ph), 0, 0)


def attack(m):
    a = m.anim("attack", 1.2)
    HIT = 0.5
    a.keys("arm_r", "rot", {0: (0, 0, 0), 0.3: ((120, 0, 0), "inout"), HIT: ((-40, 0, 0), "hit"),
                            0.9: ((-40, 0, 0), "inout"), 1.2: ((0, 0, 0), "inout")})
    a.keys("body", "rot", {0: (0, 0, 0), 0.3: ((-8, 0, 0), "inout"), HIT: ((12, 0, 0), "hit"),
                           1.0: ((0, 0, 0), "inout")})
    a.keys("head", "rot", {0: (0, 0, 0), 0.3: ((-10, 0, 0), "inout"), HIT: ((14, 0, 0), "snap"),
                           1.1: ((0, 0, 0), "inout")})
    a.keys("core", "scale", {0: (1, 1, 1), HIT: ((1.25, 1.25, 1.25), "snap"), 1.2: ((1, 1, 1), "settle")})
    # o véu chicoteia depois do golpe
    a.add("veil", "rot", lambda t: (4 * math.sin(TAU * 10 * t) * math.exp(-(t - HIT) * 6) if t >= HIT else 0, 0, 0))


def hurt(m):
    a = m.anim("hurt", 0.6)
    a.keys("body", "rot", {0: (0, 0, 0), 0.06: ((-12, 0, 0), "hit"), 0.5: ((0, 0, 0), "inout")})
    a.keys("core", "scale", {0: (1, 1, 1), 0.06: ((1.2, 1.2, 1.2), "hit"), 0.5: ((1, 1, 1), "out")})
    a.keys("veil", "rot", {0: (0, 0, 0), 0.06: ((3, 0, 0), "hit"), 0.5: ((0, 0, 0), "inout")})


# ==================================================================== v2: pintor contínuo

def _base(c, lift=0.0):
    """Sombreamento de toda face (mesmo do golem e do escorpião)."""
    up = float(c["n"][1])
    side = 1 - abs(up)
    top_row = (c["py"] == 0) if c["face"] != "down" else np.zeros_like(c["py"], bool)
    rim = 0.05 * side * top_row
    ao = edge_ao(c, 0.10, 0.75) * (1 - 0.7 * max(up, 0.0))
    return face_shade(c, top=0.06, bottom=-0.12) + ao + grain(c, 5, 0.02) + 0.08 * (c["fy"] - 0.5) + rim + lift


def facets(c, base=0.42, lift=0.0, veins=True):
    """Cristal: cada faceta (célula de Worley) tem seu tom dentro da cadeia do Véu; os veios entre as
    facetas acendem em Lume. -> lista de Paint."""
    wx, wy, wz = c["wx"], c["wy"], c["wz"]
    f1, f2, cid = worley3(wx, wy, wz, FACET_FREQ, seed=8)
    v = base + 0.22 * (cid - 0.5) + _base(c, lift)
    out = [Paint(np.clip(v, 0, 1))]
    if veins:
        d = seam_distance(c, f2 - f1)
        out.append(Paint(0.97 + grain(c, 9, 0.02), mask=d < SEAM))
    return out


def paint(m: Model):
    fm = m.face_material

    @fm("crystal")
    def _(c):
        return facets(c)

    @fm("shard")
    def _(c):
        # lâmina: base em facetas escuras, ponta clara
        p = facets(c, base=0.48)
        p.append(Paint(0.90 + grain(c, 17, 0.02), mask=c["fy"] > 0.6))
        return p

    @fm("core")
    def _(c):
        # o núcleo é quase todo Lume, com um pouco de Cristal em volta
        return [Paint(0.80 + grain(c, 23, 0.04)), Paint(1.0, mask=c["fy"] > 0.25)]

    @fm("eye")
    def _(c):
        return Paint(1.0)

    @fm("veil")
    def _(c):
        # véu de memória: escuro embaixo, claro em cima; a borda de baixo desfia (alpha)
        v = 0.22 + 0.36 * c["fy"] + grain(c, 13, 0.03)
        return Paint(np.clip(v, 0, 1), alpha=ragged(c, 1 - c["fy"], 0.35, seed=5))


def build(ident="espirito_cristal", name=MOB_NAME + " (v2)"):
    m = Model(ident, texture=128, nature="espiritual", k=2)
    m.glow_keys = {"w"}                                      # Lume acende
    geometry(m)
    paint(m)
    animate(m)
    m.mob_json = mob_json(m, name)
    return m
