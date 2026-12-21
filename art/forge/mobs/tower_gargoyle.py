"""Gárgula de Torre (`tower_gargoyle`): guardiã de pedra de uma torre de casa nobre, construto.

Ficha: art/forge/fichas/tower_gargoyle.md. v2 (2026-11-27): refeita fina, em meio pixel de verdade (a v1 era
um blocão de caixas grossas). Magra e agachada, de músculo e osso: costelas, vértebras, braços longos com
dedos e garras articulados, perna digitígrada com jarrete e esporão, rabo longo, crânio alongado de predador
(focinho que afina, sobrancelha inclinada, presas finas), chifres compridos varridos para trás e asas de
morcego de pedra de envergadura grande (úmero, antebraço, quatro dedos e membrana recortada), dobradas como
uma gárgula de catedral: o braço da asa sobe e a mão desce atrás do corpo. A asa direita perdeu o dedo da
frente e a membrana está rasgada.

Ponto focal: o brasão rachado no peito (fenda de Chama) e os olhos de brasa em órbita funda. O resto é pedra.

Fase 3 (forma): só geometria e pintura. Animações e comportamento entram depois da aprovação da forma.

Convenções: +Y para cima, o mob olha para −Z, +X é o lado direito do mob. Tudo em meio pixel (k=2).
A geometria é autorada numa pose ereta (layout) e os ossos recebem a rotação de repouso que curva o corpo:
filhos são definidos no referencial NÃO rotacionado do pai.
"""
import math

import numpy as np

from forge.core import (Model, Paint, edge_ao, face_shade, grain, fbm3, noise3, worley3, smoothstep,
                        seam_distance, ramp_color, mix, shade, tint, lab_of, to_rgb, FK, eye, TAU, step_cycle, leg_ik,
                        follow_through)
from forge import zfight

MOB_NAME = "Gárgula de Torre"

# --------------------------------------------------------------------------- medidas (px de modelo)
KNEE, HOCK = 34.0, 36.0     # perna digitígrada: a coxa vai para a frente (joelho), a canela volta (jarrete)
LT, LS, FOOT_H = 5.0, 5.5, 1.5
HIP_Y = LT * math.cos(math.radians(KNEE)) + LS * math.cos(math.radians(HOCK)) + FOOT_H   # a sola toca y=0
SP = HIP_Y + 1.5            # pivô da coluna (base do abdômen)
CH = SP + 3.0               # pivô do peito
NK = CH + 6.0               # topo do peito / base do pescoço
HY = NK + 0.5               # pivô da cabeça
SH = CH + 5.0               # altura do ombro
SPINE_LEAN, CHEST_LEAN = -22.0, -16.0
NECK_TILT, HEAD_TILT = 30.0, 0.0

ARM_UP, ARM_FORE = 5.0, 6.0
FIST_CLEAR = 2.0            # altura da ponta dos dedos acima do chão, em repouso
WY = CH + 5.0               # altura da raiz da asa (referencial do peito)
WZ = 3.5                    # profundidade da raiz da asa
WX = 2.5                    # distância da raiz da asa à linha central
TOE_CURL = 6.0
WING_POSE = (30.0, 25.0, 32.0, 100.0)   # inclinação x, varrida y, subida z do osso da asa; dobra z do punho
SIDES = (("R", 1), ("L", -1))

POLY = {}                   # cubo da membrana -> polígono (x, z) absoluto no layout
SPARS = {}                  # cubo da membrana -> segmentos das varas (x1, z1, x2, z2)


def sbox(m, bone, name, sg, x0, x1, y0, y1, z0, z1, paint=None, **kw):
    """Caixa simétrica: x0..x1 são distâncias da linha central, do lado `sg`."""
    lo, hi = sorted((sg * x0, sg * x1))
    return m.box(bone, name, (lo, y0, z0), (hi, y1, z1), paint, **kw)


def claw_tip(m, names, paint="claw"):
    """A ponta de uma cadeia (taper_chain) vira garra: outra pintura no último segmento."""
    for c in m.cubes:
        if c.name == f"{names[-1]}:seg":
            c.paint = paint


def claw_hook(m, chain, lens=(1.5, 1.5, 1.0), curl=-32.0, dirz=0.0, base=1.0, paint="claw"):
    """Garra de verdade: gancho de 2 a 3 segmentos finos que continua a cadeia (dedo, dedo do pé) e se curva a
    cada segmento. Marfim com a base mais escura (ver o material `claw`). curl: dobra por segmento, em X do osso."""
    b = chain[-1]
    c = next(c for c in m.cubes if c.name == f"{b}:seg")
    cx, cz = (c.frm[0] + c.to[0]) / 2, (c.frm[2] + c.to[2]) / 2
    return m.taper_chain(b, f"{b}_hook", (cx, c.to[1], cz), (0.0, 1.0, dirz), list(lens), base, 0.5,
                         bend=(curl, 0, 0), paint=paint)


# ======================================================================================== geometria

def geometry(m, arm_extra=0.0, crest=True, chain=True, ribs=True, wing_scale=1.0, horn_break=False):
    """crest/chain/ribs: peças que a gárgula pequena (eave_gargoyle) não tem; wing_scale: tamanho das asas em proporção;
    horn_break: o chifre esquerdo quebrado. Os padrões reproduzem a Gárgula de Torre byte a byte."""
    fore = ARM_FORE + arm_extra
    m.bone("root", None, (0, 0, 0))
    m.bone("pelvis", "root", (0, HIP_Y, 0.5))
    m.box("pelvis", "pelvis", (-2.5, HIP_Y - 2.0, -2.0), (2.5, HIP_Y + 1.5, 3.0), "stone")
    m.box("pelvis", "sacrum", (-1.5, HIP_Y + 1.0, 3.0), (1.5, HIP_Y + 2.5, 4.0), "stone_lt")
    m.box("pelvis", "loin_front", (-1.5, HIP_Y - 4.0, -2.5), (1.5, HIP_Y - 0.5, -2.0), "stone_lt")
    m.box("pelvis", "loin_front2", (-1.0, HIP_Y - 5.5, -2.5), (1.0, HIP_Y - 4.0, -2.0), "stone_lt")
    for sg_name, sg in SIDES:
        sbox(m, "pelvis", f"hip_spike_{sg_name}", sg, 2.5, 3.5, HIP_Y - 0.5, HIP_Y + 1.5, -0.5, 1.0, "horn")
        sbox(m, "pelvis", f"loin_side_{sg_name}", sg, 2.5, 3.0, HIP_Y - 3.5, HIP_Y - 0.5, -1.0, 2.0, "stone_lt")
    # rabo longo e fino, de vértebras que afinam
    tail = m.taper_chain("pelvis", "tail", (0, HIP_Y - 0.5, 4.0), (0, 0.0, 1.0), [3.0, 3.0, 3.0, 2.5, 2.5, 2.0], 2.5, 0.5,
                         bend=(-12, 0, 0), paint="stone")

    # ---- tronco: peito estreito, caixa torácica de costelas finas, coluna com vértebras
    m.bone("spine", "pelvis", (0, SP, 0.5), (SPINE_LEAN, 0, 0))
    m.box("spine", "abdomen", (-1.5, SP, -1.0), (1.5, SP + 3.0, 2.0), "stone")
    m.box("spine", "abs_plate", (-1.0, SP + 0.5, -1.5), (1.0, SP + 2.5, -1.0), "stone_lt")
    for i in range(3 if ribs else 0):                                                 # vértebras da cintura
        m.box("spine", f"lumbar{i}", (-0.5, SP + 0.5 + i, 2.0), (0.5, SP + 1.5 + i, 2.5 + 0.5 * (i % 2)), "stone_lt")
    m.bone("chest", "spine", (0, CH, 0.5), (CHEST_LEAN, 0, 0))
    m.box("chest", "sternum", (-1.0, CH, -2.5), (1.0, CH + 6.0, -1.5), "stone_lt")
    m.box("chest", "thorax", (-2.5, CH, -1.5), (2.5, CH + 6.0, 2.5), "stone")
    for sg_name, sg in SIDES:
        for i in range(4 if ribs else 0):                   # costelas: peças finas que alargam e fecham em arco
            w = (1.5, 2.0, 2.0, 1.5)[i]
            y = CH + 0.5 + i * 1.25
            sbox(m, "chest", f"rib{i}_{sg_name}", sg, 2.0, 2.0 + w, y, y + 0.5, -2.0, 2.5, "stone_lt")
            sbox(m, "chest", f"rib{i}_{sg_name}f", sg, 1.5 + w, 2.5 + w, y, y + 0.5, -2.5, -1.0, "stone_lt")
        sbox(m, "chest", f"pec_{sg_name}", sg, 0.5, 3.5, CH + 3.5, CH + 5.5, -3.0, -2.0, "stone_lt")
        sbox(m, "chest", f"scapula_{sg_name}", sg, 1.0, 4.5, CH + 3.0, CH + 6.5, 2.5, 3.0, "stone_lt",
             pivot=(sg * 2.75, CH + 4.75, 2.75), rot=(0, 0, sg * 12))
        sbox(m, "chest", f"clavicle_{sg_name}", sg, 0.5, 5.0, CH + 5.5, CH + 6.5, -1.5, 0.0, "stone_lt")
    for i in range(6 if ribs else 0):                                                 # cumeeira de vértebras com espinhos
        m.box("chest", f"vertebra{i}", (-0.5, CH + 0.5 + i, 2.5), (0.5, CH + 1.5 + i, 3.0 + 0.5 * (i % 3)), "stone_lt")

    # ---- brasão (ponto focal): placa pendurada no peito, escudo de pedra clara com uma fenda de brasa
    if crest:
        m.bone("crest", "chest", (0, CH + 5.5, -3.0))     # preso no alto; hang() o deixa na vertical (medalhão)
        for i, (hw, y0, y1) in enumerate(((3.0, 3.5, 5.0), (2.5, 2.5, 3.5), (1.5, 1.5, 2.5), (0.5, 1.0, 1.5))):
            m.box("crest", f"shield{i}", (-hw, CH + y0, -3.5), (hw, CH + y1, -3.0), "shield")
        for i, (x0, y0, y1) in enumerate(((-0.5, 3.5, 5.0), (0.0, 2.5, 3.5), (-0.5, 1.5, 2.5))):
            m.box("crest", f"ember{i}", (x0, CH + y0, -4.0), (x0 + 1.0, CH + y1, -3.5), "ember")

    # ---- pescoço e cabeça (o maior investimento de detalhe)
    m.bone("neck", "chest", (0, NK, -1.0), (NECK_TILT, 0, 0))
    m.box("neck", "neck", (-1.5, NK - 0.5, -2.0), (1.5, NK + 2.5, 0.5), "stone")
    for sg_name, sg in SIDES:
        sbox(m, "neck", f"tendon_{sg_name}", sg, 1.0, 1.5, NK - 0.5, NK + 2.0, -2.5, -1.5, "stone_lt")
        sbox(m, "neck", f"collar_{sg_name}", sg, 1.5, 3.0, NK - 1.0, NK, -1.5, 0.5, "stone_lt")
    m.bone("head", "neck", (0, HY, -1.0), (HEAD_TILT, 0, 0))
    # crânio largo (6 px) e curto: testa alta, maçãs salientes, focinho curto em cunha que NÃO é um disco de porco
    m.box("head", "cranium_front", (-3.0, HY + 2.5, -3.0), (3.0, HY + 5.5, -0.5), "stone_lt")
    m.box("head", "cranium_back", (-2.5, HY + 2.0, -0.5), (2.5, HY + 5.0, 1.5), "stone_lt")
    m.box("head", "cranium_cap", (-1.5, HY + 5.0, -0.5), (1.5, HY + 5.5, 1.0), "stone_lt")
    m.box("head", "occiput", (-2.0, HY + 1.5, 1.5), (2.0, HY + 4.5, 2.5), "stone")
    m.box("head", "crest_ridge", (-0.5, HY + 5.5, -2.0), (0.5, HY + 6.5, 2.0), "stone_lt")
    m.box("head", "face_low", (-2.5, HY + 0.5, -3.5), (2.5, HY + 2.5, -0.5), "stone_lt")
    m.box("head", "muzzle1", (-2.0, HY + 0.5, -4.5), (2.0, HY + 3.0, -3.0), "stone_lt")
    m.box("head", "muzzle2", (-1.5, HY + 0.5, -5.5), (1.5, HY + 2.5, -4.5), "stone_lt")
    # ponte do nariz: cunha afiada que desce da testa e termina num nariz curto e arrebitado
    m.box("head", "nose_bridge", (-0.5, HY + 3.0, -5.0), (0.5, HY + 4.5, -3.0), "stone_lt",
          pivot=(0, HY + 4.0, -3.0), rot=(-22, 0, 0))
    m.box("head", "nose_tip", (-0.5, HY + 2.5, -6.0), (0.5, HY + 3.0, -5.0), "stone_lt")
    for sg_name, sg in SIDES:
        s = sg_name
        # sobrancelha pesada e inclinada para dentro, com uma segunda aba por cima: cara de poucos amigos
        sbox(m, "head", f"brow_{s}", sg, 0.5, 3.5, HY + 4.5, HY + 5.5, -4.0, -2.5, "stone_lt",
             pivot=(sg * 2.0, HY + 5.0, -3.25), rot=(0, 0, sg * 20))
        sbox(m, "head", f"brow2_{s}", sg, 1.5, 3.5, HY + 5.5, HY + 6.0, -3.5, -1.5, "stone_lt",
             pivot=(sg * 2.5, HY + 5.75, -2.5), rot=(0, 0, sg * 24))
        sbox(m, "head", f"socket_{s}", sg, 1.0, 2.5, HY + 3.0, HY + 4.0, -3.5, -3.0, "socket",
             pivot=(sg * 1.75, HY + 3.5, -3.25), rot=(0, 0, sg * -14))
        # maçãs do rosto que abrem para fora e para trás, mais um espinho de bochecha
        sbox(m, "head", f"cheekbone_{s}", sg, 2.5, 4.0, HY + 1.5, HY + 3.0, -3.5, 0.0, "stone_lt",
             pivot=(sg * 3.0, HY + 2.25, -1.75), rot=(0, sg * 10, sg * -12))
        sbox(m, "head", f"cheek_spike_{s}", sg, 2.5, 3.5, HY + 0.5, HY + 1.5, 0.0, 3.5, "horn",
             pivot=(sg * 3.0, HY + 1.0, 0.0), rot=(8, sg * 8, 0))
        # narinas: fendas inclinadas nas laterais da ponte (não dois furos redondos de frente)
        sbox(m, "head", f"nostril_{s}", sg, 0.5, 1.0, HY + 1.75, HY + 2.75, -5.5, -5.0, "socket",
             pivot=(sg * 0.75, HY + 2.25, -5.25), rot=(0, 0, sg * 22))
        # lábio de cima arreganhado: aba fina que sobe e mostra as presas
        sbox(m, "head", f"lip_{s}", sg, 0.75, 2.25, HY + 2.0, HY + 2.5, -5.0, -3.0, "stone_lt",
             pivot=(sg * 1.5, HY + 2.25, -4.0), rot=(0, 0, sg * 16))
        sbox(m, "head", f"fang_up_{s}", sg, 1.0, 1.5, HY - 1.0, HY + 0.5, -5.0, -4.5, "tooth")
        for j, z in enumerate((-4.0, -2.5)):                # dentes de cima, finos
            sbox(m, "head", f"tooth_up_{s}{j}", sg, 1.5, 2.0, HY - 0.0, HY + 0.5, z, z + 0.5, "tooth")
        # orelhas de morcego grandes, varridas para trás
        m.bone(f"ear_{s}", "head", (sg * 2.5, HY + 4.0, 1.0), (0, -sg * 22, sg * 24))
        lo, hi = sorted((sg * 2.5, sg * 8.5))
        m.card(f"ear_{s}", f"ear_card_{s}", (lo, HY + 3.5, 1.0), (hi, HY + 9.5, 1.0), "ear_card")
        # chifres longos varridos para trás, afinando até a ponta
        broken_horn = horn_break and s == "L"           # quebrou na terceira vértebra: toco rombudo
        horn = m.taper_chain("head", f"horn_{s}", (sg * 2.0, HY + 5.0, 0.0), (sg * 0.40, 0.30, 0.86),
                             [2.5, 2.5, 1.5] if broken_horn else [2.5, 2.5, 2.5, 2.0, 2.0, 1.5], 1.5,
                             1.0 if broken_horn else 0.5, bend=(-8, 0, 0), paint="horn")
    # mandíbula forte e quadrada, com o queixo à frente do focinho (prognatismo) e presas finas para cima
    m.bone("jaw", "head", (0, HY + 0.5, -0.5), (-12, 0, 0))
    m.box("jaw", "chin", (-1.5, HY - 1.5, -6.0), (1.5, HY - 0.5, -4.0), "stone")
    m.box("jaw", "jaw_back", (-2.0, HY - 1.0, -2.0), (2.0, HY + 0.5, 0.5), "stone")
    for sg_name, sg in SIDES:
        sbox(m, "jaw", f"ramus_{sg_name}", sg, 1.0, 2.5, HY - 1.0, HY + 0.0, -5.0, -1.5, "stone")
        sbox(m, "jaw", f"canine_{sg_name}", sg, 1.5, 2.0, HY + 0.0, HY + 2.5, -5.0, -4.5, "tooth")
        for j, z in enumerate((-3.5, -2.5, -1.5)):
            sbox(m, "jaw", f"tooth_lo_{sg_name}{j}", sg, 1.5, 2.0, HY + 0.0, HY + 0.5 + 0.5 * (j == 1), z, z + 0.5, "tooth")

    # ---- braços longos e finos, mão de três dedos e polegar; hang() os deixa na vertical apesar da curva do tronco
    for sg_name, sg in SIDES:
        s = sg_name
        m.bone(f"shoulder_{s}", "chest", (sg * 4.5, SH, 0))
        sbox(m, f"shoulder_{s}", f"pauldron_{s}", sg, 3.5, 6.5, SH - 0.5, SH + 1.5, -2.0, 2.0, "stone_lt")
        sbox(m, f"shoulder_{s}", f"pauldron2_{s}", sg, 4.0, 6.0, SH - 1.5, SH - 0.5, -1.5, 1.5, "stone_lt")
        sbox(m, f"shoulder_{s}", f"pauldron_spike_{s}", sg, 5.0, 5.5, SH + 1.5, SH + 4.0, -0.5, 0.0, "horn")
        m.bone(f"arm_{s}", f"shoulder_{s}", (sg * 5.0, SH - 0.5, 0))
        sbox(m, f"arm_{s}", f"arm_up_{s}", sg, 4.0, 6.0, SH - 3.5, SH - 0.5, -1.5, 1.0, "stone")
        sbox(m, f"arm_{s}", f"arm_lo_{s}", sg, 4.25, 5.75, SH - 0.5 - ARM_UP, SH - 3.5, -1.0, 0.5, "stone")
        elbow = SH - 0.5 - ARM_UP
        m.bone(f"forearm_{s}", f"arm_{s}", (sg * 5.0, elbow, 0))
        sbox(m, f"forearm_{s}", f"fore_up_{s}", sg, 4.0, 6.0, elbow - 2.5, elbow, -1.5, 1.0, "stone")
        if fore > 2.5:                                      # com 2.5 px o trecho fino não tem volume
            sbox(m, f"forearm_{s}", f"fore_lo_{s}", sg, 4.25, 5.75, elbow - fore, elbow - 2.5, -1.0, 0.5, "stone")
        sbox(m, f"forearm_{s}", f"elbow_spike_{s}", sg, 4.5, 5.5, elbow - 0.5, elbow + 0.5, 1.0, 3.0, "horn")
        wrist = elbow - fore
        m.bone(f"hand_{s}", f"forearm_{s}", (sg * 5.0, wrist, 0))
        sbox(m, f"hand_{s}", f"palm_{s}", sg, 3.75, 6.25, wrist - 1.5, wrist, -1.5, 0.5, "stone_lt")
        for j, fx in enumerate((4.25, 5.0, 5.75)):          # três dedos que curvam para frente
            names = m.taper_chain(f"hand_{s}", f"dig_{s}{j}", (sg * fx, wrist - 1.5 + 0.12 * j, -1.0),
                                  (sg * 0.05, -1.0, (-0.38, -0.34, -0.46)[j]),
                                  [2.0, 2.0], 1.5, 1.0, bend=(-14, 0, 0), paint="stone_lt")
            claw_hook(m, names, lens=(2.5, 2.0, 1.5), curl=-38.0)
        thumb = m.taper_chain(f"hand_{s}", f"thumb_{s}", (sg * 3.75, wrist - 0.5, -0.5), (sg * -0.4, -0.8, -0.6),
                              [1.5, 1.5], 1.5, 1.0, bend=(-12, 0, 0), paint="stone_lt")
        claw_hook(m, thumb, lens=(2.0, 1.5), curl=-38.0)
    # argola de ferro no pulso esquerdo (o que sobrou da corrente do portão) e dois elos pendurados
    wrist = SH - 0.5 - ARM_UP - fore
    if chain:
        sbox(m, "forearm_L", "wrist_ring", -1, 3.75, 6.25, wrist + 0.5, wrist + 1.5, -1.5, 1.0, "iron")
    for i in range(2 if chain else 0):
        m.bone(f"chain_{i + 1}", "forearm_L" if i == 0 else "chain_1", (-6.0, wrist + 0.5 - 1.5 * i, 0.0))
        m.box(f"chain_{i + 1}", f"link_{i + 1}", (-6.5, wrist - 1.0 - 1.5 * i, -0.5), (-5.5, wrist + 0.5 - 1.5 * i, 0.5), "iron")

    # ---- pernas digitígradas finas: coxa de dois volumes, canela fina, jarrete com esporão, pé de três dedos
    for sg_name, sg in SIDES:
        s = sg_name
        ankle = HIP_Y - LT - LS
        m.bone(f"thigh_{s}", "pelvis", (sg * 2.75, HIP_Y, 0.5), (KNEE, 0, 0))
        sbox(m, f"thigh_{s}", f"thigh_up_{s}", sg, 1.5, 4.5, HIP_Y - 3.0, HIP_Y + 0.5, -2.0, 2.5, "stone")
        sbox(m, f"thigh_{s}", f"thigh_lo_{s}", sg, 2.0, 4.0, HIP_Y - LT, HIP_Y - 3.0, -1.5, 1.5, "stone")
        sbox(m, f"thigh_{s}", f"knee_spike_{s}", sg, 2.5, 3.5, HIP_Y - LT - 0.5, HIP_Y - LT + 1.0, -3.0, -1.5, "horn")
        m.bone(f"shin_{s}", f"thigh_{s}", (sg * 3.25, HIP_Y - LT, 0.5), (-(KNEE + HOCK), 0, 0))
        sbox(m, f"shin_{s}", f"shin_up_{s}", sg, 2.5, 4.0, ankle + 3.0, HIP_Y - LT, -1.0, 1.5, "stone")
        sbox(m, f"shin_{s}", f"shin_lo_{s}", sg, 2.75, 3.75, ankle, ankle + 3.0, -0.5, 1.0, "stone")
        sbox(m, f"shin_{s}", f"hock_spur_{s}", sg, 3.0, 3.5, ankle + 0.5, ankle + 3.0, 1.0, 3.0, "horn",
             pivot=(sg * 3.25, ankle + 1.0, 1.5), rot=(-25, 0, 0))
        m.bone(f"foot_{s}", f"shin_{s}", (sg * 3.25, ankle, 0.5), (HOCK, 0, 0))
        sbox(m, f"foot_{s}", f"metatarsus_{s}", sg, 2.5, 4.0, ankle - FOOT_H, ankle + 0.5, -2.5, 0.5, "stone")
        for j, fx in enumerate((2.75, 3.25, 3.75)):          # dedos compridos, deitados no chão
            names = m.taper_chain(f"foot_{s}", f"toe_{s}{j}", (sg * fx, ankle - FOOT_H + 0.95, -2.0),
                                  (sg * (j - 1) * 0.18, 0.0, -1.0), [2.5, 2.0], 1.5, 1.0, bend=(0, 0, 0),
                                  paint="stone_lt")
            claw_hook(m, names, lens=(2.0, 2.0, 1.5), curl=TOE_CURL)
        back = m.taper_chain(f"foot_{s}", f"hallux_{s}", (sg * 3.25, ankle - FOOT_H + 0.95, 0.5), (0, -0.1, 1.0),
                             [1.5], 1.5, 1.0, paint="stone_lt")
        claw_hook(m, back, lens=(2.0, 1.5), curl=TOE_CURL)

    # ---- asas de morcego de pedra. Layout aberto no plano XZ (x para fora, z para trás); o osso `wing` sobe
    # para fora e o osso `hand` (punho) dobra os dedos para baixo, atrás do corpo: asa dobrada de gárgula.
    def wp(sg, x, z):
        return (sg * (WX + x), WZ + z)

    for sg_name, sg in SIDES:
        s = sg_name
        broken = s == "R"
        ws = wing_scale
        sc = lambda p: (p[0] * ws, p[1] * ws)
        S, E, Wr, Q, B = (sc(p) for p in ((0.0, 0.0), (6.0, 1.0), (13.0, -1.5), (9.0, 9.0), (0.5, 11.0)))
        T = [sc(p) for p in ((27.0, 0.5), (25.0, 8.5), (18.5, 14.5), (11.5, 15.5))]   # pontas dos dedos, do da frente ao de trás
        if broken:
            T = [sc((17.5, -0.5))] + T[1:]                               # o dedo da frente quebrou perto do punho
        m.bone(f"wing_{s}", "chest", (sg * WX, WY, WZ), (WING_POSE[0], -sg * WING_POSE[1], sg * WING_POSE[2]))
        m.bone(f"wrist_{s}", f"wing_{s}", (sg * (WX + Wr[0]), WY, WZ + Wr[1]), (0.0, 0.0, -sg * WING_POSE[3]))

        def seg(a, b):
            return (*wp(sg, *a), *wp(sg, *b))

        def chain(parent, name, a, b, n, base, tip, paint="spar"):
            d = np.array([sg * (b[0] - a[0]), 0.0, b[1] - a[1]])
            L = float(np.linalg.norm(d))
            sx, sz = wp(sg, *a)
            names = m.taper_chain(parent, name, (sx, WY, sz), tuple(d / L), [L / n] * n, base, tip, paint=paint)
            return names

        chain(f"wing_{s}", f"humerus_{s}", S, E, 2, 2.0, 1.5)
        chain(f"wing_{s}", f"radius_{s}", E, Wr, 2, 1.5, 1.0)
        for i, tip in enumerate(T):
            if broken and i == 0:
                chain(f"wrist_{s}", f"finger{i}_{s}", Wr, tip, 2, 1.5, 1.0)
                sx, sz = wp(sg, *tip)
                lo, hi = sorted((sg * (WX + tip[0] - 0.5), sg * (WX + tip[0] + 1.0)))
                m.box(f"wrist_{s}", f"finger{i}_{s}_stump", (lo, WY - 0.5, sz - 0.5), (hi, WY + 0.5, sz + 1.0), "spar")
                continue
            names = chain(f"wrist_{s}", f"finger{i}_{s}", Wr, tip, 2, 1.5, 1.0)
            claw_hook(m, names, lens=(2.0, 1.5, 1.0) if i == 0 else (1.5, 1.0), curl=-36.0, dirz=0.0)
        # garra do polegar no punho: o gancho grande da asa, apontando para frente e para cima
        sx, sz = wp(sg, *Wr)
        m.taper_chain(f"wrist_{s}", f"thumbclaw_{s}", (sx, WY, sz), (sg * 0.15, 0.55, -0.82), [2.5, 2.0, 1.5], 1.5, 0.5,
                      bend=(-26, 0, 0), paint="claw")

        # membrana do braço: S, E, punho, Q, B (presa ao osso `wing`); membrana da mão: punho, pontas, Q (osso `wrist`)
        arm_poly = [S, E, Wr, Q, B]
        hand_poly = [Wr]
        scal = []
        for i, tip in enumerate(T):
            if broken and i == 0:
                hand_poly += [tip, sc((16.5, 2.5)), sc((19.5, 4.0))]
                continue
            hand_poly.append(tip)
            if i + 1 < len(T):
                nx = T[i + 1]
                mid = ((tip[0] + nx[0]) / 2, (tip[1] + nx[1]) / 2)
                pull = 0.34
                hand_poly.append((mid[0] + (Wr[0] - mid[0]) * pull, mid[1] + (Wr[1] - mid[1]) * pull))
        hand_poly.append(Q)
        for bone, poly, nm in ((f"wing_{s}", arm_poly, f"mem_arm_{s}"), (f"wrist_{s}", hand_poly, f"mem_hand_{s}")):
            pts = [wp(sg, *p) for p in poly]
            xs, zs = [p[0] for p in pts], [p[1] for p in pts]
            x0, x1 = math.floor(min(xs) * 2) / 2, math.ceil(max(xs) * 2) / 2
            z0, z1 = math.floor(min(zs) * 2) / 2, math.ceil(max(zs) * 2) / 2
            m.card(bone, nm, (x0, WY - 0.25, z0), (x1, WY - 0.25, z1), "membrane")
            POLY[nm] = pts
            segs = [seg(S, E), seg(E, Wr), seg(Wr, Q)] if bone.startswith("wing") else \
                [seg(Wr, t) for i, t in enumerate(T)]
            SPARS[nm] = segs

    m.preview = {"view": (35, 14), "size": (320, 320), "scale": 5.0, "center": (0, 14, 0)}


# ======================================================================================== pintura

PALE = lab_of((176, 176, 180))           # veio claro de mineral
WARM = lab_of((150, 142, 132))           # placas de calcário, mais quentes
MOSS = lab_of((98, 108, 84))             # líquen apagado
SOOT = lab_of((56, 52, 54))              # fuligem


# Variantes de textura (eave_gargoyle sorteia uma por nascimento): os materiais leem isto na hora de pintar. O padrão
# reproduz a Gárgula de Torre byte a byte.
VARIANT = dict(seed=0, moss=1.0, crack=1.0, crack_add=0.0, soot=1.0, soot_add=0.0, warm=1.0, tear=False)


def _ao(c, strength=0.20, width=0.75):
    return 1.6 * edge_ao(c, strength / 1.6, width) + face_shade(c, 0.05, -0.05)


def stone_lab(c, base=0.50, moss=1.0, crack=1.0, plates=0.06):
    """Pedra de cantaria: placas (Worley) de tom próprio, algumas quentes, veios claros, fuligem suave embaixo,
    líquen só em manchas esparsas sobre faces para cima, rachaduras finas e raras, AO multiplicativo."""
    wx, wy, wz = c["wx"], c["wy"], c["wz"]
    V = VARIANT
    f1, f2, cid = worley3(wx, wy, wz, 0.34, seed=3 + V["seed"])
    n = fbm3(wx, wy, wz, 0.45, 3, seed=4 + V["seed"])
    v = base + 0.10 * (n - 0.5) + plates * (cid - 0.5) + grain(c, 6, 0.015)
    col = ramp_color(c, "pedra", np.clip(v, 0, 1))
    col = tint(col, WARM, 0.42 * V["warm"] * smoothstep(0.50, 0.85, cid))
    streak = noise3(wx, wy * 0.25, wz, (1.4, 0.16, 1.4), seed=8)
    col = tint(col, PALE, 0.16 * smoothstep(0.62, 0.82, streak))
    dirt = smoothstep(0.45, 0.8, fbm3(wx, wy, wz, 0.5, 2, seed=10)) * (1 - smoothstep(0.0, 14.0, wy))
    col = tint(col, SOOT, 0.22 * V["soot"] * dirt)
    up = max(float(c["n"][1]), 0.0)
    mo = fbm3(wx, wy, wz, 0.22, 3, seed=9) + 0.30 * up - 0.12
    col = tint(col, MOSS, 0.50 * smoothstep(0.60, 0.76, mo) * moss * V["moss"])
    d = seam_distance(c, f2 - f1)
    cr = (d < 0.45) & (noise3(wx, wy, wz, 0.30, seed=12) > 0.60)
    return shade(col, -0.26 * cr * crack * V["crack"] + _ao(c))


def _inside(X, Z, pts):
    """Ponto no polígono (par-ímpar), vetorizado."""
    out = np.zeros(X.shape, bool)
    n = len(pts)
    for i in range(n):
        x1, z1 = pts[i]
        x2, z2 = pts[(i + 1) % n]
        cond = (z1 > Z) != (z2 > Z)
        xint = (x2 - x1) * (Z - z1) / (z2 - z1 + 1e-12) + x1
        out ^= cond & (X < xint)
    return out


def _dist_seg(X, Z, a, b):
    ax, az, bx, bz = a[0], a[1], b[0], b[1]
    dx, dz = bx - ax, bz - az
    t = np.clip(((X - ax) * dx + (Z - az) * dz) / (dx * dx + dz * dz + 1e-12), 0, 1)
    return np.hypot(X - (ax + t * dx), Z - (az + t * dz))


IVORY_PREFIX = ("rib", "sternum", "vertebra", "lumbar", "clavicle", "scapula", "abs_plate")
WINGBONE_PREFIX = ("spar", "humerus", "radius", "finger", "stump")
SAND_PREFIX = ("pauldron", "loin", "hip_belt", "pec", "collar", "haunch", "knee", "elbow_pad", "chest_slab", "chest_back")
HEAD_PREFIX = ("cranium", "crest_ridge", "face", "muzzle", "nose", "bridge", "snout", "brow", "cheekbone", "nape", "occiput")


def assign_zones(m):
    """Cada peça vira de uma família de valor, para o olho separar as partes: ARDÓSIA escura nos membros, tronco e rabo
    (o miolo), AREIA quente nas placas e armadura, CALCÁRIO claro na cabeça e MARFIM nos ossos (costelas, varas da asa).
    Materiais de detalhe (chifre, garra, dente, ferro, olho, brasão) ficam como estão."""
    for c in m.cubes:
        if c.paint not in ("stone", "stone_lt", "spar"):
            continue
        n = c.name.split(":")[0]
        if n.startswith(WINGBONE_PREFIX):
            c.paint = "wingbone"
        elif n.startswith(IVORY_PREFIX):
            c.paint = "ivory"
        elif n.startswith(HEAD_PREFIX):
            c.paint = "limestone"
        elif n.startswith(SAND_PREFIX):
            c.paint = "sand"
        else:
            c.paint = "slate"


def calm_lab(c, ramp, base, plates=0.045, moss=0.0, streak=0.10, crack=0.0, ao=0.10, seed=0):
    """Pedra calma e legível: grandes manchas de valor (não grão), uma placa ou outra de tom próprio, luz de cima e
    sombra embaixo bem marcadas, sombra de borda leve (borda forte vira "cubinhos"), quase sem rachadura."""
    V = VARIANT
    seed = seed + V["seed"]
    moss = moss * V["moss"]
    crack = crack + V["crack_add"]
    wx, wy, wz = c["wx"], c["wy"], c["wz"]
    f1, f2, cid = worley3(wx, wy, wz, 0.22, seed=3 + seed)
    n = fbm3(wx, wy, wz, 0.28, 2, seed=4 + seed)
    v = base + 0.08 * (n - 0.5) + plates * (cid - 0.5) + grain(c, 6 + seed, 0.008)
    up = float(c["n"][1])
    v = v + 0.07 * max(up, 0.0) - 0.07 * max(-up, 0.0)
    col = ramp_color(c, ramp, np.clip(v, 0, 1))
    col = tint(col, PALE, streak * smoothstep(0.60, 0.82, noise3(wx, wy * 0.25, wz, (1.2, 0.14, 1.2), seed=8 + seed)))
    if V["soot_add"]:
        col = tint(col, SOOT, V["soot_add"] * smoothstep(0.45, 0.8, fbm3(wx, wy, wz, 0.5, 2, seed=10 + seed))
                   * (1 - smoothstep(0.0, 14.0, wy)))
    if moss:
        mo = fbm3(wx, wy, wz, 0.20, 3, seed=9 + seed) + 0.30 * max(up, 0.0) - 0.14
        col = tint(col, MOSS, 0.55 * smoothstep(0.62, 0.78, mo) * moss)
    if crack:
        d = seam_distance(c, f2 - f1)
        col = shade(col, -0.18 * crack * ((d < 0.4) & (noise3(wx, wy, wz, 0.28, seed=12 + seed) > 0.66)))
    return shade(col, 1.6 * edge_ao(c, ao / 1.6, 0.6))


def paint(m):
    m.ramp("slate", "ferro", chroma=0.80, light=-0.06)         # miolo: ardósia fria, mais escura que o resto
    m.ramp("sand", "pergaminho", chroma=0.50, light=-0.23)     # placas: arenito quente e fosco
    m.ramp("limestone", "pergaminho", chroma=0.32, light=-0.13)  # cabeça: calcário claro e frio
    m.ramp("ivory", "pergaminho", chroma=0.60, light=-0.02)    # ossos: marfim
    m.ramp("pedra", "ferro", chroma=0.55, light=0.02)
    m.ramp("corno", "ferro", chroma=0.45, light=-0.20)
    m.ramp("ferro_vel", "ferro", chroma=0.9, light=-0.16)
    m.ramp("brasa", "chama", chroma=1.0, light=0.0)
    m.ramp("dente", "pergaminho", chroma=0.45, light=-0.10)
    fm = m.face_material
    EYES = eye_centres(m)

    def P(col, **kw):
        return Paint(rgb=to_rgb(col), **kw)

    @fm("slate")
    def _(c):
        return P(calm_lab(c, "slate", 0.44, seed=1))

    @fm("sand")
    def _(c):
        return P(calm_lab(c, "sand", 0.62, moss=0.7, seed=2))

    @fm("limestone")
    def _(c):
        return P(calm_lab(c, "limestone", 0.70, moss=0.5, crack=0.5, ao=0.13, seed=3))

    @fm("ivory")
    def _(c):
        return P(calm_lab(c, "ivory", 0.68, plates=0.03, streak=0.05, ao=0.09, seed=4))

    @fm("wingbone")
    def _(c):
        return P(calm_lab(c, "limestone", 0.56, plates=0.03, streak=0.06, moss=0.3, ao=0.08, seed=5))

    @fm("stone")
    def _(c):
        return P(stone_lab(c, 0.52))

    @fm("stone_lt")
    def _(c):
        return P(stone_lab(c, 0.62, moss=0.9))

    @fm("spar")
    def _(c):
        return P(stone_lab(c, 0.66, moss=0.5, plates=0.04))

    @fm("horn")
    def _(c):
        t = c["fy"]
        groove = noise3(c["X"], c["Y"], c["Z"], (3.0, 0.3, 3.0), seed=21)
        col = ramp_color(c, "corno", np.clip(0.40 + 0.30 * t + 0.10 * (groove - 0.5) + grain(c, 22, 0.02), 0, 1))
        col = tint(col, SOOT, 0.25 * (1 - t))
        return P(shade(col, _ao(c, 0.2, 0.5)))

    @fm("claw")
    def _(c):
        # garra de marfim escuro: base fuliginosa, ponta clara
        t = np.clip(c["fy"], 0, 1)
        col = ramp_color(c, "dente", np.clip(0.38 + 0.42 * t + grain(c, 31, 0.03), 0, 1))
        col = tint(col, SOOT, 0.45 * (1 - t) ** 1.5)
        return P(shade(col, _ao(c, 0.2, 0.4)))

    @fm("tooth")
    def _(c):
        col = ramp_color(c, "dente", 0.62 + 0.28 * c["fy"] + grain(c, 41, 0.02))
        col = tint(col, SOOT, 0.25 * (1 - c["fy"]))
        return P(shade(col, _ao(c, 0.2, 0.4)))

    @fm("iron")
    def _(c):
        n = fbm3(c["wx"], c["wy"], c["wz"], 0.7, 2, seed=51)
        col = ramp_color(c, "ferro_vel", np.clip(0.38 + 0.18 * (n - 0.5) + grain(c, 52, 0.03), 0, 1))
        rust = smoothstep(0.58, 0.74, fbm3(c["wx"], c["wy"], c["wz"], 0.9, 2, seed=53))
        col = tint(col, lab_of((92, 56, 38)), 0.45 * rust)
        return P(shade(col, _ao(c, 0.25, 0.5)))

    @fm("socket")
    def _(c):
        out = [Paint(rgb=to_rgb(shade(ramp_color(c, "corno", 0.04), -0.1)))]
        for s in "RL":
            out.append(eye(c, EYES[s], radius=1.4, depth=0.9, pupil=0.75, color="n",
                           around=ramp_color(c, "corno", 0.30)))
        return out

    @fm("shield")
    def _(c):
        # borda clara e campo interno escuro: a fenda de brasa aparece contra o campo
        rim = np.clip(1.0 - (c["edge"] - 1.0) / 1.5, 0.0, 1.0)
        front = abs(float(c["n"][2])) > 0.5
        base = 0.64 + 0.36 * rim if front else 0.72
        col = stone_lab(c, base, moss=0.2, crack=1.2, plates=0.04)
        edge = np.exp(-(c["edge"] / max(c["k"], 1)) * 1.2)
        gild = smoothstep(0.55, 0.78, noise3(c["wx"], c["wy"], c["wz"], 1.4, seed=61)) * edge
        col = tint(col, lab_of((214, 168, 84)), 0.55 * gild)
        return P(col)

    @fm("ember")
    def _(c):
        edge = np.clip(c["edge"] / 1.5, 0, 1)
        col = mix(ramp_color(c, "brasa", 0.55), ramp_color(c, "brasa", 1.0), edge)
        hot = smoothstep(0.55, 1.0, c["fy"])
        col = mix(col, lab_of((255, 238, 190)), 0.5 * hot * edge)
        return P(col, glow=True)

    @fm("ear_card")
    def _(c):
        a, b = c["fx"], c["fy"]
        sg = 1.0 if c["cube"].name.endswith("_R") else -1.0
        u = a if sg > 0 else 1 - a                       # 0 na raiz (junto à cabeça), 1 na ponta
        width = np.clip(1.0 - 0.95 * b ** 1.3, 0.02, 1.0)
        alpha = np.abs(u - 0.15 - 0.2 * b) < 0.5 * width * 0.9
        if VARIANT["tear"] and sg < 0:                    # orelha esquerda rasgada: um dente cortado na borda de fora
            alpha = alpha & ~((u > 0.38) & (b > 0.42) & (b < 0.62))
        col = stone_lab(c, 0.46 + 0.12 * b, moss=0.3)
        rib = smoothstep(0.15, 0.0, np.abs(u - 0.15 - 0.2 * b))
        col = tint(col, PALE, 0.18 * rib)
        return Paint(rgb=to_rgb(col), alpha=alpha.astype(float))

    @fm("membrane")
    def _(c):
        name = c["cube"].name
        pts = POLY[name]
        X, Z = c["wx"], c["wz"]
        # a carta fica no plano horizontal do layout; as coordenadas locais (X, Z) são as do polígono
        X, Z = c["X"], c["Z"]
        inside = _inside(X, Z, pts)
        d_edge = np.full(X.shape, 99.0)
        for i in range(len(pts)):
            d_edge = np.minimum(d_edge, _dist_seg(X, Z, pts[i], pts[(i + 1) % len(pts)]))
        tear = noise3(X, Z * 0.7, np.zeros_like(X), 1.1, seed=83)
        alpha = inside & (d_edge > 0.65 * np.clip(tear - 0.28, 0, 1) * 2.0)
        d_spar = np.full(X.shape, 99.0)
        for a, b in zip(SPARS[name], SPARS[name][1:] + SPARS[name][:1]):
            pass
        for sgm in SPARS[name]:
            d_spar = np.minimum(d_spar, _dist_seg(X, Z, (sgm[0], sgm[1]), (sgm[2], sgm[3])))
        rib = smoothstep(1.4, 0.3, d_spar)
        wx, wy, wz = c["wx"], c["wy"], c["wz"]
        col = calm_lab(c, "slate", 0.30 + 0.05 * rib, plates=0.03, ao=0.05, seed=7)
        col = tint(col, lab_of((176, 170, 150)), 0.30 * rib)
        # nervuras finas entre as varas: veios radiais mais escuros
        vein = smoothstep(0.80, 1.0, 0.5 + 0.5 * np.sin(d_spar * 2.6 + noise3(X, Z, 0 * X, 0.6, seed=85) * 3.0))
        col = shade(col, -0.10 * vein * (1 - rib))
        return Paint(rgb=to_rgb(col), alpha=alpha.astype(float))


def eye_centres(m):
    """Posição de cada olho no mundo (pose de repouso): meio da face externa da órbita, meio pixel para dentro."""
    fk = FK(m)
    M = fk.mat(fk.chain("head"), {})
    out = {}
    for s in "RL":
        c = next(c for c in m.cubes if c.name == f"socket_{s}")
        p = np.array([(c.frm[0] + c.to[0]) / 2, (c.frm[1] + c.to[1]) / 2, c.frm[2] + 0.5, 1.0])
        out[s] = (M @ p)[:3]
    return out


# ======================================================================================== luz

def halos(m):
    """Luz de verdade desenhada pelo jogo (HaloLayer): o brasão no peito e os dois olhos. A pedra não brilha."""
    EMBER, HOT = (240, 130, 50), (255, 226, 160)
    m.halo("crest", offset=(0, -2.0, -1.5), radius=8, color=EMBER, alpha=0.20, pulse=0.25, period=2.6, toward_camera=3)
    m.halo("crest", offset=(0, -2.0, -1.5), radius=4.0, color=EMBER, alpha=0.42, pulse=0.20, period=2.6, toward_camera=3)
    m.halo("crest", offset=(0, -2.0, -1.5), radius=1.8, color=HOT, alpha=0.60, pulse=0.15, period=2.6, toward_camera=3)
    for sg in (1, -1):
        m.halo("head", offset=(sg * 1.75, 3.5, -3.8), radius=2.0, color=EMBER, alpha=0.50, pulse=0.15, period=2.6,
               toward_camera=1)


# ======================================================================================== animação
# Tempos de impacto: UMA constante por golpe, usada na animação, no tick do JSON (segundos x 20) e no
# windup_ticks das habilidades. Nunca dois números independentes.
TICKS = lambda sec: int(round(sec * 20))
# patada dupla: autorada a 0,40/0,70/1,10 s e tocada CLAW_SPEED vezes mais curta (armação de 5 ticks)
CLAW_AUTH = (0.40, 0.70, 1.10)
CLAW_SPEED = 0.625
CLAW_H1, CLAW_H2, CLAW_LEN = (t * CLAW_SPEED for t in CLAW_AUTH)
SWOOP_LUNGE, SWOOP_H, SWOOP_LEN = 0.50, 0.70, 1.20   # rasante: arma até a investida, golpe no meio do mergulho
BUFFET_H, BUFFET_LEN = 0.65, 1.30                  # varrida de asa
FALL_H, FALL_LEN = 1.60, 2.50                      # queda de torre (ground_slam): sobe 0-0,7, paira até 1,2, mergulha até 1,6
ROAR_H, ROAR_LEN = 0.80, 1.50                      # grito (war_cry)
WAKE_LEN, REST_LEN, HURT_LEN = 2.0, 2.0, 0.5


class Retimed:
    """Proxy de uma animação que escala os tempos das chaves: a animação é escrita num tempo (o autorado) e
    tocada em outro. As camadas procedurais (`add`) e `track` ficam no tempo real."""

    def __init__(self, a, scale):
        self._a, self._s = a, scale

    def key(self, bones, ch, t, vec, ease=None):
        return self._a.key(bones, ch, round(t * self._s, 4), vec, ease)

    def keys(self, bones, ch, frames, ease=None):
        return self._a.keys(bones, ch, {round(t * self._s, 4): v for t, v in frames.items()}, ease)

    def __getattr__(self, name):
        return getattr(self._a, name)

WALK = dict(L=1.1, stride=18.0, lift=3.0, stance=0.62)      # px por ciclo (1,1 bloco)
RUN = dict(L=0.6, stride=28.0, lift=4.5, stance=0.40)       # px por ciclo (1,75 bloco)

SG = {"R": 1, "L": -1}
TAIL = [f"tail_{i}" for i in range(1, 7)]


def leg(s):
    return [f"thigh_{s}", f"shin_{s}", f"foot_{s}"]


def arm(s):
    return [f"arm_{s}", f"forearm_{s}", f"hand_{s}"]


def fingers(s):
    """Todos os ossos dos dedos da mão `s` (3 dedos e polegar, cada um em 2 segmentos)."""
    return [f"dig_{s}{j}_{i}" for j in range(3) for i in (1, 2)] + [f"thumb_{s}_{i}" for i in (1, 2)]


def plant(a, feet=True, hands=True, w=None):
    """Pés e mãos presos ao chão onde estão em repouso (IK), mesmo com a pelve se mexendo. `w(t)` em 0..1 solta o
    prendimento (no ar, por exemplo): com 0 valem os ângulos das chaves."""
    w = w or (lambda t: 1.0)
    legs = []
    for s in "RL":
        if feet:
            legs.append(dict(chain=leg(s), target=lambda t, w=w: (np.zeros(3), 0.0, w(t))))
        if hands:
            legs.append(dict(chain=arm(s), target=lambda t, w=w: (np.zeros(3), None, w(t))))
    leg_ik(a, legs)


def wing_pose(lift=0.0, fold=0.0, pitch=0.0, sweep=0.0):
    """Deltas da asa em relação ao repouso: lift sobe o braço (z), fold dobra mais a mão para baixo (negativo abre),
    pitch inclina (x), sweep varre para trás (y). -> (rot do osso wing, rot do osso wrist), por lado."""
    out = {}
    for s, sg in SG.items():
        out[s] = ((pitch, -sg * sweep, sg * lift), (0.0, 0.0, -sg * fold))
    return out


WING_OPEN = dict(lift=22.0, fold=-72.0, pitch=-25.0, sweep=-8.0)
WING_FOLD = dict(lift=-14.0, fold=16.0, pitch=4.0, sweep=6.0)


def wing_keys(a, frames):
    """frames: {t: (pose_dict, ease)}; cada pose é um dict de wing_pose()."""
    for t, (pose, ease) in frames.items():
        wp_ = wing_pose(**pose)
        for s in "RL":
            a.key(f"wing_{s}", "rot", t, wp_[s][0], ease)
            a.key(f"wrist_{s}", "rot", t, wp_[s][1], ease)


def wing_layer(a, lift_fn=None, fold_fn=None, pitch_fn=None, sweep_fn=None, phase=0.0):
    """Camada procedural nas asas (bater, tremer)."""
    for s, sg in SG.items():
        ph = 0.0 if s == "R" else phase
        a.add(f"wing_{s}", "rot", lambda t, sg=sg, ph=ph: (
            pitch_fn(t + ph) if pitch_fn else 0.0, -sg * (sweep_fn(t + ph) if sweep_fn else 0.0),
            sg * (lift_fn(t + ph) if lift_fn else 0.0)))
        a.add(f"wrist_{s}", "rot", lambda t, sg=sg, ph=ph: (0.0, 0.0, -sg * (fold_fn(t + ph) if fold_fn else 0.0)))


def tail_sway(a, L, amp=5.0, lag=0.6, droop=0.0):
    for i, b in enumerate(TAIL):
        a.add(b, "rot", lambda t, i=i: (0.6 * amp * math.sin(TAU * t / L - i * lag + 1.0) + droop, amp * math.sin(TAU * t / L - i * lag), 0.0))


def tail_follow(a, driver, stiffness=38, damping=5, gain=1.0):
    follow_through(a, TAIL, driver, stiffness=stiffness, damping=damping, gain=gain, lag=0.05, axis=(1, 0.5, 0))


# ---- voo: a gárgula é uma voadora (model.flight). Camada de voo somada às animações de ar: asas abertas batendo,
# pernas encolhidas, rabo caído. `weight(t)` (0..1) liga e desliga a camada (decolar no wake, pousar no recover).
OPEN_BASE = dict(lift=16.0, fold=-46.0, pitch=-10.0)
# pernas no voo: penduradas para trás, garras apontando para baixo (medido com FK: coxa negativa = para trás,
# pé negativo = dedos para baixo; pernas varridas para trás, garras penduradas a ~45°). A versão anterior (coxa +22, pé +14) deixava as pernas à frente e o pé chato,
# como se estivesse em pé no ar.
TUCK = dict(thigh=-50.0, shin=25.0, foot=-20.0)


def fly_layer(a, L, flaps=2, amp=1.0, lean=0.0, weight=None, bob=1.0, amp_fn=None):
    wt = weight or (lambda t: 1.0)
    af = amp_fn or (lambda t: 1.0)
    w = lambda t, k=1, p=0.0: math.sin(TAU * k * t / L + p)
    fl = lambda t: af(t) * amp * w(t, flaps, 0.0)
    wing_layer(a, lift_fn=lambda t: wt(t) * (OPEN_BASE["lift"] + 13.0 * fl(t)),
               fold_fn=lambda t: wt(t) * (OPEN_BASE["fold"] - 12.0 * fl(t)),
               pitch_fn=lambda t: wt(t) * (OPEN_BASE["pitch"] + 6.0 * af(t) * amp * w(t, flaps, 1.0)))
    a.add("pelvis", "pos", lambda t: (0, wt(t) * 1.3 * bob * af(t) * w(t, flaps, -0.8), 0))
    if lean:
        a.add("pelvis", "rot", lambda t: (wt(t) * lean, 0, 0))
    for s_ in "RL":
        a.add(f"thigh_{s_}", "rot", lambda t: (wt(t) * TUCK["thigh"], 0, 0))
        a.add(f"shin_{s_}", "rot", lambda t: (wt(t) * TUCK["shin"], 0, 0))
        a.add(f"foot_{s_}", "rot", lambda t: (wt(t) * TUCK["foot"], 0, 0))
    a.add("tail_1", "rot", lambda t: (wt(t) * -10.0, 0, 0))


# ---- a pose de estátua do poleiro (deltas sobre o repouso); `perch`, `wake` e `recover` partem dela ou chegam nela
PERCH = dict(pelvis_pos=(0.0, -4.2, 0.8), spine=(-16.0, 0, 0), chest=(-10.0, 0, 0), neck=(10.0, 0, 0), jaw=(12.0, 0, 0),
             wing=dict(lift=-22.0, fold=28.0, pitch=6.0, sweep=8.0), tail1=(0, 30.0, 0), ears=-14.0)


def perch_pose(a, t, ease="inout", extra=None):
    """Chave da pose de estátua no tempo t (soma `extra`, um dict de overrides, quando dado)."""
    P = dict(PERCH)
    P.update(extra or {})
    a.key("pelvis", "pos", t, P["pelvis_pos"], ease)
    a.key("spine", "rot", t, P["spine"], ease)
    a.key("chest", "rot", t, P["chest"], ease)
    a.key("neck", "rot", t, P["neck"], ease)
    a.key("jaw", "rot", t, P["jaw"], ease)
    a.key("tail_1", "rot", t, P["tail1"], ease)
    for s, sg in SG.items():
        a.key(f"ear_{s}", "rot", t, (0, 0, sg * P["ears"]), ease)
    wing_keys(a, {t: (P["wing"], ease)})


def zero_pose(a, t, ease="inout", **over):
    perch_pose(a, t, ease, dict(pelvis_pos=(0, 0, 0), spine=(0, 0, 0), chest=(0, 0, 0), neck=(0, 0, 0), jaw=(0, 0, 0),
                                wing=dict(lift=0, fold=0, pitch=0, sweep=0), tail1=(0, 0, 0), ears=0.0, **over))


def animate(m):
    perch(m)
    wake(m)
    recover(m)
    idle(m)
    walk(m)
    claw(m)
    buffet(m)
    swoop(m)
    tower_fall(m)
    roar(m)
    hurt(m)


PERCH_ARMS = {}          # juntas dos braços na pose de estátua (resolvidas pelo IK do `perch`); o wake/recover partem delas


def perch(m):
    """Estátua no poleiro: agachada, asas fechadas, boca fechada. Quase nada se mexe (um respiro de poeira)."""
    L = 4.0
    a = m.anim("perch", L, loop=True)
    perch_pose(a, 0.0, None)
    a.add("chest", "scale", lambda t: (0.004 * math.sin(TAU * t / L), 0.006 * math.sin(TAU * t / L), 0.004 * math.sin(TAU * t / L)))
    a.add("head", "rot", lambda t: (0.4 * math.sin(TAU * t / L + 0.5), 0, 0))
    plant(a)
    # guarda as juntas dos braços que o IK achou: no wake/recover o IK parte delas e não vira para o lado errado
    baked = a.baked()
    for s_ in "RL":
        for b in arm(s_):
            PERCH_ARMS[b] = np.array(baked[(b, "rotation")][0][1], float)


def wake(m):
    """Despertar (WAKE_LEN): treme, a boca abre, o corpo sobe do poleiro e as asas estalam abertas num rugido;
    termina em pé, no repouso, para emendar no idle."""
    L = WAKE_LEN
    a = m.anim("wake", L)
    perch_pose(a, 0.0, None)
    perch_pose(a, 0.30, "inout", dict(jaw=(-4.0, 0, 0), neck=(2.0, 0, 0)))
    a.keys("head", "rot", {0: (0, 0, 0), 0.30: ((-3, 9, 2), "inout"), 0.62: ((-6, -7, 0), "inout"), 1.0: ((-6, 0, 0), "inout"),
                           1.6: ((0, 0, 0), "inout"), L: ((0, 0, 0), "inout")})
    a.keys("pelvis", "pos", {0.55: ((0.0, -1.6, 0.4), "inout"), 1.0: ((0.0, 1.4, -0.6), "out"), 1.3: ((0.0, 1.2, -0.6), "inout"),
                             1.65: ((0.0, 0.4, 0), "inout"), L: ((0, 0, 0), "inout")})
    a.keys("spine", "rot", {0.55: ((-5.0, 0, 0), "inout"), 1.0: ((8.0, 0, 0), "out"), 1.3: ((7.0, 0, 0), "inout"),
                            1.65: ((1.0, 0, 0), "inout"), L: ((0, 0, 0), "inout")})
    a.keys("chest", "rot", {0.55: ((-3.0, 0, 0), "inout"), 1.0: ((8.0, 0, 0), "out"), 1.3: ((7.0, 0, 0), "inout"),
                            1.65: ((1.0, 0, 0), "inout"), L: ((0, 0, 0), "inout")})
    a.keys("neck", "rot", {0.55: ((-2.0, 0, 0), "inout"), 1.0: ((-18.0, 0, 0), "out"), 1.3: ((-16.0, 0, 0), "inout"),
                           1.65: ((-3.0, 0, 0), "inout"), L: ((0, 0, 0), "inout")})
    a.keys("jaw", "rot", {0.62: ((-12.0, 0, 0), "inout"), 1.0: ((-34.0, 0, 0), "out"), 1.3: ((-30.0, 0, 0), "inout"),
                          1.65: ((-4.0, 0, 0), "inout"), L: ((0, 0, 0), "inout")})
    a.keys("tail_1", "rot", {0.55: ((0, 14.0, 0), "inout"), 1.0: ((0, 0, 0), "out"), L: ((0, 0, 0), "inout")})
    wing_keys(a, {0.55: (dict(lift=-6.0, fold=8.0, pitch=2.0, sweep=2.0), "inout"),
                  0.95: (dict(lift=-2.0, fold=2.0, pitch=0.0, sweep=0.0), "in"),
                  1.05: (WING_OPEN, "snap"),
                  1.35: (dict(WING_OPEN, lift=26.0, fold=-76.0), "inout"),
                  1.7: (dict(lift=4.0, fold=-8.0, pitch=-4.0, sweep=0.0), "inout"),
                  L: (dict(lift=0, fold=0, pitch=0, sweep=0), "settle")})
    for s, sg in SG.items():
        a.keys(f"ear_{s}", "rot", {0.62: ((0, 0, sg * -4.0), "inout"), 1.0: ((0, 0, sg * 10.0), "out"), 1.7: ((0, 0, 0), "inout"), L: ((0, 0, 0), "inout")})
    for b, v in PERCH_ARMS.items():
        a.keys(b, "rot", {0: (tuple(v), "linear"), 0.34: (tuple(v), "inout"), 0.60: ((0, 0, 0), "inout"), L: ((0, 0, 0), "inout")})
    # tremor de pedra no começo e no grito
    shake = lambda t: 1.0 if (0.12 < t < 0.55) else (0.8 if 1.05 < t < 1.4 else 0.0)
    a.add("chest", "rot", lambda t: (0.7 * shake(t) * math.sin(TAU * 14 * t), 0.5 * shake(t) * math.sin(TAU * 11 * t + 1), 0))
    a.add("head", "rot", lambda t: (0.6 * shake(t) * math.sin(TAU * 13 * t + 2), 0.8 * shake(t) * math.sin(TAU * 9 * t), 0))
    # decola no fim: a camada de voo entra (asas abertas batendo, pernas penduradas) e o IK solta os pés
    take = lambda t: float(np.clip((t - 1.45) / 0.5, 0.0, 1.0))
    fly_layer(a, L, flaps=3, weight=take)
    plant(a, w=lambda t: 1.0 - take(t))


def recover(m):
    """Volta ao poleiro (REST_LEN): do repouso à pose de estátua: a cabeça baixa, as asas fecham, o corpo agacha."""
    L = REST_LEN
    a = m.anim("recover", L)
    zero_pose(a, 0.0, None)
    a.keys("head", "rot", {0: (0, 0, 0), 0.5: ((4, -6, 0), "inout"), 1.1: ((2, 4, 0), "inout"), L: ((0, 0, 0), "inout")})
    a.keys("jaw", "rot", {0: (0, 0, 0), 0.5: ((-8.0, 0, 0), "inout"), 1.2: ((4.0, 0, 0), "inout"), 1.6: ((PERCH["jaw"][0], 0, 0), "inout")})
    a.keys("pelvis", "pos", {0.55: ((0.0, 0.5, 0.0), "inout"), 1.2: ((0.0, -2.2, 0.4), "inout"), 1.6: (PERCH["pelvis_pos"], "inout")})
    a.keys("spine", "rot", {0.55: ((2.0, 0, 0), "inout"), 1.2: ((-8.0, 0, 0), "inout"), 1.6: (PERCH["spine"], "inout")})
    a.keys("chest", "rot", {0.55: ((1.0, 0, 0), "inout"), 1.2: ((-6.0, 0, 0), "inout"), 1.6: (PERCH["chest"], "inout")})
    a.keys("neck", "rot", {0.55: ((4.0, 0, 0), "inout"), 1.2: ((6.0, 0, 0), "inout"), 1.6: (PERCH["neck"], "inout")})
    a.keys("tail_1", "rot", {0.8: ((0, 12.0, 0), "inout"), 1.6: (PERCH["tail1"], "inout")})
    wing_keys(a, {0.55: (dict(lift=12.0, fold=-18.0, pitch=-6.0, sweep=0.0), "inout"),
                  1.15: (dict(lift=-4.0, fold=8.0, pitch=2.0, sweep=3.0), "inout"),
                  1.6: (PERCH["wing"], "inout")})
    for s, sg in SG.items():
        a.keys(f"ear_{s}", "rot", {0.5: ((0, 0, sg * 8.0), "inout"), 1.4: ((0, 0, sg * PERCH["ears"]), "inout")})
    for b, v in PERCH_ARMS.items():
        a.keys(b, "rot", {0: ((0, 0, 0), "linear"), 1.0: ((0, 0, 0), "inout"), 1.6: (tuple(v), "inout"), L: (tuple(v), "inout")})
    # as chaves ficam paradas na pose de estátua do 1,6 s ao fim; o IK mantém pés e mãos no chão
    a.key("pelvis", "pos", L, PERCH["pelvis_pos"], "inout")
    a.key("spine", "rot", L, PERCH["spine"], "inout")
    a.key("chest", "rot", L, PERCH["chest"], "inout")
    a.key("neck", "rot", L, PERCH["neck"], "inout")
    a.key("tail_1", "rot", L, PERCH["tail1"], "inout")
    a.key("jaw", "rot", L, PERCH["jaw"], "inout")
    wing_keys(a, {L: (PERCH["wing"], "inout")})
    for s, sg in SG.items():
        a.key(f"ear_{s}", "rot", L, (0, 0, sg * PERCH["ears"]), "inout")
    # chega voando: a camada de voo sai nos primeiros 0,8 s e o IK prende os pés na pedra
    land = lambda t: float(np.clip(1.0 - t / 0.8, 0.0, 1.0))
    fly_layer(a, L, flaps=2, weight=land)
    plant(a, w=lambda t: 1.0 - land(t))


def idle(m):
    """Pairo: o corpo balança no ar, as asas batem devagar, as pernas penduradas, a cabeça girando."""
    L = 2.4
    a = m.anim("idle", L, loop=True)
    w = lambda t, k=1, p=0.0: math.sin(TAU * k * t / L + p)
    a.add("pelvis", "pos", lambda t: (0.4 * w(t), 0.0, 0))
    a.add("pelvis", "rot", lambda t: (0, 2.0 * w(t, 1, 0.5), 1.0 * w(t)))
    a.add("spine", "rot", lambda t: (1.0 * w(t, 2, 0.3), 2.0 * w(t, 1, 1.0), 0))
    a.add("chest", "rot", lambda t: (1.0 * w(t, 2, 0.8), -2.0 * w(t, 1, 1.2), 0))
    a.add("chest", "scale", lambda t: (0.008 * w(t, 2), 0.012 * w(t, 2), 0.008 * w(t, 2)))
    a.add("neck", "rot", lambda t: (1.5 * w(t, 2, 0.4), 6.0 * w(t), 0))
    a.add("head", "rot", lambda t: (1.0 * w(t, 2, 1.0), 7.0 * w(t, 1, 0.3), 2.0 * w(t, 1, 1.5)))
    a.add("jaw", "rot", lambda t: (2.0 + 2.0 * w(t, 2, 0.9), 0, 0))
    for s, sg in SG.items():
        a.add(f"arm_{s}", "rot", lambda t, sg=sg: (1.5 * w(t, 2, 0.6), 0, sg * 1.2 * w(t)))
        a.add(f"ear_{s}", "rot", lambda t, sg=sg: (0, 0, sg * 3.0 * w(t, 2, 0.5 + sg)))
    fly_layer(a, L, flaps=2)
    tail_sway(a, L, amp=6.0, lag=0.55)
    a.add(fingers("R"), "rot", lambda t: (3.0 * w(t, 2, 0.2), 0, 0))
    a.add(fingers("L"), "rot", lambda t: (3.0 * w(t, 2, 1.2), 0, 0))


def walk(m):
    """Voo para a frente (locomoção): o corpo inclina, as asas batem fundo e rápido, as pernas e o rabo ficam para trás,
    a cabeça firme à frente. Tocada em qualquer velocidade de voo (sem marchas)."""
    L = 1.0
    a = m.anim("walk", L, loop=True)
    w = lambda t, k=1, p=0.0: math.sin(TAU * k * t / L + p)
    a.add("pelvis", "pos", lambda t: (0.3 * w(t, 1, 1.0), 0, 0))
    a.add("pelvis", "rot", lambda t: (0, 1.5 * w(t, 1, 0.5), 0.8 * w(t, 1, 1.0)))
    a.add("spine", "rot", lambda t: (-2.0 + 1.0 * w(t, 2, 0.3), 0, 0))
    a.add("chest", "rot", lambda t: (1.0 * w(t, 2, 0.8), 0, 0))
    a.add("neck", "rot", lambda t: (10.0 + 1.5 * w(t, 2, 0.4), 0, 0))
    a.add("head", "rot", lambda t: (4.0 + 1.0 * w(t, 2, 1.0), 2.0 * w(t, 1, 0.3), 0))
    a.add("jaw", "rot", lambda t: (-3.0 - 2.0 * w(t, 2, 0.9), 0, 0))
    for s, sg in SG.items():
        a.add(f"arm_{s}", "rot", lambda t: (-14.0 + 2.0 * w(t, 2, 0.6), 0, 0))
        a.add(f"forearm_{s}", "rot", lambda t: (22.0, 0, 0))
        a.add(f"ear_{s}", "rot", lambda t, sg=sg: (0, 0, sg * -8.0 + sg * 3.0 * w(t, 2, 0.5)))
    fly_layer(a, L, flaps=2, amp=1.25, lean=-14.0)
    tail_sway(a, L, amp=4.0, lag=0.7, droop=-8.0)
    a.add(fingers("R"), "rot", lambda t: (6.0, 0, 0))
    a.add(fingers("L"), "rot", lambda t: (6.0, 0, 0))


def claw(m):
    """Patada dupla. Preparação (direita 0,00-0,28, esquerda 0,45): o ombro recua, o braço sobe para fora e os dedos
    abrem; impactos em CLAW_H1 (direita, cruzando o corpo) e CLAW_H2 (esquerda); a pelve avança a cada golpe."""
    a_real = m.anim("claw", CLAW_LEN)
    a = Retimed(a_real, CLAW_SPEED)          # chaves no tempo autorado
    H1, H2, L = CLAW_AUTH
    a.keys("arm_R", "rot", {0: (0, 0, 0), 0.28: ((-30, 0, 55), "inout"), H1: ((72, 0, -22), "snap"),
                            0.58: ((34, 0, -6), "inout"), L: ((0, 0, 0), "inout")})
    a.keys("forearm_R", "rot", {0: (0, 0, 0), 0.28: ((14, 0, 0), "inout"), H1: ((26, 0, 0), "snap"),
                                0.58: ((14, 0, 0), "inout"), L: ((0, 0, 0), "inout")})
    a.keys("arm_L", "rot", {0: (0, 0, 0), 0.45: ((-30, 0, -55), "inout"), H2: ((72, 0, 22), "snap"),
                            0.92: ((30, 0, 6), "inout"), L: ((0, 0, 0), "inout")})
    a.keys("forearm_L", "rot", {0: (0, 0, 0), 0.45: ((14, 0, 0), "inout"), H2: ((26, 0, 0), "snap"),
                                0.92: ((12, 0, 0), "inout"), L: ((0, 0, 0), "inout")})
    for s, (t_open, t_hit) in (("R", (0.28, H1)), ("L", (0.45, H2))):
        a.keys(fingers(s), "rot", {0: (0, 0, 0), t_open: ((-18, 0, 0), "inout"), t_hit: ((30, 0, 0), "snap"),
                                   t_hit + 0.25: ((6, 0, 0), "inout"), L: ((0, 0, 0), "inout")})
    a.keys("spine", "rot", {0: (0, 0, 0), 0.28: ((-4, 20, 0), "inout"), H1: ((3, -18, 0), "snap"), 0.45: ((-3, -4, 0), "inout"),
                            H2: ((3, 18, 0), "snap"), 0.9: ((0, 4, 0), "inout"), L: ((0, 0, 0), "inout")})
    a.keys("chest", "rot", {0: (0, 0, 0), 0.28: ((-3, 12, 0), "inout"), H1: ((4, -12, 0), "snap"), 0.45: ((-2, -3, 0), "inout"),
                            H2: ((4, 12, 0), "snap"), 0.9: ((0, 3, 0), "inout"), L: ((0, 0, 0), "inout")})
    a.keys("pelvis", "pos", {0: (0, 0, 0), 0.28: ((0, -1.0, 0.8), "inout"), H1: ((0, -0.6, -1.8), "snap"),
                             0.5: ((0, -0.8, 0.2), "inout"), H2: ((0, -0.6, -1.8), "snap"), 0.95: ((0, 0, 0), "inout"),
                             L: ((0, 0, 0), "inout")})
    a.keys("neck", "rot", {0: (0, 0, 0), 0.28: ((-4, -14, 0), "inout"), H1: ((6, 6, 0), "snap"), 0.45: ((-2, 8, 0), "inout"),
                           H2: ((6, -6, 0), "snap"), L: ((0, 0, 0), "inout")})
    a.keys("head", "rot", {0: (0, 0, 0), 0.28: ((0, -6, 0), "inout"), H1: ((-4, 4, 0), "snap"), H2: ((-4, -4, 0), "snap"),
                           L: ((0, 0, 0), "inout")})
    a.keys("jaw", "rot", {0: (0, 0, 0), 0.25: ((-22, 0, 0), "inout"), H1: ((10, 0, 0), "hit"), 0.5: ((-18, 0, 0), "inout"),
                          H2: ((10, 0, 0), "hit"), 0.8: ((-4, 0, 0), "inout"), L: ((0, 0, 0), "inout")})
    wing_keys(a, {0: (dict(lift=0, fold=0, pitch=0, sweep=0), None),
                  0.30: (dict(lift=14.0, fold=-34.0, pitch=-8.0, sweep=0.0), "inout"),
                  H1: (dict(lift=6.0, fold=-10.0, pitch=0.0, sweep=2.0), "snap"),
                  H2: (dict(lift=10.0, fold=-24.0, pitch=-4.0, sweep=0.0), "snap"),
                  L: (dict(lift=0, fold=0, pitch=0, sweep=0), "settle")})
    # camadas no tempo real (a animação já está na duração de jogo)
    tail_follow(a_real, lambda t: np.array([-0.6 * a_real.track("pelvis", "rot").value(t)[0]
                                            - 3.0 * a_real.track("spine", "rot").value(t)[1], 0.0, 0.0]))
    fly_layer(a_real, CLAW_LEN, flaps=2)


def buffet(m):
    """Varrida de asa. Preparação 0,00-0,45 (agacha, gira para trás e abre as asas para trás), impacto em BUFFET_H
    (o corpo gira para a frente e as asas varrem o arco), recuperação até BUFFET_LEN."""
    L, H = BUFFET_LEN, BUFFET_H
    a = m.anim("buffet", L)
    a.keys("pelvis", "pos", {0: (0, 0, 0), 0.32: ((0, -1.4, 0.8), "inout"), H: ((0, -0.6, -1.4), "snap"), 0.95: ((0, -0.3, 0), "inout"),
                             L: ((0, 0, 0), "inout")})
    a.keys("pelvis", "rot", {0: (0, 0, 0), 0.32: ((0, 34, 0), "inout"), H: ((0, -46, 0), "snap"), 0.88: ((0, -16, 0), "inout"),
                             L: ((0, 0, 0), "inout")})
    a.keys("spine", "rot", {0: (0, 0, 0), 0.32: ((-3, 20, 0), "inout"), H: ((4, -26, 0), "snap"), 0.88: ((0, -6, 0), "inout"),
                            L: ((0, 0, 0), "inout")})
    a.keys("chest", "rot", {0: (0, 0, 0), 0.32: ((-4, 10, 0), "inout"), H: ((6, -14, 0), "snap"), L: ((0, 0, 0), "inout")})
    a.keys("neck", "rot", {0: (0, 0, 0), 0.32: ((2, -16, 0), "inout"), H: ((-4, 14, 0), "snap"), L: ((0, 0, 0), "inout")})
    a.keys("jaw", "rot", {0: (0, 0, 0), 0.32: ((-16, 0, 0), "inout"), H: ((-30, 0, 0), "hit"), 0.95: ((-4, 0, 0), "inout"),
                          L: ((0, 0, 0), "inout")})
    wing_keys(a, {0: (dict(lift=0, fold=0, pitch=0, sweep=0), None),
                  0.20: (dict(lift=10.0, fold=-30.0, pitch=-8.0, sweep=12.0), "inout"),
                  0.34: (dict(lift=22.0, fold=-76.0, pitch=-24.0, sweep=26.0), "inout"),
                  H: (dict(lift=24.0, fold=-84.0, pitch=-30.0, sweep=-30.0), "snap"),
                  0.9: (dict(lift=10.0, fold=-26.0, pitch=-8.0, sweep=-6.0), "inout"),
                  L: (dict(lift=0, fold=0, pitch=0, sweep=0), "settle")})
    for s, sg in SG.items():
        a.keys(f"arm_{s}", "rot", {0: (0, 0, 0), 0.32: ((-8, 0, sg * 18), "inout"), H: ((14, 0, sg * 24), "snap"), L: ((0, 0, 0), "inout")})
        a.keys(fingers(s), "rot", {0: (0, 0, 0), 0.32: ((-14, 0, 0), "inout"), H: ((14, 0, 0), "snap"), L: ((0, 0, 0), "inout")})
    tail_follow(a, lambda t: np.array([0.0, -0.8 * a.track("pelvis", "rot").value(t)[1], 0.0]), gain=1.0)
    fly_layer(a, L, flaps=2)


def swoop(m):
    """Rasante. Armação 0,00-0,40 (sobe e recua, asas ao alto, braços para trás: o aviso), investida em SWOOP_LUNGE
    (asas fecham para trás, o corpo mergulha de cabeça, braços à frente, pernas penduradas para trás), garras cruzam
    em SWOOP_H e as asas reabrem para frear até SWOOP_LEN. O Java move o corpo (lunge mirado + freio)."""
    L, LG, H = SWOOP_LEN, SWOOP_LUNGE, SWOOP_H
    a = m.anim("swoop", L)
    a.keys("pelvis", "pos", {0: (0, 0, 0), 0.40: ((0, 1.6, 1.6), "inout"), LG: ((0, 0.8, -0.6), "snap"),
                             H: ((0, 0, -1.6), "snap"), 0.95: ((0, 0.4, 0), "inout"), L: ((0, 0, 0), "inout")})
    a.keys("pelvis", "rot", {0: (0, 0, 0), 0.40: ((14, 0, 0), "inout"), LG: ((-34, 0, 0), "snap"),
                             H: ((-24, 0, 0), "inout"), 0.95: ((-6, 0, 0), "inout"), L: ((0, 0, 0), "inout")})
    a.keys("spine", "rot", {0: (0, 0, 0), 0.40: ((-8, 0, 0), "inout"), LG: ((8, 0, 0), "snap"), H: ((4, 0, 0), "inout"),
                            L: ((0, 0, 0), "inout")})
    # o pescoço compensa o mergulho: os olhos ficam no alvo
    a.keys("neck", "rot", {0: (0, 0, 0), 0.40: ((-10, 0, 0), "inout"), LG: ((22, 0, 0), "snap"), H: ((14, 0, 0), "inout"),
                           L: ((0, 0, 0), "inout")})
    a.keys("jaw", "rot", {0: (0, 0, 0), 0.40: ((-10, 0, 0), "inout"), H - 0.05: ((-30, 0, 0), "inout"), H: ((8, 0, 0), "hit"),
                          0.95: ((-4, 0, 0), "inout"), L: ((0, 0, 0), "inout")})
    for s, sg in SG.items():
        a.keys(f"arm_{s}", "rot", {0: (0, 0, 0), 0.40: ((-46, 0, sg * 30), "inout"), LG: ((70, 0, sg * 16), "snap"),
                                   H: ((96, 0, -sg * 18), "snap"), 0.95: ((30, 0, 0), "inout"), L: ((0, 0, 0), "inout")})
        a.keys(f"forearm_{s}", "rot", {0: (0, 0, 0), 0.40: ((20, 0, 0), "inout"), LG: ((-6, 0, 0), "snap"),
                                       H: ((24, 0, 0), "snap"), L: ((0, 0, 0), "inout")})
        a.keys(fingers(s), "rot", {0: (0, 0, 0), LG: ((-22, 0, 0), "inout"), H: ((32, 0, 0), "snap"),
                                   H + 0.25: ((6, 0, 0), "inout"), L: ((0, 0, 0), "inout")})
        # no mergulho a camada de voo sai (dive = 0): as chaves dão a pose inteira, pernas esticadas para trás
        a.keys(f"thigh_{s}", "rot", {0: (0, 0, 0), LG: ((-50, 0, 0), "inout"), H: ((-55, 0, 0), "inout"),
                                     0.95: ((-10, 0, 0), "inout"), L: ((0, 0, 0), "inout")})
        a.keys(f"shin_{s}", "rot", {0: (0, 0, 0), LG: ((20, 0, 0), "inout"), L: ((0, 0, 0), "inout")})
        a.keys(f"foot_{s}", "rot", {0: (0, 0, 0), LG: ((-60, 0, 0), "inout"), 0.95: ((-20, 0, 0), "inout"),
                                    L: ((0, 0, 0), "inout")})
    wing_keys(a, {0: (dict(lift=0, fold=0, pitch=0, sweep=0), None),
                  0.40: (dict(lift=30.0, fold=-56.0, pitch=-18.0, sweep=-6.0), "inout"),
                  LG: (dict(lift=-12.0, fold=22.0, pitch=8.0, sweep=34.0), "snap"),
                  H: (dict(lift=-8.0, fold=18.0, pitch=6.0, sweep=30.0), "inout"),
                  0.90: (dict(lift=24.0, fold=-70.0, pitch=-24.0, sweep=-10.0), "inout"),
                  L: (dict(lift=0, fold=0, pitch=0, sweep=0), "settle")})
    tail_follow(a, lambda t: np.array([-0.8 * a.track("pelvis", "rot").value(t)[0], 0.0, 0.0]))
    # a camada de voo some no mergulho (asas fechadas) e volta para frear
    dive = lambda t: float(np.clip(abs(t - (LG + H) / 2) / 0.2 - 0.5, 0.0, 1.0))
    fly_layer(a, L, flaps=2, weight=dive)


def tower_fall(m):
    """Queda de torre (ground_slam), toda em voo. O Java move o corpo: sobe ~6 blocos (0,00-0,70), paira sobre o
    ponto marcado enquanto o círculo cresce no chão (0,70-1,20) e mergulha de punhos para baixo (1,20-FALL_H);
    impacto em FALL_H com as asas chicoteando para a frente; recupera até FALL_LEN e volta a bater as asas.
    A animação só mostra o gesto (o deslocamento é da física); as pernas se esticam para o pouso e se encolhem de novo."""
    L, H = FALL_LEN, FALL_H
    a = m.anim("tower_fall", L)
    a.keys("pelvis", "pos", {0: (0, 0, 0), 0.25: ((0, -3.0, 0.6), "inout"), 0.50: ((0, 4.0, -0.5), "out"),
                             0.90: ((0, 5.0, -0.8), "inout"), 1.20: ((0, 3.0, -1.0), "inout"),
                             H: ((0, -3.2, -2.2), "in"), 2.0: ((0, -2.4, -1.0), "inout"), L: ((0, 0, 0), "inout")})
    a.keys("pelvis", "rot", {0: (0, 0, 0), 0.25: ((6, 0, 0), "inout"), 0.50: ((8, 0, 0), "out"), 1.15: ((4, 0, 0), "inout"),
                             1.45: ((-52, 0, 0), "in"), H: ((-30, 0, 0), "hit"), 2.0: ((-8, 0, 0), "inout"), L: ((0, 0, 0), "inout")})
    a.keys("spine", "rot", {0: (0, 0, 0), 0.25: ((-10, 0, 0), "inout"), 0.50: ((12, 0, 0), "out"), 1.15: ((8, 0, 0), "inout"),
                            H: ((-16, 0, 0), "in"), 2.0: ((-10, 0, 0), "inout"), L: ((0, 0, 0), "inout")})
    a.keys("chest", "rot", {0: (0, 0, 0), 0.25: ((-6, 0, 0), "inout"), 0.50: ((10, 0, 0), "out"), 1.15: ((6, 0, 0), "inout"),
                            H: ((-12, 0, 0), "in"), 2.0: ((-8, 0, 0), "inout"), L: ((0, 0, 0), "inout")})
    a.keys("neck", "rot", {0: (0, 0, 0), 0.25: ((10, 0, 0), "inout"), 0.50: ((-20, 0, 0), "out"), 1.15: ((-14, 0, 0), "inout"),
                           H: ((22, 0, 0), "in"), 2.0: ((10, 0, 0), "inout"), L: ((0, 0, 0), "inout")})
    a.keys("jaw", "rot", {0: (0, 0, 0), 0.25: ((-10, 0, 0), "inout"), 0.50: ((-36, 0, 0), "out"), 1.2: ((-30, 0, 0), "inout"),
                          H: ((-8, 0, 0), "hit"), 2.0: ((-6, 0, 0), "inout"), L: ((0, 0, 0), "inout")})
    # pernas: encolhidas no ar (camada de voo), esticadas para trás no mergulho, retas para o pouso
    for s in "RL":
        a.keys(f"thigh_{s}", "rot", {0: (0, 0, 0), 1.2: ((0, 0, 0), "inout"), 1.4: ((-22 - TUCK["thigh"], 0, 0), "in"),
                                     H: ((-TUCK["thigh"], 0, 0), "hit"), 1.9: ((-TUCK["thigh"], 0, 0), "inout"), L: ((0, 0, 0), "inout")})
        a.keys(f"shin_{s}", "rot", {0: (0, 0, 0), 1.2: ((0, 0, 0), "inout"), 1.4: ((-6 - TUCK["shin"], 0, 0), "in"),
                                    H: ((-TUCK["shin"], 0, 0), "hit"), 1.9: ((-TUCK["shin"], 0, 0), "inout"), L: ((0, 0, 0), "inout")})
        a.keys(f"foot_{s}", "rot", {0: (0, 0, 0), 1.2: ((0, 0, 0), "inout"), 1.4: ((4 - TUCK["foot"], 0, 0), "in"),
                                    H: ((-TUCK["foot"], 0, 0), "hit"), 1.9: ((-TUCK["foot"], 0, 0), "inout"), L: ((0, 0, 0), "inout")})
    # braços: para trás ao armar, para cima no ar, martelando para baixo no mergulho
    for s, sg in SG.items():
        a.keys(f"arm_{s}", "rot", {0: (0, 0, 0), 0.25: ((-34, 0, sg * 16), "inout"), 0.50: ((150, 0, sg * 10), "out"),
                                   1.15: ((158, 0, sg * 6), "inout"), H - 0.08: ((100, 0, sg * 2), "in"), H: ((6, 0, 0), "hit"),
                                   2.0: ((20, 0, 0), "inout"), L: ((0, 0, 0), "inout")})
        a.keys(f"forearm_{s}", "rot", {0: (0, 0, 0), 0.25: ((20, 0, 0), "inout"), 0.50: ((10, 0, 0), "out"), 1.15: ((10, 0, 0), "inout"),
                                       H: ((0, 0, 0), "hit"), L: ((0, 0, 0), "inout")})
        a.keys(fingers(s), "rot", {0: (0, 0, 0), 0.25: ((-14, 0, 0), "inout"), 0.50: ((26, 0, 0), "out"), H: ((10, 0, 0), "hit"),
                                   L: ((0, 0, 0), "inout")})
    # asas (deltas sobre a camada de voo, que já as abre): batida funda na subida, abertas no pairo, recolhidas no mergulho
    wing_keys(a, {0: (dict(lift=0, fold=0, pitch=0, sweep=0), None),
                  0.25: (dict(lift=-26.0, fold=40.0, pitch=6.0, sweep=0.0), "inout"),
                  0.45: (dict(lift=22.0, fold=-50.0, pitch=-12.0, sweep=4.0), "out"),
                  0.70: (dict(lift=-6.0, fold=-20.0, pitch=0.0, sweep=0.0), "inout"),
                  0.95: (dict(lift=20.0, fold=-44.0, pitch=-10.0, sweep=0.0), "inout"),
                  1.15: (dict(lift=8.0, fold=-24.0, pitch=-8.0, sweep=0.0), "inout"),
                  1.40: (dict(lift=-34.0, fold=62.0, pitch=14.0, sweep=12.0), "in"),
                  H: (dict(lift=-4.0, fold=0.0, pitch=-8.0, sweep=-30.0), "snap"),
                  2.0: (dict(lift=6.0, fold=-20.0, pitch=-4.0, sweep=-4.0), "inout"),
                  L: (dict(lift=0, fold=0, pitch=0, sweep=0), "settle")})
    a.keys("tail_1", "rot", {0: (0, 0, 0), 0.5: ((-14, 0, 0), "out"), H: ((10, 0, 0), "in"), L: ((0, 0, 0), "inout")})
    tail_follow(a, lambda t: np.array([-0.5 * a.track("pelvis", "pos").value(t)[1], 0.0, 0.0]), gain=0.9)
    # a camada de voo fica em todo o golpe (asas abertas, pernas encolhidas); as batidas próprias só voltam na recuperação
    fly_layer(a, L, flaps=3, amp_fn=lambda t: float(np.clip((t - 2.0) / 0.4, 0.0, 1.0)))


def roar(m):
    """Grito (war_cry): o corpo se encolhe e depois estufa o peito, a cabeça vai para trás, a boca escancara e as
    asas abrem num leque; impacto (a Força nos aliados) em ROAR_H; treme enquanto segura; fecha e acomoda."""
    L, H = ROAR_LEN, ROAR_H
    a = m.anim("roar", L)
    a.keys("pelvis", "pos", {0: (0, 0, 0), 0.38: ((0, -1.6, 0.6), "inout"), H: ((0, 1.2, -0.8), "snap"), 1.05: ((0, 1.0, -0.6), "inout"),
                             L: ((0, 0, 0), "inout")})
    a.keys("spine", "rot", {0: (0, 0, 0), 0.38: ((-6, 0, 0), "inout"), H: ((10, 0, 0), "snap"), 1.05: ((8, 0, 0), "inout"), L: ((0, 0, 0), "inout")})
    a.keys("chest", "rot", {0: (0, 0, 0), 0.38: ((-6, 0, 0), "inout"), H: ((10, 0, 0), "snap"), 1.05: ((8, 0, 0), "inout"), L: ((0, 0, 0), "inout")})
    a.keys("neck", "rot", {0: (0, 0, 0), 0.38: ((8, 0, 0), "inout"), H: ((-24, 0, 0), "snap"), 1.05: ((-20, 0, 0), "inout"), L: ((0, 0, 0), "inout")})
    a.keys("head", "rot", {0: (0, 0, 0), 0.38: ((4, 0, 0), "inout"), H: ((-8, 0, 0), "snap"), L: ((0, 0, 0), "inout")})
    a.keys("jaw", "rot", {0: (0, 0, 0), 0.38: ((-6, 0, 0), "inout"), H: ((-44, 0, 0), "snap"), 1.1: ((-38, 0, 0), "inout"),
                          L: ((0, 0, 0), "inout")})
    for s, sg in SG.items():
        a.keys(f"arm_{s}", "rot", {0: (0, 0, 0), 0.38: ((-6, 0, sg * 6), "inout"), H: ((8, 0, sg * 22), "snap"), L: ((0, 0, 0), "inout")})
        a.keys(f"forearm_{s}", "rot", {0: (0, 0, 0), 0.38: ((26, 0, 0), "inout"), H: ((14, 0, 0), "snap"), L: ((0, 0, 0), "inout")})
        a.keys(fingers(s), "rot", {0: (0, 0, 0), 0.38: ((-6, 0, 0), "inout"), H: ((-20, 0, 0), "snap"), L: ((0, 0, 0), "inout")})
        a.keys(f"ear_{s}", "rot", {0: (0, 0, 0), 0.38: ((0, 0, sg * -10), "inout"), H: ((0, 0, sg * 14), "snap"), L: ((0, 0, 0), "inout")})
    wing_keys(a, {0: (dict(lift=0, fold=0, pitch=0, sweep=0), None),
                  0.38: (dict(lift=-8.0, fold=10.0, pitch=2.0, sweep=4.0), "inout"),
                  H: (dict(WING_OPEN, lift=26.0, fold=-80.0), "snap"),
                  1.1: (dict(WING_OPEN, lift=22.0, fold=-72.0), "inout"),
                  L: (dict(lift=0, fold=0, pitch=0, sweep=0), "settle")})
    shake = lambda t: 1.0 if H < t < 1.1 else 0.0
    a.add("chest", "rot", lambda t: (0.8 * shake(t) * math.sin(TAU * 15 * t), 0.6 * shake(t) * math.sin(TAU * 12 * t + 1), 0))
    a.add("head", "rot", lambda t: (0.7 * shake(t) * math.sin(TAU * 14 * t + 2), 0.9 * shake(t) * math.sin(TAU * 10 * t), 0))
    tail_follow(a, lambda t: np.array([-0.5 * a.track("spine", "rot").value(t)[0], 0.0, 0.0]))
    fly_layer(a, L, flaps=2, amp=0.6)


def hurt(m):
    a = m.anim("hurt", HURT_LEN)
    L = HURT_LEN
    a.keys("spine", "rot", {0: (0, 0, 0), 0.07: ((9, 3, 2), "hit"), L: ((0, 0, 0), "inout")})
    a.keys("chest", "rot", {0: (0, 0, 0), 0.07: ((6, -3, 0), "hit"), L: ((0, 0, 0), "inout")})
    a.keys("neck", "rot", {0: (0, 0, 0), 0.07: ((-12, 5, 0), "hit"), L: ((0, 0, 0), "inout")})
    a.keys("head", "rot", {0: (0, 0, 0), 0.07: ((-10, 8, 5), "hit"), 0.25: ((-3, -2, 0), "out"), L: ((0, 0, 0), "inout")})
    a.keys("jaw", "rot", {0: (0, 0, 0), 0.07: ((-22, 0, 0), "hit"), L: ((0, 0, 0), "inout")})
    a.keys("pelvis", "pos", {0: (0, 0, 0), 0.07: ((0, -0.5, 1.2), "hit"), L: ((0, 0, 0), "inout")})
    wing_keys(a, {0: (dict(lift=0, fold=0, pitch=0, sweep=0), None), 0.08: (dict(lift=10.0, fold=-22.0, pitch=-6.0, sweep=2.0), "hit"),
                  L: (dict(lift=0, fold=0, pitch=0, sweep=0), "settle")})
    for s, sg in SG.items():
        a.keys(f"arm_{s}", "rot", {0: (0, 0, 0), 0.07: ((6, 0, sg * 8), "hit"), L: ((0, 0, 0), "inout")})
    tail_follow(a, lambda t: np.array([-0.8 * a.track("spine", "rot").value(t)[0], 0.0, 0.0]), stiffness=34, damping=4)
    fly_layer(a, L, flaps=2)


# ======================================================================================== comportamento

DUST = {"type": "minecraft:dust", "color": [0.62, 0.62, 0.66], "scale": 1.1}
EMBER = {"type": "minecraft:dust", "color": [0.94, 0.5, 0.2], "scale": 0.9}
PLUME = {"type": "minecraft:dust_plume"}
SMOKE = {"type": "minecraft:campfire_cosy_smoke"}
CRIT = {"type": "minecraft:crit"}
SWEEP = {"type": "minecraft:sweep_attack"}
FLAME = {"type": "minecraft:small_flame"}
POOF = {"type": "minecraft:poof"}
CHIPS = {"type": "minecraft:block", "block_state": {"Name": "minecraft:deepslate_tiles"}}


def petrify(img):
    """Pele da estátua (tower_gargoyle_stone.png): a mesma textura virada pedra fria e opaca. Tudo vai para a
    luminância com o contraste comprimido (a brasa do peito e dos olhos apaga), tingida de cinza azulado de
    calcário gasto, com grão fino, poeira clara e manchas de líquen em baixa frequência. O alpha não muda."""
    from PIL import Image as _Image
    a = np.asarray(img.convert("RGBA")).astype(np.float32) / 255.0
    rgb, alpha = a[..., :3], a[..., 3:]
    h, w = rgb.shape[:2]
    lum = (rgb @ np.array([0.30, 0.59, 0.11], np.float32))[..., None]
    lum = 0.34 + 0.50 * lum                                   # contraste comprimido: tudo vira pedra média
    out = lum * np.array([0.97, 0.99, 1.04], np.float32)      # cinza frio
    rng = np.random.default_rng(17)
    out += rng.normal(0.0, 0.03, (h, w, 1)).astype(np.float32)          # grão
    out += (rng.random((h, w, 1)) < 0.04) * 0.08                        # poeira clara
    small = (rng.random((h // 8 + 1, w // 8 + 1)) * 255).astype(np.uint8)
    blot = np.asarray(_Image.fromarray(small).resize((w, h), _Image.BILINEAR)).astype(np.float32)[..., None] / 255.0
    moss = np.clip((blot - 0.68) / 0.2, 0.0, 1.0) * 0.45
    out = out * (1 - moss) + np.array([0.40, 0.45, 0.35], np.float32) * moss
    out = np.clip(out, 0.0, 1.0)
    return _Image.fromarray((np.concatenate([out, alpha], -1) * 255).round().astype(np.uint8), "RGBA")


def mob_json(ident, name):
    stone = lambda vol, pitch: {"sound": "minecraft:block.deepslate_bricks.break", "volume": vol, "pitch": pitch,
                                "pitch_jitter": 0.1}
    swing = lambda vol, pitch: {"sound": "minecraft:entity.ravager.attack", "volume": vol, "pitch": pitch, "pitch_jitter": 0.08}
    attacks = [
        {   # patada dupla rápida: arma em 5 ticks seguindo o alvo, duas garradas cruzadas, quase sem empurrão (pressão colada)
            "anim": "claw", "weight": 3, "min_range": 0, "max_range": 1.4, "length_ticks": TICKS(CLAW_LEN),
            "cooldown_ticks": 8, "turn_speed": 30, "track": True,
            "sound": {"sound": "minecraft:block.grindstone.use", "volume": 0.35, "pitch": 0.8},
            "effects": [{"tick": TICKS(CLAW_H1 - 0.12), "particle": DUST, "count": 6, "offset": [-0.9, 1.0, 0.2],
                         "spread": [0.2, 0.3, 0.2], "speed": 0.02},
                        {"tick": TICKS(CLAW_H2 - 0.12), "particle": DUST, "count": 6, "offset": [0.9, 1.0, 0.2],
                         "spread": [0.2, 0.3, 0.2], "speed": 0.02}],
            "hits": [
                {"tick": TICKS(CLAW_H1), "damage": 0.6, "reach": 1.0, "arc": 120, "knockback": 0.12, "aoe": True,
                 "sound": swing(0.9, 0.75),
                 "particles": [{"particle": SWEEP, "count": 2, "offset": [0.3, 1.0, 1.2], "spread": [0.5, 0.3, 0.3]},
                               {"particle": CRIT, "count": 8, "offset": [0, 1.0, 1.3], "spread": [0.5, 0.4, 0.4], "speed": 0.15}]},
                {"tick": TICKS(CLAW_H2), "damage": 0.7, "reach": 1.0, "arc": 120, "knockback": 0.15, "aoe": True,
                 "sound": swing(1.0, 0.65),
                 "particles": [{"particle": SWEEP, "count": 2, "offset": [-0.3, 1.0, 1.2], "spread": [0.5, 0.3, 0.3]},
                               {"particle": CRIT, "count": 10, "offset": [0, 1.0, 1.3], "spread": [0.5, 0.4, 0.4], "speed": 0.18}]},
            ],
        },
        {   # rasante: sobe armando (asas ao alto), fecha as asas e mergulha mirando onde o alvo vai estar; garras no meio
            "anim": "swoop", "weight": 3, "min_range": 2.5, "max_range": 9.0, "length_ticks": TICKS(SWOOP_LEN),
            "cooldown_ticks": 30, "turn_speed": 30, "track": True,
            "sound": {"sound": "minecraft:entity.phantom.swoop", "volume": 0.9, "pitch": 0.6},
            "effects": [{"tick": TICKS(SWOOP_LUNGE), "particle": POOF, "count": 8, "offset": [0, 1.2, -0.4],
                         "spread": [0.8, 0.3, 0.4], "speed": 0.04}],
            "lunges": [{"tick": TICKS(SWOOP_LUNGE), "forward": 1.6, "up": 0.0}],
            "hits": [{"tick": TICKS(SWOOP_H), "damage": 1.2, "reach": 1.2, "arc": 160, "knockback": 0.6, "lift": 0.15,
                      "aoe": True, "sound": swing(1.1, 0.6),
                      "particles": [{"particle": SWEEP, "count": 3, "offset": [0, 1.0, 1.0], "spread": [0.7, 0.3, 0.4]},
                                    {"particle": CRIT, "count": 12, "offset": [0, 1.0, 1.0], "spread": [0.6, 0.4, 0.6], "speed": 0.2}]}],
        },
        {   # lufada de asa: a pedra range ao armar, o ar varre o arco e afasta um pouco; emenda no rasante
            "anim": "buffet", "weight": 2, "min_range": 0.5, "max_range": 2.0, "length_ticks": TICKS(BUFFET_LEN),
            "cooldown_ticks": 10, "turn_speed": 20, "track": True, "follow_up": "swoop",
            "sound": {"sound": "minecraft:block.grindstone.use", "volume": 0.45, "pitch": 0.65},
            "effects": [{"tick": TICKS(BUFFET_H - 0.3), "particle": POOF, "count": 6, "offset": [0, 1.3, -0.6],
                         "spread": [0.9, 0.3, 0.3], "speed": 0.03}],
            "hits": [{"tick": TICKS(BUFFET_H), "damage": 0.9, "reach": 1.6, "arc": 170, "knockback": 0.5,
                      "aoe": True, "sound": stone(1.0, 0.7),
                      "particles": [{"particle": PLUME, "count": 14, "offset": [0, 0.8, 1.4], "spread": [1.2, 0.4, 0.6], "speed": 0.1},
                                    {"particle": SWEEP, "count": 3, "offset": [0, 1.2, 1.4], "spread": [1.0, 0.3, 0.4]}]}],
        },
    ]
    abilities = [
        {   # Queda de torre: círculo telegrafado no chão (borda em Chama, preenchimento em pedra), o corpo sobe e despenca
            "type": "ground_slam", "anim": "tower_fall", "windup_ticks": TICKS(FALL_H), "anim_ticks": TICKS(FALL_LEN),
            "cooldown_seconds": 12, "radius": 4.0, "damage": 22, "knockback": 1.6, "trigger_range": 7,
            "edge_color": [0.94, 0.51, 0.20], "fill_color": [0.36, 0.38, 0.46],
            "sound": {"sound": "minecraft:block.grindstone.use", "volume": 0.55, "pitch": 0.6},
            "hit_sound": {"sound": "minecraft:entity.generic.big_fall", "volume": 1.5, "pitch": 0.55},
            # impacto em camadas: estrondo grave, pedra rachando e o baque metálico das garras no chão
            "hit_sounds": [{"sound": "minecraft:entity.generic.explode", "volume": 0.8, "pitch": 0.55},
                           {"sound": "minecraft:block.deepslate.break", "volume": 1.4, "pitch": 0.5},
                           {"sound": "minecraft:block.anvil.land", "volume": 0.35, "pitch": 0.5}],
            # o chão levanta em anéis do ponto do impacto: efeito V2 (art/forge/fx/skills/gargoyle_slam.py), só visual
            "fx": "oldstories:gargoyle_slam",
            "hit_particles": [
                {"particle": PLUME, "count": 60, "anchor": "ground", "shape": "disc", "radius": 3.6, "offset": [0, 0.15, 0],
                 "spread": [0.1, 0.5, 0.1], "speed": 0.2},
                {"particle": EMBER, "count": 24, "anchor": "ground", "shape": "ring", "radius": 3.9, "offset": [0, 0.2, 0],
                 "spread": [0.05, 0.3, 0.05], "speed": 0.08},
                {"particle": SMOKE, "count": 14, "anchor": "ground", "shape": "disc", "radius": 2.4, "offset": [0, 0.1, 0],
                 "spread": [0.1, 0.3, 0.1], "speed": 0.05},
                {"particle": CRIT, "count": 16, "anchor": "mob", "offset": [0, 0.5, 0.8], "spread": [1.0, 0.4, 1.0], "speed": 0.2},
            ],
        },
        {   # Grito de chamada (substitui o war_cry em 2026-11-27): chama as Gárgulas de Beiral (família `gargoyle`) num
            # raio de 28 blocos (24 de altura), até 6 delas, que acordam (cada uma com até 1 s de atraso), entram em
            # alerta de 20 s com a coleira maior e ganham Força, junto com ela
            "type": "rally_cry", "anim": "roar", "windup_ticks": TICKS(ROAR_H), "anim_ticks": TICKS(ROAR_LEN),
            "cooldown_seconds": 25, "radius": 28, "vertical": 24, "max_answers": 6, "alert_seconds": 20,
            "wake_dormant": True, "answer_delay_ticks": 20, "duration_seconds": 8, "amplifier": 0,
            "sound": {"sound": "minecraft:entity.ravager.roar", "volume": 1.6, "pitch": 0.7},
            # visual (art/forge/fx/skills/gargoyle_rally.py): anel de brasa no impacto, bufe "Brasa chamada" com brasas
            # no corpo, e o fio de brasa até cada atendida (partículas do servidor)
            "effect": "oldstories:ember_call", "fx": "oldstories:gargoyle_rally", "link": {},
        },
    ]
    return {
        "name": name, "level": 7, "behavior": "melee", "scale": 1.0,
        "texture": f"oldstories:textures/entity/{ident}.png",
        "size": "large", "nature": "construct", "health": 240, "damage": 15, "defense": 14, "speed": 0.25, "follow_range": 36, "xp": 140,
        "coins_min": 10, "coins_max": 22,
        "abilities": abilities,
        "model": {
            "geo": f"oldstories:{ident}", "width": 1.3, "height": 2.0, "hurt_ticks": TICKS(HURT_LEN),
            "family": "gargoyle", "family_death_range": 48,     # líder: quando morre, a brasa das menores apaga
            "attacks": attacks,
            "flight": {"hover_height": 3.2, "max_height": 8.0, "climb_speed": 0.08, "combat_height": 1.0,
                       "flying_speed": 0.30, "cruise_speed": 6.5, "accel": 30, "turn_rate": 20,
                       "combat": {"orbit_radius": 5.0, "orbit_height": 2.5, "orbit_speed": 0.7, "orbit_min_ticks": 4,
                                  "orbit_max_ticks": 20, "engage_speed": 1.35, "engage_timeout_ticks": 50,
                                  "lead_ticks": 12, "recover_ticks": 8, "recover_distance": 3.5, "recover_height": 2.0}},
            "dormant": {"wake_range": 16, "wake_height": 24, "wake_on_damage": True, "wake_anim": "wake", "wake_ticks": TICKS(WAKE_LEN),
                        "rest_ticks": 80, "leash_range": 40, "regen_per_second": 0.08,
                        "family_wake_range": 24,        # acorda se uma menor apanha a menos de 24 blocos
                        "rest_anim": "recover", "rest_anim_ticks": TICKS(REST_LEN),
                        "wake_sound": {"sound": "minecraft:block.deepslate_bricks.break", "volume": 1.4, "pitch": 0.5},
                        # o grito: rugido grave + guincho agudo por cima da pedra rachando (vanilla; versão sintetizada depois)
                        "wake_sounds": [{"sound": "minecraft:entity.ravager.roar", "volume": 1.3, "pitch": 0.8},
                                        {"sound": "minecraft:entity.ghast.hurt", "volume": 0.8, "pitch": 0.55}],
                        "wake_particles": [
                            {"particle": PLUME, "count": 30, "anchor": "ground", "shape": "disc", "radius": 1.8,
                             "offset": [0, 0.15, 0], "spread": [0.1, 0.3, 0.1], "speed": 0.08},
                            {"particle": EMBER, "count": 14, "anchor": "mob", "offset": [0, 1.2, -0.4],
                             "spread": [0.4, 0.4, 0.3], "speed": 0.05}]
                          # a casca de pedra se solta em ondas enquanto a pele volta à cor (StoneSkinLayer)
                          + [{"particle": CHIPS, "count": 16, "anchor": "mob", "offset": [0, 1.0, 0], "tick": t,
                              "spread": [0.6, 0.7, 0.6], "speed": 0.15} for t in (12, 18, 24, 30)]
                          + [{"particle": PLUME, "count": 6, "anchor": "mob", "offset": [0, 1.2, 0], "tick": t,
                              "spread": [0.5, 0.5, 0.5], "speed": 0.04} for t in (14, 26)]
                          + [{"particle": EMBER, "count": 10, "anchor": "mob", "offset": [0, 1.6, -0.6], "tick": 24,
                              "spread": [0.3, 0.2, 0.3], "speed": 0.03}]},
            "ambient": [
                {"particle": EMBER, "count": 1, "anchor": "mob", "offset": [0, 1.1, -0.5], "spread": [0.25, 0.3, 0.2],
                 "speed": 0.0, "every_ticks": 11},
                {"particle": DUST, "count": 1, "anchor": "mob", "offset": [0, 1.5, 0.3], "spread": [0.5, 0.4, 0.5],
                 "speed": 0.0, "every_ticks": 23},
            ],
        },
        "movement": {"stroll": 0.4, "chase": 1.15, "return_home": 1.0},
    }


# ======================================================================================== build

def make(ident, arm_extra):
    POLY.clear()
    SPARS.clear()
    m = Model(ident, texture=256, nature="construto", k=2, color="free", body="biped")
    m.glow_keys = set()          # em modo free o brilho vem de Paint(glow=...), não de âncora
    geometry(m, arm_extra)
    for s in "RL":               # braços verticais apesar da curva do tronco
        m.hang(f"arm_{s}")
    m.hang("chain_1")
    m.hang("crest")
    return m


def build(ident="tower_gargoyle", name=MOB_NAME):
    # 1ª passada: mede onde a ponta dos dedos fica e alonga o antebraço até FIST_CLEAR px acima do chão
    probe = make(ident, 0.0)
    extra = round((probe.rest_min_y(["hand_R"]) - FIST_CLEAR) * 2) / 2
    m = make(ident, extra)
    assign_zones(m)
    m.waive = {
        "focal_point": "foco duplo de propósito (ficha): o brasão no peito é o primário e os olhos o secundário; "
                       "o aviso olha só a caixa da cabeça",
    }
    paint(m)
    halos(m)
    m.stone_skin = petrify
    m.mob_json = mob_json(ident, name)
    animate(m)
    # z-fighting: separa por inflate as caixas que dividem plano em repouso OU em qualquer instante das animações
    poses = zfight.sample_poses(m, per_anim=8)
    first, left = zfight.resolve_poses(m, poses, cap=0.6)
    m.notes.append(f"z-fighting: {first} pares de faces coplanares persistentes (repouso e animações) separados por inflate; "
                   f"sobraram {left} (maior inflate {max(c.inflate for c in m.cubes):.2f} px)")
    m.preview = {"view": (55, 14), "size": (300, 260), "scale": 4.0, "center": (0, 14, 2)}
    return m
