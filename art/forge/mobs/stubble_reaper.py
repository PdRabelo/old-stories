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
                        ramp_color, mix, shade, tint, lab_of, to_rgb, FK, rot3, strands)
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
    m.box("chest", "collar", (-4.0, CH + 8.0, -1.5), (4.0, CH + 9.0, 1.5), "bronze")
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
    m.box("chest", "yoke", (-12.0, YK, -1.0), (12.0, YK + 1.5, 0.5), "wood")
    m.box("chest", "yoke_lash", (-1.5, YK - 0.5, -1.5), (1.5, YK + 2.0, 1.0), "rope")
    for sn, sg in SIDES:
        sbox(m, "chest", f"yoke_lash_{sn}", sg, 4.5, 5.5, YK - 0.5, YK + 2.0, -1.5, 1.0, "rope")
        sbox(m, "chest", f"yoke_end_{sn}", sg, 11.5, 12.5, YK - 0.5, YK + 2.0, -1.5, 1.0, "wood")
        # manga vazia pendurada na ponta da cruz (o braço de verdade sai pelo rasgo do lado)
        b = m.bone(f"sleeve_{sn}", "chest", (sg * 9.25, YK, -0.25))
        sbox(m, b, f"sleeve_{sn}", sg, 7.5, 11.0, YK - 6.5, YK + 0.5, -1.75, 1.25, "sleeve")
        tuft(m, b, f"cuff_{sn}a", (sg * 9.0, YK - 6.0, -0.5), (sg * 0.25, -1.0, -0.2), 3.0, 2.0)
        tuft(m, b, f"cuff_{sn}b", (sg * 10.0, YK - 6.0, 0.25), (sg * 0.45, -1.0, 0.3), 2.5, 1.5)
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
        sbox(m, f"arm_{s}", f"shoulder_ball_{s}", sg, 3.25, 5.25, SH - 1.0, SH + 1.0, -1.25, 0.75, "bronze")
        sbox(m, f"arm_{s}", f"shoulder_cap_{s}", sg, 3.0, 5.5, SH + 0.5, SH + 1.5, -1.5, 1.0, "bronze_plate")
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

    yb = -math.floor(G[1] * 2) / 2 + 0.5                 # pé do cabo, rente ao chão
    st = yb + 36.0                                       # topo do cabo
    bx("snath", (-0.5, yb, -0.5), (0.5, st, 0.5), "wood")
    bx("snath_foot", (-0.75, yb - 0.5, -0.75), (0.75, yb + 1.0, 0.75), "bronze")
    for i, y in enumerate((-3.5, 2.0, st - 2.0)):
        bx(f"snath_ring{i}", (-0.75, y, -0.75), (0.75, y + 1.0, 0.75), "bronze")
    # manete (a pega do meio da foice), para a frente, acima do punho
    bx("nib", (-0.5, 9.0, -3.5), (0.5, 10.0, -0.5), "wood")
    bx("nib_ring", (-0.75, 8.75, -1.25), (0.75, 10.25, -0.25), "bronze")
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
        cuff = Y - (YK - 6.5) - 1.6 * noise3(X, Y * 0, Z, 1.5, seed=66)
        alpha = cuff > 0.0
        # dobras verticais
        fold = 0.5 + 0.5 * np.sin(c["px"] * 0.9 + noise3(X, Y, Z, 0.6, seed=67) * 2)
        col = shade(col, -0.10 * fold + 0.05)
        top = float(c["n"][1]) > 0.5
        bottom = float(c["n"][1]) < -0.5
        if bottom:
            alpha = np.zeros_like(alpha)                 # manga oca: por baixo não tem pano
            return P(col, alpha=alpha.astype(float))
        col = tint(col, DIRT, 0.35 * smoothstep(YK - 3.0, YK - 6.5, Y), light=0.3)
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


# ======================================================================================== animação (prévia da forma)

def perch(m):
    """Pose de espantalho: braços na cruz até o cotovelo (antebraços pendurados ao lado das mangas), cabeça caída de
    lado, pés juntos, a foice pendurada reta do punho direito. Só a palha e o saco se mexem (fase 4)."""
    a = m.anim("perch", 4.0, loop=True)
    R0 = {b: np.array(m.bones[b].rot) for b in ("arm_R", "forearm_R", "hand_R", "arm_L", "forearm_L")}
    a.key("arm_R", "rot", 0, (-R0["arm_R"][0], 0, 92 - R0["arm_R"][2]))
    a.key("forearm_R", "rot", 0, (-R0["forearm_R"][0], 0, -95 - R0["forearm_R"][2]))
    a.key("hand_R", "rot", 0, (-R0["hand_R"][0], 0, 0))
    a.key("arm_L", "rot", 0, (-R0["arm_L"][0], 0, -92 - R0["arm_L"][2]))
    a.key("forearm_L", "rot", 0, (-R0["forearm_L"][0], 0, 92))
    a.key("hand_L", "rot", 0, (0, 0, 0))
    a.key("head", "rot", 0, (-14, 0, 22))
    a.key("hat", "rot", 0, (0, 0, -8))
    a.key("scythe", "rot", 0, upright_scythe(m, a.sample(0.0), yaw=-20.0))
    return a


def upright_scythe(m, pose, yaw=0.0):
    """Valor de animação do osso `scythe` que deixa o cabo na vertical (com a lâmina virada `yaw` graus) numa pose
    qualquer do braço: inverte a rotação acumulada dos pais. pose: {(osso, canal): vetor}."""
    Rp = np.eye(3)
    for n in FK(m).chain("hand_R"):
        Rp = Rp @ rot3(np.add(m.bones[n].rot, pose.get((n, "rotation"), 0.0)))
    want = Rp.T @ rot3((0.0, yaw, 0.0))
    return tuple(np.subtract(euler_of(want), m.bones["scythe"].rot))


def animate(m):
    perch(m)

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
    halos(m)
    animate(m)
    first, left = zfight.resolve_poses(m, [{}], cap=0.6)
    m.notes.append(f"z-fighting: {first} pares separados por inflate; sobraram {left}")
    m.preview = {"view": (35, 14), "size": (320, 360), "scale": 4.2, "center": (0, 23, 0)}
    return m
