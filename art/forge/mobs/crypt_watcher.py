"""Vigia do Sepulcro (`crypt_watcher`): olho abissal acorrentado nas catacumbas do Reino central.

Ficha: art/forge/fichas/crypt_watcher.md. Uma esfera de carne pesada, um olho central no fundo de uma órbita de
pálpebras grossas, boca larga com dentes de agulha, um aro de ferro torto (4 arcos, aberto na frente) com uma meia
cinta que passa por cima da cabeça, seis hastes com olhos (a cor diz qual raio vem), correntes e selos partidos.

Forma aprovada em 2026-11-28. Animações, fases e comportamento no fim do arquivo.

Convenções: +Y para cima, o mob olha para −Z, +X é o lado direito dele. Meio pixel (k=2). Chão em y=0.
"""
import math

import numpy as np

from forge.core import (Model, Paint, edge_ao, face_shade, grain, fbm3, worley3, smoothstep, ragged, ramp_color, mix,
                        shade, tint, lab_of, to_rgb, FK, rot3, follow_through, TAU)

MOB_NAME = "Vigia do Sepulcro"

# --------------------------------------------------------------------------- medidas (px de modelo)
CY = 30.0                      # centro da esfera
RX, RY, RZ = 13.5, 13.5, 12.5  # raios
EYE_Y, EYE_R = 32.0, 6.5       # olho central
IRIS_R, PUPIL_R = 4.9, 1.6
FACE_Z, MOUTH_Z = -10.5, -9.0  # plano da cara (órbita) e fundo da boca
RING_R = 18.0

# haste -> raio. (nome, início, direção, comprimento, curva por segmento)
STALKS = (
    ("stalk_wound_r", (4.5, 40.5, -3.0), (0.46, 1.0, 0.05), 20.0, (-15, 0, -6)),
    ("stalk_wound_l", (-4.5, 40.5, -2.0), (-0.62, 1.0, 0.10), 17.5, (-14, 0, 6)),
    ("stalk_weight_r", (9.5, 37.5, 1.5), (1.0, 0.55, 0.10), 19.0, (-14, 0, -9)),
    ("stalk_weight_l", (-9.5, 37.0, 2.5), (-1.0, 0.42, 0.10), 20.5, (-13, 0, 10)),
    ("stalk_wither", (-10.5, 24.0, 1.0), (-1.0, -0.22, 0.0), 17.0, (-15, 0, 14)),
    ("stalk_repel", (10.5, 23.5, 2.0), (1.0, -0.36, 0.05), 16.0, (-14, 0, -16)),
)
RAYS = {"wound": (236, 86, 160), "weight": (88, 172, 246), "wither": (170, 208, 54), "repel": (236, 230, 206)}


def snap(v, s=0.5):
    return round(v / s) * s


def box(m, bone, name, frm, to, paint, **kw):
    """m.box com os tamanhos arredondados para cima até o meio pixel (as posições podem ficar em quartos)."""
    to = tuple(f + math.ceil((t - f) * 2 - 1e-6) / 2 for f, t in zip(frm, to))
    return m.box(bone, name, frm, to, paint, **kw)


PHASE = {"p2": False}          # lido pelos materiais; a textura "_p2" é a da fase 2


def ray_of(bone):
    return next(r for r in RAYS if r in bone)


# ======================================================================================== geometria

def sphere(m):
    """Esfera em fatias de 2 px; cada fatia é um octógono arredondado feito de faixas em Z que não se sobrepõem."""
    cuts = (-1.0, -0.90, -0.77, -0.62, -0.42, -0.18, 0.34, 0.62, 0.79, 0.91, 1.0)
    widths = (0.40, 0.60, 0.76, 0.88, 0.95, 1.0, 0.94, 0.83, 0.64, 0.40)
    y = CY - 13
    i = 0
    while y < CY + 13 - 1e-6:
        yc = y + 1.0
        s = math.sqrt(max(1 - ((yc - CY) / RY) ** 2, 0.04))
        heavy = 1.04 if yc < CY - 3 else (0.97 if yc > CY + 5 else 1.0)      # a carne pesa embaixo
        a, c = RX * s * heavy, RZ * s * heavy
        zf = MOUTH_Z if yc < 24 else (FACE_Z if yc < 40 else -99)
        for j, w in enumerate(widths):
            z0, z1 = snap(cuts[j] * c), snap(cuts[j + 1] * c)
            z0 = max(z0, zf)
            x = snap(w * a)
            if z1 - z0 < 0.5 or x < 0.5:
                continue
            box(m, "body", f"flesh{i}_{j}", (-x, y, z0), (x, y + 2.0, z1), "flesh")
        y += 2.0
        i += 1


def eyeball(m):
    m.bone("eye", "body", (0, EYE_Y, -8))
    for layer, (r, z0, z1) in enumerate(((EYE_R, -12.0, -10.5), (4.5, -12.5, -12.0))):
        y = -r
        i = 0
        while y < r - 1e-6:
            hw = snap(math.sqrt(max(r * r - (y + 0.5) ** 2, 0.0)))
            if hw >= 1:
                box(m, "eye", f"ball{layer}_{i}", (-hw, EYE_Y + y, z0), (hw, EYE_Y + y + 1.0, z1), "eyeball")
            y += 1.0
            i += 1
    # pupila: um disco pequeno em três faixas, num osso próprio para a escala mudar a forma (fenda no feixe)
    m.bone("pupil", "eye", (0, EYE_Y, -12.75))
    for i, (hw, y0, y1) in enumerate(((0.5, -3.0, -1.75), (1.0, -1.75, 1.75), (0.5, 1.75, 3.0))):
        box(m, "pupil", f"pupil{i}", (-hw, EYE_Y + y0, -13.0), (hw, EYE_Y + y1, -12.5), "pupil")


def lids(m):
    """Pálpebras grossas em arco. O pivô fica atrás do olho: girar em X fecha (superior negativo, inferior positivo)."""
    m.bone("squint_top", "body", (0, EYE_Y, -6))
    m.bone("lid_top", "squint_top", (0, EYE_Y, -6))
    box(m, "lid_top", "lt_c", (-3.0, 35.25, -14.5), (3.0, 39.5, -10.5), "lid")
    for s, n in ((1, "r"), (-1, "l")):
        for tag, (x0, x1, y0, y1, z0) in (("a", (3.0, 5.5, 35.75, 39.5, -14.0)), ("b", (5.5, 7.5, 33.75, 39.0, -13.5)),
                                          ("c", (7.5, 9.5, 31.0, 36.0, -12.75))):
            lo, hi = sorted((s * x0, s * x1))
            box(m, "lid_top", f"lt_{tag}{n}", (lo, y0, z0), (hi, y1, -10.5), "lid")
    # sobrancelha: uma segunda prega, inclinada para dentro (o cenho)
    for s, n in ((1, "r"), (-1, "l")):
        lo, hi = sorted((s * 0.25, s * 8.5))
        box(m, "body", f"brow_{n}", (lo, 38.25, -13.75), (hi, 40.75, -9.5), "brow",
              pivot=(s * 4.0, 39.5, -11.5), rot=(0, 0, s * 17))

    m.bone("squint_bottom", "body", (0, EYE_Y, -6))
    m.bone("lid_bottom", "squint_bottom", (0, EYE_Y, -6))
    box(m, "lid_bottom", "lb_c", (-3.0, 25.0, -13.5), (3.0, 27.25, -10.5), "lid")
    for s, n in ((1, "r"), (-1, "l")):
        for tag, (x0, x1, y0, y1, z0) in (("a", (3.0, 5.5, 25.5, 28.5, -13.25)), ("b", (5.5, 7.5, 26.5, 30.0, -13.0)),
                                          ("c", (7.5, 9.5, 28.5, 32.0, -12.5))):
            lo, hi = sorted((s * x0, s * x1))
            box(m, "lid_bottom", f"lb_{tag}{n}", (lo, y0, z0), (hi, y1, -10.5), "lid")

    # maçãs: carne que sobe pelos lados da órbita e dá fundo ao olho
    for s, n in ((1, "r"), (-1, "l")):
        for tag, (x0, x1, y0, y1, z0) in (("a", (9.0, 10.0, 28.0, 36.0, -11.5)), ("b", (10.0, 11.0, 29.5, 34.0, -10.25)),
                                          ("c", (8.0, 10.0, 24.0, 28.0, -11.5))):
            lo, hi = sorted((s * x0, s * x1))
            box(m, "body", f"cheek_{tag}{n}", (lo, y0, z0), (hi, y1, -9.0), "flesh")


def tooth(m, bone, name, x, y, z, length, up):
    """Dente de agulha: raiz de 1 px e ponta de 0,5 px."""
    d = 1 if up else -1
    root = max(0.5, snap(length * 0.5))
    tip = max(0.5, length - root)
    a, b = sorted((y, y + d * root))
    box(m, bone, f"{name}_r", (x - 0.5, a, z - 0.25), (x + 0.5, b, z + 0.25), "tooth")
    a, b = sorted((y + d * root, y + d * (root + tip)))
    box(m, bone, f"{name}_t", (x - 0.25, a, z - 0.25), (x + 0.25, b, z + 0.25), "tooth")


def mouth(m):
    box(m, "body", "maw", (-8.5, 18.0, -9.5), (8.5, 23.0, -9.0), "maw")
    box(m, "body", "lip_uc", (-3.5, 22.5, -12.25), (3.5, 24.25, -9.0), "lip")
    for s, n in ((1, "r"), (-1, "l")):
        for tag, (x0, x1, y0, y1, z0) in (("a", (3.5, 6.5, 22.0, 24.0, -11.75)), ("b", (6.5, 8.5, 21.0, 23.5, -11.25)),
                                          ("c", (8.5, 10.0, 19.0, 22.5, -10.5))):
            lo, hi = sorted((s * x0, s * x1))
            box(m, "body", f"lip_u{tag}{n}", (lo, y0, z0), (hi, y1, -9.0), "lip")

    m.bone("jaw", "body", (0, 21.0, -5.0))
    box(m, "jaw", "lip_lc", (-3.5, 15.0, -12.75), (3.5, 17.0, -9.0), "lip")
    for s, n in ((1, "r"), (-1, "l")):
        for tag, (x0, x1, y0, y1, z0) in (("a", (3.5, 6.5, 15.5, 17.5, -12.25)), ("b", (6.5, 8.5, 16.5, 19.5, -11.5))):
            lo, hi = sorted((s * x0, s * x1))
            box(m, "jaw", f"lip_l{tag}{n}", (lo, y0, z0), (hi, y1, -9.0), "lip")
    box(m, "jaw", "chin", (-5.5, 13.5, -11.25), (5.5, 15.25, -6.0), "flesh")
    box(m, "jaw", "chin2", (-3.5, 12.5, -10.25), (3.5, 13.5, -6.5), "flesh")
    box(m, "jaw", "maw_floor", (-7.0, 15.5, -9.5), (7.0, 18.75, -7.0), "maw")

    # dentes desiguais: comprimentos e espaçamento irregulares, dois caninos longos fora de simetria
    upper = ((-7.0, 21.25, 2.0), (-5.25, 22.0, 4.5), (-3.25, 22.5, 1.5), (-1.5, 22.5, 3.0), (0.75, 22.5, 1.5),
             (2.5, 22.5, 4.0), (4.75, 22.0, 2.0), (6.5, 21.25, 3.0), (8.25, 20.75, 1.0))
    for i, (x, y, ln) in enumerate(upper):
        tooth(m, "body", f"tu{i}", x, y, -11.0 - (0.25 if abs(x) < 4 else 0), ln, up=False)
    lower = ((-6.25, 18.0, 2.0), (-3.75, 17.0, 4.0), (-1.75, 17.0, 2.0), (0.0, 17.0, 3.0), (1.75, 17.0, 1.5),
             (4.25, 17.25, 4.5), (6.75, 18.0, 1.5))
    for i, (x, y, ln) in enumerate(lower):
        tooth(m, "jaw", f"tl{i}", x, y, -11.75 + (0.5 if abs(x) > 4 else 0), ln, up=True)


def ring(m):
    """Aro de ferro torto em 4 arcos, aberto na frente: as duas pontas são grampos cravados ao lado do olho."""
    m.bone("ring", "body", (0, CY, 0), (8, 0, 19))
    arcs = (("ring_a", 50, 108, 3), ("ring_b", 108, 180, 4), ("ring_c", 180, 252, 4), ("ring_d", 252, 310, 3))
    seg_i = 0
    for name, a0, a1, n in arcs:
        mid = math.radians((a0 + a1) / 2)
        m.bone(name, "ring", (RING_R * math.sin(mid), CY, -RING_R * math.cos(mid)))
        step = (a1 - a0) / n
        for i in range(n):
            a = a0 + step * (i + 0.5)
            x, z = RING_R * math.sin(math.radians(a)), -RING_R * math.cos(math.radians(a))
            x, z = round(x, 3), round(z, 3)
            ln = snap(2 * RING_R * math.sin(math.radians(step / 2)) + 0.8)
            dy = 0.25 if seg_i % 2 else 0.0
            box(m, name, f"{name}_{i}", (x - ln / 2, CY - 1.25 + dy, z - 0.75), (x + ln / 2, CY + 1.25 + dy, z + 0.75),
                  "iron", pivot=(x, CY, z), rot=(0, -a, 0))
            ox, oz = (RING_R + 0.9) * math.sin(math.radians(a)), -(RING_R + 0.9) * math.cos(math.radians(a))
            ox, oz = round(ox, 3), round(oz, 3)
            box(m, name, f"{name}_rivet{i}", (ox - 0.5, CY - 0.5, oz - 0.25), (ox + 0.5, CY + 0.5, oz + 0.25),
                  "rivet", pivot=(ox, CY, oz), rot=(0, -a, 0))
            seg_i += 1
    # raios de ferro que prendem o aro à carne, com a carne subindo por cima deles
    for name, a in (("ring_a", 62), ("ring_b", 140), ("ring_c", 216), ("ring_d", 296)):
        x, z = round(14.75 * math.sin(math.radians(a)), 3), round(-14.75 * math.cos(math.radians(a)), 3)
        box(m, name, f"strut_{name}", (x - 0.75, CY - 0.75, z - 4.0), (x + 0.75, CY + 0.75, z + 4.0), "iron",
              pivot=(x, CY, z), rot=(0, 180 - a, 0))
    # grampos da frente: uma presa grossa que entorta para dentro da carne
    for name, a, s in (("ring_a", 50, 1), ("ring_d", 310, -1)):
        x, z = round(RING_R * math.sin(math.radians(a)), 3), round(-RING_R * math.cos(math.radians(a)), 3)
        box(m, name, f"clamp_{name}", (x - 1.25, CY - 2.25, z - 1.25), (x + 1.25, CY + 2.25, z + 1.25), "iron",
              pivot=(x, CY, z), rot=(0, -a, 0))
        hx, hz = round(x - s * 2.75, 3), round(z + 0.75, 3)
        box(m, name, f"hook_{name}", (hx - 2.5, CY - 0.75, hz - 0.75), (hx + 2.5, CY + 0.75, hz + 0.75), "iron",
              pivot=(hx, CY, hz), rot=(0, s * -12, 0))

    # meia cinta: sai de cima da sobrancelha, passa pelo alto e desce pelas costas, fora de prumo
    m.bone("band_back", "body", (0, CY, 0), (0, 0, -13))
    R = 14.75
    t, i = 58.0, 0
    while t < 215:
        x_y = CY + R * math.sin(math.radians(t))
        z = -R * math.cos(math.radians(t))
        y, z = round(x_y, 3), round(z, 3)
        dx = 0.25 if i % 2 else 0.0
        box(m, "band_back", f"band{i}", (-1.25 + dx, y - 0.5, z - 2.5), (1.25 + dx, y + 0.5, z + 2.5), "iron",
              pivot=(0, y, z), rot=(t - 90, 0, 0))
        oy, oz = round(CY + (R + 0.6) * math.sin(math.radians(t)), 3), round(-(R + 0.6) * math.cos(math.radians(t)), 3)
        box(m, "band_back", f"band_rivet{i}", (-0.5, oy - 0.25, oz - 0.5), (0.5, oy + 0.25, oz + 0.5), "rivet",
              pivot=(0, oy, oz), rot=(t - 90, 0, 0))
        t += 17.5
        i += 1
    y, z = round(CY + R * math.sin(math.radians(56)), 3), round(-R * math.cos(math.radians(56)), 3)
    box(m, "band_back", "band_clamp", (-2.0, y - 1.5, z - 1.25), (2.0, y + 1.0, z + 1.25), "iron",
          pivot=(0, y, z), rot=(-34, 0, 0))


def growths(m):
    """Carne que engoliu o ferro, papos e verrugas: quebram a esfera. (nome, centro, tamanho, giro)."""
    G = (
        # sobre os grampos da frente (mordem o ferro por cima e por baixo)
        ("g_clamp_ra", (11.75, 35.0, -7.5), (3.5, 3.0, 3.5), (10, 25, 15)),
        ("g_clamp_rb", (11.0, 30.5, -9.0), (2.5, 2.0, 2.5), (0, 35, 20)),
        ("g_clamp_la", (-11.75, 27.0, -7.5), (3.5, 3.0, 3.5), (-12, -25, 12)),
        ("g_clamp_lb", (-11.0, 23.5, -8.5), (2.5, 2.5, 2.5), (0, -35, 25)),
        # em volta dos raios de trás
        ("g_back_r", (8.0, 30.0, 10.0), (5.0, 4.0, 3.0), (0, 40, 12)),
        ("g_back_l", (-8.5, 30.5, 9.5), (4.5, 5.0, 3.0), (0, -42, 8)),
        # no alto, abraçando a cinta
        ("g_top_a", (2.0, 43.0, -1.0), (4.0, 2.0, 5.0), (0, 18, -13)),
        ("g_top_b", (-0.5, 42.5, 6.0), (5.0, 2.0, 3.5), (-30, -10, -8)),
        # papos pesados embaixo
        ("g_belly_a", (0.0, 17.0, 2.0), (11.0, 3.0, 11.0), (0, 20, 3)),
        ("g_belly_b", (-3.0, 15.0, 3.0), (6.0, 2.5, 6.0), (0, -18, -6)),
        ("g_belly_c", (4.0, 15.5, -1.0), (4.5, 2.0, 4.5), (6, 30, 8)),
        ("g_side_r", (12.0, 21.0, -1.0), (2.5, 4.0, 6.0), (0, 0, -22)),
        ("g_side_l", (-12.5, 34.0, 4.0), (2.5, 5.0, 6.0), (0, 12, 18)),
    )
    for name, (x, y, z), (w, h, d), rot in G:
        box(m, "body", name, (x - w / 2, y - h / 2, z - d / 2), (x + w / 2, y + h / 2, z + d / 2), "flesh",
              pivot=(x, y, z), rot=rot)
    # olhos cegos, costurados na carne: um calombo com a fenda fechada
    for i, ((x, y, z), yaw) in enumerate((((12.75, 31.0, 4.0), -75), ((-13.0, 28.0, -1.0), 82),
                                          ((7.0, 41.0, -6.5), -25), ((-6.5, 20.0, 9.5), 145))):
        box(m, "body", f"blind{i}", (x - 1.5, y - 1.25, z - 0.75), (x + 1.5, y + 1.25, z + 0.75), "blind",
              pivot=(x, y, z), rot=(0, yaw, 8 if i % 2 else -10))


def stalks(m):
    for k, (name, start, direction, length, bend) in enumerate(STALKS):
        d = np.asarray(direction, float)
        d /= np.linalg.norm(d)
        # raiz grossa: um colar de carne onde a haste sai
        dyn = m.bone(f"{name}_dyn", "body", start)
        names = m.taper_chain(dyn, name, start, direction, 6, 3.5, 1.5, bend=bend, paint="stalk", length=length)
        b1 = names[0]
        for cube in m.cubes:
            if cube.bone in names and cube.name.endswith(":seg"):
                cube.to = (cube.to[0], cube.to[1] + 0.5, cube.to[2])
        x, y, z = start
        box(m, b1, f"{name}_collar", (x - 2.25, y - 0.5, z - 2.25), (x + 2.25, y + 1.75, z + 2.25), "flesh")
        # o olho na ponta, alinhado com o mundo (olhando para a frente)
        seg = [snap(length / 6)] * 6
        tip = np.array([x, y + sum(seg), z])
        eb = m.bone(f"{name}_eye", names[-1], tuple(tip))
        m.hang(eb)
        tx, ty, tz = tip
        box(m, eb, f"{name}_bulb", (tx - 2.0, ty - 1.75, tz - 2.0), (tx + 2.0, ty + 1.75, tz + 1.5), "bulb")
        box(m, eb, f"{name}_bulb_back", (tx - 1.5, ty - 1.25, tz + 1.5), (tx + 1.5, ty + 1.25, tz + 2.25), "bulb")
        box(m, eb, f"{name}_ball", (tx - 1.5, ty - 1.25, tz - 2.5), (tx + 1.5, ty + 1.25, tz - 2.0), "ray_eye")
        lid = m.bone(f"{name}_lid", eb, (tx, ty + 1.0, tz - 1.0))
        box(m, lid, f"{name}_lid_top", (tx - 2.25, ty + 0.75, tz - 3.0), (tx + 2.25, ty + 2.25, tz - 1.0), "lid")
        box(m, eb, f"{name}_lid_bot", (tx - 1.75, ty - 2.25, tz - 2.75), (tx + 1.75, ty - 1.25, tz - 1.0), "lid")


# nome -> (osso pai, ponto de onde pende, número de elos, ponta)
CHAINS = {
    "chain_1": ("ring_b", 122, 9, "shackle"),
    "chain_2": ("ring_d", 288, 7, "broken"),
    "chain_3": ("ring_a", 78, 5, "broken"),
    "chain_4": ("ring_c", 214, 8, "shackle"),
}
CHAIN_BONES = {}
CHAINS_ALL = ("chain_1", "chain_2", "chain_3", "chain_4", "chain_5")


def link_chain(m, name, parent, start, n, end):
    x, y, z = start
    par = m.bone(f"{name}_mount", parent, start)
    m.hang(par)
    bones = []
    for i in range(n):
        y0 = y - i * 1.75
        d = m.bone(f"{name}_d{i + 1}", par, (x, y0, z))
        b = m.bone(f"{name}_{i + 1}", d, (x, y0, z))
        # argolas em planos alternados e bem sobrepostas: de qualquer lado a corrente fica quase contínua
        if i % 2 == 0:
            m.card(b, f"{b}_link", (x - 1.25, y0 - 2.5, z), (x + 1.25, y0 + 0.5, z), "link")
        else:
            m.card(b, f"{b}_link", (x, y0 - 2.5, z - 1.25), (x, y0 + 0.5, z + 1.25), "link")
        if i < n - 1:                      # pino na junção: de quina, a corrente não se parte
            box(m, b, f"{b}_pin", (x - 0.25, y0 - 3.25, z - 0.25), (x + 0.25, y0 - 2.25, z + 0.25), "rivet")
        bones.append(b)
        par = b
    yb = y - n * 1.75 - 0.25
    if end == "shackle":                      # grilhão aberto
        for tag, (x0, x1, y0, y1) in (("t", (-2.0, 2.0, -0.5, 0.5)), ("a", (-2.0, -1.0, -3.5, -0.5)),
                                      ("c", (1.0, 2.0, -2.5, -0.5)), ("b", (-1.0, 1.0, -3.5, -2.5))):
            box(m, par, f"{name}_sh{tag}", (x + x0, yb + y0, z - 0.75), (x + x1, yb + y1, z + 0.75), "iron")
    else:                                     # elo arrebentado: um gancho
        box(m, par, f"{name}_hk", (x - 0.25, yb - 1.0, z - 0.25), (x + 0.25, yb + 0.5, z + 0.25), "rivet")
        box(m, par, f"{name}_hk2", (x + 0.25, yb - 1.0, z - 0.25), (x + 1.25, yb - 0.5, z + 0.25), "rivet")
    CHAIN_BONES[name] = bones


def chains(m):
    for name, (parent, a, n, end) in CHAINS.items():
        x, z = (RING_R + 0.25) * math.sin(math.radians(a)), -(RING_R + 0.25) * math.cos(math.radians(a))
        link_chain(m, name, parent, (round(x, 3), CY - 1.0, round(z, 3)), n, end)
    link_chain(m, "chain_5", "body", (3.0, 15.0, 5.0), 4, "broken")


def seals(m):
    """Selos de contenção: tira de pergaminho presa por um bolo de cera, a ponta de baixo rasgada."""
    S = (("seal_1", "ring_a", 68, 3.5, 9.0), ("seal_2", "ring_d", 296, 3.0, 11.0), ("seal_3", "ring_c", 190, 3.5, 7.0))
    for name, parent, a, w, ln in S:
        x, z = (RING_R + 1.25) * math.sin(math.radians(a)), -(RING_R + 1.25) * math.cos(math.radians(a))
        x, z = round(x, 3), round(z, 3)
        mount = m.bone(f"{name}_mount", parent, (x, CY, z))
        m.hang(mount)
        b = m.bone(name, mount, (x, CY, z))
        side = abs(math.sin(math.radians(a))) > 0.7          # a tira olha para fora do aro
        box(m, b, f"{name}_wax", (x - 1.25, CY - 1.25, z - 1.25), (x + 1.25, CY + 1.25, z + 1.25), "wax")
        if side:
            ox = x + (0.75 if x > 0 else -0.75)
            m.card(b, f"{name}_paper", (ox, CY - ln, z - w / 2), (ox, CY - 0.5, z + w / 2), "seal")
        else:
            oz = z + (0.75 if z > 0 else -0.75)
            m.card(b, f"{name}_paper", (x - w / 2, CY - ln, oz), (x + w / 2, CY - 0.5, oz), "seal")


def geometry(m):
    m.bone("root", None, (0, 0, 0))
    m.bone("lean", "root", (0, CY, 0))
    m.bone("body", "lean", (0, CY, 0))
    sphere(m)
    eyeball(m)
    lids(m)
    mouth(m)
    ring(m)
    growths(m)
    stalks(m)
    chains(m)
    seals(m)
    m.preview = {"view": (35, 12), "size": (420, 420), "scale": 6.0, "center": (0, 29, 0)}


# ======================================================================================== pintura

def paint(m):
    # carne = Mácula dessaturada; o rosa vivo (Ferida) fica para os olhos
    m.ramp("carne", "macula", chroma=0.48, light=0.115, warm=0.12)
    m.ramp("palida", "macula", chroma=0.22, light=0.22, warm=0.5)
    m.ramp("ferrugem", "ferro", chroma=0.8, light=-0.045)
    m.ramp("dentes", "pergaminho", chroma=0.6, light=-0.05)
    m.ramp("papel_selo", "pergaminho", chroma=0.8, light=-0.07)
    fm = m.face_material

    def P(col, mask=None, glow=None, alpha=None):
        return Paint(rgb=to_rgb(col), mask=mask, glow=glow, alpha=alpha)

    def flat(rgb, like):
        return np.broadcast_to(lab_of(rgb), like.shape + (3,))

    def form(c, ao=0.13, width=1.0):
        up = float(c["n"][1])
        return 1.3 * edge_ao(c, ao / 1.3, width) * (1 - 0.7 * max(up, 0.0)) + face_shade(c, 0.05, -0.16)

    def skin(c, base=0.50, socket=True):
        """Carne: manchas grandes, poros em placas, veias finas e rugas em volta da órbita."""
        wx, wy, wz = c["wx"], c["wy"], c["wz"]
        blot = fbm3(wx, wy, wz, 0.20, 3, seed=3) - 0.5
        f1, f2, cid = worley3(wx, wy, wz, 0.42, seed=11)
        v = base + 0.30 * blot + 0.07 * (cid - 0.5) + grain(c, 5, 0.025)
        col = ramp_color(c, "carne", np.clip(v, 0, 1))
        belly = smoothstep(CY - 4, CY - 14, wy)
        col = mix(col, ramp_color(c, "palida", np.clip(v + 0.05, 0, 1)), 0.65 * belly)
        patch = smoothstep(0.56, 0.72, fbm3(wx, wy, wz, 0.13, 3, seed=29))
        col = mix(col, ramp_color(c, "palida", np.clip(v - 0.12, 0, 1)), 0.45 * patch)
        pore = ((f2 - f1) < 0.07) & (fbm3(wx, wy, wz, 0.25, 2, seed=41) > 0.5)
        col = shade(col, -0.16 * pore)
        vein = np.abs(fbm3(wx, wy, wz, 0.22, 2, seed=57) - 0.5) < 0.022
        col = np.where(vein[..., None], tint(shade(col, -0.10), lab_of((92, 34, 74)), 0.6), col)
        # rugas concêntricas em volta do olho: puxam o olhar para o centro
        d = np.hypot(wx, (wy - EYE_Y) * 1.08)
        front = smoothstep(-3.0, -9.0, wz) * smoothstep(17.0, 9.0, d) * (1.0 if socket else 0.0)
        warp = 1.6 * (fbm3(wx, wy, wz, 0.3, 2, seed=63) - 0.5)
        fold = np.cos((d + warp) * 2.5)
        col = shade(col, front * (-0.20 * smoothstep(0.55, 1.0, fold) + 0.07 * smoothstep(0.5, 1.0, -fold)))
        col = shade(col, -0.34 * smoothstep(12.0, 7.5, d) * smoothstep(-3.0, -9.0, wz) * (1.0 if socket else 0.0))
        return col

    def soft(c):
        """A luz do jogo clareia os topos: escurece-os para os degraus da esfera sumirem."""
        return -0.13 * max(float(c["n"][1]), 0.0)

    @fm("flesh")
    def _(c):
        return flesh_paint(c, shade(skin(c), form(c, 0.05, 0.8) + soft(c)))

    def cracks(c):
        """Fendas da fase 2: bordas de células deformadas (conectadas) -> (máscara do miolo, máscara da borda)."""
        wx, wy, wz = c["wx"], c["wy"], c["wz"]
        warp = 2.2 * (fbm3(wx, wy, wz, 0.35, 2, seed=101) - 0.5)
        f1, f2, _ = worley3(wx + warp, wy - warp, wz + warp, 0.17, seed=103)
        e = f2 - f1
        area = fbm3(wx, wy, wz, 0.11, 2, seed=107) > 0.42
        return (e < 0.032) & area, (e < 0.095) & area

    def flesh_paint(c, col):
        """A carne pronta; na fase 2 ganha as fendas acesas (vão para o glowmask)."""
        if not PHASE["p2"]:
            return P(col)
        core, rim = cracks(c)
        col = tint(col, lab_of((120, 26, 74)), 0.18)
        col = np.where(rim[..., None], tint(shade(col, -0.12), lab_of((150, 30, 90)), 0.7), col)
        col = np.where(core[..., None], flat((255, 112, 190), c["fy"]), col)
        return P(col, glow=core)

    @fm("brow")
    def _(c):
        col = skin(c, 0.52, socket=False)
        col = shade(col, -0.18 * (np.cos(c["wx"] * 1.9 + c["wy"] * 1.1) > 0.75) - 0.22 * (c["fy"] < 0.2))
        return flesh_paint(c, shade(col, form(c, 0.16, 1.0) + soft(c)))

    @fm("stalk")
    def _(c):
        wy, fy = c["wy"], c["fy"]
        idx = int(c["cube"].name.split(":")[0].rsplit("_", 1)[1])
        col = skin(c, 0.55 + 0.03 * idx)
        ringed = np.cos(c["Y"] * 2.9) > 0.55                         # anéis como os de uma minhoca
        col = shade(col, -0.17 * ringed + 0.06 * (np.cos(c["Y"] * 2.9) < -0.6))
        return flesh_paint(c, shade(col, form(c, 0.12, 0.8)))

    @fm("lid")
    def _(c):
        col = skin(c, 0.68, socket=False)
        up = float(c["n"][1])
        if abs(up) < 0.5:                                            # dobras horizontais na frente da pálpebra
            col = shade(col, -0.15 * (np.cos(c["wy"] * 3.3 + 0.35 * c["wx"]) > 0.7))
            top = c["cube"].name.startswith("lt") or c["cube"].name.endswith("lid_top")
            edge = c["fy"] if top else 1 - c["fy"]                   # 0 na borda que encosta no olho
            rim = edge * c["cube"].size[1] < 0.75
            col = np.where(rim[..., None], tint(shade(col, 0.28), lab_of((196, 110, 132)), 0.55), col)   # borda úmida
        if c["cube"].name.startswith("lt_") and abs(up) < 0.5:
            col = shade(col, -0.28 * smoothstep(37.6, 39.0, c["wy"]))
        return flesh_paint(c, shade(col, form(c, 0.15, 0.9)))

    @fm("lip")
    def _(c):
        col = skin(c, 0.48)
        col = tint(col, lab_of((118, 42, 68)), 0.48)
        crease = np.cos(c["wx"] * 3.4 + 1.5 * fbm3(c["wx"], c["wy"], c["wz"], 0.6, 2, seed=2)) > 0.72
        return P(shade(col, form(c, 0.16, 0.8) - 0.16 * crease))

    @fm("maw")
    def _(c):
        n = fbm3(c["wx"], c["wy"], c["wz"], 0.5, 2, seed=8)
        col = mix(lab_of((17, 8, 16)), lab_of((66, 20, 38)), np.clip((n - 0.4) * 2.2, 0, 1))
        col = shade(col, -0.25 * smoothstep(3.5, 0.0, np.abs(c["wx"])))                   # a garganta
        return P(col)

    @fm("tooth")
    def _(c):
        tip = c["cube"].name.endswith("_t")
        upper = c["cube"].name.startswith("tu")
        f = (1 - c["fy"]) if upper else c["fy"]                      # 0 na gengiva, 1 na ponta
        v = 0.30 + 0.45 * f + (0.20 if tip else 0.0) + grain(c, 9, 0.06)
        col = ramp_color(c, "dentes", np.clip(v, 0, 1))
        if not tip:
            col = tint(col, lab_of((110, 70, 42)), 0.5 * smoothstep(0.7, 0.0, f))
        return P(col)

    @fm("eyeball")
    def _(c):
        dx, dy = c["wx"], c["wy"] - EYE_Y
        d = np.hypot(dx, dy)
        ang = np.arctan2(dy, dx)
        n = fbm3(c["wx"], c["wy"], c["wz"], 0.55, 3, seed=71)
        # esclera escura e opaca, com veias que entram pelas bordas
        col = mix(lab_of((26, 14, 28)), lab_of((62, 36, 54)), np.clip((n - 0.35) * 2, 0, 1))
        veins = (np.abs(np.sin(ang * 6 + 5 * (n - 0.5))) < 0.16) & (d > IRIS_R + 0.4)
        col = np.where(veins[..., None], flat((112, 38, 66), d), col)
        # íris: aro escuro, fibras radiais violeta-rosadas e um anel quente junto à pupila
        fib = 0.5 + 0.5 * np.sin(ang * 17 + 7 * (fbm3(dx, dy, dx * 0, 0.9, 2, seed=73) - 0.5))
        r = np.clip((d - PUPIL_R) / (IRIS_R - PUPIL_R), 0, 1)
        iris = mix(lab_of((222, 84, 160)), lab_of((74, 18, 76)), smoothstep(0.0, 0.8, r))
        iris = shade(iris, 0.45 * (fib - 0.62))
        e = np.hypot(dx * 1.7, dy * 0.85)                              # o anel quente acompanha a fenda
        hot = e < 3.7
        iris = np.where(hot[..., None], mix(lab_of((255, 190, 214)), iris, smoothstep(2.2, 3.7, e)), iris)
        inside = d < IRIS_R
        col = np.where(inside[..., None], iris, col)
        limb = (d >= IRIS_R) & (d < IRIS_R + 0.75)
        col = np.where(limb[..., None], flat((14, 6, 18), d), col)
        col = shade(col, -0.30 * smoothstep(1.0, 5.0, dy) * smoothstep(EYE_R - 3.5, EYE_R, d))    # sombra da pálpebra
        if abs(float(c["n"][2])) < 0.5:                              # laterais das faixas: sempre escuras no aro
            col = shade(col, -0.18 * smoothstep(IRIS_R - 1, EYE_R, d))
        if PHASE["p2"]:                  # fase 2: esclera injetada e a íris inteira acesa
            red = (np.abs(np.sin(ang * 9 + 7 * (n - 0.5))) < 0.24) & ~inside
            col = np.where(red[..., None], flat((214, 48, 108), d), col)
            col = np.where(inside[..., None], tint(shade(col, 0.16), lab_of((255, 96, 176)), 0.25), col)
            return P(col, glow=(inside & (r < 0.9)) | red)
        return P(col, glow=inside & (r < 0.62))

    @fm("pupil")
    def _(c):
        dx, dy = c["wx"] + 0.25, c["wy"] - (EYE_Y + 0.75)
        col = flat((8, 3, 10), c["fy"])
        spark = (np.abs(dx) < 0.5) & (np.abs(dy) < 0.45) & (float(c["n"][2]) < -0.5)    # o brilho que dá vida
        col = np.where(spark[..., None], flat((255, 240, 248), c["fy"]), col)
        return P(col, glow=spark)

    @fm("bulb")
    def _(c):
        return P(shade(skin(c, 0.50), form(c, 0.16, 0.9)))

    @fm("ray_eye")
    def _(c):
        ray = ray_of(c["cube"].bone)
        base = lab_of(RAYS[ray])
        a, b = c["fx"] - 0.5, c["fy"] - 0.5
        col = mix(shade(base, 0.08) * np.ones(a.shape + (3,)), shade(base, -0.28) * np.ones(a.shape + (3,)),
                  smoothstep(0.35, 0.95, np.hypot(a * 1.7, b * 1.9)))
        pupil = (np.abs(a) < 0.17) & (np.abs(b) < 0.21)
        col = np.where(pupil[..., None], flat((12, 5, 14), a), col)
        corner = (np.abs(a) > 0.34) & (np.abs(b) > 0.28)
        col = np.where(corner[..., None], flat((40, 18, 36), a), col)
        spark = (np.abs(a - 0.16) < 0.09) & (np.abs(b - 0.2) < 0.13)
        col = np.where(spark[..., None], flat((255, 252, 246), a), col)
        front = float(c["n"][2]) < -0.5
        if not front:
            col = flat((30, 14, 30), a)
        return P(col, glow=~pupil & ~corner & front)

    @fm("blind")
    def _(c):
        col = skin(c, 0.62)
        a, b = c["fx"], c["fy"]
        if c["face"] == "north":
            lid_line = np.abs(b - 0.5 + 0.35 * (a - 0.5) ** 2 * 2 - 0.05) < 0.11
            stitch = (np.abs(b - 0.5) < 0.30) & (np.mod(a * c["w"], 3) < 1) & (a > 0.15) & (a < 0.85)
            col = shade(col, 0.10 * smoothstep(0.5, 0.0, np.hypot(a - 0.5, b - 0.5)))
            col = np.where((lid_line | stitch)[..., None], flat((30, 12, 28), a), col)
        return P(shade(col, form(c, 0.20, 0.8)))

    def iron_col(c, base=0.50):
        wx, wy, wz = c["wx"], c["wy"], c["wz"]
        n = fbm3(wx, wy, wz, 0.45, 3, seed=81)
        v = base + 0.34 * (n - 0.5) + grain(c, 83, 0.035)
        col = ramp_color(c, "ferrugem", np.clip(v, 0, 1))
        rust = smoothstep(0.53, 0.66, fbm3(wx, wy, wz, 0.30, 4, seed=87))
        rc = mix(lab_of((78, 40, 30)), lab_of((142, 74, 36)), np.clip(fbm3(wx, wy, wz, 1.1, 2, seed=89) * 1.6 - 0.3, 0, 1))
        col = mix(col, rc, 0.85 * rust)
        pit = (worley3(wx, wy, wz, 0.9, seed=91)[0] < 0.20)
        return shade(col, -0.14 * pit)

    @fm("iron")
    def _(c):
        col = iron_col(c)
        e = (c["edge"] < 1) & (float(c["n"][1]) > 0.4) if c["w"] > 2 and c["h"] > 2 else np.zeros(c["fy"].shape, bool)
        col = shade(col, 0.16 * e)                                    # fio de luz na quina de cima
        return P(shade(col, form(c, 0.10, 0.7)))

    @fm("rivet")
    def _(c):
        return P(shade(iron_col(c, 0.74), form(c, 0.10, 0.5)))

    @fm("link")
    def _(c):
        s = c["cube"].size
        a = c["fz"] if s[0] == 0 else c["fx"]
        b = c["fy"]
        d = np.sqrt(((a - 0.5) * 2) ** 2 + ((b - 0.5) * 2) ** 2 * 0.9)
        inner = ((a - 0.5) * 2 / 0.42) ** 2 + ((b - 0.5) * 2 / 0.55) ** 2
        alpha = (d < 1.08) & (inner > 1.0)
        col = shade(iron_col(c, 0.60), 0.12 * (b - 0.5) + 0.08 * (a < 0.3))
        return P(col, alpha=alpha)

    @fm("wax")
    def _(c):
        a, b = c["fx"], c["fy"]
        col = mix(lab_of((92, 30, 22)), lab_of((164, 62, 34)), np.clip(0.2 + 0.7 * b + grain(c, 93, 0.12), 0, 1))
        cross = (np.abs(a - 0.5) < 0.12) | (np.abs(b - 0.55) < 0.12)
        col = shade(col, -0.22 * (cross & (a > 0.15) & (a < 0.85) & (b > 0.1) & (b < 0.9)))
        return P(shade(col, form(c, 0.18, 0.7)))

    @fm("seal")
    def _(c):
        s = c["cube"].size
        a = c["fz"] if s[0] == 0 else c["fx"]
        b = c["fy"]
        stain = fbm3(c["wx"], c["wy"], c["wz"], 0.5, 3, seed=95)
        col = ramp_color(c, "papel_selo", np.clip(0.62 + 0.35 * (stain - 0.5) + 0.10 * b, 0, 1))
        col = tint(col, lab_of((106, 72, 44)), 0.5 * smoothstep(0.45, 0.0, b))
        row = np.mod(c["wy"], 2.0) < 0.5
        glyph = row & (np.abs(a - 0.5) < 0.30) & (worley3(c["wx"], c["wy"], c["wz"], 1.4, seed=97)[2] > 0.35) & (b < 0.86)
        col = np.where(glyph[..., None], flat((70, 34, 30), a), col)
        alpha = ragged(c, b * 2.2 - 0.25 * np.abs(a - 0.5), 0.22, seed=99, roughness=0.22)
        return P(col, alpha=alpha)


# ======================================================================================== luz

def halos(m):
    # curto e à frente das pálpebras: o brilho de verdade é desenhado pelo jogo
    m.halo("eye", offset=(0, 0, -6.0), radius=7.0, color=(214, 82, 170), alpha=0.22, pulse=0.18, period=3.2,
           toward_camera=3)
    for name, *_ in STALKS:
        m.halo(f"{name}_eye", offset=(0, 0, -3.0), radius=3.0, color=RAYS[ray_of(name)], alpha=0.35, pulse=0.2,
               period=2.2, toward_camera=1.5)


# ======================================================================================== animação
# Quem mexe em quê (é o que deixa os três sistemas conviverem no jogo):
#   * fase (controlador "phase": phase1 / phase_break / phase2): squint_*, ring_*, band_back, *_mount;
#   * física no cliente (model.dangle do JSON): lean, stalk_*_dyn, chain_*_d*;
#   * animações do corpo (controlador "main"): todo o resto. Nunca tocam nos dois grupos acima.
# Tempos de impacto: UMA constante por golpe, usada na animação e no JSON.

TICKS = lambda sec: int(round(sec * 20))
LAG_TICKS = 2                                    # a transição do controlador atrasa a animação na tela
HIT_TICK = lambda sec: TICKS(sec) + LAG_TICKS

RAY_LOCK, RAY_FIRE, RAY_LEN = 0.60, 0.90, 1.40
VOLLEY_FIRES, VOLLEY_LEN = (1.00, 1.55), 2.00
RAY_LOCK_BEFORE = 0.30                           # a mira trava 0,3 s antes do disparo
FAN_FIRES, FAN_LEN = tuple(round(1.10 + 0.50 * i, 2) for i in range(6)), 4.20
# fase 2: dois raios por golpe. O segundo trava a mira logo depois do disparo do primeiro: são dois desvios seguidos
TWIN_FIRES, TWIN_LEN = (0.70, 1.05), 1.50
TWINS = {"twin_a": ("stalk_wound_l", "stalk_weight_r"), "twin_b": ("stalk_wound_r", "stalk_wither"),
         "twin_c": ("stalk_weight_l", "stalk_repel")}
PHASE2_COOLDOWN = 0.45                           # intervalo entre golpes na fase 2
BITE_HIT, BITE_LEN = 0.70, 1.20
LASH_HIT, LASH_LEN = 0.80, 1.60
BEAM_START, BEAM_END, BEAM_LEN = 1.50, 4.50, 5.70
BREAK_BURST, BREAK_LEN = 1.40, 3.00
WAKE_LEN, RECOVER_LEN = 3.00, 2.00
WALK_STRIDE, WALK_CYCLE = 2.0, 2.0              # voa: blocos por ciclo informados à mão
RUN_STRIDE, RUN_CYCLE = 3.2, 1.1

SQUINT_TOP, SQUINT_BOTTOM = -13.0, 12.0         # fase 1: o olho meio fechado
SHUT_TOP, SHUT_BOTTOM = -15.0, 15.0             # soma com a fase 1: fechado de vez

RAY_STALKS = {"ray_wound": ("stalk_wound_r", "wound"), "ray_weight": ("stalk_weight_l", "weight"),
              "ray_wither": ("stalk_wither", "wither"), "ray_repel": ("stalk_repel", "repel")}
VOLLEY_STALKS = ("stalk_wound_l", "stalk_weight_r")
FAN_ORDER = ("stalk_weight_l", "stalk_wound_l", "stalk_wound_r", "stalk_weight_r", "stalk_repel", "stalk_wither")
STALK_NAMES = tuple(n for n, *_ in STALKS)


def _segs(name):
    return [f"{name}_{i}" for i in range(1, 7)]


def _chain_bones(m, name):
    out, i = [], 1
    while f"{name}_{i}" in m.bones:
        out.append(f"{name}_{i}")
        i += 1
    return out


def _euler(R):
    y = math.degrees(math.asin(max(-1.0, min(1.0, -R[2, 0]))))
    x = math.degrees(math.atan2(R[2, 1], R[2, 2]))
    z = math.degrees(math.atan2(R[1, 0], R[0, 0]))
    return np.array([x, y, z])


def _wrap(v):
    return (np.asarray(v) + 180.0) % 360.0 - 180.0


def _eye_level(m, eye, pose):
    """Delta de rotação que deixa o olho da haste olhando para a frente do mob, apesar da pose das hastes."""
    fk = FK(m)
    chain = fk.chain(eye)
    body = chain.index("body") + 1
    Rp = np.eye(3)
    for n in chain[body:-1]:
        Rp = Rp @ rot3(np.add(m.bones[n].rot, pose.get((n, "rotation"), 0.0)))
    return _wrap(_euler(Rp.T) - np.array(m.bones[eye].rot))


_AIM_CACHE = {}


def aim_pose(m, name, target_dir, reach=0.92, straighten=0.65):
    """Pose de tiro de uma haste: desenrola os segmentos e gira a raiz até a ponta ir para target_dir; o olho
    fica virado para a frente. -> {osso: rotação (delta)}."""
    key = (name, tuple(target_dir), reach, straighten)
    if key in _AIM_CACHE:
        return _AIM_CACHE[key]
    start = np.array(next(s for n, s, *_ in STALKS if n == name), float)
    length = next(l for n, _, _, l, _ in STALKS if n == name)
    d = np.array(target_dir, float)
    target = start + d / np.linalg.norm(d) * length * reach
    segs = _segs(name)
    pose = {}
    for b in segs[1:]:
        pose[(b, "rotation")] = -straighten * np.array(m.bones[b].rot, float)
    root = np.zeros(3)
    fk = FK(m)
    eye = f"{name}_eye"

    def err(r):
        pose[(segs[0], "rotation")] = r
        return float(np.linalg.norm(fk.point(eye, pose) - target)) + 0.004 * float(np.linalg.norm(r))

    best = err(root)
    step = 40.0
    while step > 0.4:
        moved = False
        for axis in range(3):
            for sign in (1, -1):
                cand = root.copy()
                cand[axis] += sign * step
                e = err(cand)
                if e < best - 1e-6:
                    root, best, moved = cand, e, True
        if not moved:
            step *= 0.5
    pose[(segs[0], "rotation")] = root
    pose[(eye, "rotation")] = _eye_level(m, eye, pose)
    out = {b: np.round(v, 2) for (b, _), v in pose.items()}
    _AIM_CACHE[key] = out
    return out


def _forward_dir(name, spread=0.55, up=0.16):
    x = next(s for n, s, *_ in STALKS if n == name)[0]
    y = next(s for n, s, *_ in STALKS if n == name)[1]
    sx = 1 if x > 0 else -1
    if y < 30:                                              # as de baixo saem mais para o lado, livres da boca
        return (sx * 0.85, -0.05, -0.75)
    return (sx * spread, up, -1.0)


def stalk_life(m, a, L, amp=1.0, cycles=1, blink=True, look=1.0):
    """Cada haste no seu ritmo: onda que corre da raiz à ponta, o olho procura e pisca."""
    w = TAU / L
    for k, name in enumerate(STALK_NAMES):
        ph = k * 2.4
        c = cycles + (1 if k % 3 == 1 else 0)
        for i, b in enumerate(_segs(name)):
            a.add(b, "rot", lambda t, i=i, ph=ph, c=c: (
                amp * (2.2 + 0.35 * i) * math.sin(w * c * t - 0.75 * i + ph),
                amp * 1.4 * math.sin(w * cycles * t - 0.6 * i + ph * 1.7),
                amp * (1.8 + 0.3 * i) * math.sin(w * c * t - 0.65 * i + ph + 1.9)))
        a.add(f"{name}_eye", "rot", lambda t, ph=ph: (
            look * 9 * math.sin(w * t + ph * 1.3), look * 16 * math.sin(w * (cycles + 1) * t + ph), 0.0))
        if blink:
            t0 = (0.31 + 0.137 * ((k * 5) % 6)) * L % (L - 0.3) + 0.12
            a.add(f"{name}_lid", "rot", lambda t, t0=t0: (-46 * max(0.0, 1 - abs(t - t0) / 0.10), 0.0, 0.0))


def chain_sway(m, a, L, amp=2.5, cycles=1):
    """Balanço próprio das correntes (o arrasto pelo voo é a física do cliente)."""
    w = TAU / L
    for k, name in enumerate(CHAINS_ALL):
        for i, b in enumerate(_chain_bones(m, name)):
            a.add(b, "rot", lambda t, i=i, k=k: (amp * 0.6 * math.sin(w * cycles * t - 0.55 * i + k * 1.9), 0.0,
                                                 amp * math.sin(w * cycles * t - 0.5 * i + k * 2.7)))
    for k, name in enumerate(("seal_1", "seal_2", "seal_3")):
        a.add(name, "rot", lambda t, k=k: (amp * 1.6 * math.sin(w * cycles * t + k * 2.1), 0.0,
                                           amp * 1.2 * math.sin(w * (cycles + 1) * t + k)))


def chain_follow(m, a, driver, gain=1.0, stiffness=38, damping=3.6):
    """Pêndulo: as correntes atrasam e passam do ponto quando o corpo se mexe (pouco amortecidas)."""
    for name in CHAINS_ALL:
        follow_through(a, _chain_bones(m, name), driver, stiffness=stiffness, damping=damping, gain=gain,
                       lag=0.055, axis=(1, 0, 1))
    for name in ("seal_1", "seal_2", "seal_3"):
        follow_through(a, [name], driver, stiffness=30, damping=3.0, gain=gain * 1.3, axis=(1, 0, 1))


def _body_driver(a, k=0.35, kp=2.2):
    """O que as correntes sentem: o contrário do giro do corpo e do avanço (posição z -> balanço em X)."""
    def fn(t):
        r = a.track("body", "rot").value(t)
        p = a.track("body", "pos").value(t)
        p0 = a.track("body", "pos").value(max(0.0, t - 0.08))
        v = (p - p0)
        return np.array([-k * r[0] + kp * v[2] * 4, 0.0, -k * r[2] - k * 0.5 * r[1] - kp * v[0] * 4])
    return fn


def _gravity(m, a):
    """As correntes ficam no prumo quando o corpo inclina: o primeiro elo desfaz o giro do corpo."""
    for name in CHAINS_ALL:
        b = f"{name}_1"
        a.add(b, "rot", lambda t: (-a.track("body", "rot").value(t)[0], 0.0, -a.track("body", "rot").value(t)[2]))


def pose_keys(a, poses, t, ease="inout", scale=1.0):
    """Põe a mesma chave de rotação em vários ossos: poses = {osso: rotação}."""
    for b, v in poses.items():
        a.key(b, "rot", t, tuple(np.asarray(v) * scale), ease)


def zero_keys(a, bones, t, ease="inout"):
    for b in bones:
        a.key(b, "rot", t, (0, 0, 0), ease)


def stalk_shot(m, a, name, fire, start=0.0, ready=None, back=None, spread=0.55):
    """Uma haste: estica para a frente, o olho abre e incha, coice no disparo e volta."""
    aim = aim_pose(m, name, _forward_dir(name, spread))
    ready = ready if ready is not None else start + 0.40
    back = back if back is not None else min(a.length - 0.02, fire + 0.45)
    zero_keys(a, aim, start)
    pose_keys(a, aim, ready, "out")
    pose_keys(a, aim, fire - 0.06, "inout")
    kick = {b: v for b, v in aim.items()}
    root = f"{name}_1"
    kick[root] = aim[root] + np.array((11.0, 0.0, 0.0))
    pose_keys(a, kick, fire + 0.07, "hit")
    zero_keys(a, aim, back, "inout")
    eye = f"{name}_eye"
    frames = {start: (1, 1, 1), ready: ((1.22,) * 3, "out"), fire - 0.10: ((1.55,) * 3, "in"),
              fire + 0.06: ((0.85,) * 3, "snap"), back: ((1, 1, 1), "inout")}
    a.keys(eye, "scale", frames)
    a.keys(f"{name}_lid", "rot", {start: (0, 0, 0), ready: ((16, 0, 0), "out"), fire: ((20, 0, 0), "inout"),
                                  back: ((0, 0, 0), "inout")})


def anim_idle(m):
    L = 4.0
    a = m.anim("idle", L, loop=True)
    w = TAU / L
    a.add("body", "pos", lambda t: (0, 0.9 * math.sin(w * t), 0.35 * math.sin(w * t + 1.1)))
    a.add("body", "rot", lambda t: (1.8 * math.sin(w * t + 0.7), 2.5 * math.sin(w * t), 1.5 * math.sin(w * t + 2.1)))
    a.add("body", "scale", lambda t: (0.015 * math.sin(2 * w * t), -0.012 * math.sin(2 * w * t),
                                      0.015 * math.sin(2 * w * t)))
    a.add("jaw", "rot", lambda t: (-3.5 - 3.0 * math.sin(2 * w * t - 0.6), 0, 0))
    # a pupila procura em saltos secos: é o que dá a sensação de ser observado
    a.keys("pupil", "pos", {0: (0, 0, 0), 0.62: (0, 0, 0), 0.70: ((0.9, 0.2, 0), "snap"), 1.55: (0.9, 0.2, 0),
                            1.62: ((-0.8, -0.3, 0), "snap"), 2.40: (-0.8, -0.3, 0), 2.47: ((-0.1, 0.4, 0), "snap"),
                            3.30: (-0.1, 0.4, 0), 3.38: ((0, 0, 0), "snap"), L: (0, 0, 0)})
    a.keys("pupil", "scale", {0: (1, 1, 1), 1.6: (1, 1, 1), 1.75: ((0.72, 1.06, 1), "snap"), 2.6: (0.72, 1.06, 1),
                              3.0: ((1.08, 0.98, 1), "inout"), L: (1, 1, 1)})
    a.keys("lid_top", "rot", {0: (0, 0, 0), 2.90: (0, 0, 0), 3.00: ((-14, 0, 0), "in"), 3.14: ((0, 0, 0), "out"),
                              L: (0, 0, 0)})
    a.keys("lid_bottom", "rot", {0: (0, 0, 0), 2.90: (0, 0, 0), 3.00: ((11, 0, 0), "in"), 3.14: ((0, 0, 0), "out"),
                                 L: (0, 0, 0)})
    stalk_life(m, a, L, amp=1.15)
    chain_sway(m, a, L, amp=2.8)
    _gravity(m, a)


def anim_move(m, name, L, rise, lean_y, wave, cycles, tuck, jaw):
    a = m.anim(name, L, loop=True)
    w = TAU / L
    a.add("body", "pos", lambda t: (0.5 * math.sin(w * t), rise * math.sin(2 * w * t), 0.0))
    a.add("body", "rot", lambda t: (1.5 * math.sin(2 * w * t + 0.8), lean_y * math.sin(w * t),
                                    3.0 * math.sin(w * t + 0.9)))
    a.add("jaw", "rot", lambda t: (-jaw - 2.5 * math.sin(2 * w * t), 0, 0))
    a.add("pupil", "scale", lambda t: (-0.12, 0.04, 0))
    stalk_life(m, a, L, amp=wave, cycles=cycles, blink=False, look=0.5)
    if tuck:                                      # no recuo rápido as hastes se encolhem e apontam à frente
        for st in STALK_NAMES:
            aim = aim_pose(m, st, _forward_dir(st, 1.4, 0.5), reach=0.72, straighten=0.2)
            for b, v in aim.items():
                a.add(b, "rot", lambda t, v=v: tuple(v * tuck))
    chain_sway(m, a, L, amp=3.5 + tuck * 3, cycles=cycles)
    chain_follow(m, a, lambda t: np.array([4.0 * math.sin(2 * w * t), 0.0, 3.5 * math.sin(w * t)]),
                 stiffness=45, damping=5)


def _stalk_closed(m, name):
    """Haste caída, dormindo: pende para os lados e a pálpebra fecha."""
    x, y = next(s for n, s, *_ in STALKS if n == name)[:2]
    sx = 1 if x > 0 else -1
    segs = _segs(name)
    pose = {}
    droop = 11.0 if y > 30 else 4.0
    for i, b in enumerate(segs):
        pose[b] = np.array((-3.0, 0.0, -sx * droop * (0.5 + 0.18 * i)))
    full = {(b, "rotation"): v for b, v in pose.items()}
    pose[f"{name}_eye"] = _eye_level(m, f"{name}_eye", full)
    return pose


def anim_perch(m):
    L = 4.0
    a = m.anim("perch", L, loop=True)
    w = TAU / L
    a.add("body", "pos", lambda t: (0, -2.0 + 0.45 * math.sin(w * t), 0))
    a.add("body", "rot", lambda t: (-5.0 + 0.8 * math.sin(w * t + 0.5), 0, 0))
    a.key("lid_top", "rot", 0, (SHUT_TOP, 0, 0))
    a.key("lid_bottom", "rot", 0, (SHUT_BOTTOM, 0, 0))
    a.key("jaw", "rot", 0, (2.5, 0, 0))
    for name in STALK_NAMES:
        for b, v in _stalk_closed(m, name).items():
            a.key(b, "rot", 0, tuple(v))
        a.key(f"{name}_lid", "rot", 0, (-50, 0, 0))
    chain_sway(m, a, L, amp=0.8)
    _gravity(m, a)


# ordem em que os olhos das hastes abrem no despertar; o som de cada estalo usa os mesmos tempos
WAKE_STALKS = ("stalk_wound_r", "stalk_weight_l", "stalk_wither", "stalk_wound_l", "stalk_repel", "stalk_weight_r")
WAKE_EYE_OPEN = 0.14                             # do começo da haste até a pálpebra estalar aberta
WAKE_ROAR = 2.45                                 # a boca escancara


def _wake_stalk_start(i):
    return 0.30 + 0.23 * i


def anim_wake(m):
    """Os olhos das hastes abrem um a um, o corpo estremece, o central abre por último, acha o jogador e ruge."""
    a = m.anim("wake", WAKE_LEN)
    a.keys("body", "pos", {0: (0, -2.0, 0), 1.60: ((0, -1.4, 0), "inout"), 2.05: ((0, 1.6, 1.5), "out"),
                           2.45: ((0, 2.0, -2.0), "hit"), WAKE_LEN: ((0, 0, 0), "inout")})
    a.keys("body", "rot", {0: (-5, 0, 0), 1.60: ((-4, 0, 0), "inout"), 2.05: ((8, 0, 0), "out"),
                           2.45: ((-6, 0, 0), "hit"), WAKE_LEN: ((0, 0, 0), "inout")})
    a.add("body", "pos", lambda t: (0.7 * math.sin(55 * t) * max(0.0, 1 - abs(t - 1.65) / 0.35), 0, 0))
    a.keys("lid_top", "rot", {0: (SHUT_TOP, 0, 0), 2.05: (SHUT_TOP, 0, 0), 2.12: ((-9, 0, 0), "snap"),
                              2.22: ((SHUT_TOP, 0, 0), "in"), 2.34: ((6, 0, 0), "snap"), WAKE_LEN: ((0, 0, 0), "inout")})
    a.keys("lid_bottom", "rot", {0: (SHUT_BOTTOM, 0, 0), 2.05: (SHUT_BOTTOM, 0, 0), 2.12: ((9, 0, 0), "snap"),
                                 2.22: ((SHUT_BOTTOM, 0, 0), "in"), 2.34: ((-5, 0, 0), "snap"),
                                 WAKE_LEN: ((0, 0, 0), "inout")})
    a.keys("pupil", "scale", {0: (1, 1, 1), 2.30: (1.4, 1.1, 1), 2.50: ((0.45, 1.1, 1), "snap"),
                              WAKE_LEN: ((1, 1, 1), "inout")})
    a.keys("jaw", "rot", {0: (2.5, 0, 0), 2.20: (2.5, 0, 0), WAKE_ROAR: ((-34, 0, 0), "hit"), 2.75: ((-30, 0, 0), "inout"),
                          WAKE_LEN: ((-3.5, 0, 0), "inout")})
    for i, name in enumerate(WAKE_STALKS):
        t0 = _wake_stalk_start(i)
        for b, v in _stalk_closed(m, name).items():
            a.keys(b, "rot", {0: tuple(v), t0: (tuple(v), "inout"), t0 + 0.28: ((0, 0, 0), "settle")})
        a.keys(f"{name}_lid", "rot", {0: (-50, 0, 0), t0 + 0.08: (-50, 0, 0), t0 + 0.14: ((16, 0, 0), "snap"),
                                      t0 + 0.40: ((0, 0, 0), "inout")})
        a.keys(f"{name}_eye", "scale", {0: (1, 1, 1), t0 + 0.08: (1, 1, 1), t0 + 0.16: ((1.4,) * 3, "snap"),
                                        t0 + 0.38: ((1, 1, 1), "inout")})
    chain_sway(m, a, WAKE_LEN, amp=1.2, cycles=2)
    _gravity(m, a)
    chain_follow(m, a, lambda t: np.array([16 * math.sin(40 * t), 0.0, 14 * math.sin(33 * t)])
                 * max(0.0, 1 - abs(t - 1.7) / 0.4) + _body_driver(a)(t), stiffness=60, damping=3.2)


def anim_recover(m):
    L = RECOVER_LEN
    a = m.anim("recover", L)
    a.keys("body", "pos", {0: (0, 0, 0), 1.2: ((0, -2.0, 0), "inout"), L: (0, -2.0, 0)})
    a.keys("body", "rot", {0: (0, 0, 0), 1.2: ((-5, 0, 0), "inout"), L: (-5, 0, 0)})
    a.keys("lid_top", "rot", {0: (0, 0, 0), 1.2: (0, 0, 0), 1.75: ((SHUT_TOP, 0, 0), "inout"), L: (SHUT_TOP, 0, 0)})
    a.keys("lid_bottom", "rot", {0: (0, 0, 0), 1.2: (0, 0, 0), 1.75: ((SHUT_BOTTOM, 0, 0), "inout"),
                                 L: (SHUT_BOTTOM, 0, 0)})
    a.keys("jaw", "rot", {0: (-3.5, 0, 0), 1.0: ((2.5, 0, 0), "inout"), L: (2.5, 0, 0)})
    for i, name in enumerate(STALK_NAMES):
        t0 = 0.15 + 0.13 * i
        for b, v in _stalk_closed(m, name).items():
            a.keys(b, "rot", {0: (0, 0, 0), t0: (0, 0, 0), t0 + 0.7: (tuple(v), "inout"), L: tuple(v)})
        a.keys(f"{name}_lid", "rot", {0: (0, 0, 0), t0 + 0.5: (0, 0, 0), t0 + 0.65: ((-50, 0, 0), "inout"),
                                      L: (-50, 0, 0)})
    _gravity(m, a)
    chain_follow(m, a, _body_driver(a))


def _windup_eye(a, fire, back):
    """O olho central dilata enquanto arma o raio e contrai no disparo."""
    a.keys("pupil", "scale", {0: (1, 1, 1), 0.35: ((1.45, 1.1, 1), "out"), fire - 0.08: ((1.5, 1.1, 1), "inout"),
                              fire + 0.06: ((0.6, 1.0, 1), "snap"), back: ((1, 1, 1), "inout")})
    a.keys("lid_top", "rot", {0: (0, 0, 0), 0.35: ((4, 0, 0), "out"), fire: ((5, 0, 0), "inout"),
                              back: ((0, 0, 0), "inout")})


def anim_ray(m, name, stalk):
    L = RAY_LEN
    a = m.anim(name, L)
    sx = 1 if next(s for n, s, *_ in STALKS if n == stalk)[0] > 0 else -1
    stalk_life(m, a, L, amp=0.35, blink=False, look=0.0)
    stalk_shot(m, a, stalk, RAY_FIRE)
    a.keys("body", "rot", {0: (0, 0, 0), RAY_LOCK: ((5, sx * 9, -sx * 5), "inout"),
                           RAY_FIRE + 0.07: ((9, sx * 5, -sx * 3), "hit"), L: ((0, 0, 0), "inout")})
    a.keys("body", "pos", {0: (0, 0, 0), RAY_LOCK: ((0, 0.6, 0.8), "inout"), RAY_FIRE + 0.07: ((0, 0.9, 2.6), "hit"),
                           L: ((0, 0, 0), "inout")})
    a.keys("jaw", "rot", {0: (-3.5, 0, 0), RAY_LOCK: ((-12, 0, 0), "inout"), RAY_FIRE + 0.05: ((-22, 0, 0), "hit"),
                          L: ((-3.5, 0, 0), "inout")})
    _windup_eye(a, RAY_FIRE, L - 0.1)
    chain_sway(m, a, L, amp=1.5)
    _gravity(m, a)
    chain_follow(m, a, _body_driver(a))


def anim_volley(m):
    L = VOLLEY_LEN
    a = m.anim("volley", L)
    f1, f2 = VOLLEY_FIRES
    s1, s2 = VOLLEY_STALKS
    stalk_life(m, a, L, amp=0.35, blink=False, look=0.0)
    stalk_shot(m, a, s1, f1, back=f1 + 0.55)
    stalk_shot(m, a, s2, f2, start=0.45, ready=0.95, back=L - 0.05)
    a.keys("body", "rot", {0: (0, 0, 0), 0.65: ((5, -14, 6), "inout"), f1 + 0.07: ((9, -9, 4), "hit"),
                           f2 - 0.25: ((5, 14, -6), "inout"), f2 + 0.07: ((9, 9, -4), "hit"), L: ((0, 0, 0), "inout")})
    a.keys("body", "pos", {0: (0, 0, 0), 0.65: ((0, 0.6, 0.8), "inout"), f1 + 0.07: ((0, 0.9, 2.4), "hit"),
                           f2 - 0.25: ((0, 0.8, 1.2), "inout"), f2 + 0.07: ((0, 1.1, 3.0), "hit"),
                           L: ((0, 0, 0), "inout")})
    a.keys("jaw", "rot", {0: (-3.5, 0, 0), 0.7: ((-12, 0, 0), "inout"), f1 + 0.05: ((-20, 0, 0), "hit"),
                          f2 - 0.2: ((-10, 0, 0), "inout"), f2 + 0.05: ((-24, 0, 0), "hit"), L: ((-3.5, 0, 0), "inout")})
    a.keys("pupil", "scale", {0: (1, 1, 1), 0.4: ((1.45, 1.1, 1), "out"), f1 + 0.06: ((0.6, 1, 1), "snap"),
                              f2 - 0.2: ((1.45, 1.1, 1), "inout"), f2 + 0.06: ((0.6, 1, 1), "snap"),
                              L: ((1, 1, 1), "inout")})
    chain_sway(m, a, L, amp=1.5)
    _gravity(m, a)
    chain_follow(m, a, _body_driver(a))


def anim_twin(m, name, stalks):
    """Fase 2: duas hastes de lados opostos armam quase juntas e disparam uma logo depois da outra."""
    L = TWIN_LEN
    f1, f2 = TWIN_FIRES
    a = m.anim(name, L)
    stalk_life(m, a, L, amp=0.35, blink=False, look=0.0)
    stalk_shot(m, a, stalks[0], f1, ready=0.38, back=f1 + 0.40)
    stalk_shot(m, a, stalks[1], f2, start=0.12, ready=0.62, back=L - 0.03)
    sx = 1 if next(s for n, s, *_ in STALKS if n == stalks[0])[0] > 0 else -1
    a.keys("body", "rot", {0: (0, 0, 0), 0.40: ((6, sx * 12, -sx * 6), "inout"),
                           f1 + 0.06: ((10, sx * 7, -sx * 4), "hit"), f2 - 0.12: ((6, -sx * 12, sx * 6), "inout"),
                           f2 + 0.06: ((10, -sx * 7, sx * 4), "hit"), L: ((0, 0, 0), "inout")})
    a.keys("body", "pos", {0: (0, 0, 0), 0.40: ((0, 0.7, 0.9), "inout"), f1 + 0.06: ((0, 0.9, 2.5), "hit"),
                           f2 - 0.12: ((0, 0.8, 1.4), "inout"), f2 + 0.06: ((0, 1.1, 3.1), "hit"),
                           L: ((0, 0, 0), "inout")})
    a.keys("jaw", "rot", {0: (-3.5, 0, 0), 0.40: ((-14, 0, 0), "inout"), f1 + 0.05: ((-24, 0, 0), "hit"),
                          f2 - 0.10: ((-14, 0, 0), "inout"), f2 + 0.05: ((-28, 0, 0), "hit"),
                          L: ((-3.5, 0, 0), "inout")})
    a.keys("pupil", "scale", {0: (1, 1, 1), 0.30: ((1.45, 1.1, 1), "out"), f1 + 0.05: ((0.6, 1, 1), "snap"),
                              f2 - 0.10: ((1.45, 1.1, 1), "inout"), f2 + 0.05: ((0.6, 1, 1), "snap"),
                              L: ((1, 1, 1), "inout")})
    chain_sway(m, a, L, amp=1.8)
    _gravity(m, a)
    chain_follow(m, a, _body_driver(a))


def anim_fan(m):
    """Fase 2: as seis hastes abrem em leque e disparam em sequência."""
    L = FAN_LEN
    a = m.anim("ray_fan", L)
    for i, (stalk, fire) in enumerate(zip(FAN_ORDER, FAN_FIRES)):
        aim = aim_pose(m, stalk, _forward_dir(stalk, 0.95, 0.30))
        zero_keys(a, aim, 0.0)
        pose_keys(a, aim, 0.55 + 0.04 * i, "out")
        pose_keys(a, aim, fire - 0.06, "inout")
        kick = dict(aim)
        kick[f"{stalk}_1"] = aim[f"{stalk}_1"] + np.array((13.0, 0.0, 0.0))
        pose_keys(a, kick, fire + 0.07, "hit")
        pose_keys(a, aim, min(L - 0.4, fire + 0.30), "inout")
        zero_keys(a, aim, L - 0.02, "inout")
        a.keys(f"{stalk}_eye", "scale", {0: (1, 1, 1), 0.6: ((1.2,) * 3, "out"), fire - 0.10: ((1.6,) * 3, "in"),
                                         fire + 0.06: ((0.85,) * 3, "snap"), L: ((1, 1, 1), "inout")})
        a.keys(f"{stalk}_lid", "rot", {0: (0, 0, 0), 0.5: ((18, 0, 0), "out"), L - 0.3: (18, 0, 0),
                                       L: ((0, 0, 0), "inout")})
    stalk_life(m, a, L, amp=0.3, cycles=4, blink=False, look=0.0)
    kicks_r = {0: (0, 0, 0), 0.80: ((7, 0, 0), "inout")}
    kicks_p = {0: (0, 0, 0), 0.80: ((0, 1.2, 1.2), "inout")}
    for i, fire in enumerate(FAN_FIRES):
        side = 1 if i % 2 else -1
        kicks_r[fire - 0.12] = ((6, side * 7, 0), "inout")
        kicks_r[fire + 0.06] = ((10, side * 4, side * 5), "hit")
        kicks_p[fire - 0.12] = ((0, 1.2, 1.2), "inout")
        kicks_p[fire + 0.06] = ((0, 1.4, 2.8), "hit")
    kicks_r[L] = ((0, 0, 0), "inout")
    kicks_p[L] = ((0, 0, 0), "inout")
    a.keys("body", "rot", kicks_r)
    a.keys("body", "pos", kicks_p)
    a.keys("jaw", "rot", {0: (-3.5, 0, 0), 0.8: ((-26, 0, 0), "out"), L - 0.5: (-26, 0, 0), L: ((-3.5, 0, 0), "inout")})
    a.keys("pupil", "scale", {0: (1, 1, 1), 0.7: ((1.5, 1.1, 1), "out"), L - 0.5: (1.5, 1.1, 1),
                              L: ((1, 1, 1), "inout")})
    chain_sway(m, a, L, amp=2.0, cycles=4)
    _gravity(m, a)
    chain_follow(m, a, _body_driver(a))


def anim_bite(m):
    L, H = BITE_LEN, BITE_HIT
    a = m.anim("bite", L)
    stalk_life(m, a, L, amp=0.4, blink=False, look=0.3)
    for st in STALK_NAMES:                                     # as hastes se jogam para trás e saem da frente
        aim = aim_pose(m, st, _forward_dir(st, 1.8, 0.8), reach=0.8, straighten=0.2)
        zero_keys(a, aim, 0.0)
        pose_keys(a, aim, 0.45, "out", scale=-0.18)
        pose_keys(a, aim, H, "hit", scale=-0.45)
        zero_keys(a, aim, L, "inout")
    a.keys("body", "pos", {0: (0, 0, 0), 0.45: ((0, 2.2, 4.0), "out"), 0.56: ((0, 2.4, 4.4), "inout"),
                           H: ((0, -3.0, -8.0), "hit"), 0.86: ((0, -2.6, -6.5), "inout"), L: ((0, 0, 0), "inout")})
    a.keys("body", "rot", {0: (0, 0, 0), 0.45: ((20, 0, 0), "out"), 0.56: ((23, 0, 0), "inout"),
                           H: ((-22, 0, 0), "hit"), 0.86: ((-14, 4, 4), "inout"), 1.0: ((-8, -4, -4), "inout"),
                           L: ((0, 0, 0), "inout")})
    a.keys("jaw", "rot", {0: (-3.5, 0, 0), 0.45: ((-44, 0, 0), "out"), 0.58: ((-48, 0, 0), "inout"),
                          H: ((5, 0, 0), "hit"), 0.86: ((-14, 0, 0), "out"), 0.98: ((4, 0, 0), "in"),
                          L: ((-3.5, 0, 0), "inout")})
    a.keys("lid_top", "rot", {0: (0, 0, 0), 0.45: ((-5, 0, 0), "out"), H: ((-8, 0, 0), "inout"),
                              L: ((0, 0, 0), "inout")})
    a.keys("pupil", "scale", {0: (1, 1, 1), 0.45: ((0.5, 1.1, 1), "out"), L: ((1, 1, 1), "inout")})
    chain_sway(m, a, L, amp=1.5)
    _gravity(m, a)
    chain_follow(m, a, _body_driver(a), gain=1.4)


def anim_lash(m):
    """Torce para um lado, gira de volta e as correntes abrem na horizontal. Vai e volta (sem giro de 360)."""
    L, H = LASH_LEN, LASH_HIT
    a = m.anim("chain_lash", L)
    stalk_life(m, a, L, amp=0.8, blink=False, look=0.3)
    a.keys("body", "rot", {0: (0, 0, 0), 0.55: ((6, -62, -12), "inout"), 0.64: ((7, -68, -13), "inout"),
                           H: ((-4, 25, 12), "in"), 1.02: ((-2, 74, 8), "out"), L: ((0, 0, 0), "inout")})
    a.keys("body", "pos", {0: (0, 0, 0), 0.60: ((0, 1.8, 1.0), "inout"), H: ((0, -2.0, -1.0), "hit"),
                           L: ((0, 0, 0), "inout")})
    a.keys("jaw", "rot", {0: (-3.5, 0, 0), 0.60: ((-20, 0, 0), "inout"), H: ((-32, 0, 0), "hit"),
                          L: ((-3.5, 0, 0), "inout")})
    a.keys("lid_top", "rot", {0: (0, 0, 0), 0.5: ((-9, 0, 0), "out"), L: ((0, 0, 0), "inout")})
    a.keys("lid_bottom", "rot", {0: (0, 0, 0), 0.5: ((7, 0, 0), "out"), L: ((0, 0, 0), "inout")})
    for name in CHAINS_ALL:
        mount = f"{name}_mount"
        p = FK(m).point(mount, {})
        d = np.array((p[0], 0.0, p[2]))
        d /= np.linalg.norm(d) or 1.0
        out = np.array((-d[2], 0.0, d[0]))                     # u × d com u para baixo: o elo abre para fora
        for i, b in enumerate(_chain_bones(m, name)):
            k = 70.0 if i == 0 else 2.2
            a.keys(b, "rot", {0: (0, 0, 0), 0.50: (tuple(out * -k * 0.15), "inout"),
                              H - 0.05 + 0.015 * i: (tuple(out * k), "out"), 1.05 + 0.02 * i: (tuple(out * k * 0.8), "inout"),
                              L: ((0, 0, 0), "settle")})
    _gravity(m, a)
    chain_follow(m, a, _body_driver(a, k=0.2), gain=0.7)


def anim_beam(m):
    """A ult: carrega, abre o olho ao máximo com a pupila em fenda, segura o feixe e fica exausto."""
    L, S, E = BEAM_LEN, BEAM_START, BEAM_END
    a = m.anim("gaze_beam", L)
    for st in STALK_NAMES:                                       # as hastes abrem em coroa, fora do caminho
        aim = aim_pose(m, st, _forward_dir(st, 2.2, 0.9), reach=0.97, straighten=0.8)
        zero_keys(a, aim, 0.0)
        pose_keys(a, aim, 0.9, "inout")
        pose_keys(a, aim, E, "inout")
        zero_keys(a, aim, E + 0.8, "inout")
        a.keys(f"{st}_eye", "scale", {0: (1, 1, 1), S: ((1.3,) * 3, "inout"), E: (1.3, 1.3, 1.3),
                                      E + 0.4: ((0.8,) * 3, "inout"), L: ((1, 1, 1), "inout")})
        a.keys(f"{st}_lid", "rot", {0: (0, 0, 0), 0.6: ((18, 0, 0), "out"), E: (18, 0, 0),
                                    E + 0.5: ((-34, 0, 0), "inout"), L: ((0, 0, 0), "inout")})
    stalk_life(m, a, L, amp=0.25, cycles=8, blink=False, look=0.0)
    a.keys("body", "pos", {0: (0, 0, 0), 1.20: ((0, 2.0, 3.5), "inout"), S - 0.06: ((0, 2.2, 4.2), "inout"),
                           S + 0.08: ((0, 2.0, 5.5), "hit"), E: ((0, 2.0, 5.0), "inout"),
                           E + 0.55: ((0, -3.5, 0.0), "inout"), L - 0.5: ((0, -3.0, 0), "inout"),
                           L: ((0, 0, 0), "inout")})
    a.keys("body", "rot", {0: (0, 0, 0), 1.20: ((9, 0, 0), "inout"), S + 0.08: ((4, 0, 0), "hit"), E: (3, 0, 0),
                           E + 0.55: ((-13, 0, 5), "inout"), L - 0.5: ((-10, 0, 3), "inout"), L: ((0, 0, 0), "inout")})
    shake = lambda t: 0.5 * (1 if S <= t <= E else (max(0.0, (t - 0.5) / (S - 0.5)) * 0.8 if t < S else 0.0))
    a.add("body", "pos", lambda t: (shake(t) * math.sin(71 * t), shake(t) * 0.6 * math.sin(93 * t), 0))
    a.keys("lid_top", "rot", {0: (0, 0, 0), 0.5: ((-12, 0, 0), "inout"), 1.15: ((-12, 0, 0), "inout"),
                              S - 0.1: ((8, 0, 0), "snap"), E: (8, 0, 0), E + 0.45: ((-19, 0, 0), "inout"),
                              L - 0.45: (-19, 0, 0), L: ((0, 0, 0), "inout")})
    a.keys("lid_bottom", "rot", {0: (0, 0, 0), 0.5: ((10, 0, 0), "inout"), 1.15: ((10, 0, 0), "inout"),
                                 S - 0.1: ((-6, 0, 0), "snap"), E: (-6, 0, 0), E + 0.45: ((15, 0, 0), "inout"),
                                 L - 0.45: (15, 0, 0), L: ((0, 0, 0), "inout")})
    a.keys("pupil", "scale", {0: (1, 1, 1), 1.1: ((1.5, 1.15, 1), "inout"), S - 0.1: ((0.34, 1.3, 1), "snap"),
                              E: (0.34, 1.3, 1), E + 0.5: ((1.35, 1.05, 1), "inout"), L: ((1, 1, 1), "inout")})
    a.keys("jaw", "rot", {0: (-3.5, 0, 0), 1.2: ((-8, 0, 0), "inout"), S + 0.05: ((-38, 0, 0), "hit"),
                          E: (-38, 0, 0), E + 0.5: ((-16, 0, 0), "inout"), L: ((-3.5, 0, 0), "inout")})
    a.add("jaw", "rot", lambda t: (2.5 * math.sin(50 * t) if S <= t <= E else 0.0, 0, 0))
    chain_sway(m, a, L, amp=2.5, cycles=8)
    _gravity(m, a)
    chain_follow(m, a, lambda t: _body_driver(a)(t) + np.array([-22.0 if S <= t <= E else 0.0, 0, 0]),
                 stiffness=30, damping=3.5)


def anim_break(m):
    """Corpo na troca de fase: encolhe e aperta o olho, treme cada vez mais, e no estouro abre tudo e GRITA.
    O olho meio fechado, o aro e os suportes são do controlador de fase (phase_break), no mesmo relógio."""
    L, B = BREAK_LEN, BREAK_BURST
    a = m.anim("break", L)
    a.keys("body", "pos", {0: (0, 0, 0), 0.20: ((0, -1.0, 2.0), "snap"), B - 0.12: ((0, -2.8, 3.0), "inout"),
                           B + 0.08: ((0, 5.0, -3.5), "hit"), 2.35: ((0, 4.2, -2.5), "inout"), L: ((0, 0, 0), "inout")})
    a.keys("body", "rot", {0: (0, 0, 0), 0.20: ((-10, 0, 6), "snap"), B - 0.12: ((-20, 0, 0), "inout"),
                           B + 0.08: ((21, 0, 0), "hit"), 2.35: ((17, 0, 0), "inout"), L: ((0, 0, 0), "inout")})
    a.keys("body", "scale", {0: (1, 1, 1), B - 0.10: ((0.93, 0.93, 0.93), "inout"),
                             B + 0.07: ((1.13, 1.13, 1.13), "snap"), 1.9: ((1.04, 1.04, 1.04), "inout"),
                             L: ((1, 1, 1), "inout")})
    tremor = lambda t: (max(0.0, t / B) ** 2 * 1.3 if t < B else max(0.0, 1 - (t - B) / 1.2) * 1.1)
    a.add("body", "pos", lambda t: (tremor(t) * math.sin(67 * t), tremor(t) * 0.5 * math.sin(89 * t), 0))
    a.add("body", "rot", lambda t: (0, tremor(t) * 3.0 * math.sin(59 * t), tremor(t) * 2.4 * math.sin(73 * t)))
    a.keys("lid_top", "rot", {0: (0, 0, 0), 0.22: ((-16, 0, 0), "snap"), B - 0.08: (-16, 0, 0),
                              B + 0.07: ((9, 0, 0), "snap"), 2.4: ((8, 0, 0), "inout"), L: ((0, 0, 0), "inout")})
    a.keys("lid_bottom", "rot", {0: (0, 0, 0), 0.22: ((15, 0, 0), "snap"), B - 0.08: (15, 0, 0),
                                 B + 0.07: ((-7, 0, 0), "snap"), 2.4: ((-6, 0, 0), "inout"), L: ((0, 0, 0), "inout")})
    a.keys("pupil", "scale", {0: (1, 1, 1), B - 0.05: (1.4, 1.1, 1), B + 0.08: ((0.3, 1.3, 1), "snap"),
                              2.4: ((0.45, 1.2, 1), "inout"), L: ((1, 1, 1), "inout")})
    a.keys("jaw", "rot", {0: (-3.5, 0, 0), 0.22: ((3, 0, 0), "snap"), B - 0.10: ((4, 0, 0), "inout"),
                          B + 0.10: ((-52, 0, 0), "hit"), 2.35: ((-48, 0, 0), "inout"), L: ((-3.5, 0, 0), "inout")})
    a.add("jaw", "rot", lambda t: (3.5 * math.sin(47 * t) if B + 0.1 <= t <= 2.35 else 0.0, 0, 0))
    for st in STALK_NAMES:
        curl = _stalk_closed(m, st)
        aim = aim_pose(m, st, _forward_dir(st, 2.4, 1.1), reach=1.0, straighten=0.9)
        for b in sorted(set(curl) | set(aim)):
            c, f = curl.get(b, np.zeros(3)), aim.get(b, np.zeros(3))
            a.keys(b, "rot", {0: (0, 0, 0), 0.5: (tuple(c * 0.8), "inout"), B - 0.1: (tuple(c), "inout"),
                              B + 0.12: (tuple(f), "hit"), 2.35: (tuple(f * 0.92), "inout"), L: ((0, 0, 0), "inout")})
        a.keys(f"{st}_eye", "scale", {0: (1, 1, 1), B - 0.1: (0.85, 0.85, 0.85), B + 0.1: ((1.65,) * 3, "snap"),
                                      L: ((1, 1, 1), "inout")})
        a.keys(f"{st}_lid", "rot", {0: (0, 0, 0), 0.4: ((-50, 0, 0), "out"), B - 0.05: (-50, 0, 0),
                                    B + 0.08: ((22, 0, 0), "snap"), L: ((0, 0, 0), "inout")})
    stalk_life(m, a, L, amp=0.7, cycles=7, blink=False, look=0.0)
    chain_sway(m, a, L, amp=2.0, cycles=5)
    _gravity(m, a)
    chain_follow(m, a, lambda t: _body_driver(a)(t) + np.array([26 * math.sin(31 * t), 0.0, 22 * math.sin(26 * t)])
                 * tremor(t), stiffness=55, damping=3.0, gain=1.2)


def anim_hurt(m):
    a = m.anim("hurt", 0.6)
    a.keys("body", "rot", {0: (0, 0, 0), 0.07: ((13, 6, -7), "hit"), 0.55: ((0, 0, 0), "inout")})
    a.keys("body", "pos", {0: (0, 0, 0), 0.07: ((0, 0.6, 3.0), "hit"), 0.55: ((0, 0, 0), "inout")})
    a.keys("lid_top", "rot", {0: (0, 0, 0), 0.07: ((-14, 0, 0), "snap"), 0.3: ((-10, 0, 0), "inout"),
                              0.55: ((0, 0, 0), "inout")})
    a.keys("lid_bottom", "rot", {0: (0, 0, 0), 0.07: ((12, 0, 0), "snap"), 0.3: ((8, 0, 0), "inout"),
                                 0.55: ((0, 0, 0), "inout")})
    a.keys("pupil", "scale", {0: (1, 1, 1), 0.07: ((0.5, 0.9, 1), "snap"), 0.55: ((1, 1, 1), "inout")})
    a.keys("jaw", "rot", {0: (-3.5, 0, 0), 0.09: ((-26, 0, 0), "hit"), 0.55: ((-3.5, 0, 0), "inout")})
    for st in STALK_NAMES:
        curl = _stalk_closed(m, st)
        for b, v in curl.items():
            a.keys(b, "rot", {0: (0, 0, 0), 0.10: (tuple(v * 0.45), "hit"), 0.58: ((0, 0, 0), "settle")})
        a.keys(f"{st}_lid", "rot", {0: (0, 0, 0), 0.08: ((-40, 0, 0), "snap"), 0.5: ((0, 0, 0), "inout")})
    _gravity(m, a)
    chain_follow(m, a, _body_driver(a), gain=2.0, stiffness=60, damping=4)


# ---------------------------------------------------------------------------- poses das fases

def broken_pose():
    """Aro arrebentado: {osso: (rotação, posição)}. As duas metades da frente despencam para fora, as de trás
    cedem e a cinta descola do alto."""
    return {
        "ring_a": ((16.0, -28.0, -34.0), (3.5, -6.0, -1.0)),
        "ring_b": ((-10.0, 12.0, -9.0), (2.5, -2.5, 2.5)),
        "ring_c": ((-12.0, -10.0, 12.0), (-2.0, -3.5, 2.5)),
        "ring_d": ((10.0, 30.0, 26.0), (-3.0, -3.0, -1.5)),
        "band_back": ((27.0, 0.0, -9.0), (-1.5, 1.5, 3.0)),
    }


MOUNTS = tuple(f"{n}_mount" for n in ("chain_1", "chain_2", "chain_3", "chain_4", "chain_5", "seal_1", "seal_2",
                                      "seal_3"))


def _mount_counter(m, rots):
    """Com o aro torto, os suportes desfazem o giro dos arcos: correntes e selos continuam no prumo."""
    out = {}
    for mount in MOUNTS:
        chain = FK(m).chain(mount)[:-1]
        Rp = np.eye(3)
        for n in chain:
            Rp = Rp @ rot3(np.add(m.bones[n].rot, rots.get(n, (0, 0, 0))))
        out[mount] = _wrap(_euler(Rp.T) - np.array(m.bones[mount].rot))
    return out


def anim_phases(m):
    broken = broken_pose()
    counter = _mount_counter(m, {b: r for b, (r, _) in broken.items()})

    def static(a):
        a.key("squint_top", "rot", 0, (SQUINT_TOP, 0, 0))
        a.key("squint_bottom", "rot", 0, (SQUINT_BOTTOM, 0, 0))
        for b in broken:
            a.key(b, "rot", 0, (0, 0, 0))
            a.key(b, "pos", 0, (0, 0, 0))
        for b in MOUNTS:
            a.key(b, "rot", 0, (0, 0, 0))

    static(m.anim("phase1", 1.0, loop=True))

    a = m.anim("phase2", 2.4, loop=True)               # quebrado e solto: balança de leve
    a.key("squint_top", "rot", 0, (0, 0, 0))
    a.key("squint_bottom", "rot", 0, (0, 0, 0))
    w = TAU / 2.4
    for k, (b, (r, p)) in enumerate(broken.items()):
        a.add(b, "rot", lambda t, r=r, k=k: (r[0] + 1.6 * math.sin(w * t + k), r[1], r[2] + 2.2 * math.sin(w * t + 2 * k)))
        a.add(b, "pos", lambda t, p=p: p)
    for b, v in counter.items():
        a.key(b, "rot", 0, tuple(v))

    L, B = BREAK_LEN, BREAK_BURST
    a = m.anim("phase_break", L)
    a.keys("squint_top", "rot", {0: (SQUINT_TOP, 0, 0), B - 0.04: (SQUINT_TOP, 0, 0), B + 0.06: ((0, 0, 0), "snap")})
    a.keys("squint_bottom", "rot", {0: (SQUINT_BOTTOM, 0, 0), B - 0.04: (SQUINT_BOTTOM, 0, 0),
                                    B + 0.06: ((0, 0, 0), "snap")})
    for k, (b, (r, p)) in enumerate(broken.items()):
        r, p = np.array(r), np.array(p)
        away = np.array((p[0] * 2.4, 1.5, p[2] * 2.4))
        t0 = B - 0.05 + 0.05 * k                       # os pedaços soltam um logo atrás do outro
        a.keys(b, "rot", {0: (0, 0, 0), t0: (0, 0, 0), t0 + 0.14: (tuple(r * 1.55), "snap"),
                          t0 + 0.55: (tuple(r * 0.82), "inout"), min(L, t0 + 1.0): (tuple(r), "inout"), L: tuple(r)})
        a.keys(b, "pos", {0: (0, 0, 0), t0: (0, 0, 0), t0 + 0.14: (tuple(away), "snap"),
                          t0 + 0.60: (tuple(p * 1.25 + (0, -1.0, 0)), "in"), min(L, t0 + 1.0): (tuple(p), "settle"),
                          L: tuple(p)})
        a.add(b, "rot", lambda t, k=k: (0, 0, (max(0.0, (t - 0.4) / (B - 0.4)) * 3.2 if t < B else 0.0)
                                        * math.sin(61 * t + k * 2)))
    for mount, v in counter.items():
        a.keys(mount, "rot", {0: (0, 0, 0), B: (0, 0, 0), B + 0.20: (tuple(v), "snap"), L: tuple(v)})


def animate(m):
    anim_idle(m)
    anim_move(m, "walk", WALK_CYCLE, rise=0.7, lean_y=3.0, wave=1.5, cycles=1, tuck=0.0, jaw=5.0)
    anim_move(m, "run", RUN_CYCLE, rise=0.9, lean_y=4.0, wave=1.7, cycles=1, tuck=0.35, jaw=9.0)
    anim_perch(m)
    anim_wake(m)
    anim_recover(m)
    for name, (stalk, _) in RAY_STALKS.items():
        anim_ray(m, name, stalk)
    anim_volley(m)
    for name, stalks in TWINS.items():
        anim_twin(m, name, stalks)
    anim_fan(m)
    anim_bite(m)
    anim_lash(m)
    anim_beam(m)
    anim_break(m)
    anim_hurt(m)
    anim_phases(m)


# ======================================================================================== comportamento

def _front_of(m, anim, t, bone, offset):
    """Ponto (blocos, relativo aos pés: [direita, cima, frente]) na pose da animação no instante t."""
    a = m.anims[anim]
    pose = {(b, ch): v for (b, ch), v in a.sample(t).items() if ch != "scale"}
    p = FK(m).point(bone, pose, tuple(np.add(m.bones[bone].pivot, offset)))
    return [round(float(p[0]) / 16, 3), round(float(p[1]) / 16, 3), round(float(-p[2]) / 16, 3)]


def _snd(sound, volume=1.0, pitch=1.0):
    return {"sound": sound, "volume": volume, "pitch": pitch}


def _ours(name, volume=1.0, pitch=1.0, jitter=0.0):
    """Som próprio da forja de som (`forge/sound/mobs/crypt_watcher.py`); o volume acima de 1 só aumenta o alcance."""
    return {"sound": f"oldstories:fx.mob_crypt_watcher_{name}", "volume": volume, "pitch": pitch, "pitch_jitter": jitter}


def _dust(color, scale=1.2):
    return {"type": "minecraft:dust", "color": [round(c / 255, 3) for c in color], "scale": scale}


# o aviso de cada raio é um som diferente: dá para reagir sem olhar
RAY_DATA = {
    "wound": dict(damage=1.0, warn=_ours("aim_wound", 1.3, 1.0, 0.03)),
    "weight": dict(damage=0.4, warn=_ours("aim_weight", 1.3, 1.0, 0.03),
                   effects=[{"id": "minecraft:slowness", "duration": 80, "amplifier": 2}]),
    "wither": dict(damage=0.4, warn=_ours("aim_wither", 1.3, 1.0, 0.03),
                   effects=[{"id": "minecraft:weakness", "duration": 120, "amplifier": 1}]),
    "repel": dict(damage=0.3, warn=_ours("aim_repel", 1.3, 1.0, 0.03), knockback=1.7, lift=0.4),
}


def _wake_sounds():
    """Uma pálpebra molhada por olho que abre (cada uma um pouco mais aguda) e o rugido de quem acorda quando a boca escancara."""
    out = [{"tick": HIT_TICK(_wake_stalk_start(i) + WAKE_EYE_OPEN),
            "sound": _ours("wake_eye", 1.0, round(0.94 + 0.032 * i, 3), 0.02)}
           for i in range(len(WAKE_STALKS))]
    out.append({"tick": HIT_TICK(WAKE_ROAR), "sound": _ours("wake_roar", 2.0, 1.0, 0.02)})
    return out


def _ray(m, anim, stalk, kind, fire, aim_from):
    d = RAY_DATA[kind]
    lock = fire - RAY_LOCK_BEFORE
    ray = {
        "aim_tick": HIT_TICK(aim_from), "lock_tick": HIT_TICK(lock), "tick": HIT_TICK(fire),
        "origin": _front_of(m, anim, fire - 0.06, f"{stalk}_eye", (0, 0, -3.0)),
        "color": list(RAYS[kind]), "range": 20.0, "width": 0.14, "damage": d["damage"],
        "knockback": d.get("knockback", 0.0), "lift": d.get("lift", 0.0), "effects": d.get("effects", []),
        "aim_sound": d["warn"], "lock_sound": _ours("lock", 1.1, 1.0, 0.04),
        "fire_sound": _ours("fire", 1.1, 1.0, 0.05),
        "particles": [{"particle": _dust(RAYS[kind], 1.4), "count": 18, "spread": [0.25, 0.35, 0.25], "speed": 0.05}],
    }
    return ray


def mob_json(m, ident, name):
    atks = []
    for anim, (stalk, kind) in RAY_STALKS.items():
        atks.append({"anim": anim, "weight": 1.0, "min_range": 2.5, "max_range": 18, "length_ticks": TICKS(RAY_LEN),
                     "cooldown_ticks": 24, "turn_speed": 20, "rays": [_ray(m, anim, stalk, kind, RAY_FIRE, 0.15)]})
    atks.append({"anim": "volley", "weight": 1.6, "min_range": 4, "max_range": 18, "length_ticks": TICKS(VOLLEY_LEN),
                 "cooldown_ticks": 34, "turn_speed": 20,
                 "rays": [_ray(m, "volley", VOLLEY_STALKS[0], "wound", VOLLEY_FIRES[0], 0.15),
                          _ray(m, "volley", VOLLEY_STALKS[1], "weight", VOLLEY_FIRES[1], 0.75)]})
    for anim, stalks in TWINS.items():
        atks.append({"anim": anim, "weight": 1.4, "min_range": 2.5, "max_range": 18, "length_ticks": TICKS(TWIN_LEN),
                     "cooldown_ticks": 24, "turn_speed": 26,
                     "rays": [_ray(m, anim, st, ray_of(st), fire, aim)
                              for st, fire, aim in zip(stalks, TWIN_FIRES, (0.05, 0.40))]})
    atks.append({"anim": "bite", "weight": 2.0, "min_range": 0, "max_range": 2.2, "length_ticks": TICKS(BITE_LEN),
                 "cooldown_ticks": 30, "turn_speed": 22, "sound": _ours("bite_warn", 1.2, 1.0, 0.03),
                 "lunges": [{"tick": HIT_TICK(0.56), "forward": 0.55}],
                 "hits": [{"tick": HIT_TICK(BITE_HIT), "damage": 1.3, "reach": 1.1, "arc": 110, "knockback": 0.5,
                           "sound": _ours("bite", 1.2, 1.0, 0.04)}]})
    atks.append({"anim": "chain_lash", "weight": 1.6, "min_range": 0, "max_range": 2.7,
                 "length_ticks": TICKS(LASH_LEN), "cooldown_ticks": 36, "turn_speed": 12,
                 "sound": _ours("lash_warn", 1.4, 1.0, 0.03),
                 "sounds": [dict(_ours("lash_swing", 1.4, 1.0, 0.04), tick=HIT_TICK(LASH_HIT))],      # toca sempre, acertando ou não
                 "hits": [{"tick": HIT_TICK(LASH_HIT), "damage": 0.8, "reach": 1.9, "arc": 360, "knockback": 1.5,
                           "lift": 0.35, "aoe": True, "sound": _ours("lash_hit", 1.2, 1.0, 0.04),
                           "particles": [{"particle": {"type": "minecraft:sweep_attack"}, "count": 8,
                                          "offset": [0, 1.2, 0], "spread": [1.8, 0.3, 1.8]}]}]})
    atks.append({"anim": "ray_fan", "weight": 2.6, "min_range": 3, "max_range": 18, "length_ticks": TICKS(FAN_LEN),
                 "cooldown_ticks": 40, "recharge_ticks": 200, "turn_speed": 16,
                 "sound": _ours("fan_warn", 1.3, 1.0, 0.03),
                 "rays": [_ray(m, "ray_fan", st, ray_of(st), fire, max(0.15, fire - 0.75))
                          for st, fire in zip(FAN_ORDER, FAN_FIRES)]})
    atks.append({"anim": "gaze_beam", "weight": 3.5, "min_range": 2.5, "max_range": 22,
                 "length_ticks": TICKS(BEAM_LEN), "cooldown_ticks": 40, "recharge_ticks": 360, "turn_speed": 14,
                 "sound": _ours("beam_charge", 2.0, 1.0, 0.02),
                 "beam": {"aim_tick": HIT_TICK(0.3), "start_tick": HIT_TICK(BEAM_START), "end_tick": HIT_TICK(BEAM_END),
                          "origin": _front_of(m, "gaze_beam", BEAM_START + 0.3, "pupil", (0, 0, -0.5)),
                          "color": [232, 84, 200], "range": 26.0, "width": 0.5, "turn_speed": 30.0,
                          "interval_ticks": 10, "damage": 0.5,
                          "effects": [{"id": "minecraft:slowness", "duration": 30, "amplifier": 1}],
                          "start_sound": _ours("beam_start", 2.2, 1.0, 0.02),
                          "loop_sound": _ours("beam_loop", 2.0, 1.0, 0.02),
                          "end_sound": _ours("beam_end", 1.6, 1.0, 0.02),
                          "particles": [{"particle": _dust((255, 150, 225), 1.6), "count": 6,
                                         "spread": [0.2, 0.2, 0.2], "speed": 0.05},
                                        {"particle": {"type": "minecraft:witch"}, "count": 3,
                                         "spread": [0.3, 0.3, 0.3]}]}})

    dangle = []
    fk = FK(m)
    dangle.append({"bones": ["lean"], "dir": [0, 1, 0], "gain": -2.4, "max_deg": 12, "stiffness": 40, "damping": 11})
    for st, start, direction, *_ in STALKS:
        d = np.array(direction, float)
        d /= np.linalg.norm(d)
        dangle.append({"bones": [f"{st}_dyn"], "dir": [round(float(v), 3) for v in d],
                       "at": [round(start[0] / 16, 3), round(-start[2] / 16, 3)], "gain": 4.0, "max_deg": 20,
                       "stiffness": 55, "damping": 6})
    for ch in CHAINS_ALL:
        n = len(_chain_bones(m, ch))
        p = fk.point(f"{ch}_mount", {})
        dangle.append({"bones": [f"{ch}_d{i + 1}" for i in range(n)], "dir": [0, -1, 0],
                       "at": [round(float(p[0]) / 16, 3), round(float(-p[2]) / 16, 3)], "gain": 12.0, "max_deg": 62,
                       "stiffness": 34, "damping": 3.6})

    return {
        "name": name, "level": 8, "behavior": "melee", "scale": 1.0,
        "texture": f"oldstories:textures/entity/{ident}.png",
        "size": "large", "health": 480, "damage": 16, "defense": 10, "speed": 0.25, "follow_range": 28, "xp": 400,
        "coins_min": 30, "coins_max": 60,
        "drops": [{"one_of": ["oldstories:iron_greatsword", "oldstories:iron_war_axe", "oldstories:iron_mace", "oldstories:iron_spear", "oldstories:iron_dagger", "oldstories:iron_katar", "oldstories:gnarled_staff"], "chance": 1.0, "min": 1, "max": 1, "least": "fine"},
                  {"item": "oldstories:empire_fragment", "chance": 0.1, "min": 1, "max": 1}],
        "model": {
            "geo": f"oldstories:{ident}", "width": 1.7, "height": 2.7, "hurt_ticks": 12,
            "flight": {"hover_height": 0.35, "max_height": 3.0, "combat_height": 0.15, "cruise_speed": 3.6,
                       "accel": 16, "turn_rate": 12,
                       "combat": {"orbit_speed": 0.4, "engage_speed": 1.0, "max_divers": 0,
                                  "ranged": {"min_distance": 6.0, "max_distance": 10.0, "strafe_ticks": 70,
                                             "melee_patience_ticks": 8}}},
            "attacks": atks,
            "phases": {
                "health_fraction": 0.5, "transition_anim": "break", "transition_ticks": TICKS(BREAK_LEN),
                "texture": f"oldstories:textures/entity/{ident}_p2.png",
                "locked_attacks": ["ray_fan", "gaze_beam", *TWINS], "opener": "gaze_beam",
                # na fase 2 os golpes de um raio só (e a salva lenta) dão lugar aos de dois
                "retired_attacks": [*RAY_STALKS, "volley"], "cooldown_mul": PHASE2_COOLDOWN,
                "start_sounds": [_ours("stir", 2.0, 1.0, 0.02)],
                "burst_tick": HIT_TICK(BREAK_BURST),
                "burst_sounds": [_ours("break_burst", 3.0, 1.0, 0.02)],
                "burst_particles": [
                    {"particle": _dust((255, 90, 190), 2.0), "count": 90, "offset": [0, 1.7, 0],
                     "spread": [1.2, 1.0, 1.2], "speed": 0.2},
                    {"particle": {"type": "minecraft:block", "block_state": "minecraft:iron_block"}, "count": 40,
                     "offset": [0, 1.6, 0], "spread": [1.3, 0.5, 1.3], "speed": 0.25},
                    {"particle": {"type": "minecraft:sonic_boom"}, "count": 1, "offset": [0, 1.9, 0]},
                ],
                "burst_fx": "oldstories:crypt_watcher_break",
                "push_radius": 7.0, "push_strength": 1.6,
            },
            "dangle": dangle,
            "dormant": {"wake_range": 12, "wake_height": 8, "wake_on_damage": True, "wake_anim": "wake",
                        "wake_ticks": TICKS(WAKE_LEN), "rest_ticks": 200, "rest_anim": "recover",
                        "rest_anim_ticks": TICKS(RECOVER_LEN), "leash_range": 32, "regen_per_second": 0.05,
                        "wake_sound": _ours("stir", 1.6, 1.0, 0.02),
                        "wake_timed_sounds": _wake_sounds(),
                        "wake_particles": [{"tick": HIT_TICK(2.45), "particle": _dust((220, 80, 170), 1.6),
                                            "count": 30, "offset": [0, 1.8, 0], "spread": [1.0, 0.8, 1.0]}]},
            "ambient": [{"particle": _dust((140, 40, 100), 0.9), "count": 1, "anchor": "mob", "offset": [0, 1.2, 0],
                         "spread": [0.7, 0.4, 0.7], "speed": 0.0, "every_ticks": 7}],
        },
        "movement": {"stroll": 0.5, "chase": 1.0, "return_home": 1.1},
        "sounds": {"ambient": _ours("ambient", 0.8, 1.0, 0.04), "ambient_interval_ticks": 240,
                   "hurt": _ours("hurt", 1.0, 1.0, 0.04), "death": _ours("death", 1.4, 1.0, 0.02)},
    }


# ======================================================================================== build

def build(ident="crypt_watcher", name=MOB_NAME):
    m = Model(ident, texture=256, nature="abissal", k=2, color="free", body="floating", focus="eye")
    m.glow_keys = set()
    geometry(m)
    paint(m)
    halos(m)
    m.tex_variants = [("p2", lambda: PHASE.__setitem__("p2", True))]
    m.tex_base_setup = lambda: PHASE.__setitem__("p2", False)
    animate(m)
    m.gait("walk", stride=WALK_STRIDE)
    m.gait("run", stride=RUN_STRIDE)
    m.mob_json = mob_json(m, ident, name)
    return m
