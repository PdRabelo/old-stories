"""Sapo-boi do brejo (`bog_toad`): o sapo velho do lamaçal, quase todo boca e papo.

Ficha: art/forge/fichas/bog_toad.md. Uma gota achatada e larga, boca de ponta a ponta, olhos em dois calombos no topo,
coxas dobradas em Z saindo dos lados com o joelho alto, juncos quebrados presos nas costas. Ponto focal: o papo creme
com veias, logo abaixo dos olhos âmbar de pupila deitada. Inflado, o papo quase dobra a altura da frente.

Forma aprovada em 2026-11-29. Animações e comportamento neste mesmo arquivo; o build emite o mob JSON.

Convenções: +Y para cima, o mob olha para −Z, +X é a direita. Tudo em meio pixel (k=2). Chão em y=0.
"""
import math

import numpy as np

from forge.core import (Model, Paint, edge_ao, face_shade, grain, fbm3, noise3, smoothstep, cell_rand, worley3,
                        ramp_color, mix, shade, lab_of, to_rgb, rot3, TAU,
                        leg_ik, step_cycle, FK)

MOB_NAME = "Sapo-boi do Brejo"
SIDE = {"r": 1, "l": -1}
FEET = ["hand_r", "hand_l", "foot_r", "foot_l"]

# juntas (x do lado direito, y, z). A última é o pivô do pé/mão, rente ao chão.
HIND = [(3.75, 5.5, 5.0), (8.25, 7.5, -0.5), (6.75, 3.25, 7.0), (8.0, 1.0, 2.75)]   # quadril, joelho, calcanhar, pé
FRONT = [(4.75, 6.25, -3.25), (7.25, 3.75, -2.0), (6.0, 1.0, -4.75)]               # ombro, cotovelo, punho

# Olhos: linhas de cima para baixo, colunas de DENTRO para FORA. L contorno, a âmbar, g âmbar claro, d âmbar fundo,
# P pupila deitada.
EYE_FRONT = ["LaaggL",
             "aaaagg",
             "PPPPPa",
             "LdaadL"]
EYE_SIDE = ["Lagd",
            "aPPP",
            "Ldad"]


def half(v):
    return round(v * 2) / 2


def mx(a, b, sg):
    """Intervalo em X espelhado pelo lado (sg = +1 direita, −1 esquerda)."""
    return (a, b) if sg > 0 else (-b, -a)


def euler_zyx(Rm):
    y = math.degrees(math.asin(max(-1.0, min(1.0, -Rm[2, 0]))))
    x = math.degrees(math.atan2(Rm[2, 1], Rm[2, 2]))
    z = math.degrees(math.atan2(Rm[1, 0], Rm[0, 0]))
    return (round(x, 3), round(y, 3), round(z, 3))


def aim(d):
    """Rotação de mundo que leva o eixo −Y do osso à direção d (sem torção)."""
    d = np.asarray(d, float)
    d = d / np.linalg.norm(d)
    x = math.degrees(math.asin(max(-1.0, min(1.0, -d[2]))))
    z = math.degrees(math.atan2(d[0], -d[1]))
    return rot3((x, 0, z))


def limb(m, names, parent, sg, joints):
    """Cadeia de ossos de uma perna em 3D. Cada osso é montado reto para baixo no layout e girado até a junta
    seguinte; o último (pé/mão) fica nivelado. -> [(osso, pivô no layout, comprimento)]."""
    pts = [np.array([sg * j[0], j[1], j[2]], float) for j in joints]
    out = []
    piv = pts[0].copy()
    Rp = np.eye(3)
    par = parent
    for i, name in enumerate(names[:-1]):
        d = pts[i + 1] - pts[i]
        Rw = aim(d)
        length = float(np.linalg.norm(d))
        m.bone(name, par, tuple(np.round(piv, 4)), euler_zyx(Rp.T @ Rw))
        out.append((name, tuple(piv), length))
        Rp, par = Rw, name
        piv = piv - np.array([0.0, length, 0.0])
    m.bone(names[-1], par, tuple(np.round(piv, 4)), euler_zyx(Rp.T))
    out.append((names[-1], tuple(piv), 0.0))
    return out


def seg(m, bone, part, piv, x0, x1, y0, y1, z0, z1, mat, **kw):
    """Caixa em coordenadas relativas ao pivô."""
    px, py, pz = piv
    return m.box(bone, f"{bone}:{part}", (px + x0, py + y0, pz + z0), (px + x1, py + y1, pz + z1), mat, **kw)


def snap_boxes(m):
    """Tamanhos em múltiplos de meio pixel (arredonda 'to' a partir de 'frm')."""
    raw = m.box

    def box(bone, name, frm, to, paint=None, **kw):
        to = tuple(f if abs(t - f) < 1e-6 else f + max(0.5, round((t - f) * 2 + 1e-6) / 2) for f, t in zip(frm, to))
        return raw(bone, name, frm, to, paint, **kw)
    m.box = box


# =================================================================================== geometria
def geometry(m):
    snap_boxes(m)
    m.bone("root", None, (0, 0, 0))
    m.bone("body", "root", (0, 5.0, 2.0))
    m.bone("pelvis", "body", (0, 6.0, 3.0))
    torso(m)
    head(m)
    sac(m)
    legs(m)
    warts(m)
    growth(m)


def torso(m):
    B = m.box
    # tronco em gota: largo na frente e no meio, afunila e desce até a traseira
    B("body", "body:barrel", (-5.5, 3.0, -3.5), (5.5, 8.0, 3.5), "skin")
    B("body", "body:belly", (-4.5, 1.75, -2.5), (4.5, 3.0, 4.0), "skin")
    B("body", "body:shoulders", (-5.0, 7.5, -3.75), (5.0, 9.0, 0.5), "skin")
    B("body", "body:back", (-4.25, 7.25, -0.5), (4.25, 9.25, 4.5), "skin", pivot=(0, 9.0, -0.5), rot=(16, 0, 0))
    B("body", "body:hump", (-2.75, 9.0, -3.0), (2.75, 10.0, 1.0), "skin", pivot=(0, 9.5, -1.0), rot=(8, 0, 0))
    for s, sg in SIDE.items():
        x0, x1 = mx(5.25, 6.25, sg)
        B("body", f"body:flank_{s}", (x0, 3.5, -2.5), (x1, 6.5, 2.5), "skin")
        x0, x1 = mx(4.5, 5.75, sg)
        B("body", f"body:slope_{s}", (x0, 6.75, -2.0), (x1, 8.5, 2.5), "skin", pivot=(sg * 5.0, 7.75, 0),
          rot=(10, 0, sg * 18))
    B("pelvis", "pelvis:hips", (-4.25, 2.75, 3.0), (4.25, 6.75, 6.5), "skin")
    B("pelvis", "pelvis:saddle", (-3.0, 6.0, 3.5), (3.0, 7.75, 7.0), "skin", pivot=(0, 7.5, 3.5), rot=(22, 0, 0))
    B("pelvis", "pelvis:rump", (-3.0, 2.75, 6.5), (3.0, 5.25, 8.25), "skin")
    B("pelvis", "pelvis:vent", (-1.5, 2.5, 8.25), (1.5, 4.0, 9.25), "skin")
    # os calombos do osso do quadril, que marcam as costas de sapo
    for s, sg in SIDE.items():
        x0, x1 = mx(1.5, 3.25, sg)
        B("pelvis", f"pelvis:ilium_{s}", (x0, 7.0, 2.5), (x1, 8.25, 5.0), "skin", pivot=(sg * 2.25, 7.5, 3.5),
          rot=(20, sg * 10, 0))
    # as duas dobras de pele, do olho até a anca, em gomos
    for s, sg in SIDE.items():
        for i, (y, z0, z1, x) in enumerate(((10.25, -4.25, -1.75, 3.6), (9.75, -2.0, 0.5, 3.9),
                                            (9.0, 0.25, 2.5, 3.7), (8.0, 2.25, 4.5, 3.25))):
            bone = "body" if i < 3 else "pelvis"
            x0, x1 = mx(x - 0.5, x + 0.5, sg)
            B(bone, f"{bone}:ridge{i}_{s}", (x0, y - 0.75, z0), (x1, y, z1), "ridge",
              pivot=(sg * x, y, z0), rot=(14, sg * (-6 if i == 0 else 4), 0))


def head(m):
    B = m.box
    m.bone("head", "body", (0, 7.75, -3.25))
    # crânio largo e baixo, em três degraus até o focinho
    B("head", "head:skull", (-3.0, 7.0, -8.0), (3.0, 9.5, -3.25), "skin")
    for s, sg in SIDE.items():
        x0, x1 = mx(3.0, 5.5, sg)
        B("head", f"head:temple_{s}", (x0, 7.0, -7.5), (x1, 9.75, -3.25), "skin")
        x0, x1 = mx(3.0, 5.0, sg)
        B("head", f"head:fore_{s}", (x0, 7.0, -8.25), (x1, 9.25, -7.5), "skin")
    B("head", "head:crown", (-3.0, 9.75, -7.0), (3.0, 10.5, -3.25), "skin")
    B("head", "head:snout", (-4.5, 7.0, -9.75), (4.5, 9.0, -8.0), "skin")
    B("head", "head:snout_top", (-2.5, 9.0, -9.0), (2.5, 9.5, -7.0), "skin")
    B("head", "head:tip", (-2.75, 7.0, -10.75), (2.75, 8.5, -9.75), "skin")
    for s, sg in SIDE.items():
        # narinas: dois calombos pequenos com um furo escuro
        x0, x1 = mx(0.75, 1.75, sg)
        B("head", f"head:nostril_{s}", (x0, 8.5, -10.5), (x1, 9.0, -9.5), "nostril")
        # bochecha que alarga o canto da boca
        x0, x1 = mx(5.25, 6.5, sg)
        B("head", f"head:cheek_{s}", (x0, 6.75, -7.0), (x1, 8.75, -3.0), "skin")
        # tímpano redondo atrás do olho
        x0, x1 = mx(6.5, 7.0, sg)
        B("head", f"head:tympanum_{s}", (x0, 7.5, -5.0), (x1, 9.0, -2.75), "tympanum")
        B("head", f"head:tympanum_v_{s}", (x0, 7.0, -4.75), (x1, 9.5, -3.0), "tympanum")
        # glândula inchada atrás do olho
        x0, x1 = mx(2.75, 5.5, sg)
        B("head", f"head:gland_{s}", (x0, 9.25, -4.75), (x1, 10.5, -1.5), "gland",
          pivot=(sg * 4.0, 9.75, -4.75), rot=(8, sg * 12, sg * -10))
        # lábio de cima saliente e torto, contornando a boca
        x0, x1 = mx(5.0, 6.25, sg)
        B("head", f"head:lip_side_{s}", (x0, 6.25, -7.75), (x1, 7.25, -3.5), "lip",
          pivot=(sg * 5.5, 6.75, -7.75), rot=(-4, 0, 0))
        x0, x1 = mx(3.5, 5.5, sg)
        B("head", f"head:lip_corner_{s}", (x0, 6.25, -9.5), (x1, 7.25, -7.75), "lip",
          pivot=(sg * 4.5, 6.75, -8.5), rot=(0, sg * -22, 0))
        x0, x1 = mx(1.5, 3.75, sg)
        B("head", f"head:lip_front_{s}", (x0, 6.25, -10.75), (x1, 7.25, -9.5), "lip",
          pivot=(sg * 2.5, 6.75, -10.25), rot=(0, sg * -16, sg * -4))
    B("head", "head:lip_mid", (-1.75, 6.5, -11.25), (1.75, 7.25, -10.25), "lip")
    # cristas entre os olhos e verrugas miúdas na testa
    for s, sg in SIDE.items():
        x0, x1 = mx(1.25, 2.0, sg)
        B("head", f"head:ridge_front_{s}", (x0, 9.75, -8.0), (x1, 10.75, -5.0), "brow",
          pivot=(sg * 1.5, 10.25, -6.5), rot=(0, sg * 14, 0))
    for i, (x, y, z, w) in enumerate(((-0.25, 10.5, -4.25, 0.5), (0.75, 10.5, -6.25, 0.5),
                                      (-3.5, 9.0, -9.0, 0.5), (3.0, 9.25, -8.5, 0.5))):
        B("head", f"head:pimple{i}", (x - w / 2, y, z - w / 2), (x + w / 2, y + 0.5, z + w / 2), "wart")
    B("head", "head:palate", (-5.0, 6.5, -9.5), (5.0, 7.0, -3.5), "mouth")
    eyes(m)

    # mandíbula: um prato largo, com o lábio de baixo um pouco para fora na frente
    m.bone("jaw", "head", (0, 6.5, -3.25))
    B("jaw", "jaw:plate", (-5.25, 5.0, -8.0), (5.25, 6.5, -3.25), "jaw")
    B("jaw", "jaw:front", (-4.25, 5.0, -9.5), (4.25, 6.25, -8.0), "jaw")
    B("jaw", "jaw:chin", (-2.75, 5.25, -10.75), (2.75, 6.25, -9.5), "jaw")
    B("jaw", "jaw:lip", (-2.0, 5.75, -11.0), (2.0, 6.5, -10.5), "lip_low")
    for s, sg in SIDE.items():
        x0, x1 = mx(5.0, 5.75, sg)
        B("jaw", f"jaw:corner_{s}", (x0, 5.5, -6.5), (x1, 6.5, -3.25), "lip_low")
    # a língua mora dentro da boca: a haste estica e a ponta viaja (chicote)
    m.bone("tongue", "jaw", (0, 6.25, -3.75))
    B("tongue", "tongue:stem", (-0.75, 6.0, -8.75), (0.75, 6.5, -3.75), "tongue")
    m.bone("tongue_tip", "jaw", (0, 6.25, -8.75))
    B("tongue_tip", "tongue_tip:pad", (-1.5, 6.0, -10.0), (1.5, 6.5, -8.5), "tongue")


def eyes(m):
    """Os calombos no topo da cabeça, virados um pouco para fora: torre, órbita, olho em carta e pálpebra pesada."""
    B = m.box
    for s, sg in SIDE.items():
        cx = sg * 3.9
        e = m.bone(f"eye_{s}", "head", (cx, 9.75, -6.0))
        rot = dict(pivot=(cx, 11.0, -6.0), rot=(0, sg * -26, sg * -9))

        def box(part, x0, x1, y0, y1, z0, z1, mat, bone=e):
            a, b = mx(x0, x1, sg)
            B(bone, f"{bone}:{part}", (cx + a, y0, -6.0 + z0), (cx + b, y1, -6.0 + z1), mat, **rot)

        box("mound", -2.25, 2.25, 9.0, 10.25, -1.75, 2.25, "skin")
        box("ball", -1.75, 1.75, 10.25, 12.5, -1.5, 1.25, "skin")
        box("ball_wide", -2.0, 2.0, 10.25, 12.0, -1.0, 1.0, "skin")
        box("back", -1.25, 1.25, 9.75, 11.75, 1.25, 2.75, "skin")
        box("socket", -1.75, 1.75, 10.25, 12.5, -2.0, -1.5, "socket")
        box("under", -1.75, 1.75, 9.75, 10.25, -2.5, -1.5, "eyebag")
        box("under_lo", -1.25, 1.25, 9.25, 9.75, -2.25, -1.5, "eyebag")
        a, b = mx(-1.5, 1.5, sg)
        m.card(e, f"{e}:iris", (cx + a, 10.25, -8.06), (cx + b, 12.25, -8.06), "eye_front", **rot)
        a, _ = mx(2.06, 2.06, sg)
        m.card(e, f"{e}:iris_side", (cx + a, 10.25, -7.25), (cx + a, 11.75, -5.25), "eye_side", **rot)
        lid = m.bone(f"lid_{s}", e, (cx, 12.25, -6.0))
        box("roof", -1.75, 1.75, 12.5, 13.0, -1.75, 1.0, "lid", lid)
        box("roof_wide", -2.25, 2.25, 12.25, 12.75, -1.0, 0.75, "lid", lid)
        box("crest", -1.0, 1.0, 13.0, 13.25, -1.25, 0.5, "lid", lid)
        box("brow", -1.75, 1.75, 12.25, 12.75, -2.25, -1.75, "brow", lid)
        box("brow_out", 1.5, 2.25, 11.75, 12.5, -2.25, -1.5, "brow", lid)


SAC_CENTER = (0.0, 3.75, -6.75)
SAC_RADII = (5.25, 2.75, 4.25)         # meia largura, meia altura, meio comprimento


def sac(m):
    """O papo: um ovo achatado feito em fatias ovais de meio pixel (assim ele infla redondo, e não como caixa).
    Preso por cima: a escala cresce para baixo, para a frente e para os lados."""
    B = m.box
    m.bone("sac", "body", (0, 5.25, -3.75))
    cx, cy, cz = SAC_CENTER
    rx, ry, rz = SAC_RADII
    q = lambda v: max(0.5, round(v * 4) / 4)
    heights = (0.5, 0.5, 0.75, 1.0, 1.0, 0.75, 0.5)
    y = cy - sum(heights) / 2
    for i, hh in enumerate(heights):
        u = (y + hh / 2 - cy) / ry
        f = math.sqrt(max(0.0, 1 - u * u))
        # duas caixas cruzadas por fatia (larga e curta, estreita e comprida) arredondam o contorno visto de cima;
        # a segunda fica 0,25 px para dentro na vertical, para as faces não brigarem
        wa, da = q(rx * f * 0.97), q(rz * f * 0.68)
        wb, db = q(rx * f * 0.68), q(rz * f * 0.99)
        B("sac", f"sac:wide{i}", (-wa, y, cz - da), (wa, y + hh, cz + da), "sac")
        B("sac", f"sac:long{i}", (-wb, y + 0.01, cz - db), (wb, y + hh - 0.01, cz + db), "sac")
        y += hh


def legs(m):
    for s, sg in SIDE.items():
        # ------------------------------------------------ braços finos e tortos, cotovelo para fora
        names = [f"{n}_{s}" for n in ("arm", "forearm", "hand")]
        (arm, pa, la), (fore, pf, lf), (hand, ph, _) = limb(m, names, "body", sg, FRONT)
        seg(m, arm, "shoulder", pa, -1.25, 1.25, -1.75, 0.75, -1.25, 1.25, "limb")
        seg(m, arm, "upper", pa, -1.0, 1.0, -half(la) - 0.25, -1.5, -1.0, 1.0, "limb")
        seg(m, fore, "elbow", pf, -1.0, 1.0, -1.0, 0.5, -1.0, 1.0, "limb")
        seg(m, fore, "radius", pf, -0.75, 0.75, -half(lf), -0.75, -0.75, 0.75, "limb")
        seg(m, hand, "palm", ph, -1.25, 1.25, -1.0, 0.0, -1.0, 0.75, "limb", tags=("foot",))
        # dedos abertos virados para dentro, cada um com a sua almofada
        for i, (x, yaw, ln) in enumerate(((-0.9, 52, 2.25), (-0.35, 30, 2.75), (0.35, 6, 2.75), (0.9, -22, 2.0))):
            digit(m, hand, f"f{i}", ph, x * sg, -0.5, yaw * sg, ln)
        # ------------------------------------------------ pernas em Z: coxa grossa, joelho alto e aberto
        names = [f"{n}_{s}" for n in ("thigh", "shin", "tarsus", "foot")]
        rows = limb(m, names, "pelvis", sg, HIND)
        (th, pt, lt), (sh, ps, ls), (ta, pta, lta), (foot, pp, _) = rows
        seg(m, th, "ham", pt, -2.0, 2.0, -half(lt) + 1.25, 0.75, -1.5, 1.5, "limb")
        seg(m, th, "bulge", pt, -1.5, 1.5, -half(lt) + 2.5, -0.75, -2.0, 2.0, "limb")
        seg(m, th, "knee", pt, -1.25, 1.25, -half(lt) - 0.25, -half(lt) + 1.5, -1.25, 1.25, "limb")
        seg(m, sh, "calf", ps, -1.25, 1.25, -half(ls) * 0.65, -0.25, -1.25, 1.25, "limb")
        seg(m, sh, "shin", ps, -0.75, 0.75, -half(ls) - 0.25, -half(ls) * 0.6, -0.75, 0.75, "limb")
        seg(m, ta, "heel", pta, -1.0, 1.0, -1.0, 0.5, -1.0, 1.0, "limb")
        seg(m, ta, "tarsus", pta, -0.75, 0.75, -half(lta), -0.75, -0.75, 0.75, "limb")
        seg(m, foot, "sole", pp, -1.25, 1.25, -1.0, 0.0, -1.5, 0.75, "limb", tags=("foot",))
        for i, (x, yaw, ln) in enumerate(((-0.9, 20, 3.0), (-0.3, -4, 4.25), (0.35, -28, 4.75), (0.9, -56, 3.25))):
            digit(m, foot, f"t{i}", pp, x * sg, -1.0, yaw * sg, ln)
        # membrana entre os dedos: uma carta deitada, recortada no alpha
        a, b = mx(-3.0, 4.5, sg)
        m.card(foot, f"{foot}:web", (pp[0] + a, pp[1] - 0.75, pp[2] - 4.5), (pp[0] + b, pp[1] - 0.75, pp[2] - 0.75),
               "web")


def digit(m, bone, name, p, x, z, yaw, length):
    """Um dedo deitado no chão, em dois gomos, abrindo para o lado de `yaw` (positivo = para a esquerda)."""
    px, py, pz = p
    piv = (px + x, py - 0.75, pz + z)
    ground = py - 1.0
    ln = half(length)
    m.box(bone, f"{bone}:{name}a", (px + x - 0.25, ground, pz + z - ln + 0.75), (px + x + 0.25, ground + 0.75, pz + z),
          "digit", pivot=piv, rot=(0, yaw, 0))
    m.box(bone, f"{bone}:{name}b", (px + x - 0.5, ground, pz + z - ln - 0.25),
          (px + x + 0.5, ground + 0.5, pz + z - ln + 0.75), "pad", pivot=piv, rot=(0, yaw, 0))


def warts(m):
    """Verrugas em relevo: tamanhos e lugares desiguais (nada de grade)."""
    # (osso, x, y do apoio, z, largura, altura, comprimento)
    spots = (
        ("body", -1.75, 9.75, -2.0, 1.5, 0.75, 1.5), ("body", 1.0, 9.75, -0.5, 1.0, 0.5, 1.0),
        ("body", -0.5, 9.75, 0.25, 0.5, 0.5, 0.5), ("body", 2.0, 9.75, -2.75, 0.5, 0.5, 0.5),
        ("body", 2.25, 9.0, 1.5, 1.5, 0.5, 1.5), ("body", -2.75, 8.75, 1.75, 1.0, 0.75, 1.0),
        ("body", -1.0, 8.5, 2.75, 0.5, 0.5, 1.0), ("body", 0.5, 8.25, 3.25, 1.0, 0.5, 0.5),
        ("body", 4.75, 8.5, -1.0, 1.0, 0.5, 1.5), ("body", -5.0, 8.25, 0.5, 1.5, 0.5, 1.0),
        ("body", 5.5, 6.75, 0.75, 1.0, 0.5, 1.0), ("body", -5.75, 6.25, -1.5, 0.5, 0.5, 0.5),
        ("body", -4.75, 8.75, -2.75, 0.5, 0.5, 0.5),
        ("pelvis", -1.25, 7.25, 4.5, 1.0, 0.5, 1.0), ("pelvis", 1.75, 7.0, 5.25, 0.5, 0.5, 0.5),
        ("pelvis", 0.25, 6.75, 6.0, 1.5, 0.5, 1.0), ("pelvis", -2.5, 6.25, 5.75, 0.5, 0.5, 0.5),
        ("head", -2.0, 10.25, -5.5, 1.0, 0.5, 1.0), ("head", 1.5, 10.25, -4.25, 0.5, 0.5, 0.5),
        ("head", 0.5, 9.25, -8.5, 0.5, 0.5, 0.5),
    )
    for i, (bone, x, y, z, w, h, d) in enumerate(spots):
        m.box(bone, f"{bone}:wart{i}", (x - w / 2, y, z - d / 2), (x + w / 2, y + h, z + d / 2), "wart")
    # nas coxas: no referencial do próprio osso
    for s, sg in SIDE.items():
        piv = m.bones[f"thigh_{s}"].pivot
        for i, (y, z, w) in enumerate(((-2.0, -1.0, 1.0), (-3.75, 0.5, 0.5), (-5.0, -0.5, 1.0))):
            x0, x1 = mx(1.75, 2.25, sg)
            seg(m, f"thigh_{s}", f"wart{i}", piv, x0, x1, y - w / 2, y + w / 2, z - w / 2, z + w / 2, "wart")


def growth(m):
    """O que o brejo deixou nele: placas de lodo e musgo, juncos quebrados e algas penduradas."""
    B = m.box
    for i, (bone, x0, x1, y, z0, z1, rx) in enumerate((
            ("body", -4.0, -1.0, 9.0, 0.75, 3.5, 16), ("body", 0.25, 2.75, 9.75, -2.75, -1.0, 8),
            ("pelvis", -0.5, 2.75, 7.0, 3.5, 5.75, 22))):
        B(bone, f"{bone}:moss{i}", (x0, y, z0), (x1, y + 0.5, z1), "moss", pivot=((x0 + x1) / 2, y, z0), rot=(rx, 0, 0))
        m.card(bone, f"{bone}:moss_tuft{i}", (x0 - 0.25, y + 0.25, (z0 + z1) / 2), (x1 + 0.25, y + 1.75, (z0 + z1) / 2),
               "tuft", pivot=((x0 + x1) / 2, y, (z0 + z1) / 2), rot=(rx, 14, 0))
    # juncos: caule fino partido em dois, o de cima caído; um deles ainda tem a taboa
    for n, (x, y, z, tilt, roll, l1, l2, bend) in enumerate((
            (-2.5, 8.75, 1.5, 30, 16, 5.0, 3.0, 55), (-1.25, 9.25, 0.25, 14, 6, 6.5, 2.5, 12),
            (2.75, 8.0, 3.0, 48, -24, 4.0, 2.5, 38)), 1):
        a = m.bone(f"reed_{n}", "body", (x, y, z), (tilt, 0, roll))
        B(a, f"{a}:stem", (x - 0.25, y - 0.5, z - 0.25), (x + 0.25, y + l1, z + 0.25), "reed")
        t = m.bone(f"reed_{n}_tip", a, (x, y + l1, z), (bend, 0, 0))
        B(t, f"{t}:stem", (x - 0.25, y + l1, z - 0.25), (x + 0.25, y + l1 + l2, z + 0.25), "reed")
        if n == 2:
            B(t, f"{t}:cattail", (x - 0.75, y + l1 + 0.25, z - 0.75), (x + 0.75, y + l1 + 3.0, z + 0.75), "cattail")
        else:
            m.card(a, f"{a}:leaf", (x, y, z - 0.25), (x, y + l1 - 0.5, z + 1.75), "leaf")
    # algas: do queixo, do papo e da barriga
    m.card("jaw", "jaw:weed_r", (2.75, 3.0, -9.0), (4.75, 5.25, -9.0), "weed", pivot=(3.75, 5.25, -9.0),
           rot=(0, -22, 0))
    for s, sg in SIDE.items():
        x = 5.6 * sg
        m.card("body", f"body:weed_{s}", (x, 1.25, -1.5), (x, 4.0, 2.5), "weed")
    m.card("pelvis", "pelvis:weed", (-2.5, 1.0, 8.35), (2.5, 3.25, 8.35), "weed")


# =================================================================================== pintura
VARIANT = {"map": {}}
VARIANTS = [
    ("lama", {"sapo_dorso": "lama_dorso", "sapo_flanco": "lama_flanco", "sapo_verruga": "lama_verruga"}),
    ("musgo", {"sapo_dorso": "musgo_dorso", "sapo_flanco": "musgo_flanco", "sapo_verruga": "musgo_verruga"}),
]


def rc(c, name, v):
    return ramp_color(c, VARIANT["map"].get(name, name), v)


def use_variant(table):
    def setup():
        VARIANT["map"] = table
    return setup


def ramps(m):
    m.ramp("sapo_dorso", "campo", chroma=0.50, warm=0.75, light=-0.05)
    m.ramp("sapo_flanco", "campo", chroma=0.55, warm=1.0, light=0.0)
    m.ramp("sapo_verruga", "campo", chroma=0.50, warm=1.25, light=0.03)
    m.ramp("lama_dorso", "terra", chroma=0.60, warm=0.15, light=-0.04)
    m.ramp("lama_flanco", "terra", chroma=0.60, warm=0.25, light=0.04)
    m.ramp("lama_verruga", "terra", chroma=0.70, warm=0.35, light=0.07)
    m.ramp("musgo_dorso", "campo", chroma=0.50, warm=0.1, light=-0.11)
    m.ramp("musgo_flanco", "campo", chroma=0.55, warm=0.3, light=-0.05)
    m.ramp("musgo_verruga", "campo", chroma=0.60, warm=0.6, light=0.0)
    m.ramp("ventre", "pergaminho", chroma=0.80, warm=0.2, light=-0.12)
    m.ramp("papo", "pergaminho", chroma=0.95, warm=0.30, light=0.02)
    m.ramp("lodo", "terra", chroma=0.45, warm=-0.1, light=-0.08)
    m.ramp("musgo", "campo", chroma=0.80, warm=0.9, light=0.0)
    m.ramp("junco", "terra", chroma=0.75, warm=0.35, light=0.10)
    m.ramp("taboa", "terra", chroma=0.80, warm=0.25, light=-0.07)
    m.ramp("boca", "corpo", chroma=0.45, light=-0.04)


def ao(c, strength=0.12, width=0.7):
    return 1.4 * edge_ao(c, strength / 1.4, width) + face_shade(c, 0.05, -0.12)


def wob(c, freq=0.4, seed=5, amp=1.0):
    return (fbm3(c["wx"], c["wy"], c["wz"], freq, 2, seed=seed) - 0.5) * 2 * amp


def leather(c, base, seed=11):
    """Couro de sapo: grão de bolinhas miúdas (células), com variação larga por baixo."""
    f1, f2, cid = worley3(c["wx"], c["wy"], c["wz"], 0.95, seed)
    n = fbm3(c["wx"], c["wy"], c["wz"], 0.22, 3, seed=seed + 3)
    bump = np.clip(1 - f1 * 1.6, 0, 1)
    return base + 0.10 * (cid - 0.5) + 0.07 * bump + 0.20 * (n - 0.5) + grain(c, seed + 1, 0.012)


def blotches(c, freq=0.34, seed=31, thresh=0.58):
    """Manchas escuras irregulares do dorso. -> (miolo, borda)."""
    n = fbm3(c["wx"], c["wy"] * 0.7, c["wz"], freq, 3, seed=seed)
    return n > thresh, (n > thresh - 0.035) & (n <= thresh)


def hide(c, top=8.4, belly=3.9, seed=11):
    """O desenho do bicho: dorso verde-oliva escuro com manchas, flanco mais claro, ventre creme."""
    v = leather(c, 0.50, seed)
    col = rc(c, "sapo_flanco", v)
    up = smoothstep(top - 1.3, top + 0.2, c["wy"] + wob(c, 0.35, 21, 1.2) + 0.8 * max(float(c["n"][1]), 0.0))
    col = mix(col, rc(c, "sapo_dorso", v - 0.02), up)
    core, rim = blotches(c)
    spot = smoothstep(top - 3.2, top - 1.6, c["wy"] + wob(c, 0.5, 22, 0.8))
    col = mix(col, rc(c, "sapo_dorso", v - 0.34), core * spot * 0.95)
    col = mix(col, rc(c, "sapo_verruga", v + 0.10), rim * spot * 0.75)
    low = 1 - smoothstep(belly - 0.7, belly + 0.9, c["wy"] + wob(c, 0.55, 23, 1.0))
    belly_col = rc(c, "ventre", leather(c, 0.46, seed + 5))
    mottled, _ = blotches(c, 0.62, 41, 0.60)
    belly_col = mix(belly_col, rc(c, "sapo_dorso", v), mottled * 0.55)
    return mix(col, belly_col, low), v


def paint(m):
    def fm(name):
        return m.face_material(name)

    def out(col, c, extra=0.0, alpha=None):
        return Paint(rgb=to_rgb(shade(col, ao(c) + extra)), alpha=alpha)

    def mud(c, col, line=2.4):
        """Lama úmida subindo das patas."""
        wet = 1 - smoothstep(line - 1.2, line + 0.8, c["wy"] + wob(c, 0.7, 51, 1.1))
        return mix(col, rc(c, "lodo", leather(c, 0.46, 52)), wet * 0.85)

    heads = m.subtree("head")

    def face_marks(c, col, v):
        """Só na cabeça: fio claro no meio do focinho, máscara escura do olho ao tímpano, risco claro sob ela."""
        X, wy, wz = np.abs(c["wx"]), c["wy"], c["wz"]
        w = wob(c, 1.0, 42, 0.35)
        stripe = (X + w * 0.5 < 0.5) & (wy > 8.2)
        col = mix(col, rc(c, "ventre", v + 0.04), stripe * 0.85)
        band = (np.abs(wy + w - (8.55 - 0.06 * (wz + 6.0))) < 0.65) & (X > 3.6)
        col = mix(col, rc(c, "sapo_dorso", v - 0.34), band * 0.9)
        under = (np.abs(wy + w - (7.55 - 0.06 * (wz + 6.0))) < 0.32) & (X > 3.0)
        col = mix(col, rc(c, "ventre", v + 0.06), under * 0.85)
        freckle = (cell_rand(c["wx"], c["wy"], c["wz"], 0.5, 43) > 0.90) & (wy > 8.6)
        return mix(col, rc(c, "sapo_verruga", v + 0.20), freckle * 0.8)

    @fm("skin")
    def _(c):
        col, v = hide(c)
        if c["cube"].bone in heads:
            col = face_marks(c, col, v)
        return out(mud(c, col, 2.2), c)

    @fm("limb")
    def _(c):
        v = leather(c, 0.52, 13)
        col = rc(c, "sapo_flanco", v)
        top = smoothstep(0.1, 0.8, float(c["n"][1]) + wob(c, 0.5, 24, 0.35))
        col = mix(col, rc(c, "sapo_dorso", v), top * np.ones_like(v))
        # faixas atravessadas nas pernas
        Y = c["Y"] - c["cube"].frm[1]
        stripes = (np.sin(TAU * (c["Y"] + wob(c, 0.8, 25, 0.7)) / 3.4) > 0.45) & (c["wy"] > 2.0)
        col = mix(col, rc(c, "sapo_dorso", v - 0.22), stripes * 0.7)
        if float(c["n"][1]) < -0.5:
            col = rc(c, "ventre", leather(c, 0.40, 14))
        return out(mud(c, col, 2.4), c)

    @fm("digit")
    def _(c):
        v = leather(c, 0.50, 15)
        return out(mud(c, rc(c, "sapo_flanco", v), 1.2), c)

    @fm("pad")
    def _(c):
        v = leather(c, 0.52, 16)
        return out(mix(rc(c, "ventre", v - 0.04), rc(c, "lodo", v), 0.35), c)

    @fm("web")
    def _(c):
        v = 0.46 + 0.14 * (noise3(c["wx"], c["wy"], c["wz"], 0.9, 61) - 0.5) + grain(c, 62, 0.015)
        col = mix(rc(c, "sapo_flanco", v), rc(c, "lodo", v), 0.35)
        # contorno em leque: fundo entre os dedos, arredondado, mais curto nas pontas de fora
        u = c["fx"] if c["cube"].frm[0] + c["cube"].to[0] > 0 else 1 - c["fx"]      # 0 dentro, 1 fora
        back = c["fz"]                                                              # 0 na frente, 1 no calcanhar
        reach = 0.28 + 0.62 * np.sin(np.pi * np.clip(0.12 + 0.76 * u, 0, 1)) - 0.16 * np.abs(np.sin(TAU * 1.5 * u))
        alpha = ((1 - back) < reach) & (np.abs(u - 0.5) < 0.18 + 0.34 * (1 - back * 0.6))
        return Paint(rgb=to_rgb(shade(col, -0.05)), alpha=alpha.astype(float))

    @fm("ridge")
    def _(c):
        v = leather(c, 0.54, 17)
        col = mix(rc(c, "sapo_verruga", v), rc(c, "lodo", v + 0.1), 0.2)
        if float(c["n"][1]) < 0.5:
            col = rc(c, "sapo_dorso", v - 0.06)
        return out(col, c)

    @fm("gland")
    def _(c):
        v = leather(c, 0.50, 18)
        col = rc(c, "sapo_verruga", v - 0.02)
        pores = cell_rand(c["wx"], c["wy"], c["wz"], 0.5, 19) > 0.82
        col = mix(col, rc(c, "sapo_dorso", v - 0.24), pores)
        return out(col, c)

    @fm("wart")
    def _(c):
        v = leather(c, 0.54, 20) + 0.24 * (c["fy"] - 0.5)
        if c["face"] == "up":
            v = v + 0.16
        col = rc(c, "sapo_verruga", v)
        # a ponta de cima um pouco mais clara; os lados afundam no couro
        if c["face"] != "up":
            col = mix(col, rc(c, "sapo_dorso", v - 0.10), 0.5)
        return out(col, c, -0.02)

    @fm("tympanum")
    def _(c):
        v = leather(c, 0.50, 26)
        col = rc(c, "sapo_flanco", v)
        if c["face"] in ("east", "west"):
            d = np.hypot((c["fz"] - 0.5) * 2, (c["fy"] - 0.5) * 2)
            X = np.hypot((c["Z"] + 3.875) / 1.1, (c["wy"] - 8.25) / 1.15)
            col = np.where((X < 1.0)[..., None], rc(c, "lodo", 0.86 + grain(c, 27, 0.02)), col)
            col = np.where(((X > 0.72) & (X < 1.0))[..., None], rc(c, "sapo_dorso", 0.28), col)
            col = np.where((X < 0.25)[..., None], rc(c, "lodo", 0.70), col)
        return out(col, c)

    @fm("nostril")
    def _(c):
        col, v = hide(c)
        if c["face"] in ("up", "north"):
            hole = (np.abs(c["fx"] - 0.5) < 0.3) & (c["fz"] < 0.55 if c["face"] == "up" else c["fy"] > 0.35)
            col = np.where(hole[..., None], rc(c, "sapo_dorso", 0.04), col)
        return out(col, c)

    def lipcolor(c, base):
        v = leather(c, base, 28)
        col = rc(c, "ventre", v)
        # barras escuras no lábio, de espaçamento desigual
        bars = np.sin(TAU * (np.abs(c["wx"]) * 0.9 - c["wz"] * 0.6 + wob(c, 0.7, 29, 0.5)) / 2.6) > 0.55
        return mix(col, rc(c, "sapo_dorso", v - 0.14), bars * 0.85)

    @fm("lip")
    def _(c):
        col = lipcolor(c, 0.64)
        if float(c["n"][1]) > 0.5:
            col, _v = hide(c)
        elif float(c["n"][1]) > -0.5:
            edge = ((c["fy"]) * c["cube"].size[1]) < 0.5            # o fio escuro da boca
            col = np.where(edge[..., None], rc(c, "sapo_dorso", 0.06), col)
        else:
            col = rc(c, "boca", 0.30 + grain(c, 30, 0.03))
        return out(col, c)

    @fm("lip_low")
    def _(c):
        return out(lipcolor(c, 0.52), c)

    @fm("jaw")
    def _(c):
        v = leather(c, 0.42, 33)
        col = mix(rc(c, "ventre", v), rc(c, "sapo_flanco", v), 0.45)
        side = smoothstep(5.0, 6.3, c["wy"] + wob(c, 0.8, 34, 0.5)) * smoothstep(-7.0, -4.0, c["wz"])
        col = mix(col, rc(c, "sapo_flanco", v), side)
        mottled, _r = blotches(c, 0.7, 35, 0.60)
        col = mix(col, rc(c, "sapo_dorso", v), mottled * 0.5)
        if c["face"] == "up":
            col = rc(c, "boca", 0.40 + grain(c, 36, 0.04))
        return out(col, c)

    @fm("sac")
    def _(c):
        v = 0.74 + 0.16 * (fbm3(c["wx"], c["wy"], c["wz"], 0.3, 3, seed=71) - 0.5) + grain(c, 72, 0.012)
        v = v - 0.10 * (1 - smoothstep(1.6, 3.2, c["wy"]))
        col = rc(c, "papo", v)
        # dobras horizontais da pele frouxa
        folds = np.abs(np.sin(TAU * (c["wy"] + wob(c, 0.45, 73, 0.55)) / 1.7)) < 0.2
        col = mix(col, rc(c, "papo", v - 0.22), folds * 0.55)
        # veias: fronteiras de células grandes, quebradas por um ruído para não virar rede
        # veias finas: linhas que descem do pescoço, tortas, e somem antes do fundo
        bend = wob(c, 0.55, 74, 0.9)
        run = np.abs(np.mod(c["wx"] * 1.0 + c["wz"] * 0.55 + bend + 0.4 * np.sin(c["wy"] * 2.1), 2.6) - 1.3)
        vein = (run < 0.24) & (c["wy"] > 2.4 + wob(c, 0.8, 75, 0.9))
        col = mix(col, rc(c, "boca", 0.62), vein * 0.40)
        dots = (cell_rand(c["wx"], c["wy"], c["wz"], 0.5, 76) > 0.93) & (c["wy"] > 3.6)
        col = mix(col, rc(c, "sapo_dorso", 0.50), dots * (0.25 + 0.5 * smoothstep(3.0, 5.0, c["wy"])))
        # no alto, o couro do pescoço entra no papo
        neck = smoothstep(4.2, 5.2, c["wy"] + wob(c, 0.9, 77, 0.5))
        col = mix(col, rc(c, "sapo_flanco", leather(c, 0.50, 78)), neck * 0.7)
        return out(col, c, 0.0)

    @fm("mouth")
    def _(c):
        if c["face"] != "down":
            return out(rc(c, "sapo_dorso", 0.12 + grain(c, 81, 0.03)), c)
        return out(rc(c, "boca", 0.42 + grain(c, 81, 0.04)), c, -0.08)

    @fm("tongue")
    def _(c):
        v = 0.62 + 0.12 * (1 - c["fz"]) + 0.12 * (noise3(c["wx"], c["wy"], c["wz"], 1.1, 82) - 0.5) + grain(c, 83, 0.02)
        v = v - 0.12 * (np.abs(c["wx"]) < 0.26)
        return out(rc(c, "boca", v), c)

    @fm("lid")
    def _(c):
        v = leather(c, 0.55, 84)
        col = rc(c, "sapo_dorso", v)
        top = smoothstep(12.4, 13.2, c["wy"] + wob(c, 0.8, 85, 0.4))
        col = mix(col, rc(c, "sapo_flanco", v), top)
        if c["face"] == "down":
            col = rc(c, "sapo_dorso", 0.10)
        return out(col, c, 0.03)

    @fm("brow")
    def _(c):
        v = leather(c, 0.58, 88)
        col = rc(c, "sapo_verruga", v)
        if c["face"] not in ("up", "down"):
            col = np.where(((c["fy"] * c["cube"].size[1]) < 0.5)[..., None], rc(c, "sapo_dorso", 0.10), col)
        if c["face"] == "down":
            col = rc(c, "sapo_dorso", 0.10)
        return out(col, c, 0.02)

    @fm("socket")
    def _(c):
        v = 0.18 + grain(c, 86, 0.03)
        return out(rc(c, "sapo_dorso", v), c)

    @fm("eyebag")
    def _(c):
        v = leather(c, 0.58, 87)
        col = rc(c, "sapo_flanco", v)
        col = mix(col, rc(c, "ventre", v), 0.4)
        return out(col, c)

    EYE_COLORS = {"L": (44, 30, 20), "a": (214, 150, 38), "g": (252, 204, 78), "d": (136, 86, 24), "P": (20, 14, 8)}

    def eye_card(rows, local_i):
        def fn(c):
            h, w = c["h"], c["w"]
            col = np.zeros((h, w, 3))
            col[...] = lab_of(EYE_COLORS["L"])
            i = np.clip(local_i(c), 0, len(rows[0]) - 1)
            j = np.clip(((c["cube"].to[1] - c["Y"]) * 2).astype(int), 0, len(rows) - 1)
            for jj, row in enumerate(rows):
                for ii, ch in enumerate(row):
                    col[(i == ii) & (j == jj)] = lab_of(EYE_COLORS[ch])
            return Paint(rgb=to_rgb(col))
        return fn

    def front_i(c):
        sg = 1 if c["cube"].frm[0] > 0 else -1                       # colunas de dentro para fora
        a = (c["X"] - c["cube"].frm[0]) if sg > 0 else (c["cube"].to[0] - c["X"])
        return (a * 2).astype(int)

    def side_i(c):
        return ((c["Z"] - c["cube"].frm[2]) * 2).astype(int)         # da frente para trás

    fm("eye_front")(eye_card(EYE_FRONT, front_i))
    fm("eye_side")(eye_card(EYE_SIDE, side_i))

    @fm("moss")
    def _(c):
        f1, f2, cid = worley3(c["wx"], c["wy"], c["wz"], 1.1, 91)
        v = 0.34 + 0.28 * cid + 0.16 * np.clip(1 - f1 * 1.8, 0, 1) + grain(c, 92, 0.02)
        col = rc(c, "musgo", v)
        dirty = fbm3(c["wx"], c["wy"], c["wz"], 0.5, 2, seed=93) > 0.54
        col = mix(col, rc(c, "lodo", v + 0.08), dirty * 0.85)
        return out(col, c)

    @fm("tuft")
    def _(c):
        a = c["X"]
        col_r = cell_rand(a, a * 0, a * 0, 0.5, 94)
        alpha = c["fy"] < 0.15 + 0.7 * col_r
        v = 0.40 + 0.25 * c["fy"] + 0.2 * (col_r - 0.5)
        return Paint(rgb=to_rgb(rc(c, "musgo", v)), alpha=alpha.astype(float))

    @fm("reed")
    def _(c):
        v = 0.52 + 0.12 * (noise3(c["wx"], c["wy"] * 0.2, c["wz"], 1.4, 95) - 0.5) + grain(c, 96, 0.02)
        col = rc(c, "junco", v)
        node = np.mod(c["Y"], 2.75) < 0.5
        col = mix(col, rc(c, "lodo", 0.40), node * 0.8)
        low = 1 - smoothstep(9.5, 11.5, c["wy"])
        col = mix(col, rc(c, "musgo", v - 0.12), low * 0.7)
        return out(col, c)

    @fm("cattail")
    def _(c):
        f1, f2, cid = worley3(c["wx"], c["wy"], c["wz"], 1.6, 97)
        v = 0.42 + 0.22 * (cid - 0.5) + grain(c, 98, 0.03)
        col = rc(c, "taboa", v)
        burst = (fbm3(c["wx"], c["wy"], c["wz"], 0.8, 2, seed=99) > 0.60)          # a felpa que escapa
        col = mix(col, rc(c, "ventre", v + 0.25), burst * 0.8)
        return out(col, c)

    @fm("leaf")
    def _(c):
        u, t = c["fz"], c["fy"]
        width = 0.55 * (1 - t ** 1.6) + 0.06
        alpha = np.abs(u - (0.15 + 0.62 * t ** 1.4)) < width * 0.5
        v = 0.46 + 0.22 * t + grain(c, 100, 0.02)
        col = mix(rc(c, "junco", v - 0.08), rc(c, "musgo", v - 0.04), 0.55)
        return Paint(rgb=to_rgb(col), alpha=alpha.astype(float))

    @fm("weed")
    def _(c):
        a = c["X"] if c["cube"].size[2] == 0 else c["Z"]
        col_r = cell_rand(a, a * 0, a * 0, 0.5, 101)
        tuft = noise3(a, a * 0, a * 0, 0.8, 102)
        d = 1 - c["fy"]
        alpha = (d < 0.12 + 0.95 * np.clip(1.6 * tuft - 0.35, 0, 1) * (0.5 + col_r)) & ((col_r > 0.28) | (d < 0.22))
        v = 0.34 + 0.2 * (col_r - 0.5) + 0.12 * d + grain(c, 103, 0.02)
        col = mix(rc(c, "musgo", v - 0.06), rc(c, "lodo", v), 0.45)
        return Paint(rgb=to_rgb(col), alpha=alpha.astype(float))


# =================================================================================== animação
def tick(t):
    """Segundo da animação -> tick do JSON. Os 3 ticks são a transição do GeckoLib."""
    return round(t * 20) + 3


# Instantes (segundos da animação): a ÚNICA fonte, usada nas poses e nos ticks do JSON.
CROAK_PULLS = (0.12, 0.52, 0.94)     # começo de cada puxada do papo
CROAK_BURST = 1.40                   # o estouro
CROAK_LEN = 2.60
TONGUE_OPEN = 0.15                   # a boca começa a abrir
TONGUE_SHOOT = 0.50                  # a língua sai
TONGUE_HIT = 0.60                    # bate
TONGUE_BACK = 0.85                   # voltou
TONGUE_LEN = 1.30
SAC_FULL = (0.75, 0.85, 0.45)        # escala somada do papo cheio
TONGUE_REACH = 48.0                  # px à frente que a ponta alcança

WALK = dict(L=0.70, stride=14.0, lift=2.2, stance=0.66)       # arrastado: uma pata de cada vez
RUN = dict(L=0.55, stride=23.0, lift=4.2, stance=0.34)        # pulinhos: traseiras empurram, dianteiras recebem


def smooth(u):
    u = min(1.0, max(0.0, u))
    return u * u * (3 - 2 * u)


def pulse(t, t0, t1, t2, t3):
    """0 -> 1 entre t0 e t1, segura até t2, volta a 0 em t3."""
    if t <= t1:
        return smooth((t - t0) / max(t1 - t0, 1e-6))
    return 1.0 - smooth((t - t2) / max(t3 - t2, 1e-6))


def track(frames):
    """Curva escalar suave por pontos {t: v}."""
    pts = sorted(frames.items())

    def fn(t):
        if t <= pts[0][0]:
            return pts[0][1]
        for (t0, v0), (t1, v1) in zip(pts, pts[1:]):
            if t <= t1:
                return v0 + (v1 - v0) * smooth((t - t0) / (t1 - t0))
        return pts[-1][1]
    return fn


def chains(s):
    return [f"{n}_{s}" for n in ("arm", "forearm", "hand")], [f"{n}_{s}" for n in ("thigh", "shin", "tarsus", "foot")]


def level_feet(a, targets):
    """Depois do IK: o pé (ou a mão) fica nivelado nos três eixos, só com a inclinação pedida. Os dedos são longos e
    o IK não controla o tombo de lado, então sem isto eles furam o chão. targets: [(osso, fn(t) -> (offset, pitch,
    ...))]."""
    m = a.m
    fk = FK(m)

    def post(an, ts, data):
        for bone, target in targets:
            chain = fk.chain(m.bones[bone].parent)
            rest = np.array(m.bones[bone].rot, float)
            key = (bone, "rotation")
            data.setdefault(key, [(t, np.zeros(3)) for t in ts])
            prev = data[key][0][1]
            for i, t in enumerate(ts):
                pose = {k: v[i][1] for k, v in data.items()}
                Rp = fk.mat(chain, pose)[:3, :3]
                U, _, Vt = np.linalg.svd(Rp)                       # tira a escala do corpo
                tgt = target(t)
                pitch = 0.0 if tgt is None or tgt[1] is None else tgt[1]
                want = np.array(euler_zyx((U @ Vt).T @ rot3((pitch, 0, 0)))) - rest
                want -= 360.0 * np.round((want - prev) / 360.0)
                data[key][i] = (t, want)
                prev = want
        return data
    a.post.append(post)


def plant_feet(a, fn=None, reg=0.03):
    """Prende as quatro patas ao chão enquanto o corpo se mexe. fn(t, front, sg) -> (offset, pitch, peso)."""
    specs = []
    for s, sg in SIDE.items():
        for i, chain in enumerate(chains(s)):
            def target(t, front=(i == 0), sg=sg):
                if fn is None:
                    return np.zeros(3), 0.0
                return fn(t, front, sg)
            specs.append(dict(chain=chain, target=target))
    leg_ik(a, specs, reg=reg)
    level_feet(a, [(sp["chain"][-1], sp["target"]) for sp in specs])


def reeds(a, fn):
    """Os juncos balançam atrasados, cada um no seu tempo. fn(t) -> (x, z) em graus."""
    for n, lag in ((1, 0.00), (2, 0.07), (3, 0.13)):
        a.add(f"reed_{n}", "rot", lambda t, lag=lag: (fn(t - lag)[0], 0, fn(t - lag)[1]))
        a.add(f"reed_{n}_tip", "rot", lambda t, lag=lag: (0.7 * fn(t - lag - 0.07)[0], 0, 0.6 * fn(t - lag - 0.07)[1]))


def blink(a, side, fn):
    """fn(t) 0..1: a pálpebra desce e o olho afunda um pouco."""
    a.add(f"lid_{side}", "pos", lambda t: (0, -1.7 * fn(t), 0))
    a.add(f"eye_{side}", "pos", lambda t: (0, -0.35 * fn(t), 0))


def idle(m):
    L = 4.0
    a = m.anim("idle", L, loop=True)
    w = lambda t, k=1, p=0.0: math.sin(TAU * k * t / L + p)
    # o papo pulsa depressa; para durante o engolir
    gulp = lambda t: pulse(t, 2.35, 2.55, 2.68, 2.95)
    throb = lambda t: (0.5 + 0.5 * w(t, 9, -math.pi / 2)) * (1 - gulp(t))
    a.add("sac", "scale", lambda t: (0.07 * throb(t), 0.12 * throb(t) - 0.06 * gulp(t), 0.04 * throb(t)))
    a.add("body", "scale", lambda t: (0.018 * w(t, 2), 0.022 * w(t, 2), 0))
    a.add("body", "pos", lambda t: (0, 0.22 * w(t, 2) - 0.2 * gulp(t), 0))
    a.add("head", "rot", lambda t: (1.2 * w(t, 2, 0.7) - 5 * gulp(t), 3.0 * w(t, 1) * (1 - gulp(t)), 0))
    # engole empurrando os olhos para dentro; pisca um de cada vez
    blink(a, "r", lambda t: max(pulse(t, 0.80, 0.90, 0.98, 1.10), gulp(t)))
    blink(a, "l", lambda t: max(pulse(t, 1.12, 1.22, 1.30, 1.42), gulp(t)))
    reeds(a, lambda t: (2.5 * w(t, 1, 0.4) + 4 * gulp(t), 3.0 * w(t, 2, 1.1)))
    plant_feet(a)


def gait_legs(order, lift_front, lift_hind, toe_front, toe_hind):
    legs = []
    for s, front, ph in order:
        arm, leg = chains(s)
        legs.append(dict(chain=arm if front else leg, phase=ph, lift=lift_front if front else lift_hind,
                         toe_pitch=toe_front if front else toe_hind))
    return legs


def hop_cycle(a, legs, cfg):
    paths = step_cycle(a, legs, stride=cfg["stride"], lift=cfg["lift"], stance=cfg["stance"])
    level_feet(a, [(leg["chain"][-1], path) for leg, path in zip(legs, paths)])


def walk(m):
    """Marcha arrastada de sapo: uma pata de cada vez, o corpo gingando para o lado da que apoia."""
    L = WALK["L"]
    a = m.anim("walk", L, loop=True)
    w = lambda t, k=1, p=0.0: math.sin(TAU * k * t / L + p)
    a.add("body", "pos", lambda t: (0.55 * w(t, 1, 0.5), 1.0 + 0.4 * w(t, 2, 1.2), 0))
    a.add("body", "rot", lambda t: (1.6 * w(t, 2, 0.3), 5.0 * w(t, 1), 3.5 * w(t, 1, 1.4)))
    a.add("pelvis", "rot", lambda t: (0, -8.0 * w(t, 1), -2.0 * w(t, 1, 1.4)))
    a.add("head", "rot", lambda t: (-1.5 * w(t, 2, 0.9), -3.5 * w(t, 1), 0))
    a.add("sac", "scale", lambda t: (0.04 * w(t, 2), 0.09 * w(t, 2, -0.8), 0))
    reeds(a, lambda t: (4.5 * w(t, 2), 6.0 * w(t, 1)))
    hop_cycle(a, gait_legs((("r", False, 0.0), ("r", True, 0.25), ("l", False, 0.5), ("l", True, 0.75)),
                           WALK["lift"], WALK["lift"] + 0.6, -10, -8), WALK)


def run(m):
    """Pulinhos: as traseiras empurram juntas, o corpo voa esticado e cai amortecendo nos braços."""
    L = RUN["L"]
    a = m.anim("run", L, loop=True)
    u = lambda t: (t / L) % 1.0
    # arco do salto: no chão de 0,0 a 0,34 (traseiras), no ar até ~0,55, braços recebem a partir daí
    height = track({0.0: 1.1, 0.18: 1.6, 0.34: 3.5, 0.46: 4.4, 0.62: 2.5, 0.74: 0.55, 0.88: 0.65, 1.0: 1.1})
    pitch = track({0.0: 4.0, 0.22: 14.0, 0.40: 8.0, 0.58: -7.0, 0.74: -9.0, 1.0: 4.0})
    squash = track({0.0: 0.0, 0.40: -1.0, 0.76: 1.0, 1.0: 0.0})
    a.add("body", "pos", lambda t: (0, height(u(t)), 0))
    a.add("body", "rot", lambda t: (pitch(u(t)), 0, 0))
    a.add("body", "scale", lambda t: (0.04 * squash(u(t)), -0.05 * squash(u(t)), -0.04 * squash(u(t))))
    a.add("pelvis", "rot", lambda t: (-0.5 * pitch(u(t)), 0, 0))
    a.add("head", "rot", lambda t: (-0.55 * pitch(u(t)), 0, 0))
    a.add("sac", "scale", lambda t: (0.10 * squash(u(t)), 0.14 * squash(u((t - 0.05) % L)), 0))
    blink(a, "r", lambda t: 0.45 * pulse(u(t), 0.68, 0.76, 0.82, 0.94))
    blink(a, "l", lambda t: 0.45 * pulse(u(t), 0.68, 0.76, 0.82, 0.94))
    reeds(a, lambda t: (-14.0 * math.sin(TAU * t / L - 1.0), 3.0 * math.sin(TAU * t / L)))
    hop_cycle(a, gait_legs((("r", False, 0.0), ("l", False, 0.02), ("r", True, 0.40), ("l", True, 0.43)),
                           RUN["lift"], RUN["lift"] + 0.5, -16, -20), RUN)


def croak(m):
    """O estouro: planta os braços, o papo enche em três puxadas cada vez maiores, o corpo se ergue e treme;
    no estouro a cabeça abre de uma vez e o papo solta; depois ele murcha achatado e ofegante."""
    L, B = CROAK_LEN, CROAK_BURST
    a = m.anim("croak", L)
    p1, p2, p3 = CROAK_PULLS
    # quanto o papo está cheio (0..1; negativo = murcho)
    fill = track({0.0: 0.0, p1: -0.14, p1 + 0.26: 0.34, p2: 0.10, p2 + 0.26: 0.66, p3: 0.40, p3 + 0.30: 1.0,
                  B - 0.04: 1.07, B + 0.09: -0.22, B + 0.35: -0.16, 2.25: -0.05, L: 0.0})
    shake = lambda t: pulse(t, p3 + 0.12, B - 0.06, B - 0.02, B + 0.02) * math.sin(TAU * t * 13.0)
    boom = lambda t: pulse(t, B - 0.04, B + 0.04, B + 0.14, B + 0.42)
    flat = lambda t: pulse(t, B + 0.10, B + 0.36, 2.15, L)
    pant = lambda t: flat(t) * math.sin(TAU * (t - B) * 3.4)
    rise = lambda t: max(0.0, fill(t))
    a.add("sac", "scale", lambda t: tuple(v * fill(t) * (1.0 if fill(t) > 0 else 0.5) + 0.05 * pant(t) +
                                          0.025 * shake(t) for v in SAC_FULL))
    a.add("body", "pos", lambda t: (0.12 * shake(t), 3.0 * rise(t) - 1.1 * flat(t) + 0.25 * pant(t), 1.2 * rise(t)))
    a.add("body", "rot", lambda t: (11.0 * rise(t) - 5.0 * boom(t) - 3.0 * flat(t) + 0.5 * shake(t), 0, 0))
    a.add("body", "scale", lambda t: (0.05 * rise(t) + 0.05 * flat(t), 0.03 * rise(t) - 0.08 * flat(t) +
                                      0.025 * pant(t), 0))
    a.add("pelvis", "rot", lambda t: (-9.0 * rise(t) + 3.0 * flat(t), 0, 0))
    a.add("head", "rot", lambda t: (5.0 * rise(t) + 22.0 * boom(t) - 6.0 * flat(t) + 0.8 * shake(t), 0, 0))
    a.add("jaw", "rot", lambda t: (-19.0 * boom(t) - 5.0 * flat(t) * (0.6 + 0.4 * pant(t)), 0, 0))
    squint = lambda t: max(0.55 * pulse(t, p3, p3 + 0.2, B - 0.08, B), 0.8 * pulse(t, B + 0.2, B + 0.4, 2.0, 2.3))
    blink(a, "r", squint)
    blink(a, "l", squint)
    reeds(a, lambda t: (6.0 * rise(t) - 24.0 * boom(t) + 3.0 * shake(t), 8.0 * shake(t)))

    def feet(t, front, sg):
        # os braços se abrem para escorar o balão
        k = rise(t) + 0.6 * flat(t)
        return np.array([sg * (1.3 if front else 0.4) * k, 0.65 * boom(t) if front else 0.0, -0.4 * k if front else 0.0]), 0.0
    plant_feet(a, feet)


def tongue(m):
    """Chicote: a cabeça recua e o topo dela levanta devagar, mostrando o rosa; a língua dispara reta, bate e
    volta; ele engole piscando. A boca abre por cima: a mandíbula fica no lugar, apoiada no papo."""
    L = TONGUE_LEN
    a = m.anim("tongue", L)
    back = track({0.0: 0.0, TONGUE_OPEN: 0.3, TONGUE_SHOOT - 0.04: 1.0, TONGUE_HIT: -0.9, TONGUE_BACK: -0.2,
                  1.05: 0.2, L: 0.0})
    gape = track({0.0: 0.0, TONGUE_OPEN: 0.12, TONGUE_SHOOT - 0.06: 0.8, TONGUE_SHOOT + 0.03: 1.0,
                  TONGUE_BACK - 0.04: 0.85, TONGUE_BACK + 0.05: 0.0, L: 0.0})
    out = track({0.0: 0.0, TONGUE_SHOOT: 0.0, TONGUE_HIT: 1.0, TONGUE_HIT + 0.05: 0.97, TONGUE_BACK: 0.0, L: 0.0})
    swallow = lambda t: pulse(t, TONGUE_BACK + 0.05, TONGUE_BACK + 0.17, 1.10, 1.24)
    a.add("body", "pos", lambda t: (0, -0.5 * max(0.0, back(t)), 1.6 * back(t)))
    a.add("body", "rot", lambda t: (4.0 * back(t), 0, 0))
    a.add("pelvis", "rot", lambda t: (-3.0 * back(t), 0, 0))
    a.add("head", "rot", lambda t: (26.0 * gape(t) - 5.0 * swallow(t), 0, 0))
    a.add("jaw", "rot", lambda t: (-25.0 * gape(t), 0, 0))
    a.add("sac", "scale", lambda t: (0.10 * swallow(t), -0.12 * max(0.0, back(t)) + 0.18 * swallow(t), 0))
    # a haste estica para a frente e a ponta viaja junto, no mesmo rumo (levemente para cima)
    stem_len = 5.0
    aim_rx = lambda t: (7.0 - 1.0 * gape(t)) * min(1.0, out(t) * 4)
    length = lambda t: stem_len + (TONGUE_REACH - stem_len) * out(t)
    a.add("tongue", "rot", lambda t: (aim_rx(t), 0, 0))
    a.add("tongue", "scale", lambda t: (0.05 * out(t), 0.45 * out(t), length(t) / stem_len - 1.0))
    a.add("tongue_tip", "rot", lambda t: (aim_rx(t), 0, 0))

    def tip_pos(t):
        ang = math.radians(aim_rx(t))
        ln = length(t)
        return 0, math.sin(ang) * ln, -math.cos(ang) * ln + stem_len
    a.add("tongue_tip", "pos", tip_pos)
    a.add("tongue_tip", "scale", lambda t: (0.6 * out(t), 2.0 * out(t), 0.8 * out(t)))
    squint = lambda t: max(0.35 * pulse(t, TONGUE_OPEN, 0.35, TONGUE_SHOOT - 0.05, TONGUE_SHOOT), swallow(t))
    blink(a, "r", squint)
    blink(a, "l", squint)
    reeds(a, lambda t: (-9.0 * back(t), 0.0))
    plant_feet(a)


def hurt(m):
    L = 0.5
    a = m.anim("hurt", L)
    k = lambda t: pulse(t, 0.0, 0.08, 0.14, L)
    a.add("body", "pos", lambda t: (-0.8 * k(t), -0.9 * k(t), 1.4 * k(t)))
    a.add("body", "rot", lambda t: (3 * k(t), 6 * k(t), 7 * k(t)))
    a.add("body", "scale", lambda t: (0.05 * k(t), -0.08 * k(t), 0))
    a.add("head", "rot", lambda t: (-9 * k(t), -7 * k(t), -8 * k(t)))
    a.add("sac", "scale", lambda t: (-0.12 * k(t), -0.22 * k(t), -0.08 * k(t)))
    blink(a, "r", k)
    blink(a, "l", k)
    reeds(a, lambda t: (-14 * k(t), 12 * k(t)))
    plant_feet(a)


def animate(m):
    idle(m)
    walk(m)
    run(m)
    croak(m)
    tongue(m)
    hurt(m)


# =================================================================================== comportamento
def mob_json(ident):
    def snd(name, volume=1.0, pitch=1.0, jitter=0.08):
        return {"sound": f"minecraft:{name}", "volume": volume, "pitch": pitch, "pitch_jitter": jitter}

    def own(name, volume=1.0, jitter=0.03):
        return {"sound": f"oldstories:fx.mob_bog_toad_{name}", "volume": volume, "pitch": 1.0, "pitch_jitter": jitter}

    def puff(kind, count, offset, spread, speed=0.05, **kw):
        return dict(particle={"type": f"minecraft:{kind}"}, count=count, offset=offset, spread=spread, speed=speed, **kw)

    return {
        "name": MOB_NAME,
        "level": 2,
        "behavior": "melee",
        "scale": 1.0,
        "texture": f"oldstories:textures/entity/{ident}.png",
        "size": "small", "health": 50,
        "damage": 6,
        "defense": 1,
        "speed": 0.23,
        # hostil de visão curta: dá para contornar o brejo
        "follow_range": 9,
        "xp": 22,
        "coins_min": 0,
        "coins_max": 0,
        "drops": [{"item": "minecraft:slime_ball", "chance": 0.5, "min": 1, "max": 2}],
        "sounds": {
            "ambient": own("ambient", 0.6, 0.05),
            "ambient_interval_ticks": 140,
            "hurt": own("hurt", 0.9, 0.04),
            "death": own("death", 0.9, 0.02),
        },
        "abilities": [
            {"type": "ground_slam", "cooldown_seconds": 7, "windup_ticks": tick(CROAK_BURST), "anim": "croak",
             "anim_ticks": tick(CROAK_LEN), "radius": 3.0, "damage": 9, "knockback": 1.3, "trigger_range": 2.8,
             "edge_color": [0.36, 0.50, 0.12], "fill_color": [0.93, 0.85, 0.55],
             "sound": own("croak_warn", 1.4, 0.01),
             "hit_sound": own("croak_burst", 1.8, 0.02),
             "hit_sounds": [own("slam_mud", 1.2, 0.03), own("slam_spray", 0.8, 0.04)],
             "hit_particles": [
                 puff("splash", 90, [0, 0.2, 0], [0.1, 0.1, 0.1], 0.1, shape="ring", radius=2.8, anchor="ground"),
                 puff("item_slime", 40, [0, 0.3, 0], [1.4, 0.2, 1.4], 0.1),
                 puff("bubble_pop", 30, [0, 0.5, 0.5], [0.7, 0.4, 0.7], 0.12),
                 puff("poof", 16, [0, 0.4, 0.4], [0.9, 0.2, 0.9], 0.08),
             ]},
        ],
        "model": {
            "geo": f"oldstories:{ident}",
            "width": 1.1,
            "height": 0.8,
            "hurt_ticks": 10,
            "family": "bog_toad",
            "texture_variants": [f"oldstories:textures/entity/{ident}_{s}.png" for s, _ in VARIANTS],
            "attacks": [
                # mira rápido e trava a direção 6 ticks antes do impacto (lock_ticks): um passo para o lado depois disso escapa. Vale também colado,
                # senão quem cola no sapo enquanto o estouro recarrega nunca é atacado
                {"anim": "tongue", "weight": 1, "min_range": 0.0, "max_range": 3.5,
                 "length_ticks": tick(TONGUE_LEN), "cooldown_ticks": 40, "turn_speed": 25,
                 "sound": own("tongue_warn", 1.0, 0.03),
                 "effects": [puff("item_slime", 4, [0, 0.45, 0.65], [0.1, 0.05, 0.1], 0.02, tick=tick(TONGUE_OPEN))],
                 "hits": [{"tick": tick(TONGUE_HIT), "damage": 1.0, "reach": 2.75, "arc": 30, "knockback": 0.1,
                           "lock_ticks": 6, "reach_up": 1.25,
                           "sound": own("tongue_hit", 1.2, 0.03),
                           "particles": [puff("item_slime", 8, [0, 0.6, 0], [0.2, 0.2, 0.2], 0.05,
                                              anchor="target")]}]},
            ],
        },
    }


# =================================================================================== montagem
def build(ident="bog_toad"):
    m = Model(ident, texture=256, nature="bestial", k=2, color="free", body="quadruped",
              waive={"head_contrast": "o contraste do corpo vem do papo (osso do corpo), que é o ponto focal; a "
                                      "cabeça tem olhos, lábio, narinas, cristas e a máscara, conferidos no 04_head",
                     "focal_point": "o foco é o papo creme, a parte mais clara do bicho, com os olhos âmbar logo "
                                    "acima; sem brilho (ficha); conferido no 01_contact e no 04_head"})
    ramps(m)
    geometry(m)
    paint(m)
    m.tex_variants = [(suffix, use_variant(table)) for suffix, table in VARIANTS]
    m.tex_base_setup = use_variant({})
    m.mob_json = mob_json(ident)
    animate(m)
    m.gait("walk", feet=FEET)
    m.gait("run", feet=FEET)
    m.preview = {"center": (0, 7, -1), "scale": 11.0}
    return m
