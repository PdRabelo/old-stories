"""Soldado sem Rosto (`faceless_soldier`): os guardas do castelo que o Campeão Caído matou, de pé de novo na lembrança dele.

Ficha: art/forge/fichas/faceless_soldier.md. Lore: docs/ATO_1.md §5.

Proporção de gente (32 px de altura, cabeça 8, tronco 8 x 12, membros de 12), como todo humano do mod, mas nada é uma
caixa inteira: o tronco são colunas de 1 px CORTADAS em diagonal pela espada do campeão (as duas metades um pouco fora do
lugar, com a luz violeta no vão), a armadura é de placas de meio pixel, as mãos têm dedos, o pano é de tiras articuladas.
O ponto focal é o rosto: liso, pálido, sem feição nenhuma, no fundo do elmo de viseira levantada.

Convenções: +Y para cima, o mob olha para -Z, +X é a direita dele. Chão em y=0. rot X + leva para a FRENTE o que pende
(braço, perna) e, no tronco, inclina o topo para TRÁS.
"""
import math

import numpy as np

from forge.core import (Model, Paint, edge_ao, face_shade, grain, smoothstep, cell_rand, noise3, worley3,
                        ramp_color, mix, shade, tint, lab_of, to_rgb, FK, leg_ik, step_cycle, follow_through, TAU)

MOB_NAME = "Soldado sem Rosto"
SIDES = ((1, "r"), (-1, "l"))

# O corte: uma reta em diagonal, da axila esquerda dele ao quadril direito. CUT[i] = altura (y) do corte na coluna i
# (colunas de 1 px, de x = -4 a x = 4); o vão tem CUT_GAP de altura.
CUT = [20.75, 20.0, 19.25, 18.5, 17.75, 17.0, 16.25, 15.5]
CUT_GAP = 1.5
CUT_DIR = np.array([8.0, -6.0, 0.0]) / 10.0         # para onde a metade de cima escorrega
CUT_ROLL = math.degrees(math.atan2(-6.0, 8.0))      # inclinação da reta (rot Z)

HAND = (5.75, 10.5, 0.0)          # centro da mão direita (o cabo da alabarda passa aqui, ao longo de Z)
FLAKES = 8


def V(*a):
    return np.array(a, float)


def snap(x):
    return max(0.5, round(x * 2) / 2)


def mirror_x(frm, to):
    return (-to[0], frm[1], frm[2]), (-frm[0], to[1], to[2])


# =================================================================================== geometria
def geometry(m):
    def B(bone, name, frm, to, mat, **kw):
        to = tuple(f + (0.0 if t == f else snap(t - f)) for f, t in zip(frm, to))
        return m.box(bone, f"{bone}:{name}", frm, to, mat, **kw)

    def S(bone, name, sg, frm, to, mat, **kw):
        """Caixa escrita para o lado direito; sg = -1 espelha (posição, pivô e rotação)."""
        if sg < 0:
            frm, to = mirror_x(frm, to)
            if kw.get("pivot"):
                p = kw["pivot"]
                kw["pivot"] = (-p[0], p[1], p[2])
            if "rot" in kw:
                r = kw["rot"]
                kw["rot"] = (r[0], -r[1], -r[2])
        return B(bone, name, frm, to, mat, **kw)

    m.bone("root", None, (0, 0, 0))
    m.bone("body", "root", (0, 12, 0))
    m.bone("cut", "body", (0, 18.25, 0))                    # escorrega e gira sobre o corte
    m.bone("chest", "cut", (0, 18.25, 0), (-7, 0, 0))       # curvado: pendurado, não ereto
    m.bone("neck", "chest", (0, 23.5, 0), (4, 0, 0))
    m.bone("head", "neck", (0, 24.5, 0), (4, 0, 9))         # a cabeça cai de lado

    torso(m, B)
    waist(m, B, S)
    helmet(m, B, S)
    for sg, s in SIDES:
        arm(m, S, sg, s)
        leg(m, S, sg, s)
    halberd(m, B)
    flakes(m, B)


def torso(m, B):
    """O tronco em 8 colunas de 1 px: embaixo do corte em `body`, em cima em `chest`. A couraça faz barriga no meio e a
    cintura afina (as colunas de fora são de meio pixel embaixo)."""
    for i in range(8):
        x0 = -4.0 + i
        mid = min(i, 7 - i)                                  # 0 na borda, 3 no centro
        zf = (-1.5, -2.5, -3.0, -3.0)[mid]                   # a frente avança para o meio
        zb = (1.0, 1.75, 2.0, 2.0)[mid]
        y = CUT[i]
        lx0, lx1 = (x0 + 0.5, x0 + 1) if i == 0 else (x0, x0 + 0.5) if i == 7 else (x0, x0 + 1)
        B("body", f"col_{i}", (lx0, 12.0, zf + 0.25), (lx1, y, zb - 0.25), "torso_low")
        top = 24.0 if 0 < mid else 23.0
        B("chest", f"col_{i}", (x0, y + CUT_GAP, zf), (x0 + 1, top, zb), "torso_up")
    # a luz que segura as duas metades: uma barra RETA na inclinação do corte (a escada das colunas a recorta), e dois
    # fios soltos que atravessam o vão
    # em três comprimentos, para acompanhar a barriga da couraça: a do meio sai mais
    m.bone("wound", "body", (0, 18.4, 0))
    for i, (L, zf, zb) in enumerate(((9.5, -1.25, 0.75), (7.0, -2.25, 1.25), (4.5, -2.75, 1.75))):
        B("wound", f"wound_{i + 1}", (-L / 2, 18.4 - 0.5, zf), (L / 2, 18.4 + 0.5, zb), "wound", pivot=(0, 18.4, 0),
          rot=(0, 0, CUT_ROLL))
    # gola da couraça e a borda de cima
    B("chest", "gorget_f", (-2.5, 23.0, -3.5), (2.5, 24.0, -3.0), "plate")
    B("chest", "gorget_r", (2.0, 23.5, -2.75), (3.5, 24.5, 1.75), "plate")
    B("chest", "gorget_l", (-3.5, 23.5, -2.75), (-2.0, 24.5, 1.75), "plate")
    B("chest", "gorget_b", (-2.0, 23.5, 1.5), (2.0, 24.5, 2.5), "plate")
    # tiras das costas da couraça, com fivela
    B("chest", "strap_r", (1.5, 21.0, 2.0), (2.5, 23.5, 2.5), "leather")
    B("chest", "strap_l", (-2.5, 21.5, 2.0), (-1.5, 23.5, 2.5), "leather")


def waist(m, B, S):
    """Cinto, bolsa, adaga; a saia de malha em quatro abas; a sobreveste em tiras."""
    B("body", "belt", (-4.5, 12.75, -3.25), (4.5, 14.25, 2.5), "belt")
    B("body", "buckle", (-1.0, 12.5, -3.75), (1.0, 14.5, -3.25), "brass")
    B("body", "belt_tail", (0.25, 9.75, -3.75), (1.25, 13.0, -3.25), "leather", pivot=(0.75, 13, -3.5), rot=(0, 0, 8))
    B("body", "pouch", (-5.25, 10.75, -1.75), (-4.25, 13.25, 0.75), "leather")
    B("body", "pouch_lid", (-5.5, 12.25, -2.0), (-4.25, 13.25, 1.0), "leather")
    B("body", "dagger_sheath", (-3.5, 9.5, 2.75), (1.0, 10.5, 3.25), "leather", pivot=(-1.25, 11, 3), rot=(0, 0, 24))
    B("body", "dagger_hilt", (1.0, 9.5, 2.5), (3.5, 10.5, 3.5), "wood", pivot=(-1.25, 11, 3), rot=(0, 0, 24))
    B("body", "dagger_guard", (0.75, 9.0, 2.5), (1.25, 11.0, 3.5), "brass", pivot=(-1.25, 11, 3), rot=(0, 0, 24))

    # saia de malha: duas fileiras por aba; acompanha a coxa (skirt_follow)
    for sg, s in SIDES:
        f = m.bone(f"skirt_f_{s}", "body", (2.25 * sg, 13.0, -2.5), (6, 0, 0))
        S(f, "mail_1", sg, (0.5, 10.5, -3.0), (4.25, 13.0, -2.5), "mail")
        S(f, "mail_2", sg, (0.75, 8.75, -3.25), (2.25, 10.75, -2.75), "mail")
        S(f, "mail_3", sg, (2.5, 9.25, -3.25), (4.0, 10.75, -2.75), "mail")
        b = m.bone(f"skirt_b_{s}", "body", (2.25 * sg, 13.0, 2.0), (-6, 0, 0))
        S(b, "mail_1", sg, (0.25, 10.5, 2.0), (4.25, 13.0, 2.5), "mail")
        S(b, "mail_2", sg, (0.5, 9.0, 2.25), (2.0, 10.75, 2.75), "mail")
        S(b, "mail_3", sg, (2.25, 8.5, 2.25), (4.0, 10.75, 2.75), "mail")
        d = m.bone(f"skirt_s_{s}", "body", (4.0 * sg, 13.0, 0), (0, 0, 7 * sg))
        S(d, "mail_1", sg, (4.0, 10.0, -2.25), (4.5, 13.0, 1.75), "mail")
        S(d, "mail_2", sg, (4.25, 8.5, -1.5), (4.75, 10.25, 1.0), "mail")
        # escarcela: a placa que cobre a coxa, presa ao cinto
        S(f, "tasset_1", sg, (2.25, 10.75, -3.75), (4.75, 12.75, -3.25), "plate")
        S(f, "tasset_2", sg, (2.5, 9.0, -4.0), (4.5, 11.0, -3.5), "plate")

    # sobreveste: tiras (a costura rasgou), três trechos cada
    for k, (x0, x1) in enumerate(((-2.0, -0.25), (0.5, 2.25))):
        par, y = "body", 12.75
        for i in range(3):
            L = 3.5 if i < 2 else 3.0
            z = -4.0 - 0.25 * ((i + k) % 2)
            bn = m.bone(f"tab_f{k + 1}_{i + 1}", par, ((x0 + x1) / 2, y, z))
            m.card(bn, f"{bn}:card", (x0, y - L, z), (x0 + snap(x1 - x0), y, z), "tabard_end" if i == 2 else "tabard")
            par, y = bn, y - L
    for k, (x0, x1) in enumerate(((-3.5, -1.5), (-1.25, 1.25), (1.5, 3.5))):
        par, y = "body", 12.75
        for i in range(3):
            L = (3.5, 3.5, 3.0 + k % 2)[i]
            z = 3.25 + 0.25 * ((i + k) % 2)
            bn = m.bone(f"tab_b{k + 1}_{i + 1}", par, ((x0 + x1) / 2, y, z))
            m.card(bn, f"{bn}:card", (x0, y - L, z), (x0 + snap(x1 - x0), y, z), "tabard_end" if i == 2 else "tabard")
            par, y = bn, y - L


def helmet(m, B, S):
    """Bacinete aberto (a cabeça dentro é lisa), com a viseira de bico levantada e a malha caindo no pescoço."""
    B("neck", "neck", (-1.25, 22.5, -1.25), (1.25, 25.5, 1.25), "skin_dark")
    h = "head"
    B(h, "skin", (-2.5, 25.0, -2.75), (2.5, 30.5, 2.0), "blank")
    # o casco: laterais, nuca e a cúpula em fatias de meio pixel que afinam e recuam (redonda, não pirâmide)
    for sg, s in SIDES:
        S(h, f"side_{s}", sg, (2.5, 25.5, -3.0), (3.5, 30.5, 2.5), "helm")
        S(h, f"side2_{s}", sg, (3.5, 26.5, -1.75), (3.75 + 0.25, 30.0, 1.75), "helm")
        S(h, f"cheek_{s}", sg, (2.0, 25.25, -3.75), (3.0, 29.0, -2.75), "helm_rim", pivot=(2.5, 27, -3), rot=(0, 0, -3))
        S(h, f"brow_{s}", sg, (0.0, 29.5, -4.0), (1.75, 30.5, -2.75), "helm_rim", pivot=(0, 30, -3), rot=(0, 0, -6))
        S(h, f"brow2_{s}", sg, (1.5, 29.0, -3.75), (3.0, 30.25, -2.75), "helm_rim", pivot=(1.5, 29.5, -3),
          rot=(0, 0, -20))
        S(h, f"hinge_{s}", sg, (4.0, 28.75, -0.75), (4.5, 30.25, 0.75), "brass")
    B(h, "nape", (-3.0, 25.0, 2.0), (3.0, 30.5, 3.0), "helm")
    B(h, "nape2", (-2.0, 25.5, 3.0), (2.0, 30.0, 3.5), "helm")
    n = 9
    for k in range(n):
        u = k / n
        w = max(0.5, round(4 * 3.75 * (1 - u ** 1.9) ** 0.62) / 4)
        d = max(0.5, round(4 * 3.35 * (1 - u ** 1.9) ** 0.62) / 4)
        zc = 0.05 + 1.35 * u ** 1.5
        B(h, f"dome_{k + 1}", (-w, 30.5 + 0.5 * k, zc - d), (w, 31.0 + 0.5 * k, zc + d), "dome")
    B(h, "tip", (-0.25, 34.75, 1.0), (0.25, 36.0, 1.5), "helm_rim")

    # viseira: desenhada FECHADA (bico para a frente) e levantada pela rotação do osso; fechar = VISOR_SHUT
    v = m.bone("visor", h, (0, 29.5, 0.0), (VISOR_OPEN, 0, 0))
    yc = 27.25
    for k, (w, hh, z1, z0, dy) in enumerate(((3.25, 2.5, -4.0, -4.75, 0.0), (2.75, 2.0, -4.75, -5.5, 0.0),
                                             (2.25, 1.75, -5.5, -6.25, -0.1), (1.75, 1.25, -6.25, -7.0, -0.2),
                                             (1.25, 1.0, -7.0, -7.75, -0.3), (0.75, 0.75, -7.75, -8.5, -0.45),
                                             (0.25, 0.5, -8.5, -9.5, -0.6))):
        B(v, f"cone_{k + 1}", (-w, yc - hh + dy, z0), (w, yc + hh + dy, z1), "visor" if k < 5 else "helm_rim")
    B(v, "keel", (-0.25, yc + 1.5, -7.0), (0.25, yc + 2.0, -4.75), "helm_rim", pivot=(0, yc + 1.75, -5), rot=(-24, 0, 0))
    B(v, "rim", (-3.5, yc + 2.0, -4.5), (3.5, yc + 3.0, -3.75), "helm_rim")
    for sg, s in SIDES:
        S(v, f"arm_{s}", sg, (4.0, 28.0, -4.0), (4.5, 29.5, 0.5), "helm_rim")
        S(v, f"arm2_{s}", sg, (3.25, 27.0, -4.5), (4.0, 29.75, -3.5), "helm_rim")

    # a malha do pescoço: fileiras que abrem para os ombros
    for sg, s in SIDES:
        S(h, f"mail_{s}", sg, (2.5, 23.0, -2.75), (3.0, 25.75, 2.25), "mail", pivot=(2.5, 25.5, 0), rot=(0, 0, 12))
        S("chest", f"mantle_{s}", sg, (2.25, 22.5, -3.0), (4.75, 23.5, 2.5), "mail", pivot=(2.5, 23.5, 0), rot=(0, 0, -16))
    B(h, "mail_b", (-2.5, 22.75, 2.25), (2.5, 25.5, 2.75), "mail", pivot=(0, 25.5, 2.5), rot=(-10, 0, 0))
    B(h, "mail_f", (-2.5, 23.5, -3.5), (2.5, 25.5, -3.0), "mail", pivot=(0, 25.5, -3), rot=(8, 0, 0))
    B(h, "mail_f2", (-1.75, 22.0, -3.75), (1.75, 23.75, -3.25), "mail", pivot=(0, 24.5, -3), rot=(8, 0, 0))


VISOR_OPEN = 56.0             # repouso: levantada, o bico para a frente e para cima
VISOR_SHUT = -VISOR_OPEN      # valor de animação que a fecha


def arm(m, S, sg, s):
    """Braço de gente em camadas: manga de malha, ombreira de três lâminas, cotoveleira, braçal, manopla de dedos. O
    direito dobra para a frente com a alabarda em pé; o esquerdo pende."""
    a = m.bone(f"arm_{s}", "chest", (5.0 * sg, 22.5, 0), (17 if sg > 0 else 4, 0, (10 if sg > 0 else 8) * sg))
    f = m.bone(f"forearm_{s}", a, (5.5 * sg, 16.75, 0), (72 if sg > 0 else 14, 0, 0))
    h = m.bone(f"hand_{s}", f, (5.75 * sg, 11.5, 0), (0, 0, 0))
    S(a, "sleeve", sg, (4.25, 19.5, -1.5), (6.75, 23.5, 1.5), "mail")
    S(a, "sleeve2", sg, (4.5, 16.75, -1.25), (6.5, 19.5, 1.25), "mail")
    # ombreira: lâminas que descem uma por baixo da outra; na esquerda falta a última (virou cinza)
    for k, (x0, x1, y, rz) in enumerate(((3.75, 7.25, 23.0, -14), (4.5, 7.75, 21.75, -28), (5.0, 7.75, 20.5, -40))):
        if sg < 0 and k == 2:
            S(a, "pauldron_3", sg, (6.0, 20.5, -0.75), (7.5, 21.0, 0.75), "plate", pivot=(5.0, 21.0, 0), rot=(6, 0, rz - 8))
            continue
        S(a, f"pauldron_{k + 1}", sg, (x0, y, -2.25 + 0.25 * k), (x1, y + (1.0 if k == 0 else 0.5), 2.25 - 0.25 * k),
          "plate", pivot=(x0, y + 0.5, 0), rot=(0, 0, rz))
    if sg > 0:
        S(a, "haute", sg, (3.75, 23.75, -1.75), (4.25, 25.0, 1.75), "plate", pivot=(4.0, 23.75, 0), rot=(0, 0, 14))
    S(a, "rerebrace", sg, (6.5, 17.75, -1.25), (7.0, 20.0, 1.25), "plate")
    S(f, "couter", sg, (5.25, 16.0, -1.75), (7.0, 17.5, 1.25), "plate", pivot=(5.5, 16.75, 0), rot=(0, 0, 6))
    S(f, "couter_fan", sg, (7.0, 15.75, -1.25), (7.5, 18.0, 1.0), "plate", pivot=(7.0, 16.75, 0), rot=(0, 0, 14))
    S(f, "forearm", sg, (4.75, 11.75, -1.0), (6.5, 16.75, 1.0), "gambeson")
    S(f, "vambrace_o", sg, (6.25, 12.25, -1.25), (6.75, 15.75, 1.25), "plate")
    S(f, "vambrace_f", sg, (4.75, 12.5, -1.5), (6.25, 15.5, -1.0), "plate")
    S(f, "strap", sg, (4.4, 13.75, -1.15), (6.4, 14.25, 1.35), "leather")
    S(f, "cuff", sg, (4.25, 11.25, -1.5), (7.0, 12.25, 1.5), "plate")
    S(f, "cuff_flare", sg, (6.75, 11.75, -1.25), (7.25, 13.25, 1.25), "plate", pivot=(6.75, 11.75, 0), rot=(0, 0, -16))
    # a mão: palma, dorso de placa, quatro dedos de duas falanges e o polegar, fechados em volta do cabo (eixo Z)
    S(h, "palm", sg, (5.0, 10.0, -1.25), (6.5, 11.5, 1.25), "leather")
    S(h, "knuckles", sg, (6.25, 9.75, -1.5), (6.75, 11.25, 1.5), "plate")
    for j in range(4):
        z = -1.6 + 0.8 * j
        fb = m.bone(f"finger_{s}{j + 1}", h, (6.5 * sg, 9.75, z + 0.25), (0, 0, 0))
        S(fb, "a", sg, (6.25, 8.75, z), (6.75, 10.0, z + 0.5), "plate")
        S(fb, "b", sg, (5.0, 8.75, z), (6.25, 9.25, z + 0.5), "leather")
    S(h, "thumb", sg, (4.5, 9.25, -1.5), (5.0, 10.75, -0.75), "leather", pivot=(4.75, 10.5, -1.25), rot=(0, 0, -10))


def leg(m, S, sg, s):
    """Perna de gente em camadas: calça acolchoada, coxote, joelheira de asa, greva com quina, sapato de lâminas."""
    t = m.bone(f"thigh_{s}", "body", (2.0 * sg, 12.0, 0))
    c = m.bone(f"shin_{s}", t, (2.0 * sg, 6.5, 0))
    f = m.bone(f"foot_{s}", c, (2.0 * sg, 1.5, 0))
    S(t, "thigh", sg, (0.5, 9.0, -1.5), (3.5, 12.5, 1.5), "gambeson")
    S(t, "thigh2", sg, (0.75, 6.5, -1.25), (3.25, 9.0, 1.25), "gambeson")
    S(t, "cuisse", sg, (0.75, 7.75, -2.0), (3.25, 11.0, -1.5), "plate")
    S(t, "cuisse_o", sg, (3.25, 7.5, -1.5), (3.75, 10.0, 0.75), "plate")
    S(c, "calf", sg, (1.0, 1.5, -0.75), (3.0, 6.5, 1.25), "gambeson")
    S(c, "calf_b", sg, (1.25, 3.5, 1.25), (2.75, 5.75, 1.75), "gambeson")
    S(c, "poleyn", sg, (0.75, 5.75, -2.0), (3.25, 7.25, -1.0), "plate")
    S(c, "poleyn_cap", sg, (1.25, 6.0, -2.5), (2.75, 7.0, -2.0), "plate")
    S(c, "poleyn_wing", sg, (3.25, 5.5, -1.5), (3.75, 7.5, 0.5), "plate", pivot=(3.25, 6.5, -1.5), rot=(0, -16, 0))
    S(c, "greave", sg, (1.0, 1.75, -1.25), (3.0, 5.5, -0.75), "plate")
    S(c, "greave_ridge", sg, (1.75, 2.0, -1.75), (2.25, 5.5, -1.25), "plate")
    S(c, "strap_1", sg, (0.75, 4.25, -1.0), (3.25, 4.75, 1.5), "leather")
    S(c, "strap_2", sg, (0.75, 2.5, -1.0), (3.25, 3.0, 1.5), "leather")
    S(f, "heel", sg, (1.0, 0.0, -0.75), (3.0, 1.75, 1.5), "leather")
    S(f, "lame_1", sg, (0.75, 0.0, -2.0), (3.25, 1.5, -0.75), "plate")
    S(f, "lame_2", sg, (1.0, 0.0, -3.0), (3.0, 1.0, -1.75), "plate")
    S(f, "toe", sg, (1.5, 0.0, -4.0), (2.5, 0.5, -3.0), "plate")


def halberd(m, B):
    """A alabarda da guarda, ao longo de Z: ponta para -Z, fio do machado para -Y (para baixo com ela na horizontal)."""
    x, y, z0 = HAND
    h = m.bone("halberd", "hand_r", HAND)
    r = 0.5
    # cabo em trechos que não se alinham perfeitamente (madeira velha), com bandagem na pegada e ponteira de ferro
    for i, (a, b, dx, dy) in enumerate(((7.0, 13.0, 0.0, 0.0), (-6.5, 7.0, 0.0, 0.0), (-15.0, -6.5, 0.0, 0.0))):
        B(h, f"shaft_{i}", (x - r, y - r, z0 + a), (x + r, y + r, z0 + b), "wood")
    B(h, "wrap_r", (x - 0.75, y - 0.75, -2.0), (x + 0.75, y + 0.75, 2.0), "wrap")
    B(h, "wrap_l", (x - 0.75, y - 0.75, 6.5), (x + 0.75, y + 0.75, 9.5), "wrap")
    B(h, "butt", (x - 0.75, y - 0.75, 12.5), (x + 0.75, y + 0.75, 14.0), "iron")
    B(h, "butt_tip", (x - 0.25, y - 0.25, 14.0), (x + 0.25, y + 0.25, 15.0), "iron")
    for i, z in enumerate((-9.5, -12.0)):
        B(h, f"ring_{i}", (x - 0.75, y - 0.75, z), (x + 0.75, y + 0.75, z + 0.5), "brass")
    # encaixe e as duas talas que descem pelo cabo
    B(h, "socket", (x - 0.75, y - 0.75, -19.0), (x + 0.75, y + 0.75, -14.5), "iron")
    for sg, s in SIDES:
        B(h, f"langet_{s}", (x + (0.5 if sg > 0 else -1.0), y - 0.25, -14.5), (x + (1.0 if sg > 0 else -0.5), y + 0.25, -10.0),
          "iron")
    # machado: meia-lua em degraus de meio pixel, com o fio claro
    rows = ((-0.75, 1.0, -17.75, -15.75), (-1.75, 1.0, -17.75, -15.75), (-2.75, 0.5, -18.5, -15.25),
            (-3.25, 0.5, -19.5, -14.5), (-3.75, 0.5, -20.5, -13.5), (-4.25, 0.5, -21.5, -12.5), (-4.75, 0.5, -21.5, -12.5))
    for i, (dy, hh, za, zb) in enumerate(rows):
        B(h, f"axe_{i}", (x - 0.25, y + dy - hh, za), (x + 0.25, y + dy, zb), "axe")
    # o fio é um arco: sai menos nas pontas e mais no meio; as pontas viram para trás
    B(h, "axe_edge", (x - 0.25, y - 5.75, -20.5), (x + 0.25, y - 5.25, -13.5), "edge")
    B(h, "axe_edge2", (x - 0.25, y - 6.25, -19.0), (x + 0.25, y - 5.75, -15.0), "edge")
    B(h, "axe_horn_a", (x - 0.25, y - 4.75, -22.5), (x + 0.25, y - 3.25, -21.5), "edge")
    B(h, "axe_horn_b", (x - 0.25, y - 4.75, -12.5), (x + 0.25, y - 3.25, -11.5), "edge")
    # gancho atrás, curvado para baixo do cabo
    B(h, "hook_1", (x - 0.25, y + 0.75, -18.0), (x + 0.25, y + 2.25, -16.0), "axe")
    B(h, "hook_2", (x - 0.25, y + 2.25, -17.5), (x + 0.25, y + 3.75, -16.25), "axe")
    B(h, "hook_3", (x - 0.25, y + 3.5, -16.75), (x + 0.25, y + 4.5, -15.25), "axe")
    B(h, "hook_4", (x - 0.25, y + 4.0, -15.5), (x + 0.25, y + 4.5, -14.5), "edge")
    # a ponta de lança
    B(h, "spike_base", (x - 0.75, y - 0.5, -20.5), (x + 0.75, y + 0.5, -19.0), "iron")
    B(h, "spike_1", (x - 0.25, y - 0.75, -23.5), (x + 0.25, y + 0.75, -20.5), "axe")
    B(h, "spike_2", (x - 0.25, y - 0.5, -25.5), (x + 0.25, y + 0.5, -23.5), "axe")
    B(h, "spike_3", (x - 0.25, y - 0.25, -27.5), (x + 0.25, y + 0.25, -25.5), "edge")
    # flâmula vinho amarrada embaixo do ferro: desenhada ao longo do cabo, para a mão (pende com a alabarda em pé);
    # nas animações quem a pendura é pennon_hang (sempre para o chão, com atraso)
    p1 = m.bone("pennon_1", h, (x + 1.0, y, -11.75))
    m.card(p1, f"{p1}:card", (x + 1.0, y - 1.25, -11.75), (x + 1.0, y + 1.25, -8.25), "pennon")
    p2 = m.bone("pennon_2", p1, (x + 1.0, y, -8.25))
    m.card(p2, f"{p2}:card", (x + 1.25, y - 1.25, -8.25), (x + 1.25, y + 1.25, -4.25), "pennon_end")


# as lascas de cinza que sobem do corte e do ombro esquerdo: (x, y, z, tamanho)
FLAKE_AT = ((-4.5, 21.5, -3.0, 0.5), (-2.0, 20.0, -3.75, 0.5), (1.5, 18.0, -3.75, 1.0), (4.25, 17.0, -2.5, 0.5),
            (-8.25, 20.5, 0.0, 1.0), (-8.75, 19.0, -1.0, 0.5), (-7.75, 21.5, 1.0, 0.5), (3.5, 16.5, 2.5, 0.5))


def flakes(m, B):
    for i, (x, y, z, s) in enumerate(FLAKE_AT):
        b = m.bone(f"flake_{i + 1}", "chest", (x, y, z), (20 * i, 35 * i, 15))
        B(b, "ash", (x - s / 2, y - s / 2, z - s / 2), (x + s / 2, y + s / 2, z + s / 2), "ash")


# =================================================================================== pintura
WOUND_HOT = (246, 232, 255)
WOUND = (184, 108, 255)
WOUND_DEEP = (74, 29, 99)


def ramps(m):
    m.ramp("aco", "ferro", chroma=0.35, light=0.09)
    m.ramp("aco_escuro", "ferro", chroma=0.30, light=-0.04)
    m.ramp("cinza", "ferro", chroma=0.12, light=0.13, warm=0.10)          # a cinza que os cobre
    m.ramp("vinho", "corpo", chroma=0.42, light=-0.10)
    m.ramp("vinho_gasto", "corpo", chroma=0.18, light=-0.02)
    m.ramp("couro", "terra", chroma=0.35, light=-0.10)
    m.ramp("pano", "terra", chroma=0.22, light=0.02)
    m.ramp("lenho", "terra", chroma=0.45, light=0.05)
    m.ramp("latao", "chama", chroma=0.22, light=-0.10)
    m.ramp("pele", "pergaminho", chroma=0.28, light=-0.02, warm=-0.15)    # pele sem sangue
    m.ramp("corte", "macula", chroma=0.9, light=0.0)


def paint(m):
    rc = ramp_color

    def q(c):
        return {a: np.floor(c[a] * 2 + 1e-4) / 2 + 0.25 for a in ("wx", "wy", "wz")}

    def tone(c, base, amp, seed):
        p = q(c)
        return base + amp * (cell_rand(p["wx"], p["wy"], p["wz"], 0.5, seed=seed) - 0.5)

    def dusted(col, c, up=0.45):
        """A cinza: pousada no que olha para cima, subindo pelas pernas em manchas, em grãos soltos no resto."""
        p = q(c)
        n = noise3(c["wx"], c["wy"], c["wz"], 0.35, 41)
        low = smoothstep(9.0, 0.5, c["wy"] + 5.0 * (n - 0.5))
        a = 0.75 * low + 0.10
        if c["n"][1] > 0.5:
            a = np.maximum(a, up + 0.35 * (n - 0.5))
        speck = cell_rand(p["wx"], p["wy"], p["wz"], 0.5, seed=42) > 0.94
        a = np.where(speck, np.maximum(a, 0.55), a)
        ash = rc(c, "cinza", 0.50 + 0.22 * (cell_rand(p["wx"], p["wy"], p["wz"], 0.5, seed=43) - 0.5))
        return mix(col, ash, np.clip(a, 0, 0.9))

    def lit(col, c, extra=0.0):
        return shade(col, face_shade(c, 0.07, -0.16) + 1.0 * edge_ao(c, 0.09, 0.5) + extra)

    def out(col, c, extra=0.0, alpha=None, dust=0.45, glow=None):
        return Paint(rgb=to_rgb(lit(dusted(col, c, dust), c, extra)), alpha=alpha, glow=glow)

    # ---- metal
    def steel(c, base, ramp="aco", amp=0.07, seed=1):
        v = tone(c, base, amp, seed)
        big = min(c["w"], c["h"]) >= 4
        v = v + 0.13 * ((c["edge"] == 0) & big) - 0.05 * ((c["edge"] == 1) & big)       # quina gasta e a sombra dela
        n = noise3(c["wx"], c["wy"], c["wz"], 0.5, seed + 7)
        v = v + 0.10 * (n - 0.5)
        col = rc(c, ramp, v)
        rust = noise3(c["wx"], c["wy"], c["wz"], 0.8, 21) > 0.72
        return np.where(rust[..., None], mix(col, rc(c, "couro", 0.42), 0.45), col)

    def rivets(c, col, step=2.0):
        """Um rebite por passo na borda da placa: um texel claro com a sombra embaixo."""
        if min(c["w"], c["h"]) < 4:
            return col
        k = int(step * 2)
        r = (c["edge"] == 1) & ((c["px"] + c["py"]) % k == 1)
        return np.where(r[..., None], rc(c, "latao", 0.62), col)

    @m.face_material("plate")
    def _(c):
        return out(rivets(c, steel(c, 0.40)), c)

    @m.face_material("helm")
    def _(c):
        return out(steel(c, 0.36, seed=3), c)

    @m.face_material("helm_rim")
    def _(c):
        return out(steel(c, 0.52, seed=4), c, 0.03)

    @m.face_material("iron")
    def _(c):
        return out(steel(c, 0.30, "aco_escuro", seed=5), c, dust=0.2)

    def smooth_steel(c, base, seed):
        """Chapa curva feita de fatias: sem quina clara em cada degrau; o tom corre por elas (batidas de martelo)."""
        n = noise3(c["wx"], c["wy"], c["wz"], 0.45, seed)
        v = base + 0.20 * (n - 0.5) + 0.05 * (cell_rand(q(c)["wx"], q(c)["wy"], q(c)["wz"], 0.5, seed=seed + 1) - 0.5)
        col = rc(c, "aco", v)
        rust = noise3(c["wx"], c["wy"], c["wz"], 0.7, 26) > 0.74
        return np.where(rust[..., None], mix(col, rc(c, "couro", 0.42), 0.4), col)

    def soft(col, c, dust=0.35):
        return Paint(rgb=to_rgb(shade(dusted(col, c, dust), face_shade(c, 0.05, -0.12))))

    @m.face_material("dome")
    def _(c):
        col = smooth_steel(c, 0.38, 33)
        ridge = np.abs(c["wx"] - c["wx"].mean()) < 0.5 if c["face"] in ("north", "south", "up") else \
            np.zeros((c["h"], c["w"]), bool)
        return soft(np.where(ridge[..., None], shade(col, 0.16), col), c, 0.25)

    @m.face_material("visor")
    def _(c):
        # o bico: liso, com a aresta do meio clara e respiros (furos em par) dos dois lados
        col = smooth_steel(c, 0.46, 34)
        if c["face"] in ("up", "down", "north", "south"):
            col = np.where((np.abs(c["X"]) < 0.5)[..., None], shade(col, 0.14), col)
        if c["face"] in ("east", "west") and c["h"] >= 4:
            hole = (np.floor(c["Y"] * 2) % 2 == 0) & (c["edge"] >= 0) & (c["px"] == 0) & (c["fy"] > 0.2) & (c["fy"] < 0.8)
            col = np.where(hole[..., None], rc(c, "aco_escuro", 0.04), col)
        return soft(col, c, 0.25)

    @m.face_material("dark")
    def _(c):
        return Paint(rgb=to_rgb(rc(c, "aco_escuro", np.full((c["h"], c["w"]), 0.05))))

    @m.face_material("brass")
    def _(c):
        return out(rc(c, "latao", tone(c, 0.52, 0.12, 8)), c)

    @m.face_material("axe")
    def _(c):
        # ferro batido: escuro junto do cabo, com o risco de esmeril claro perto do fio
        v = tone(c, 0.40, 0.08, 9)
        col = rc(c, "aco", v)
        scr = ((np.floor(c["wz"] * 2) + np.floor(c["wy"])) % 5) == 0
        col = np.where(scr[..., None], shade(col, 0.10), col)
        nick = cell_rand(q(c)["wx"], q(c)["wy"], q(c)["wz"], 0.5, seed=10) > 0.93
        col = np.where(nick[..., None], mix(col, rc(c, "couro", 0.35), 0.6), col)
        return Paint(rgb=to_rgb(lit(col, c)))

    @m.face_material("edge")
    def _(c):
        return Paint(rgb=to_rgb(shade(rc(c, "aco", tone(c, 0.80, 0.10, 11)), 0.04)))

    @m.face_material("mail")
    def _(c):
        # malha: fileiras de argolas em xadrez de meio pixel, cada fileira deslocada
        col_i, row_i = c["px"], c["py"]
        ring = (col_i + row_i) % 2 == 0
        v = np.where(ring, 0.42, 0.20) + 0.10 * (cell_rand(q(c)["wx"], q(c)["wy"], q(c)["wz"], 0.5, seed=12) - 0.5)
        v = v + 0.05 * (row_i % 4 == 0)
        return out(rc(c, "aco_escuro", v + 0.04), c, dust=0.3)

    # ---- pano, couro, madeira
    @m.face_material("gambeson")
    def _(c):
        p = q(c)
        ax = p["wx"] if abs(c["n"][2]) > 0.5 or abs(c["n"][1]) > 0.5 else p["wz"]
        seam = (np.floor(ax * 2) % 3) == 0
        return out(rc(c, "pano", tone(c, 0.34, 0.08, 13) - 0.10 * seam), c)

    @m.face_material("leather")
    def _(c):
        return out(rc(c, "couro", tone(c, 0.40, 0.12, 14)), c)

    @m.face_material("belt")
    def _(c):
        hole = (c["py"] == c["h"] // 2) & (c["px"] % 4 == 1) & (c["face"] == "north")
        col = rc(c, "couro", tone(c, 0.34, 0.08, 15))
        return out(np.where(hole[..., None], rc(c, "couro", 0.12), col), c)

    @m.face_material("wood")
    def _(c):
        # veio comprido ao longo de Z
        p = q(c)
        g = cell_rand(np.floor(p["wx"] * 2), np.floor(p["wy"] * 2), np.floor(c["Z"] / 3.0), 1.0, seed=16)
        return out(rc(c, "lenho", 0.34 + 0.16 * (g - 0.5) + 0.05 * (cell_rand(p["wx"], p["wy"], p["wz"], 0.5, seed=17) - .5)),
                   c, dust=0.15)

    @m.face_material("wrap")
    def _(c):
        turn = (np.floor(c["Z"] * 2) % 3) == 0
        return out(rc(c, "pano", 0.50 - 0.18 * turn), c, dust=0.15)

    def cloth(c, seed=18):
        p = q(c)
        fold = noise3(c["wx"] * 1.6, c["wy"] * 0.12, c["wz"] * 1.6, 0.8, seed)
        v = 0.46 + 0.22 * (fold - 0.5) + 0.05 * (cell_rand(p["wx"], p["wy"], p["wz"], 0.5, seed=seed + 1) - 0.5)
        return mix(rc(c, "vinho", v), rc(c, "vinho_gasto", v + 0.06), 0.35 + 0.35 * smoothstep(12.0, 3.0, c["wy"]))

    BADGE_TOP = 21.5
    # brasão da casa (a torre), cortado ao meio junto com o peito: 8 colunas x 9 linhas de meio pixel, centro em y 20
    BADGE = ["XX.XX.XX",
             "XXXXXXXX",
             ".XXXXXX.",
             ".XXooXX.",
             ".XXooXX.",
             ".XXXXXX.",
             ".XXXXXX.",
             ".XXooXX.",
             "XXXooXXX"]

    def badge(c, col, upper):
        p = q(c)
        j = np.floor((BADGE_TOP + (0.0 if upper else -CUT_GAP) - c["Y"]) * 2).astype(int)
        i = np.floor((c["X"] + 2.0) * 2).astype(int)
        for jj, row in enumerate(BADGE):
            for ii, ch in enumerate(row):
                mk = (i == ii) & (j == jj)
                if ch == "X" and mk.any():
                    worn = 0.56 - 0.16 * cell_rand(p["wx"], p["wy"], p["wz"], 0.5, seed=19)
                    col = np.where(mk[..., None], rc(c, "latao", worn), col)
                elif ch == "o" and mk.any():
                    col = np.where(mk[..., None], rc(c, "vinho", 0.14), col)
        return col

    def torso_paint(c, upper):
        """Colunas do meio: a sobreveste vinho com o brasão; as de fora: a couraça. Na face do corte, a luz."""
        i = int(round(c["cube"].frm[0] + 4.0))
        front, back = c["face"] == "north", c["face"] == "south"
        cloth_col = 2 <= i <= 5
        col = cloth(c) if (cloth_col and (front or back)) else steel(c, 0.40, seed=22)
        if cloth_col and front:
            col = badge(c, col, upper)
        if not cloth_col and front:
            riv = (np.floor(c["wy"] * 2) % 4 == 0) & (c["px"] == c["w"] // 2)
            col = np.where(riv[..., None], rc(c, "latao", 0.55), col)
        # perto do corte: o tecido e o aço queimados de cinza-escuro, e na beirada um fio aceso
        y_cut = CUT[i] + (CUT_GAP if upper else 0.0)
        d = np.abs(c["Y"] - y_cut)
        burnt = smoothstep(1.1, 0.1, d)
        col = mix(col, rc(c, "aco_escuro", 0.10), 0.70 * burnt)
        glow = np.zeros((c["h"], c["w"]), bool)
        face_in = c["face"] == ("down" if upper else "up")
        if face_in:
            hot = (c["fz"] < 0.12) | (c["fz"] > 0.88) | (cell_rand(q(c)["wx"], q(c)["wy"], q(c)["wz"], 0.5, seed=29) > 0.9)
            col = np.where(hot[..., None], lab_of(WOUND), np.broadcast_to(lab_of((22, 14, 28)), col.shape))
            return Paint(rgb=to_rgb(col), glow=hot)
        return Paint(rgb=to_rgb(lit(dusted(col, c, 0.4), c)), glow=glow)

    @m.face_material("torso_up")
    def _(c):
        return torso_paint(c, True)

    @m.face_material("torso_low")
    def _(c):
        return torso_paint(c, False)

    @m.face_material("wound")
    def _(c):
        # a luz do corte: um fio quase branco no miolo (com falhas), violeta e violeta fundo nas beiradas
        n = noise3(c["X"] * 1.1, c["Y"] * 0.3, c["Z"] * 0.8, 1.0, 23)
        mid = c["fy"] > 0.5
        col = mix(np.broadcast_to(lab_of(WOUND_DEEP), (c["h"], c["w"], 3)), lab_of(WOUND), smoothstep(0.2, 0.7, n))
        core = mix(np.broadcast_to(lab_of(WOUND), (c["h"], c["w"], 3)), lab_of(WOUND_HOT), smoothstep(0.30, 0.45, n))
        if c["face"] in ("north", "south", "east", "west"):
            col = np.where(mid[..., None], core, col)
            return Paint(rgb=to_rgb(col), glow=np.ones((c["h"], c["w"]), bool))
        # visto de cima (a metade de cima já caiu): carvão com a beirada acesa e brasas, não uma placa de luz
        rim = np.minimum(np.abs(c["Z"] - c["cube"].frm[2]), np.abs(c["Z"] - c["cube"].to[2])) < 0.5
        hot = rim | (n > 0.66)
        col = np.where(hot[..., None], mix(col, lab_of(WOUND), 0.6), np.broadcast_to(lab_of((22, 14, 28)), col.shape))
        return Paint(rgb=to_rgb(col), glow=hot)

    @m.face_material("tabard")
    def _(c):
        a = np.ones((c["h"], c["w"]))
        tear = (cell_rand(np.floor(c["wx"] * 2), np.floor(c["wy"] * 2), 0 * c["wy"], 1.0, seed=24) > 0.93) & (c["edge"] == 0)
        return out(cloth(c), c, alpha=np.where(tear, 0.0, a), dust=0.0)

    @m.face_material("tabard_end")
    def _(c):
        # ponta em lança: o comprimento de cada fio de meio pixel cai do meio para as bordas, com um rasgo sorteado
        x = np.floor(c["wx"] * 2)
        r = cell_rand(x, 0 * x, np.floor(c["wz"]), 1.0, seed=25)
        L = 1.0 - 0.45 * np.abs(c["fx"] - 0.5) * 2 - 0.35 * r
        col = mix(cloth(c), rc(c, "cinza", 0.40), 0.45 * (1 - c["fy"]))
        return out(col, c, alpha=((1 - c["fy"]) < L).astype(float), dust=0.0)

    @m.face_material("pennon")
    def _(c):
        return out(cloth(c, 28), c, dust=0.0)

    @m.face_material("pennon_end")
    def _(c):
        u = c["fz"]                                             # cauda de andorinha
        return out(cloth(c, 28), c, alpha=(u < 1.0 - 1.1 * (0.5 - np.abs(c["fy"] - 0.5))).astype(float), dust=0.0)

    # ---- o rosto e a cinza
    @m.face_material("skin_dark")
    def _(c):
        return Paint(rgb=to_rgb(lit(rc(c, "pele", tone(c, 0.24, 0.05, 30)), c)))

    @m.face_material("blank")
    def _(c):
        """Pele esticada, sem feição. Só o volume: claro na testa e no meio, escurecendo para dentro do elmo; as
        covas dos olhos são um vestígio (4% mais escuras), o bastante para o cérebro procurar um rosto e não achar."""
        X, Y = c["X"], c["Y"]
        v = 0.56 - 0.022 * X * X - 0.012 * (Y - 28.4) ** 2
        for sx in (-1.35, 1.35):
            v = v - 0.050 * np.exp(-(((X - sx) / 1.0) ** 2 + ((Y - 28.2) / 0.8) ** 2))
        v = v - 0.030 * np.exp(-((X / 1.4) ** 2 + ((Y - 26.2) / 0.5) ** 2))
        v = v - 0.20 * smoothstep(30.0, 31.0, Y)                # a sombra da borda do elmo
        col = rc(c, "pele", np.clip(v, 0.12, 0.8))
        if c["face"] != "north":
            return Paint(rgb=to_rgb(rc(c, "pele", np.full((c["h"], c["w"]), 0.20))))
        lit_ = (np.hypot(X / 2.6, (Y - 28.2) / 2.9) < 1.0)
        return Paint(rgb=to_rgb(shade(col, -0.02)), glow=lit_)

    @m.face_material("ash")
    def _(c):
        hot = c["cube"].size[0] >= 1.0
        col = rc(c, "cinza", tone(c, 0.46, 0.2, 31))
        return Paint(rgb=to_rgb(mix(col, lab_of(WOUND), 0.25 if hot else 0.0)))


def halos(m):
    # o corte acende o ar em volta (fraco: o que tem de ler é a linha), e um resto de claridade no rosto
    m.halo("chest", (-2.0, 1.5, -3.0), radius=4.5, color=WOUND, alpha=0.20, pulse=0.35, period=2.6, toward_camera=1.5)
    m.halo("wound", (2.0, -1.5, -3.0), radius=4.5, color=WOUND, alpha=0.20, pulse=0.35, period=2.6, toward_camera=1.5)
    m.halo("head", (0.0, 3.6, -3.0), radius=3.4, color=(214, 206, 222), alpha=0.16, pulse=0.15, period=3.4,
           toward_camera=1.0)


# =================================================================================== animação: ferramentas
# Os golpes são escritos pelo que se vê: onde está a mão direita, para onde o cabo aponta e para onde o fio olha, tudo no
# mundo do mob (px). O resto é resolvido, em ordem, depois das chaves: braço direito (IK até a mão), alabarda (a rotação
# que dá aquele cabo e aquele fio), mão esquerda no cabo, pernas, saia e sobreveste atrás das coxas, flâmula para o chão.
def smooth(u):
    u = min(1.0, max(0.0, u))
    return u * u * (3 - 2 * u)


def ramp(t, t0, t1, t2=None, t3=None):
    v = smooth((t - t0) / max(t1 - t0, 1e-6))
    return v if t2 is None else v * (1 - smooth((t - t2) / max(t3 - t2, 1e-6)))


EASES = {"inout": smooth, "in": lambda u: u ** 2.2, "out": lambda u: 1 - (1 - u) ** 2.4, "linear": lambda u: u,
         "snap": lambda u: 1 - (1 - u) ** 4, "slam": lambda u: u ** 3}


def euler_of(R):
    y = math.degrees(math.asin(max(-1.0, min(1.0, -R[2, 0]))))
    return np.array((math.degrees(math.atan2(R[2, 1], R[2, 2])), y, math.degrees(math.atan2(R[1, 0], R[0, 0]))))


def near_euler(e, prev):
    """A forma do mesmo Euler mais perto da anterior (evita a volta de 360 e a virada do gimbal)."""
    if prev is None:
        return e
    best = None
    for c in (e, np.array((e[0] + 180.0, 180.0 - e[1], e[2] + 180.0))):
        c = prev + (c - prev + 180.0) % 360.0 - 180.0
        d = np.abs(c - prev).sum()
        if best is None or d < best[0]:
            best = (d, c)
    return best[1]


def frame_of(tip, edge):
    """Rotação de mundo da alabarda com a ponta para `tip` e o fio para `edge`."""
    s = V(*tip) / np.linalg.norm(tip)
    b = V(*edge)
    b = b - s * (b @ s)
    b = b / np.linalg.norm(b)
    s0, b0 = V(0, 0, -1), V(0, -1, 0)
    return np.stack([s, b, np.cross(s, b)], axis=1) @ np.stack([s0, b0, np.cross(s0, b0)], axis=1).T


def slerp(Ra, Rb, u):
    D = Ra.T @ Rb
    ang = math.acos(max(-1.0, min(1.0, (np.trace(D) - 1) / 2)))
    if ang < 1e-5:
        return Ra
    k = V(D[2, 1] - D[1, 2], D[0, 2] - D[2, 0], D[1, 0] - D[0, 1])
    n = np.linalg.norm(k)
    if n < 1e-6:
        return Rb if u > 0.5 else Ra
    k = k / n
    K = np.array([[0, -k[2], k[1]], [k[2], 0, -k[0]], [-k[1], k[0], 0]])
    th = ang * u
    return Ra @ (np.eye(3) + math.sin(th) * K + (1 - math.cos(th)) * K @ K)


def interp(frames, key, t):
    """Valor interpolado de um campo dos quadros [(t, pose, ease)] (o ease molda o trecho que termina no quadro)."""
    fs = [(ft, P[key], e) for ft, P, e in frames if key in P]
    if t <= fs[0][0]:
        return fs[0][1], fs[0][1], 0.0
    for (t0, v0, _), (t1, v1, e) in zip(fs, fs[1:]):
        if t <= t1:
            return v0, v1, EASES[e]((t - t0) / max(t1 - t0, 1e-6))
    return fs[-1][1], fs[-1][1], 0.0


FEET = {"r": (1.0, 0, 2.0), "l": (-0.5, 0, -2.0)}       # base: o pé direito atrás
FOOT_YAW = {"r": -14.0, "l": 10.0}                       # pontas para fora; o pé plantado não roda quando o quadril torce


def act(m, name, length, frames, grip=None, feet=True, loop=False, root=None, tail=None):
    """Uma ação por quadros. frames {t: pose | (pose, ease)}; pose = {osso: rot, "osso@pos": pos, "osso@scale": s,
    "hand": (x, y, z), "aim": (ponta, fio), "feet": {"r": .., "l": ..}, "slip": (px pelo corte, giro)}.
    grip(t) = quanto a mão esquerda segura o cabo (0..1). root(t) -> deslocamento da raiz (os pés vão junto).
    tail(a) entra antes dos resolvedores (camadas procedurais)."""
    a = m.anim(name, length, loop=loop)
    fr = []
    for t in sorted(frames):
        v = frames[t]
        P, e = v if isinstance(v, tuple) else (v, "inout")
        P = dict(P)
        if "slip" in P:
            px_, roll = P.pop("slip")
            P["cut@pos"], P["cut"] = tuple(CUT_DIR * px_), (0, 0, roll)
        fr.append((t, P, e))
    used = {k for _, P, _ in fr for k in P if k not in ("hand", "aim", "feet", "lhand")}
    for k in sorted(used):
        bone, ch = (k.split("@") + ["rot"])[:2]
        zero = (1, 1, 1) if ch == "scale" else (0, 0, 0)
        full = [(t, {k: P.get(k, zero)}, e) for t, P, e in fr]

        def fn(t, full=full, k=k):
            a0, a1, u = interp(full, k, t)
            return tuple(np.asarray(a0, float) + (np.asarray(a1, float) - np.asarray(a0, float)) * u)
        if ch == "scale":
            for t, P, e in fr:
                a.key(bone, "scale", t, P.get(k, zero), {"inout": "inout"}.get(e, "linear"))
        else:
            a.add(bone, ch, fn)
    if root is not None:
        a.add("root", "pos", root)
    if tail:
        tail(a)
    solve(a, m, fr, grip or (lambda t: 0.0), feet, root)
    return a


def solve(a, m, fr, grip, feet, root):
    fk = FK(m)
    off = root or (lambda t: (0.0, 0.0, 0.0))
    # 1. braço direito até a mão
    if any("hand" in P for _, P, _ in fr):
        def hand_at(t):
            p0, p1, u = interp(fr, "hand", t)
            return (V(*p0) + (V(*p1) - V(*p0)) * u + V(*off(t)), None)
        leg_ik(a, [dict(chain=["arm_r", "forearm_r"], end=HAND, base=(0, 0, 0), target=hand_at,
                        dofs=[("arm_r", "rot", 0), ("arm_r", "rot", 1), ("arm_r", "rot", 2), ("forearm_r", "rot", 0)],
                        limits={("forearm_r", "rot", 0): (-66.0, 74.0), ("arm_r", "rot", 1): (-70.0, 70.0)})], reg=0.05)
    # 2. a alabarda, e a posição dela em cada quadro (para a mão esquerda e a flâmula)
    world = {}
    aims = any("aim" in P for _, P, _ in fr)

    def aim_post(an, ts, data):
        prev = None
        chain = fk.chain("halberd")
        for i, t in enumerate(ts):
            pose = {k: v[i][1] for k, v in data.items()}
            if aims:
                p0, p1, u = interp(fr, "aim", t)
                W = slerp(frame_of(*p0), frame_of(*p1), u)
                Rp = fk.mat(chain[:-1], pose)[:3, :3]
                prev = near_euler(euler_of(Rp.T @ W), prev)
                data.setdefault(("halberd", "rotation"), [(x, np.zeros(3)) for x in ts])[i] = (t, prev)
                pose[("halberd", "rotation")] = prev
            world[round(t, 5)] = fk.mat(chain, pose)
        return data
    a.post.append(aim_post)

    # 3a. a mão esquerda num ponto do mundo ("lhand": x, y, z, peso): a que crava no chão para ele se puxar
    if any("lhand" in P for _, P, _ in fr):
        def lhand_at(t):
            p0, p1, u = interp(fr, "lhand", t)
            v = V(*p0) + (V(*p1) - V(*p0)) * u
            return (v[:3], None, float(v[3])) if v[3] > 0.01 else None
        leg_ik(a, [dict(chain=["arm_l", "forearm_l"], end=(-HAND[0], HAND[1] - 1.0, 0.0), base=(0, 0, 0), target=lhand_at,
                        dofs=[("arm_l", "rot", 0), ("arm_l", "rot", 1), ("arm_l", "rot", 2), ("forearm_l", "rot", 0)],
                        limits={("forearm_l", "rot", 0): (-12.0, 125.0), ("arm_l", "rot", 1): (-80.0, 80.0)})], reg=0.05)
    # 3b. a mão esquerda no cabo, 8 px atrás da direita
    end_l = V(-HAND[0], HAND[1], HAND[2])
    if any(grip(t / 60 * a.length) > 0 for t in range(61)):
        def left_at(t):
            w = grip(t)
            if w <= 0:
                return None
            M = world[round(t, 5)]
            return ((M @ np.r_[HAND[0], HAND[1], HAND[2] + 8.0, 1.0])[:3], None, w)
        leg_ik(a, [dict(chain=["arm_l", "forearm_l"], end=tuple(end_l), base=(0, 0, 0), target=left_at,
                        dofs=[("arm_l", "rot", 0), ("arm_l", "rot", 1), ("arm_l", "rot", 2), ("forearm_l", "rot", 0)],
                        limits={("forearm_l", "rot", 0): (-12.0, 125.0), ("arm_l", "rot", 1): (-80.0, 80.0)})], reg=0.05)
    # 4. as pernas
    if feet:
        legs = []
        for s in ("r", "l"):
            def foot_at(t, s=s):
                w = 1.0 if feet is True else feet(t)
                if w <= 0:
                    return None
                f0, f1, u = interp(fr, "feet", t)
                A, B_ = f0[s], f1[s]
                p = V(*A[:3]) + (V(*B_[:3]) - V(*A[:3])) * u
                pa, pb = (A[3] if len(A) > 3 else 0.0), (B_[3] if len(B_) > 3 else 0.0)
                d = np.linalg.norm((V(*B_[:3]) - V(*A[:3]))[[0, 2]])
                if d > 1.0 and A[1] == 0 and B_[1] == 0:
                    p[1] += min(2.4, 0.4 * d) * math.sin(math.pi * u)       # troca de lugar: levanta no caminho
                return (p + V(*off(t)), pa + (pb - pa) * u, w, FOOT_YAW[s])
            legs.append(dict(chain=[f"thigh_{s}", f"shin_{s}", f"foot_{s}"], target=foot_at,
                             dofs=[(f"thigh_{s}", "rot", 0), (f"thigh_{s}", "rot", 1), (f"thigh_{s}", "rot", 2),
                                   (f"shin_{s}", "rot", 0), (f"foot_{s}", "rot", 0)]))
        leg_ik(a, legs)
    # 5. o que pende
    a.post.append(lambda an, ts, data: hanging(m, fk, an, ts, data, world))


def hanging(m, fk, a, ts, data, world):
    """Saia de malha e sobreveste empurradas pelas coxas; flâmula sempre para o chão, com o atraso do balanço."""
    n = len(ts)
    get = lambda b, i: data[(b, "rotation")][i][1] if (b, "rotation") in data else np.zeros(3)

    def put(b, i, v):
        lst = data.setdefault((b, "rotation"), [(t, np.zeros(3)) for t in ts])
        lst[i] = (ts[i], lst[i][1] + v)
    prev = None
    # ponta da alabarda no mundo: a velocidade dela é o vento da flâmula
    tips = [(world[round(t, 5)] @ np.r_[HAND[0], HAND[1], HAND[2] - 11.0, 1.0])[:3] for t in ts]
    lag = np.zeros(3)
    for i, t in enumerate(ts):
        body = get("body", i)[0]
        for s in ("r", "l"):
            th = get(f"thigh_{s}", i)[0]
            put(f"skirt_f_{s}", i, V(max(0.0, 0.85 * th) - 0.3 * body, 0, 0))
            put(f"skirt_b_{s}", i, V(min(0.0, 0.8 * th) - 0.3 * body, 0, 0))
        front = max(get("thigh_r", i)[0], get("thigh_l", i)[0])
        back = min(get("thigh_r", i)[0], get("thigh_l", i)[0])
        for k in (1, 2):
            put(f"tab_f{k}_1", i, V(max(0.0, 0.8 * front) - 0.7 * body, 0, 0))
            put(f"tab_f{k}_2", i, V(-0.45 * max(0.0, front), 0, 0))
        for k in (1, 2, 3):
            put(f"tab_b{k}_1", i, V(min(0.0, 0.75 * back) - 0.7 * body, 0, 0))
            put(f"tab_b{k}_2", i, V(-0.35 * min(0.0, back), 0, 0))
        dt = max(ts[1] - ts[0], 1e-3) if n > 1 else 1.0
        vel = (tips[i] - tips[i - 1]) / dt if i else np.zeros(3)
        lag = lag + (vel - lag) * 0.45
        down = V(0, -1, 0) - np.clip(lag * 0.012, -2.2, 2.2)       # arrasto: aponta para trás do movimento
        W1 = pennon_frame(down, world[round(t, 5)][:3, :3])
        prev = near_euler(euler_of(world[round(t, 5)][:3, :3].T @ W1), prev)
        put("pennon_1", i, prev)
        put("pennon_2", i, V(7.0 * math.sin(TAU * 1.3 * t), 9.0 * math.sin(TAU * 0.9 * t + 1.0), 0))
    return data


def pennon_frame(down, Rh):
    """O +Z da flâmula (da ponta do cabo para a mão) aponta para `down`; o X dela fica o mais perto do X da alabarda."""
    z = down / np.linalg.norm(down)
    x = Rh[:, 0] - z * (Rh[:, 0] @ z)
    if np.linalg.norm(x) < 0.15:
        x = Rh[:, 1] - z * (Rh[:, 1] @ z)
    x = x / np.linalg.norm(x)
    return np.stack([x, np.cross(z, x), z], axis=1)


def alive(a, amp=1.0, period=None):
    """O resto de vida em tudo o que pende e na cinza: onda pequena e desencontrada, em ciclos inteiros no laço."""
    L = a.length
    k = max(1, round(L / 1.6))
    for i, b in enumerate([f"tab_f{j}_{n}" for j in (1, 2) for n in (1, 2, 3)] +
                          [f"tab_b{j}_{n}" for j in (1, 2, 3) for n in (1, 2, 3)]):
        a.add(b, "rot", lambda t, i=i: (amp * 3.0 * math.sin(TAU * k * t / L + 0.8 * i), 0,
                                        amp * 1.6 * math.sin(TAU * (k + 1) * t / L + 1.3 * i)))
    for i in range(FLAKES):
        ph = i / FLAKES

        def rise_(t, i=i, ph=ph):
            u = (k * t / L + ph) % 1.0
            return (1.2 * math.sin(TAU * (u + ph)), 7.0 * u, 0.8 * math.cos(TAU * (u + 2 * ph)))

        def size(t, ph=ph):
            u = (k * t / L + ph) % 1.0
            v = max(0.02, min(1.0, 6 * u) * (1.0 - u) ** 0.8)
            return (v, v, v)
        a.add(f"flake_{i + 1}", "pos", rise_)
        a.add(f"flake_{i + 1}", "rot", lambda t, i=i: (40.0 * math.sin(TAU * k * t / L + i), 50.0 * math.sin(TAU * k * t / L + 2 * i), 0))
        a.add(f"flake_{i + 1}", "scale", lambda t, size=size: tuple(np.array(size(t)) - 1.0))


# =================================================================================== animação: tempos e poses
IDLE_LEN = 3.0
WALK = dict(L=0.78, stride=27.0, lift=3.0, stance=0.58)
RISE = dict(L=2.2, hand=0.42, up=0.80, knee=1.05, stand=1.55, lock=1.84, visor=1.94)
CHOP = dict(L=1.5, up=0.32, hold=0.66, hit=0.80)
REAP = dict(L=1.5, up=0.32, hold=0.66, hit=0.80, end=0.95)
HURT_LEN = 0.4
FALL = dict(L=1.9, visor=0.24, slide=0.34, off=0.78, down=1.0, ash=1.15, gone=1.72)

UP = ((0.10, 0.97, -0.20), (0.0, -0.2, -1.0))            # alabarda em pé, o fio para a frente


def guard(**kw):
    """Pendurado, torto, a alabarda em pé do lado direito."""
    P = {"body": (-2, -6, 0), "body@pos": (0, -0.7, 0), "chest": (-3, 4, -3), "neck": (0, 0, 3), "head": (-2, 2, 6),
         "hand": (8.4, 14.5, -5.0), "aim": UP, "arm_l": (-2, 0, 2), "forearm_l": (6, 0, 0), "feet": dict(FEET),
         "slip": (0.35, -1.0)}
    P.update(kw)
    return P


def idle(m):
    a = act(m, "idle", IDLE_LEN, {0.0: guard(), IDLE_LEN: guard()}, loop=True, tail=lambda a: idle_layers(a, IDLE_LEN))
    return a


def idle_layers(a, L):
    alive(a)
    s = lambda t, k, ph=0.0: math.sin(TAU * k * t / L + ph)
    a.add("chest", "rot", lambda t: (1.6 * s(t, 1), 0, 1.8 * s(t, 1, 1.0)))
    a.add("neck", "rot", lambda t: (2.0 * s(t, 1, 0.6), 0, 3.0 * s(t, 1, 2.0)))
    a.add("head", "rot", lambda t: (2.5 * s(t, 1, 1.4), 1.5 * s(t, 1), 4.0 * s(t, 1, 2.6)))
    a.add("arm_l", "rot", lambda t: (3.0 * s(t, 1, 0.8), 0, 1.2 * s(t, 2)))
    # a metade de cima escorrega pelo corte e é puxada de volta, com um tranco
    slip = lambda t: 0.5 * (1 - math.cos(TAU * t / L)) * 1.1 + 0.35 * max(0.0, s(t, 3)) ** 6
    a.add("cut", "pos", lambda t: tuple(CUT_DIR * slip(t)))
    a.add("cut", "rot", lambda t: (0, 0, -1.6 * slip(t)))


def walk(m):
    L, st = WALK["L"], WALK["stride"]
    a = m.anim("walk", L, loop=True)
    G = guard()
    s = lambda t, k=1, ph=0.0: math.sin(TAU * k * t / L + ph)
    # poses fixas da marcha: tronco caído para a frente, a alabarda inclinada para onde ele vai
    for b, v in (("body", (-7, 0, 0)), ("chest", (-6, 0, -3)), ("neck", (5, 0, 2)), ("head", (6, 0, 5)),
                 ("arm_l", (-4, 0, 3)), ("forearm_l", (10, 0, 0))):
        a.key(b, "rot", 0.0, v, "linear")
        a.key(b, "rot", L, v, "linear")
    # o quadril cai no pé esquerdo (o que arrasta) e gira com a passada; tudo em cima chega atrasado
    a.add("body", "pos", lambda t: (0.7 * s(t, 1, 0.3), -1.5 + 0.55 * s(t, 2, 0.9) - 0.5 * max(0.0, s(t, 1, 0.4)), 0))
    a.add("body", "rot", lambda t: (1.6 * s(t, 2, 0.3), 7.0 * s(t, 1), 3.4 * s(t, 1, 0.5)))
    a.add("chest", "rot", lambda t: (2.4 * s(t, 2, -0.7), -9.0 * s(t, 1, -0.3), -4.0 * s(t, 1, 0.1)))
    a.add("neck", "rot", lambda t: (-2.0 * s(t, 2, -1.2), 2.0 * s(t, 1, -0.5), 2.5 * s(t, 1, -0.6)))
    a.add("head", "rot", lambda t: (-3.0 * s(t, 2, -1.8), 0, 5.0 * s(t, 1, -1.0)))
    a.add("arm_l", "rot", lambda t: (15.0 * s(t, 1, 0.2), 0, 2.0 * s(t, 1, 1.0)))
    a.add("forearm_l", "rot", lambda t: (6.0 + 6.0 * s(t, 1, -0.6), 0, 0))
    slip = lambda t: 0.6 + 0.7 * max(0.0, s(t, 1, 0.2)) + 0.25 * s(t, 2)
    a.add("cut", "pos", lambda t: tuple(CUT_DIR * slip(t)))
    a.add("cut", "rot", lambda t: (0, 0, -2.2 * slip(t)))
    alive(a, 1.4)
    fr = []
    n = 12
    for i in range(n + 1):
        t = L * i / n
        fr.append((t, {"hand": (8.0 + 0.6 * s(t), 14.0 + 0.7 * s(t, 2, 0.4), -5.5 - 1.2 * s(t, 1, 0.4)),
                       "aim": ((0.12 + 0.05 * s(t), 0.93, -0.36 - 0.06 * s(t, 1, 0.2)), (0.0, -0.36, -0.93))}, "linear"))
    solve(a, m, fr, lambda t: 0.0, False, None)
    hang = a.post.pop()                                      # a saia lê as coxas: depois da passada
    step_cycle(a, [dict(chain=["thigh_r", "shin_r", "foot_r"], phase=0.0),
                   dict(chain=["thigh_l", "shin_l", "foot_l"], phase=0.54)],
               stride=st, lift=WALK["lift"], stance=WALK["stance"], toe_pitch=-14)
    a.post.append(hang)
    return a


def tremble(a, bones, t0, t1, amp, freq=15.0):
    for i, b in enumerate(bones):
        a.add(b, "rot", lambda t, i=i: (amp * ramp(t, t0, t1) * (t < t1 + 0.02) * math.sin(TAU * freq * t + i), 0,
                                        0.7 * amp * ramp(t, t0, t1) * (t < t1 + 0.02) * math.sin(TAU * (freq + 3) * t + 2 * i)))


def chop(m):
    """Ergue a alabarda sobre a cabeça com as duas mãos, para no alto tremendo, dá o passo e desce em linha reta."""
    T = CHOP
    lift_ = guard(**{"body": (7, -10, 0), "body@pos": (0, -1.0, 1.6), "chest": (10, -8, 0), "neck": (-6, 8, 0),
                     "head": (-6, 6, -4), "hand": (3.6, 31.0, 1.0), "aim": ((0.10, 0.72, 0.68), (0.0, 0.68, -0.72)),
                     "slip": (0.9, -3.0)})
    top = guard(**{"body": (10, -12, 0), "body@pos": (0, -0.6, 2.4), "chest": (14, -8, 0), "neck": (-9, 8, 0),
                   "head": (-9, 6, -6), "hand": (3.4, 32.0, 2.6), "aim": ((0.12, 0.52, 0.85), (0.0, 0.85, -0.52)),
                   "slip": (1.6, -4.0)})
    down = guard(**{"body": (-24, 6, 0), "body@pos": (0, -3.4, -3.4), "chest": (-22, 4, 0), "neck": (14, 0, 0),
                    "head": (14, 0, 4), "hand": (2.0, 12.0, -12.0), "aim": ((-0.05, -0.50, -0.86), (0.0, -0.86, 0.50)),
                    "feet": {"r": (1.0, 0, 3.0), "l": (-0.8, 0, -8.0)}, "slip": (-0.6, 2.0)})
    sunk = dict(down, **{"body": (-28, 6, 0), "body@pos": (0, -4.2, -3.6), "hand": (2.0, 11.5, -12.0),
                         "chest": (-25, 4, 0), "aim": ((-0.05, -0.53, -0.85), (0.0, -0.85, 0.53)), "slip": (1.2, -3.0)})
    limp = dict(sunk, **{"body": (-20, 4, 0), "body@pos": (0, -3.4, -3.0), "neck": (-4, 0, 4), "head": (-10, 0, 10),
                         "arm_l": (6, 0, 4), "slip": (1.6, -4.0)})
    a = act(m, "chop", T["L"], {0.0: guard(), T["up"]: (lift_, "out"), T["hold"]: (top, "inout"),
                                T["hit"]: (down, "slam"), T["hit"] + 0.09: (sunk, "out"), 1.12: (dict(sunk), "linear"),
                                T["L"]: (limp, "inout")},
            grip=lambda t: ramp(t, 0.06, 0.26, 1.12, 1.4),
            tail=lambda a: (alive(a, 1.2), tremble(a, ["chest", "arm_r", "head"], T["up"], T["hold"], 0.9),
                            tremble(a, ["halberd", "neck"], T["hit"], T["hit"] + 0.22, 1.6, 20.0)))
    return a


def tangent(s):
    """O fio na ceifa da direita para a esquerda: para onde a ponta vai."""
    return (s[2], 0.0, -s[0])


def reap(m):
    """Torce o corpo inteiro para a direita com a alabarda deitada atrás, segura, e ceifa baixo até o outro lado."""
    T = REAP
    aim = lambda *s: (s, tangent(s))
    coil = guard(**{"body": (-6, -34, 0), "body@pos": (0.6, -2.0, 0.6), "chest": (-6, -26, -4), "neck": (4, 34, 0),
                    "head": (0, 26, 6), "hand": (10.0, 15.0, 3.5), "aim": aim(0.80, 0.02, 0.60),
                    "feet": {"r": (2.4, 0, 3.4), "l": (-1.4, 0, -2.4)}, "slip": (1.0, -3.0)})
    coil2 = dict(coil, **{"body": (-9, -42, 0), "body@pos": (0.9, -2.8, 1.0), "chest": (-6, -32, -4), "neck": (4, 40, 0),
                          "head": (0, 30, 8), "hand": (9.8, 14.5, 5.0), "aim": aim(0.70, -0.02, 0.72), "slip": (1.7, -4.0)})
    hit_ = guard(**{"body": (-14, 4, 0), "body@pos": (-0.4, -3.4, -2.0), "chest": (-10, 6, 0), "neck": (8, 0, 0),
                    "head": (4, 0, 0), "hand": (5.0, 13.0, -9.5), "aim": aim(0.42, -0.26, -0.87),
                    "feet": {"r": (2.4, 0, 3.4), "l": (-2.4, 0, -5.0)}, "slip": (-0.8, 3.0)})
    thru = dict(hit_, **{"body": (-13, 32, 0), "body@pos": (-1.0, -3.2, -1.8), "chest": (-8, 26, 3), "neck": (6, -22, 0),
                         "head": (2, -18, 0), "hand": (-3.0, 13.5, -9.0), "aim": aim(-0.86, -0.20, -0.47), "slip": (0.8, -2.0)})
    past = dict(thru, **{"body": (-11, 40, 0), "chest": (-6, 32, 4), "hand": (-4.5, 14.5, -7.0),
                         "aim": aim(-0.97, -0.12, 0.22), "slip": (1.8, -5.0)})
    limp = dict(past, **{"body": (-14, 28, 0), "body@pos": (-0.6, -2.8, -1.2), "chest": (-12, 20, 0), "neck": (-4, -10, 6),
                         "head": (-10, -6, 12), "hand": (0.5, 12.5, -7.5), "aim": aim(-0.86, -0.42, -0.28),
                         "slip": (1.6, -4.0)})
    a = act(m, "reap", T["L"], {0.0: guard(), T["up"]: (coil, "out"), T["hold"]: (coil2, "inout"),
                                T["hit"]: (hit_, "in"), T["end"]: (thru, "linear"), 1.08: (past, "out"),
                                1.2: (dict(past), "linear"), T["L"]: (limp, "inout")},
            grip=lambda t: ramp(t, 0.06, 0.26, 1.14, 1.4),
            tail=lambda a: (alive(a, 1.2), tremble(a, ["chest", "arm_r", "head"], T["up"], T["hold"], 0.9)))
    return a


def hurt(m):
    L = HURT_LEN
    jolt = guard(**{"body": (6, -4, 0), "chest": (9, 0, 8), "neck": (6, 0, -8), "head": (14, 0, -16), "slip": (-2.6, 9.0),
                    "hand": (8.8, 15.5, -4.0), "arm_l": (-14, 0, -10)})
    back = guard(**{"chest": (-6, 3, -6), "head": (-8, 0, 12), "slip": (1.6, -5.0)})
    return act(m, "hurt", L, {0.0: guard(), 0.07: (jolt, "snap"), 0.22: (back, "inout"), L: (guard(), "inout")},
               tail=lambda a: alive(a, 2.0))


DEEP = -46.0          # quanto ele nasce enterrado (px): a ponta da alabarda fica abaixo do chão


def perch(m):
    a = m.anim("perch", 1.0, loop=True)
    a.keys("root", "pos", {0.0: (0, DEEP, 0), 1.0: (0, DEEP, 0)})
    a.keys("visor", "rot", {0.0: (VISOR_SHUT, 0, 0), 1.0: (VISOR_SHUT, 0, 0)})
    return a


def rise(m):
    """Sai da terra: a ponta da alabarda, a mão, o elmo fechado; puxa-se em três trancos, fica de joelho com a metade de
    cima torta sobre a de baixo, levanta, cambaleia, as metades encaixam e a viseira abre."""
    T = RISE

    def up(t):
        # três puxões: cada um sobe rápido e afunda um pouco antes do seguinte
        ys = ((0.0, DEEP), (0.20, -31.0), (0.30, -31.5), (T["hand"], -20.0), (0.56, -21.0), (T["up"], -9.0), (0.88, -9.5),
              (T["knee"], 0.0))
        for (t0, y0), (t1, y1) in zip(ys, ys[1:]):
            if t <= t1:
                return (0.0, y0 + (y1 - y0) * (1 - (1 - (t - t0) / (t1 - t0)) ** 2.2), 0.0)
        return (0.0, 0.0, 0.0)
    SH = VISOR_SHUT
    knee_feet = {"r": (0.8, 0.8, 5.5, -48.0), "l": (-0.6, 0, -4.5)}
    palm = (-9.5, 0.6, -8.0)                                 # onde a mão crava: fica lá até ele estar de joelho
    deep = guard(**{"body": (-8, 0, 0), "body@pos": (0, -5.5, 0), "chest": (-6, 0, 0), "neck": (-4, 0, 0),
                    "head": (-6, 0, 8), "visor": (SH, 0, 0), "hand": (7.6, 20.0, -6.0), "aim": UP, "arm_l": (120, 0, -10),
                    "forearm_l": (24, 0, 0), "feet": knee_feet, "slip": (3.4, -10.0), "lhand": (-8.0, -14.0, -5.0, 1.0)})
    reach = dict(deep, **{"lhand": (-8.5, 7.0, -4.5, 1.0), "body": (4, 0, 0), "chest": (6, 0, 0), "head": (-10, 0, 10)})
    slap = dict(deep, **{"lhand": (*palm, 1.0), "body": (-14, 0, 0), "chest": (-12, 0, 4), "head": (-4, 0, 14)})
    haul = dict(deep, **{"lhand": (*palm, 1.0), "body": (-30, 4, 0), "chest": (-20, 0, 6), "neck": (4, 0, 0),
                         "head": (6, 0, 12), "hand": (8.0, 21.0, -7.0),
                         "aim": ((0.02, 0.98, -0.18), (0, -0.18, -0.98)), "slip": (4.2, -12.0)})
    kneel = dict(deep, **{"body": (-20, -6, 0), "body@pos": (0, -5.2, 0.6), "chest": (-16, 0, 6), "neck": (0, 0, 0),
                          "head": (2, 0, 16), "arm_l": (16, 0, 6), "forearm_l": (16, 0, 0), "hand": (8.4, 20.0, -7.0),
                          "slip": (4.0, -12.0), "lhand": (*palm, 1.0)})
    push = dict(kneel, **{"head": (-6, 0, 18), "lhand": (*palm, 0.0), "body": (-14, -6, 0)})
    stand = guard(**{"body": (4, -8, 3), "body@pos": (0.9, -0.4, 0.6), "chest": (2, 6, 8), "neck": (0, 0, 8),
                     "head": (-6, 0, 20), "visor": (SH, 0, 0), "hand": (9.0, 16.0, -4.5), "aim": ((0.18, 0.96, -0.12), (0, -0.12, -0.99)),
                     "arm_l": (-10, 0, 10), "feet": {"r": (1.4, 0, 2.6), "l": (-0.8, 0, -2.2)}, "slip": (3.6, -9.0)})
    sway = guard(**{"body": (-6, -4, -4), "body@pos": (-0.8, -0.8, -0.4), "chest": (-8, 2, -8), "neck": (4, 0, -6),
                    "head": (6, 0, -8), "visor": (SH, 0, 0), "hand": (7.8, 14.5, -5.6), "slip": (3.8, -8.0)})
    lock = guard(**{"body": (0, -6, 0), "chest": (4, 4, 4), "neck": (4, 0, 0), "head": (10, 0, -4), "visor": (SH, 0, 0),
                    "slip": (-0.5, 1.5)})
    open_ = guard(**{"head": (4, 0, 2), "visor": (14, 0, 0)})
    return act(m, "rise", T["L"], {
        0.0: deep, 0.24: (dict(deep), "linear"), T["hand"]: (reach, "out"), 0.54: (slap, "slam"),
        T["up"]: (haul, "out"), 0.90: (dict(haul), "linear"), T["knee"]: (kneel, "out"), 1.26: (push, "inout"),
        T["stand"]: (stand, "inout"), 1.72: (sway, "inout"), T["lock"]: (lock, "slam"), T["visor"]: (open_, "snap"),
        T["L"]: (guard(), "inout")},
        root=up, tail=lambda a: alive(a, 1.6))


def collapse(m):
    """Morre de novo: o corte acende, a viseira cai, a metade de cima escorrega pela diagonal e despenca, os joelhos
    cedem, e o que sobrou desce em cinza."""
    T = FALL
    SH = VISOR_SHUT
    start = guard(**{"body@pos": (0, -1.6, -0.6), "body": (-8, 0, 0), "chest": (-8, 4, 0)})
    shock = guard(**{"body": (4, 0, 0), "body@pos": (0, -0.4, 0.4), "chest": (10, 0, 4), "neck": (10, 0, 0), "head": (16, 0, 0),
                     "arm_l": (-16, 0, -16), "slip": (0.8, 0.0)})
    shut = dict(shock, **{"visor": (SH - 4, 0, 0), "chest": (4, 0, 2), "head": (-6, 0, 6), "slip": (1.8, -2.0)})
    slide = guard(**{"body": (2, 0, 2), "body@pos": (-0.5, -0.8, 0.4), "chest": (-4, 0, -4), "neck": (-4, 0, 8),
                     "head": (-10, 0, 14), "visor": (SH, 0, 0), "arm_l": (6, 0, 14), "hand": (12.0, 10.0, -5.0),
                     "aim": ((0.40, 0.90, -0.15), (0, -0.16, -0.99)), "slip": (6.0, -14.0)})
    off = dict(slide, **{"body": (10, 0, 4), "body@pos": (-0.8, -3.6, 1.4), "cut@pos": (11.0, -13.5, -1.0),
                         "cut": (-8, 10, -78.0), "neck": (0, 0, 20), "head": (0, 0, 24), "hand": (21.0, 5.0, -6.0),
                         "aim": ((0.86, 0.45, -0.24), (0, -0.4, -0.9)),
                         "feet": {"r": (1.2, 0, 2.2), "l": (-1.0, 0, -2.4)}})
    off.pop("slip")
    down = dict(off, **{"body": (-34, 0, 8), "body@pos": (-0.6, -8.0, -2.0), "cut@pos": (12.5, -14.6, 4.0),
                        "cut": (22, 12, -96.0), "head": (0, 0, -8), "hand": (22.0, 4.6, -6.0),
                        "aim": ((0.93, 0.07, -0.36), (0.3, -0.12, -0.95)),
                        "feet": {"r": (1.4, 1.0, 5.0, -50.0), "l": (-1.2, 1.0, 3.0, -46.0)}})
    one, flat, none = (1, 1, 1), (1.12, 0.10, 1.12), (0.02, 0.02, 0.02)
    frames = {0.0: (start, "inout"), 0.10: (shock, "snap"), T["visor"]: (shut, "slam"), T["slide"]: (dict(shut, slip=(3.0, -6.0)), "in"),
              0.52: (slide, "in"), T["off"]: (off, "in"), T["down"]: (down, "slam"),
              T["ash"]: (dict(down), "linear"), T["L"]: (dict(down), "linear")}
    a = act(m, "collapse", T["L"], frames, tail=lambda a: alive(a, 1.6))
    # a cinza: desce em pilha (a raiz achata no chão) e some
    for t, v, e in ((0.0, one, "linear"), (T["ash"], one, "linear"), (T["gone"] - 0.12, flat, "inout"), (T["gone"], none, "linear"),
                    (T["L"], none, "linear")):
        a.key("root", "scale", t, v, e)
    # a luz do corte apaga antes de ele virar cinza
    for t, v, e in ((0.0, one, "linear"), (T["down"] - 0.05, one, "linear"), (T["ash"] + 0.05, none, "inout"), (T["L"], none, "linear")):
        a.key("wound", "scale", t, v, e)
    return a


def animate(m):
    perch(m)
    rise(m)
    idle(m)
    walk(m)
    chop(m)
    reap(m)
    hurt(m)
    collapse(m)


# =================================================================================== comportamento
WIDTH = 0.6


def OWN(kind, volume=1.0, jitter=0.06):
    """Os sons dele (art/forge/sound/receitas/faceless_soldier.py, declarados em fx/skills/faceless_soldier.py)."""
    return {"sound": f"oldstories:fx.soldier_{kind}", "volume": volume, "pitch": 1.0, "pitch_jitter": jitter}


def mob_json(ident="faceless_soldier"):
    """O JSON do mob com os efeitos dos golpes, do levantar e do desabar."""
    from forge.fx.skills import faceless_soldier as FX
    return FX.apply_soldier(_mob_json(ident))


def _mob_json(ident):
    ticks = lambda t: round(t * 20)                                          # noqa: E731
    tick = lambda t: ticks(t) + 2            # segundo da animação -> tick do JSON (2 de transição do controlador)   noqa: E731

    edge = lambda blocks: round(blocks - WIDTH / 2 - 0.828, 3)   # borda da área no chão -> "reach" (fx.skills.shade_blows.area)   noqa: E731

    def attack(anim, T, hit, **kw):
        return {"anim": anim, "min_range": 0.0, "length_ticks": ticks(T["L"]), "cooldown_ticks": 16, "turn_speed": 18, "track": True,
                "sound": OWN("draw", 0.9), "hits": [{"tick": tick(T["hit"]), "knockback": 0.35, **hit}], **kw}
    return {
        "name": MOB_NAME, "level": 15, "behavior": "melee", "scale": 1.0, "texture": f"oldstories:textures/entity/{ident}.png",
        "size": "medium", "health": 90, "damage": 20, "defense": 6, "speed": 0.21, "follow_range": 40, "xp": 0,
        "sounds": {"hurt": OWN("hurt", 0.9), "step": OWN("step", 0.5, 0.08)},
        "model": {
            "geo": f"oldstories:{ident}", "width": WIDTH, "height": 1.95, "hurt_ticks": ticks(HURT_LEN),
            "attacks": [
                # a machadada: trava a mira 5 ticks antes, então um passo de lado tira o jogador da linha
                attack("chop", CHOP, {"damage": 0.7, "reach": edge(2.6), "arc": 50, "lock_ticks": 5}, weight=1.2, max_range=1.9),
                # a ceifa: pega os lados; a saída é para trás. A lâmina cruza o arco em 3 ticks, da direita dele para a esquerda
                attack("reap", REAP, {"damage": 0.7, "reach": edge(2.5), "arc": 170, "window": ticks(REAP["end"] - REAP["hit"]), "sweep": 1,
                                      "lock_ticks": 3}, weight=1.0, max_range=1.7),
            ],
            "dormant": {"wake_range": 64, "wake_height": 16, "wake_on_damage": False, "wake_anim": "rise", "wake_ticks": ticks(RISE["L"]),
                        "leash_range": 64},
            "boss": {"minion": {"max_attacks": 1, "lifetime_ticks": ticks(RISE["L"]) + 200, "fair_gap": 8,
                                "vanish_anim": "collapse", "vanish_ticks": ticks(FALL["L"])}},
        },
    }


# =================================================================================== build
def build(ident="faceless_soldier"):
    m = Model(ident, texture=256, nature="corrompido:humanoide", k=2, color="free", body="biped", head="head",
              waive={"focal_point": "são dois focos de propósito: o rosto vazio no fundo do elmo e o corte que atravessa o peito (a história dele); "
                                    "de 3/4 o corte aparece mais que o rosto",
                     "head_contrast": "o rosto é liso e sem feição por conceito (é o nome dele); a cabeça se lê pela silhueta da viseira levantada"})
    ramps(m)
    geometry(m)
    paint(m)
    halos(m)
    m.human_knees(["thigh_r", "shin_r", "foot_r"], ["thigh_l", "shin_l", "foot_l"])
    animate(m)
    m.gait("walk")
    m.mob_json = mob_json(ident)
    m.preview = {"center": (0, 18, -2), "scale": 6.0}
    return m
