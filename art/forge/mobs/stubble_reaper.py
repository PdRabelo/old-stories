"""Ceifador de Restolho (`stubble_reaper`): armação de guarda-colheita do Antigo Império vestida de espantalho.

Ficha: art/forge/fichas/stubble_reaper.md (aprovada em 2026-12-14).

Bípede alto e magro (~2,9 blocos com o chapéu). O corpo é de bronze: pernas de vara com joelhos de esfera e pés de
garra, cintura de vértebra fina, peito em gaiola de costelas com o núcleo de cristal do Véu dentro, braços longos de
dedos finos. Por cima, a roupa que o lavrador pôs nele: uma travessa de madeira amarrada nos ombros (a cruz), a camisa
velha vestida pela travessa, com as MANGAS VAZIAS penduradas nas pontas da cruz (os braços de verdade saem pelos
rasgos do lado), saia de palha na cintura, saco de aniagem na cabeça e chapéu de palha. Pelos buracos do saco aparece
a máscara de bronze com a fenda acesa (ponto focal).

Fase 3 (forma): só geometria e pintura. Animações e comportamento entram depois da aprovação da forma.

Convenções: +Y para cima, o mob olha para −Z, +X é o lado direito do mob. Meio pixel (k=2). Filhos definidos no
referencial NÃO rotacionado do pai.
"""
import math

import numpy as np

from forge.core import (Model, Paint, edge_ao, face_shade, grain, fbm3, noise3, worley3, smoothstep, cell_rand,
                        ramp_color, mix, shade, tint, lab_of, to_rgb, FK, rot3, strands, TAU, step_cycle,
                        leg_ik, follow_through)
from forge import zfight

MOB_NAME = "Ceifador de Restolho"

# --------------------------------------------------------------------------- medidas (px de modelo)
LT, LS, FH = 9.5, 9.0, 1.5          # coxa, canela, altura do pé
KNEE = 8.0                          # a coxa vai para a frente, a canela volta: joelho levemente dobrado
HIP = LT * math.cos(math.radians(KNEE)) + LS * math.cos(math.radians(KNEE)) + FH
CH = HIP + 4.5                      # pivô do peito (base da gaiola)
SH = CH + 8.0                       # altura do ombro
YK = CH + 9.0                       # base da travessa (a cruz)
NK = YK + 1.5                       # base do pescoço
HY = NK + 2.0                       # pivô da cabeça
UA, FA = 8.0, 8.0                   # braço, antebraço
SPINE_LEAN, CHEST_LEAN = -5.0, -5.0
SIDES = (("R", 1), ("L", -1))


def sbox(m, bone, name, sg, x0, x1, y0, y1, z0, z1, paint=None, **kw):
    """Caixa simétrica: x0..x1 são distâncias da linha central, do lado `sg`."""
    lo, hi = sorted((sg * x0, sg * x1))
    return m.box(bone, name, (lo, y0, z0), (hi, y1, z1), paint, **kw)


def euler_of(R):
    """Matriz de rotação -> Euler da forja (Z, depois Y, depois X), a mesma decomposição de Model.hang."""
    y = math.degrees(math.asin(max(-1.0, min(1.0, -R[2, 0]))))
    x = math.degrees(math.atan2(R[2, 1], R[2, 2]))
    z = math.degrees(math.atan2(R[1, 0], R[0, 0]))
    return (round(x, 3), round(y, 3), round(z, 3))


def world_rot(m, bone):
    """Rotação de repouso acumulada de um osso (do root até ele)."""
    Rm = np.eye(3)
    chain = []
    b = bone
    while b:
        chain.append(b)
        b = m.bones[b].parent
    for n in reversed(chain):
        Rm = Rm @ rot3(m.bones[n].rot)
    return Rm


def aim_bone(m, name, parent, pivot, direction, up=(0, 1, 0)):
    """Osso cujo +Y local aponta para `direction` (no MUNDO, em repouso), com o +Z local o mais perto possível de
    `up`. Devolve o nome. Serve para a lâmina (plano vertical) e para os tufos de palha."""
    d = np.asarray(direction, float)
    d /= np.linalg.norm(d)
    u = np.asarray(up, float)
    x = np.cross(d, u)
    if np.linalg.norm(x) < 1e-6:
        x = np.cross(d, (0, 0, 1.0))
    x /= np.linalg.norm(x)
    z = np.cross(x, d)
    Rw = np.stack([x, d, z], axis=1)                   # colunas: eixos locais no mundo
    Rp = world_rot(m, parent)
    m.bone(name, parent, pivot, euler_of(Rp.T @ Rw))
    return name


def tuft(m, parent, name, pivot, direction, length, width, paint="straw"):
    """Tufo de palha: duas cartas cruzadas num osso que aponta para `direction`."""
    b = aim_bone(m, name, parent, pivot, direction)
    p = np.asarray(pivot, float)
    h = width / 2
    m.card(b, f"{name}_a", (p[0] - h, p[1], p[2]), (p[0] + h, p[1] + length, p[2]), paint)
    m.card(b, f"{name}_b", (p[0], p[1], p[2] - h), (p[0], p[1] + length, p[2] + h), paint)
    return b


# ======================================================================================== geometria

def geometry(m):
    m.bone("root", None, (0, 0, 0))
    m.bone("pelvis", "root", (0, HIP, 0))
    m.box("pelvis", "pelvic_ring", (-2.5, HIP - 1.5, -1.5), (2.5, HIP + 0.5, 1.5), "bronze")
    m.box("pelvis", "pelvic_keel", (-1.0, HIP - 2.5, -1.0), (1.0, HIP - 1.5, 1.0), "bronze")
    m.box("pelvis", "belt", (-3.0, HIP + 0.5, -2.0), (3.0, HIP + 1.5, 2.0), "rope")
    m.box("pelvis", "belt_knot", (-1.5, HIP - 0.5, -2.5), (-0.5, HIP + 1.0, -2.0), "rope")
    # saia de palha: seis cartas penduradas do cinto, abrindo um pouco para fora (balançam com follow_through)
    skirt = [("f_r", (1.5, -2.25), (2.5, 0)), ("f_l", (-1.5, -2.25), (2.5, 0)), ("b_r", (1.5, 2.25), (2.5, 0)),
             ("b_l", (-1.5, 2.25), (2.5, 0)), ("s_r", (3.25, 0.0), (0, 3.0)), ("s_l", (-3.25, 0.0), (0, 3.0))]
    for nm, (cx, cz), (hx, hz) in skirt:
        out = np.array([cx, 0.0, cz])
        out /= np.linalg.norm(out)
        b = m.bone(f"skirt_{nm}", "pelvis", (cx, HIP + 1.0, cz), (out[2] * -12.0, 0, out[0] * 12.0))
        if hx:
            m.card(b, f"skirt_{nm}", (cx - hx / 2 - 0.5, HIP - 7.0, cz), (cx + hx / 2 + 0.5, HIP + 1.0, cz), "straw_hang")
        else:
            m.card(b, f"skirt_{nm}", (cx, HIP - 6.5, -hz / 2 - 0.5), (cx, HIP + 1.0, hz / 2 + 0.5), "straw_hang")

    # ---- cintura: vértebra fina de bronze (aparece entre o cinto e a barra da camisa)
    m.bone("spine", "pelvis", (0, HIP + 0.5, 0.25), (SPINE_LEAN, 0, 0))
    m.box("spine", "spine_rod", (-0.5, HIP + 0.5, 0.0), (0.5, CH + 0.5, 1.0), "bronze")
    for i in range(3):
        m.box("spine", f"vertebra{i}", (-1.0, HIP + 1.25 + 1.25 * i, -0.25), (1.0, HIP + 1.75 + 1.25 * i, 1.25), "bronze")

    # ---- peito: gaiola de costelas com o núcleo dentro, camisa rasgada por cima
    m.bone("chest", "spine", (0, CH, 0.25), (CHEST_LEAN, 0, 0))
    m.box("chest", "backbone", (-0.5, CH, 1.75), (0.5, CH + 9.0, 2.25), "bronze")
    m.box("chest", "sternum", (-0.5, CH + 2.0, -2.75), (0.5, CH + 8.0, -2.25), "bronze")
    m.box("chest", "collar", (-3.5, CH + 8.0, -1.5), (3.5, CH + 9.0, 1.5), "bronze")
    for i in range(5):                                   # costelas: arcos finos, a gaiola estreita para baixo
        y = CH + 1.5 + 1.4 * i
        w = 2.0 + 0.5 * (i // 2)
        y = round(y * 2) / 2
        for sn, sg in SIDES:
            sbox(m, "chest", f"rib{i}_{sn}f", sg, 0.5, w, y, y + 0.5, -2.75, -2.25, "bronze")
            sbox(m, "chest", f"rib{i}_{sn}s", sg, w, w + 0.5, y, y + 0.5, -2.75, 2.25, "bronze")
            sbox(m, "chest", f"rib{i}_{sn}b", sg, 0.5, w, y, y + 0.5, 1.75, 2.25, "bronze")
    # núcleo: cristal do Véu num berço de bronze, no meio da gaiola
    m.bone("core", "chest", (0, CH + 4.5, -0.5))
    m.box("core", "core_gem", (-1.0, CH + 3.0, -1.5), (1.0, CH + 6.0, 0.5), "core", pivot=(0, CH + 4.5, -0.5),
          rot=(0, 45, 0), tags=("glow",))
    m.box("core", "core_tip_up", (-0.5, CH + 6.0, -1.0), (0.5, CH + 7.0, 0.0), "core", tags=("glow",))
    m.box("core", "core_tip_dn", (-0.5, CH + 2.0, -1.0), (0.5, CH + 3.0, 0.0), "core", tags=("glow",))
    m.box("chest", "cradle", (-1.5, CH + 1.5, -1.5), (1.5, CH + 2.0, 0.5), "bronze")
    # camisa: cartas rentes à gaiola, com rasgos (alpha) que mostram costelas e núcleo
    m.card("chest", "shirt_front", (-3.5, CH - 1.5, -3.25), (3.5, CH + 9.0, -3.25), "shirt")
    m.card("chest", "shirt_back", (-3.5, CH - 1.5, 2.75), (3.5, CH + 9.0, 2.75), "shirt")
    for sn, sg in SIDES:
        m.card("chest", f"shirt_side_{sn}", (sg * 3.5, CH - 1.5, -3.25), (sg * 3.5, CH + 7.0, 2.75), "shirt")
    # a cruz: travessa de madeira amarrada nos ombros, com cordas em X no meio e nas pontas
    m.box("chest", "yoke", (-9.5, YK, -1.0), (9.5, YK + 1.5, 0.5), "wood")
    m.box("chest", "yoke_lash", (-1.5, YK - 0.5, -1.5), (1.5, YK + 2.0, 1.0), "rope")
    for sn, sg in SIDES:
        sbox(m, "chest", f"yoke_lash_{sn}", sg, 4.5, 5.5, YK - 0.5, YK + 2.0, -1.5, 1.0, "rope")
        sbox(m, "chest", f"yoke_end_{sn}", sg, 9.0, 10.0, YK - 0.5, YK + 2.0, -1.5, 1.0, "wood")
        # manga vazia pendurada na ponta da cruz (o braço de verdade sai pelo rasgo do lado)
        b = m.bone(f"sleeve_{sn}", "chest", (sg * 7.25, YK, -0.25))
        sbox(m, b, f"sleeve_{sn}", sg, 6.0, 8.5, YK - 6.0, YK + 0.5, -1.5, 1.0, "sleeve")
        tuft(m, b, f"cuff_{sn}a", (sg * 7.0, YK - 5.5, -0.5), (sg * 0.25, -1.0, -0.2), 3.0, 2.0)
        tuft(m, b, f"cuff_{sn}b", (sg * 8.0, YK - 5.5, 0.25), (sg * 0.45, -1.0, 0.3), 2.5, 1.5)
    # palha saindo pelos rasgos da camisa
    tuft(m, "chest", "chest_tuft_a", (-2.0, CH + 2.5, -3.0), (-0.6, -0.5, -1.0), 2.5, 2.0)
    tuft(m, "chest", "chest_tuft_b", (2.75, CH + 6.5, -2.75), (0.7, 0.3, -1.0), 2.0, 1.5)
    tuft(m, "chest", "back_tuft", (0.5, CH + 5.0, 2.75), (0.3, 0.2, 1.0), 2.5, 2.0)
    tuft(m, "chest", "hem_tuft", (1.5, CH - 1.0, -3.0), (0.3, -1.0, -0.6), 2.5, 2.0)

    # ---- pescoço e cabeça (o maior investimento): saco de aniagem sobre a máscara de bronze, chapéu
    m.bone("neck", "chest", (0, NK, -0.25), (6.0, 0, 0))
    m.box("neck", "neck_rod", (-0.75, NK - 0.5, -1.0), (0.75, NK + 2.5, 0.5), "bronze")
    m.box("neck", "noose", (-1.75, NK + 0.5, -2.0), (1.75, NK + 1.5, 1.0), "rope")
    m.box("neck", "noose_knot", (0.5, NK - 0.5, 1.0), (2.0, NK + 1.0, 2.0), "rope")
    m.bone("head", "neck", (0, HY, -0.25), (-4.0, 0, 6.0))
    # máscara de bronze (por baixo): rosto comprido, a fenda do olho na frente; o queixo aparece sob o saco
    m.box("head", "mask", (-2.5, HY - 0.5, -3.25), (2.5, HY + 6.0, 0.75), "mask")
    m.box("head", "mask_chin", (-1.5, HY - 1.5, -3.5), (1.5, HY - 0.5, -1.0), "mask")
    m.box("head", "mask_jaw", (-2.0, HY - 1.0, -1.0), (2.0, HY - 0.5, 0.5), "mask")
    # saco por cima, em três volumes (bojo na altura dos olhos); o rosto é pintado (ver o material `sack`)
    m.box("head", "sack_low", (-3.0, HY - 0.5, -3.75), (3.0, HY + 2.0, 1.25), "sack")
    m.box("head", "sack", (-3.5, HY + 2.0, -4.0), (3.5, HY + 5.5, 1.5), "sack")
    m.box("head", "sack_up", (-3.0, HY + 5.5, -3.5), (3.0, HY + 6.5, 1.0), "sack")
    m.box("head", "sack_nose", (-0.25, HY + 2.0, -4.5), (0.75, HY + 3.0, -4.0), "sack")          # nó de aniagem
    m.box("head", "sack_patch", (-2.75, HY + 0.5, -4.25), (-0.75, HY + 2.0, -3.75), "patch")      # remendo xadrez
    for sn, sg in SIDES:                                 # as pontas do saco espetadas para os lados, sob a aba
        sbox(m, "head", f"sack_ear_{sn}", sg, 3.0, 5.5, HY + 4.5, HY + 5.5, -1.5, 0.0, "sack",
             pivot=(sg * 3.0, HY + 5.0, -0.75), rot=(0, sg * 15, sg * 20))
    # barra do saco franzida no pescoço: abas que pendem (balançam)
    for nm, (cx, cz, nrm) in {"f": (0.0, -3.75, (0, 0, -1)), "b": (0.0, 1.25, (0, 0, 1)),
                               "r": (3.0, -1.25, (1, 0, 0)), "l": (-3.0, -1.25, (-1, 0, 0))}.items():
        b = m.bone(f"sack_flap_{nm}", "head", (cx, HY - 0.5, cz), (-nrm[2] * 12.0, 0, nrm[0] * 12.0))
        if nm in "fb":
            m.card(b, f"sack_flap_{nm}", (-3.0, HY - 2.5, cz), (3.0, HY - 0.5, cz), "sack_fringe")
        else:
            m.card(b, f"sack_flap_{nm}", (cx, HY - 2.5, -3.5), (cx, HY - 0.5, 1.0), "sack_fringe")
    tuft(m, "head", "neck_tuft_r", (2.5, HY - 0.5, 0.5), (0.8, -0.6, 0.4), 2.5, 2.0)
    tuft(m, "head", "neck_tuft_l", (-2.5, HY - 0.5, -1.5), (-0.9, -0.7, -0.3), 2.0, 1.5)
    tuft(m, "head", "eye_tuft", (2.5, HY + 2.25, -4.0), (0.55, -0.7, -0.45), 2.0, 1.5)        # palha pelo rasgo
    tuft(m, "head", "top_tuft", (-1.5, HY + 6.5, 0.5), (-0.5, 0.4, 0.8), 2.5, 2.0)
    # chapéu de palha de aba larga, torto para a esquerda; copa em degraus, amassada; aba caída na frente
    m.bone("hat", "head", (0, HY + 6.5, -1.0), (3.0, 0, 9.0))
    m.box("hat", "hat_crown", (-3.5, HY + 7.0, -4.5), (3.5, HY + 8.5, 2.5), "hat")
    m.box("hat", "hat_crown2", (-3.0, HY + 8.5, -4.0), (3.0, HY + 9.5, 2.0), "hat")
    m.bone("hat_tip", "hat", (0, HY + 9.5, -1.0), (-6.0, 0, 12.0))
    m.box("hat_tip", "hat_crown_top", (-2.5, HY + 9.5, -3.5), (2.5, HY + 10.5, 1.5), "hat")
    m.box("hat", "hat_band", (-3.75, HY + 7.0, -4.75), (3.75, HY + 8.0, 2.75), "hat_band")
    m.box("hat", "hat_band_knot", (-4.75, HY + 6.5, -1.0), (-3.75, HY + 8.0, 0.5), "hat_band")
    m.box("hat", "hat_brim", (-8.0, HY + 6.5, -7.0), (8.0, HY + 7.0, 4.0), "hat_brim")
    m.box("hat", "hat_brim_back", (-7.0, HY + 6.5, 4.0), (7.0, HY + 7.0, 6.5), "hat_brim")
    m.bone("hat_droop", "hat", (0, HY + 6.75, -7.0), (-16.0, 0, 0))
    m.box("hat_droop", "hat_brim_front", (-7.0, HY + 6.5, -9.5), (7.0, HY + 7.0, -7.0), "hat_brim")
    tuft(m, "hat", "hat_tuft_a", (-3.0, HY + 6.5, 3.5), (-0.4, -0.9, 0.6), 3.0, 2.0)
    tuft(m, "hat", "hat_tuft_b", (2.5, HY + 6.5, 3.0), (0.5, -1.0, 0.4), 2.5, 1.5)

    # ---- braços de bronze longos e finos: ombro de esfera, cotovelo, mão de três dedos compridos
    for sn, sg in SIDES:
        s = sn
        m.bone(f"arm_{s}", "chest", (sg * 4.25, SH, -0.25))
        sbox(m, f"arm_{s}", f"shoulder_ball_{s}", sg, 3.5, 5.0, SH - 0.75, SH + 0.75, -1.0, 0.5, "bronze")
        sbox(m, f"arm_{s}", f"shoulder_cap_{s}", sg, 3.5, 5.0, SH + 0.5, SH + 1.0, -1.0, 0.5, "bronze_plate")
        sbox(m, f"arm_{s}", f"arm_rod_{s}", sg, 3.75, 4.75, SH - UA + 0.5, SH - 1.0, -0.75, 0.25, "bronze")
        sbox(m, f"arm_{s}", f"arm_plate_{s}", sg, 3.5, 5.0, SH - 5.5, SH - 2.0, -1.0, 0.5, "bronze_plate")
        el = SH - UA
        m.bone(f"forearm_{s}", f"arm_{s}", (sg * 4.25, el, -0.25))
        sbox(m, f"forearm_{s}", f"elbow_{s}", sg, 3.5, 5.0, el - 0.75, el + 0.75, -1.0, 0.5, "bronze")
        sbox(m, f"forearm_{s}", f"elbow_spur_{s}", sg, 3.75, 4.75, el - 0.5, el + 0.5, 0.5, 2.0, "bronze")
        sbox(m, f"forearm_{s}", f"fore_rod_{s}", sg, 3.75, 4.75, el - FA + 0.5, el - 0.5, -0.75, 0.25, "bronze")
        sbox(m, f"forearm_{s}", f"bracer_{s}", sg, 3.5, 5.0, el - FA + 1.0, el - 4.0, -1.0, 0.5, "bronze_plate")
        wr = el - FA
        m.bone(f"hand_{s}", f"forearm_{s}", (sg * 4.25, wr, -0.25))
        if s == "R":                    # a mão direita é o punho fechado no cabo da foice (ver scythe())
            continue
        sbox(m, f"hand_{s}", f"palm_{s}", sg, 3.5, 5.0, wr - 2.0, wr + 0.5, -1.25, 0.75, "bronze")
        for j, fz in enumerate((-1.0, -0.25, 0.5)):
            m.taper_chain(f"hand_{s}", f"finger_{s}{j}", (sg * (4.0 + 0.25 * (j == 1)), wr - 2.0, fz),
                          (sg * 0.05, -1.0, -0.25), [2.5, 2.0, 1.5], 1.0, 0.5, bend=(-14, 0, 0), paint="bronze")
        m.taper_chain(f"hand_{s}", f"thumb_{s}", (sg * 3.5, wr - 1.0, -1.0), (sg * -0.3, -0.7, -0.6),
                      [1.5, 1.5], 1.0, 0.5, bend=(-12, 0, 0), paint="bronze")

    # ---- pernas de vara: esfera no quadril e no joelho, grevas, pé de três garras e esporão
    ank = HIP - LT - LS             # tornozelo no layout reto; a dobra do joelho o sobe até FH
    for sn, sg in SIDES:
        s = sn
        m.bone(f"thigh_{s}", "pelvis", (sg * 2.25, HIP, 0), (KNEE, 0, 0))
        sbox(m, f"thigh_{s}", f"hip_ball_{s}", sg, 1.25, 3.25, HIP - 1.0, HIP + 1.0, -1.0, 1.0, "bronze")
        sbox(m, f"thigh_{s}", f"thigh_rod_{s}", sg, 1.75, 2.75, HIP - LT + 0.5, HIP - 1.0, -0.5, 0.5, "bronze")
        sbox(m, f"thigh_{s}", f"thigh_plate_{s}", sg, 1.5, 3.0, HIP - 7.5, HIP - 2.0, -1.5, -0.5, "bronze_plate")
        kn = HIP - LT
        m.bone(f"shin_{s}", f"thigh_{s}", (sg * 2.25, kn, 0), (-2 * KNEE, 0, 0))
        sbox(m, f"shin_{s}", f"knee_ball_{s}", sg, 1.25, 3.25, kn - 1.0, kn + 1.0, -1.0, 1.0, "bronze")
        sbox(m, f"shin_{s}", f"knee_cap_{s}", sg, 1.5, 3.0, kn - 0.5, kn + 1.5, -1.5, -1.0, "bronze_plate")
        sbox(m, f"shin_{s}", f"shin_rod_{s}", sg, 1.75, 2.75, ank + 0.5, kn - 1.0, -0.5, 0.5, "bronze")
        sbox(m, f"shin_{s}", f"greave_{s}", sg, 1.5, 3.0, ank + 2.0, kn - 2.0, -1.5, -0.5, "bronze_plate")
        m.bone(f"foot_{s}", f"shin_{s}", (sg * 2.25, ank, 0), (KNEE, 0, 0))
        sbox(m, f"foot_{s}", f"ankle_{s}", sg, 1.5, 3.0, ank - 0.5, ank + 1.0, -0.75, 0.75, "bronze")
        sbox(m, f"foot_{s}", f"heel_{s}", sg, 1.25, 3.25, ank - FH, ank - 0.5, -1.5, 1.0, "bronze")
        for j, dx in enumerate((-0.35, 0.0, 0.35)):
            m.taper_chain(f"foot_{s}", f"toe_{s}{j}", (sg * (2.25 + 0.75 * (j - 1)), ank - FH + 0.5, -1.5),
                          (sg * dx, 0.0, -1.0), [2.0, 1.5, 1.0], 1.0, 0.5, bend=(0, 0, 0), paint="bronze")
        m.taper_chain(f"foot_{s}", f"spur_{s}", (sg * 2.25, ank - FH + 0.5, 1.0), (0.0, 0.0, 1.0), [1.5, 1.0], 1.0, 0.5,
                      paint="bronze")


def scythe(m):
    """A foice, no punho direito. O osso `scythe` nasce no meio do punho (a pega) e é pendurado (hang): fica alinhado
    ao mundo, então tudo nele é autorado como deslocamento no mundo a partir da pega. O cabo é vertical e apoia o pé no
    chão, a lâmina sai do topo para a frente e para dentro; os dedos de bronze se fecham em volta do cabo."""
    fk = FK(m)
    Mh = fk.mat(fk.chain("hand_R"), {})
    W = fk.point("hand_R", {})                           # pulso, no mundo
    E = fk.point("forearm_R", {})                        # cotovelo
    f = (W - E) / np.linalg.norm(W - E)                  # direção do antebraço
    G = W + f * 1.5                                      # a pega: meio do punho, logo depois do pulso
    p = (np.linalg.inv(Mh) @ np.r_[G, 1.0])[:3]          # a pega no layout do osso da mão
    m.bone("scythe", "hand_R", tuple(np.round(p, 4)))
    m.hang("scythe")
    GRIP["world"] = G

    def bx(name, lo, hi, paint):
        m.box("scythe", name, tuple(p + np.array(lo)), tuple(p + np.array(hi)), paint)

    # a mão segura perto do pé do cabo (como numa foice de verdade): pouco cabo abaixo do punho, o resto para cima
    yb = -5.0                                            # pé do cabo
    st = 30.0                                            # topo do cabo
    bx("snath", (-0.5, yb, -0.5), (0.5, st, 0.5), "wood")
    bx("snath_foot", (-0.75, yb - 0.5, -0.75), (0.75, yb + 1.0, 0.75), "bronze")
    for i, y in enumerate((-3.0, 2.0, st - 2.0)):
        bx(f"snath_ring{i}", (-0.75, y, -0.75), (0.75, y + 1.0, 0.75), "bronze")
    # manete (a pega do meio da foice, onde vai a outra mão), para a frente
    bx("nib", (-0.5, 13.0, -3.5), (0.5, 14.0, -0.5), "wood")
    bx("nib_ring", (-0.75, 12.75, -1.25), (0.75, 14.25, -0.25), "bronze")
    bx("tang", (-0.75, st - 0.5, -1.25), (0.75, st + 1.0, 0.75), "bronze")
    # o punho: costas da mão do lado do pulso, quatro dedos enrolados pela frente do cabo, polegar por dentro
    c = np.round(-f * 1.0 * 4) / 4
    bx("fist_back", (c[0] - 0.75, -1.5, c[2] - 0.75), (c[0] + 0.75, 1.5, c[2] + 0.75), "bronze_plate")
    bx("fist_knuckle", (0.5, -1.5, -0.75), (1.5, 1.5, 0.75), "bronze")
    for i, y in enumerate((-1.5, -0.75, 0.0, 0.75)):
        bx(f"fist_finger{i}", (-0.75, y, -1.5), (1.25, y + 0.5, -0.5), "bronze")
        bx(f"fist_tip{i}", (-1.5, y, -1.25), (-0.5, y + 0.5, -0.25), "bronze")
    bx("fist_thumb", (-1.5, 1.0, -1.0), (-0.5, 1.5, 1.0), "bronze")
    # lâmina: cadeia de segmentos chatos (0,5 px) no plano vertical, larga perto do cabo, curvando para baixo
    d = np.array([-0.45, 0.10, -0.89])
    par = "scythe"
    piv = p + np.array([0.0, st + 0.25, -0.25])
    widths = [3.0, 2.5, 2.0, 1.5, 1.0, 0.5]
    lens = [3.5, 3.5, 3.0, 3.0, 2.5, 2.0]
    for i, (L, w) in enumerate(zip(lens, widths)):
        name = f"blade_{i + 1}"
        if i == 0:
            aim_bone(m, name, par, tuple(piv), d)
        else:
            m.bone(name, par, tuple(piv), (-11.0 if i < 4 else -16.0, 0, 0))
        m.box(name, f"{name}:seg", (piv[0] - 0.25, piv[1], piv[2] - w + 0.5), (piv[0] + 0.25, piv[1] + L, piv[2] + 0.5),
              "blade")
        par = name
        piv = piv + np.array([0.0, L, 0.0])


GRIP = {}


def build_geometry(m):
    geometry(m)
    for s in "RL":
        m.hang(f"arm_{s}")
        m.hang(f"sleeve_{s}")
    # braço direito segura a foice em pé: o braço desce um pouco para fora, o antebraço vai para a frente na altura
    # do peito; o punho fecha no cabo (scythe)
    m.bones["arm_R"].rot = tuple(np.add(m.bones["arm_R"].rot, (6.0, 0.0, 12.0)))
    m.bones["forearm_R"].rot = (72.0, 0.0, -10.0)
    m.bones["hand_R"].rot = (0.0, 0.0, 0.0)
    m.bones["arm_L"].rot = tuple(np.add(m.bones["arm_L"].rot, (-4.0, 0.0, -5.0)))
    m.bones["forearm_L"].rot = (10.0, 0.0, 0.0)
    scythe(m)


# ======================================================================================== pintura

VERD = lab_of((92, 156, 128))           # azinhavre
DIRT = lab_of((74, 58, 44))             # terra seca
SOOT = lab_of((40, 34, 32))
SUN = lab_of((236, 212, 150))           # palha queimada de sol
RUST = lab_of((120, 66, 40))


def _ao(c, strength=0.18, width=0.6):
    return 1.6 * edge_ao(c, strength / 1.6, width) + face_shade(c, 0.06, -0.10)


def bronze_lab(c, base=0.50, verd=1.0, ramp="bronze"):
    wx, wy, wz = c["wx"], c["wy"], c["wz"]
    n = fbm3(wx, wy, wz, 0.5, 3, seed=3)
    v = base + 0.14 * (n - 0.5) + grain(c, 4, 0.02)
    up = float(c["n"][1])
    v = v + 0.06 * max(up, 0.0) - 0.08 * max(-up, 0.0)
    col = ramp_color(c, ramp, np.clip(v, 0, 1))
    # azinhavre: nas cavidades (perto das bordas e embaixo) e em manchas
    edge = 1.0 - np.clip((c["edge"] + 0.5) / c["k"] / 0.9, 0, 1)
    patch = smoothstep(0.52, 0.70, fbm3(wx, wy, wz, 0.38, 3, seed=7))
    col = tint(col, VERD, verd * np.clip(0.70 * patch + 0.40 * edge * (patch > 0.05), 0, 0.85), light=0.3)
    # polido nas arestas: realce fino e quente
    worn = smoothstep(0.62, 0.8, noise3(wx, wy, wz, 1.1, seed=9)) * edge
    col = shade(col, 0.18 * worn)
    return shade(col, _ao(c))


def paint(m):
    m.ramp("bronze", "chama", chroma=0.45, light=-0.12, hue=28)
    m.ramp("bronze_dk", "chama", chroma=0.38, light=-0.24, hue=22)
    m.ramp("lenho", "terra", chroma=0.35, light=-0.02)
    m.ramp("corda", "terra", chroma=0.45, light=0.10)
    m.ramp("linho", "pergaminho", chroma=0.50, light=-0.16)
    m.ramp("aniagem", "pergaminho", chroma=0.9, light=-0.10)
    m.ramp("camisa", "ferro", chroma=2.2, light=0.08, hue=-10)
    m.ramp("tijolo", "chama", chroma=0.55, light=-0.08, hue=-8)
    m.ramp("fita", "chama", chroma=0.75, light=-0.12, hue=-12)
    m.ramp("palha", "pergaminho", chroma=1.8, light=-0.06)
    m.ramp("chapeu", "pergaminho", chroma=1.2, light=-0.22)
    m.ramp("aco", "ferro", chroma=0.55, light=0.06)
    m.ramp("nucleo", "veu", chroma=1.0, light=0.0)
    fm = m.face_material
    slit = slit_geometry(m)

    def P(col, **kw):
        return Paint(rgb=to_rgb(col), **kw)

    @fm("bronze")
    def _(c):
        return P(bronze_lab(c, 0.58))

    @fm("bronze_plate")
    def _(c):
        col = bronze_lab(c, 0.66, verd=0.8)
        # placa martelada: borda levantada mais clara, rebites nos cantos
        rim = (c["edge"] < 1) & (c["w"] > 3) & (c["h"] > 3)
        col = shade(col, 0.12 * rim)
        return P(col)

    @fm("mask")
    def _(c):
        col = bronze_lab(c, 0.38, verd=0.6, ramp="bronze_dk")
        out = [P(col)]
        front = float(c["n"][2]) < -0.7 and c["cube"].name == "mask"
        if front:
            # a fenda: um corte horizontal acima do meio, mais largo à direita do mob; fundo escuro e brilho de Véu
            X, Y = c["X"], c["Y"]
            sx = slit["x"]                               # a fenda só aparece pelo buraco direito do saco
            cy = slit["y"] + 0.15 * (X - sx)
            d = np.abs(Y - cy)
            inside = (d < 0.6) & (np.abs(X - sx) < 1.3)
            core = (d < 0.34) & (np.abs(X - sx) < 1.05)
            hot = (d < 0.26) & (np.abs(X - sx) < 0.45)
            sc = np.where(core[..., None], ramp_color(c, "nucleo", 0.86), lab_of((10, 14, 18)))
            sc = np.where(hot[..., None], np.broadcast_to(lab_of((214, 255, 244)), sc.shape), sc)
            # rebordo da fenda em bronze polido
            rimm = (d < 0.9) & ~inside & (np.abs(X - sx) < 1.5)
            out.append(P(shade(col, 0.22), mask=rimm))
            out.append(P(sc, mask=inside, glow=core))
        return out

    @fm("core")
    def _(c):
        e = np.clip(c["edge"] / max(c["k"], 1) / 0.75, 0, 1)
        col = mix(ramp_color(c, "nucleo", 0.55), ramp_color(c, "nucleo", 0.95), e)
        facet = noise3(c["wx"], c["wy"], c["wz"], 1.5, seed=31)
        col = shade(col, 0.12 * (facet - 0.5))
        col = mix(col, lab_of((226, 255, 248)), 0.45 * smoothstep(0.7, 1.0, e) * (c["fy"] > 0.45))
        # só o miolo acende: a borda do cristal fica escura, para o núcleo não competir com a fenda do olho
        rim = e < 0.5
        col = np.where(rim[..., None], shade(ramp_color(c, "nucleo", 0.30), -0.2), col)
        return P(col, glow=~rim)

    @fm("wood")
    def _(c):
        ax = int(np.argmax(c["cube"].size))
        P3 = [c["wx"], c["wy"], c["wz"]]
        along = P3[ax]
        across = [P3[i] for i in range(3) if i != ax]
        grain_f = noise3(across[0] * 3.0, along * 0.12, across[1] * 3.0, 1.0, seed=41)
        v = 0.42 + 0.18 * (grain_f - 0.5) + 0.06 * (fbm3(c["wx"], c["wy"], c["wz"], 0.4, 2, seed=42) - 0.5)
        v = v + grain(c, 43, 0.02)
        col = ramp_color(c, "lenho", np.clip(v, 0, 1))
        col = tint(col, SOOT, 0.25 * smoothstep(0.6, 0.8, fbm3(c["wx"], c["wy"], c["wz"], 0.7, 2, seed=44)), light=0.3)
        return P(shade(col, _ao(c, 0.2, 0.5)))

    @fm("rope")
    def _(c):
        # fibras torcidas em diagonal
        s = c["wx"] + c["wy"] + c["wz"]
        tw = 0.5 + 0.5 * np.sin(s * 5.0 + noise3(c["wx"], c["wy"], c["wz"], 1.0, seed=51) * 2.0)
        col = ramp_color(c, "corda", np.clip(0.40 + 0.25 * tw + grain(c, 52, 0.03), 0, 1))
        col = tint(col, DIRT, 0.3, light=0.2)
        return P(shade(col, _ao(c, 0.22, 0.4)))

    def linen(c, base, ramp="camisa"):
        wx, wy, wz = c["wx"], c["wy"], c["wz"]
        weave = 0.5 + 0.25 * (np.sin(c["px"] * 3.1) * np.sin(c["py"] * 3.1))
        n = fbm3(wx, wy, wz, 0.35, 3, seed=61)
        col = ramp_color(c, ramp, np.clip(base + 0.12 * (n - 0.5) + 0.03 * (weave - 0.5) + grain(c, 62, 0.015), 0, 1))
        # sujeira de terra subindo da barra, manchas de suor e chuva
        dirt = smoothstep(0.35, 0.8, fbm3(wx, wy, wz, 0.4, 2, seed=63)) * 0.55
        col = tint(col, DIRT, dirt, light=0.35)
        # remendos: um retângulo de pano mais escuro com pontos de costura
        return col

    @fm("shirt")
    def _(c):
        name = c["cube"].name
        X, Y, Z = c["X"], c["Y"], c["Z"]
        col = linen(c, 0.62)
        # alpha: barra esfiapada embaixo, rasgos grandes (o da frente mostra o núcleo e as costelas)
        hem = Y - (CH - 1.5) - 1.2 * noise3(X, Y * 0, Z, 1.6, seed=64)
        alpha = hem > 0.2
        rough = (noise3(X, Y, Z, 1.2, seed=65) - 0.5) * 1.4
        if name == "shirt_front":
            hole = np.hypot((X + 0.25) / 1.6, (Y - (CH + 4.5)) / 2.6) + 0.35 * rough < 1.0
            slash = (np.abs((X - 2.0) - 0.45 * (Y - (CH + 1.5))) < 0.55 + 0.4 * rough) & (Y < CH + 3.5)
            alpha &= ~hole & ~slash
            neck = np.hypot(X / 2.0, (Y - (CH + 9.0)) / 1.6) < 1.0
            alpha &= ~neck
            # borda do rasgo chamuscada de escuro
            near = np.hypot((X + 0.25) / 1.6, (Y - (CH + 4.5)) / 2.6) + 0.35 * rough < 1.35
            col = tint(col, SOOT, 0.45 * near, light=0.5)
            # remendo e costura (lado esquerdo do mob, embaixo)
            patch = (X < -1.0) & (X > -3.2) & (Y > CH + 0.2) & (Y < CH + 2.6)
            check = ((np.floor(X * 1.5) + np.floor(Y * 1.5)) % 2 == 0)
            pc = mix(ramp_color(c, "tijolo", 0.50), ramp_color(c, "tijolo", 0.72), check.astype(float))
            col = np.where(patch[..., None], tint(pc, DIRT, 0.25, light=0.2), col)
            stitch = patch & ((np.abs(X + 1.0) < 0.3) | (np.abs(Y - (CH + 2.6)) < 0.3)) & ((c["px"] + c["py"]) % 3 == 0)
            col = np.where(stitch[..., None], np.broadcast_to(lab_of((40, 30, 26)), col.shape), col)
        elif name == "shirt_back":
            hole = np.hypot((X - 1.5) / 1.2, (Y - (CH + 3.5)) / 1.8) + 0.35 * rough < 1.0
            alpha &= ~hole
        elif name.startswith("shirt_side"):
            # o rasgo por onde sai o braço de verdade
            arm = (Y > CH + 3.0) & (Z > -1.75 + 0.5 * rough) & (Z < 1.0 + 0.5 * rough)
            alpha &= ~arm
        elif name.startswith("shirt_top"):
            alpha &= np.abs(X) > 1.0
        return P(shade(col, _ao(c, 0.12, 0.5)), alpha=alpha.astype(float))

    @fm("sleeve")
    def _(c):
        X, Y, Z = c["X"], c["Y"], c["Z"]
        col = linen(c, 0.58)
        cuff = Y - (YK - 6.0) - 1.6 * noise3(X, Y * 0, Z, 1.5, seed=66)
        alpha = cuff > 0.0
        # dobras verticais
        fold = 0.5 + 0.5 * np.sin(c["px"] * 0.9 + noise3(X, Y, Z, 0.6, seed=67) * 2)
        col = shade(col, -0.10 * fold + 0.05)
        top = float(c["n"][1]) > 0.5
        bottom = float(c["n"][1]) < -0.5
        if bottom:
            alpha = np.zeros_like(alpha)                 # manga oca: por baixo não tem pano
            return P(col, alpha=alpha.astype(float))
        col = tint(col, DIRT, 0.35 * smoothstep(YK - 3.0, YK - 6.0, Y), light=0.3)
        return P(shade(col, _ao(c, 0.10, 0.5)), alpha=alpha.astype(float))

    def burlap(c, base):
        wx, wy, wz = c["wx"], c["wy"], c["wz"]
        weave = (np.sin(c["px"] * 2.2) + np.sin(c["py"] * 2.2)) * 0.5
        n = fbm3(wx, wy, wz, 0.45, 3, seed=71)
        col = ramp_color(c, "aniagem", np.clip(base + 0.13 * (n - 0.5) + 0.05 * weave + grain(c, 72, 0.025), 0, 1))
        col = tint(col, DIRT, 0.35 * smoothstep(0.5, 0.8, fbm3(wx, wy, wz, 0.6, 2, seed=73)), light=0.3)
        return col

    @fm("sack")
    def _(c):
        X, Y, Z = c["X"], c["Y"], c["Z"]
        col = burlap(c, 0.56)
        alpha = np.ones((c["h"], c["w"]), bool)
        front = float(c["n"][2]) < -0.7
        INK = lab_of((36, 28, 26))
        if front and c["cube"].name == "sack_low":
            # boca: costura em zigue-zague, torta, subindo para a direita do mob (um meio sorriso), com pontos cruzados
            my = HY + 0.85 + 0.22 * X
            zz = 0.28 * (2 * np.abs((X * 1.4) % 1.0 - 0.5) - 0.5)
            span = (X > -0.6) & (X < 2.6)
            line = (np.abs(Y - my - zz) < 0.15) & span
            ticks = (np.abs(Y - my) < 0.55) & span & ((np.round(X * c["k"]).astype(int) % 3) == 0)
            col = np.where((line | ticks)[..., None], np.broadcast_to(INK, col.shape), col)
            # baba de terra escorrendo do canto da boca
            col = tint(col, DIRT, 0.5 * ((np.abs(X - 2.3) < 0.3) & (Y < my) & (Y > HY - 0.5)), light=0.4)
        if front and c["cube"].name == "sack":
            rough = (noise3(X, Y, Z, 1.8, seed=74) - 0.5) * 0.5
            ex, ey = slit["x"], slit["y"]
            # olho direito do mob: buraco grande cortado a faca, com um rasgo descendo; por ele aparece a fenda acesa
            eR = np.hypot((X - ex) / 1.3, (Y - ey) / 1.05) + rough < 1.0
            tear = (np.abs(X - ex - 0.6 - 0.35 * (Y - ey)) < 0.3 + rough * 0.4) & (Y < ey) & (Y > ey - 1.9)
            alpha &= ~(eR | tear)
            ring = (np.hypot((X - ex) / 1.3, (Y - ey) / 1.05) + rough < 1.45) | \
                   ((np.abs(X - ex - 0.6 - 0.35 * (Y - ey)) < 0.7) & (Y < ey) & (Y > ey - 2.1))
            col = tint(col, SOOT, 0.6 * ring, light=0.6)
            # olho esquerdo: costurado em X com linha grossa, sobre uma mancha escura
            lx, ly = -1.6, ey - 0.1
            u, v = X - lx, Y - ly
            smear = np.hypot(u / 1.2, v / 1.0) < 1.0
            col = tint(col, SOOT, 0.30 * smear, light=0.3)
            xmark = ((np.abs(u - v) < 0.2) | (np.abs(u + v) < 0.2)) & (np.abs(u) < 0.95) & (np.abs(v) < 0.95)
            col = np.where(xmark[..., None], np.broadcast_to(INK, col.shape), col)
            # sobrancelhas a carvão, em V (bravo), uma mais alta que a outra
            brow = (np.abs(Y - (ey + 1.35 + 0.45 * (X - ex))) < 0.2) & (np.abs(X - ex) < 1.25)
            brow |= (np.abs(Y - (ly + 1.25 - 0.5 * (X - lx))) < 0.2) & (np.abs(X - lx) < 1.1)
            col = np.where(brow[..., None], np.broadcast_to(INK, col.shape), col)
            # costura do saco descendo pela testa, com pontos cruzados
            sx0 = 0.0 + 0.1 * (Y - HY)
            seam = (np.abs(X - sx0) < 0.12) & (Y > HY + 4.3)
            seam |= (np.abs(X - sx0) < 0.45) & (Y > HY + 4.3) & ((np.round(Y * c["k"]).astype(int) % 3) == 0)
            col = np.where(seam[..., None], np.broadcast_to(shade(INK, 0.6), col.shape), col)
        # costura do saco nas laterais
        seam = (np.abs(c["fx"] - 0.5) < 0.04) & (abs(float(c["n"][0])) > 0.7)
        col = shade(col, -0.25 * seam)
        return P(shade(col, _ao(c, 0.14, 0.5)), alpha=alpha.astype(float))

    @fm("patch")
    def _(c):
        X, Y = c["X"], c["Y"]
        check = ((np.floor(X * 1.6) + np.floor(Y * 1.6)) % 2 == 0)
        col = mix(ramp_color(c, "tijolo", 0.45), ramp_color(c, "tijolo", 0.70), check.astype(float))
        col = tint(col, DIRT, 0.3 * smoothstep(0.4, 0.8, fbm3(c["wx"], c["wy"], c["wz"], 0.7, 2, seed=77)), light=0.3)
        stitch = (c["edge"] < 1) & (((c["px"] + c["py"]) % 2) == 0)
        col = np.where(stitch[..., None], np.broadcast_to(lab_of((214, 200, 160)), col.shape), col)
        return P(shade(col, _ao(c, 0.12, 0.4)))

    @fm("sack_fringe")
    def _(c):
        col = burlap(c, 0.50)
        X, Y, Z = c["X"], c["Y"], c["Z"]
        st = strands(c, axis=1, freq=1.6, length=1.6, length_var=0.4, seed=75, hang=True, coords="world")
        frayed = c["fy"] + 0.35 * (noise3(X, Y * 0, Z, 1.8, seed=76) - 0.5) > 0.35
        alpha = frayed & ((st["gap"] < 0.8) | (c["fy"] > 0.6))
        col = shade(col, -0.18 * (1 - c["fy"]))
        return P(col, alpha=alpha.astype(float))

    def straw_col(c, st, base=0.55):
        v = base + 0.28 * (st["tone"] - 0.5) + 0.18 * st["tip"]
        col = ramp_color(c, "palha", np.clip(v, 0, 1))
        col = tint(col, SUN, 0.35 * st["tip"] * (st["tone"] > 0.4), light=0.2)
        col = tint(col, DIRT, 0.4 * (1 - st["tip"]) * (st["tone"] < 0.5), light=0.3)
        return shade(col, -0.25 * st["gap"])

    @fm("straw")
    def _(c):
        # tufo: o osso aponta para fora; os fios saem da raiz (Y local baixo) em direção à ponta
        st = strands(c, axis=1, freq=2.2, length=2.6, length_var=0.45, seed=81 + sum(map(ord, c["cube"].name)) % 50,
                     hang=False, coords="local")
        L = c["cube"].size[1]
        u = np.clip((c["Y"] - c["cube"].frm[1]) / max(L, 1e-6), 0, 1)
        width = 1.0 - 0.75 * u
        across = np.abs(c["fx"] - 0.5) * 2 if c["cube"].size[0] > 0 else np.abs(c["fz"] - 0.5) * 2
        alpha = (st["gap"] < 0.7) & (across < width + 0.25 * (noise3(c["X"], c["Y"], c["Z"], 2.0, seed=82) - 0.5))
        return P(straw_col(c, st, 0.52), alpha=alpha.astype(float))

    @fm("straw_hang")
    def _(c):
        st = strands(c, axis=1, freq=2.0, length=3.5, length_var=0.5, seed=83 + sum(map(ord, c["cube"].name)) % 50,
                     hang=True, coords="local")
        X, Y, Z = c["X"], c["Y"], c["Z"]
        end = c["fy"] + 0.3 * (noise3(X, Y * 0, Z, 1.3, seed=84) - 0.5) + 0.1 * (cell_rand(X, Y * 0, Z, 0.5, 85) - 0.5)
        alpha = (end > 0.06) & ((st["gap"] < 0.75) | (c["fy"] > 0.8))
        col = straw_col(c, st, 0.50 + 0.10 * c["fy"])
        col = shade(col, -0.2 * (1 - c["fy"]) ** 2)
        return P(col, alpha=alpha.astype(float))

    def hat_col(c, base):
        # palha trançada: tranças em faixas concêntricas (na aba) ou horizontais (na copa)
        wx, wy, wz = c["X"], c["Y"], c["Z"]
        if abs(float(c["n"][1])) > 0.7:
            r = np.hypot(wx, wz + 1.0)
            braid = 0.5 + 0.5 * np.sin(r * 4.2 + 1.6 * np.sin(np.arctan2(wz + 1.0, wx) * 9.0))
        else:
            braid = 0.5 + 0.5 * np.sin(wy * 4.2 + np.sin((wx + wz) * 2.4) * 1.2)
        n = fbm3(wx, wy, wz, 0.4, 3, seed=91)
        col = ramp_color(c, "chapeu", np.clip(base + 0.16 * (n - 0.5) + 0.10 * (braid - 0.5) + grain(c, 92, 0.02), 0, 1))
        col = tint(col, SOOT, 0.35 * smoothstep(0.55, 0.8, fbm3(wx, wy, wz, 0.5, 2, seed=93)), light=0.4)
        return col

    @fm("hat")
    def _(c):
        col = hat_col(c, 0.55)
        # copa amassada: um vinco escuro no topo
        if float(c["n"][1]) > 0.7:
            crease = np.abs(c["wx"] + 0.3 * (c["wz"] + 1.0)) < 0.4
            col = shade(col, -0.25 * crease)
        return P(shade(col, _ao(c, 0.16, 0.5)))

    @fm("hat_band")
    def _(c):
        col = ramp_color(c, "fita", np.clip(0.48 + 0.10 * fbm3(c["wx"], c["wy"], c["wz"], 0.8, 2, seed=94), 0, 1))
        col = tint(col, DIRT, 0.25, light=0.2)
        return P(shade(col, _ao(c, 0.2, 0.4)))

    @fm("hat_brim")
    def _(c):
        X, Z = c["X"], c["Z"]
        col = hat_col(c, 0.50)
        rough = noise3(X, X * 0, Z, 1.4, seed=95) - 0.5
        # borda esfiapada e um furo de bicada de corvo na aba de trás, à direita
        r = np.hypot(X / 7.4, (Z + 1.0) / 7.0)
        alpha = r + 0.10 * rough < 1.0
        bite = np.hypot(X - 4.0, Z - 4.2) + 0.6 * rough < 1.3
        alpha &= ~bite
        under = float(c["n"][1]) < -0.5
        if under:
            col = shade(col, -0.25)
        col = shade(col, -0.18 * smoothstep(0.75, 1.0, r))
        return P(col, alpha=alpha.astype(float))

    @fm("blade")
    def _(c):
        # aço escuro e gasto; o fio (lado de baixo da lâmina) claro e fino; ferrugem perto do cabo
        name = c["cube"].name
        i = int(name.split("_")[1].split(":")[0])
        cube = c["cube"]
        wz = (c["Z"] - cube.frm[2]) / max(cube.size[2], 1e-6)          # 0 = fio, 1 = costas
        n = fbm3(c["wx"], c["wy"], c["wz"], 0.6, 2, seed=101)
        col = ramp_color(c, "aco", np.clip(0.36 + 0.14 * (n - 0.5) + 0.12 * wz + grain(c, 102, 0.02), 0, 1))
        edge = wz < 0.30 if cube.size[2] > 1 else wz < 0.5
        col = np.where(edge[..., None], ramp_color(c, "aco", 0.92), col)
        spine = wz > 0.8
        col = shade(col, 0.12 * spine)
        rust = smoothstep(0.55, 0.75, fbm3(c["wx"], c["wy"], c["wz"], 0.9, 2, seed=103)) * (1.0 if i <= 2 else 0.4)
        col = tint(col, RUST, 0.55 * rust * ~edge, light=0.2)
        return P(shade(col, face_shade(c, 0.05, -0.08)))


PHASE = {"bare": False}       # textura da fase 2: sem palha, sem camisa, sem mangas (o bronze exposto)
BARE = ("straw", "straw_hang", "shirt", "sleeve")


def bare_variant(m):
    """Embrulha os materiais de pano e palha: na textura `bare` eles saem transparentes."""
    for name in BARE:
        fn = m.face_paints[name]

        def wrapped(c, fn=fn):
            p = fn(c)
            if PHASE["bare"]:
                return p._replace(alpha=0.0)
            return p
        m.face_paints[name] = wrapped


def slit_geometry(m):
    """Centro da fenda do olho na face da frente da máscara (mundo, repouso)."""
    fk = FK(m)
    M = fk.mat(fk.chain("head"), {})
    c = next(c for c in m.cubes if c.name == "mask")
    p = M @ np.array([1.5, HY + 3.4, c.frm[2], 1.0])
    return dict(x=1.5, y=HY + 3.4, world=p[:3])


# ======================================================================================== luz

def halos(m):
    """Luz de verdade (HaloLayer): a fenda do olho e o núcleo, em Véu. O resto não brilha."""
    VEIL, HOT = (90, 214, 200), (210, 255, 246)
    m.halo("head", offset=(1.5, 3.4, -3.75), radius=3.0, color=VEIL, alpha=0.45, pulse=0.12, period=3.1, toward_camera=3)
    m.halo("head", offset=(1.5, 3.4, -3.75), radius=1.2, color=HOT, alpha=0.6, pulse=0.10, period=3.1, toward_camera=3)
    m.halo("core", offset=(0, 0, -0.5), radius=5.0, color=VEIL, alpha=0.22, pulse=0.25, period=2.2, toward_camera=3.5)
    m.halo("core", offset=(0, 0, -0.5), radius=2.0, color=HOT, alpha=0.40, pulse=0.2, period=2.2, toward_camera=3.5)


# ======================================================================================== tempos (a animação e o JSON usam os mesmos)

TICKS = lambda sec: int(round(sec * 20))
LAG = 2                                          # a transição do controlador atrasa a animação na tela
AT = lambda sec: TICKS(sec) + LAG

SNAP = 0.07                                      # um estalo: 1 a 2 quadros
OVER_T = 0.10                                    # quanto dura a correção depois de passar do ponto

IDLE_LEN = 3.0
WALK = dict(L=1.30, stride=22.0, lift=3.0, stance=0.68)
RUN = dict(L=0.64, stride=36.0, lift=5.0, stance=0.44)
WAKE_LEN, WAKE_HEAD, WAKE_ARMS = 1.6, 0.55, (0.95, 1.10)
RECOVER_LEN = 2.4
HURT_LEN = 0.5
KICK_UP, KICK_HIT, KICK_LEN = 0.35, 0.40, 0.85
REAP_FREEZE, REAP_HIT, REAP_LEN = 0.90, 1.00, 1.80
HOOK_GO, HOOK_HIT, HOOK_LEN = 0.60, 0.90, 1.60
STAKE_HIT, STAKE_FREE, STAKE_LEN = 1.30, 2.05, 2.40
REAP2_HITS, REAP2_LEN = (0.75, 1.35), 1.80        # 12 ticks entre os golpes: os dois contam
REAP2_STEP = 0.95                                # passo mirado entre os cortes, no tranco para o revés
WHIRL_HITS, WHIRL_LEN = (0.70, 1.30), 2.00
BREAK_LEN, BREAK_BURST = 2.50, 1.40

LEGS = {s: [f"thigh_{s}", f"shin_{s}", f"foot_{s}"] for s, _ in SIDES}
SKIRT = ["skirt_f_r", "skirt_f_l", "skirt_b_r", "skirt_b_l", "skirt_s_r", "skirt_s_l"]
CHEST_STRAW = ["chest_tuft_a", "chest_tuft_b", "back_tuft", "hem_tuft", "cuff_Ra", "cuff_Rb", "cuff_La", "cuff_Lb"]
HEAD_STRAW = ["sack_flap_f", "sack_flap_b", "sack_flap_r", "sack_flap_l", "neck_tuft_r", "neck_tuft_l", "eye_tuft",
              "top_tuft", "hat_tuft_a", "hat_tuft_b", "hat_droop", "hat_tip"]
SLEEVES = ["sleeve_R", "sleeve_L"]
STRAW = SKIRT + CHEST_STRAW + HEAD_STRAW + SLEEVES
STRAW_ONLY = [b for b in STRAW if not b.startswith(("sack_flap", "hat_droop", "hat_tip"))]   # some na fase 2
FINGERS_L = [f"finger_L{j}_{i}" for j in range(3) for i in (1, 2, 3)]


# ======================================================================================== ajudantes

def snapkeys(a, bones, ch, frames):
    """Parado, depois estalo: frames {t: vec | (vec, snap) | (vec, snap, over)}. Cada valor fica IMÓVEL até o tempo
    da chave seguinte menos `snap`, e chega nela num estalo (easeOutCubic). `over` passa do ponto (fração) e corrige
    em OVER_T."""
    prev, prev_t = None, None
    for t in sorted(frames):
        v = frames[t]
        ease = "snap"
        if isinstance(v, tuple) and len(v) in (2, 3, 4) and isinstance(v[0], (tuple, list, np.ndarray)):
            vec, d, over = np.array(v[0], float), v[1], (v[2] if len(v) >= 3 else 0.0)
            ease = v[3] if len(v) == 4 else ease
        else:
            vec, d, over = np.array(v, float), SNAP, 0.0
        if prev is None:
            a.key(bones, ch, t, tuple(vec))
            prev, prev_t = vec, t
            continue
        if t - d > prev_t + 1e-3:
            a.key(bones, ch, t - d, tuple(prev), "linear")
        if over:
            a.key(bones, ch, t, tuple(prev + (vec - prev) * (1 + over)), ease)
            a.key(bones, ch, t + OVER_T, tuple(vec), "inout")
            prev_t = t + OVER_T
        else:
            a.key(bones, ch, t, tuple(vec), ease if d > 0 else "step")
            prev_t = t
        prev = vec


def scythe_world(s, b):
    """Rotação de mundo do osso `scythe` com o cabo apontando `s` (da mão para a lâmina) e a lâmina para `b`."""
    s = np.asarray(s, float)
    s = s / np.linalg.norm(s)
    b = np.asarray(b, float)
    b = b - s * (b @ s)
    b = b / np.linalg.norm(b)
    y0 = np.array((0.0, 1.0, 0.0))
    b0 = np.array((-0.45, 0.0, -0.89))
    b0 = b0 / np.linalg.norm(b0)
    F0 = np.stack([y0, b0, np.cross(y0, b0)], axis=1)
    F1 = np.stack([s, b, np.cross(s, b)], axis=1)
    return F1 @ F0.T


def scythe_value(m, pose, W):
    """Valor de animação do osso `scythe` que dá a rotação de mundo W na pose do braço."""
    Rp = np.eye(3)
    for n in FK(m).chain("hand_R")[1:]:                 # sem o root: a mira é no referencial do mob
        Rp = Rp @ rot3(np.add(m.bones[n].rot, pose.get((n, "rotation"), 0.0)))
    return np.subtract(euler_of(Rp.T @ W), m.bones["scythe"].rot)


def heading(yaw, pitch=0.0):
    """Direção no mundo: yaw 0 = frente (−Z), positivo vira para a ESQUERDA do mob (+Y da forja); pitch + sobe."""
    y, p = math.radians(yaw), math.radians(pitch)
    return np.array((-math.sin(y) * math.cos(p), math.sin(p), -math.cos(y) * math.cos(p)))


def reap_aim(yaw, pitch=-10.0, backhand=False):
    """Foice de ceifa: o cabo para `yaw`, a lâmina deitada e virada para onde a varrida vai (direita -> esquerda;
    `backhand` ao contrário)."""
    s = heading(yaw, pitch)
    b = heading(yaw + (-90 if backhand else 90), 0.0)
    return (s, b)


def jerk(a, m, frames, snap=SNAP):
    """Poses inteiras no estilo parado/estalo. frames {t: pose | (pose, snap) | (pose, snap, over)}; pose é um dict
    {osso: rot, "osso@pos": pos, "scythe@aim": (cabo, lâmina) | None}. Osso ausente numa pose volta ao repouso (0).
    A foice é resolvida por último, pela pose dos pais em cada chave."""
    ts = sorted(frames)
    parsed = {}
    for t in ts:
        v = frames[t]
        if isinstance(v, tuple):
            pose, d, over = v[0], (v[1] if len(v) > 1 else snap), (v[2] if len(v) > 2 else 0.0)
            ease = v[3] if len(v) > 3 else "snap"
        else:
            pose, d, over, ease = v, snap, 0.0, "snap"
        parsed[t] = (pose, d, over, ease)
    chans = set()
    for pose, *_ in parsed.values():
        chans |= {k for k in pose if k != "scythe@aim"}
    for k in sorted(chans):
        bone, ch = (k.split("@") + ["rot"])[:2]
        zero = (1, 1, 1) if ch == "scale" else (0, 0, 0)
        snapkeys(a, bone, ch, {t: (tuple(p.get(k, zero)), d, o, e) for t, (p, d, o, e) in parsed.items()})
    if any("scythe@aim" in p for p, *_ in parsed.values()):
        out, last = {}, None
        for t, (p, d, o, e) in parsed.items():
            at = t + (OVER_T if o else 0.0)
            aim = p.get("scythe@aim")
            if aim is None:
                val = np.zeros(3)
            else:
                val = scythe_value(m, a.sample(at), scythe_world(*aim))
            if last is not None:
                val = last + (val - last + 180.0) % 360.0 - 180.0          # o caminho curto
            out[t] = (tuple(val), d, o, e)
            last = val
        snapkeys(a, "scythe", "rot", out)


def grip_left(a, m, w, along=9.0):
    """Mão esquerda no cabo (IK), `along` px acima do punho direito, com peso w(t) em 0..1."""
    fk = FK(m)
    piv = np.array(m.bones["scythe"].pivot, float)
    end = np.array(m.bones["hand_L"].pivot, float) + (0.0, -1.5, 0.0)
    base = (fk.mat(fk.chain("hand_L"), {}) @ np.r_[end, 1.0])[:3]

    def target(t):
        ww = w(t)
        if ww <= 0:
            return None
        P = fk.point("scythe", a.sample(t), tuple(piv + (0.0, along, 0.0)))
        return (P - base, None, ww)
    leg_ik(a, [dict(chain=["arm_L", "forearm_L", "hand_L"], end=tuple(end), base=base, target=target,
                    dofs=[("arm_L", "rot", 0), ("arm_L", "rot", 1), ("arm_L", "rot", 2), ("forearm_L", "rot", 0)])])
    a.add(FINGERS_L, "rot", lambda t: (45.0 * w(t), 0.0, 0.0))


def ramp(t0, t1, t2, t3):
    """0 antes de t0, sobe até 1 em t1, fica, desce a 0 de t2 a t3."""
    def fn(t):
        if t <= t0 or t >= t3:
            return 0.0
        if t < t1:
            return (t - t0) / (t1 - t0)
        if t > t2:
            return (t3 - t) / (t3 - t2)
        return 1.0
    return fn


def track_sum(a, bones, ch="rot"):
    return lambda t: sum((a.track(b, ch).value(t) for b in bones), np.zeros(3))


def straw(a, body=None, head=None, wind=1.0, gain=1.0):
    """A palha, as mangas, as abas do saco e o chapéu: as únicas coisas 'vivas'. Vento leve sempre, e uma mola que
    reage à VELOCIDADE do corpo (o estalo do corpo vira chicote na palha)."""
    L = a.length
    k = max(1, round(L / 1.2))                   # ciclos inteiros no loop
    for i, b in enumerate(STRAW):
        ph = 0.9 * i
        amp = (2.6 if b in SKIRT else 3.2 if b in SLEEVES else 2.2) * wind
        a.add(b, "rot", lambda t, ph=ph, amp=amp: (amp * math.sin(TAU * k * t / L + ph), 0.0,
                                                   0.7 * amp * math.sin(TAU * (k + 1) * t / L + 1.7 * ph)))
    if body is None:
        return
    head = head or body
    dt = 0.06

    def vel(f, scale):
        def fn(t):
            t0 = (t - dt) % L if a.loop else max(0.0, t - dt)
            return (np.asarray(f(t), float) - np.asarray(f(t0), float)) / dt * scale
        return fn
    vb, vh = vel(body, -0.045 * gain), vel(head, -0.04 * gain)
    for b in SKIRT + CHEST_STRAW + SLEEVES:
        follow_through(a, [b], vb, stiffness=90, damping=7, gain=1.0, lag=0.0, axis=(1, 0, 1))
    for b in HEAD_STRAW:
        follow_through(a, [b], vh, stiffness=110, damping=7, gain=1.0, lag=0.0, axis=(1, 0, 1))


def plant(a, m, w=None, paths=None):
    """Pés presos ao chão (IK). w[s](t) em 0..1 solta o pé `s`; paths[s](t) -> deslocamento do pé."""
    legs = []
    for s, _ in SIDES:
        ws = (w or {}).get(s) or (lambda t: 1.0)
        ps = (paths or {}).get(s) or (lambda t: np.zeros(3))
        legs.append(dict(chain=LEGS[s], target=lambda t, ws=ws, ps=ps: (ps(t), 0.0, ws(t))))
    leg_ik(a, legs)


def body_driver(a):
    return track_sum(a, ["pelvis", "spine", "chest"])


def head_driver(a):
    return track_sum(a, ["pelvis", "spine", "chest", "neck", "head"])


def tremor(a, bones, start, end, amp, freq=17.0, grow=True):
    """Bronze vibrando (aviso): cresce até `end`."""
    def env(t):
        if not start <= t <= end:
            return 0.0
        u = (t - start) / (end - start)
        return u if grow else 1.0
    for i, b in enumerate(bones):
        a.add(b, "rot", lambda t, i=i: (amp * env(t) * math.sin(TAU * freq * t + 1.3 * i), 0.0,
                                        amp * env(t) * math.sin(TAU * freq * 1.31 * t + 0.7 * i)))


# ======================================================================================== poses

PERCH = {}           # pose do poleiro (valores de animação), preenchida por perch_pose()


def perch_pose(m):
    """Braços na cruz até o cotovelo, antebraços pendurados, cabeça caída de lado, foice em pé."""
    R0 = {b: np.array(m.bones[b].rot) for b in ("arm_R", "forearm_R", "hand_R", "arm_L", "forearm_L")}
    p = {"arm_R": (-R0["arm_R"][0], 0, 76 - R0["arm_R"][2]),
         "forearm_R": (-R0["forearm_R"][0], 0, -79 - R0["forearm_R"][2]),
         "hand_R": (-R0["hand_R"][0], 0, 0),
         "arm_L": (-R0["arm_L"][0], 0, -76 - R0["arm_L"][2]),
         "forearm_L": (-R0["forearm_L"][0], 0, 76),
         "head": (-14, 0, 22), "hat": (0, 0, -8), "neck": (4, 0, 0)}
    p["scythe@aim"] = (np.array((0.0, 1.0, 0.0)), rot3((0, -20, 0)) @ np.array((-0.45, 0.0, -0.89)))
    PERCH.clear()
    PERCH.update(p)
    return p


def with_(base, **kw):
    out = dict(base)
    for k, v in kw.items():
        out[k.replace("__", "@")] = v
    return out


# ======================================================================================== animações

def perch(m):
    """Espantalho de verdade: nada se mexe além da palha e das abas do saco no vento."""
    a = m.anim("perch", 4.0, loop=True)
    jerk(a, m, {0.0: PERCH, 4.0: PERCH})
    straw(a, wind=1.2)
    plant(a, m)


def idle(m):
    """Parado de pé, imóvel; a cabeça dá trancos (passa do ponto e volta), um ombro sobe num estalo."""
    L = IDLE_LEN
    a = m.anim("idle", L, loop=True)
    jerk(a, m, {
        0.00: {"head": (0, 0, 6)},
        0.80: ({"head": (-4, -26, 10), "neck": (0, -8, 0)}, SNAP, 0.25),
        1.55: ({"head": (-4, -26, 10), "neck": (0, -8, 0)}),
        1.62: ({"head": (6, 14, -14), "neck": (0, 6, 0)}, SNAP, 0.3),
        2.35: ({"head": (6, 14, -14), "neck": (0, 6, 0), "chest": (0, 0, 2.5), "arm_L": (0, 0, -6)}),
        2.42: ({"head": (6, 14, -14), "neck": (0, 6, 0), "chest": (0, 0, 2.5), "arm_L": (0, 0, -6)}),
        2.85: ({"head": (0, 0, 6)}, 0.12),
        L: {"head": (0, 0, 6)},
    })
    # dedos da esquerda: um tique de um quadro
    snapkeys(a, FINGERS_L, "rot", {0: (0, 0, 0), 1.20: ((14, 0, 0), 0.04), 1.32: ((0, 0, 0), 0.04), L: (0, 0, 0)})
    straw(a, body_driver(a), head_driver(a))
    plant(a, m)


def walk(m):
    """Passo de espantalho: o quadril balança e roda, o peito torce ao contrário, o braço solto vai e volta como
    pêndulo, tudo contínuo. O estranho fica na cabeça: segura a mira e, uma vez por ciclo, vira num tranco e volta."""
    L, st = WALK["L"], WALK["stance"]
    a = m.anim("walk", L, loop=True)
    w = lambda t, k=1, p=0.0: math.sin(TAU * k * t / L + p)
    a.add("pelvis", "pos", lambda t: (0.5 * w(t), -2.2 + 0.4 * w(t, 2, -math.pi / 2), 0))
    a.add("pelvis", "rot", lambda t: (0, 5 * w(t), 3.5 * w(t, 1, math.pi / 2)))
    a.add("spine", "rot", lambda t: (-4 + 1.2 * w(t, 2, 0.4), -2.5 * w(t), 0))
    a.add("chest", "rot", lambda t: (1.5 * w(t, 2, 0.8), -6 * w(t, 1, 0.3), -2.5 * w(t, 1, math.pi / 2 + 0.4)))
    a.add("neck", "rot", lambda t: (2 + 1.5 * w(t, 2, 1.2), 3 * w(t, 1, 0.5), 0))
    a.add("arm_L", "rot", lambda t: (-18 * w(t, 1, 0.35), 0, -3 + 2 * w(t, 2)))
    a.add("forearm_L", "rot", lambda t: (10 - 8 * w(t, 1, -0.4), 0, 0))
    a.add(FINGERS_L, "rot", lambda t: (6 - 6 * w(t, 1, -0.9), 0, 0))
    a.add("arm_R", "rot", lambda t: (3 * w(t, 1, 0.3 + math.pi), 0, 0))
    a.add("forearm_R", "rot", lambda t: (2 * w(t, 2, 1.0), 0, 0))
    snapkeys(a, "head", "rot", {0: (0, 4, 10), 0.42: ((-4, -18, 14), SNAP, 0.3), 0.80: (-4, -18, 14),
                                0.88: ((0, 4, 10), 0.08, 0.2), L: (0, 4, 10)})
    straw(a, body_driver(a), head_driver(a), gain=0.8)
    legs = [dict(chain=LEGS["R"], phase=0.0), dict(chain=LEGS["L"], phase=0.5)]
    step_cycle(a, legs, stride=WALK["stride"], lift=WALK["lift"], stance=st, toe_pitch=-12)


def run(m):
    """Corrida desengonçada e solta: tronco caído para a frente, o braço livre balançando largo, a foice arrastada
    atrás subindo e descendo com o passo, a cabeça erguida e torta."""
    L = RUN["L"]
    a = m.anim("run", L, loop=True)
    w = lambda t, k=1, p=0.0: math.sin(TAU * k * t / L + p)
    trail = (heading(-140, 24), np.array((0.0, -1.0, 0.0)))
    base = {"spine": (-12, 0, 0), "chest": (-8, 0, 0), "neck": (10, 0, 0), "head": (8, 0, 10),
            "arm_R": (-30, 0, 14), "forearm_R": (-48, 0, 0), "arm_L": (10, 0, -12), "forearm_L": (30, 0, 0),
            "pelvis@pos": (0, -2.6, 0), "scythe@aim": trail}
    jerk(a, m, {0.0: base, L: base})
    a.add("pelvis", "pos", lambda t: (0, 0.8 * w(t, 2, -math.pi / 2 - 0.5), 0))
    a.add("pelvis", "rot", lambda t: (0, 7 * w(t), 0))
    a.add("chest", "rot", lambda t: (2 * w(t, 2, 0.3), -9 * w(t, 1, 0.2), 0))
    a.add("arm_L", "rot", lambda t: (-38 * w(t, 1, 0.3), 0, 0))
    a.add("forearm_L", "rot", lambda t: (14 * w(t, 1, -0.6), 0, 0))
    a.add("arm_R", "rot", lambda t: (9 * w(t, 1, 0.3 + math.pi), 0, 0))
    a.add("forearm_R", "rot", lambda t: (5 * w(t, 2, 0.8), 0, 0))
    a.add("head", "rot", lambda t: (3 * w(t, 2, 1.4), 4 * w(t, 1, 0.6), 0))
    straw(a, body_driver(a), head_driver(a), gain=0.6)
    legs = [dict(chain=LEGS["R"], phase=0.0), dict(chain=LEGS["L"], phase=0.5)]
    step_cycle(a, legs, stride=RUN["stride"], lift=RUN["lift"], stance=RUN["stance"], toe_pitch=-24)


def wake(m):
    """Desce da cruz: parado; a cabeça levanta num tranco e mira (rangido); o braço esquerdo cai como peso morto, depois
    o direito traz a foice; o tronco se inclina para a frente e para no repouso."""
    L = WAKE_LEN
    a = m.anim("wake", L)
    up = with_(PERCH, head=(-2, 0, 4), neck=(0, 0, 0))
    left_down = with_(up, arm_L=(0, 0, 0), forearm_L=(0, 0, 0))
    jerk(a, m, {
        0.0: PERCH,
        0.40: with_(PERCH, chest=(0, 0, 1.5)),
        0.44: with_(PERCH),
        WAKE_HEAD: (with_(up, head=(-8, -10, 6)), SNAP, 0.35),
        WAKE_ARMS[0] - 0.12: with_(up, head=(-8, -10, 6)),
        WAKE_ARMS[0]: (with_(left_down, head=(-8, -10, 6)), 0.08, 0.3),
        WAKE_ARMS[1]: ({"head": (-6, -6, 6), "chest": (-8, 0, 0), "spine": (-4, 0, 0), "pelvis@pos": (0, -1, 0)},
                       0.08, 0.25),
        1.40: ({"head": (-2, 0, 4), "chest": (-3, 0, 0)}, 0.10),
        L: ({}, 0.12),
    })
    straw(a, body_driver(a), head_driver(a), wind=1.0)
    plant(a, m)


def recover(m):
    """Volta para a cruz devagar, rangendo: o braço esquerdo sobe tremendo, depois o direito traz a foice, a cabeça
    pende de lado e assenta. Só no fim tudo para."""
    L = RECOVER_LEN
    a = m.anim("recover", L)
    left_up = {"arm_L": PERCH["arm_L"], "forearm_L": PERCH["forearm_L"], "head": (-6, 10, 4)}
    both = with_(PERCH, head=(-6, 10, 4), hat=(0, 0, 0), neck=(0, 0, 0))
    jerk(a, m, {
        0.0: {},
        0.30: {},
        0.95: (left_up, 0.60, 0.0, "inout"),
        1.10: dict(left_up),
        1.70: (both, 0.55, 0.0, "inout"),
        1.80: dict(both),
        2.15: (with_(PERCH, head=(-15, 0, 24)), 0.30, 0.0, "easeInQuad"),
        L: (PERCH, 0.25, 0.0, "easeOutBack"),
    })
    tremor(a, ["arm_L", "forearm_L"], 0.35, 0.95, 1.6, freq=11.0, grow=False)
    tremor(a, ["arm_R", "forearm_R"], 1.15, 1.70, 1.4, freq=11.0, grow=False)
    straw(a, body_driver(a), head_driver(a))
    plant(a, m)


def hurt(m):
    L = HURT_LEN
    a = m.anim("hurt", L)
    hit = {"chest": (9, 8, -6), "spine": (4, 0, 0), "head": (14, -16, -22), "neck": (6, 0, 0), "arm_L": (-18, 0, -20),
           "pelvis@pos": (0, -0.4, 1.0)}
    jerk(a, m, {0.0: {}, 0.06: (hit, 0.05, 0.2), 0.30: dict(hit), 0.40: ({}, 0.1), L: {}})
    straw(a, body_driver(a), head_driver(a))
    plant(a, m)


def kick(m):
    """Chute de vara: a perna esquerda dobra alta e o corpo recua (aviso, tremendo de carga); estica num quadro com o
    quadril indo junto e o corpo jogado para trás; segura esticada (o tranco) e recolhe."""
    L, U, H = KICK_LEN, KICK_UP, KICK_HIT
    a = m.anim("kick", L)
    chamber = {"thigh_L": (98, 0, 0), "shin_L": (-128, 0, 0), "foot_L": (40, 0, 0), "spine": (12, 0, 0),
               "chest": (8, -10, 0), "neck": (-6, 0, 0), "head": (-10, 8, 10), "arm_L": (-30, 0, -55),
               "forearm_L": (40, 0, 0), "arm_R": (-20, 0, 20), "pelvis@pos": (0, 0.2, 1.4)}
    out = {"thigh_L": (90, 0, 0), "shin_L": (-2, 0, 0), "foot_L": (-24, 0, 0), "spine": (22, 0, 0),
           "chest": (8, -4, 0), "neck": (-8, 0, 0), "head": (-16, 0, 8), "arm_L": (-55, 0, -72),
           "forearm_L": (10, 0, 0), "arm_R": (-34, 0, 26), "pelvis@pos": (0, 0.8, -2.6)}
    jerk(a, m, {0.0: {}, 0.12: (chamber, 0.08, 0.15), U: dict(chamber), H: (out, 0.04, 0.18), 0.60: dict(out),
                0.68: (chamber, 0.08), 0.77: ({"shin_L": (-10, 0, 0), "spine": (4, 0, 0)}, 0.08), L: ({}, 0.08)})
    tremor(a, ["thigh_L", "shin_L", "chest"], 0.18, U, 1.8, freq=21.0)
    straw(a, body_driver(a), head_driver(a), gain=1.3)
    loose = lambda t: 0.0 if 0.08 < t < 0.79 else 1.0
    plant(a, m, w={"L": loose})


def reap(m):
    """A ceifa: num estalo a foice vai para trás à direita e o corpo torce; TRAVA quase um segundo (o aviso, com o
    rangido da pedra de amolar); varre o arco da frente num quadro; fica torcida para a esquerda (as costas abertas)."""
    L, F, H = REAP_LEN, REAP_FREEZE, REAP_HIT
    a = m.anim("reap", L)
    wind = {"pelvis": (0, -18, 0), "spine": (-4, -24, 0), "chest": (-4, -20, 0), "pelvis@pos": (0, -1.4, 0.6),
            "neck": (0, 22, 0), "head": (2, 18, 10),
            "arm_R": (-28, 0, 52), "forearm_R": (-60, 0, 0), "scythe@aim": reap_aim(-120, -12),
            "arm_L": (30, 0, -40), "forearm_L": (20, 0, 0)}
    cut = {"pelvis": (0, 18, 0), "spine": (-6, 26, 0), "chest": (-6, 22, 0), "pelvis@pos": (0, -1.6, -0.8),
           "neck": (0, -24, 0), "head": (0, -20, -6),
           "arm_R": (40, 0, -6), "forearm_R": (-62, 0, 0), "scythe@aim": reap_aim(70, -16),
           "arm_L": (-30, 0, -50), "forearm_L": (10, 0, 0)}
    jerk(a, m, {
        0.0: {},
        0.12: (wind, 0.09, 0.15),
        0.55: dict(wind),
        0.60: (with_(wind, head=(2, 10, 22)), 0.05, 0.3),               # a cabeça tomba de lado, presa no aviso
        F: with_(wind, head=(2, 10, 22)),
        H: (cut, H - F, 0.12),
        1.40: dict(cut),
        1.55: (with_(cut, pelvis=(0, 6, 0), spine=(-2, 8, 0), chest=(-2, 6, 0), arm_R=(10, 0, 0),
                     forearm_R=(0, 0, 0), pelvis__pos=(0, -0.6, 0), scythe__aim=(heading(0, 80), heading(30, 0))),
               0.08),
        L: ({}, 0.1),
    })
    straw(a, body_driver(a), head_driver(a))
    plant(a, m)


def hook(m):
    """Passada da foice: ergue a foice alta atrás do ombro e trava; investe (o Java empurra) armando mais; desce num
    golpe de cima, a lâmina cravando à frente; arrasta um pouco para trás e solta."""
    L, G, H = HOOK_LEN, HOOK_GO, HOOK_HIT
    a = m.anim("hook", L)
    raise_ = {"spine": (10, -10, 0), "chest": (6, -12, 0), "pelvis@pos": (0, 0.2, 1.4), "neck": (-8, 10, 0),
              "head": (-10, 6, 12), "arm_R": (150, 0, -6), "forearm_R": (-50, 0, 0),
              "scythe@aim": (heading(170, 62), heading(0, -10)),
              "arm_L": (-20, 0, -40), "forearm_L": (30, 0, 0)}
    cock = with_(raise_, spine=(4, -6, 0), chest=(0, -8, 0), pelvis__pos=(0, -1.6, -1.6), neck=(4, 6, 0),
                 head=(2, 4, 10), arm_R=(162, 0, -6), scythe__aim=(heading(175, 80), heading(0, 5)),
                 arm_L=(-40, 0, -30))
    chop = {"spine": (-24, 6, 0), "chest": (-14, 4, 0), "pelvis@pos": (0, -3.0, -2.4), "neck": (16, 0, 0),
            "head": (12, 0, 8), "arm_R": (80, 0, -4), "forearm_R": (-40, 0, 0),
            "scythe@aim": (heading(-4, 0), heading(-4, -90)),
            "arm_L": (-40, 0, -30), "forearm_L": (20, 0, 0)}
    drag = with_(chop, pelvis__pos=(0, -2.2, -0.8), spine=(-16, 4, 0), arm_R=(62, 0, -2),
                 scythe__aim=(heading(-4, -4), heading(-4, -100)))
    jerk(a, m, {0.0: {}, 0.10: (raise_, 0.08, 0.15), G: dict(raise_), G + 0.08: (cock, 0.08),
                H - 0.06: dict(cock), H: (chop, 0.06, 0.12), 1.15: dict(chop), 1.30: (drag, 0.12, 0.0, "inout"),
                1.42: dict(drag), L: ({}, 0.14, 0.0, "inout")})
    straw(a, body_driver(a), head_driver(a))
    plant(a, m)


def stake(m):
    """Estaca: a foice sobe com as DUAS mãos acima da cabeça, a lâmina para a frente; o bronze treme cada vez mais (o
    círculo no chão); a cabeça olha o céu e desce num tranco; desce como picareta e a ponta crava no chão à frente;
    fica presa, dá dois puxões, solta."""
    L, H, FR = STAKE_LEN, STAKE_HIT, STAKE_FREE
    a = m.anim("stake", L)
    up = {"spine": (10, 0, 0), "chest": (8, 0, 0), "pelvis@pos": (0, 0.4, 1.0), "neck": (-16, 0, 0),
          "head": (-20, 0, 6), "arm_R": (168, 0, -10), "forearm_R": (-64, 0, 0),
          "scythe@aim": (heading(180, 76), heading(0, -6)),
          "arm_L": (150, 0, 14), "forearm_L": (20, 0, 0)}
    look = with_(up, neck=(6, 0, 0), head=(10, 0, 4))
    drive = {"spine": (-26, 0, 0), "chest": (-16, 0, 0), "pelvis@pos": (0, -3.2, -1.2), "neck": (12, 0, 0),
             "head": (8, 0, 6), "arm_R": (76, 0, -8), "forearm_R": (-56, 0, 0),
             "scythe@aim": (heading(0, -7), heading(0, -97)),
             "arm_L": (60, 0, 10), "forearm_L": (-10, 0, 0)}
    tug = with_(drive, pelvis__pos=(0, -2.4, 0.4), spine=(-18, 0, 0), chest=(-10, 0, 0), head=(2, 0, 14),
                arm_R=(74, 0, -8), scythe__aim=(heading(0, -17), heading(0, -107)))
    jerk(a, m, {0.0: {}, 0.20: (up, 0.12, 0.12), 1.00: dict(up), 1.05: (look, 0.05, 0.3), H - 0.12: dict(look),
                H: (drive, 0.08, 0.08), 1.62: dict(drive), 1.66: (tug, 0.04), 1.74: (drive, 0.05),
                1.88: dict(drive), 1.92: (tug, 0.04), FR - 0.06: dict(tug),
                FR: (with_(look, arm_R=(120, 0, -10), arm_L=(110, 0, 10)), 0.06, 0.2), L: ({}, 0.14)})
    tremor(a, ["chest", "head", "arm_R"], 0.25, H - 0.12, 2.2)
    straw(a, body_driver(a), head_driver(a))
    plant(a, m)
    grip_left(a, m, ramp(0.06, 0.20, FR, FR + 0.12))


def reap_double(m):
    """Fase 2: ceifa e volta. Arma, trava curto, varre da direita para a esquerda; trava torcido; arma de novo do
    lado esquerdo e devolve em revés."""
    L, (H1, H2) = REAP2_LEN, REAP2_HITS
    a = m.anim("reap_double", L)
    wind = {"pelvis": (0, -26, 0), "spine": (-4, -20, 0), "chest": (-4, -16, 0), "pelvis@pos": (0, -2.2, 0.6),
            "neck": (0, 20, 0), "head": (2, 16, 14),
            "arm_R": (-28, 0, 52), "forearm_R": (-60, 0, 0), "scythe@aim": reap_aim(-120, -12),
            "arm_L": (30, 0, -40), "forearm_L": (20, 0, 0)}
    cut = {"pelvis": (0, 30, 0), "spine": (-6, 22, 0), "chest": (-6, 18, 0), "pelvis@pos": (0, -2.6, -1.0),
           "neck": (0, -24, 0), "head": (0, -20, -6),
           "arm_R": (40, 0, -6), "forearm_R": (-62, 0, 0), "scythe@aim": reap_aim(70, -16),
           "arm_L": (-30, 0, -50), "forearm_L": (10, 0, 0)}
    back_wind = with_(cut, pelvis=(0, 38, 0), spine=(-6, 28, 0), chest=(-4, 20, 0), arm_R=(60, 0, -20),
                      scythe__aim=reap_aim(110, -8, backhand=True), head=(0, -24, -16))
    back = with_(wind, pelvis=(0, -32, 0), spine=(-6, -22, 0), chest=(-6, -16, 0), arm_R=(-10, 0, 66),
                 forearm_R=(-58, 0, 0), scythe__aim=reap_aim(-100, -16, backhand=True), head=(0, 22, 8))
    jerk(a, m, {0.0: {}, 0.10: (wind, 0.08, 0.15), H1 - 0.08: dict(wind), H1: (cut, 0.08, 0.12),
                0.95: dict(cut), 1.02: (back_wind, 0.07, 0.15), H2 - 0.08: dict(back_wind), H2: (back, 0.08, 0.12),
                1.58: dict(back), L: ({}, 0.12)})
    straw(a, body_driver(a), head_driver(a))
    plant(a, m)


def whirl(m):
    """Fase 2: rodopio de ida e volta com a foice esticada (área em volta). Torce, trava, gira uma volta inteira
    para a esquerda num borrão, trava de costas, e desgira para a direita."""
    L, (H1, H2) = WHIRL_LEN, WHIRL_HITS
    a = m.anim("whirl", L)
    arm = {"arm_R": (10, 0, 72), "forearm_R": (-62, 0, 0), "arm_L": (10, 0, -70), "forearm_L": (0, 0, 0),
           "spine": (-6, 0, 0)}
    wind = with_(arm, pelvis=(0, -60, 0), head=(0, 30, 10), scythe__aim=reap_aim(-150, -8))
    # a varrida é no osso `root`: o corpo inteiro gira e os pés vão junto (giro sobre a ponta do pé)
    a.keys("root", "rot", {0: (0, 0, 0), 0.20: ((0, 0, 0), "linear"), 0.52: ((0, 0, 0), "linear"),
                           H1 + 0.08: ((0, 250, 0), "easeInQuad"), 0.86: ((0, 300, 0), "out"),
                           1.12: ((0, 300, 0), "linear"), H2 + 0.08: ((0, 0, 0), "easeInQuad"),
                           1.48: ((0, -30, 0), "out"), 1.70: ((0, -30, 0), "linear"), L: ((0, 0, 0), "inout")})
    spin = with_(arm, pelvis=(0, 0, 0), head=(0, 0, 10), scythe__aim=reap_aim(-90, -14))
    upright = (np.array((0.0, 1.0, 0.0)), np.array((-0.45, 0.0, -0.89)))
    jerk(a, m, {0.0: {}, 0.18: (wind, 0.1, 0.15), 0.52: dict(wind), 0.62: (spin, 0.1), 1.48: dict(spin),
                1.70: (with_(spin, head=(0, -20, 14)), 0.06, 0.2),
                1.86: ({"arm_R": (5, 0, 24), "forearm_R": (-20, 0, 0), "arm_L": (0, 0, -20), "head": (0, -10, 10),
                        "scythe@aim": upright}, 0.08), L: ({}, 0.12)})
    straw(a, body_driver(a), head_driver(a), gain=0.6)
    free = lambda t: 0.0 if 0.55 < t < 1.72 else 1.0
    plant(a, m, w={"R": free, "L": free})


def break_(m):
    """Transição para a fase 2: crava na pose da cruz, o bronze treme cada vez mais, encolhe e ESTOURA (a palha voa,
    no controlador de fase); fica arqueado, imóvel; a cabeça desce num tranco e o corpo volta ao combate."""
    L, B = BREAK_LEN, BREAK_BURST
    a = m.anim("break", L)
    cross = with_(PERCH, head=(-12, 0, 0), hat=(0, 0, 0), neck=(-6, 0, 0), chest=(4, 0, 0))
    crouch = with_(cross, pelvis__pos=(0, -2.4, 0), chest=(-8, 0, 0), spine=(-6, 0, 0), head=(10, 0, 0))
    burst = with_(PERCH, hat=(0, 0, 0), chest=(16, 0, 0), spine=(8, 0, 0), neck=(-20, 0, 0), head=(-24, 0, 0),
                  pelvis__pos=(0, 1.0, 0.8))
    burst["arm_R"] = tuple(np.add(PERCH["arm_R"], (0, 0, 24)))
    burst["arm_L"] = tuple(np.add(PERCH["arm_L"], (0, 0, -24)))
    jerk(a, m, {0.0: {}, 0.16: (cross, 0.08, 0.2), 1.18: dict(cross), 1.30: (crouch, 0.1), B - 0.03: dict(crouch),
                B: (burst, 0.03, 0.15), 1.95: dict(burst), 2.02: (with_(burst, neck=(10, 0, 0), head=(12, 0, 10)),
                                                             0.06, 0.3),
                2.22: ({"head": (8, 0, 10), "chest": (-6, 0, 0)}, 0.08), L: ({}, 0.12)})
    tremor(a, ["chest", "head", "arm_R", "arm_L", "spine"], 0.3, B - 0.03, 2.8, freq=19.0)
    straw(a, body_driver(a), head_driver(a))
    plant(a, m)


def anim_phases(m):
    """Controlador de fase: a palha (saia, tufos, mangas) existe na fase 1, explode no estouro e some na fase 2.
    A textura `bare` já apaga a palha e a camisa; aqui é só o voo dela no estouro."""
    a = m.anim("phase1", 1.0, loop=True)
    for b in STRAW_ONLY:
        a.key(b, "scale", 0, 1.0)
    a = m.anim("phase2", 1.0, loop=True)
    for b in STRAW_ONLY:
        a.key(b, "scale", 0, 0.0)
    a = m.anim("phase_break", BREAK_LEN)
    B = BREAK_BURST
    for i, b in enumerate(STRAW_ONLY):
        a.keys(b, "scale", {0: 1.0, B - 0.02: (1.0, "linear"), B + 0.06: (1.7, "snap"), B + 0.18: (0.0, "in"),
                            BREAK_LEN: (0.0, "linear")})
        a.keys(b, "rot", {0: (0, 0, 0), B - 0.02: ((0, 0, 0), "linear"),
                          B + 0.16: ((-40 - 7 * (i % 4), 0, 30 * (1 if i % 2 else -1)), "snap"),
                          BREAK_LEN: ((0, 0, 0), "step")})


def animate(m):
    perch_pose(m)
    for fn in (perch, idle, walk, run, wake, recover, hurt, kick, reap, hook, stake, reap_double, whirl, break_):
        fn(m)
    anim_phases(m)


# ======================================================================================== comportamento

def snd(sound, volume=1.0, pitch=1.0, jitter=0.08):
    return {"sound": f"minecraft:{sound}", "volume": volume, "pitch": pitch, "pitch_jitter": jitter}


def sfx(kind, volume=1.0, jitter=0.03):
    """Som próprio do Ceifador (art/forge/sound/receitas/stubble_reaper.py): tom 1,0; só o volume (alcance) e o sorteio de tom mudam."""
    return {"sound": f"oldstories:fx.mob_stubble_reaper_{kind}", "volume": volume, "pitch": 1.0, "pitch_jitter": jitter}


def dust(rgb, scale=1.0):
    return {"type": "minecraft:dust", "color": [round(c / 255, 3) for c in rgb], "scale": scale}


VEIL = dust((90, 214, 200), 0.9)
VEIL_HOT = dust((210, 255, 246), 1.2)
HAY = {"type": "minecraft:block", "block_state": {"Name": "minecraft:hay_block"}}
CLOD = {"type": "minecraft:block", "block_state": {"Name": "minecraft:coarse_dirt"}}
SWEEP = {"type": "minecraft:sweep_attack"}
CRIT = {"type": "minecraft:crit"}
POOF = {"type": "minecraft:poof"}
PLUME = {"type": "minecraft:dust_plume"}
GUST = {"type": "minecraft:gust"}
SMALL_GUST = {"type": "minecraft:small_gust"}
GUST_RING = {"type": "minecraft:gust_emitter_small"}
EXPLOSION = {"type": "minecraft:explosion"}


def point_at(m, anim, t, bone, offset=(0, 0, 0)):
    """Ponto (blocos, relativo aos pés: [direita, cima, frente]) de um osso na pose da animação no instante t."""
    a = m.anims[anim]
    pose = {k: v for k, v in a.sample(t).items() if k[1] != "scale"}
    p = FK(m).point(bone, pose, tuple(np.add(m.bones[bone].pivot, offset)))
    return [round(float(p[0]) / 16, 2), round(float(p[1]) / 16, 2), round(float(-p[2]) / 16, 2)]


def blade_glints(m, anim, start, end, every=0.15):
    """O fio da lâmina acende na preparação: centelhas de Véu ao longo do fio, no lugar onde a lâmina está."""
    out = []
    t = start
    while t <= end + 1e-6:
        for bone in ("blade_2", "blade_4", "blade_6"):
            out.append({"tick": AT(t), "particle": VEIL, "count": 2, "anchor": "mob",
                        "offset": point_at(m, anim, t, bone), "spread": [0.08, 0.08, 0.08], "speed": 0.0})
        t += every
    return out


def blade_trail(m, anim, t0, t1, n=5, bones=("blade_3", "blade_6"), particle=None, count=2, spread=0.1, speed=0.02):
    """Rastro do golpe: partículas onde a lâmina passa entre t0 e t1 (cada uma no tick em que ela passa ali)."""
    out = []
    for i in range(n):
        t = t0 + (t1 - t0) * i / max(1, n - 1)
        for b in bones:
            out.append({"tick": AT(t), "particle": particle or VEIL, "count": count, "anchor": "mob",
                        "offset": point_at(m, anim, t, b), "spread": [spread] * 3, "speed": speed})
    return out


def stubble(m, anim, t0, t1, n=4):
    """Restolho voando: a lâmina rente ao chão arranca palha e torrão por onde passa."""
    out = []
    for i in range(n):
        t = t0 + (t1 - t0) * i / max(1, n - 1)
        p = point_at(m, anim, t, "blade_5")
        p[1] = 0.15
        out.append({"tick": AT(t), "particle": HAY, "count": 6, "anchor": "mob", "offset": p,
                    "spread": [0.25, 0.1, 0.25], "speed": 0.15})
    return out


def mob_json(m, ident, name):
    sweep_fx = lambda side: [{"particle": SWEEP, "count": 3, "anchor": "mob", "offset": [side, 0.9, 1.6],
                              "spread": [1.2, 0.2, 0.8]},
                             {"particle": CRIT, "count": 14, "anchor": "mob", "offset": [0, 0.9, 1.6],
                              "spread": [1.4, 0.3, 0.9], "speed": 0.25}]
    tip = lambda anim, t: point_at(m, anim, t, "blade_6")
    attacks = [
        {   # Chute: devolve o jogador colado para a faixa da Ceifa
            "anim": "kick", "weight": 2, "min_range": 0.0, "max_range": 1.2, "length_ticks": AT(KICK_LEN),
            "cooldown_ticks": 14, "turn_speed": 25,
            "sound": sfx("kick_warn", 0.9),
            "effects": [{"tick": AT(0.12), "particle": CLOD, "count": 10, "anchor": "mob", "offset": [0.15, 0.05, 0],
                         "spread": [0.25, 0.05, 0.25], "speed": 0.08},
                        {"tick": AT(KICK_HIT), "particle": GUST, "count": 1, "anchor": "mob",
                         "offset": point_at(m, "kick", KICK_HIT + 0.05, "foot_L"), "spread": [0, 0, 0]},
                        {"tick": AT(KICK_HIT), "particle": CLOD, "count": 14, "anchor": "mob", "offset": [0.15, 0.05, -0.2],
                         "spread": [0.3, 0.05, 0.3], "speed": 0.12}],
            "lunges": [{"tick": AT(KICK_HIT - 0.05), "forward": 0.35}],
            "hits": [{"tick": AT(KICK_HIT), "damage": 0.6, "reach": 0.4, "arc": 90, "knockback": 0.35, "lift": 0.05,
                      "lock_ticks": 3, "sound": sfx("kick_hit", 1.0),
                      "particles": [{"particle": SMALL_GUST, "count": 3, "anchor": "target", "offset": [0, 1.0, 0],
                                     "spread": [0.3, 0.3, 0.3]},
                                    {"particle": CRIT, "count": 16, "anchor": "target", "offset": [0, 1.0, 0],
                                     "spread": [0.3, 0.4, 0.3], "speed": 0.3},
                                    {"particle": POOF, "count": 8, "anchor": "target", "offset": [0, 1.0, 0],
                                     "spread": [0.2, 0.3, 0.2], "speed": 0.06}]}],
        },
        {   # Ceifa: trava quase um segundo com a pedra de amolar; 240° à frente; atrás dele é seguro
            "anim": "reap", "weight": 3, "min_range": 1.2, "max_range": 2.6, "length_ticks": AT(REAP_LEN),
            "cooldown_ticks": 24, "turn_speed": 25,
            "sound": sfx("reap_warn", 1.1),
            "sounds": [dict(sfx("reap_air", 1.1), tick=AT(REAP_HIT) - 2)],            # o ar toca sempre; carne e armadura só no acerto
            "effects": blade_glints(m, "reap", 0.2, REAP_FREEZE - 0.05)
                       + blade_trail(m, "reap", REAP_FREEZE + 0.02, REAP_HIT + 0.06, n=5)
                       + blade_trail(m, "reap", REAP_FREEZE + 0.04, REAP_HIT + 0.06, n=4, bones=("blade_4",),
                                     particle=SWEEP, count=1, spread=0.0, speed=0.0)
                       + stubble(m, "reap", REAP_FREEZE + 0.03, REAP_HIT + 0.08),
            "hits": [{"tick": AT(REAP_HIT), "damage": 1.3, "reach": 1.8, "arc": 240, "knockback": 0.8, "lift": 0.2,
                      "aoe": True, "lock_ticks": 6, "sound": sfx("reap_hit", 1.2),
                      "particles": sweep_fx(0.0)}],
        },
        {   # Passada da foice: fecha a distância de quem fugiu da Ceifa; golpe de cima
            "anim": "hook", "weight": 2, "min_range": 3.5, "max_range": 7.0, "length_ticks": AT(HOOK_LEN),
            "cooldown_ticks": 30, "turn_speed": 25,
            "sound": sfx("hook_warn", 1.0),
            "effects": [{"tick": AT(0.12), "particle": VEIL_HOT, "count": 4, "anchor": "mob",
                         "offset": point_at(m, "hook", 0.3, "head", (1.5, 3.4, -4.5)), "spread": [0.05, 0.05, 0.05]},
                        {"tick": AT(HOOK_GO), "particle": CLOD, "count": 16, "anchor": "mob", "offset": [0, 0.1, -0.3],
                         "spread": [0.4, 0.05, 0.3], "speed": 0.12},
                        {"tick": AT(HOOK_HIT), "particle": CLOD, "count": 24, "anchor": "mob",
                         "offset": tip("hook", HOOK_HIT), "spread": [0.3, 0.1, 0.3], "speed": 0.2},
                        {"tick": AT(HOOK_HIT), "particle": SMALL_GUST, "count": 2, "anchor": "mob",
                         "offset": tip("hook", HOOK_HIT), "spread": [0.2, 0.1, 0.2]}]
                       + blade_trail(m, "hook", HOOK_HIT - 0.06, HOOK_HIT, n=4),
            "lunges": [{"tick": AT(HOOK_GO), "forward": 1.15, "aim": True}],
            "hits": [{"tick": AT(HOOK_HIT), "damage": 1.0, "reach": 2.2, "arc": 70, "knockback": 0.3, "lock_ticks": 2,
                      "sound": sfx("hook_hit", 1.1),
                      "particles": [{"particle": CRIT, "count": 16, "anchor": "target", "offset": [0, 1.0, 0],
                                     "spread": [0.3, 0.4, 0.3], "speed": 0.3},
                                    {"particle": SWEEP, "count": 1, "anchor": "target", "offset": [0, 1.0, 0]}]}],
        },
        {   # Fase 2: ceifa de ida e de volta; a volta pega quem foi para trás
            "anim": "reap_double", "weight": 3, "min_range": 1.2, "max_range": 2.6, "length_ticks": AT(REAP2_LEN),
            "cooldown_ticks": 24, "turn_speed": 25,
            "sound": sfx("reap2_warn", 1.1),
            "sounds": [dict(sfx("reap_air", 1.0), tick=AT(REAP2_HITS[0]) - 2), dict(sfx("reap_air_back", 1.2), tick=AT(REAP2_HITS[1]) - 2)],
            "effects": blade_glints(m, "reap_double", 0.15, REAP2_HITS[0] - 0.1, every=0.2)
                       + blade_trail(m, "reap_double", REAP2_HITS[0] - 0.08, REAP2_HITS[0] + 0.05, n=5)
                       + blade_trail(m, "reap_double", REAP2_HITS[1] - 0.08, REAP2_HITS[1] + 0.05, n=5)
                       + stubble(m, "reap_double", REAP2_HITS[0] - 0.06, REAP2_HITS[0] + 0.06)
                       + stubble(m, "reap_double", REAP2_HITS[1] - 0.06, REAP2_HITS[1] + 0.06),
            # o 1º corte quase não empurra (knockback 0,05 < 0,2 corta pela metade o empurrão de 0,4 do dano vanilla)
            # e o passo mirado entre os cortes fecha o que sobrou: o 2º corte pega quem levou o 1º
            "lunges": [{"tick": AT(REAP2_STEP), "forward": 0.7, "aim": True}],
            "hits": [{"tick": AT(REAP2_HITS[0]), "damage": 1.1, "reach": 1.8, "arc": 240, "knockback": 0.05,
                      "aoe": True, "lock_ticks": 4, "sound": sfx("reap_hit", 1.0),
                      "particles": sweep_fx(-0.6)},
                     {"tick": AT(REAP2_HITS[1]), "damage": 1.1, "reach": 2.1, "arc": 360, "knockback": 0.8,
                      "aoe": True, "sound": sfx("reap_back", 1.3),
                      "particles": sweep_fx(0.6)}],
        },
        {   # Fase 2: a Roda, de ida e de volta, em volta de si (abre a fase)
            "anim": "whirl", "weight": 2, "min_range": 0.0, "max_range": 1.4, "length_ticks": AT(WHIRL_LEN),
            "cooldown_ticks": 30, "turn_speed": 25,
            "sound": sfx("whirl_warn", 1.0),
            "sounds": [dict(sfx("whirl_air", 1.0 + 0.1 * i), tick=AT(h) - 2) for i, h in enumerate(WHIRL_HITS)],
            "effects": [{"tick": AT(h), "particle": HAY, "count": 30, "anchor": "ground", "shape": "ring",
                         "radius": 2.2, "offset": [0, 0.2, 0], "spread": [0.1, 0.1, 0.1], "speed": 0.2}
                        for h in WHIRL_HITS]
                       + [{"tick": AT(h), "particle": SMALL_GUST, "count": 6, "anchor": "ground", "shape": "ring",
                           "radius": 2.0, "offset": [0, 0.8, 0], "spread": [0.1, 0.2, 0.1]} for h in WHIRL_HITS],
            # 1º giro segura (knockback 0,05: metade do empurrão vanilla), avança girando e o 2º arremessa
            "lunges": [{"tick": AT(WHIRL_HITS[0]) + 3, "forward": 0.6, "aim": True}],
            "hits": [{"tick": AT(h), "damage": 0.9, "reach": 2.0, "arc": 360,
                      **({"knockback": 0.05} if i == 0 else {"knockback": 0.9, "lift": 0.2}),
                      "aoe": True, "sound": sfx("whirl_hit", 1.0 + 0.1 * i),
                      "particles": [{"particle": SWEEP, "count": 8, "anchor": "mob", "shape": "ring", "radius": 2.0,
                                     "offset": [0, 0.9, 0], "spread": [0.1, 0.2, 0.1]},
                                    {"particle": VEIL, "count": 24, "anchor": "mob", "shape": "ring", "radius": 2.4,
                                     "offset": [0, 1.0, 0], "spread": [0.1, 0.3, 0.1], "speed": 0.05}]}
                     for i, h in enumerate(WHIRL_HITS)],
        },
    ]
    stake_tip = tip("stake", STAKE_HIT)
    stake_tip[1] = 0.1
    abilities = [
        {   # Estaca: o círculo em Véu marca o chão, ele crava a foice e fica preso puxando (a janela grande)
            "type": "ground_slam", "anim": "stake", "windup_ticks": AT(STAKE_HIT), "anim_ticks": AT(STAKE_LEN),
            "cooldown_seconds": 12, "radius": 3.5, "damage": 18, "knockback": 1.2, "trigger_range": 3.0,
            "edge_color": [0.31, 0.69, 0.70], "fill_color": [0.16, 0.44, 0.50],
            "sound": sfx("stake_warn", 1.2, 0.0),
            "hit_sound": sfx("stake_hit", 1.8),
            "hit_sounds": [sfx("stake_dust", 1.2), sfx("stake_clods", 1.3), sfx("stake_iron", 1.0)],
            "hit_particles": [
                {"particle": PLUME, "count": 60, "anchor": "ground", "shape": "disc", "radius": 3.3,
                 "offset": [0, 0.15, 0], "spread": [0.1, 0.4, 0.1], "speed": 0.15},
                {"particle": VEIL, "count": 40, "anchor": "ground", "shape": "ring", "radius": 3.5,
                 "offset": [0, 0.2, 0], "spread": [0.05, 0.3, 0.05], "speed": 0.05},
                {"particle": CLOD, "count": 40, "anchor": "ground", "shape": "ring", "radius": 2.0,
                 "offset": [0, 0.2, 0], "spread": [0.2, 0.2, 0.2], "speed": 0.25},
                {"particle": CLOD, "count": 30, "anchor": "mob", "offset": stake_tip, "spread": [0.3, 0.2, 0.3],
                 "speed": 0.3},
                {"particle": EXPLOSION, "count": 1, "anchor": "mob", "offset": stake_tip},
                {"particle": GUST_RING, "count": 1, "anchor": "mob", "offset": [0, 0.3, 0]},
            ],
        },
    ]
    return {
        "name": name, "level": 6, "behavior": "melee", "scale": 1.0,
        "texture": f"oldstories:textures/entity/{ident}.png",
        "size": "large", "health": 210, "damage": 14, "defense": 12, "resistance": 8, "speed": 0.24, "follow_range": 24, "xp": 120,
        "coins_min": 8, "coins_max": 18,
        "drops": [{"item": "minecraft:wheat", "chance": 0.6, "min": 1, "max": 3},
                  {"item": "oldstories:metal_scrap", "chance": 0.4, "min": 1, "max": 2},
                  {"item": "oldstories:veil_dust", "chance": 0.2, "min": 1, "max": 1},
                  {"one_of": ["oldstories:iron_war_axe", "oldstories:iron_greatsword", "oldstories:iron_spear"], "chance": 0.15, "min": 1, "max": 1}],
        "sounds": {"ambient": sfx("ambient", 0.6, 0.05), "ambient_interval_ticks": 260,
                   "hurt": sfx("hurt", 0.9, 0.05), "death": sfx("death", 1.2)},
        "abilities": abilities,
        "model": {
            "geo": f"oldstories:{ident}", "width": 0.9, "height": 2.7, "hurt_ticks": TICKS(HURT_LEN),
            "attacks": attacks,
            "phases": {
                "health_fraction": 0.5, "transition_anim": "break", "transition_ticks": AT(BREAK_LEN),
                "texture": f"oldstories:textures/entity/{ident}_bare.png",
                "locked_attacks": ["reap_double", "whirl"], "retired_attacks": ["reap"], "opener": "whirl",
                "cooldown_mul": 0.7,
                "start_sounds": [sfx("break_creak", 1.4, 0.0), sfx("break_pulse", 1.6, 0.0)],
                "burst_tick": AT(BREAK_BURST),
                "burst_sounds": [sfx("break_straw", 1.8), sfx("break_metal", 1.8),
                                 sfx("break_wood", 1.0), sfx("break_release", 1.4)],
                "burst_particles": [
                    {"particle": HAY, "count": 90, "anchor": "mob", "offset": [0, 1.5, 0], "spread": [0.7, 0.8, 0.7],
                     "speed": 0.35},
                    {"particle": VEIL_HOT, "count": 30, "anchor": "mob", "offset": [0, 1.8, 0],
                     "spread": [0.3, 0.3, 0.3], "speed": 0.25},
                    {"particle": POOF, "count": 12, "anchor": "mob", "offset": [0, 1.4, 0], "spread": [0.6, 0.6, 0.6],
                     "speed": 0.05},
                ],
                "push_radius": 4.0, "push_strength": 1.2,
            },
            "dormant": {"wake_range": 7, "wake_on_damage": True, "wake_anim": "wake", "wake_ticks": TICKS(WAKE_LEN),
                        "rest_ticks": 160, "rest_anim": "recover", "rest_anim_ticks": TICKS(RECOVER_LEN),
                        "leash_range": 32, "regen_per_second": 0.05,
                        # o rangido longo de metal e o farfalhar da palha no começo; estalos quando a cabeça sobe e
                        # quando cada braço cai da cruz
                        "wake_sounds": [sfx("wake", 1.2, 0.0), sfx("wake_straw", 1.0)],
                        "wake_timed_sounds": [{"tick": AT(WAKE_HEAD), "sound": sfx("wake_snap", 1.1)}]
                                             + [{"tick": AT(t), "sound": sfx("wake_arm", 1.1)}
                                                for t in WAKE_ARMS],
                        "wake_particles": [{"particle": HAY, "count": 20, "anchor": "mob", "offset": [0, 1.6, 0],
                                            "spread": [0.9, 0.4, 0.4], "speed": 0.05, "tick": AT(t)}
                                           for t in WAKE_ARMS]
                                          + [{"particle": VEIL_HOT, "count": 5, "anchor": "mob",
                                              "offset": point_at(m, "wake", WAKE_HEAD + 0.1, "head", (1.5, 3.4, -4.5)),
                                              "spread": [0.04, 0.04, 0.04], "tick": AT(WAKE_HEAD)}]},
            # a palha vai caindo aos poucos (até dormindo: espantalho velho)
            "ambient": [{"particle": HAY, "count": 1, "anchor": "mob", "offset": [0, 1.3, 0],
                         "spread": [0.4, 0.4, 0.4], "speed": 0.0, "every_ticks": 37}],
        },
        "movement": {"stroll": 0.7, "chase": 1.2, "return_home": 1.2},
        "spacing": {"after": ["kick"], "chance": 1.0, "distance": 2.2, "min_ticks": 10, "max_ticks": 30,
                    "speed": 1.1, "next": "reap", "needs_next": True},
    }


# ======================================================================================== build

def build(ident="stubble_reaper", name=MOB_NAME):
    m = Model(ident, texture=256, nature="construto", k=2, color="free", body="biped", head="head")
    m.glow_keys = set()
    build_geometry(m)
    m.waive = {
        "focal_point": "foco duplo de propósito (ficha): a fenda do olho na cabeça é o primário e o núcleo no peito o "
                       "secundário; o aviso conta o núcleo, que fica fora da caixa da cabeça",
    }
    paint(m)
    bare_variant(m)
    m.tex_variants = [("bare", lambda: PHASE.__setitem__("bare", True))]
    m.tex_base_setup = lambda: PHASE.__setitem__("bare", False)
    halos(m)
    animate(m)
    m.gait("walk")
    m.gait("run")
    m.mob_json = mob_json(m, ident, name)
    m.fx_lag = LAG                                   # prévia das partículas: tick do JSON = tempo da animação + LAG
    first, left = zfight.resolve_poses(m, zfight.sample_poses(m, per_anim=6), cap=0.6)
    m.notes.append(f"z-fighting: {first} pares separados por inflate; sobraram {left}")
    m.preview = {"view": (35, 14), "size": (320, 360), "scale": 4.2, "center": (0, 23, 0)}
    return m
