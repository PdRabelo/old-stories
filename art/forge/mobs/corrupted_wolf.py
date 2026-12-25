"""Lobo Corrompido (`corrupted_wolf`): o lobo da campina que a Mácula tomou pela metade.

Ficha: art/forge/fichas/corrupted_wolf.md. Kit de família: parte do `wolf.py` (mesmo esqueleto) e NÃO o muda.
Do corrompido antigo ficam as costelas à mostra, os blocos tortos no dorso, o rosa no rosto e o lado torto.
O lado esquerdo (−X) ainda é lobo, magro e falhado; o direito (+X) apodreceu: ombro inchado, flanco aberto nas
costelas, pelo arrancado em placas, canela da frente no osso, cauda que acaba em vértebras, orelha rasgada e
bochecha aberta. Só a Ferida (rosa) brilha.

Convenções: +Y para cima, o mob olha para −Z, +X é a direita. k=2.

Forma aprovada em 2026-11-29. Animações e comportamento neste mesmo arquivo; o build emite o mob JSON.
"""
import math

import numpy as np

from forge.core import (Model, Paint, edge_ao, face_shade, grain, fbm3, noise3, worley3, smoothstep, cell_rand,
                        seam_distance, ragged, ramp_color, mix, shade, lab_of, to_rgb, step_cycle, TAU)
from forge.mobs import wolf as W

MOB_NAME = "Lobo Corrompido"
DROP = W.HEAD_DROP

# o pelo do lado que ainda é lobo: as mesmas manchas do lobo cinza, mais frias, escuras e sujas
SICK_COAT = {"lobo_cinza": "doente_meio", "lobo_escuro": "doente_escuro", "lobo_claro": "doente_claro",
             "lobo_ocre": "doente_ocre"}

RIB_Z = (-3.25, -1.75, -0.25, 1.25)          # costelas expostas no flanco direito
# crescimentos do dorso: (osso, pai, base xyz, rotação, largura, altura, topo, brilha na ponta)
GROWTHS = [
    ("growth_1", "chest", (2.0, 16.0, -5.75), (-8, 0, -20), 2.5, 5.0, 1.5, True),
    ("growth_2", "chest", (-0.25, 16.25, -3.25), (16, 20, 10), 2.0, 4.0, 1.5, True),
    ("growth_3", "chest", (4.25, 15.25, -4.75), (6, -14, -55), 2.0, 3.0, 1.0, False),
    ("growth_4", "chest", (1.5, 15.0, 0.0), (24, 30, -18), 1.5, 3.5, 1.0, False),
    ("growth_5", "pelvis", (1.75, 14.25, 5.0), (-10, 25, -24), 2.5, 2.0, 1.5, False),
    ("growth_6", "pelvis", (-0.75, 14.75, 2.75), (18, 0, 22), 1.0, 2.0, 0.5, False),
]


# =================================================================================== geometria
def cube(m, name):
    return next(c for c in m.cubes if c.name == name)


def drop_cubes(m, *names):
    missing = [n for n in names if not any(c.name == n for c in m.cubes)]
    assert not missing, f"peças que o lobo não tem mais: {missing}"
    m.cubes[:] = [c for c in m.cubes if c.name not in names]


def resize(m, name, frm=None, to=None, paint=None):
    c = cube(m, name)
    c.frm = tuple(frm) if frm is not None else c.frm
    c.to = tuple(to) if to is not None else c.to
    if paint:
        c.paint = paint


def corrupt(m):
    open_flank(m)
    shoulder(m)
    growths(m)
    bone_leg(m)
    bone_tail(m)
    ruined_head(m)


def open_flank(m):
    """O flanco direito aberto: o tronco recua para dentro e as costelas ficam soltas por cima do buraco."""
    resize(m, "chest:ribcage", to=(3.75, 15.25, -3.75))
    m.box("chest", "chest:ribcage_in", (-3.75, 9.25, -3.75), (2.25, 15.25, -2.0), "coat")
    resize(m, "chest:back_rib", to=(2.0, 14.75, 1.25))
    m.box("chest", "chest:cavity_a", (2.25, 10.0, -3.75), (2.5, 14.75, -2.0), "cavity")
    m.box("chest", "chest:cavity_b", (2.0, 10.25, -2.0), (2.25, 14.5, 1.25), "cavity")
    m.box("chest", "chest:flap_top", (1.75, 14.5, -3.75), (3.0, 15.0, 1.5), "flesh")
    m.box("chest", "chest:flap_low", (1.5, 9.5, -3.5), (2.5, 10.25, 0.0), "flesh")
    m.box("pelvis", "pelvis:cavity_c", (2.75, 11.0, 1.0), (3.0, 13.75, 2.5), "cavity")
    drop_cubes(m, "chest:fringe_r", "pelvis:hip_fur_r")
    for i, z in enumerate(RIB_Z):
        out = 4.75 - 0.25 * i
        low = 9.75 + 0.25 * i
        m.box("chest", f"chest:rib{i}_top", (2.25, 14.0, z), (out - 0.25, 14.75, z + 0.5), "rib",
              pivot=(2.25, 14.25, z), rot=(0, 0, -6))
        m.box("chest", f"chest:rib{i}_mid", (out - 0.5, 11.5, z), (out, 14.25, z + 0.5), "rib")
        m.box("chest", f"chest:rib{i}_low", (2.25, low, z), (out - 0.5, low + 0.5, z + 0.5), "rib",
              pivot=(out - 0.5, low + 0.25, z), rot=(0, 0, 0))
        m.box("chest", f"chest:rib{i}_bend", (out - 0.75, low + 0.5, z), (out - 0.25, 11.75, z + 0.5), "rib")
    # uma costela partida que espeta para fora
    m.box("chest", "chest:rib_snap", (4.0, 11.25, -1.0), (6.0, 11.75, -0.5), "rib",
          pivot=(4.0, 11.5, -0.75), rot=(0, 12, -24))


def shoulder(m):
    """O ombro inchado: massas desiguais por cima da escápula direita."""
    B = m.box
    B("chest", "chest:swell_a", (3.0, 12.75, -7.0), (5.0, 15.75, -4.0), "tumor", pivot=(3.75, 14, -5.5), rot=(0, 0, -9))
    B("chest", "chest:swell_b", (2.25, 15.0, -7.5), (4.25, 16.75, -5.0), "tumor", pivot=(3.25, 15.75, -6.25), rot=(-10, 14, -14))
    B("chest", "chest:swell_c", (4.25, 12.25, -6.0), (5.5, 14.0, -4.5), "tumor", pivot=(4.75, 13, -5.25), rot=(20, 0, -18))
    B("chest", "chest:swell_d", (4.5, 14.5, -6.5), (5.5, 15.5, -5.5), "tumor", pivot=(5.0, 15, -6.0), rot=(24, 20, -30))
    # a juba deste lado quase se foi
    drop_cubes(m, "mane_r:ruff0", "mane_r:ruff1", "mane_r:ruff2", "mane_r:ruff3", "mane_r:pad_low")
    resize(m, "mane_r:pad", paint="tumor")


def growths(m):
    """Os blocos tortos do corrompido antigo, em dois degraus cada: base grossa e ponta menor, fora de prumo."""
    for name, parent, base, rot, w, h, top, hot in GROWTHS:
        m.bone(name, parent, base, rot)
        x, y, z = base
        a = w / 2
        low = max(1.0, round(h * 0.62 * 2) / 2)
        tag = "growth_hot" if hot else "growth"
        m.box(name, f"{name}:stem", (x - a, y - 1.0, z - a), (x + a, y + low, z + a), "growth")
        b = max(0.5, top / 2)
        m.box(name, f"{name}:head", (x - b + 0.25, y + low - 0.25, z - b - 0.25),
              (x + b + 0.25, y + h, z + b - 0.25), tag, pivot=(x, y + low, z), rot=(7, 18, -9))
        if w >= 2.0:
            m.box(name, f"{name}:knot", (x + a - 0.5, y + 0.25, z - 0.25), (x + a + 0.75, y + 1.75, z + 1.0), "growth",
                  pivot=(x + a, y + 1.0, z), rot=(0, 24, -28))


def bone_leg(m):
    """A pata dianteira direita no osso: a pele acaba rasgada no cotovelo e volta na pata."""
    drop_cubes(m, "forearm_r:feather", "forearm_r:flexor")
    c = cube(m, "forearm_r:radius")
    x0, y0, z0 = c.frm
    x1, y1, z1 = c.to
    resize(m, "forearm_r:radius", frm=(x0, y0, z0 + 0.25), to=(x0 + 1.0, y1 - 1.0, z0 + 1.25), paint="limb_bone")
    m.box("forearm_r", "forearm_r:ulna", (x1 - 0.5, y0, z1 - 0.5), (x1, y1 - 1.0, z1), "limb_bone")
    m.box("forearm_r", "forearm_r:torn", (x0 - 0.25, y1 - 1.5, z0 - 0.25), (x1 + 0.25, y1 + 0.25, z1 + 0.25), "flesh")
    m.box("forearm_r", "forearm_r:strip", (x0 - 0.25, y1 - 3.0, z1 - 0.25), (x0 + 0.25, y1 - 1.5, z1 + 0.25), "flesh")
    resize(m, "wrist_r:carpus", paint="limb_bone")


def bone_tail(m):
    """A cauda acaba em vértebras: o terceiro gomo vira uma fileira de ossos cada vez menores."""
    drop_cubes(m, "tail_3:core", "tail_3:puff", "tail_3:tip", "tail_3:fur_side", "tail_3:fur_flat")
    px, py, pz = m.bones["tail_3"].pivot
    y = py
    for i, (w, h) in enumerate(((1.5, 1.0), (1.0, 1.0), (1.0, 1.0), (0.5, 1.0), (0.5, 0.5))):
        a = w / 2
        m.box("tail_3", f"tail_3:vert{i}", (-a, y - h, pz - a), (a, y, pz + a), "tail_bone")
        if i < 3:
            m.box("tail_3", f"tail_3:spur{i}", (-0.25, y - 0.75, pz - a - 0.75), (0.25, y - 0.25, pz - a), "tail_bone")
        y -= h + 0.25
    m.box("tail_3", "tail_3:marrow", (-0.25, y + 0.25, pz - 0.25), (0.25, py, pz + 0.25), "flesh")
    m.box("tail_2", "tail_2:stump", (-1.5, m.bones["tail_3"].pivot[1] - 0.25, pz - 1.5),
          (1.5, m.bones["tail_3"].pivot[1] + 1.0, pz + 1.5), "flesh")


def ruined_head(m):
    B = m.box
    d = DROP
    # a cabeça pende para o lado doente
    m.bones["head"].rot = (0, 0, -7)
    # orelha direita rasgada: some o alto, sobra uma tira
    drop_cubes(m, "ear_r:c", "ear_r:d", "ear_r:inner_b", "ear_r:inner_c", "ear_r:rim_in_up", "ear_r:rim_in_top")
    resize(m, "ear_r:rim_out", to=(cube(m, "ear_r:rim_out").to[0], cube(m, "ear_r:rim_out").frm[1] + 2.5,
                                   cube(m, "ear_r:rim_out").to[2]))
    m.bones["ear_r"].rot = (10, -24, -40)
    # bochecha aberta: dá para ver os dentes de trás
    drop_cubes(m, "head:jowl_r", "head:cheek_tuft_r", "head:cheek_tuft_r_1", "head:lip_r")
    resize(m, "head:cheek_r", frm=(2.75, 12.75 - d, -13.0), to=(3.75, 14.5 - d, -11.0))
    snout = dict(pivot=(0.0, 14.0 - d, -13.5), rot=(-5, 0, 0))      # o mesmo eixo dos cubos do focinho
    B("head", "head:gum_r", (1.5, 12.25 - d, -15.5), (2.0, 13.5 - d, -13.25), "flesh", **snout)
    for i, z in enumerate((-15.5, -14.75, -14.0)):
        B("head", f"head:molar_up_{i}", (1.5, 11.75 - d, z), (2.0, 12.5 - d, z + 0.5), "tooth", **snout)
        B("jaw", f"jaw:molar_{i}", (1.25, 11.75 - d, z + 0.35), (1.75, 12.5 - d, z + 0.85), "tooth", **snout)
    # o olho direito é maior e salta da ferida; o esquerdo é pequeno e fundo
    resize(m, "head:eye_r", frm=(0.75, 14.0 - d, -13.62), to=(3.25, 16.0 - d, -13.62), paint="eye_big")
    cube(m, "head:eye_r").rot = (0, 0, 0)
    resize(m, "head:eye_l", paint="eye_small")
    drop_cubes(m, "head:brow_r")
    B("head", "head:brow_torn", (1.25, 15.75 - d, -13.75), (3.0, 16.25 - d, -12.75), "tumor",
      pivot=(2.0, 16.0 - d, -13.25), rot=(0, 0, -16))
    # crescimento na cabeça, atrás da orelha rasgada (longe do olho)
    B("head", "head:node_a", (2.5, 15.5 - d, -10.75), (4.0, 17.0 - d, -9.25), "growth",
      pivot=(3.25, 16.25 - d, -10.0), rot=(18, 20, -30))
    B("head", "head:node_b", (3.5, 16.5 - d, -10.25), (4.5, 17.5 - d, -9.25), "growth",
      pivot=(4.0, 17.0 - d, -9.75), rot=(10, 35, -40))


# =================================================================================== pintura
def ramps(m):
    W.ramps(m)
    m.ramp("doente_meio", "ferro", chroma=0.42, warm=0.25, light=0.055)
    m.ramp("doente_escuro", "ferro", chroma=0.40, warm=0.10, light=-0.13)
    m.ramp("doente_claro", "pergaminho", chroma=0.20, light=-0.17)
    m.ramp("doente_ocre", "ferro", chroma=0.50, warm=0.55, light=0.0)
    m.ramp("carne_doente", "macula", chroma=0.75, light=0.01)
    m.ramp("osso_velho", "pergaminho", chroma=0.50, light=-0.07)


FERIDA = lab_of("D")
BILE = lab_of("E")


def blocks(c, size=1.0, seed=7):
    """Manchas em blocos (o desenho chapado do antigo, agora em meio pixel)."""
    return cell_rand(c["wx"], c["wy"], c["wz"], size, seed)


def flesh_lab(c, v=0.46, seed=11):
    f1, f2, cid = worley3(c["wx"], c["wy"], c["wz"], 0.75, seed=seed)
    n = fbm3(c["wx"], c["wy"], c["wz"], 0.7, 2, seed=seed + 1)
    col = ramp_color(c, "carne_doente", v + 0.22 * (cid - 0.5) + 0.12 * (n - 0.5) + 0.10 * (blocks(c) - 0.5)
                     + grain(c, seed + 2, 0.03))
    seam = seam_distance(c, f2 - f1) < 0.55
    return shade(col, -0.35 * seam)


def ao(c, strength=0.16):
    return 1.4 * edge_ao(c, strength / 1.4, 0.7) + face_shade(c, 0.04, -0.14)


def infection(c):
    """> 0 onde a Mácula tomou o pelo. Lado direito, mais forte no ombro, sobe pelo dorso e para no meio, com
    borda rasgada. -> campo (h, w)."""
    X, Y, Z = c["wx"], c["wy"], c["wz"]
    n = fbm3(X, Y, Z, 0.34, 3, seed=61) - 0.5
    shoulder_d = np.sqrt((X - 3.75) ** 2 + (Y - 14.0) ** 2 + (Z + 4.5) ** 2)
    hip_d = np.sqrt((X - 2.5) ** 2 + (Y - 12.0) ** 2 + (Z - 6.0) ** 2)
    f = (smoothstep(0.2, 2.6, X) * 0.55 + 0.75 * (1 - smoothstep(2.0, 6.5, shoulder_d))
         + 0.35 * (1 - smoothstep(1.0, 4.5, hip_d)))
    return f + 2.1 * n - 0.78


def add_layers(m, name, fn):
    """Acrescenta camadas por cima de um material do lobo, mantendo o recorte (alpha) das cartas."""
    base = m.face_paints[name]

    def wrapped(c):
        res = base(c)
        out = [res] if isinstance(res, Paint) else list(res)
        alpha = out[0].alpha
        return out + [p._replace(alpha=alpha) for p in fn(c)]
    wrapped._face = True
    m.face_paints[name] = wrapped


def corrupted_layers(strength=1.0):
    def fn(c):
        f = infection(c) * strength
        taken = f > 0.0
        rim = (f > -0.10) & ~taken
        flesh = shade(flesh_lab(c), ao(c))
        # a borda: o pelo morto escurece antes de virar carne
        dead = ramp_color(c, "carne_doente", 0.14 + grain(c, 63, 0.03))
        out = [Paint(rgb=to_rgb(shade(dead, ao(c))), mask=rim), Paint(rgb=to_rgb(flesh), mask=taken)]
        sore = taken & (f > 0.28) & (blocks(c, 0.5, 65) > 0.955)
        out.append(Paint(rgb=to_rgb(np.broadcast_to(FERIDA, flesh.shape)), mask=sore))
        bile = taken & (f < 0.16) & (blocks(c, 0.5, 66) > 0.93)
        out.append(Paint(rgb=to_rgb(shade(np.broadcast_to(BILE, flesh.shape), -0.12)), mask=bile))
        # falhas de pele no lado que ainda é lobo
        bald = (~taken) & (~rim) & (fbm3(c["wx"], c["wy"], c["wz"], 0.55, 2, seed=69) > 0.70) & (c["wx"] < 0.5)
        skin = ramp_color(c, "doente_ocre", 0.30 + 0.12 * (blocks(c, 0.5, 70) - 0.5))
        out.append(Paint(rgb=to_rgb(shade(skin, ao(c))), mask=bald))
        return out
    return fn


def face_wound(c):
    """A ferida que escorre do olho direito pela face."""
    X, wy, wz = c["wx"], c["wy"], c["wz"]
    n = noise3(X, wy, wz, 1.1, seed=71) - 0.5
    center = 1.75 + 0.35 * np.sin(wy * 1.7) + 0.6 * n
    run = (np.abs(X - center) < 0.75) & (wy < 13.0) & (wy > 9.8) & (wz < -11.5)
    deep = run & (np.abs(X - center) < 0.3 + 0.1 * (wy > 12.0))
    col = shade(ramp_color(c, "carne_doente", 0.55 + 0.1 * n), ao(c))
    pink = np.broadcast_to(FERIDA, col.shape)
    drip = deep & (blocks(c, 0.5, 72) > 0.55) & (wy > 10.8)
    return [Paint(rgb=to_rgb(col), mask=run), Paint(rgb=to_rgb(shade(pink, -0.04)), mask=drip)]


def paint(m):
    W.paint(m)
    for name in ("coat", "coat_leg", "ruff", "mane", "shank", "paw", "tail", "fur_hang", "fur_back", "fur_crest",
                 "fur_cheek", "fur_ruff", "fur_bib", "fur_tail", "ear_back", "ear_rim", "ear_tip"):
        add_layers(m, name, corrupted_layers())
    for name in ("head", "cheek", "muzzle", "jaw", "brow"):
        add_layers(m, name, corrupted_layers(0.42))
        add_layers(m, name, face_wound)
    fm = m.face_material

    @fm("flesh")
    def _(c):
        col = shade(flesh_lab(c, 0.40, 13), ao(c))
        raw = blocks(c, 0.5, 15) > 0.93
        return [Paint(rgb=to_rgb(col)), Paint(rgb=to_rgb(ramp_color(c, "carne_doente", 0.82)), mask=raw)]

    @fm("cavity")
    def _(c):
        # o buraco: quase preto, com fendas fundas de Ferida acesa entre as costelas
        v = 0.08 + 0.16 * (blocks(c, 1.0, 81) - 0.5) + 0.10 * noise3(c["wx"], c["wy"], c["wz"], 0.9, 82)
        col = ramp_color(c, "carne_doente", v)
        gaps = np.zeros((c["h"], c["w"]), bool)
        for z in W_gaps():
            gaps |= np.abs(c["wz"] - z) < 0.26
        slit = gaps & (c["wy"] > 11.2) & (c["wy"] < 13.2) & (noise3(c["wx"], c["wy"] * 0.5, c["wz"], 1.3, 83) > 0.50) \
            & (float(c["n"][0]) > 0.5)
        hot = np.broadcast_to(FERIDA, col.shape)
        return [Paint(rgb=to_rgb(col)), Paint(rgb=to_rgb(hot), mask=slit, glow=True)]

    def bone(base=0.62, grime=0.55):
        def fn(c):
            n = fbm3(c["wx"], c["wy"], c["wz"], 0.6, 3, seed=91)
            v = base + 0.18 * (n - 0.5) + 0.10 * (blocks(c, 0.5, 92) - 0.5) + grain(c, 93, 0.02)
            col = ramp_color(c, "osso_velho", v)
            dirt = smoothstep(0.52, 0.72, fbm3(c["wx"], c["wy"], c["wz"], 0.9, 2, seed=94))
            col = mix(col, ramp_color(c, "carne_doente", 0.42), grime * dirt)
            return Paint(rgb=to_rgb(shade(col, ao(c, 0.22))))
        return fn

    fm("rib")(bone(0.84, grime=0.22))
    fm("tail_bone")(bone(0.64))

    @fm("limb_bone")
    def _(c):
        base = bone(0.62)(c)
        torn = (c["wy"] > 6.9 + 1.2 * (noise3(c["wx"], c["wy"], c["wz"], 1.4, 95) - 0.5))
        return [base, Paint(rgb=to_rgb(shade(flesh_lab(c, 0.40, 96), ao(c))), mask=torn)]

    @fm("tumor")
    def _(c):
        col = flesh_lab(c, 0.50, 21)
        # a pele esticada: o topo das massas é mais claro, as dobras quase pretas
        col = shade(col, 0.20 * (float(c["n"][1]) > 0.5) + ao(c, 0.24))
        hair = (blocks(c, 0.5, 22) > 0.88) & (c["fy"] < 0.55)
        fur = ramp_color(c, "doente_escuro", 0.46 + grain(c, 23, 0.03))
        head = (blocks(c, 1.0, 24) > 0.93) & (float(c["n"][1]) > -0.3)
        return [Paint(rgb=to_rgb(col)), Paint(rgb=to_rgb(shade(fur, ao(c))), mask=hair),
                Paint(rgb=to_rgb(ramp_color(c, "carne_doente", 0.80)), mask=head)]

    def growth(hot):
        def fn(c):
            # base quase preta, meio roxo, topo claro; blocos de tom próprio, como no antigo
            head = c["cube"].name.endswith((":head", ":node_b"))
            t = 0.55 + 0.45 * c["fy"] if head else 0.55 * c["fy"]
            r = blocks(c, 1.0, 31)
            v = 0.10 + 0.52 * t + 0.26 * (r - 0.5) + grain(c, 32, 0.02)
            col = shade(ramp_color(c, "carne_doente", v), ao(c, 0.20))
            out = [Paint(rgb=to_rgb(col))]
            edge = (blocks(c, 0.5, 33) > 0.90) & (t > 0.55)
            out.append(Paint(rgb=to_rgb(ramp_color(c, "carne_doente", 0.86)), mask=edge))
            ring = (~np.asarray(head)) & (c["fy"] < 0.28) & (blocks(c, 0.5, 34) > 0.80)
            out.append(Paint(rgb=to_rgb(shade(np.broadcast_to(BILE, col.shape), -0.1)), mask=ring))
            if hot:
                up = float(c["n"][1]) > 0.5
                tip = (up & (blocks(c, 0.5, 35) > 0.62)) if up else (c["fy"] > 0.86) & (blocks(c, 0.5, 36) > 0.66)
                out.append(Paint(rgb=to_rgb(np.broadcast_to(FERIDA, col.shape)), mask=tip, glow=True))
            return out
        return fn

    fm("growth")(growth(False))
    fm("growth_hot")(growth(True))

    def pink_eye(rows, x_in, y_top):
        """Carta de olho: linhas de cima para baixo, colunas de dentro para fora. "." transparente, A sombra,
        B carne, C podridão, D ferida acesa, W o ponto claro."""
        colors = {"A": lab_of("A"), "B": lab_of("B"), "C": lab_of("C"), "D": lab_of((236, 96, 156)),
                  "W": lab_of((255, 190, 214))}

        def fn(c):
            h, w = c["h"], c["w"]
            col = np.zeros((h, w, 3))
            col[...] = colors["A"]
            alpha = np.zeros((h, w))
            lit = np.zeros((h, w), bool)
            top = c["wy"].max() + 0.25
            i = np.clip(((np.abs(c["wx"]) - np.abs(c["wx"]).min()) * 2 + 0.2).astype(int), 0, len(rows[0]) - 1)
            j = np.clip(((top - c["wy"]) * 2 - 0.2).astype(int), 0, len(rows) - 1)
            for jj, row in enumerate(rows):
                for ii, ch in enumerate(row):
                    if ch == ".":
                        continue
                    sel = (i == ii) & (j == jj)
                    col[sel] = colors[ch]
                    alpha[sel] = 1.0
                    if ch in "DW" and c["face"] == "north":
                        lit |= sel
            return Paint(rgb=to_rgb(col), alpha=alpha, glow=lit)
        return fn

    fm("eye_big")(pink_eye(["AAAAA",
                            "ADDWA",
                            "ADDDA",
                            ".AAAC"], 0.75, 0))
    fm("eye_small")(pink_eye(["..AA",
                              "AADA",
                              ".AAA"], 0.75, 0))


def W_gaps():
    """Z do meio de cada vão entre as costelas."""
    return [(RIB_Z[i] + 0.5 + RIB_Z[i + 1]) / 2 for i in range(len(RIB_Z) - 1)]


# =================================================================================== animação
tick = W.tick
pulse = W.pulse
plant_feet = W.plant_feet
leg_spec = W.leg_spec

# Instantes (segundos da animação): a ÚNICA fonte, usada nas poses e nos ticks do JSON.
BITE_HIT_1 = 0.30
BITE_HIT_2 = 0.60
BITE_LEN = 1.1
POUNCE_JUMP = 0.85       # fim do aviso: sai do chão
POUNCE_HIT = 1.05        # morde no ar
POUNCE_LAND = 1.20       # bate no chão e começa a derrapar
POUNCE_RISE = 2.35       # para de se contorcer e levanta
POUNCE_LEN = 2.6
# Impulso do salto de um mob de chão (não mira a distância): 1,15 percorre ~2,8 blocos até o golpe e ~4,5 no total.
POUNCE_FORWARD, POUNCE_UP = 1.9, 0.36

WALK = dict(L=0.74, stride=22.0, lift=2.8, stance=0.56, lame_stance=0.34)
RUN = dict(L=0.58, stride=42.0, lift=4.2, stance=0.30, lame_stance=0.22)

GROWTH_BONES = [g[0] for g in GROWTHS]


def throb(a, fn, amount=0.12):
    """Os blocos do dorso incham: fn(t) em 0..1, cada um um pouco defasado."""
    for i, b in enumerate(GROWTH_BONES):
        a.add(b, "scale", lambda t, i=i: tuple(amount * (0.6 + 0.1 * i) * fn(t - 0.06 * i) for _ in range(3)))


def tremble_growths(a, fn, deg=6.0):
    for i, b in enumerate(GROWTH_BONES):
        a.add(b, "rot", lambda t, i=i: (deg * fn(t) * math.sin(TAU * t * 9.0 + 2.1 * i), 0,
                                        deg * fn(t) * math.sin(TAU * t * 7.0 + 1.3 * i)))


def ears(a, fn_r, fn_l=None):
    a.add("ear_r", "rot", fn_r)
    a.add("ear_l", "rot", fn_l or fn_r)


def idle(m):
    L = 3.5
    a = m.anim("idle", L, loop=True)
    w = lambda t, k=1, p=0.0: math.sin(TAU * k * t / L + p)
    # respiração torta: dois fôlegos curtos e um engasgo
    breath = lambda t: pulse(t % L, 0.0, 0.35, 0.40, 0.75) + pulse(t % L, 0.80, 1.10, 1.14, 1.45) \
        + 1.4 * pulse(t % L, 1.75, 2.30, 2.40, 3.30)
    # a escala do peito estica as patas da frente (o IK não a vê): pouca; a respiração aparece na juba
    a.add("chest", "scale", lambda t: (0.012 * breath(t), 0.010 * breath(t), 0))
    a.add("mane_top", "scale", lambda t: (0.03 * breath(t), 0.07 * breath(t), 0))
    a.add("body", "pos", lambda t: (0.35 * w(t), -0.35 - 0.22 * breath(t), 0))
    a.add("body", "rot", lambda t: (0, 0, -1.8 - 1.0 * w(t)))
    # o espasmo: a cabeça é sacudida uma vez por ciclo
    fit = lambda t: pulse(t % L, 2.45, 2.52, 2.80, 2.98)
    shake = lambda t, p=0.0: fit(t) * math.sin(TAU * t * 10.0 + p)
    a.add("neck_1", "rot", lambda t: (-9 - 3 * w(t, 2) + 5 * shake(t, 0.7), 4 * w(t) + 9 * shake(t), 0))
    a.add("head", "rot", lambda t: (7 + 8 * shake(t, 1.9), 5 * w(t, 1, 1.0) + 8 * shake(t, 2.6), -14 * fit(t) + 10 * shake(t)))
    a.add("jaw", "rot", lambda t: (-7 - 3 * breath(t) - 14 * fit(t) * abs(math.sin(TAU * t * 8.0)), 0, 0))
    ears(a, lambda t: (10 + 20 * shake(t, 0.4), 0, -8 * fit(t)), lambda t: (6 * w(t, 1) + 12 * shake(t, 1.1), 0, 0))
    for i, b in enumerate(("tail_1", "tail_2", "tail_3")):
        a.add(b, "rot", lambda t, i=i: (3 * w(t, 2, -0.6 * i), 5 * w(t, 1, -0.7 * i) + (4 + 6 * i) * shake(t, i), 0))
    throb(a, lambda t: 0.5 + 0.5 * w(t, 2, -1.2), 0.10)
    tremble_growths(a, fit, 4.0)
    plant_feet(a, lambda t, front, sg: (np.array([0.0, 0.2 * fit(t) if front and sg > 0 else 0.0, 0.0]), 0.0), reg=0.025)


def limp_legs(table, spec):
    """Passada com a pata dianteira direita (a do osso) apoiando pouco tempo."""
    legs = []
    for s, front, ph in table:
        lame = front and s == "r"
        legs.append(dict(leg_spec(s, front), phase=ph, stance=spec["lame_stance"] if lame else spec["stance"],
                         lift=spec["lift"] + (1.0 if front else 0.0) + (0.8 if lame else 0.0),
                         toe_pitch=(-55 if lame else -48) if front else -18))
    return legs


def walk(m):
    """Manca: quando a pata de osso pega o peso, o corpo despenca sobre ela e sai depressa."""
    L = WALK["L"]
    a = m.anim("walk", L, loop=True)
    w = lambda t, k=1, p=0.0: math.sin(TAU * k * t / L + p)
    c2 = lambda t, p=0.0: math.cos(TAU * 2 * t / L - p)
    lame_phase = 0.54
    start = (1.0 - lame_phase) * L                       # quando a pata manca toca o chão

    def hurtful(t):
        u = (t - start) % L
        return pulse(u, 0.0, 0.09, 0.16, WALK["lame_stance"] * L + 0.12)
    a.add("body", "pos", lambda t: (0.55 * hurtful(t), -0.9 + 0.30 * c2(t, 1.0) - 1.15 * hurtful(t), 0))
    a.add("body", "rot", lambda t: (-3.0 * hurtful(t), 0, -2.0 - 6.0 * hurtful(t) + 1.0 * w(t)))
    a.add("chest", "rot", lambda t: (0, 3.5 * w(t), 0))
    a.add("pelvis", "rot", lambda t: (0, -4.0 * w(t), 2.0 * hurtful(t)))
    a.add("neck_1", "rot", lambda t: (-12 + 2.0 * c2(t, 1.2) + 9.0 * hurtful(t - 0.05), -2.0 * w(t), 0))
    a.add("head", "rot", lambda t: (9 - 3.0 * hurtful(t - 0.08), 0, -6.0 * hurtful(t)))
    a.add("jaw", "rot", lambda t: (-8 - 9 * hurtful(t - 0.04), 0, 0))
    ears(a, lambda t: (14 + 12 * hurtful(t), 0, 0))
    for i, b in enumerate(("tail_1", "tail_2", "tail_3")):
        a.add(b, "rot", lambda t, i=i: (-4 + 2.5 * c2(t, 1.6 + 0.7 * i), 6 * w(t, 1, -0.9 * (i + 1)), 0))
    throb(a, lambda t: 0.5 + 0.5 * w(t, 1, 0.4), 0.06)
    tremble_growths(a, lambda t: hurtful(t - 0.04), 3.0)
    table = (("r", False, 0.0), ("l", True, 0.04), ("l", False, 0.5), ("r", True, lame_phase))
    step_cycle(a, limp_legs(table, WALK), stride=WALK["stride"], lift=WALK["lift"], stance=WALK["stance"])


def run(m):
    """Galope desigual, cabeça baixa e boca aberta."""
    L = RUN["L"]
    a = m.anim("run", L, loop=True)
    flex = lambda t: math.sin(TAU * t / L - 0.5)
    c1 = lambda t, p=0.0: math.cos(TAU * t / L - p)
    a.add("body", "pos", lambda t: (0.5 * c1(t, 3.9), -1.7 + 1.5 * c1(t, 4.4), 0.8 * flex(t)))
    a.add("body", "rot", lambda t: (7.5 * c1(t, 2.2), 3.0 * c1(t, 1.0), -3.0 - 3.5 * c1(t, 3.8)))
    a.add("chest", "rot", lambda t: (-7 * flex(t), 0, 0))
    a.add("pelvis", "rot", lambda t: (9 * flex(t), 0, 0))
    a.add("neck_1", "rot", lambda t: (-12 + 6 * flex(t) - 5 * c1(t, 2.2), 0, 0))
    a.add("neck_2", "rot", lambda t: (-5, 0, 0))
    a.add("head", "rot", lambda t: (15 - 3 * c1(t, 2.6), 0, -6 * c1(t, 1.4)))
    a.add("jaw", "rot", lambda t: (-18 - 7 * c1(t, 1.0), 0, 0))
    a.add("tongue", "rot", lambda t: (-6 * c1(t, 1.8), 0, 0))
    ears(a, lambda t: (36 + 6 * c1(t, 1.2), 0, 0))
    for i, b in enumerate(("tail_1", "tail_2", "tail_3")):
        a.add(b, "rot", lambda t, i=i: ((-34, -14, -12)[i] + 7 * math.sin(TAU * t / L - 1.3 - 0.8 * i), 0, 0))
    tremble_growths(a, lambda t: 0.5 + 0.5 * c1(t, 2.8), 3.5)
    table = (("r", False, 0.0), ("l", False, 0.13), ("l", True, 0.46), ("r", True, 0.62))
    step_cycle(a, limp_legs(table, RUN), stride=RUN["stride"], lift=RUN["lift"], stance=RUN["stance"])


def bite(m):
    """Duas bocadas, a cabeça sacudindo de um lado para o outro."""
    H1, H2, L = BITE_HIT_1, BITE_HIT_2, BITE_LEN
    a = m.anim("bite", L)
    a.keys("body", "pos", {0.0: (0, 0, 0), 0.18: (0, -1.8, 1.8), H1: (-0.8, -1.4, -3.0), H1 + 0.14: (0, -1.6, -1.4),
                           H2: (0.9, -1.5, -3.4), H2 + 0.18: (0.2, -1.5, -2.4), L: (0, 0, 0)}, "inout")
    a.keys("body", "rot", {0.0: (0, 0, 0), 0.18: (-4, 0, 0), H1: (-6, 5, 5), H1 + 0.14: (-3, -4, -3),
                           H2: (-6, -6, -6), H2 + 0.2: (-3, 0, 0), L: (0, 0, 0)}, "inout")
    a.keys("neck_1", "rot", {0.0: (0, 0, 0), 0.18: (-8, -10, 0), H1: (-12, 16, 0), H1 + 0.14: (-4, -4, 0),
                             H2: (-12, -18, 0), H2 + 0.14: (-8, 6, 0), H2 + 0.28: (-6, -6, 0), L: (0, 0, 0)}, "inout")
    a.keys("neck_2", "pos", {0.0: (0, 0, 0), 0.18: (0, 0, 0.9), H1: (0, 0, -1.6), H1 + 0.14: (0, 0, 0.2),
                             H2: (0, 0, -1.8), H2 + 0.2: (0, 0, -0.6), L: (0, 0, 0)}, "inout")
    a.keys("head", "rot", {0.0: (0, 0, 0), 0.18: (22, -8, 12), H1 - 0.03: (10, 8, -10), H1 + 0.03: (-8, 12, -18),
                           H1 + 0.16: (16, -6, 14), H2 - 0.03: (8, -10, 12), H2 + 0.03: (-10, -14, 20),
                           H2 + 0.14: (-4, 12, -22), H2 + 0.28: (0, -10, 16), L: (0, 0, 0)}, "inout")
    a.keys("jaw", "rot", {0.0: (0, 0, 0), 0.20: (-40, 0, 0), H1 - 0.05: (-40, 0, 0), H1 + 0.02: (-2, 0, 0),
                          H1 + 0.15: (-36, 0, 0), H2 - 0.05: (-38, 0, 0), H2 + 0.02: (-2, 0, 0),
                          H2 + 0.25: (-6, 0, 0), L: (0, 0, 0)}, "inout")
    ears(a, lambda t: (42 * pulse(t, 0.0, 0.16, H2 + 0.2, L), 0, 0))
    a.add("tail_1", "rot", lambda t: (-26 * pulse(t, 0.05, 0.3, H2 + 0.1, L), 10 * math.sin(TAU * t * 3.0) * pulse(t, 0.1, 0.3, H2, L), 0))
    a.add("tail_2", "rot", lambda t: (-10 * pulse(t, 0.1, 0.35, H2 + 0.1, L), 0, 0))
    a.add("tail_3", "rot", lambda t: (-8 * pulse(t, 0.1, 0.35, H2 + 0.1, L), 0, 0))
    tremble_growths(a, lambda t: pulse(t, 0.2, H1, H2 + 0.15, L), 7.0)

    def feet(t, front, sg):
        step = pulse(t, 0.14, H1, H2 + 0.2, L)
        if front:
            lift = math.sin(math.pi * min(1.0, max(0.0, (t - 0.16) / 0.14))) if sg < 0 else 0.0
            return np.array([sg * 0.5 * step, 1.4 * lift, -2.4 * step if sg < 0 else -0.8 * step]), 0.0
        return np.array([sg * 0.4 * step, 0.0, 0.5 * step]), 0.0
    plant_feet(a, feet)


def pounce(m):
    """O bote. Aviso longo (gane, agacha, treme, os blocos e as costelas incham), salto, e depois ele derrapa,
    tomba sobre o lado doente e se contorce: a janela do jogador."""
    J, H, LAND, RISE, L = POUNCE_JUMP, POUNCE_HIT, POUNCE_LAND, POUNCE_RISE, POUNCE_LEN
    a = m.anim("pounce", L)
    load = lambda t: pulse(t, 0.05, 0.40, J - 0.06, J + 0.02)               # armando
    down = lambda t: pulse(t, LAND, LAND + 0.22, RISE - 0.05, L - 0.02)     # caído
    fit = lambda t: pulse(t, LAND + 0.25, LAND + 0.40, RISE - 0.20, RISE)   # convulsão
    shk = lambda t, f=11.0, p=0.0: math.sin(TAU * t * f + p)
    a.keys("body", "pos", {0.0: (0, 0, 0), 0.40: (0, -3.6, 1.8), J - 0.06: (0, -3.9, 2.6), J + 0.08: (0, 1.4, -1.2),
                           H: (0, 1.8, -2.2), LAND: (0, -1.2, -1.6), LAND + 0.22: (2.2, -4.35, -0.6),
                           RISE - 0.05: (2.2, -4.25, 0.2), RISE + 0.16: (0.3, -1.4, 0.2), L: (0, 0, 0)}, "inout")
    a.keys("body", "rot", {0.0: (0, 0, 0), 0.40: (-6, 0, 0), J - 0.06: (-4, 0, 0), J + 0.08: (18, 0, 0),
                           H: (3, 0, 0), LAND: (-13, 6, -6), LAND + 0.22: (-4, 15, -27),
                           RISE - 0.05: (-3, 13, -26), RISE + 0.16: (0, 2, -5), L: (0, 0, 0)}, "inout")
    a.add("body", "rot", lambda t: (0, 3.0 * fit(t) * shk(t, 6.0, 0.5), 3.5 * fit(t) * shk(t, 5.0) + 1.5 * load(t) * shk(t)))
    a.add("pelvis", "rot", lambda t: (0, 7 * fit(t) * shk(t, 5.0, 2.0) + 4 * load(t) * shk(t, 8.0), 0))
    a.add("chest", "rot", lambda t: (-8 * load(t), 0, 0))
    a.add("mane_top", "scale", lambda t: (0.14 * load(t), 0.30 * load(t) + 0.10 * fit(t) * abs(shk(t, 3.0)), 0))
    a.keys("neck_1", "rot", {0.0: (0, 0, 0), 0.20: (8, 0, 0), 0.40: (-16, 0, 0), J: (-14, 0, 0), J + 0.10: (4, 0, 0),
                             H: (-8, 0, 0), LAND: (-10, 6, 0), LAND + 0.22: (-22, 22, 0), RISE: (-19, 18, 0),
                             L: (0, 0, 0)}, "inout")
    # o ganido: a cabeça joga para cima antes de agachar
    a.keys("head", "rot", {0.0: (0, 0, 0), 0.16: (26, 0, -10), 0.40: (18, 0, 0), J: (14, 0, 0), H - 0.05: (6, 0, -8),
                           H + 0.05: (-14, 0, 12), LAND + 0.22: (6, 8, -20), RISE: (10, 0, -14), L: (0, 0, 0)}, "inout")
    a.add("head", "rot", lambda t: (7 * fit(t) * shk(t, 9.0), 14 * fit(t) * shk(t, 7.0, 1.2),
                                    10 * fit(t) * shk(t, 8.0, 2.4) + 3 * load(t) * shk(t, 12.0)))
    a.keys("jaw", "rot", {0.0: (0, 0, 0), 0.14: (-26, 0, 0), 0.40: (-9, 0, 0), J: (-12, 0, 0), H - 0.08: (-42, 0, 0),
                          H + 0.02: (-2, 0, 0), LAND + 0.22: (-20, 0, 0), RISE: (-14, 0, 0), L: (0, 0, 0)}, "inout")
    a.add("jaw", "rot", lambda t: (-14 * fit(t) * abs(shk(t, 6.0)), 0, 0))
    a.add("tongue", "rot", lambda t: (-10 * fit(t) * abs(shk(t, 4.0)), 8 * fit(t) * shk(t, 5.0), 0))
    ears(a, lambda t: (44 * pulse(t, 0.02, 0.3, RISE, L) + 14 * fit(t) * shk(t, 10.0), 0, 0))
    a.add("tail_1", "rot", lambda t: (-22 * pulse(t, 0.1, 0.4, LAND, LAND + 0.2) - 17 * down(t),
                                      12 * fit(t) * shk(t, 4.0), 0))
    a.add("tail_2", "rot", lambda t: (-10 * pulse(t, 0.1, 0.4, LAND, LAND + 0.2) - 17 * down(t),
                                      18 * fit(t) * shk(t, 4.5, 1.0), 0))
    a.add("tail_3", "rot", lambda t: (-8 * pulse(t, 0.1, 0.4, LAND, LAND + 0.2) - 20 * down(t),
                                      24 * fit(t) * shk(t, 5.0, 2.0), 0))
    throb(a, lambda t: load(t) * (0.8 + 0.2 * shk(t, 5.0)) + 0.4 * fit(t) * abs(shk(t, 3.0)), 0.26)
    tremble_growths(a, lambda t: load(t) + fit(t), 6.0)

    def feet(t, front, sg):
        if front:
            air = pulse(t, J - 0.02, J + 0.10, H + 0.05, LAND)
            splay = down(t)
            thrash = fit(t) * max(0.0, shk(t, 4.0, 0.0 if sg > 0 else math.pi))
            off = np.array([sg * (0.3 * air + 2.2 * splay), 5.4 * air + 2.2 * thrash * (sg < 0),
                            -6.0 * air - 3.2 * splay + 1.5 * thrash])
            if sg > 0:
                off = off + np.array([0.0, 0.22 * load(t) + 0.3 * down(t), 0.0])
            else:
                off = off + np.array([0.0, 0.18 * down(t), 0.0])
            return off, -24.0 * air - 25.0 * thrash * (sg < 0)
        air = pulse(t, J + 0.05, H, LAND, LAND + 0.14)
        push = pulse(t, J - 0.04, J + 0.05, J + 0.07, J + 0.14)
        kick = fit(t) * max(0.0, shk(t, 5.0, 1.5 if sg > 0 else 4.0))
        off = np.array([sg * 1.8 * down(t), 3.6 * air + 2.4 * kick * (sg < 0) + 0.55 * down(t)
                        + 0.5 * pulse(t, LAND + 0.04, LAND + 0.12, LAND + 0.18, LAND + 0.3),
                        5.2 * air + 1.5 * push + 2.0 * down(t) - 2.5 * kick])
        return off, -38.0 * air - 20.0 * kick * (sg < 0)
    plant_feet(a, feet, reg=0.03)


def hurt(m):
    """Encolhe o lado doente e os blocos tremem."""
    L = 0.5
    a = m.anim("hurt", L)
    k = lambda t: pulse(t, 0.0, 0.08, 0.14, L)
    a.add("body", "pos", lambda t: (0.9 * k(t), -1.6 * k(t), 1.0 * k(t)))
    a.add("body", "rot", lambda t: (-2 * k(t), -5 * k(t), -7 * k(t)))
    a.add("pelvis", "rot", lambda t: (0, 8 * k(t), 0))
    a.add("neck_1", "rot", lambda t: (6 * k(t), 16 * k(t), 0))
    a.add("head", "rot", lambda t: (10 * k(t), 12 * k(t), -18 * k(t)))
    a.add("jaw", "rot", lambda t: (-24 * pulse(t, 0.0, 0.06, 0.2, L), 0, 0))
    ears(a, lambda t: (46 * k(t), 0, 0))
    a.add("tail_1", "rot", lambda t: (14 * k(t), 0, 0))
    tremble_growths(a, k, 12.0)
    plant_feet(a)


def animate(m):
    idle(m)
    walk(m)
    run(m)
    bite(m)
    pounce(m)
    hurt(m)


# =================================================================================== comportamento
def mob_json(ident):
    # sons próprios (forja de som, receita `corrupted_wolf`): o volume acima de 1 só aumenta o alcance
    own = lambda name, volume=1.0, jitter=0.04: {"sound": f"oldstories:fx.mob_corrupted_wolf_{name}", "volume": volume,
                                                 "pitch": 1.0, "pitch_jitter": jitter}
    dust = lambda tick_, count, offset, spread, scale=0.9: {
        "tick": tick_, "particle": {"type": "minecraft:dust", "color": [0.76, 0.35, 0.55], "scale": scale},
        "count": count, "offset": offset, "spread": spread, "speed": 0.02}
    end = tick(POUNCE_LAND)
    return {
        "name": MOB_NAME,
        "level": 3,
        "behavior": "melee",
        "scale": 1.1,
        "texture": f"oldstories:textures/entity/{ident}.png",
        "size": "medium", "health": 75,
        "damage": 10,
        "defense": 2,
        "speed": 0.3,
        "follow_range": 18,
        "xp": 40,
        "coins_min": 1,
        "coins_max": 4,
        "drops": [{"item": "minecraft:rotten_flesh", "chance": 0.6, "min": 1, "max": 2},
                  {"item": "minecraft:leather", "chance": 0.2}],
        "sounds": {
            "ambient": own("ambient", 0.55, 0.06),
            "ambient_interval_ticks": 180,
            "hurt": own("hurt", 0.9),
            "death": own("death", 1.0, 0.03),
        },
        "spacing": {"after": ["bite"], "chance": 0.35, "distance": 3.3, "min_ticks": 18, "max_ticks": 30, "circle_degrees": 25, "speed": 1.2, "next": "pounce", "needs_next": True},
        "model": {
            "geo": f"oldstories:{ident}",
            "width": 0.9,
            "height": 1.1,
            "hurt_ticks": 10,
            "family": "corrupted_wolf",
            "ambient": [{"every_ticks": 14, "particle": {"type": "minecraft:dust", "color": [0.45, 0.13, 0.28],
                                                          "scale": 0.6},
                         "count": 2, "offset": [0.3, 1.0, 0.0], "spread": [0.2, 0.15, 0.35], "speed": 0.0}],
            "attacks": [
                {"anim": "bite", "weight": 3, "min_range": 0.0, "max_range": 1.1,
                 "length_ticks": round(BITE_LEN * 20), "cooldown_ticks": 18, "turn_speed": 26,
                 "sound": own("bite_warn", 0.9, 0.03),
                 "lunges": [{"tick": tick(BITE_HIT_1) - 2, "forward": 0.18},
                            {"tick": tick(BITE_HIT_2) - 2, "forward": 0.18}],
                 "hits": [{"tick": tick(BITE_HIT_1), "damage": 0.7, "reach": 0.55, "arc": 100,
                           "sound": own("bite", 1.0)},
                          {"tick": tick(BITE_HIT_2), "damage": 0.7, "reach": 0.55, "arc": 100, "knockback": 0.2,
                           "sound": own("bite_two", 1.0)}]},
                {"anim": "pounce", "weight": 4, "min_range": 2.5, "max_range": 5.0,
                 "length_ticks": round(POUNCE_LEN * 20) + 1, "cooldown_ticks": 20, "turn_speed": 20,
                 "recharge_ticks": 120,
                 # o aviso por som: o ganido dobrado, que cala quando ele sai do chão (alcance maior: é o aviso do golpe mais perigoso)
                 "sound": own("pounce_warn", 1.4, 0.03),
                 "effects": [dust(4, 8, [0.3, 1.2, 0.0], [0.3, 0.2, 0.4]),
                             dust(10, 14, [0.3, 1.2, 0.0], [0.35, 0.25, 0.45], 1.1),
                             dust(16, 22, [0.3, 1.2, 0.0], [0.4, 0.3, 0.5], 1.3),
                             {"tick": end, "particle": {"type": "minecraft:dust_plume"}, "count": 18,
                              "anchor": "ground", "shape": "disc", "radius": 0.8, "speed": 0.05},
                             dust(end + 10, 10, [0.0, 0.5, 0.0], [0.5, 0.2, 0.5], 0.8)],
                 # toca sempre, acertando ou não: a saída do chão e a queda (o golpe esquivado não fica mudo)
                 "sounds": [dict(own("pounce_leap", 0.9), tick=tick(POUNCE_JUMP)), dict(own("pounce_land", 1.0), tick=tick(POUNCE_LAND))],
                 "lunges": [{"tick": tick(POUNCE_JUMP), "forward": POUNCE_FORWARD, "up": POUNCE_UP, "aim": True}],
                 "hits": [{"tick": tick(POUNCE_HIT), "damage": 1.5, "reach": 0.9, "arc": 120, "lock_ticks": 4, "knockback": 0.9,
                           "lift": 0.12, "sound": own("pounce_bite", 1.1)}]},
            ],
        },
    }


def build(ident="corrupted_wolf"):
    m = Model(ident, texture=256, nature="bestial/corrompido", k=2, color="free", body="quadruped",
              waive={"focal_point": "o foco é o rosto: o olho direito é a maior mancha acesa contínua; as pontas dos "
                                    "blocos e as fendas das costelas são pontos pequenos e soltos (ficha); conferido no 04_head"})
    ramps(m)
    W.geometry(m)
    corrupt(m)
    paint(m)
    m.tex_base_setup = W.use_variant(SICK_COAT)
    m.mob_json = mob_json(ident)
    animate(m)
    m.gait("walk")
    m.gait("run")
    m.preview = {"center": (0, 10, -2), "scale": 5.6}
    return m
