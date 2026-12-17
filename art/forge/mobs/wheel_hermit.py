"""Ermitão-roda (`wheel_hermit`): o caranguejo-ermitão da prainha do naufrágio, com uma concha em disco, em pé como
uma roda.

Ficha: art/forge/fichas/wheel_hermit.md. De perfil, uma roda grande com um caranguejo agarrado embaixo, na frente; de
frente, um disco estreito e alto sobre patas abertas e duas pinças desiguais. Ponto focal: os olhos em haste contra o
nácar claro da boca da concha.

Fase 3 (forma): geometria e pintura. Animações e comportamento entram neste mesmo arquivo na fase 4.

Convenções: +Y para cima, o mob olha para −Z, +X é a direita dele (a pinça grande). Tudo em meio pixel (k=2), chão em y=0.

A concha é uma espiral plana descrita por fórmula (`r_out`, `r_in`, `half_w` em função de `th`, graus de enrolamento
contados da boca para dentro). Cada gomo é uma caixa girada em torno do eixo da concha (X, no ponto HUB), e a pintura
refaz a mesma conta em cada texel (`spiral`), então faixas e costelas seguem as voltas.
"""
import math

import numpy as np

from forge.core import (Model, Paint, edge_ao, face_shade, grain, fbm3, noise3, worley3, cell_rand, smoothstep,
                        mix, shade, tint, lab_of, to_rgb, rot3)

MOB_NAME = "Ermitão-roda"
RENDER_MUL = 0.92              # autorado com ~17 px de altura -> ~1 bloco no jogo
SIDE = {"r": 1, "l": -1}

# ======================================================================================== a espiral
HUB = (0.0, 8.5, 2.5)          # centro da roda (pivô do osso `shell`)
PHI_MOUTH = 62.0               # ângulo da boca: 0 = frente, 90 = embaixo, 180 = trás, 270 = em cima
STEP_OUT, N_OUT = 24.0, 15     # volta de fora
STEP_IN, N_IN = 36.0, 11       # voltas de dentro


def r_out(th):
    """Raio externo do tubo a `th` graus da boca. Cai devagar na primeira meia-volta: a roda fica redonda."""
    th = np.asarray(th, float)
    outer = 7.75 - 3.25 * np.clip(th / 360.0, 0, 1) ** 1.6
    inner = 4.5 * np.exp(-0.95 * np.maximum(th - 360.0, 0) / 360.0)
    return np.where(th <= 360.0, outer, inner)


def r_in(th):
    return np.maximum(r_out(np.asarray(th, float) + 360.0) - 0.4, 0.0)


def half_w(th):
    """Meia largura do tubo: as voltas de dentro são mais finas, então o lado do disco afunda em degraus."""
    th = np.asarray(th, float)
    return np.where(th <= 360.0, 3.5 - 1.1 * th / 360.0, 2.0 - 0.75 * (th - 360.0) / 360.0)


def spiral(wy, wz):
    """Texel (mundo, repouso) -> (th, u, r): enrolamento, posição no tubo (0 dentro, 1 fora) e raio."""
    dy, dz = wy - HUB[1], wz - HUB[2]
    r = np.hypot(dy, dz)
    phi = np.degrees(np.arctan2(-dy, -dz)) % 360.0
    th = (phi - PHI_MOUTH) % 360.0
    for _ in range(2):                                   # dentro da borda interna desta volta: é a volta seguinte
        th = np.where(r < r_in(th) + 0.2, th + 360.0, th)
    ro, ri = r_out(th), r_in(th)
    return th, np.clip((r - ri) / np.maximum(ro - ri, 0.3), 0, 1), r


# ======================================================================================== ajudantes
def half(v):
    return max(0.5, round(v * 2) / 2)


def mx(a, b, sg):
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
    return rot3((math.degrees(math.asin(max(-1.0, min(1.0, -d[2])))), 0, math.degrees(math.atan2(d[0], -d[1]))))


def limb(m, names, parent, joints):
    """Cadeia de ossos em 3D pelas juntas no repouso: um osso por trecho, montado reto em −Y e girado até a junta
    seguinte. -> [(osso, pivô no layout, comprimento)]. A ponta do último é (pivô − comprimento em Y)."""
    pts = [np.asarray(j, float) for j in joints]
    out, piv, Rp, par = [], pts[0].copy(), np.eye(3), parent
    for i, name in enumerate(names):
        d = pts[i + 1] - pts[i]
        Rw = aim(d)
        ln = float(np.linalg.norm(d))
        m.bone(name, par, tuple(np.round(piv, 4)), euler_zyx(Rp.T @ Rw))
        out.append((name, tuple(piv), ln))
        Rp, par = Rw, name
        piv = piv - np.array([0.0, ln, 0.0])
    return out


def snap_boxes(m):
    """Tamanhos em múltiplos de meio pixel, arredondados em torno do centro da caixa."""
    raw = m.box

    def box(bone, name, frm, to, paint=None, **kw):
        f2, t2 = [], []
        for f, t in zip(frm, to):
            s = 0.0 if abs(t - f) < 1e-6 else max(0.5, round((t - f) * 2 + 1e-6) / 2)
            c = (f + t) / 2
            f2.append(round(c - s / 2, 4))
            t2.append(round(c - s / 2, 4) + s)
        return raw(bone, name, tuple(f2), tuple(t2), paint, **kw)
    m.box = box


def arc(m, bone, name, phi, r0, r1, x0, x1, s0, s1, mat, **kw):
    """Caixa do disco: raio r0..r1, largura x0..x1, s0..s1 ao longo da volta (− = para a boca), no ângulo phi."""
    return m.box(bone, name, (x0, HUB[1] - r1, HUB[2] + s0), (x1, HUB[1] - r0, HUB[2] + s1), mat,
                 pivot=HUB, rot=(round(90.0 - phi, 3), 0, 0), **kw)


# ======================================================================================== geometria
def geometry(m):
    snap_boxes(m)
    m.bone("root", None, (0, 0, 0))
    # gira a concha E o bicho fechado dentro dela (a rolada); a marcha balança só o `shell`
    m.bone("wheel", "root", HUB)
    shell(m)
    trinkets(m)
    crab(m)
    claws(m)
    legs(m)
    m.preview = {"center": (0, 7.5, -0.5), "scale": 8.0, "view": (55, 14)}


# Gomos vizinhos têm a mesma largura e se sobrepõem perto do eixo: no mesmo plano lateral eles piscariam, e o separador
# do build os incharia até 1,3 px (o contorno da roda serrilha). Cada gomo anda um fio de lado. As
# meias larguras caem de 0,25 em 0,25 px e o ciclo é de um terço disso: vizinhos nunca dividem plano, em nenhuma largura.
STAGGER = (-0.25 / 3, 0.0, 0.25 / 3)


def shell(m):
    m.bone("shell", "wheel", HUB)
    for i in range(N_OUT):
        th = (i + 0.5) * STEP_OUT
        phi = PHI_MOUTH + th
        rib = i % 2 == 0                                   # costela saliente, gomo fundo, costela...
        ro, ri = float(r_out(th)) - (0.0 if rib else 0.3), float(r_in(th))
        w = half(2 * float(half_w(th)))
        ln = half(2 * ro * math.tan(math.radians(STEP_OUT / 2)) + (0.0 if rib else 0.5))
        dx = STAGGER[i % 3]
        # seção arredondada: um miolo alto e estreito e um flanco baixo e largo
        arc(m, "shell", f"whorl{i}", phi, ri + 0.75, ro, dx - w / 2 + 1.0, dx + w / 2 - 1.0, -ln / 2, ln / 2, "shell")
        arc(m, "shell", f"flank{i}", phi, ri - 0.1, float(r_out(th)) - 0.9, dx - w / 2, dx + w / 2,
            -ln / 2 + 0.07, ln / 2 + 0.07, "shell")
    for i in range(N_IN):
        th = 360.0 + (i + 0.5) * STEP_IN
        rib = i % 2 == 0
        ro = float(r_out(th)) - (0.0 if rib else 0.2)
        w = half(2 * float(half_w(th)))
        dx = STAGGER[i % 3]
        ln = half(2 * ro * math.tan(math.radians(STEP_IN / 2)) + 0.25)
        arc(m, "shell", f"inner{i}", PHI_MOUTH + th, max(0.0, float(r_in(th)) - 0.15), ro, dx - w / 2, dx + w / 2,
            -ln / 2, ln / 2, "shell")
    # o botão do meio, onde a concha começou
    m.box("shell", "apex", (-1.5, HUB[1] - 0.75, HUB[2] - 0.75), (1.5, HUB[1] + 0.75, HUB[2] + 0.75), "shell",
          pivot=HUB, rot=(20, 0, 0))

    # a boca: uma trombeta de nácar. O lábio abre em dois degraus, mais largo que o corpo, para o claro aparecer em
    # volta do caranguejo de frente e de 3/4.
    P = PHI_MOUTH
    arc(m, "shell", "mouth_back", P, 3.0, 7.75, -3.0, 3.0, -0.5, 1.0, "nacre")
    for j, (g, s0, s1) in enumerate(((0.0, -0.75, 0.75), (0.75, -1.75, -0.5))):     # garganta, aba
        arc(m, "shell", f"lip{j}_low", P, 7.15 + g * 0.6, 7.9 + g * 0.6, -3.0 - g, 3.0 + g, s0 - 0.08, s1 - 0.08, "lip")
        arc(m, "shell", f"lip{j}_top", P, 2.6 - g, 3.35 - g, -2.5 - g, 2.5 + g, s0 + 0.06, s1 + 0.06, "lip")
        for s, sg in SIDE.items():
            x0, x1 = mx(3.25 + g, 4.0 + g, sg)
            arc(m, "shell", f"lip{j}_side_{s}", P, 3.25 - g, 6.75 + g * 0.7, x0, x1, s0, s1, "lip")
            x0, x1 = mx(2.5 + g, 3.5 + g, sg)
            arc(m, "shell", f"lip{j}_ct_{s}", P, 2.9 - g, 3.9 - g, x0 + sg * 0.17, x1 + sg * 0.17, s0 + 0.2, s1 + 0.2, "lip")
            arc(m, "shell", f"lip{j}_cb_{s}", P, 6.5 + g * 0.6, 7.5 + g * 0.6, x0 + sg * 0.12, x1 + sg * 0.12, s0 + 0.12, s1 + 0.12, "lip")


def flank_x(phi):
    """Meia largura REAL (arredondada) do flanco no ângulo phi da volta de fora: onde os enfeites encostam."""
    i = int(((phi - PHI_MOUTH) % 360.0) // STEP_OUT)
    return half(2 * float(half_w((i + 0.5) * STEP_OUT))) / 2


def trinkets(m):
    """Enfeites do naufrágio. A geometria existe sempre; cada textura mostra os seus e apaga os outros (alpha 0)."""
    # corda: duas voltas tortas em torno do tubo, atrás, e um nó de lado com a moeda furada pendurada
    m.bone("trinket_rope", "shell", HUB)
    for j, (phi, tw) in enumerate(((206.0, 0.0), (217.0, 0.35))):
        th = phi - PHI_MOUTH
        ro, ri, hw = float(r_out(th)), float(r_in(th)), flank_x(phi)
        arc(m, "trinket_rope", f"rope{j}_top", phi, ro - 0.1, ro + 0.4, -hw + 0.6, hw - 0.6, -0.5, 0.0, "rope")
        for s, sg in SIDE.items():
            x0, x1 = mx(hw - 0.65 + 0.07 * j, hw - 0.15 + 0.07 * j, sg)
            arc(m, "trinket_rope", f"rope{j}_shoulder_{s}", phi, ro - 0.85, ro + 0.15, x0, x1, -0.42 + tw, tw + 0.08, "rope")
            x0, x1 = mx(hw - 0.17 + 0.08 * j, hw + 0.33 + 0.08 * j, sg)
            arc(m, "trinket_rope", f"rope{j}_side_{s}", phi, ri + 0.5, ro - 0.5, x0, x1, -0.5 - tw, -tw, "rope")
    kz, ky = _at(212.0, 4.9)
    m.box("trinket_rope", "knot", (2.75, ky - 0.75, kz - 0.75), (4.25, ky + 0.75, kz + 0.75), "rope",
          pivot=(3.5, ky, kz), rot=(30, 0, 0))
    m.bone("trinket_coin", "trinket_rope", (4.0, ky - 0.25, kz))
    m.box("trinket_coin", "coin_cord", (3.75, ky - 2.25, kz - 0.25), (4.25, ky - 0.25, kz + 0.25), "rope")
    m.box("trinket_coin", "coin_tall", (3.75, ky - 5.0, kz - 1.0), (4.25, ky - 2.0, kz + 1.0), "coin")
    m.box("trinket_coin", "coin_wide", (3.8, ky - 4.5, kz - 1.5), (4.3, ky - 2.5, kz + 1.5), "coin")
    m.hang("trinket_coin")

    # caco de garrafa verde, encravado no alto: gargalo quebrado e uma lasca
    m.bone("trinket_glass", "shell", HUB)
    gz, gy = _at(262.0, 6.0)
    g = dict(pivot=(0, gy, gz), rot=(-24, 0, 16))
    m.box("trinket_glass", "glass_neck", (-1.0, gy - 0.5, gz - 1.0), (1.0, gy + 2.5, gz + 1.0), "glass", **g)
    m.box("trinket_glass", "glass_ring", (-1.25, gy + 1.25, gz - 1.25), (1.25, gy + 1.75, gz + 1.25), "glass", **g)
    m.box("trinket_glass", "glass_tooth", (-1.0, gy + 2.5, gz - 1.0), (0.0, gy + 4.0, gz - 0.5), "glass", **g)
    m.box("trinket_glass", "glass_tooth2", (0.5, gy + 2.5, gz - 0.5), (1.0, gy + 3.5, gz + 0.5), "glass", **g)
    hz, hy = _at(232.0, 6.2)
    m.box("trinket_glass", "glass_shard", (1.0, hy - 0.5, hz - 0.25), (2.0, hy + 2.0, hz + 0.25), "glass",
          pivot=(1.5, hy, hz), rot=(-52, 0, -26))

    # cracas: cones baixos em dois degraus, em grupos desiguais
    m.bone("trinket_barnacles", "shell", HUB)
    for j, (phi, r, side, w) in enumerate(((150, 5.4, 1, 2.0), (163, 4.4, 1, 1.5), (139, 4.3, 1, 1.0), (238, 4.8, 1, 1.5),
                                           (128, 5.2, -1, 1.5), (176, 5.0, -1, 2.0), (188, 4.0, -1, 1.0),
                                           (300, 4.3, -1, 1.5))):
        cz, cy = _at(phi, r)
        hw = flank_x(phi)
        h = w / 2
        x0, x1 = mx(hw - 0.3, hw + 0.2 + 0.07 * (j % 3), side)
        m.box("trinket_barnacles", f"barn{j}_base", (x0, cy - h, cz - h), (x1, cy + h, cz + h), "barnacle",
              pivot=(0, cy, cz), rot=(phi * 1.7 % 45, 0, 0))
        x0, x1 = mx(hw + 0.1, hw + 0.6 + 0.07 * (j % 3), side)
        h = max(0.5, w - 0.5) / 2
        m.box("trinket_barnacles", f"barn{j}_top", (x0, cy - h, cz - h), (x1, cy + h, cz + h), "barnacle_top",
              pivot=(0, cy, cz), rot=(phi * 1.7 % 45, 0, 0))
    for j, (phi, x, w) in enumerate(((196, 0.6, 1.5), (204, -0.7, 1.0), (256, 0.2, 1.0))):
        ro = float(r_out(phi - PHI_MOUTH))
        arc(m, "trinket_barnacles", f"barnr{j}_base", phi, ro - 0.3, ro + 0.45, x - w / 2, x + w / 2, -w / 2, w / 2,
            "barnacle")
        h = max(0.5, w - 0.5) / 2
        arc(m, "trinket_barnacles", f"barnr{j}_top", phi, ro + 0.4, ro + 0.9, x - h, x + h, -h, h, "barnacle_top")

    # rede rasgada jogada por cima, com uma boia de cortiça que balança do lado esquerdo
    m.bone("trinket_net", "shell", HUB)
    for j, phi in enumerate((222.0, 246.0, 270.0)):
        th = phi - PHI_MOUTH
        ro, hw = float(r_out(th)), flank_x(phi)
        arc(m, "trinket_net", f"net{j}_top", phi, ro + 0.2 + 0.07 * j, ro + 0.2 + 0.07 * j, -hw, hw, -1.5, 1.5, "net")
        for s, sg in SIDE.items():
            x = sg * (hw + 0.2 + 0.09 * j)
            arc(m, "trinket_net", f"net{j}_side_{s}", phi, ro - (3.5 if sg < 0 else 2.5), ro + 0.2, x, x, -1.5, 1.5, "net")
    nz, ny = _at(236.0, 4.2)
    nx = -(flank_x(236.0) + 0.2)
    m.bone("trinket_float", "trinket_net", (nx - 0.5, ny, nz))
    m.box("trinket_float", "float_cord", (nx - 0.75, ny - 1.5, nz - 0.25), (nx - 0.25, ny, nz + 0.25), "rope_net")
    m.box("trinket_float", "float_cork", (nx - 1.5, ny - 4.0, nz - 1.0), (nx, ny - 1.5, nz + 1.0), "cork")
    m.box("trinket_float", "float_band", (nx - 1.6, ny - 3.0, nz - 1.1), (nx + 0.1, ny - 2.5, nz + 1.1), "rope_net")
    m.hang("trinket_float")


def _at(phi, r):
    """Ponto do disco -> (z, y) no mundo."""
    a = math.radians(phi)
    return HUB[2] - r * math.cos(a), HUB[1] - r * math.sin(a)


def crab(m):
    B = m.box
    # o corpo sai da boca da concha; o pivô lá dentro deixa recolher inteiro
    m.bone("body", "wheel", (0, 3.25, 1.0))
    B("body", "waist", (-2.25, 1.5, -1.0), (2.25, 4.25, 2.0), "soft")
    B("body", "carapace", (-2.5, 1.75, -4.5), (2.5, 4.5, -0.75), "crab")
    B("body", "carapace_top", (-1.75, 4.5, -4.25), (1.75, 5.0, -1.0), "crab")
    B("body", "carapace_back", (-2.0, 4.0, -1.5), (2.0, 4.75, 0.0), "crab")
    B("body", "sternum", (-1.5, 1.25, -4.0), (1.5, 1.75, -0.5), "belly")
    for s, sg in SIDE.items():
        x0, x1 = mx(2.5, 3.25, sg)
        B("body", f"gill_{s}", (x0, 2.0, -4.0), (x1, 4.0, -0.5), "crab")
        x0, x1 = mx(1.5, 2.5, sg)
        B("body", f"shoulder_{s}", (x0, 4.25, -3.75), (x1, 4.75, -1.5), "crab", pivot=(sg * 2.0, 4.5, -2.5),
          rot=(0, 0, -sg * 16))

    # ---- a cara
    m.bone("head", "body", (0, 3.25, -4.0))
    B("head", "shield", (-2.25, 2.25, -5.75), (2.25, 4.75, -4.0), "crab")
    B("head", "shield_top", (-1.5, 4.75, -5.5), (1.5, 5.25, -3.75), "crab")
    B("head", "face", (-1.75, 1.75, -6.25), (1.75, 4.0, -5.5), "face")
    B("head", "rostrum", (-0.5, 4.5, -6.75), (0.5, 5.0, -5.0), "spine", pivot=(0, 4.75, -5.0), rot=(10, 0, 0))
    B("head", "rostrum_tip", (-0.25, 4.5, -7.75), (0.25, 5.0, -6.75), "spine", pivot=(0, 4.75, -5.0), rot=(10, 0, 0))
    for s, sg in SIDE.items():
        for j, (x, y, z, ln, yaw) in enumerate(((1.9, 4.5, -5.5, 1.5, 14), (2.35, 3.75, -5.0, 1.5, 34))):
            x0, x1 = sg * x - 0.25, sg * x + 0.25
            B("head", f"spine{j}_{s}", (x0, y - 0.25, z - ln), (x1, y + 0.25, z), "spine", pivot=(sg * x, y, z),
              rot=(12, -sg * yaw, 0))
        # olho em haste: escama da base, haste fina em dois trechos, anel da pálpebra e a bolinha escura
        st = m.bone(f"stalk_{s}", "head", (sg * 1.0, 4.5, -5.5), (-14, 0, -sg * 27))
        px = sg * 1.0
        B(st, f"stalk_scale_{s}", (px - 0.75, 4.25, -6.25), (px + 0.75, 4.75, -4.75), "crab")
        B(st, f"stalk_low_{s}", (px - 0.5, 5.25, -6.0), (px + 0.5, 7.25, -5.0), "stalk")
        B(st, f"stalk_high_{s}", (px - 0.25, 7.25, -5.75), (px + 0.25, 10.25, -5.25), "stalk")
        ey = m.bone(f"eye_{s}", st, (px, 10.0, -5.5), (14, 0, sg * 17))
        B(ey, f"eye_ring_{s}", (px - 0.5, 9.75, -6.0), (px + 0.5, 10.25, -5.0), "stalk_ring")
        B(ey, f"eye_core_{s}", (px - 0.5, 10.25, -6.0), (px + 0.5, 12.25, -5.0), "eye_cap")
        B(ey, f"eye_ball_{s}", (px - 0.75, 10.75, -6.25), (px + 0.75, 11.75, -4.75), "eye")
        # antena longa: pedúnculo em dois blocos e o fio em quatro gomos, abrindo e caindo para trás
        B("head", f"ant_base_{s}", (sg * 2.0 - 0.5, 3.0, -6.75), (sg * 2.0 + 0.5, 4.0, -5.5), "crab",
          pivot=(sg * 2.0, 3.5, -5.5), rot=(8, -sg * 24, 0))
        names = m.taper_chain("head", f"ant_{s}", (sg * 2.4, 3.9, -6.6), (sg * 0.62, 0.72, -0.62), [3.0, 3.5, 3.5, 3.0],
                              0.5, 0.5, bend=(13, 0, -sg * 9), paint="antenna")
        assert len(names) == 4
        # antênula curta em forquilha, entre os olhos
        an = m.bone(f"antule_{s}", "head", (sg * 0.4, 4.25, -6.25), (-16, 0, -sg * 5))
        B(an, f"antule_stem_{s}", (sg * 0.5 - 0.25, 4.0, -6.5), (sg * 0.5 + 0.25, 6.0, -6.0), "antenna")
        B(an, f"antule_fork_a_{s}", (sg * 0.5 - 0.25, 6.0, -6.5), (sg * 0.5 + 0.25, 7.5, -6.0), "antenna",
          pivot=(sg * 0.5, 6.0, -6.25), rot=(-26, 0, -sg * 8))
        B(an, f"antule_fork_b_{s}", (sg * 0.5 - 0.25, 6.0, -6.5), (sg * 0.5 + 0.25, 7.0, -6.0), "antenna",
          pivot=(sg * 0.5, 6.0, -6.25), rot=(20, 0, sg * 10))
        # maxilípedes: de cada lado um palpo grosso e um fino, dobrados para dentro na frente da boca
        mo = m.bone(f"mouth_{s}", "head", (sg * 1.0, 3.25, -6.25), (8, 0, -sg * 8))
        x0, x1 = mx(0.75, 1.25, sg)
        B(mo, f"maxil_{s}", (x0, 1.75, -6.75), (x1, 3.5, -6.25), "palp")
        B(mo, f"maxil_tip_{s}", (x0, 0.75, -6.75), (x1, 1.75, -6.25), "bristle", pivot=(sg * 1.0, 1.75, -6.5), rot=(18, 0, -sg * 24))
        x0, x1 = mx(0.1, 0.6, sg)
        B(mo, f"maxil_in_{s}", (x0, 2.0, -6.9), (x1, 3.25, -6.4), "palp", pivot=(sg * 0.35, 3.25, -6.5), rot=(0, 0, -sg * 6))


def claws(m):
    """Pinças montadas retas para a frente (−Z) e abertas pelas rotações de repouso. A direita é a grande."""
    B = m.box
    for s, sg, k in (("r", 1, 1.0), ("l", -1, 0.0)):
        big = s == "r"
        sx, sy, sz = sg * 2.25, 2.75, -3.75
        arm = m.bone(f"arm_{s}", "body", (sx, sy, sz), (6, -sg * (66 if big else 60), 0))
        L1 = 2.5 if big else 2.5
        t = 1.0 if big else 0.75
        B(arm, f"arm_seg_{s}", (sx - t, sy - t, sz - L1), (sx + t, sy + t, sz + 0.5), "crab")
        B(arm, f"arm_ridge_{s}", (sx - 0.25, sy + t, sz - L1 + 0.25), (sx + 0.25, sy + t + 0.5, sz - 0.5), "spine")
        wz = sz - L1
        wr = m.bone(f"wrist_{s}", arm, (sx, sy, wz), (-4, sg * (46 if big else 42), 0))
        L2 = 1.5 if big else 1.5
        t = 1.5 if big else 1.0
        B(wr, f"wrist_seg_{s}", (sx - t, sy - t + 0.25, wz - L2), (sx + t, sy + t, wz + 0.5), "claw")
        for j, (dx, dz) in enumerate(((-0.75, -1.25), (0.5, -0.5), (0.25, -1.75)) if big else ((0.0, -0.75),)):
            B(wr, f"wrist_tub{j}_{s}", (sx + dx - 0.25, sy + t, wz + dz - 0.25), (sx + dx + 0.25, sy + t + 0.5, wz + dz + 0.25),
              "spine")
        pz = wz - L2
        pa = m.bone(f"palm_{s}", wr, (sx, sy, pz), (-4, sg * (36 if big else 34), 0))
        if big:
            B(pa, "palm_heel_r", (sx - 1.5, sy - 1.5, pz - 1.5), (sx + 1.5, sy + 1.5, pz + 0.25), "claw")
            B(pa, "palm_core_r", (sx - 1.75, sy - 1.75, pz - 3.5), (sx + 1.75, sy + 1.75, pz - 0.75), "claw")
            B(pa, "palm_tall_r", (sx - 1.25, sy - 2.25, pz - 3.25), (sx + 1.25, sy + 2.25, pz - 1.0), "claw")
            B(pa, "palm_out_r", (sx - 2.1, sy - 1.0, pz - 3.0), (sx + 2.15, sy + 1.0, pz - 1.25), "claw")
            for j, (dx, dz) in enumerate(((0.75, -1.5), (-0.5, -2.0), (0.5, -2.75), (-1.0, -3.0))):
                B(pa, f"palm_tub{j}_r", (sx + dx - 0.25, sy + 2.0, pz + dz - 0.25), (sx + dx + 0.25, sy + 2.5, pz + dz + 0.25),
                  "spine")
            # dedo fixo (embaixo), com dentes
            B(pa, "fixed_base_r", (sx - 1.15, sy - 2.0, pz - 5.25), (sx + 1.35, sy - 0.5, pz - 3.25), "claw")
            B(pa, "fixed_mid_r", (sx - 0.75, sy - 1.75, pz - 6.5), (sx + 0.75, sy - 0.5, pz - 5.25), "claw")
            B(pa, "fixed_tip_r", (sx - 0.5, sy - 1.25, pz - 7.25), (sx + 0.5, sy - 0.25, pz - 6.5), "claw")
            for j, dz in enumerate((-4.25, -5.25, -6.0)):
                B(pa, f"fixed_tooth{j}_r", (sx - 0.25, sy - 0.5, pz + dz - 0.25), (sx + 0.25, sy + 0.25, pz + dz + 0.25), "tooth")
            # dedo móvel (em cima): repouso entreaberto
            fi = m.bone("finger_r", pa, (sx, sy + 1.0, pz - 3.25), (20, 0, 0))
            B(fi, "finger_base_r", (sx - 1.0, sy + 0.25, pz - 5.25), (sx + 1.0, sy + 2.0, pz - 3.0), "claw")
            B(fi, "finger_mid_r", (sx - 0.75, sy + 0.25, pz - 6.5), (sx + 0.75, sy + 1.5, pz - 5.25), "claw")
            B(fi, "finger_tip_r", (sx - 0.5, sy - 0.25, pz - 7.25), (sx + 0.5, sy + 1.0, pz - 6.5), "claw")
            for j, dz in enumerate((-4.5, -5.75)):
                B(fi, f"finger_tooth{j}_r", (sx - 0.25, sy - 0.25, pz + dz - 0.25), (sx + 0.25, sy + 0.5, pz + dz + 0.25), "tooth")
        else:
            B(pa, "palm_core_l", (sx - 1.0, sy - 1.0, pz - 2.5), (sx + 1.0, sy + 1.0, pz + 0.25), "claw")
            B(pa, "palm_tall_l", (sx - 0.75, sy - 1.25, pz - 2.25), (sx + 0.75, sy + 1.25, pz - 0.25), "claw")
            B(pa, "fixed_base_l", (sx - 0.5, sy - 1.0, pz - 4.0), (sx + 0.5, sy - 0.25, pz - 2.25), "claw")
            B(pa, "fixed_tip_l", (sx - 0.25, sy - 0.75, pz - 5.0), (sx + 0.25, sy - 0.25, pz - 4.0), "claw")
            fi = m.bone("finger_l", pa, (sx, sy + 0.5, pz - 2.25), (18, 0, 0))
            B(fi, "finger_base_l", (sx - 0.5, sy + 0.25, pz - 4.0), (sx + 0.5, sy + 1.0, pz - 2.0), "claw")
            B(fi, "finger_tip_l", (sx - 0.25, sy + 0.0, pz - 5.0), (sx + 0.25, sy + 0.5, pz - 4.0), "claw")
        # cerdas: tufos em carta por baixo da palma e do punho
        hw, dy, z0, z1 = (1.5, 2.0, pz - 3.25, pz) if big else (0.75, 1.0, pz - 2.25, pz)
        x = sx + sg * hw
        m.card(pa, f"bristle_palm_{s}", (x, sy - dy - 1.0, z0), (x, sy - dy + 0.5, z1), "bristle_card")
        m.card(wr, f"bristle_wrist_{s}", (sx - hw, sy - dy - 0.25, pz + 0.75), (sx + hw, sy - dy + 1.25, pz + 0.75),
               "bristle_card")


# juntas das patas do lado direito: quadril, joelho, tornozelo, tarso, ponta no chão
LEGS = {
    "1": [(2.75, 2.5, -3.0), (5.5, 4.75, -4.0), (7.25, 3.5, -4.75), (8.0, 1.75, -5.25), (8.25, 0.0, -6.25)],
    "2": [(2.75, 2.5, -1.25), (5.75, 5.0, -0.5), (7.5, 3.75, 0.5), (8.25, 1.75, 1.5), (8.5, 0.0, 2.75)],
}
LEG_BONES = {}                 # "leg_1r" -> ([ossos], comprimento do último): a fase 4 usa no step_cycle


def legs(m):
    for s, sg in SIDE.items():
        for n, joints in LEGS.items():
            leg = f"leg_{n}{s}"
            names = [leg, f"{leg}_carpus", f"{leg}_shank", f"{leg}_tip"]
            rows = limb(m, names, "body", [(sg * x, y, z) for x, y, z in joints])
            (a, pa, la), (b, pb, lb), (c, pc, lc), (d, pd, ld) = rows
            LEG_BONES[leg] = (names, ld)

            def seg(bone, part, p, hx, hz, y0, y1, mat, **kw):
                m.box(bone, f"{bone}:{part}", (p[0] - hx, p[1] - y1, p[2] - hz), (p[0] + hx, p[1] - y0, p[2] + hz), mat, **kw)
            seg(a, "merus", pa, 0.5, 1.0, -0.25, la + 0.1, "leg")
            seg(a, "merus_mid", pa, 0.75, 0.5, 0.75, la - 0.25, "leg")
            seg(b, "carpus", pb, 0.75, 0.75, -0.5, lb + 0.1, "leg")
            seg(c, "shank", pc, 0.5, 0.5, -0.35, lc + 0.1, "leg")
            seg(c, "spur", pc, 0.25, 0.75, lc * 0.45, lc * 0.45 + 0.5, "spine")
            seg(d, "dactyl", pd, 0.5, 0.5, -0.25, ld * 0.5, "leg_tip", tags=("foot",))
            seg(d, "nail", pd, 0.25, 0.25, ld * 0.5, ld, "leg_tip", tags=("foot",))


# ======================================================================================== poses de base (fase 4)
def _world(m, bone, pose):
    """Matriz (rotação x escala) e posição de mundo do osso com os valores de animação de `pose` ({(osso, canal): vec})."""
    chain = []
    while bone:
        chain.append(bone)
        bone = m.bones[bone].parent
    Rw, t = np.eye(3), np.zeros(3)
    for b in reversed(chain):
        piv = np.asarray(m.bones[b].pivot, float)
        Rl = rot3(np.asarray(m.bones[b].rot, float) + np.asarray(pose.get((b, "rotation"), (0, 0, 0)), float))
        Rl = Rl * np.asarray(pose.get((b, "scale"), (1, 1, 1)), float)
        t = Rw @ (np.asarray(pose.get((b, "position"), (0, 0, 0)), float) + piv - Rl @ piv) + t
        Rw = Rw @ Rl
    return Rw, t


def closed_pose(m):
    """Fechado na concha: o corpo recolhe inteiro, as patas dobram lá dentro e a pinça grande tampa a boca de lado, com
    os dedos para a esquerda. Usada pelo `guard` e pela rolada."""
    tiny = 0.15
    pose = {("body", "position"): (0.0, 1.0, 4.5), ("head", "scale"): (0.45, 0.45, 0.45)}
    for s, sg in SIDE.items():
        for n in LEGS:
            pose[(f"leg_{n}{s}", "scale")] = (tiny,) * 3
        pose[(f"arm_{s}", "scale")] = (tiny,) * 3
        pose[(f"stalk_{s}", "rotation")] = (-50.0, 0.0, sg * 24.0)
        pose[(f"stalk_{s}", "scale")] = (0.3, 0.3, 0.3)
        pose[(f"ant_{s}_1", "rotation")] = (-60.0, 0.0, sg * 30.0)
        pose[(f"ant_{s}_1", "scale")] = (0.3, 0.3, 0.3)
    pose[("palm_r", "scale")] = (1 / tiny,) * 3             # o braço some lá dentro; a palma volta ao tamanho dela
    # a palma: lado de fora (+X dela) virado para onde a boca olha, dedos (−Z dela) para a esquerda do bicho
    a = math.radians(90.0 - PHI_MOUTH)
    face = np.array([0.0, math.sin(a), -math.cos(a)])
    Rt = np.stack([face, np.cross([1.0, 0.0, 0.0], face), [1.0, 0.0, 0.0]], axis=1)
    mz, my = _at(PHI_MOUTH, 5.1)
    goal = np.array([2.75, my, mz]) + 0.1 * face
    Rp, _ = _world(m, "wrist_r", pose)
    rest = np.asarray(m.bones["palm_r"].rot, float)
    pose[("palm_r", "rotation")] = tuple(np.round(np.asarray(euler_zyx((Rp / tiny).T @ Rt)) - rest, 2))
    Rw, t = _world(m, "palm_r", pose)
    now = Rw @ np.asarray(m.bones["palm_r"].pivot, float) + t
    pose[("palm_r", "position")] = tuple(np.round(np.linalg.inv(Rp) @ (goal - now), 3))
    pose[("finger_r", "rotation")] = (-18.0, 0.0, 0.0)
    return pose


def buried_pose(m):
    """Enterrado: só o arco de cima da concha e a ponta dos olhos passam do chão."""
    pose = {("root", "position"): (0.0, -11.0, 0.0)}
    for s, sg in SIDE.items():
        pose[(f"stalk_{s}", "rotation")] = (10.0, 0.0, sg * 8.0)
        pose[(f"ant_{s}_1", "rotation")] = (-50.0, 0.0, 0.0)
    return pose


# ======================================================================================== pintura
COATS = {
    "creme": dict(base=(236, 212, 172), light=(250, 236, 208), band=(150, 88, 50), groove=(104, 66, 46), worn=(250, 244, 226)),
    "coral": dict(base=(220, 158, 136), light=(244, 206, 182), band=(156, 78, 70), groove=(124, 70, 66), worn=(250, 228, 212)),
    "cinza": dict(base=(106, 118, 130), light=(152, 164, 168), band=(62, 68, 86), groove=(48, 54, 68), worn=(176, 184, 182)),
}
# textura -> (concha, enfeites). A principal é a da corda com a moeda; as outras são sorteadas junto com ela.
LOOKS = {
    "corda": ("creme", {"rope"}),
    "creme": ("creme", set()),
    "coral": ("coral", set()),
    "caco": ("coral", {"glass"}),
    "cracas": ("cinza", {"barnacles"}),
    "rede": ("cinza", {"barnacles", "net"}),
}
BASE_LOOK = "corda"
LOOK = {"name": BASE_LOOK}
TRINKET_OF = {"trinket_rope": "rope", "trinket_coin": "rope", "trinket_glass": "glass", "trinket_barnacles": "barnacles",
              "trinket_net": "net", "trinket_float": "net"}


def use_look(name):
    def setup():
        LOOK["name"] = name
    return setup


CRAB, CRAB_DARK, CRAB_LIGHT = (208, 120, 90), (134, 64, 56), (244, 192, 152)
CLAW_TIP = (50, 32, 36)
NACRE, NACRE_PINK, NACRE_COLD = (250, 228, 216), (236, 182, 172), (204, 216, 236)


def _shape(c, strength=0.12):
    return 1.4 * edge_ao(c, strength / 1.4, 0.8) + face_shade(c, 0.05, -0.16)


def paint(m):
    fm = m.face_material
    L = lab_of

    def coat(key):
        return L(COATS[COATS_NOW()][key])

    def COATS_NOW():
        return LOOKS[LOOK["name"]][0]

    def trinket(name):
        """Material de enfeite: transparente nas texturas que não têm o enfeite do osso."""
        def deco(fn):
            @fm(name)
            def _(c):
                if TRINKET_OF[c["cube"].bone] not in LOOKS[LOOK["name"]][1]:
                    return Paint(rgb=np.zeros((c["h"], c["w"], 3)), alpha=np.zeros((c["h"], c["w"]), bool))
                return fn(c)
            return fn
        return deco

    # ------------------------------------------------------------------ concha
    @fm("shell")
    def _(c):
        wx, wy, wz = c["wx"], c["wy"], c["wz"]
        th, u, r = spiral(wy, wz)
        side = abs(float(c["n"][0])) > 0.5
        ny, nz = float(c["n"][1]), float(c["n"][2])
        outward = (ny * (wy - HUB[1]) + nz * (wz - HUB[2])) / np.maximum(r, 0.3)
        if not side and float(np.mean(outward)) < 0.55:
            # parede interna de um degrau (olha para o eixo ou para o gomo vizinho): sombra do sulco, nunca filete claro
            return Paint(rgb=to_rgb(shade(np.broadcast_to(mix(coat("groove"), coat("band"), 0.25), wy.shape + (3,)), grain(c, 5, 0.03))))
        n = fbm3(wx, wy, wz, 0.5, 3, seed=3)
        col = mix(coat("base"), coat("light"), 0.45 * n + (0.35 if side else 0.15))
        # UMA faixa larga que segue o tubo da boca ao umbigo: é ela que faz o olho ler a espiral. No dorso da roda a
        # faixa vira duas listras e um fio no meio.
        j = 0.07 * (noise3(wx, wy, wz, 0.8, seed=5) - 0.5)
        if side:
            f = u + j
            bands = smoothstep(0.17, 0.11, np.abs(f - 0.60))
            col = mix(col, coat("light"), 0.45 * smoothstep(0.80, 0.95, u))
        else:
            f = np.abs(wx) / np.maximum(half_w(th), 0.5) + j
            bands = np.maximum(smoothstep(0.17, 0.10, np.abs(f - 0.58)), 0.6 * smoothstep(0.12, 0.05, f))
        fade = 0.72 + 0.28 * smoothstep(0.35, 0.6, noise3(th / 30.0, wx * 0.2, u * 0.4, 1.0, seed=8))
        col = mix(col, coat("band"), 0.90 * bands * fade)
        # costelas: onda suave pela volta, com o vão estreito e escuro a cada gomo
        ribs = np.cos(np.radians(th) * (360.0 / STEP_OUT))
        col = shade(col, 0.03 * ribs - (0.07 if side else 0.14) * smoothstep(-0.86, -0.97, ribs))
        if side:                                           # sulco entre uma volta e a outra, e o umbigo mais fundo
            col = mix(col, coat("groove"), 0.90 * smoothstep(0.20, 0.08, u))
            col = shade(col, -0.14 * smoothstep(3.5, 1.0, r))
        # gasta e esbranquiçada onde roça a areia; areia grudada na parte mais baixa
        low = smoothstep(3.6, 0.8, wy + 1.2 * (n - 0.5))
        col = mix(col, coat("worn"), 0.55 * low * (cell_rand(wx, wy, wz, 0.5, 13) > 0.25))
        if COATS_NOW() == "cinza":                         # velha, do fundo: limo em manchas e buraquinhos
            moss = fbm3(wx, wy, wz, 0.45, 3, seed=31)
            col = mix(col, L((74, 98, 82)), 0.65 * smoothstep(0.54, 0.66, moss))
            f1, f2, cid = worley3(wx, wy, wz, 0.75, seed=37)
            col = shade(col, -0.40 * ((f1 < 0.20) & (cid > 0.75)))
        return Paint(rgb=to_rgb(shade(col, _shape(c, 0.13) + grain(c, 5, 0.03))))

    @fm("nacre")
    def _(c):
        wx, wy, wz = c["wx"], c["wy"], c["wz"]
        fwd = float(c["n"][2]) < -0.4
        col = mix(L(NACRE_PINK), L(NACRE), fbm3(wx, wy, wz, 0.6, 2, seed=4))
        if fwd:                                            # fundo da boca: escurece para o meio, some lá dentro
            d = np.hypot((c["fx"] - 0.5) * 2, (c["fy"] - 0.5) * 2)
            col = mix(L((96, 56, 60)), col, smoothstep(0.35, 1.0, d))
        return Paint(rgb=to_rgb(shade(col, grain(c, 9, 0.02))))

    @fm("lip")
    def _(c):
        wx, wy, wz = c["wx"], c["wy"], c["wz"]
        th, u, r = spiral(wy, wz)
        nx, nz = float(c["n"][0]), float(c["n"][2])
        tang = float(c["n"][1]) * math.cos(math.radians(PHI_MOUTH)) - nz * math.sin(math.radians(PHI_MOUTH))
        outer = nx * (c["cube"].frm[0] + c["cube"].to[0]) > 0.5 or tang < -0.5       # por fora e por trás: concha
        n = noise3(wx, wy, wz, 0.9, seed=6)
        # reflexo frio em veios curvos sobre o rosado
        sheen = smoothstep(0.55, 0.75, np.sin(wx * 1.3 + wy * 1.9 + 2.2 * n) * 0.5 + 0.5)
        col = mix(mix(L(NACRE_PINK), L(NACRE), 0.35 + 0.65 * n), L(NACRE_COLD), 0.32 * sheen)
        if outer:
            col = mix(coat("light"), coat("base"), 0.5 * n)
            col = mix(col, coat("band"), 0.35 * (cell_rand(wx, wy, wz, 1.0, 12) > 0.75))
        return Paint(rgb=to_rgb(shade(col, _shape(c, 0.07) + grain(c, 6, 0.02))))

    # ------------------------------------------------------------------ caranguejo
    def crab_col(c, light=0.0, seed=21):
        wx, wy, wz = c["wx"], c["wy"], c["wz"]
        n = fbm3(wx, wy, wz, 0.7, 3, seed=seed)
        col = mix(L(CRAB), L(CRAB_DARK), 0.75 * smoothstep(0.50, 0.72, n))
        col = mix(col, L(CRAB_LIGHT), light)
        f1, f2, cid = worley3(wx, wy, wz, 1.15, seed=seed + 2)                # grânulos claros da quitina
        col = mix(col, L(CRAB_LIGHT), 0.60 * ((f1 < 0.24) & (cid > 0.45)))
        return col

    @fm("crab")
    def _(c):
        wx, wy, wz = c["wx"], c["wy"], c["wz"]
        col = crab_col(c)
        up = float(c["n"][1])
        if up > 0.5:
            # o sulco em U da carapaça, que separa a cara do resto
            g = np.abs(np.abs(wx) * 0.55 + (wz + 2.2)) < 0.28
            col = shade(col, -0.34 * g)
        col = mix(col, L(CRAB_LIGHT), 0.35 * smoothstep(2.6, 1.6, wy))
        return Paint(rgb=to_rgb(shade(col, _shape(c) + grain(c, 22, 0.03))))

    @fm("claw")
    def _(c):
        wx, wy, wz = c["wx"], c["wy"], c["wz"]
        Z0 = c["cube"].pivot
        col = crab_col(c, 0.06, seed=25)
        nm = c["cube"].name
        # cada peça clareia na junta de trás; os dedos escurecem até a ponta preta
        col = mix(col, L(CRAB_LIGHT), 0.40 * smoothstep(0.75, 1.0, c["fz"]))
        if "base" in nm:
            col = mix(col, L(CLAW_TIP), 0.35 * smoothstep(0.5, 0.0, c["fz"]))
        elif "mid" in nm:
            col = mix(col, L(CLAW_TIP), 0.35 + 0.55 * (1 - c["fz"]))
        elif "tip" in nm:
            col = np.broadcast_to(L(CLAW_TIP), col.shape)
            col = shade(col, 0.25 * (c["fy"] > 0.7))
        # volume: dorso vinho, barriga creme
        if not any(k in nm for k in ("tip", "mid")):
            col = mix(col, L(CRAB_DARK), 0.55 * smoothstep(3.4, 5.0, wy))
            col = mix(col, L((250, 214, 174)), 0.75 * smoothstep(2.6, 0.8, wy + 0.8 * (noise3(wx, wy, wz, 0.9, seed=27) - 0.5)))
        return Paint(rgb=to_rgb(shade(col, _shape(c, 0.07) + grain(c, 26, 0.03))))

    @fm("leg")
    def _(c):
        col = crab_col(c, 0.10, seed=28)
        # anéis: junta clara em cima, uma cinta escura no meio do trecho
        t = 1 - c["fy"]
        col = mix(col, L(CRAB_LIGHT), 0.65 * smoothstep(0.22, 0.05, t))
        col = mix(col, L(CRAB_DARK), 0.70 * smoothstep(0.16, 0.08, np.abs(t - 0.62)))
        return Paint(rgb=to_rgb(shade(col, _shape(c, 0.08) + grain(c, 29, 0.03))))

    @fm("leg_tip")
    def _(c):
        t = np.clip(c["wy"] / 2.0, 0, 1)
        col = mix(L((250, 216, 176)), L(CRAB), smoothstep(0.35, 0.95, t))
        return Paint(rgb=to_rgb(shade(col, face_shade(c) + grain(c, 30, 0.03))))

    @fm("face")
    def _(c):
        col = mix(crab_col(c, 0.2, seed=33), L((84, 36, 34)), 0.75 * (np.abs(c["wx"]) < 1.1) * (c["wy"] < 3.4))
        return Paint(rgb=to_rgb(shade(col, _shape(c, 0.08))))

    @fm("palp")
    def _(c):
        col = mix(L(CRAB_LIGHT), L(CRAB), np.clip(c["fy"] * 1.2, 0, 1))
        col = mix(col, L(CRAB_DARK), 0.6 * (np.floor(c["Y"] * 2) % 3 == 0))
        return Paint(rgb=to_rgb(shade(col, face_shade(c))))

    @fm("belly")
    def _(c):
        col = mix(L(CRAB_LIGHT), L((250, 220, 184)), noise3(c["wx"], c["wy"], c["wz"], 0.9, seed=41))
        col = shade(col, -0.18 * (np.floor(c["wz"] * 1.0) % 2 == 0) if abs(float(c["n"][1])) > 0.5 else 0.0)
        return Paint(rgb=to_rgb(shade(col, _shape(c, 0.10) + grain(c, 42, 0.03))))

    @fm("soft")
    def _(c):                                              # a parte mole que entra na concha
        col = mix(L((214, 150, 128)), L((150, 84, 78)), smoothstep(-1.5, 1.0, c["wz"]))
        col = shade(col, -0.12 * (np.sin(c["wz"] * 4.2) > 0.3))
        return Paint(rgb=to_rgb(shade(col, _shape(c, 0.10))))

    @fm("spine")
    def _(c):
        col = mix(L(CRAB), L((252, 226, 188)), 0.75 * (1 - c["fz"]) + 0.2)
        return Paint(rgb=to_rgb(shade(col, face_shade(c))))

    @fm("tooth")
    def _(c):
        return Paint(rgb=to_rgb(shade(mix(L((244, 228, 198)), L((196, 160, 130)), 1 - c["fy"]), face_shade(c))))

    @fm("stalk")
    def _(c):
        wy = c["wy"]
        col = mix(L((236, 150, 108)), L((250, 206, 164)), smoothstep(5.0, 9.0, wy))
        col = mix(col, L((150, 62, 48)), 0.75 * (np.floor(wy * 2) % 4 == 0))          # anéis finos
        return Paint(rgb=to_rgb(shade(col, face_shade(c))))

    @fm("stalk_ring")
    def _(c):
        return Paint(rgb=to_rgb(shade(mix(L((252, 220, 180)), L((226, 160, 120)), 1 - c["fy"]), face_shade(c, 0.02))))

    def eye_col(c):
        return shade(mix(L((20, 16, 24)), L((62, 44, 58)), 0.6 * c["fy"]), 0.0)

    @fm("eye")
    def _(c):
        col = eye_col(c)
        if abs(float(c["n"][1])) < 0.5:
            # 3 x 2 texels por lado: um texel de brilho no alto, mais para a frente e para fora
            hor = np.abs(c["wz"] - c["wz"].min()) if abs(float(c["n"][0])) > 0.5 else c["fx"] * 1.5
            if abs(float(c["n"][2])) > 0.5 and c["cube"].bone.endswith("l"):
                hor = 1.5 - hor
            hl = (c["py"] == 0) & (hor > 0.45) & (hor < 1.05)
            col = np.where(hl[..., None], np.broadcast_to(L((255, 252, 240)), col.shape), col)
        return Paint(rgb=to_rgb(col))

    @fm("eye_cap")
    def _(c):
        return Paint(rgb=to_rgb(mix(L((58, 44, 60)), L((28, 22, 32)), 1 - c["fy"])))

    @fm("antenna")
    def _(c):
        t = np.clip((c["wy"] - 4.0) / (11.0 if c["cube"].bone.startswith("ant_") else 4.0), 0, 1)
        col = mix(L((206, 92, 60)), L((252, 214, 170)), t)
        col = mix(col, L((128, 50, 42)), 0.65 * (np.floor(c["Y"] * 2) % 3 == 0))
        return Paint(rgb=to_rgb(col))

    @fm("bristle")
    def _(c):
        return Paint(rgb=to_rgb(shade(np.broadcast_to(L((244, 222, 184)), (c["h"], c["w"], 3)), grain(c, 51, 0.06))))

    @fm("bristle_card")
    def _(c):
        s = c["cube"].size
        along = c["Z"] if s[0] == 0 else c["X"]
        hair = cell_rand(along, along * 0, along * 0, 0.5, 53)
        alpha = (1 - c["fy"]) < 0.35 + 0.65 * hair
        alpha = alpha & (cell_rand(along, along * 0, along * 0, 0.5, 54) > 0.28)
        col = mix(L((196, 120, 84)), L((250, 232, 198)), 1 - c["fy"])
        return Paint(rgb=to_rgb(col), alpha=alpha)

    # ------------------------------------------------------------------ enfeites
    def twine(c):
        s = c["X"] * 1.0 + c["Y"] + c["Z"]
        col = mix(L((186, 152, 98)), L((112, 84, 52)), (np.floor(s * 2) % 2 == 0) * 0.75)
        return Paint(rgb=to_rgb(shade(col, face_shade(c) + grain(c, 61, 0.05))))
    trinket("rope")(twine)
    trinket("rope_net")(twine)

    @trinket("coin")
    def _(c):
        cy, cz = c["cube"].frm[1] + c["cube"].size[1] / 2, c["cube"].frm[2] + c["cube"].size[2] / 2
        d = np.hypot(c["Y"] - cy, c["Z"] - cz)
        col = mix(L((214, 170, 78)), L((126, 92, 44)), 0.6 * noise3(c["wx"], c["wy"], c["wz"], 1.2, seed=63))
        if abs(float(c["n"][0])) > 0.5:
            col = np.where((d < 0.5)[..., None], np.broadcast_to(L((36, 26, 24)), col.shape), col)     # o furo
            col = mix(col, L((246, 216, 130)), 0.7 * ((d > 1.05) & (d < 1.75)))
            col = mix(col, L((84, 132, 112)), 0.65 * (noise3(c["wx"], c["wy"], c["wz"], 0.9, seed=64) > 0.76))   # zinabre
        return Paint(rgb=to_rgb(shade(col, face_shade(c))))

    @trinket("glass")
    def _(c):
        col = mix(L((44, 116, 74)), L((116, 190, 128)), np.clip(c["fy"] * 0.7 + 0.3 * noise3(c["X"], c["Y"], c["Z"], 0.8, 71), 0, 1))
        col = mix(col, L((214, 244, 214)), 0.85 * ((c["edge"] == 0) & (c["fy"] > 0.5)))                  # quina viva
        if abs(float(c["n"][1])) < 0.5:
            hor = c["fx"] if abs(float(c["n"][2])) > 0.5 else c["fz"]
            col = mix(col, L((190, 234, 200)), 0.8 * ((hor > 0.22) & (hor < 0.48)))                      # reflexo
        return Paint(rgb=to_rgb(col))

    @trinket("barnacle")
    def _(c):
        col = mix(L((214, 208, 192)), L((150, 144, 136)), 0.7 * (cell_rand(c["wx"], c["wy"], c["wz"], 0.5, 81) > 0.55))
        return Paint(rgb=to_rgb(shade(col, _shape(c, 0.06))))

    @trinket("barnacle_top")
    def _(c):
        col = np.broadcast_to(L((236, 230, 214)), (c["h"], c["w"], 3)).copy()
        out = abs(float(c["n"][0])) > 0.5 if "barnr" not in c["cube"].name else abs(float(c["n"][0])) < 0.5
        if out and c["w"] >= 2 and c["h"] >= 2:
            hole = c["edge"] >= (1 if min(c["w"], c["h"]) > 2 else 0)
            if min(c["w"], c["h"]) == 2:
                hole = (c["px"] == 0) & (c["py"] == 1)
            col = np.where(hole[..., None], np.broadcast_to(L((54, 46, 52)), col.shape), col)
        return Paint(rgb=to_rgb(shade(col, face_shade(c))))

    @trinket("net")
    def _(c):
        s = c["cube"].size
        a = c["Z"] - HUB[2]
        b = c["X"] if s[1] == 0 else c["Y"]
        # malha larga em losango, corda clara com o nó mais escuro; poucos rasgos grandes e a barra desfiada
        g1, g2 = np.floor((a + b) * 2) % 5 == 0, np.floor((a - b) * 2) % 5 == 0
        mesh = g1 | g2
        hole = fbm3(c["wx"], c["wy"], c["wz"], 0.35, 2, seed=91) > 0.68
        hem = np.ones_like(mesh) if s[1] == 0 else c["fy"] > 0.22 * cell_rand(a, a * 0, a * 0, 0.5, 92)
        col = mix(L((222, 208, 164)), L((176, 156, 112)), 0.8 * g2)
        col = mix(col, L((120, 98, 70)), 0.9 * (g1 & g2))
        return Paint(rgb=to_rgb(col), alpha=mesh & ~hole & hem)

    @trinket("cork")
    def _(c):
        col = mix(L((198, 142, 88)), L((140, 92, 54)), 0.8 * (noise3(c["wx"], c["wy"], c["wz"], 1.6, seed=95) > 0.58))
        return Paint(rgb=to_rgb(shade(col, _shape(c, 0.10))))


def build(ident="wheel_hermit", name=MOB_NAME):
    m = Model(ident, texture=256, nature="bestial", k=2, color="free", body="multileg", head="head",
              waive={"focal_point": "sem brilho por decisão da ficha: o foco são os olhos pretos em haste contra o nácar e a "
                                    "concha claros, conferidos no 04_head",
                     "skull_block": "ermitão não tem crânio: a cabeça é o escudo da carapaça, e o detalhe está nas hastes, "
                                    "antenas e palpos, que são ossos próprios"})
    geometry(m)
    paint(m)
    m.render_mul = RENDER_MUL
    m.tex_variants = [(look, use_look(look)) for look in LOOKS if look != BASE_LOOK]
    m.tex_base_setup = use_look(BASE_LOOK)
    return m
