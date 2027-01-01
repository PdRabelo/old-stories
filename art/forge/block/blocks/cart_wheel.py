"""Roda de carroça (`cart_wheel`, ficha art/forge/fichas/item_cart_wheel.md): uma roda de 26 px que alguém tirou da
carroça e largou encostada na casa. Ponto focal: o cubo torneado, com a cinta de ferro e a ponta do eixo.

Duas posições: `wall` (encostada na parede, tombada: o pé sai 4 px para a frente e o alto toca a parede) e `lying`
(deitada no chão). Três desenhos (`look`): 0 inteira, 1 um raio partido e uma trepadeira passando, 2 meia roda com o
aro de ferro solto.

Redondeza: aro e chapa são 16 lados (cada lado é uma caixa reta girada de -45 a 22,5 graus em torno do eixo). O tombo
não pode ser uma segunda rotação (o formato só deixa uma): cada peça anda para a frente conforme a altura do seu
centro, e o raio vai em três trechos para o degrau ficar abaixo de meio pixel.
"""
import math

import numpy as np

from ._madeira import TIMBER, flat, iron, leaf, wood
from ._vau import LEAF, LEAF_YOUNG, STEM

META = dict(name="Roda de Carroça", name_en="Cart Wheel", kind="shape", faces=["wall", "lying"], k=2, sound="wood",
            looks=["inteira", "raio partido", "meia roda"], collision=False, outline="bounds", quantize="lab",
            texture=128, max_colors=40,
            desc="Roda velha, fora da carroça há tempo suficiente para a margem começar a subir nela.")

R = 13.0                       # raio de fora, com a chapa
CY = R                         # altura do eixo com a roda em pé no chão
LEAN = 0.17                    # px para a frente por px que desce (roda encostada)
WOOD_RIM = [(36, 27, 27), (58, 43, 34), (86, 64, 46), (116, 90, 64), (148, 122, 88), (180, 156, 118)]


class Wheel:
    """Desenha no plano da roda: u para a esquerda de quem olha de frente (+X), v para cima, w para dentro (frente é
    -w). Na parede o plano é vertical; deitada, o alto da roda aponta para o norte (-Z) e a frente olha para cima."""

    def __init__(self, m, face):
        self.m, self.wall = m, face == "wall"
        # a chapa de cima (v = R - 0,5) encosta com as costas (w = +1,5) na parede, z = 8
        self.z0 = 8.1 - 1.5 - LEAN * (R - 0.5 + CY)

    def box(self, name, u0, u1, v0, v1, w0, w1, paint, a=0.0, piv=(0.0, 0.0), inflate=0.0, card=False, tags=()):
        """Caixa em (u, v, w), girada `a` graus (anti-horário visto de frente) em torno de piv = (u, v)."""
        du, dv = (u0 + u1) / 2 - piv[0], (v0 + v1) / 2 - piv[1]
        r = math.radians(a)
        vc = piv[1] + du * math.sin(r) + dv * math.cos(r)              # altura do centro já girado
        if self.wall:
            z = self.z0 + LEAN * (vc + CY)
            frm, to = (u0, CY + v0, z + w0), (u1, CY + v1, z + w1)
            pivot, rot = (piv[0], CY + piv[1], 0.0), (0, 0, a)
        else:
            frm, to = (u0, 1.5 - w1, -v1), (u1, 1.5 - w0, -v0)
            pivot, rot = (piv[0], 0.0, -piv[1]), (0, a, 0)
        fn = self.m.card if card else self.m.box
        return fn("root", name, frm, to, paint, pivot=pivot if a else None, rot=rot if a else (0, 0, 0),
                  inflate=inflate, tags=tags)

    def uv(self, P):
        """(u, v, w) dos texels de uma face, a partir das coordenadas locais."""
        X, Y, Z = P
        if self.wall:
            return X, Y - CY, Z
        return X, -Z, 1.5 - Y

    # ---------------------------------------------------------------- peças

    def sector(self, name, theta, r0, r1, length, w0, w1, paint, i=0):
        """Um lado do polígono de 16 em torno do eixo, na direção theta (graus, anti-horário a partir do alto)."""
        base = int(((theta + 45) // 90) % 4) * 90
        a = (theta - base + 180) % 360 - 180
        h = length / 2
        box = {0: (-h, h, r0, r1), 90: (-r1, -r0, -h, h), 180: (-h, h, -r1, -r0), 270: (r0, r1, -h, h)}[base]
        return self.box(name, *box, w0, w1, paint, a=a, inflate=-(i % 2) / 32.0)

    def spoke(self, name, theta, r0, r1, width, paint, w=1.0):
        base = int(((theta + 45) // 90) % 4) * 90
        a = (theta - base + 180) % 360 - 180
        h = width / 2
        box = {0: (-h, h, r0, r1), 90: (-r1, -r0, -h, h), 180: (-h, h, -r1, -r0), 270: (r0, r1, -h, h)}[base]
        return self.box(name, *box, -w / 2, w / 2, paint, a=a)


# ============================================================================ pintura

def felloe_paint(joint):
    """Pinha (o arco de madeira): tom calmo, a emenda escura numa das pontas e a cavilha ao lado."""
    def post(c, t, rgb):
        if not joint:
            return rgb
        X, Y, Z = c["P"]
        s = c["cube"].size
        i = 0 if s[0] > s[1] and s[0] > s[2] else (1 if s[1] > s[2] else 2)
        along = (X, Y, Z)[i] - c["cube"].frm[i]
        rgb[along < 0.5] = WOOD_RIM[0]
        rgb[(along >= 0.5) & (along < 1.0)] = WOOD_RIM[4]
        return rgb
    return wood(WOOD_RIM, 2.4, axis=0, seed=5 + joint, patch=0.5, edge=0.7, post=post)


SPOKE = wood(TIMBER, 2.9, axis=1, seed=11, patch=0.45, edge=0.0)
SPOKE_SIDE = wood(TIMBER, 2.9, axis=0, seed=13, patch=0.45, edge=0.0)
RAW = wood(TIMBER, 4.6, axis=1, seed=21, patch=0.3, edge=0.0, ends=0.2)       # madeira de dentro, onde partiu


def hub(w, broken=False):
    """Cubo: corpo torneado de oito lados, cinta de ferro na frente, a ponta clara do miolo, o eixo e a cavilha."""
    def octa(name, r, w0, w1, paint, i0=0):
        half = round(r * 0.83) / 1 if r >= 3 else r - 0.5
        half = math.floor(r * math.tan(math.radians(22.5)) * 2 + 0.5) / 2
        for j, (hu, hv, a) in enumerate(((r, half, 0), (half, r, 0), (r, half, 45), (half, r, 45))):
            w.box(f"{name}{j}", -hu, hu, -hv, hv, w0, w1, paint, a=a, inflate=-(j + i0) / 64.0)

    body = wood(TIMBER, 1.6, axis=0, seed=31, patch=0.4, edge=0.5)
    octa("hub", 4.0, -2.0, 2.0, body)

    def band(c, t, rgb):
        u, v, _ = w.uv(c["P"])
        r = np.hypot(u, v)
        front = abs(c["n"][2]) > 0.7 if w.wall else c["n"][1] > 0.7
        if front:
            rgb[r < 2.6] = TIMBER[1]
            rgb[(r >= 3.1) & (v > 0.4)] = (150, 138, 124)                      # o alto da cinta, polido
        return rgb
    octa("band", 3.5, -2.5, -1.5, iron(1.9, seed=3, rust=0.25, post=band), 4)

    def grain(c):
        from ._madeira import pick
        from forge.core import Paint
        u, v, _ = w.uv(tuple(np.broadcast_to(np.asarray(c[k], float), (c["h"], c["w"])) for k in "XYZ"))
        r = np.maximum(np.abs(u), np.abs(v)) * 0.6 + np.hypot(u, v) * 0.4
        t = np.where(r < 1.1, 2.6, np.where(r < 1.8, 4.6, 3.4))
        return Paint(rgb=pick(TIMBER, t + np.where(v > 0.8, 0.5, 0.0)))
    grain._face = True
    octa("nave", 2.5, -3.5, -2.0, grain, 8)
    w.box("axle", -1.0, 1.0, -1.0, 1.0, -4.5, -3.0, iron(1.0, seed=8, rust=0.2, edge=1.6))
    w.box("pin", -0.25, 0.25, -1.75, 1.75, -4.25, -3.75, wood(TIMBER, 3.6, axis=1, seed=9))


def rim(w, thetas, wood_on=True, tire_on=True):
    tire = [iron(1.7 + 0.25 * (j % 3), seed=40 + j * 3, rust=0.36) for j in range(16)]
    joints = {1: 1, 5: 2, 9: 3, 13: 4}
    for j, theta in enumerate(thetas):
        i = int(round(theta / 22.5)) % 16
        if wood_on:
            w.sector(f"felloe{i}", theta, R - 3.0, R - 1.0, 4.5 if i % 2 else 5.0, -1.25, 1.25,
                     felloe_paint(joints.get(i, 0)), i)
        if tire_on:
            w.sector(f"tire{i}", theta, R - 1.0, R, 5.0, -1.5, 1.5, tire[i], i + 1)


NEW_SPOKE = wood(TIMBER, 4.0, axis=1, seed=17, patch=0.35, edge=0.0)          # o que alguém já trocou
NEW_SPOKE_SIDE = wood(TIMBER, 4.0, axis=0, seed=19, patch=0.35, edge=0.0)


def full_spoke(w, n, theta, upto=R - 2.5):
    up = int(((theta + 45) // 90) % 2) == 0
    paint = (NEW_SPOKE if up else NEW_SPOKE_SIDE) if n == 6 else (SPOKE if up else SPOKE_SIDE)
    for j, (r0, r1, width) in enumerate(((3.5, 5.5, 2.0), (5.5, 8.0, 1.0), (8.0, upto, 1.0))):
        if r1 > r0:
            w.spoke(f"spoke{n}_{j}", theta, r0, r1, width, paint)


def splinters(w, n, theta, r, out=1):
    """Lascas claras na ponta partida: duas, de comprimentos diferentes."""
    base = int(((theta + 45) // 90) % 4) * 90
    a = (theta - base + 180) % 360 - 180
    for j, (off, ln) in enumerate(((-0.5, 1.5), (0.0, 0.5))):
        r0, r1 = (r, r + ln) if out > 0 else (r - ln, r)
        box = {0: (off, off + 0.5, r0, r1), 90: (-r1, -r0, off, off + 0.5), 180: (off, off + 0.5, -r1, -r0),
               270: (r0, r1, off, off + 0.5)}[base]
        w.box(f"splint{n}_{j}", *box, -0.5, 0.0, RAW, a=a)


# ============================================================================ trepadeira

def stem_run(w, name, start, segs, front, paint):
    """Caule: trechos (comprimento, graus a partir do alto, anti-horário) um atrás do outro, na frente da roda."""
    u, v = start
    pts = [start]
    for i, (ln, theta) in enumerate(segs):
        base = int(((theta + 45) // 90) % 4) * 90
        a = (theta - base + 180) % 360 - 180
        box = {0: (u - 0.25, u + 0.25, v, v + ln), 90: (u - ln, u, v - 0.25, v + 0.25),
               180: (u - 0.25, u + 0.25, v - ln, v), 270: (u, u + ln, v - 0.25, v + 0.25)}[base]
        w.box(f"{name}{i}", *box, front, front + 1.0, paint, a=a, piv=(u, v))
        r = math.radians(theta)
        u, v = u - ln * math.sin(r), v + ln * math.cos(r)
        pts.append((u, v))
    return pts


def vine_leaf(w, name, u, v, front, wu, wv, a, ramp, tone):
    w.box(name, u, u + wu, v - wv / 2, v + wv / 2, front, front, leaf(ramp, tone, flip=a < 0), a=a, piv=(u, v),
          card=True)


def vine(w):
    green = wood(STEM + [(150, 168, 96)], 2.0, axis=1, seed=50, patch=0.6, edge=0.0, ends=0.0)
    front = -2.0
    main = stem_run(w, "vine_a", (7.5, -CY), [(4.0, 0.0), (4.0, 22.5), (4.5, 45.0), (3.5, 22.5), (4.0, -22.5),
                                              (3.5, 22.5), (3.0, 45.0)], front, green)
    side = stem_run(w, "vine_b", main[2], [(3.5, -45.0), (3.0, 0.0), (2.5, 22.5)], front - 0.25, green)
    for i, (p, wu, wv, a, ramp, tone) in enumerate((
            (main[1], 3.0, 2.5, 22.5, LEAF, 2.2), (main[1], -3.0, 2.0, -22.5, LEAF, 1.6),
            (main[2], 3.5, 2.5, -22.5, LEAF_YOUNG, 1.2), (main[3], -3.5, 2.5, 22.5, LEAF, 2.0),
            (main[4], 3.0, 2.0, 45.0, LEAF_YOUNG, 1.6), (main[5], -3.0, 2.5, -45.0, LEAF, 2.4),
            (main[6], 2.5, 2.0, 22.5, LEAF_YOUNG, 2.0), (main[7], 2.0, 1.5, 45.0, LEAF_YOUNG, 2.6),
            (side[1], -3.0, 2.0, 22.5, LEAF, 1.8), (side[2], 2.5, 2.0, 22.5, LEAF_YOUNG, 2.2))):
        u, v = p
        if wu < 0:
            vine_leaf(w, f"vleaf{i}", u + wu, v, front + 0.125 * (1 + i % 3), -wu, wv, a, ramp, tone)
        else:
            vine_leaf(w, f"vleaf{i}", u, v, front + 0.125 * (1 + i % 3), wu, wv, a, ramp, tone)


# ============================================================================ desenhos

SPOKES = [22.5 + 45 * n for n in range(8)]
SIXTEEN = [22.5 * i for i in range(16)]


def whole(w):
    rim(w, SIXTEEN)
    for n, th in enumerate(SPOKES):
        full_spoke(w, n, th)
    hub(w)


def cracked(w):
    rim(w, SIXTEEN)
    for n, th in enumerate(SPOKES):
        if n == 4:                                     # o raio de baixo: um toco no cubo, outro no aro
            w.spoke("spoke4_0", th, 3.5, 5.5, 2.0, SPOKE)
            splinters(w, 40, th, 5.5)
            w.spoke("spoke4_2", th, R - 4.0, R - 2.5, 1.0, SPOKE)
            splinters(w, 41, th, R - 4.0, -1)
            continue
        full_spoke(w, n, th)
    hub(w)
    vine(w)


def half(w):
    """Sobrou a metade de baixo. A chapa de ferro soltou de um lado e subiu em arco, já sem madeira dentro."""
    lower = [th for th in SIXTEEN if 112.5 <= th <= 247.5]
    rim(w, lower, tire_on=False)
    rim(w, [th for th in SIXTEEN if 112.5 <= th <= 270], wood_on=False)
    # a pinha de um lado vai um pouco mais alto, partida torta
    w.sector("felloe_hi", 90, R - 3.0, R - 1.0, 5.5, -1.25, 1.25, felloe_paint(0), 1)
    w.box("torn0", R - 3.0, R - 2.0, -2.5, -0.5, -0.75, 0.25, RAW)
    w.box("torn1", -R + 4.5, -R + 5.5, -4.5, -3.0, -0.75, 0.25, RAW, a=22.5, piv=(-R + 5.0, -4.5))
    for n, th in enumerate(SPOKES):
        if 90 < th < 270:
            full_spoke(w, n, th)
    for n, th, ln in ((0, 22.5, 7.5), (1, 67.5, 9.0), (6, 292.5, 5.5)):       # os tocos de cima
        paint = SPOKE if int(((th + 45) // 90) % 2) == 0 else SPOKE_SIDE
        w.spoke(f"stub{n}", th, 3.5, ln, 1.0, paint)
        splinters(w, n, th, ln)
    hub(w, broken=True)
    # a chapa solta: sai da ponta de baixo do lado -u e abre para fora, cada trecho mais em pé que o anterior
    loose = iron(2.2, seed=77, rust=0.5, edge=1.0)
    u, v = R - 0.5, -2.0
    for i, (ln, th, dw) in enumerate(((4.0, -22.5, 0.0), (5.0, 0.0, 0.25), (4.5, 22.5, 0.5), (4.0, 67.5, 0.5),
                                      (3.0, 112.5, 0.25))):
        base = int(((th + 45) // 90) % 4) * 90
        a = (th - base + 180) % 360 - 180
        box = {0: (u - 0.5, u + 0.5, v, v + ln), 90: (u - ln, u, v - 0.5, v + 0.5),
               180: (u - 0.5, u + 0.5, v - ln, v), 270: (u, u + ln, v - 0.5, v + 0.5)}[base]
        w.box(f"loose{i}", *box, -1.5 + dw, 1.5 + dw, loose, a=a, piv=(u, v), inflate=-(i % 2) / 32.0)
        r = math.radians(th)
        u, v = u - ln * math.sin(r), v + ln * math.cos(r)


def model(m, face, variant):
    (whole, cracked, half)[variant](Wheel(m, face))
