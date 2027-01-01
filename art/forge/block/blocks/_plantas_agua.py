"""O que as plantas da água do Vau têm em comum: a chapa recortada (fitas desenhadas numa grade de texels) e a fita
em trechos inclinados. Usado por `marsh_tussock`, `glowing_waterweed` e `floating_petals`.

O modelo do jogo só gira cada caixa num eixo, em passos de 22,5 graus. Daí os dois jeitos de fazer uma lâmina:
  nos eixos (N, L, S, O)   fita em trechos que se inclinam de verdade (`fita`): dá volume visto de cima;
  nas diagonais            chapa em pé num giro qualquer, com o arco desenhado por alfa (`Tela` + `chapa`).
"""
import math

import numpy as np

from forge.block.blocks.blooming_lily import plate
from forge.core import Paint


def meio(v):
    return max(0.5, round(v * 2) / 2)


class Tela:
    """O desenho de uma chapa: colunas = largura (u de -w/2 a w/2), linhas = v de 0 a h."""

    def __init__(self, k, w, h):
        self.k, self.w, self.h = k, w, h
        self.rgb = np.zeros((int(h * k), int(w * k), 3))
        self.a = np.zeros((int(h * k), int(w * k)), bool)
        yy, xx = np.mgrid[0:int(h * k), 0:int(w * k)]
        self.x, self.y = (xx + 0.5) / k - w / 2, (yy + 0.5) / k

    def linha(self, xs, ys, meia, cores):
        """Fita ao longo da curva (xs, ys). meia(t) = meia largura em px; cores(t, lado) = rgb (t: 0 no pé)."""
        n = len(xs)
        t = np.linspace(0, 1, n)
        d2 = (self.x[..., None] - xs - 0.01) ** 2 + (self.y[..., None] - ys) ** 2
        j = d2.argmin(-1)
        d, tt = np.sqrt(d2.min(-1)), t[j]
        mask = d <= meia(tt)
        dx, dy = np.gradient(xs), np.gradient(ys)
        lado = np.sign((self.x - xs[j]) * dy[j] - (self.y - ys[j]) * dx[j])
        rgb = cores(tt, lado)
        self.rgb[mask] = rgb[mask]
        self.a |= mask


def chapa(m, nome, tela, x, z, giro, y0=0.0, tags=("noshade",)):
    """Chapa em pé com o desenho de `tela`, centrada em (x, z), virada `giro` graus (0 = larga em X, 90 = em Z;
    o sentido é o do jogo: anti-horário visto de cima)."""
    g = ((giro + 45.0) % 180.0) - 45.0                       # -45 .. 135
    virada = int(round((giro - g) / 180.0)) % 2              # meia volta a menos: o +u da tela troca de ponta
    eixo = "x"
    if g > 45.0:
        eixo, g = "z", g - 90.0
    w, h = tela.w, tela.h
    if eixo == "x":
        a, b = (x - w / 2, y0, z), (x + w / 2, y0 + h, z)
    else:
        a, b = (x, y0, z - w / 2), (x, y0 + h, z + w / 2)
    centro = x if eixo == "x" else z

    def fn(c):
        u = np.asarray(c["X" if eixo == "x" else "Z"], float) - centro
        if eixo == "z":
            u = -u                                           # girada de 90, o +u da tela fica no norte
        if virada:
            u = -u
        iu = np.clip(np.floor((u + w / 2) * tela.k + 1e-6).astype(int), 0, tela.a.shape[1] - 1)
        iv = np.clip(np.floor((np.asarray(c["Y"], float) - y0) * tela.k + 1e-6).astype(int), 0, tela.a.shape[0] - 1)
        return Paint(rgb=tela.rgb[iv, iu], alpha=tela.a[iv, iu].astype(float))
    fn._face = True
    kw = dict(pivot=(x, y0, z), rot=(0.0, g, 0.0)) if abs(g) > 1e-6 else {}
    return m.box("root", nome, a, b, fn, tags=tags, **kw)


def fita(m, nome, passo, pe, trechos, pintura, largura=1.0, grossura=0.5, y=0.0, rho=0.0, tags=("noshade",),
         folga=0.5, inflate=0.0):
    """Fita em trechos num plano vertical, saindo de pe = (x, z) para o rumo `passo` (0 norte, 4 leste, 8 sul, 12 oeste).
    trechos = [(inclinação em graus, comprimento)]; 90 = a prumo, 0 = deitado, negativo = caindo. Só os passos dos
    quatro eixos aceitam inclinação. pintura(t, s, a, c) -> (rgb, alfa ou None), t de 0 a 1 na fita inteira.
    Devolve (rho, y) da ponta."""
    total = sum(p[1] for p in trechos)
    s0 = 0.0
    for i, (e, comp) in enumerate(trechos):
        a = math.radians(e)
        volta = folga if i else 0.0

        def paint(s, lado, up, c, s0=s0, volta=volta):
            t = np.clip((s - volta + s0) / total, 0.0, 1.0)
            rgb, alfa = pintura(t, s - volta + s0, lado, c)
            return Paint(rgb=rgb, alpha=alfa)
        plate(m, f"{nome}{i}", pe, passo, rho - volta * math.cos(a), y - volta * math.sin(a), comp + volta,
              largura, e, paint, thick=grossura, tags=tags, inflate=inflate - 0.004 * i if grossura else 0.0)       # chapa não encolhe
        rho += math.cos(a) * comp
        y += math.sin(a) * comp
        s0 += comp
    return rho, y


def tons(cores, i):
    """cores[i] com i arredondado: poucos tons chapados, sem degradê."""
    R = np.array(cores, float)
    return R[np.clip(np.round(i), 0, len(R) - 1).astype(int)]
