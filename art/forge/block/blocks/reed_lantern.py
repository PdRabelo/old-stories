"""Lanterna de Junco: cesto alto e fino de junco trançado, com uma chama dentro.

A luz: filtrada. A palha fica escura contra o miolo aceso e o que se lê de longe são as frestas em âmbar, mais
abertas no bojo, à altura da chama.

Desenhos (`look`): 0 cone alto, 1 barriguda, 2 dois cones de tamanhos diferentes, 3 cesto comprido tombado numa pedra.
No teto, as mesmas quatro ideias penduradas por corda.
"""
import math

import numpy as np

from forge.block.blocks import _luzes as L
from forge.block.blocks import _margem as M
from forge.block.blocks import _vau as V
from forge.core import Paint, noise3

META = dict(name="Lanterna de Junco", name_en="Reed Lantern", kind="shape", faces=["floor", "ceiling"], k=2, texture=256,
            looks=["cone", "barriguda", "par", "tombada"], sound="grass", light=12, collision=True, outline="bounds",
            quantize="lab", max_colors=48, animate=dict(frames=6, frametime=5, interpolate=True),
            desc="Cesto de junco com uma chama dentro; a luz escapa pelos vãos da trama.")

JUNCO = np.array([(44, 30, 18), (70, 48, 26), (102, 74, 38), (140, 108, 56), (178, 148, 84)], float)


def _trama(aberto, u0=0):
    """Fiadas deitadas de dois texels com um de vão, presas por estacas nas pontas e no meio. `aberto` 0 = fechada."""
    def fn(c):
        px, py, w = np.asarray(c["px"], int), np.asarray(c["py"], int), c["w"]
        wy = np.asarray(c["wy"], float)
        fiada = np.floor((wy * 2 + 1e-3) / 3).astype(int)
        sub = np.floor(wy * 2 + 1e-3).astype(int) % 3
        estaca = (px == 0) | (px == w // 2)
        vao = (sub == 0) & ~estaca
        if aberto >= 2:                                   # o bojo: o vão alarga, em gomos desencontrados
            vao = vao | ((sub == 1) & ~estaca & (((px + fiada * 2) % 5) < 3))
        if aberto == 0:
            vao = vao & (((px + fiada * 2) % 4) == 1)
        i = np.where(sub == 2, 2, 1)
        i = np.where(estaca, 1, i)
        i = np.where((sub == 0) & ~estaca, 1, i)
        return Paint(rgb=JUNCO[i], alpha=(~vao).astype(float))
    fn._face = True
    return fn


def _borda(c):
    """Os arremates: junco grosso torcido."""
    wx, wy, wz = (np.asarray(c[a], float) for a in ("wx", "wy", "wz"))
    t = ((wx + wz + wy * 1.5) / 2.0) % 1.0
    return Paint(rgb=JUNCO[np.where(t < 0.3, 1, np.where(t < 0.7, 3, 2))])


_borda._face = True


def _miolo(fx, fy, fz, atraso=0.0):
    def fn(c):
        wx, wy, wz = (np.asarray(c[a], float) for a in ("wx", "wy", "wz"))
        k = L.pulso(c, atraso)
        d = np.sqrt((wx - fx) ** 2 + ((wy - fy - 0.5 * k) * 0.75) ** 2 + (wz - fz) ** 2)
        d = d + 1.6 * noise3(wx, wy - 2.5 * k, wz, 0.4, 5)
        i = np.where(d < 2.8, 4, np.where(d < 4.6, 3, np.where(d < 7.5, 2, 1)))
        return Paint(rgb=L.AMBER[i], glow=np.ones(wx.shape, bool))
    fn._face = True
    return fn


def _meio(v):
    return math.ceil(v * 2 - 1e-6) / 2


class Cesto:
    """Anéis octogonais de chapas, de baixo para cima, com o miolo aceso dentro."""

    def __init__(self, m, nome, cx, cz, y0, aneis, fogo_y=4.0, atraso=0.0):
        self.m, self.nome = m, nome
        self.cx, self.cz = cx, cz
        y = y0
        luz = _miolo(cx, y0 + fogo_y, cz, atraso)
        n_max = max(r for _, r, _ in aneis)
        for i, (h, r, aberto) in enumerate(aneis):
            self.anel(i, y, y + h, r, _trama(aberto))
            a = math.floor(r * 1.4 * 2) / 2
            m.box("root", f"{nome}_luz{i}", (cx - a / 2, y + 0.5, cz - a / 2), (cx + a / 2, y + h - 0.5, cz + a / 2), luz,
                  tags=("glow",), inflate=(i % 3) / 128)
            viz = max(r, aneis[i - 1][1]) if i else r
            if not i or abs(r - aneis[i - 1][1]) > 0.5:
                self.disco(f"d{i}", y, viz)
            y += h
        self.disco("tampa", y - 0.5 if aneis[-1][1] < n_max else y, aneis[-1][1])
        self.topo = y + 0.5 if aneis[-1][1] >= n_max else y

    def anel(self, i, y0, y1, r, p):
        m, cx, cz, nome = self.m, self.cx, self.cz, f"{self.nome}_a{i}"
        s = _meio(r * 0.83)
        m.card("root", f"{nome}n", (cx - s / 2, y0, cz - r), (cx + s / 2, y1, cz - r), p)
        m.card("root", f"{nome}s", (cx - s / 2, y0, cz + r), (cx + s / 2, y1, cz + r), p)
        m.card("root", f"{nome}o", (cx - r, y0, cz - s / 2), (cx - r, y1, cz + s / 2), p)
        m.card("root", f"{nome}l", (cx + r, y0, cz - s / 2), (cx + r, y1, cz + s / 2), p)
        for j, (dz, ang) in enumerate(((-r, 45), (-r, -45), (r, 45), (r, -45))):
            m.card("root", f"{nome}q{j}", (cx - s / 2, y0, cz + dz), (cx + s / 2, y1, cz + dz), p,
                   pivot=(cx, y0, cz), rot=(0, ang, 0))

    def disco(self, s, y, r):
        """Arremate deitado (fundo, ombro, tampa): duas caixas em cruz."""
        m, cx, cz = self.m, self.cx, self.cz
        lado = _meio(r * 0.83)
        e = 1 / 64
        for j, (lx, lz) in enumerate(((r * 2, lado), (lado, r * 2))):
            lx, lz = _meio(lx), _meio(lz)
            m.box("root", f"{self.nome}_{s}{j}", (cx - lx / 2, y, cz - lz / 2), (cx + lx / 2, y + 0.5, cz + lz / 2),
                  _borda, inflate=e * (1 + j))


def _corda(m, nome, x, z, y0, y1):
    V.cord(m, nome, x, z, y0, y1, w=1.0, pitch=2.0)


def _no(m, nome, x, y, z, w=2.0, h=1.0):
    m.box("root", nome, (x - w / 2, y, z - w / 2), (x + w / 2, y + h, z + w / 2), V.cord_paint("x", pitch=2.0))


def _alca(m, nome, x, z, y):
    """Argola de corda no alto (no chão)."""
    _corda(m, f"{nome}_e", x - 1.0, z, y, y + 1.5)
    _corda(m, f"{nome}_d", x + 1.0, z, y, y + 1.5)
    m.box("root", f"{nome}_t", (x - 1.5, y + 1.5, z - 0.5), (x + 1.5, y + 2.5, z + 0.5), V.cord_paint("x", pitch=2.0))


def _pendura(m, nome, x, z, topo):
    _no(m, f"{nome}_no", x, topo, z)
    _corda(m, f"{nome}_fio", x, z, topo + 1.0, 16.0)


CONE = [(2.5, 4.5, 1), (2.5, 4.0, 2), (2.5, 3.5, 2), (2.0, 3.0, 2), (2.0, 2.5, 1), (2.0, 2.0, 1), (1.5, 1.5, 0)]
BOJO = [(2.0, 3.5, 0), (2.5, 5.0, 1), (3.0, 5.5, 2), (2.5, 5.0, 1), (2.0, 3.5, 0), (1.5, 3.0, 0)]
MAIOR = [(3.0, 3.5, 1), (3.0, 3.0, 2), (2.5, 2.5, 1), (2.5, 1.5, 0)]
MENOR = [(2.5, 3.0, 2), (2.0, 2.5, 1), (2.0, 1.5, 0)]


def _vara(m, x0, x1, z, y):
    """Vara atravessada, pendurada pelo meio."""
    m.box("root", "vara", (x0, y, z - 0.75), (x1, y + 1.0, z + 0.75), M.madeira("x", tom=2.6, seed=7, molhado=0))
    _no(m, "vara_no", 0.0, y - 0.25, z, 2.0, 1.5)
    _corda(m, "vara_fio", 0.0, z, y + 1.0, 16.0)


def cone(m, teto):
    c = Cesto(m, "c", 0.0, 0.0, 0.0, CONE[:-1] if teto else CONE, fogo_y=4.5)
    if teto:
        _pendura(m, "c", 0.0, 0.0, c.topo)
    else:
        _alca(m, "c", 0.0, 0.0, c.topo)


def barriguda(m, teto):
    c = Cesto(m, "c", 0.0, 0.0, 0.5 if teto else 0.0, BOJO, fogo_y=5.5)
    if teto:
        _pendura(m, "c", 0.0, 0.0, c.topo)
    else:
        _alca(m, "c", 0.0, 0.0, c.topo)


def par(m, teto):
    a = Cesto(m, "a", -3.5, 1.0, 1.0 if teto else 0.0, MAIOR, fogo_y=4.0)
    b = Cesto(m, "b", 4.0, -1.5, 3.5 if teto else 0.0, MENOR, fogo_y=3.0, atraso=0.43)
    if teto:
        _vara(m, -5.0, 5.0, 0.0, 14.0)
        for n, c, x, z in (("a", a, -3.5, 1.0), ("b", b, 4.0, -1.5)):
            _no(m, f"{n}_no", x, c.topo, z, 1.5)
            if c.topo + 1.0 < 14.0:
                _corda(m, f"{n}_fio", x, z * 0.4, c.topo + 1.0, 14.0)
    else:
        _alca(m, "a", -3.5, 1.0, a.topo)
        _no(m, "b_no", 4.0, b.topo, -1.5, 1.5)


def _tubo(m, piv, yc, roll):
    """Cesto comprido deitado ao longo do X, de seção quadrada, todo girado em volta de `piv`."""
    rot = (0.0, 0.0, roll)
    luz = _miolo(piv[0] + 6.5, yc, piv[2], 0.2)
    secoes = [(0.0, 2.5, 2.0, 0), (2.5, 4.0, 3.0, 2), (6.5, 3.5, 3.5, 2), (10.0, 2.5, 2.5, 1), (12.5, 1.5, 1.5, 0)]
    for i, (a, comp, r, aberto) in enumerate(secoes):
        x0, x1 = piv[0] + a, piv[0] + a + comp
        p = _trama(aberto)

        def chapa(s, frm, to):
            m.card("root", f"t{i}{s}", frm, to, p, pivot=piv, rot=rot)

        chapa("n", (x0, yc - r, piv[2] - r), (x1, yc + r, piv[2] - r))
        chapa("s", (x0, yc - r, piv[2] + r), (x1, yc + r, piv[2] + r))
        chapa("c", (x0, yc + r, piv[2] - r), (x1, yc + r, piv[2] + r))
        chapa("b", (x0, yc - r, piv[2] - r), (x1, yc - r, piv[2] + r))
        a_luz = max(1.0, r * 2 - 1.5)
        m.box("root", f"t{i}luz", (x0, yc - a_luz / 2, piv[2] - a_luz / 2), (x1, yc + a_luz / 2, piv[2] + a_luz / 2), luz,
              pivot=piv, rot=rot, tags=("glow",), inflate=(i % 3) / 128)
        # o aro na emenda de cada trecho
        rr = max(r, secoes[i - 1][2]) if i else r
        for s, frm, to in (("c", (x0, yc + rr - 0.5, piv[2] - rr), (x0 + 0.5, yc + rr, piv[2] + rr)),
                           ("b", (x0, yc - rr, piv[2] - rr), (x0 + 0.5, yc - rr + 0.5, piv[2] + rr)),
                           ("n", (x0, yc - rr + 0.5, piv[2] - rr), (x0 + 0.5, yc + rr - 0.5, piv[2] - rr + 0.5)),
                           ("s", (x0, yc - rr + 0.5, piv[2] + rr - 0.5), (x0 + 0.5, yc + rr - 0.5, piv[2] + rr))):
            m.box("root", f"t{i}aro{s}", frm, to, _borda, pivot=piv, rot=rot, inflate=(1 if s in "cb" else -1) / 64)
    fim = piv[0] + 14.0
    m.box("root", "bico", (fim, yc - 1.5, piv[2] - 1.5), (fim + 1.0, yc + 1.5, piv[2] + 1.5), _borda,
          pivot=piv, rot=rot, inflate=1 / 32)
    a = math.radians(roll)

    def ponto(dx, dy):
        """Ponto do tubo (dx ao longo, dy do eixo) depois do giro."""
        y = yc + dy - piv[1]
        return (piv[0] + dx * math.cos(a) - y * math.sin(a), piv[1] + dx * math.sin(a) + y * math.cos(a))
    return ponto


def tombada(m, teto):
    if not teto:
        _tubo(m, (-8.0, 0.0, 0.0), 2.5, 22.5)
        L.seixo(m, "p", 4.0, 0.0, 0.5, 7.5, 3.5, 9.0, L.PARDA, musgo=0.4, seed=3)
        L.seixo(m, "q", 4.5, 3.5, 0.0, 5.0, 2.5, 6.0, L.CINZA, rot=(0, 22.5, 0), seed=5)
        return
    ponto = _tubo(m, (-7.0, 2.5, 0.0), 4.5, 22.5)
    _vara(m, -5.5, 5.5, 0.0, 14.0)
    for n, (dx, r) in enumerate(((3.5, 3.0), (11.0, 2.5))):
        x, y = ponto(dx, r)
        y = math.floor(y * 2) / 2 - 0.5
        _no(m, f"n{n}", x, y, 0.0, 1.5)
        if y + 1.0 < 14.0:
            _corda(m, f"f{n}", x, 0.0, y + 1.0, 14.0)


def model(m, face, variant):
    (cone, barriguda, par, tombada)[variant](m, face == "ceiling")
