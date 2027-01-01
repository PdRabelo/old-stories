"""Cesto de vime (`wicker_basket`, ficha art/forge/fichas/item_wicker_basket.md): o cesto de todo dia da margem.

Ponto focal: a boca, com a trança grossa e clara. O corpo é trançado de verdade, em 16 lados: em cada fiada a vara
passa por fora de uma estaca (gomo saliente) e por dentro da seguinte (aparece a estaca no fundo), e a fiada de cima
inverte. Uma fiada é mais escura, como quem terminou o feixe e pegou outro.

Seis desenhos (`look`): 0 fundo e vazio, 1 raso com ervas, 2 com peixe, 3 com roupa torcida, 4 tombado com raízes,
5 dois em um.
"""
import math

import numpy as np

from forge.core import Paint, noise3

from ._madeira import flat, leaf, local, pick, wood
from ._vau import LEAF, LEAF_YOUNG, STEM

META = dict(name="Cesto de Vime", name_en="Wicker Basket", kind="shape", faces=["floor"], k=2, sound="wood",
            looks=["fundo", "ervas", "peixe", "roupa", "tombado", "dois"], collision=False, outline="bounds",
            quantize="lab", texture=256, max_colors=48,
            desc="Vime trançado à mão, escurecido onde os dedos pegam.")

WICKER = [(46, 33, 28), (74, 53, 36), (108, 80, 50), (142, 110, 68), (172, 142, 92), (200, 174, 122)]
FISH = [(42, 52, 68), (68, 84, 98), (102, 120, 126), (142, 156, 156), (188, 196, 186)]
LINEN = [(100, 90, 76), (134, 122, 102), (166, 154, 130), (192, 182, 158), (212, 204, 182)]
BLUE = [(54, 68, 88), (74, 94, 112), (100, 122, 134), (128, 148, 154)]
ROOT = [(62, 44, 34), (94, 70, 48), (132, 106, 74), (168, 144, 106), (196, 176, 138)]
SOIL = [(36, 26, 24), (52, 39, 32), (72, 56, 42), (96, 78, 56)]
LILAC = [(94, 82, 132), (128, 118, 172), (166, 158, 202)]
PALE = [(176, 170, 158), (212, 208, 196), (230, 226, 214)]


# ============================================================================ pintura do vime

def bump(tone):
    """O gomo da vara que passa por fora: claro em cima, escuro embaixo e nas pontas, onde mergulha."""
    def fn(c):
        px, py = np.asarray(c["px"]), np.asarray(c["py"])
        t = np.full((c["h"], c["w"]), float(tone))
        n = c["n"]
        if n[1] > 0.5:
            t = t + 1.0
        elif n[1] < -0.5:
            t = t - 1.2
        else:
            t = np.where(py == 0, t + 0.8, t)
            t = np.where(py == c["h"] - 1, t - 0.8, t)
        if c["w"] > 2:
            t = np.where((px == 0) | (px == c["w"] - 1), t - 0.9, t)
        return Paint(rgb=pick(WICKER, t))
    fn._face = True
    return fn


def recess(c):
    """O fundo do trançado: sombra, com a estaca em pé no meio."""
    px = np.asarray(c["px"], float)
    py = np.asarray(c["py"], float)
    mid = np.abs(px + 0.5 - c["w"] / 2) <= 1.0
    t = np.where(mid, 2.5, 0.8)
    t = np.where(mid & (px + 0.5 < c["w"] / 2), t + 0.6, t)
    if c["n"][1] > 0.5:
        t = np.full(t.shape, 2.0)
    return Paint(rgb=pick(WICKER, t + 0 * py))


recess._face = True


def inside(c):
    """Por dentro: o mesmo trançado, na sombra."""
    px, py = np.asarray(c["px"]), np.asarray(c["py"])
    t = np.where((py % 3 == 0), 0.3, np.where(((px // 5 + py // 3) % 2) == 0, 1.4, 0.9))
    return Paint(rgb=pick(WICKER, t))


inside._face = True


def braid(tone, phase):
    """A trança da boca: gomos em diagonal, claro e escuro."""
    def fn(c):
        px, py = np.asarray(c["px"]), np.asarray(c["py"])
        d = (px + py + phase) % 7
        t = tone + np.where(d == 0, -1.2, np.where(d < 4, 0.25, -0.15))
        if c["n"][1] > 0.5:
            t = t + 0.4
        elif c["n"][1] < -0.5:
            t = t - 1.2
        return Paint(rgb=pick(WICKER, t))
    fn._face = True
    return fn


# ============================================================================ geometria

class Basket:
    """Um cesto de eixo em pé (`up`) ou deitado com a boca para o norte. Autoria em (p, q, h): p e q no plano da boca,
    h do fundo para a boca."""

    def __init__(self, m, name="b", cx=0.0, cz=0.0, y=0.0, lying=False):
        self.m, self.name, self.cx, self.cz, self.y, self.lying = m, name, cx, cz, y, lying

    def box(self, name, p0, p1, q0, q1, h0, h1, paint, a=0.0, inflate=0.0, card=False, piv=(0.0, 0.0), tags=()):
        """a = giro em torno do eixo do cesto (graus), com o pivô em (p, q)."""
        cx, cz = self.cx, self.cz
        if self.lying:
            # p -> x, q -> y (a partir do eixo), h -> z, da traseira (+) para a boca (-)
            frm = (cx + p0, self.y + q0, cz - h1)
            to = (cx + p1, self.y + q1, cz - h0)
            pivot, rot = (cx + piv[0], self.y + piv[1], 0.0), (0, 0, a)
        else:
            frm = (cx + p0, self.y + h0, cz - q1)
            to = (cx + p1, self.y + h1, cz - q0)
            pivot, rot = (cx + piv[0], 0.0, cz - piv[1]), (0, a, 0)
        fn = self.m.card if card else self.m.box
        return fn("root", f"{self.name}_{name}", frm, to, paint, pivot=pivot if a else None,
                  rot=rot if a else (0, 0, 0), inflate=inflate, tags=tags)

    def side(self, name, i, r0, r1, h0, h1, length, paint, inflate=0.0):
        """O lado i (0..15) do polígono."""
        theta = i * 22.5
        base = int(((theta + 45) // 90) % 4) * 90
        a = (theta - base + 180) % 360 - 180
        h = length / 2
        box = {0: (-h, h, r0, r1), 90: (-r1, -r0, -h, h), 180: (-h, h, -r1, -r0), 270: (r0, r1, -h, h)}[base]
        return self.box(name, *box, h0, h1, paint, a=a, inflate=inflate)

    def disc(self, name, r, h0, h1, paint):
        w = round(r * 0.75 * 2) / 2
        self.box(f"{name}0", -r, r, -w, w, h0, h1, paint)
        self.box(f"{name}1", -w, w, w, r, h0, h1, paint)
        self.box(f"{name}2", -w, w, -r, -w, h0, h1, paint)

    # ---------------------------------------------------------------- o cesto

    def body(self, R, rows, rowh=1.5, grows=None, dark_row=1, rim=True, seed=0):
        """Paredes de raio R com `rows` fiadas. grows: quanto cada fiada sai ou entra (-0,5 a +0,5): pé e barriga."""
        H = 0.5 + rows * rowh
        length = round(2 * (R + 0.25) * math.tan(math.radians(11.25)) * 2) / 2
        grows = grows or [0.0] * rows
        for i in range(16):
            # a parede: de fora a estaca na sombra; por dentro, o avesso
            base = int(((i * 22.5 + 45) // 90) % 4) * 90
            face = {0: "south", 90: "east", 180: "north", 270: "west"}[base]

            def paint(c, face=face):
                inner = c["face"] == face
                return inside(c) if inner else recess(c)
            paint._face = True
            self.side(f"w{i}", i, R - 1.5, R - 0.5, 0.0, H - 0.5, length, paint)
        for r in range(rows):
            grow = grows[r]
            tone = 2.2 if r == dark_row else 3.4
            for i in range(16):
                if (i + r) % 2:
                    continue
                jitter = (((i * 7 + r * 13 + seed) % 5) - 2) * 0.12
                y = 0.5 + r * rowh + (0.5 if i % 4 < 2 else 0.0)       # a vara ondula: sobe e desce meio pixel
                self.side(f"v{r}_{i}", i, R - 1.0, R + 0.5 + grow, y, y + 1.0, length + 1.5, bump(tone + jitter), inflate=-1 / 32)
        self.disc("floor", R - 1.0, 0.5, 1.5, inside)
        if rim:
            self.rim(R + grows[-1], H - 0.5)
        return H

    def rim(self, R, h):
        length = round(2 * (R + 1.0) * math.tan(math.radians(11.25)) * 2) / 2 + 1.0
        for i in range(16):
            lift = 0.5 if i % 2 else 0.0
            self.side(f"rim{i}", i, R - 1.25, R + 0.75, h + lift, h + lift + 1.5, length, braid(3.9, i * 2))

    def handle(self, sign, R, H, tall=3.5):
        """Alça em arco na boca, no lado -p ou +p: um arco largo, que se vê contra o fundo."""
        paint = braid(3.0, 1)
        x0, x1 = (R - 0.25, R + 0.75) if sign > 0 else (-R - 0.75, -R + 0.25)
        self.box(f"h{sign}a", x0, x1, -3.5, -2.5, H, H + tall - 1.0, paint)
        self.box(f"h{sign}b", x0, x1, 2.5, 3.5, H, H + tall - 1.0, paint)
        self.box(f"h{sign}c", x0, x1, -3.0, -1.5, H + tall - 1.5, H + tall - 0.5, paint, inflate=0.02)
        self.box(f"h{sign}d", x0, x1, 1.5, 3.0, H + tall - 1.5, H + tall - 0.5, paint, inflate=0.02)
        self.box(f"h{sign}e", x0, x1, -1.5, 1.5, H + tall - 1.0, H + tall, paint)


# ============================================================================ o que vai dentro

def fish_paint(tone, eye=False, gill=False):
    """Dorso escuro no meio, flanco prateado, barriga clara: é o que faz uma caixa virar peixe."""
    def fn(c):
        X, Y, Z = local(c)
        cube = c["cube"]
        mz = (cube.frm[2] + cube.to[2]) / 2
        half = (cube.to[2] - cube.frm[2]) / 2
        n = c["n"]
        if n[1] > 0.5:
            d = np.abs(Z - mz)
            t = np.where(d < 0.5, tone - 1.0, np.where(d > half - 0.5, tone + 0.5, tone))
        else:
            py = np.asarray(c["py"])
            t = np.where(py >= c["h"] - 1, tone + 1.0, np.where(py == 0, tone - 0.8, tone))
        if gill:
            t = np.where(np.abs(X - (cube.frm[0] + 0.5)) < 0.3, t - 1.2, t)
        rgb = pick(FISH, t)
        if eye and n[1] > 0.5:
            rgb[(np.abs(X - (cube.frm[0] + 0.75)) < 0.3) & (np.abs(Z - mz) > 0.4)] = (26, 24, 30)
        return Paint(rgb=rgb)
    fn._face = True
    return fn


def fin(flip=False):
    """Cauda em V recortada."""
    def fn(c):
        px, py = np.asarray(c["px"], float), np.asarray(c["py"], float)
        u = (px + 0.5) / c["w"]
        v = (py + 0.5) / c["h"] * 2 - 1
        if flip:
            u = 1 - u
        inside_ = (np.abs(v) <= 0.25 + 0.75 * u) & ~((u > 0.6) & (np.abs(v) < (u - 0.6) * 1.4))
        return Paint(rgb=pick(FISH, 1.0 + 1.2 * (v < 0)), alpha=inside_.astype(float))
    fn._face = True
    return fn


def fish(b, n, p, q, h, a, length=7.0, tone=2.6):
    """Um peixe deitado, cabeça para -p, girado a graus em torno de (p, q)."""
    piv = (p, q)
    l = length
    b.box(f"fish{n}_body", p - l / 2 + 1.0, p + l / 2 - 2.0, q - 1.25, q + 1.25, h, h + 1.5,
          fish_paint(tone, gill=True), a=a, piv=piv)
    b.box(f"fish{n}_head", p - l / 2 - 0.5, p - l / 2 + 1.0, q - 1.0, q + 1.0, h, h + 1.0, fish_paint(tone, eye=True),
          a=a, piv=piv)
    b.box(f"fish{n}_rear", p + l / 2 - 2.0, p + l / 2 - 0.5, q - 0.75, q + 0.75, h, h + 1.0, fish_paint(tone), a=a, piv=piv)
    b.box(f"fish{n}_peduncle", p + l / 2 - 0.5, p + l / 2 + 0.5, q - 0.25, q + 0.25, h + 0.25, h + 0.75,
          fish_paint(tone - 0.8), a=a, piv=piv)
    b.box(f"fish{n}_tail", p + l / 2 + 0.5, p + l / 2 + 2.5, q - 1.5, q + 1.5, h + 0.5, h + 0.5, fin(), a=a, piv=piv,
          card=True)


def herbs(b, H):
    """Maços atravessados por cima da boca: hastes, folhas e as pontas de flor passando da borda."""
    stem = wood(STEM + [(150, 166, 100)], 2.2, axis=0, seed=4, edge=0.0, patch=0.5)
    b.disc("bed", 5.0, 1.5, H + 0.5, _mass)
    b.box("mound", -3.0, 2.5, -2.5, 3.0, H + 0.5, H + 1.5, _mass, a=22.5)
    for n, (p, q, h, a, ln) in enumerate(((-1.5, -2.0, H + 1.25, 22.5, 14.0), (0.5, 1.5, H + 1.5, -22.5, 13.0),
                                          (0.0, 0.5, H + 2.0, 45.0, 12.0), (0.0, -0.5, H + 1.0, -45.0, 11.0))):
        b.box(f"stalk{n}", p - ln / 2, p + ln / 2, q - 0.25, q + 0.25, h, h + 0.5, stem, a=a, piv=(p, q))
        end = p + ln / 2
        if n in (0, 2):                                     # espigas lilás
            for j, (dp, dq) in enumerate(((-1.75, -0.5), (-0.25, 0.5), (1.0, -0.75))):
                b.box(f"spike{n}_{j}", end + dp - 0.5, end + dp + 1.0, q + dq - 0.5, q + dq + 0.5, h + 0.25, h + 1.25,
                      wood(LILAC, 1.0 + 0.5 * (j % 2), seed=j, edge=0.0, patch=0.8), a=a, piv=(p, q))
        elif n == 1:                                        # umbela branca
            for j, (dp, dq) in enumerate(((0.0, -1.25), (1.0, 0.25), (-0.75, 1.0), (1.25, -2.0), (0.0, 0.0))):
                b.box(f"umbel{n}_{j}", end + dp - 0.5, end + dp + 0.5, q + dq - 0.5, q + dq + 0.5, h + 0.25 + 0.25 * j,
                      h + 1.25 + 0.25 * j, flat(PALE[j % 3]), a=a, piv=(p, q))
        for j, (t, side, w) in enumerate(((0.62, 1, 3.5), (0.72, -1, 3.0), (0.88, 1, 2.5), (0.25, -1, 3.5),
                                          (0.1, 1, 3.0))):
            lp = p - ln / 2 + ln * t
            q0, q1 = (q, q + 2.0) if side > 0 else (q - 2.0, q)
            b.box(f"leaf{n}_{j}", lp - w / 2, lp + w / 2, q0, q1, h + 0.07 * (j + 1), h + 0.07 * (j + 1),
                  leaf(LEAF_YOUNG if (n + j) % 3 == 0 else LEAF, 1.8 + (n % 2) * 0.6, flip=side < 0), a=a, piv=(p, q),
                  card=True)


def _mass(c):
    """Folhagem funda: manchas de dois verdes, na sombra."""
    X, Y, Z = local(c)
    g = noise3(X, Y, Z, 0.7, 9)
    return Paint(rgb=pick(LEAF, np.where(g > 0.58, 2.0, np.where(g > 0.42, 1.0, 0.0))))


_mass._face = True


def cloth(tone=2.6, stripe=True, axis=0):
    """Linho torcido: vincos largos ao comprido (eixo local `axis`) e uma risca azul lavada."""
    def fn(c):
        P = local(c)
        other = P[2 if axis == 0 else 0] + P[1]
        along = P[axis]
        d = (other + along * 0.35) % 4.0
        t = tone + np.where(d < 1.0, -1.0, np.where(d < 2.0, 0.5, 0.0))
        n = c["n"]
        t = t + (0.4 if n[1] > 0.5 else -0.8 if n[1] < -0.5 else 0.0)
        rgb = pick(LINEN, t)
        if stripe:
            m = (d >= 2.0) & (d < 3.0)
            rgb[m] = pick(BLUE, t - 0.5)[m]
        return Paint(rgb=rgb)
    fn._face = True
    return fn


def laundry(b, R, H):
    """A peça torcida dobrada sobre si: rolos cruzados e a ponta que pende para fora, na frente (+q)."""
    b.disc("heap", R - 2.0, 1.5, H, cloth(1.6, False, 0))
    b.box("roll0", -5.0, 4.5, -2.5, 1.0, H - 0.5, H + 2.0, cloth(2.8, True, 0), a=22.5)
    b.box("roll1", -3.5, 4.0, -0.5, 2.0, H + 1.0, H + 3.0, cloth(2.6, True, 0), a=-22.5)
    b.box("knot", -2.0, 1.0, -1.5, 1.0, H + 2.5, H + 3.5, cloth(3.4, False, 0), a=45)
    b.box("over", -0.5, 3.0, 0.5, R + 2.0, H + 0.5, H + 2.0, cloth(2.9, True, 2))
    b.box("drop0", -0.5, 3.0, R + 1.0, R + 2.0, H - 2.5, H + 1.5, cloth(2.8, True, 2), inflate=0.02)
    b.box("drop1", 0.5, 3.0, R + 1.0, R + 2.0, H - 4.5, H - 2.5, cloth(2.4, True, 2))
    b.box("fringe", 1.5, 2.5, R + 1.0, R + 1.5, H - 5.5, H - 4.5, cloth(2.0, False, 2))


# ============================================================================ desenhos

def deep(m):
    b = Basket(m)
    H = b.body(5.5, 5, grows=[-0.5, 0.0, 0.5, 0.5, 0.0], dark_row=1)
    for s in (-1, 1):
        b.handle(s, 5.5, H + 0.5, 4.0)


def shallow_herbs(m):
    b = Basket(m)
    H = b.body(6.0, 2, grows=[-0.5, 0.5], dark_row=0, seed=2)
    herbs(b, H)
    for s in (-1, 1):
        b.handle(s, 6.5, H + 0.5, 3.0)


def upright_fish(b, p, q, h):
    """O peixe enfiado de cabeça: só o corpo de trás e a cauda em V passando da boca."""
    b.box("up_body", p - 1.5, p + 1.5, q - 0.75, q + 0.75, h, h + 3.0, fish_paint(2.8))
    b.box("up_ped", p - 0.5, p + 0.5, q - 0.5, q + 0.5, h + 3.0, h + 4.5, fish_paint(2.2))

    def tail(c):
        px, py = np.asarray(c["px"], float), np.asarray(c["py"], float)
        u = (px + 0.5) / c["w"] * 2 - 1
        v = 1 - (py + 0.5) / c["h"]                              # 0 no pé, 1 no alto
        keep = (np.abs(u) <= 0.2 + 0.8 * v) & ~((v > 0.45) & (np.abs(u) < (v - 0.45) * 1.2))
        return Paint(rgb=pick(FISH, 2.0 + 1.0 * (u < 0)), alpha=keep.astype(float))
    tail._face = True
    b.box("up_tail", p - 2.5, p + 2.5, q, q, h + 4.0, h + 7.0, tail, card=True)


def with_fish(m):
    b = Basket(m)
    H = b.body(6.0, 3, grows=[-0.5, 0.0, 0.5], dark_row=1, seed=4)
    b.disc("bed", 5.0, 1.5, H - 1.0, _mass)
    fish(b, 0, -0.5, -2.25, H - 0.25, 22.5, 7.5, 2.8)
    fish(b, 1, -0.25, 2.25, H + 0.25, -22.5, 7.5, 2.2)
    fish(b, 2, 0.5, 0.25, H + 1.25, 45.0, 7.0, 3.0)
    upright_fish(b, -2.5, 0.5, H - 0.5)
    for j, (p, q, a) in enumerate(((3.5, -3.0, 22.5), (-3.5, -2.5, -45.0), (3.0, 3.0, 45.0))):
        b.box(f"leaf{j}", p - 2.5, p + 2.5, q - 1.5, q + 1.5, H + 0.25 + j * 0.25, H + 0.25 + j * 0.25,
              leaf(LEAF, 2.4), a=a, piv=(p, q), card=True)
    for s in (-1, 1):
        b.handle(s, 6.5, H + 0.5, 3.5)


def with_cloth(m):
    b = Basket(m)
    H = b.body(5.5, 4, grows=[-0.5, 0.0, 0.5, 0.5], dark_row=2, seed=1)
    laundry(b, 6.0, H)
    for s in (-1, 1):
        b.handle(s, 6.0, H + 0.5, 3.5)


def tipped(m):
    """Deitado, a boca para a frente: terra escorrida e as raízes que vinham dentro."""
    R = 5.0
    b0 = Basket(m, cz=4.0, y=R + 0.5, lying=True)
    H = b0.body(R, 5, grows=[-0.5, 0.0, 0.5, 0.0, 0.0], dark_row=1, seed=3)
    b0.handle(1, R + 0.5, H + 0.5, 2.0)
    soil = wood(SOIL, 1.8, axis=2, seed=6, edge=0.0, patch=1.4, ends=0.0)
    m.box("root", "soil0", (-3.5, 0.25, -5.5), (3.0, 2.25, 2.0), soil)
    m.box("root", "soil1", (-2.0, 0.0, -7.5), (3.5, 1.0, -5.0), soil)
    m.box("root", "soil2", (-4.5, 0.125, -4.0), (-2.5, 1.125, -1.0), soil)
    m.box("root", "soil3", (-1.0, 2.5, -4.0), (2.0, 3.5, 0.0), soil)

    def run(name, x, z, segs, y=0.0, w=1.0, paint=None):
        """Raiz rastejante: trechos (comprimento, graus a partir do norte)."""
        paint = paint or wood(ROOT, 2.6, axis=2, seed=len(name) * 7, edge=0.0, patch=0.8, ends=0.6)
        for i, (ln, th) in enumerate(segs):
            base = int(((th + 45) // 90) % 4) * 90
            a = (th - base + 180) % 360 - 180
            box = {0: (x - w / 2, x + w / 2, z - ln, z), 90: (x - ln, x, z - w / 2, z + w / 2),
                   180: (x - w / 2, x + w / 2, z, z + ln), 270: (x, x + ln, z - w / 2, z + w / 2)}[base]
            m.box("root", f"{name}{i}", (box[0], y, box[2]), (box[1], y + w, box[3]), paint, pivot=(x, y, z),
                  rot=(0, a, 0), inflate=-(i % 2) / 32.0)
            r = math.radians(th)
            x, z = x - ln * math.sin(r), z - ln * math.cos(r)
        return x, z

    run("ra", -0.5, -2.0, [(4.0, 22.5), (3.5, 45.0), (3.0, 22.5)], y=0.0)
    run("rb", 1.0, -3.0, [(3.5, -22.5), (3.0, -45.0), (3.0, -22.5)], y=0.0)
    run("rc", 0.0, -4.0, [(3.0, 0.0), (3.5, 22.5)], y=0.75, w=0.5)
    run("rd", 1.5, 0.0, [(5.0, -22.5), (3.0, 0.0)], y=2.0, w=1.0)
    run("re", -1.5, 0.5, [(4.0, 22.5), (3.0, 45.0)], y=2.0, w=0.5)
    # o bulbo e as folhas que sobraram
    bulb = wood(ROOT, 3.6, axis=1, seed=8, edge=0.5, patch=0.8)
    m.box("root", "bulb", (-1.5, 2.0, -3.5), (1.5, 4.5, -0.5), bulb)
    m.box("root", "bulb_top", (-0.5, 4.5, -2.5), (0.5, 5.5, -1.5), bulb)
    for j, (x, y, z, w, d, turn) in enumerate(((-4.5, 5.0, -3.5, 4.5, 2.5, 22.5), (0.0, 5.5, -3.0, 4.0, 2.5, -22.5),
                                                (-2.0, 5.25, -1.5, 2.5, 4.0, 45.0))):
        m.card("root", f"rleaf{j}", (x, y, z), (x + w, y, z + d), leaf(LEAF_YOUNG, 1.4 + 0.5 * j),
               pivot=(0.0, y, -2.0), rot=(0, turn, 0))


def nested(m):
    b = Basket(m)
    H = b.body(6.0, 2, grows=[-0.5, 0.5], dark_row=0, seed=5)
    for s in (-1, 1):
        b.handle(s, 6.5, H + 0.5, 3.0)
    c = Basket(m, name="c", cx=1.5, cz=0.75, y=4.0)
    Hc = c.body(4.0, 2, grows=[-0.5, 0.5], dark_row=1, seed=1)
    c.handle(-1, 4.5, Hc + 0.5, 4.0)                       # uma alça alta, que diz que o de dentro também é cesto


def model(m, face, variant):
    (deep, shallow_herbs, with_fish, with_cloth, tipped, nested)[variant](m)
