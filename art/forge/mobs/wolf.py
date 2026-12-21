"""Lobo (`wolf`): o lobo magro da campina. Neutro, avisa uma vez, não anda sozinho.

Ficha: art/forge/fichas/wolf.md. Pernas longas e finas, peito fundo e cintura recolhida, colar de juba nos
ombros, cabeça carregada abaixo da linha deles, orelhas pontudas, cauda cheia e caída. Ponto focal: os olhos
âmbar sob a testa escura, acima do focinho claro de nariz preto.

Este esqueleto é o "antes" do Lobo Corrompido: `geometry()` e `paint()` ficam separados para ele reusar.

Convenções: +Y para cima, o mob olha para −Z, +X é a direita. Tudo em meio pixel (k=2). Chão em y=0.

Forma aprovada em 2026-11-29. Animações e comportamento (neutro) neste mesmo arquivo; o build emite o mob JSON.
"""
import math

import numpy as np

from forge.core import (Model, Paint, edge_ao, face_shade, grain, fbm3, noise3, smoothstep, cell_rand, ragged,
                        ramp_color, mix, shade, tint, lab_of, to_rgb, strands, TAU, leg_ik, step_cycle)

MOB_NAME = "Lobo"

# Olho: carta rente à face, 4 x 3 texels. Linhas de cima para baixo, colunas de DENTRO (focinho) para FORA.
# "." transparente (o pelo da face aparece), L contorno, a âmbar, g âmbar claro, P pupila.
EYE = ["....",
       ".LLL",
       "LaPg"]
HEAD_DROP = 0.25        # a cabeça é montada na altura do pescoço reto e descida isto: carregada abaixo dos ombros
SIDE = {"r": 1, "l": -1}

# --------------------------------------------------------------------------- juntas (px de modelo, y, z)
# Pernas: cada ponto é (y, z); o x é fixo por trecho. A última junta é o pivô da pata, a 1 px do chão.
FRONT_X = 2.75
HIND_X = 2.75
FRONT = [(12.5, -5.0), (8.5, -3.6), (3.4, -4.4), (1.25, -5.2)]      # ombro, cotovelo, carpo, boleto
HIND = [(12.25, 5.25), (8.25, 3.0), (4.9, 7.2), (1.25, 6.2)]        # quadril, joelho, jarrete, boleto
FRONT_BONES = ["arm", "forearm", "wrist", "forepaw"]
HIND_BONES = ["thigh", "shin", "hock", "hindpaw"]


def half(v):
    return round(v * 2) / 2


def pitch(a, b):
    """Rotação X (graus) que leva o eixo −Y a apontar de a para b, pontos (y, z)."""
    dy, dz = b[0] - a[0], b[1] - a[1]
    return math.degrees(math.atan2(-dz, -dy))


def limb(m, names, parent, x, joints):
    """Cadeia de ossos de uma perna. Cada osso é montado reto para baixo no layout e girado em X até a junta
    seguinte. -> [(osso, pivô no layout, comprimento)]. O último é a pata, nivelada (anula a soma)."""
    out = []
    piv = np.array([x, joints[0][0], joints[0][1]], float)
    total = 0.0
    par = parent
    for i, name in enumerate(names[:-1]):
        ang = pitch(joints[i], joints[i + 1])
        length = math.dist(joints[i], joints[i + 1])
        m.bone(name, par, tuple(np.round(piv, 4)), (round(ang - total, 3), 0, 0))
        out.append((name, tuple(piv), length))
        total = ang
        par = name
        piv = piv - np.array([0.0, length, 0.0])
    paw = names[-1]
    m.bone(paw, par, tuple(np.round(piv, 4)), (round(-total, 3), 0, 0))
    out.append((paw, tuple(piv), 0.0))
    return out


def seg(m, bone, part, piv, x0, x1, y0, y1, z0, z1, mat, **kw):
    """Caixa em coordenadas relativas ao pivô."""
    px, py, pz = piv
    return m.box(bone, f"{bone}:{part}", (px + x0, py + y0, pz + z0), (px + x1, py + y1, pz + z1), mat, **kw)


def mx(a, b, sg):
    """Intervalo em X espelhado pelo lado (sg = +1 direita, −1 esquerda)."""
    return (a, b) if sg > 0 else (-b, -a)


# =================================================================================== geometria
def snap_boxes(m):
    """Tamanhos em múltiplos de meio pixel (arredonda 'to' a partir de 'frm')."""
    raw = m.box

    def box(bone, name, frm, to, paint=None, **kw):
        to = tuple(f if abs(t - f) < 1e-6 else f + max(0.5, round((t - f) * 2 + 1e-6) / 2) for f, t in zip(frm, to))
        return raw(bone, name, frm, to, paint, **kw)
    m.box = box


def geometry(m):
    snap_boxes(m)
    m.bone("root", None, (0, 0, 0))
    m.bone("body", "root", (0, 12, 1))
    m.bone("chest", "body", (0, 12.5, 0.5))
    m.bone("pelvis", "body", (0, 12.5, 1.0))
    torso(m)
    legs(m)
    neck_head(m)
    drop_head(m)
    mane(m)
    tail(m)


def drop_head(m):
    snout = ("bridge", "muzzle", "muzzle_tip", "nose", "nose_under", "palate", "fang_", "tooth_", "lip_")
    for c in m.cubes:
        part = c.name.split(":")[-1]
        if (c.bone == "head" and part.startswith(snout)) or c.bone in ("jaw", "tongue"):
            c.pivot, c.rot = (0.0, 14.0, -13.5), (-5, 0, 0)
    names = m.subtree("head")
    for n in names:
        b = m.bones[n]
        b.pivot = (b.pivot[0], b.pivot[1] - HEAD_DROP, b.pivot[2])
    for c in m.cubes:
        if c.bone in names:
            c.frm = (c.frm[0], c.frm[1] - HEAD_DROP, c.frm[2])
            c.to = (c.to[0], c.to[1] - HEAD_DROP, c.to[2])
            if c.pivot:
                c.pivot = (c.pivot[0], c.pivot[1] - HEAD_DROP, c.pivot[2])


def torso(m):
    B = m.box
    # ---- peito: largo e fundo, a quilha desce até o cotovelo; ombros de lobo, não de galgo
    B("chest", "chest:ribcage", (-3.75, 9.25, -7.0), (3.75, 15.25, -2.0), "coat")
    B("chest", "chest:keel", (-2.75, 8.0, -6.75), (2.75, 9.25, -2.25), "coat")
    B("chest", "chest:brisket", (-2.25, 8.5, -8.0), (2.25, 13.0, -7.0), "coat")
    B("chest", "chest:prow", (-1.5, 9.0, -8.5), (1.5, 12.0, -8.0), "coat")
    B("chest", "chest:withers", (-2.75, 15.25, -6.5), (2.75, 16.25, -2.75), "coat")
    B("chest", "chest:back_rib", (-3.25, 9.5, -2.0), (3.25, 14.75, 1.25), "coat")
    B("chest", "chest:spine", (-1.5, 14.75, -2.75), (1.5, 15.25, 0.5), "coat")
    # ---- lombo cheio (cintura recolhida, sem vespa) e anca um pouco abaixo da cernelha
    B("pelvis", "pelvis:loin", (-2.75, 10.5, 0.5), (2.75, 14.25, 4.0), "coat")
    B("pelvis", "pelvis:belly", (-2.0, 10.0, 0.75), (2.0, 10.5, 3.5), "coat")
    B("pelvis", "pelvis:rump", (-3.0, 10.0, 3.5), (3.0, 14.5, 7.5), "coat")
    B("pelvis", "pelvis:croup", (-2.0, 14.5, 3.75), (2.0, 15.0, 7.0), "coat")
    B("pelvis", "pelvis:seat", (-2.0, 10.75, 7.5), (2.0, 13.75, 8.5), "coat")
    # pelo: franja da barriga, pelo do flanco, culote cheio
    for s, sg in SIDE.items():
        x = 3.6 * sg
        m.card("chest", f"chest:fringe_{s}", (x, 7.25, -6.5), (x, 10.0, -0.5), "fur_hang")
        x = 3.0 * sg
        m.card("pelvis", f"pelvis:culotte_{s}", (x, 8.5, 5.5), (x, 13.0, 9.75), "fur_back")
        x = 3.1 * sg
        m.card("pelvis", f"pelvis:hip_fur_{s}", (x, 11.0, 1.0), (x, 14.5, 5.5), "fur_back")
    m.card("pelvis", "pelvis:ridge", (0, 13.75, 1.0), (0, 15.75, 6.5), "fur_crest")
    m.card("chest", "chest:belly_tuft", (0, 7.0, -5.5), (0, 8.25, -1.0), "fur_hang")


def legs(m):
    for s, sg in SIDE.items():
        # ------------------------------------------------ dianteira
        names = [f"{n}_{s}" for n in FRONT_BONES]
        rows = limb(m, names, "chest", FRONT_X * sg, FRONT)
        (arm, pa, la), (fore, pf, lf), (wr, pw, lw), (paw, pp, _) = rows
        # escápula e ombro musculoso (por fora do peito)
        seg(m, arm, "scapula", pa, *mx(0.0, 1.75, sg), -1.0, 2.25, -1.75, 1.5, "coat")
        seg(m, arm, "scap_top", pa, *mx(-0.25, 1.0, sg), 2.25, 3.0, -0.75, 1.25, "coat")
        seg(m, arm, "upper", pa, -1.25, 1.25, -half(la) + 0.5, 0.0, -1.5, 1.5, "coat_leg")
        seg(m, arm, "triceps", pa, -1.0, 1.0, -half(la) + 1.0, -0.5, 1.0, 2.25, "coat_leg")
        seg(m, fore, "elbow", pf, -1.0, 1.0, -0.75, 1.0, 0.25, 2.0, "coat_leg")
        seg(m, fore, "radius", pf, -1.0, 1.0, -half(lf), 0.25, -1.0, 1.0, "shank")
        seg(m, fore, "flexor", pf, -0.75, 0.75, -half(lf) + 1.25, -0.25, 0.75, 1.5, "shank")
        m.card(fore, f"{fore}:feather", (pf[0], pf[1] - 4.25, pf[2] + 0.75), (pf[0], pf[1] + 0.75, pf[2] + 2.75),
               "fur_back")
        seg(m, wr, "carpus", pw, -1.25, 1.25, -0.75, 0.5, -1.0, 1.0, "shank")
        seg(m, wr, "pastern", pw, -0.75, 0.75, -half(lw) - 0.25, -0.5, -1.0, 0.75, "shank")
        seg(m, wr, "dewclaw", pw, *mx(-1.5, -1.0, sg), -1.0, -0.5, 0.25, 0.75, "claw")
        paw_geo(m, paw, pp, wide=True)
        # ------------------------------------------------ traseira
        names = [f"{n}_{s}" for n in HIND_BONES]
        rows = limb(m, names, "pelvis", HIND_X * sg, HIND)
        (th, pt, lt), (sh, ps, ls), (hk, ph, lh), (paw, pp, _) = rows
        seg(m, th, "haunch", pt, *mx(-1.25, 1.0, sg), -3.5, 0.75, -2.0, 2.0, "coat")
        seg(m, th, "ham", pt, *mx(-1.25, 0.75, sg), -half(lt) + 0.5, -2.0, -1.5, 2.25, "coat_leg")
        seg(m, th, "knee", pt, -1.0, 1.0, -half(lt) - 0.25, -half(lt) + 1.5, -1.5, 0.75, "coat_leg")
        seg(m, sh, "tibia", ps, -1.0, 1.0, -half(ls), 0.5, -1.0, 1.0, "shank")
        seg(m, sh, "gastroc", ps, -0.75, 0.75, -half(ls) + 1.5, 0.25, 0.5, 2.0, "coat_leg")
        m.card(sh, f"{sh}:feather", (ps[0], ps[1] - 3.75, ps[2] + 1.0), (ps[0], ps[1] + 0.5, ps[2] + 2.75),
               "fur_back")
        seg(m, hk, "heel", ph, -1.0, 1.0, -0.5, 1.0, 0.0, 1.75, "shank")          # calcâneo saltado
        seg(m, hk, "metatarsus", ph, -0.75, 0.75, -half(lh) - 0.25, 0.25, -1.0, 0.75, "shank")
        paw_geo(m, paw, pp, wide=False)


def paw_geo(m, bone, p, wide):
    """Pata grande de lobo: almofada, quatro dedos (os do meio à frente) e uma garra em cada. O pivô fica a 1,25
    px do chão."""
    w = 1.5 if wide else 1.25
    ground = -FRONT[-1][0]            # a junta da pata fica a 1,25 px do chão no mundo (o pivô do layout é outro)
    y = lambda h: ground + h          # altura h do chão, relativa ao pivô
    seg(m, bone, "ankle", p, -1.0, 1.0, y(0.75), y(2.0), -1.0, 0.75, "shank")
    seg(m, bone, "pad", p, -w, w, y(0.0), y(1.25), -1.5, 1.0, "paw", tags=("foot",))
    xs = [(-w, -w + 0.5), (-0.75, -0.25), (0.25, 0.75), (w - 0.5, w)]
    for i, (x0, x1) in enumerate(xs):
        fwd = 0.5 if i in (1, 2) else 0.0
        seg(m, bone, f"toe{i}", p, x0, x1, y(0.0), y(1.0), -2.5 - fwd, -1.5, "paw")
        seg(m, bone, f"claw{i}", p, x0, x1, y(0.0), y(0.5), -3.0 - fwd, -2.5 - fwd, "claw")


def neck_head(m):
    B = m.box
    # ---- pescoço: curto e grosso, quase todo enterrado na juba
    m.bone("neck_1", "chest", (0, 13.25, -6.0))
    m.bone("neck_2", "neck_1", (0, 12.75, -8.25))
    B("neck_1", "neck_1:core", (-2.75, 10.5, -9.0), (2.75, 15.0, -5.5), "coat", pivot=(0, 13.25, -6), rot=(-14, 0, 0))
    B("neck_1", "neck_1:throat", (-2.0, 9.25, -9.0), (2.0, 10.75, -6.25), "ruff", pivot=(0, 11, -6.5), rot=(-20, 0, 0))
    B("neck_2", "neck_2:core", (-2.25, 10.5, -10.25), (2.25, 14.75, -8.0), "coat", pivot=(0, 12.75, -8.25), rot=(-6, 0, 0))
    B("neck_2", "neck_2:throat", (-1.75, 9.75, -10.5), (1.75, 10.75, -8.5), "ruff")

    # ---- cabeça: crânio largo e cheio, testa plana
    m.bone("head", "neck_2", (0, 14.0, -10.0))
    B("head", "head:cranium", (-3.0, 12.25, -12.5), (3.0, 15.75, -9.5), "head")
    B("head", "head:face", (-3.0, 12.0, -13.5), (3.0, 15.75, -12.5), "head")
    B("head", "head:cap", (-2.5, 15.75, -13.0), (2.5, 16.25, -9.75), "head")
    B("head", "head:crown", (-1.5, 16.25, -12.5), (1.5, 16.5, -10.0), "head")
    B("head", "head:forehead", (-1.75, 15.0, -14.0), (1.75, 16.0, -13.5), "head")
    B("head", "head:occiput", (-2.0, 12.5, -9.5), (2.0, 15.5, -8.75), "head")
    for s, sg in SIDE.items():
        # arcada baixa e da cor do pelo: dá fundo ao olho sem cara de bravo
        x0, x1 = mx(1.0, 3.0, sg)
        B("head", f"head:brow_{s}", (x0, 15.5, -13.75), (x1, 16.0, -13.0), "brow",
          pivot=(sg * 2.0, 15.75, -13.5), rot=(0, 0, sg * 8))
        # olho: carta rente à face, oblíquo (o canto de fora mais alto)
        x0, x1 = mx(0.75, 2.75, sg)
        m.card("head", f"head:eye_{s}", (x0, 14.25, -13.56), (x1, 15.75, -13.56), "eye",
               pivot=(sg * 1.75, 15.0, -13.56), rot=(0, 0, sg * 6))
        # maçã larga e bochecha de pelo que abre para fora: o rosto em losango
        x0, x1 = mx(2.75, 3.75, sg)
        B("head", f"head:cheek_{s}", (x0, 12.0, -13.0), (x1, 14.5, -10.5), "cheek")
        x0, x1 = mx(3.5, 4.0, sg)
        B("head", f"head:jowl_{s}", (x0, 11.75, -12.25), (x1, 13.75, -10.25), "cheek")
        for i, (x, y0, y1, z0, z1, yaw, roll) in enumerate((
                (3.8, 10.25, 13.5, -12.5, -9.5, 18, -14),
                (3.4, 9.5, 12.25, -12.0, -9.25, 12, -20))):
            sfx = "" if i == 0 else f"_{i}"
            m.card("head", f"head:cheek_tuft_{s}{sfx}", (sg * x, y0, z0), (sg * x, y1, z1), "fur_cheek",
                   pivot=(sg * x, y1, z0), rot=(0, sg * yaw, sg * roll))
    # ---- focinho: largo e alto, do tamanho do crânio, ponta quase reta e trufa quadrada
    B("head", "head:stop", (-1.25, 14.0, -14.75), (1.25, 15.25, -13.5), "muzzle")
    B("head", "head:bridge", (-1.25, 13.75, -17.0), (1.25, 14.5, -14.5), "muzzle")
    B("head", "head:muzzle", (-1.75, 12.5, -16.5), (1.75, 13.75, -13.5), "muzzle")
    B("head", "head:muzzle_tip", (-1.5, 12.5, -17.5), (1.5, 13.75, -16.5), "muzzle")
    B("head", "head:nose", (-1.0, 13.25, -18.0), (1.0, 14.5, -17.25), "nose")
    B("head", "head:nose_under", (-0.5, 12.75, -17.75), (0.5, 13.25, -17.5), "nose")
    B("head", "head:palate", (-1.25, 12.25, -16.75), (1.25, 12.5, -13.5), "mouth")
    for s, sg in SIDE.items():
        x0, x1 = mx(0.5, 1.0, sg)
        B("head", f"head:fang_{s}", (x0, 11.75, -16.75), (x1, 12.5, -16.25), "tooth")
        x0, x1 = mx(0.75, 1.25, sg)
        B("head", f"head:tooth_a_{s}", (x0, 12.0, -15.75), (x1, 12.5, -15.25), "tooth")
        B("head", f"head:tooth_b_{s}", (x0, 12.0, -14.75), (x1, 12.5, -14.25), "tooth")
        # beiço que cai pelos lados do focinho
        x0, x1 = mx(1.5, 2.0, sg)
        B("head", f"head:lip_{s}", (x0, 12.0, -16.25), (x1, 13.25, -13.5), "lip")

    # ---- mandíbula e língua
    m.bone("jaw", "head", (0, 12.25, -12.25))
    B("jaw", "jaw:back", (-2.0, 11.25, -13.75), (2.0, 12.25, -12.0), "jaw")
    B("jaw", "jaw:mid", (-1.5, 11.25, -16.0), (1.5, 12.25, -13.75), "jaw")
    B("jaw", "jaw:chin", (-1.0, 11.5, -17.0), (1.0, 12.25, -16.0), "jaw")
    for s, sg in SIDE.items():
        x0, x1 = mx(0.5, 1.0, sg)
        B("jaw", f"jaw:fang_{s}", (x0, 11.75, -16.5), (x1, 12.5, -16.0), "tooth")
    m.bone("tongue", "jaw", (0, 12.0, -12.75))
    B("tongue", "tongue:base", (-1.0, 11.5, -15.0), (1.0, 12.0, -12.75), "tongue")
    B("tongue", "tongue:tip", (-0.75, 11.75, -15.75), (0.75, 12.0, -15.0), "tongue")

    # ---- orelhas: base larga, altura de metade da cabeça, ponta arredondada, abertas para fora
    for s, sg in SIDE.items():
        e = m.bone(f"ear_{s}", "head", (sg * 2.5, 15.75, -11.25), (6, sg * -12, sg * -24))
        cx = sg * 2.5

        def ear(part, x0, x1, y0, y1, z0, z1, mat):
            a, b = mx(x0, x1, sg)
            B(e, f"{e}:{part}", (cx + a, 15.5 + y0, -11.25 + z0), (cx + b, 15.5 + y1, -11.25 + z1), mat)

        ear("a", -1.5, 1.5, 0.0, 1.5, 0.0, 0.75, "ear_back")
        ear("heel", -1.25, 1.25, 0.0, 1.0, 0.75, 1.5, "ear_back")
        ear("heel_up", -0.75, 1.0, 1.0, 2.0, 0.5, 1.0, "ear_back")
        ear("b", -1.25, 1.25, 1.5, 2.5, 0.0, 0.5, "ear_back")
        ear("c", -0.75, 1.0, 2.5, 3.25, 0.0, 0.5, "ear_back")
        ear("d", -0.25, 0.75, 3.25, 3.75, 0.0, 0.5, "ear_tip")
        ear("inner_a", -1.0, 1.0, 0.0, 1.5, -0.25, 0.0, "ear_in")
        ear("inner_b", -0.75, 0.75, 1.5, 2.5, -0.25, 0.0, "ear_in")
        ear("inner_c", -0.25, 0.5, 2.5, 3.0, -0.25, 0.0, "ear_in")
        ear("rim_in", -1.5, -1.0, 0.0, 1.5, -0.5, 0.0, "ear_rim")
        ear("rim_in_up", -1.25, -0.75, 1.5, 2.5, -0.5, 0.0, "ear_tip")
        ear("rim_in_top", -0.75, -0.25, 2.5, 3.25, -0.5, 0.0, "ear_tip")
        ear("rim_out", 1.0, 1.5, 0.0, 2.5, -0.5, 0.0, "ear_rim")
        m.card(e, f"{e}:tuft", (cx, 15.25, -11.75), (cx, 17.25, -11.25), "fur_cheek")


def mane(m):
    """A juba é o volume do lobo: um bloco de pelo no cangote e cartas em camadas dos cantos do rosto até o meio das
    costas, mais fartas no peito. Eriça no aviso."""
    B = m.box
    m.bone("mane_top", "neck_1", (0, 15.25, -6.5))
    B("mane_top", "mane_top:hump", (-2.75, 14.25, -8.25), (2.75, 16.0, -4.0), "mane")
    B("mane_top", "mane_top:hump_b", (-2.0, 15.25, -4.25), (2.0, 16.25, -1.5), "mane")
    m.card("mane_top", "mane_top:crest", (0, 14.0, -8.5), (0, 17.25, -1.0), "fur_crest")
    for s, sg in SIDE.items():
        m.card("mane_top", f"mane_top:crest_{s}", (sg * 2.0, 14.25, -8.0), (sg * 2.0, 16.75, -1.5), "fur_crest",
               pivot=(sg * 2.0, 15.5, -7.0), rot=(0, 0, sg * -26))
    for s, sg in SIDE.items():
        b = m.bone(f"mane_{s}", "neck_1", (sg * 2.75, 14.5, -6.5))
        x0, x1 = mx(2.5, 4.0, sg)
        B(b, f"{b}:pad", (x0, 10.75, -8.75), (x1, 14.5, -4.5), "mane")
        x0, x1 = mx(2.25, 3.5, sg)
        B(b, f"{b}:pad_low", (x0, 9.25, -9.25), (x1, 11.25, -6.0), "ruff")
        for i, (x, z0, z1, y0, y1, yaw, roll) in enumerate((
                (4.1, -8.75, -3.5, 9.0, 14.5, 8, 4),
                (4.3, -7.0, -2.0, 10.0, 15.0, 10, 6),
                (3.6, -9.5, -6.0, 8.25, 12.25, 6, 0),
                (3.9, -9.75, -7.0, 9.5, 13.75, 10, 3))):
            m.card(b, f"{b}:ruff{i}", (sg * x, y0, z0), (sg * x, y1, z1), "fur_ruff",
                   pivot=(sg * x, y1, z0), rot=(0, sg * yaw, sg * roll))
    # peitilho farto: cartas de frente, abaixo do pescoço e no peito
    m.card("neck_1", "neck_1:bib", (-2.75, 6.5, -9.1), (2.75, 10.5, -9.1), "fur_bib")
    m.card("neck_2", "neck_2:bib", (-2.25, 8.0, -10.6), (2.25, 11.0, -10.6), "fur_bib")
    m.card("chest", "chest:bib", (-2.25, 6.75, -8.6), (2.25, 10.5, -8.6), "fur_bib")


def tail(m):
    """Cauda de escova: grossa, pendendo quase reta até o jarrete, ponta preta."""
    parts = [((13.75, 7.75), (11.0, 10.0)), ((11.0, 10.0), (7.5, 11.0)), ((7.5, 11.0), (4.75, 11.25))]
    par, total = "pelvis", 0.0
    piv = np.array([0.0, parts[0][0][0], parts[0][0][1]])
    for i, (a, b) in enumerate(parts, 1):
        name = f"tail_{i}"
        ang, length = pitch(a, b), math.dist(a, b)
        m.bone(name, par, tuple(np.round(piv, 4)), (round(ang - total, 3), 0, 0))
        L = half(length)
        w = [1.0, 1.5, 1.0][i - 1]
        seg(m, name, "core", piv, -w, w, -L, 0.25, -w, w, "tail")
        x, y, z = piv
        if i == 2:
            seg(m, name, "puff", piv, -1.75, 1.75, -L + 0.75, -0.5, -2.0, 2.0, "tail")
        if i == 3:
            seg(m, name, "puff", piv, -1.25, 1.25, -L + 0.5, -0.25, -1.5, 1.5, "tail")
            seg(m, name, "tip", piv, -0.75, 0.75, -L - 1.5, -L, -0.75, 0.75, "tail")
        wide = [2.5, 3.5, 3.0][i - 1]
        lo = y - L - (2.5 if i == 3 else 0.5)
        m.card(name, f"{name}:fur_side", (0, lo, z - wide), (0, y + 0.5, z + wide), "fur_tail")
        m.card(name, f"{name}:fur_flat", (-wide * 0.8, lo, z), (wide * 0.8, y + 0.5, z), "fur_tail")
        par, total = name, ang
        piv = piv - np.array([0.0, length, 0.0])


# =================================================================================== pintura
# Pelagens: a base (cinza) e as extras que o jogo sorteia ao nascer.
VARIANT = {"map": {}}
VARIANTS = [
    ("parda", {"lobo_cinza": "parda_meio", "lobo_escuro": "parda_escura", "lobo_claro": "parda_clara",
               "lobo_ocre": "parda_ocre"}),
    ("escura", {"lobo_cinza": "noite_meio", "lobo_escuro": "noite_escura", "lobo_claro": "noite_clara",
                "lobo_ocre": "noite_ocre"}),
]


def rc(c, name, v):
    return ramp_color(c, VARIANT["map"].get(name, name), v)


def use_variant(table):
    def setup():
        VARIANT["map"] = table
    return setup


def ramps(m):
    # A paleta da casa dá o Ferro aos lobos: o cinza sai dele, aquecido.
    m.ramp("lobo_cinza", "ferro", chroma=0.45, warm=0.65, light=0.12)
    m.ramp("lobo_escuro", "ferro", chroma=0.45, warm=0.45, light=-0.10)
    m.ramp("lobo_claro", "pergaminho", chroma=0.38, light=-0.07)
    m.ramp("lobo_ocre", "terra", chroma=0.55, light=0.04)
    m.ramp("parda_meio", "terra", chroma=0.55, light=0.075)
    m.ramp("parda_escura", "terra", chroma=0.50, light=-0.075)
    m.ramp("parda_clara", "pergaminho", chroma=0.55, light=-0.085)
    m.ramp("parda_ocre", "terra", chroma=0.75, light=0.06)
    m.ramp("noite_meio", "ferro", chroma=0.42, warm=0.30, light=-0.025)
    m.ramp("noite_escura", "ferro", chroma=0.35, warm=0.20, light=-0.17)
    m.ramp("noite_clara", "ferro", chroma=0.35, warm=0.55, light=0.10)
    m.ramp("noite_ocre", "ferro", chroma=0.45, warm=0.80, light=-0.02)
    m.ramp("couro_nariz", "ferro", chroma=0.25, warm=0.3, light=-0.16)
    m.ramp("boca", "corpo", chroma=0.45, light=-0.12)
    m.ramp("dente", "pergaminho", chroma=0.5, light=-0.03)


def coat_value(c, base, along=2, length=2.5, seed=11, amp=1.0):
    """Valor (posição na rampa) de pelo em fios: cada fio com tom próprio, sulcos entre eles, pontas claras."""
    face_axis = {"north": 2, "south": 2, "east": 0, "west": 0, "up": 1, "down": 1}[c["face"]]
    if face_axis == along:
        along = 1 if along != 1 else 2
    s = strands(c, axis=along, freq=1.05, length=length, length_var=0.6, seed=seed, hang=along == 1,
                coords="world")
    n = fbm3(c["wx"], c["wy"], c["wz"], 0.28, 2, seed=seed + 3)
    return (base + amp * (0.16 * (s["tone"] - 0.5) + 0.09 * s["tip"] - 0.10 * s["gap"]) + 0.10 * (n - 0.5)
            + grain(c, seed + 1, 0.012))


def wob(c, freq=0.6, seed=5, amp=1.0):
    """Ruído para tremer a fronteira entre as manchas (px)."""
    return (fbm3(c["wx"], c["wy"], c["wz"], freq, 2, seed=seed) - 0.5) * 2 * amp


def ao(c, strength=0.14, width=0.7):
    return 1.4 * edge_ao(c, strength / 1.4, width) + face_shade(c, 0.05, -0.16)


def countershade(c, along=2, base=0.65, saddle=13.9, belly=10.9, length=2.5, seed=11):
    """O desenho do lobo: sela escura em cima, cinza no flanco com um banho ocre, ventre claro."""
    wy = c["wy"]
    v = coat_value(c, base, along, length, seed)
    col = rc(c, "lobo_cinza", v)
    ocre = smoothstep(9.0, 11.0, wy) * (1 - smoothstep(12.0, 13.5, wy))
    col = mix(col, rc(c, "lobo_ocre", v - 0.02), 0.24 * ocre)
    top = smoothstep(saddle - 0.45, saddle + 0.45, wy + wob(c, 0.55, 21, 1.0))
    col = mix(col, rc(c, "lobo_escuro", coat_value(c, 0.50, along, length + 0.5, seed + 9)), top)
    low = 1 - smoothstep(belly - 0.7, belly + 0.8, wy + wob(c, 0.6, 23, 1.0))
    col = mix(col, rc(c, "lobo_claro", coat_value(c, 0.56, along, length, seed + 5, 0.8)), low)
    return col


def paint(m):
    heads = m.subtree("head")

    def fm(name):
        def deco(fn):
            def wrapped(c):
                if c["cube"].bone in heads:
                    c = dict(c, wy=c["wy"] + HEAD_DROP)
                return fn(c)
            m.face_material(name)(wrapped)
            return fn
        return deco

    def out(col, c, extra=0.0, alpha=None):
        return Paint(rgb=to_rgb(shade(col, ao(c) + extra)), alpha=alpha)

    @fm("coat")
    def _(c):
        return out(countershade(c), c)

    @fm("coat_leg")
    def _(c):
        return out(countershade(c, along=1, base=0.54, saddle=14.2, belly=8.6, length=2.0), c)

    @fm("shank")
    def _(c):
        # canela: clara por dentro e atrás, um filete escuro descendo pela frente
        v = coat_value(c, 0.55, 1, 1.6, 31, 0.7)
        col = rc(c, "lobo_cinza", v)
        col = mix(col, rc(c, "lobo_ocre", v), 0.35)
        sg = np.sign(c["wx"] + 1e-6)
        inner = (c["wx"] * sg < 2.4) | (c["wz"] * 0 + float(c["n"][2]) > 0.6)
        col = np.where(np.asarray(inner)[..., None], rc(c, "lobo_claro", v - 0.04), col)
        if float(c["n"][2]) < -0.6:
            line = (np.abs(np.abs(c["wx"]) - 2.5) < 0.5) & (c["wy"] > 3.5)
            col = np.where(line[..., None], rc(c, "lobo_escuro", v - 0.05), col)
        return out(col, c)

    @fm("paw")
    def _(c):
        v = coat_value(c, 0.62, 2, 1.0, 33, 0.5)
        col = mix(rc(c, "lobo_claro", v - 0.06), rc(c, "lobo_ocre", v), 0.3)
        low = c["wy"] < 0.5
        col = np.where(low[..., None], rc(c, "lobo_escuro", 0.35 + grain(c, 34, 0.03)), col)
        return out(col, c)

    @fm("claw")
    def _(c):
        return out(rc(c, "couro_nariz", 0.40 + 0.12 * c["fy"] + grain(c, 35, 0.03)), c)

    @fm("ruff")
    def _(c):
        col = rc(c, "lobo_claro", coat_value(c, 0.58, 1, 3.0, 41))
        return out(col, c)

    @fm("mane")
    def _(c):
        # o colar: escuro no alto, prata no meio, claro embaixo
        v = coat_value(c, 0.54, 2, 3.5, 43, 1.25)
        col = rc(c, "lobo_cinza", v)
        top = smoothstep(14.6, 16.0, c["wy"] + wob(c, 0.7, 44, 1.0))
        col = mix(col, rc(c, "lobo_escuro", v + 0.06), 0.7 * top)
        low = 1 - smoothstep(11.0, 12.6, c["wy"] + wob(c, 0.7, 45, 1.0))
        col = mix(col, rc(c, "lobo_claro", v), low)
        return out(col, c)

    def face_base(c, base=0.52, seed=51):
        v = coat_value(c, base, 2, 1.4, seed, 0.7)
        return v, rc(c, "lobo_cinza", v)

    def mask_face(c, col, v):
        """A máscara: faces claras, sobrancelhas claras acima dos olhos, testa e ponte escuras."""
        X, wy, wz = np.abs(c["wx"]), c["wy"], c["wz"]
        light = rc(c, "lobo_claro", v + 0.10)
        dark = rc(c, "lobo_escuro", v + 0.01)
        w = wob(c, 1.1, 53, 0.35)
        cheeks = (wy + w < 14.1) & (X + w > 0.9) | (wy + w < 13.0)
        col = np.where(cheeks[..., None], light, col)
        stripe = (X + w * 0.6 < 1.0) & (wy > 14.2)
        col = np.where(stripe[..., None], dark, col)
        around = (np.abs(X - 1.75) / 1.6 + np.abs(wy - 15.0) / 1.35 < 1.0) & (wz < -13.0)
        col = np.where(around[..., None], rc(c, "lobo_claro", v + 0.02), col)
        return col

    @fm("head")
    def _(c):
        v, col = face_base(c)
        top = smoothstep(14.8, 16.2, c["wy"] + wob(c, 0.8, 52, 0.7))
        col = mix(col, rc(c, "lobo_escuro", v + 0.02), 0.45 * top)
        col = mask_face(c, col, v)
        return out(col, c)

    @fm("brow")
    def _(c):
        v, col = face_base(c, 0.52, 55)
        col = mix(col, rc(c, "lobo_escuro", v + 0.06), 0.25)
        light = (np.abs(np.abs(c["wx"]) - 1.5) < 0.4) & (c["face"] == "north")
        col = np.where(light[..., None], rc(c, "lobo_claro", v - 0.02), col)
        return out(col, c)

    @fm("cheek")
    def _(c):
        v = coat_value(c, 0.58, 2, 1.8, 57)
        col = rc(c, "lobo_claro", v)
        top = c["wy"] + wob(c, 0.9, 58, 0.5) > 13.9
        col = np.where(top[..., None], rc(c, "lobo_cinza", v), col)
        return out(col, c)

    @fm("muzzle")
    def _(c):
        v = coat_value(c, 0.56, 2, 1.0, 61, 0.5)
        X, wy = np.abs(c["wx"]), c["wy"]
        w = wob(c, 1.2, 62, 0.3)
        col = rc(c, "lobo_claro", v + 0.08)
        bridge = (wy + w * 0.5 > 13.9) & (X < 1.05)
        col = np.where(bridge[..., None], rc(c, "lobo_cinza", v - 0.06), col)
        ridge = (wy > 14.3) & (X + w < 0.6)
        col = np.where(ridge[..., None], rc(c, "lobo_escuro", v), col)
        # canto do olho e lacrimal escuros
        tear = (X > 0.5) & (np.abs(wy - 14.0) < 0.25) & (c["wz"] > -14.6) & (c["wz"] < -13.9)
        col = np.where(tear[..., None], rc(c, "couro_nariz", 0.30), col)
        # pintas dos bigodes
        dots = (cell_rand(c["wx"], c["wy"], c["wz"], 0.5, 63) > 0.84) & (wy > 13.0) & (wy < 13.5) & (c["wz"] < -15.5)
        col = np.where(dots[..., None], rc(c, "lobo_escuro", 0.3), col)
        lipline = ((c["fy"] * c["cube"].size[1]) < 0.5) & (c["face"] in ("east", "west")) & (c["cube"].name == "head:muzzle_tip")
        col = np.where(lipline[..., None], rc(c, "lobo_escuro", v - 0.12), col)
        return out(col, c)

    @fm("nose")
    def _(c):
        v = 0.44 + 0.18 * c["fy"] + grain(c, 65, 0.03)
        col = rc(c, "couro_nariz", v)
        if c["face"] == "north" and c["cube"].name == "head:nose":
            nostril = (np.abs(np.abs(c["wx"]) - 0.5) < 0.26) & (c["fy"] < 0.67) & (c["fy"] > 0.2)
            col = np.where(nostril[..., None], rc(c, "couro_nariz", 0.02), col)
        if c["face"] == "up":
            shine = (c["fz"] < 0.5) & (np.abs(c["wx"] + 0.25) < 0.3)
            col = np.where(shine[..., None], rc(c, "couro_nariz", 0.78), col)
        return out(col, c)

    @fm("eye")
    def _(c):
        rows = EYE
        colors = {"L": (58, 40, 32), "a": (222, 156, 44), "g": (255, 208, 84), "d": (164, 100, 32),
                  "P": (26, 16, 12), "w": (255, 240, 190)}
        h, w = c["h"], c["w"]
        col = np.zeros((h, w, 3))
        col[...] = lab_of((34, 24, 22))
        alpha = np.zeros((h, w))
        i = np.clip(((np.abs(c["wx"]) - 0.75) * 2).astype(int), 0, 3)          # de dentro para fora
        j = np.clip(((15.75 - c["wy"]) * 2).astype(int), 0, 2)                 # de cima para baixo
        for jj, row in enumerate(rows):
            for ii, ch in enumerate(row):
                if ch == ".":
                    continue
                m_ = (i == ii) & (j == jj)
                col[m_] = lab_of(colors[ch])
                alpha[m_] = 1.0
        return Paint(rgb=to_rgb(col), alpha=alpha)

    @fm("lip")
    def _(c):
        # beiço claro como o focinho; só a borda de baixo escura (a linha da boca)
        v = coat_value(c, 0.56, 2, 1.0, 66, 0.5)
        col = rc(c, "lobo_claro", v + 0.04)
        edge = (c["fy"] * c["cube"].size[1]) < 0.5
        col = np.where(np.asarray(edge)[..., None], rc(c, "lobo_escuro", v - 0.14), col)
        return out(col, c)

    @fm("mouth")
    def _(c):
        if c["face"] != "down":                       # a borda do céu da boca, vista de fora, é o lábio
            return out(rc(c, "lobo_escuro", 0.36 + grain(c, 67, 0.04)), c)
        return out(rc(c, "boca", 0.28 + grain(c, 67, 0.04)), c, -0.1)

    @fm("tongue")
    def _(c):
        v = 0.60 + 0.12 * (1 - c["fz"]) + grain(c, 68, 0.03)
        v = v - 0.18 * (np.abs(c["wx"]) < 0.26)
        return out(rc(c, "boca", v), c)

    @fm("tooth")
    def _(c):
        return out(rc(c, "dente", 0.66 + 0.22 * (1 - c["fy"]) + grain(c, 69, 0.02)), c)

    @fm("jaw")
    def _(c):
        v = coat_value(c, 0.54, 2, 1.2, 71, 0.6)
        col = rc(c, "lobo_claro", v)
        if c["face"] == "up":
            col = rc(c, "boca", 0.34 + grain(c, 72, 0.04))
        else:
            rim = ((1 - c["fy"]) * c["cube"].size[1] < 0.5) & (c["face"] in ("east", "west"))
            col = np.where(np.asarray(rim)[..., None], rc(c, "lobo_escuro", v - 0.06), col)
        return out(col, c)

    @fm("ear_back")
    def _(c):
        v = coat_value(c, 0.52, 1, 1.4, 75, 0.7)
        col = mix(rc(c, "lobo_cinza", v), rc(c, "lobo_ocre", v), 0.45)
        col = mix(col, rc(c, "lobo_escuro", v), smoothstep(17.4, 19.0, c["wy"]))
        return out(col, c)

    @fm("ear_rim")
    def _(c):
        v = coat_value(c, 0.50, 1, 1.2, 74, 0.7)
        return out(mix(rc(c, "lobo_cinza", v), rc(c, "lobo_ocre", v), 0.5), c)

    @fm("ear_tip")
    def _(c):
        return out(rc(c, "lobo_escuro", coat_value(c, 0.40, 1, 1.0, 76)), c)

    @fm("ear_in")
    def _(c):
        # pelo claro por dentro, com um fundo sombreado (sem buraco vermelho)
        v = coat_value(c, 0.68, 1, 1.8, 77, 1.1)
        col = rc(c, "lobo_claro", v)
        deep = smoothstep(0.1, 0.9, 1 - np.abs(c["fx"] - 0.5) * 2) * (1 - smoothstep(0.4, 1.0, c["fy"]))
        col = mix(col, rc(c, "lobo_ocre", 0.40), 0.65 * deep)
        return out(col, c, -0.04)

    @fm("tail")
    def _(c):
        v = coat_value(c, 0.52, 1, 3.0, 81, 1.2)
        col = rc(c, "lobo_cinza", v)
        col = mix(col, rc(c, "lobo_claro", v), 1 - smoothstep(-0.6, 0.6, c["Z"] - c["cube"].frm[2] - 1.0))
        back = (c["fz"] + wob(c, 0.8, 82, 0.25) > 0.68)
        col = np.where(back[..., None], rc(c, "lobo_escuro", v + 0.03), col)
        tip = 1 - smoothstep(6.0, 8.0, c["wy"] + wob(c, 0.8, 83, 0.9))
        col = mix(col, rc(c, "lobo_escuro", v - 0.04), tip)
        return out(col, c)

    # ------------------------------------------------------------ cartas de pelo
    def strand_alpha(c, d, length=(0.45, 1.0), seed=121, across=2):
        """d: 0 na raiz, 1 na ponta. Um fio por coluna de texels (0,5 px), cada um com seu comprimento; mechas
        agrupam as colunas vizinhas para a borda ficar em pontas e não em chuvisco."""
        a = c["Z"] if across == 2 else c["X"]
        other = c["X"] if across == 2 else c["Z"]
        col_r = cell_rand(a, a * 0, other * 0, 0.5, seed)
        tuft = noise3(a, a * 0, other * 0, 0.75, seed + 1)
        ln = length[0] + (length[1] - length[0]) * np.clip(0.55 * tuft + 0.45 * col_r + 0.0, 0, 1)
        return d < ln, col_r

    def fur_card(ramp, base, grow, seed, across=2, top_ramp=None):
        """grow: 'down' (pende), 'back' (para trás, +Z), 'up' (crista), 'tail' (para a ponta da cauda)."""
        def fn(c):
            if grow == "down":
                d = 1 - c["fy"]
            elif grow == "up":
                d = c["fy"]
            elif grow == "back":
                d = np.clip(0.62 * c["fz"] + 0.55 * (1 - c["fy"]) - 0.08, 0, 1)
            else:
                d = 1 - c["fy"]
            ax = across
            if grow == "tail":
                ax = 0 if c["cube"].size[2] == 0 else 2
            alpha, col_r = strand_alpha(c, d, (0.5, 1.02), seed, ax)
            v = base + 0.22 * (col_r - 0.5) + 0.14 * (d - 0.4) + grain(c, seed + 2, 0.015)
            col = rc(c, ramp, v)
            if top_ramp:
                col = mix(col, rc(c, top_ramp, v), smoothstep(13.6, 15.4, c["wy"] + wob(c, 0.7, seed, 0.9)))
            col = shade(col, -0.16 * (1 - smoothstep(0.0, 0.4, d)))
            return Paint(rgb=to_rgb(col), alpha=alpha.astype(float))
        return fn

    fm("fur_hang")(fur_card("lobo_claro", 0.50, "down", 121))
    fm("fur_back")(fur_card("lobo_cinza", 0.56, "back", 131, top_ramp="lobo_escuro"))
    fm("fur_crest")(fur_card("lobo_escuro", 0.52, "up", 141))
    fm("fur_cheek")(fur_card("lobo_claro", 0.60, "back", 151))
    fm("fur_ruff")(fur_card("lobo_cinza", 0.62, "back", 161, top_ramp="lobo_escuro"))
    fm("fur_bib")(fur_card("lobo_claro", 0.62, "down", 171, across=0))

    @fm("fur_tail")
    def _(c):
        flat_z = c["cube"].size[2] == 0
        a = c["X"] if flat_z else c["Z"]
        lo, hi = (c["cube"].frm[0], c["cube"].to[0]) if flat_z else (c["cube"].frm[2], c["cube"].to[2])
        side = np.abs((a - lo) / (hi - lo) - 0.5) * 2                # 0 no meio da cauda, 1 na borda
        d = 1 - c["fy"]                                              # 0 na raiz do segmento, 1 na ponta
        seg_i = int(c["cube"].bone[-1])
        # contorno em fuso: estreito na saída, cheio no meio, em ponta no fim
        if seg_i == 1:
            env = 0.50 + 0.38 * d
        elif seg_i == 2:
            env = 0.88 + 0.10 * np.sin(np.pi * d)
        else:
            env = 0.90 * (1 - d ** 1.5) + 0.06
        col_r = cell_rand(a, c["Y"] * 0.45, a * 0, 0.5, 181)
        n = noise3(a, c["Y"] * 0.55, a * 0, 1.0, 182)
        alpha = side < env + 0.30 * (0.5 * col_r + 0.5 * n - 0.55)
        v = 0.56 + 0.24 * (col_r - 0.5) + 0.10 * side + grain(c, 183, 0.015)
        col = rc(c, "lobo_cinza", v)
        tip = 1 - smoothstep(6.0, 8.0, c["wy"] + wob(c, 0.8, 83, 0.9))
        col = mix(col, rc(c, "lobo_escuro", v), tip)
        return Paint(rgb=to_rgb(col), alpha=alpha.astype(float))


# =================================================================================== animação
def tick(t):
    """Segundo da animação -> tick do JSON. Os 3 ticks são a transição do GeckoLib."""
    return round(t * 20) + 3


# Instantes de impacto (segundos da animação): a ÚNICA fonte, usada nas poses e nos ticks do JSON.
BITE_HIT = 0.25
BITE_HOP = 0.55          # o pulinho para trás depois da mordida
BITE_LEN = 0.9
LEAP_JUMP = 0.45         # sai do chão
LEAP_HIT = 0.65          # morde no ar
LEAP_LAND = 0.85
LEAP_LEN = 1.4
HOWL_LEN = 1.4
GROWL_LEN = 2.0

WALK = dict(L=0.70, stride=22.0, lift=2.6, stance=0.52)      # trote: diagonais juntas
RUN = dict(L=0.55, stride=42.0, lift=4.2, stance=0.30)       # galope: traseiras, depois dianteiras


def leg_spec(s, front):
    names = [f"{n}_{s}" for n in (FRONT_BONES if front else HIND_BONES)]
    return dict(chain=names)


def plant_feet(a, fn=None, reg=0.04):
    """Prende as quatro patas ao chão enquanto o corpo se mexe. fn(t, front, sg) -> (offset, pitch, peso)."""
    specs = []
    for s, sg in SIDE.items():
        for front in (True, False):
            def target(t, front=front, sg=sg):
                if fn is None:
                    return np.zeros(3), 0.0
                return fn(t, front, sg)
            specs.append(dict(leg_spec(s, front), target=target))
    leg_ik(a, specs, reg=reg)


def smooth(u):
    u = min(1.0, max(0.0, u))
    return u * u * (3 - 2 * u)


def pulse(t, t0, t1, t2, t3):
    """0 -> 1 entre t0 e t1, segura até t2, volta a 0 em t3."""
    if t <= t1:
        return smooth((t - t0) / max(t1 - t0, 1e-6))
    return 1.0 - smooth((t - t2) / max(t3 - t2, 1e-6))


def ears(a, fn_r, fn_l=None):
    a.add("ear_r", "rot", fn_r)
    a.add("ear_l", "rot", fn_l or fn_r)


def idle(m):
    L = 4.0
    a = m.anim("idle", L, loop=True)
    w = lambda t, k=1, p=0.0: math.sin(TAU * k * t / L + p)
    a.add("chest", "scale", lambda t: (0.022 * w(t, 2), 0.018 * w(t, 2), 0))
    a.add("body", "pos", lambda t: (0.25 * w(t, 1), -0.2 - 0.2 * w(t, 2), 0))
    # fareja: abaixa a cabeça uma vez por ciclo, com três fungadas curtas
    sniff = lambda t: pulse(t, 1.9, 2.4, 3.0, 3.5)
    a.add("neck_1", "rot", lambda t: (-16 * sniff(t) + 1.2 * w(t, 2, 0.8), 5 * w(t, 1, 0.6) * (1 - sniff(t)), 0))
    a.add("neck_2", "rot", lambda t: (-10 * sniff(t), 4 * w(t, 1, 0.3) * (1 - sniff(t)), 0))
    a.add("head", "rot", lambda t: (6 * sniff(t) + 2.5 * sniff(t) * math.sin(TAU * t * 4.0),
                                    8 * w(t, 1) * (1 - sniff(t)), 0))
    a.add("jaw", "rot", lambda t: (-2.0 * sniff(t) * max(0.0, math.sin(TAU * t * 4.0)), 0, 0))
    # as orelhas viram uma de cada vez
    ears(a, lambda t: (0, -22 * pulse(t, 0.5, 0.65, 0.95, 1.2), 0),
         lambda t: (14 * pulse(t, 3.45, 3.55, 3.65, 3.8), 24 * pulse(t, 1.35, 1.5, 1.75, 2.0), 0))
    for i, b in enumerate(("tail_1", "tail_2", "tail_3")):
        a.add(b, "rot", lambda t, i=i: (1.5 * w(t, 2, -0.5 * i), 5.0 * w(t, 1, -0.7 * i), 0))
    plant_feet(a)


def walk(m):
    """Trote macio, cabeça baixa. As diagonais batem juntas."""
    L = WALK["L"]
    a = m.anim("walk", L, loop=True)
    w = lambda t, k=1, p=0.0: math.sin(TAU * k * t / L + p)
    c2 = lambda t, p=0.0: math.cos(TAU * 2 * t / L - p)
    a.add("body", "pos", lambda t: (0.25 * w(t), -0.9 + 0.45 * c2(t, 1.0), 0))
    a.add("body", "rot", lambda t: (0.8 * c2(t, 1.8), 0, 1.4 * w(t)))
    a.add("chest", "rot", lambda t: (0, 3.0 * w(t), 0))
    a.add("pelvis", "rot", lambda t: (0, -3.5 * w(t), 0))
    a.add("neck_1", "rot", lambda t: (-8 + 2.0 * c2(t, 1.2), -2.0 * w(t), 0))
    a.add("head", "rot", lambda t: (6 - 2.4 * c2(t, 1.5), -1.0 * w(t), 0))
    a.add("jaw", "rot", lambda t: (-2.5 - 1.5 * c2(t, 0.4), 0, 0))
    ears(a, lambda t: (3 + 2 * c2(t, 2.0), 0, 0))
    for i, b in enumerate(("tail_1", "tail_2", "tail_3")):
        a.add(b, "rot", lambda t, i=i: (-6 + 3 * c2(t, 1.6 + 0.7 * i), 7 * w(t, 1, -0.8 * (i + 1)), 0))
    a.add(["mane_r", "mane_l", "mane_top"], "rot", lambda t: (1.6 * c2(t, 2.2), 0, 0))
    legs = []
    for s, front, ph in (("r", False, 0.0), ("l", True, 0.04), ("l", False, 0.5), ("r", True, 0.54)):
        # na passada, o pulso da frente dobra e a pata aponta para baixo; a de trás só levanta os dedos
        legs.append(dict(leg_spec(s, front), phase=ph, toe_pitch=-48 if front else -18,
                         lift=WALK["lift"] + (1.0 if front else 0.0)))
    step_cycle(a, legs, stride=WALK["stride"], lift=WALK["lift"], stance=WALK["stance"])


def run(m):
    """Galope: o corpo encolhe (traseiras entram por baixo) e estica; a cabeça se mantém nivelada."""
    L = RUN["L"]
    a = m.anim("run", L, loop=True)
    flex = lambda t: math.sin(TAU * t / L - 0.5)         # + encolhido, − esticado
    c1 = lambda t, p=0.0: math.cos(TAU * t / L - p)
    a.add("body", "pos", lambda t: (0, -1.5 + 1.5 * c1(t, 4.4), 0.8 * flex(t)))
    a.add("body", "rot", lambda t: (7.0 * c1(t, 2.2), 0, 0))
    a.add("chest", "rot", lambda t: (-7 * flex(t), 0, 0))
    a.add("pelvis", "rot", lambda t: (9 * flex(t), 0, 0))
    a.add("neck_1", "rot", lambda t: (-6 + 6 * flex(t) - 5 * c1(t, 2.2), 0, 0))
    a.add("neck_2", "rot", lambda t: (-3, 0, 0))
    a.add("head", "rot", lambda t: (9 - 3 * c1(t, 2.6), 0, 0))
    a.add("jaw", "rot", lambda t: (-9 - 5 * c1(t, 1.0), 0, 0))
    a.add("tongue", "rot", lambda t: (-4 * c1(t, 1.8), 0, 0))
    ears(a, lambda t: (34 + 5 * c1(t, 1.2), 0, 0))
    for i, b in enumerate(("tail_1", "tail_2", "tail_3")):
        a.add(b, "rot", lambda t, i=i: ((-46, -16, -12)[i] + 7 * math.sin(TAU * t / L - 1.3 - 0.8 * i), 0, 0))
    a.add(["mane_r", "mane_l", "mane_top"], "rot", lambda t: (6 + 4 * c1(t, 2.8), 0, 0))
    legs = []
    for s, front, ph in (("r", False, 0.0), ("l", False, 0.10), ("r", True, 0.48), ("l", True, 0.58)):
        legs.append(dict(leg_spec(s, front), phase=ph, toe_pitch=-55 if front else -28))
    step_cycle(a, legs, stride=RUN["stride"], lift=RUN["lift"], stance=RUN["stance"])


def growl(m):
    """O aviso, em loop (o jogo segura enquanto durar): planta as patas abertas, abaixa a cabeça sem tirar os
    olhos de quem chegou, orelhas para trás, juba eriçada, lábio e mandíbula tremendo, rabo duro e alto."""
    L = GROWL_LEN
    a = m.anim("growl", L, loop=True)
    w = lambda t, k=1, p=0.0: math.sin(TAU * k * t / L + p)
    tremor = lambda t, p=0.0: math.sin(TAU * t * 11.0 + p) * (0.65 + 0.35 * w(t, 2))
    swell = lambda t: 0.5 + 0.5 * w(t, 1, -math.pi / 2)          # duas "puxadas" de rosnado por ciclo
    a.add("body", "pos", lambda t: (0, -1.7 - 0.25 * swell(t), 0.7))
    a.add("body", "rot", lambda t: (-3.0, 0, 0))
    a.add("chest", "scale", lambda t: (0.03 * swell(t), 0.025 * swell(t), 0))
    a.add("neck_1", "rot", lambda t: (-18 - 2 * swell(t), 0, 0))
    a.add("neck_2", "rot", lambda t: (-6, 0, 0))
    a.add("head", "rot", lambda t: (19 + 2 * swell(t) + 0.5 * tremor(t), 0.5 * tremor(t, 1.3), 0))
    a.add("jaw", "rot", lambda t: (-13 - 6 * swell(t) + 1.6 * tremor(t, 2.0), 0, 0))
    ears(a, lambda t: (46 + 0.8 * tremor(t), 0, 0))
    a.add("mane_top", "scale", lambda t: (0.08, 0.26 + 0.04 * swell(t), 0))
    for s, sg in (("r", 1), ("l", -1)):
        a.add(f"mane_{s}", "rot", lambda t, sg=sg: (0, sg * 7, sg * (7 + 2.5 * swell(t))))
        a.add(f"mane_{s}", "scale", lambda t: (0.14, 0.08, 0.04))
    a.add("tail_1", "rot", lambda t: (-30 - 1.5 * swell(t), 0.8 * tremor(t, 0.7), 0))
    a.add("tail_2", "rot", lambda t: (-10, 0, 0))
    a.add("tail_3", "rot", lambda t: (-6, 0, 0))
    plant_feet(a, lambda t, front, sg: (np.array([sg * (0.5 if front else 0.3), 0.15, -1.4 if front else 0.6]), 0.0))


def howl(m):
    """Senta o peso atrás, joga a cabeça para cima e uiva."""
    L = HOWL_LEN
    a = m.anim("howl", L)
    up = lambda t: pulse(t, 0.05, 0.40, 1.05, L)
    voice = lambda t: pulse(t, 0.28, 0.45, 1.02, 1.22)
    dip = lambda t: pulse(t, 0.0, 0.12, 0.14, 0.34)               # antecipação: a cabeça desce antes de subir
    a.add("body", "pos", lambda t: (0, -1.2 * up(t), 1.1 * up(t)))
    a.add("body", "rot", lambda t: (9 * up(t), 0, 0))
    a.add("neck_1", "rot", lambda t: (-12 * dip(t) + 30 * up(t), 0, 0))
    a.add("neck_2", "rot", lambda t: (-6 * dip(t) + 16 * up(t), 0, 0))
    a.add("head", "rot", lambda t: (-8 * dip(t) + 24 * up(t) + 1.2 * voice(t) * math.sin(TAU * t * 7), 0, 0))
    a.add("jaw", "rot", lambda t: (-24 * voice(t) - 1.5 * voice(t) * math.sin(TAU * t * 7), 0, 0))
    a.add("chest", "scale", lambda t: (0.04 * voice(t), 0.03 * voice(t), 0))
    ears(a, lambda t: (38 * up(t), 0, 0))
    a.add("tail_1", "rot", lambda t: (-24 * up(t), 0, 0))
    a.add("tail_2", "rot", lambda t: (-8 * up(t), 0, 0))
    a.add("tail_3", "rot", lambda t: (-9 * up(t), 0, 0))
    plant_feet(a, lambda t, front, sg: (np.array([0.0, 0.15 * up(t) if front else 0.0, 0.0]), 0.0), reg=0.02)


def bite(m):
    """Abaixa a cabeça, estoca e fecha a boca; depois pula para trás (o servidor empurra no mesmo instante)."""
    H, HOP, L = BITE_HIT, BITE_HOP, BITE_LEN
    a = m.anim("bite", L)
    a.keys("body", "pos", {0.0: (0, 0, 0), 0.15: (0, -1.8, 1.6), H: (0, -1.2, -3.6), H + 0.10: (0, -1.4, -3.0),
                           HOP - 0.07: (0, -2.2, -0.5), HOP + 0.10: (0, 1.6, 0.4), HOP + 0.22: (0, -1.4, 0.2),
                           L: (0, 0, 0)}, "inout")
    a.keys("body", "rot", {0.0: (0, 0, 0), 0.15: (-3, 0, 0), H: (-6, 0, 0), HOP - 0.07: (-2, 0, 0),
                           HOP + 0.10: (7, 0, 0), HOP + 0.22: (-3, 0, 0), L: (0, 0, 0)}, "inout")
    a.keys("neck_1", "rot", {0.0: (0, 0, 0), 0.15: (-20, 0, 0), H: (-4, 0, 0), H + 0.10: (-8, 0, 0),
                             HOP + 0.10: (4, 0, 0), L: (0, 0, 0)}, "inout")
    a.keys("neck_2", "pos", {0.0: (0, 0, 0), 0.15: (0, 0, 0.8), H: (0, 0, -1.6), H + 0.12: (0, 0, -1.0),
                             HOP: (0, 0, 0), L: (0, 0, 0)}, "inout")
    a.keys("head", "rot", {0.0: (0, 0, 0), 0.15: (20, -6, 8), H - 0.03: (8, 3, -6), H + 0.03: (-6, 4, -10),
                           H + 0.14: (-2, -4, 6), HOP: (6, 0, 0), L: (0, 0, 0)}, "inout")
    a.keys("jaw", "rot", {0.0: (0, 0, 0), 0.12: (-14, 0, 0), H - 0.05: (-34, 0, 0), H + 0.02: (-1, 0, 0),
                          H + 0.16: (-3, 0, 0), HOP: (-10, 0, 0), L: (0, 0, 0)}, "inout")
    ears(a, lambda t: (44 * pulse(t, 0.0, 0.14, 0.62, L), 0, 0))
    a.add("tail_1", "rot", lambda t: (-26 * pulse(t, 0.05, 0.28, 0.55, L), 0, 0))
    a.add("tail_2", "rot", lambda t: (-8 * pulse(t, 0.1, 0.34, 0.6, L), 0, 0))
    a.add(["mane_r", "mane_l", "mane_top"], "rot", lambda t: (8 * pulse(t, 0.05, 0.25, 0.5, L), 0, 0))

    def feet(t, front, sg):
        air = pulse(t, HOP - 0.04, HOP + 0.08, HOP + 0.10, HOP + 0.22)
        reach = pulse(t, 0.12, H, H + 0.14, HOP - 0.05) if front else 0.0
        step = np.array([0.0, 1.3 * math.sin(math.pi * min(1.0, max(0.0, (t - 0.14) / 0.14))), -2.8 * reach]) \
            if front and sg > 0 else np.zeros(3)
        hop = np.array([0.0, 2.4 * air, (0.8 if front else -0.6) * air])
        return step + hop, -18.0 * air
    plant_feet(a, feet)


def leap(m):
    """Agacha com a anca balançando, salta, morde no ar, aterrissa nas mãos e se recompõe."""
    J, H, LAND, L = LEAP_JUMP, LEAP_HIT, LEAP_LAND, LEAP_LEN
    a = m.anim("leap", L)
    a.keys("body", "pos", {0.0: (0, 0, 0), 0.22: (0, -3.2, 1.6), J - 0.05: (0, -3.4, 2.2), J + 0.08: (0, 1.2, -1.2),
                           H: (0, 1.6, -2.0), LAND: (0, -1.0, -1.0), LAND + 0.10: (0, -2.8, -0.4),
                           L: (0, 0, 0)}, "inout")
    a.keys("body", "rot", {0.0: (0, 0, 0), 0.22: (-5, 0, 0), J - 0.05: (-2, 0, 0), J + 0.08: (17, 0, 0),
                           H: (4, 0, 0), LAND: (-14, 0, 0), LAND + 0.12: (-6, 0, 0), L: (0, 0, 0)}, "inout")
    # a anca balança antes do bote: é o aviso que se vê
    wag = lambda t: pulse(t, 0.08, 0.20, J - 0.08, J) * math.sin(TAU * t * 5.5)
    a.add("pelvis", "rot", lambda t: (0, 9 * wag(t), 4 * wag(t)))
    a.add("tail_1", "rot", lambda t: (-24 * pulse(t, 0.05, 0.25, LAND, L), 18 * wag(t - 0.05), 0))
    a.add("tail_2", "rot", lambda t: (-8 * pulse(t, 0.1, 0.3, LAND, L), 12 * wag(t - 0.09), 0))
    a.keys("neck_1", "rot", {0.0: (0, 0, 0), 0.22: (-14, 0, 0), J: (-12, 0, 0), J + 0.10: (4, 0, 0),
                             H: (-6, 0, 0), LAND: (6, 0, 0), L: (0, 0, 0)}, "inout")
    a.keys("head", "rot", {0.0: (0, 0, 0), 0.22: (16, 0, 0), J: (12, 0, 0), H - 0.04: (6, 0, -5),
                           H + 0.04: (-12, 0, 8), LAND: (8, 0, 0), L: (0, 0, 0)}, "inout")
    a.keys("jaw", "rot", {0.0: (0, 0, 0), 0.20: (-10, 0, 0), J: (-8, 0, 0), H - 0.07: (-36, 0, 0),
                          H + 0.02: (-1, 0, 0), LAND: (-6, 0, 0), L: (0, 0, 0)}, "inout")
    ears(a, lambda t: (46 * pulse(t, 0.02, 0.2, LAND + 0.1, L), 0, 0))
    a.add(["mane_r", "mane_l", "mane_top"], "rot", lambda t: (10 * pulse(t, J, H, LAND, L), 0, 0))
    a.add("chest", "rot", lambda t: (-8 * pulse(t, 0.05, 0.22, J - 0.05, J + 0.05), 0, 0))

    def feet(t, front, sg):
        if front:
            air = pulse(t, J - 0.02, J + 0.10, H + 0.06, LAND)
            off = np.array([sg * 0.3 * air, 5.4 * air, -6.0 * air])
            return off, -24.0 * air
        air = pulse(t, J + 0.05, H, LAND, LAND + 0.14)
        push = pulse(t, J - 0.04, J + 0.05, J + 0.07, J + 0.14)
        off = np.array([0.0, 3.6 * air, 5.2 * air + 1.5 * push])
        return off, -38.0 * air
    plant_feet(a, feet)


def hurt(m):
    L = 0.5
    a = m.anim("hurt", L)
    k = lambda t: pulse(t, 0.0, 0.08, 0.14, L)
    a.add("body", "pos", lambda t: (-0.9 * k(t), -1.4 * k(t), 1.2 * k(t)))
    a.add("body", "rot", lambda t: (-2 * k(t), 5 * k(t), 6 * k(t)))
    a.add("pelvis", "rot", lambda t: (0, -8 * k(t), 0))
    a.add("neck_1", "rot", lambda t: (8 * k(t), -16 * k(t), 0))
    a.add("head", "rot", lambda t: (10 * k(t), -12 * k(t), -14 * k(t)))
    a.add("jaw", "rot", lambda t: (-20 * pulse(t, 0.0, 0.06, 0.2, L), 0, 0))
    ears(a, lambda t: (48 * k(t), 0, 0))
    a.add("tail_1", "rot", lambda t: (16 * k(t), 0, 0))
    plant_feet(a)


def animate(m):
    idle(m)
    walk(m)
    run(m)
    growl(m)
    howl(m)
    bite(m)
    leap(m)
    hurt(m)


# =================================================================================== comportamento
def mob_json(ident):
    snd = lambda name, volume=1.0, pitch=1.0, jitter=0.08: {"sound": f"minecraft:{name}", "volume": volume,
                                                           "pitch": pitch, "pitch_jitter": jitter}
    return {
        "name": MOB_NAME,
        "level": 2,
        "behavior": "melee",
        "scale": 1.0,
        "texture": f"oldstories:textures/entity/{ident}.png",
        "size": "small", "health": 45,
        "damage": 7,
        "defense": 1,
        "speed": 0.3,
        "follow_range": 16,
        "xp": 22,
        "coins_min": 0,
        "coins_max": 0,
        "drops": [{"item": "minecraft:leather", "chance": 0.6, "min": 1, "max": 2}],
        # neutro: não caça. Perto demais, rosna; insistiu (tempo, proximidade ou golpe), ataca e uiva pela alcateia
        "temperament": {
            "warn_range": 5.0,
            "provoke_range": 2.5,
            "warn_seconds": 3.0,
            "calm_ticks": 30,
            "warn_anim": "growl",
            "warn_sound": snd("entity.wolf.growl", 1.0, 0.85),
            "warn_sound_ticks": 28,
            "alert_range": 10.0,
            "alert_anim": "howl",
            "alert_anim_ticks": round(HOWL_LEN * 20),
            "alert_delay_ticks": tick(1.1),
            "alert_sound": snd("entity.wolf.howl", 2.0, 0.95, 0.05),
        },
        "sounds": {
            "ambient": snd("entity.wolf.ambient", 0.6, 0.85),
            "ambient_interval_ticks": 220,
            "hurt": snd("entity.wolf.hurt", 0.9, 0.9),
            "death": snd("entity.wolf.death", 0.9, 0.9),
        },
        "spacing": {"after": ["bite"], "chance": 0.75, "distance": 2.6, "min_ticks": 18, "max_ticks": 36, "circle_degrees": 55, "speed": 1.15, "next": "leap"},
        "model": {
            "geo": f"oldstories:{ident}",
            "width": 0.9,
            "height": 1.1,
            "hurt_ticks": 10,
            "family": "wolf",
            "texture_variants": [f"oldstories:textures/entity/{ident}_{s}.png" for s, _ in VARIANTS],
            "attacks": [
                {"anim": "bite", "weight": 3, "min_range": 0.0, "max_range": 1.0,
                 "length_ticks": round(BITE_LEN * 20), "cooldown_ticks": 18, "turn_speed": 30,
                 "sound": snd("entity.wolf.growl", 0.6, 1.25),
                 "hits": [{"tick": tick(BITE_HIT), "damage": 1.0, "reach": 0.5, "arc": 90, "knockback": 0.15,
                           "sound": snd("entity.fox.bite", 1.0, 0.75)}],
                 "lunges": [{"tick": tick(BITE_HIT) - 2, "forward": 0.22},
                            {"tick": tick(BITE_HOP), "forward": -0.42, "up": 0.2}]},
                {"anim": "leap", "weight": 2, "min_range": 1.5, "max_range": 3.5,
                 "length_ticks": round(LEAP_LEN * 20) + 1, "cooldown_ticks": 24, "turn_speed": 24,
                 "sound": snd("entity.wolf.ambient", 1.1, 1.15, 0.05),
                 "lunges": [{"tick": tick(LEAP_JUMP), "forward": 1.35, "up": 0.34, "aim": True}],
                 "hits": [{"tick": tick(LEAP_HIT), "damage": 1.3, "reach": 0.6, "arc": 70, "lock_ticks": 4, "knockback": 0.35,
                           "sound": snd("entity.fox.bite", 1.0, 0.65)}]},
            ],
        },
    }


def build(ident="wolf"):
    m = Model(ident, texture=256, nature="bestial", k=2, color="free", body="quadruped",
              waive={"focal_point": "o foco são os olhos âmbar sob a sobrancelha, em cor explícita e sem brilho "
                                    "(ficha: o brilho fica para o Lobo Corrompido); conferido no 04_head"})
    ramps(m)
    geometry(m)
    paint(m)
    m.tex_variants = [(suffix, use_variant(table)) for suffix, table in VARIANTS]
    m.tex_base_setup = use_variant({})
    m.mob_json = mob_json(ident)
    animate(m)
    m.gait("walk")
    m.gait("run")
    m.preview = {"center": (0, 9, -2), "scale": 6.2}
    return m
