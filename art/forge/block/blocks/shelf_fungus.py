"""Cogumelo de tronco (Vau): prateleiras em meia-lua que saem da casca do salgueiro.

O que faz ler COGUMELO, e não degrau, prato nem telha: grosso junto da casca e fino na beirada (as camadas de baixo
recuam), anéis que nascem do ponto preso na casca e não do centro da peça, contorno que ondula e nenhuma prateleira do
mesmo tamanho ou na mesma linha de outra. Só o lábio debaixo da beirada acende, fraco.

Desenhos (`look`): 0 escada, 1 leque, 2 cacho, 3 par.
"""
import math

import numpy as np

from forge.block.blocks import _pitcher as N
from forge.block.blocks import _vau as V
from forge.core import Paint

META = dict(name="Cogumelo de Tronco", name_en="Shelf Fungus", kind="shape", faces=["wall"], k=2,
            looks=["escada", "leque", "cacho", "par"], sound="wood", light=5, collision=False, outline="bounds",
            quantize="lab", max_colors=40, texture=128,
            desc="Prateleiras de cogumelo na casca do salgueiro; o lábio de baixo acende fraco em verde-água.")

CAP = [(74, 62, 56), (108, 90, 76), (146, 118, 84), (182, 148, 96), (212, 186, 136), (236, 220, 182)]
PORE = [(92, 80, 68), (134, 118, 96), (176, 160, 130), (208, 194, 162)]
# do ponto preso na casca para a beirada: castanho-acinzentado, ocre, creme (limite do raio, tom)
BANDS = [(0.24, 0.18), (0.38, 0.34), (0.52, 0.50), (0.63, 0.24), (0.76, 0.58), (0.86, 0.40), (9.0, 0.70)]
BANDS_SMALL = [(0.34, 0.22), (0.56, 0.48), (0.72, 0.24), (9.0, 0.64)]
EPS = N.EPS
DIRS = [(math.sin(math.radians(a)), math.cos(math.radians(a))) for a in (-90, -45, 0, 45, 90)]


def h5(v):
    return max(0.5, round(v * 2) / 2)


def shelf(m, name, x, y, r, seed=0, dome=(0.68,), under=(0.6,), h=1.0):
    """Meia-lua de raio r presa em (x, y = topo da beirada, z = 8). Cada camada é um meio octógono: a barra da frente, as
    duas a 45 graus (uma delas mais curta: o contorno não sai de compasso) e a dos lados. dome = raios (fração de r) dos
    degraus de cima, que engrossam a prateleira para o lado da casca; under = os de baixo."""
    short = {0: (0.0, 0.5, 0.0), 1: (0.0, 0.0, 0.5), 2: (0.5, 0.0, 0.0)}[seed % 3]           # frente, +45, -45

    def layer(tag, r, y0, y1, paint, tags=(), base=0, flat=True):
        c = h5(r * 0.414)
        rf, ra, rb = (max(c + 0.5, r - q) for q in short)
        left, right = r - short[1], r - short[2]                 # o lado acompanha a diagonal mais curta
        rad = (left, ra, rf, rb, right)
        bars = [(0, (-c, -rf), (c, 0)), (45, (-c, -ra), (c, -c)), (-45, (-c, -rb), (c, -c))]
        if flat:
            bars.append((0, (-left, -c), (right, 0)))
        for j, (rot, lo, hi) in enumerate(bars):
            a = math.radians(rot)

            def fn(q, a=a):
                lx, lz = q["X"] - x, q["Z"] - 8.0
                wx, wz = lx * math.cos(a) + lz * math.sin(a), -lx * math.sin(a) + lz * math.cos(a)
                inner = np.min([rk - (wx * u - wz * v) for (u, v), rk in zip(DIRS, rad)], 0)        # px até a beirada
                return Paint(rgb=paint(wx, q["Y"], wz, inner, q["face"]))
            fn._face = True
            kw = dict(pivot=(x, y, 8.0), rot=(0.0, float(rot), 0.0)) if rot else {}
            m.box("root", f"{name}_{tag}{j}", (x + lo[0], y0, 8.0 + lo[1]), (x + hi[0], y1, 8.0 + hi[1]), fn, tags=tags,
                  inflate=-EPS * (j + base), **kw)

    def rings(wx, wz):
        ang = np.arctan2(wx, -wz)
        rho = np.hypot(wx, wz) / r + 0.035 * np.sin(ang * 3 + seed) + 0.02 * np.sin(ang * 7 + seed * 2)
        bands = BANDS if r >= 4.5 else BANDS_SMALL
        t = np.full(wx.shape, bands[-1][1])
        for lim, tone in reversed(bands):
            t = np.where(rho < lim, tone, t)
        return t

    def cap(wx, wy, wz, inner, face):
        if face == "down":
            return pores(wx, wz)
        t = rings(wx, wz)
        if face == "up":
            return N.ramp(CAP, np.where(inner < 0.5, 0.88, t), 13)
        ang = np.arctan2(wx, -wz)
        return N.ramp(CAP, np.where(wy > y - 0.5, 0.82, 0.58) + 0.06 * np.sin(ang * 5 + seed), 13)

    def bump(wx, wy, wz, inner, face):
        return N.ramp(CAP, rings(wx, wz) + (0.04 if face == "up" else -0.04), 13)

    def pores(wx, wz):
        q = np.clip(np.hypot(wx, wz) / r, 0, 1)
        rgb = N.ramp(PORE, 0.20 + 0.55 * q, 7)
        N.put(rgb, np.mod(np.floor(wx * 2) + 2 * np.floor(wz * 2), 5) == 0, PORE, 0.05 + 0.35 * q, 7)
        return rgb

    def lip(wx, wy, wz, inner, face):
        """Lamelas curtas: verde-água e creme alternados na beirada; para dentro, só poros."""
        gill = np.mod(np.arctan2(wx, -wz) * r * 0.8 + 0.2 * np.sin(wx * 2), 1.0) < 0.55
        if face == "down":
            rgb = pores(wx, wz)
            N.put(rgb, (inner < 1.0) & gill, V.AQUA, 0.60, 9)
            N.put(rgb, inner < 0.5, V.AQUA, 0.72, 9)
            return rgb
        rgb = N.ramp(V.AQUA, np.full(wx.shape, 0.70), 9)
        N.put(rgb, ~gill, PORE, 0.75, 7)
        return rgb

    def root(wx, wy, wz, inner, face):
        if face == "down":
            return pores(wx * 0.8, wz * 0.8)
        return N.ramp(PORE, 0.30 + 0.12 * (wy > yr) + 0.08 * np.sin(wx * 4), 7)

    layer("cap", r, y - h, y, cap)
    top = y
    for i, q in enumerate(dome):
        layer(f"top{i}", h5(r * q), top - 0.5, top + 0.5, bump, base=4 + 4 * i, flat=False)
        top += 0.5
    layer("lip", r - 0.5, y - h - 0.5, y - h + 0.5, lip, tags=("light:8",), base=4)
    yr = y - h - 0.75
    for i, q in enumerate(under):
        layer(f"root{i}", h5(r * q), yr - 0.75, yr + 0.75, root, base=8 + 4 * i, flat=False)
        yr -= 1.0


def stairs(m):
    shelf(m, "a", 3.0, 13.0, 4.0, 1)
    shelf(m, "b", -1.0, 8.5, 5.5, 3, dome=(0.72, 0.42))
    shelf(m, "c", 3.5, 4.0, 3.0, 5, under=())


def fan(m):
    shelf(m, "a", 0.5, 10.0, 6.5, 2, dome=(0.76, 0.46), under=(0.7, 0.42))
    shelf(m, "b", -2.5, 4.5, 4.0, 4)


def bunch(m):
    for i, (x, y, r, s) in enumerate([(-2.5, 13.0, 2.5, 1), (1.5, 11.5, 3.5, 3), (-3.0, 9.5, 4.0, 5), (3.0, 8.0, 3.0, 7),
                                      (-0.5, 6.0, 3.0, 2)]):
        shelf(m, "abcde"[i], x, y, r, s, dome=(0.6,), under=())


def two(m):
    shelf(m, "a", -1.5, 11.0, 5.0, 4, dome=(0.74, 0.44))
    shelf(m, "b", 2.5, 6.0, 4.5, 9)


def model(m, face, variant):
    (stairs, fan, bunch, two)[variant](m)
