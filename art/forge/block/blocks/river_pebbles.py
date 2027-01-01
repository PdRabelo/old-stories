"""Seixos do Rio: um punhado de pedras roladas, achatadas, encostadas, com uma maior que manda.

Cada seixo é um pé recuado e molhado, o corpo em duas caixas cruzadas (a quina sai comida) e uma tampa menor fora do
centro; os grandes ganham uma caixa girada 45 graus. Um só leva o detalhe: o veio claro de quartzo.

Desenhos (`look`): 0 três soltas, 1 punhado, 2 faixa, 3 pilha equilibrada, 4 laje com uma pedra encostada.
"""
import numpy as np

from forge.block.blocks._margem import EPS
from forge.core import Paint

META = dict(name="Seixos do Rio", name_en="River Pebbles", kind="shape", faces=["floor"], k=2, texture=128,
            looks=["soltas", "punhado", "faixa", "pilha", "laje"], sound="stone", collision=False, outline="bounds",
            quantize="lab", max_colors=40,
            desc="Pedras que o rio rolou até ficarem lisas, ainda molhadas por baixo.")

# molhado, sombra, corpo, alto, brilho
CINZA = np.array([(62, 58, 55), (96, 90, 83), (124, 117, 106), (146, 139, 126), (167, 160, 146)], float)
PARDA = np.array([(64, 55, 47), (100, 87, 72), (130, 115, 95), (153, 137, 114), (173, 158, 134)], float)
VERDE = np.array([(50, 55, 49), (81, 88, 76), (107, 113, 97), (129, 134, 115), (150, 154, 133)], float)
FERRUGEM = np.array([(66, 48, 39), (101, 72, 55), (131, 95, 71), (153, 115, 87), (173, 137, 108)], float)
ESCURA = np.array([(45, 44, 45), (68, 66, 66), (90, 87, 84), (110, 106, 101), (131, 126, 118)], float)
QUARTZO = np.array([(136, 130, 121), (170, 164, 151), (190, 184, 171)], float)


def pedra(ramp, y0, y1, veio=None, mancha=None):
    """y0..y1: altura da pedra no mundo. Escuro e úmido embaixo, claro em cima, sem grão."""
    def fn(c):
        wx, wy, wz = (np.asarray(c[a], float) for a in ("wx", "wy", "wz"))
        n = np.asarray(c["n"], float)
        alt = (wy - y0) / max(y1 - y0, 0.5)
        if n[1] > 0.7:
            i = np.full(wx.shape, 3)
            X, Z = np.asarray(c["X"], float), np.asarray(c["Z"], float)
            lo, hi = c["cube"].frm, c["cube"].to
            borda = (X - lo[0] < 0.5) | (Z - lo[2] < 0.5)                  # a luz pega a quina do noroeste
            i = np.where(borda & (alt > 0.8), 4, i)
        elif n[1] < -0.7:
            i = np.zeros(wx.shape, int)
        else:
            i = np.where(alt > 0.62, 3, 2)
            i = np.where(alt < 0.42, 1, i)
        molha = y0 + min(1.0, (y1 - y0) * 0.35)
        i = np.where((wy < molha) & (n[1] < 0.7), 0, i)
        rgb = ramp[i.astype(int)]
        if mancha is not None:
            mx, mz, r = mancha
            m = (np.hypot(wx - mx, (wz - mz) * 1.4) < r) & (alt > 0.4)
            rgb = np.where(m[..., None], FERRUGEM[np.clip(i, 0, 4).astype(int)], rgb)
        if veio is not None:
            vx, vz = veio
            d = (wx - vx) * 0.5 + (wz - vz) * 0.87 + 0.25 * np.sin((wx - vx) * 0.7)
            m = (np.abs(d) < 0.27) & (alt > 0.3)
            rgb = np.where(m[..., None], QUARTZO[np.where(n[1] > 0.7, 2, np.where(alt > 0.6, 1, 0))], rgb)
        return Paint(rgb=rgb)
    fn._face = True
    return fn


class Punhado:
    def __init__(self, m):
        self.m, self.n = m, 0

    def seixo(self, x, z, lx, lz, h, ramp, giro=0.0, y=0.0, topo=(0.0, 0.0), veio=False, mancha=False, tomba=0.0):
        """Uma pedra de lx por lz e h de altura, com o pé em y. tomba = graus em volta de Z (encostada)."""
        m, n = self.m, self.n
        self.n += 1
        p = pedra(ramp, y, y + h, (x, z) if veio else None, (x + lx * 0.2, z - lz * 0.1, lx * 0.28) if mancha else None)
        pivot = (x, y + 0.5, z)
        rot = (0.0, 0.0, tomba) if tomba else (0.0, giro, 0.0)
        e = EPS * (n % 4)

        def caixa(nome, w, d, a, b, dx=0.0, dz=0.0, r=rot, inf=e):
            m.box("root", f"s{n}{nome}", (x + dx - w / 2, a, z + dz - d / 2), (x + dx + w / 2, b, z + dz + d / 2), p,
                  pivot=pivot, rot=r, inflate=inf)

        grande = min(lx, lz) >= 3.5 and h >= 2
        if h >= 1.5:
            caixa("pe", lx - 1.5 if lx > 3 else lx - 1, lz - 1.5 if lz > 3 else lz - 1, y, y + 0.5, inf=0.0)
            base, alto = y + 0.5, y + h - 0.5
        else:
            base, alto = y, y + h - 0.5
        corte = 2.0 if grande else 0.5
        if grande:
            alto = y + h - 1.0
        caixa("a", lx, lz - corte, base, alto)
        caixa("b", lx - corte, lz, base, alto, inf=e + EPS * 0.5)
        tx, tz = topo
        caixa("t", max(1.0, lx - 1.0 - (1.0 if grande else 0.0)), max(1.0, lz - 1.0 - (1.0 if grande else 0.0)), alto,
              alto + 0.5, tx, tz, inf=e + EPS * 0.25)
        if grande:                                                        # o lombo: um segundo degrau, fora do centro
            caixa("u", np.floor(lx * 0.5 * 2) / 2, np.floor(lz * 0.5 * 2) / 2, alto + 0.5, y + h, tx - 0.5, tz + 0.5,
                  inf=e + EPS * 0.75)
        if grande and not tomba:
            lado = np.floor(min(lx, lz) * 0.78 * 2) / 2
            outro = giro - 45 if giro > 0 else giro + 45
            caixa("c", lado, lado, base + 0.25, alto - 0.25, r=(0.0, outro, 0.0), inf=EPS * 5)


def model(m, face, variant):
    s = Punhado(m).seixo
    if variant == 0:                                                      # três soltas
        s(-2.5, -1.0, 7.0, 5.5, 3.0, CINZA, 22.5, topo=(-0.5, 0.0), veio=True)
        s(4.0, 2.5, 4.0, 3.5, 2.0, VERDE, -22.5)
        s(2.0, -4.5, 2.5, 2.0, 1.0, PARDA, 45.0)
    elif variant == 1:                                                    # punhado
        s(-0.5, 0.0, 8.0, 6.5, 4.0, PARDA, -22.5, topo=(0.5, -0.5), veio=True)
        s(5.0, -2.0, 4.5, 4.0, 2.0, CINZA, 22.5)
        s(-5.0, -2.5, 3.5, 4.0, 2.0, ESCURA, 0.0)
        s(-4.0, 4.0, 5.0, 3.5, 1.5, VERDE, 22.5)
        s(2.0, 5.0, 3.5, 3.0, 2.0, CINZA, -45.0, mancha=True)
        s(1.5, -5.0, 3.0, 2.5, 1.0, CINZA, 0.0)
        s(6.0, 2.5, 2.0, 2.0, 1.0, FERRUGEM, 45.0)
        s(-6.5, 1.0, 2.0, 1.5, 1.0, PARDA, -22.5)
    elif variant == 2:                                                    # faixa cheia, na diagonal
        s(-1.0, 0.5, 7.0, 5.0, 3.0, CINZA, 22.5, topo=(-0.5, 0.5), veio=True)
        s(5.0, -3.0, 5.0, 4.0, 2.0, PARDA, 45.0)
        s(-6.0, 3.5, 4.5, 4.0, 2.5, ESCURA, -22.5)
        s(1.5, -4.0, 3.5, 3.0, 1.5, VERDE, 0.0)
        s(3.5, 2.0, 4.0, 3.0, 1.5, CINZA, -22.5, mancha=True)
        s(-3.5, -3.0, 3.0, 2.5, 1.0, PARDA, 22.5)
        s(-2.0, 5.0, 3.0, 2.5, 1.5, CINZA, 45.0)
        s(6.5, 0.5, 2.5, 2.0, 1.0, CINZA, 0.0)
        s(7.0, -6.0, 2.0, 2.0, 1.0, VERDE, 22.5)
        s(-6.5, -0.5, 2.0, 2.0, 1.0, FERRUGEM, -45.0)
        s(-6.5, 7.0, 2.0, 1.5, 0.5 + 0.5, CINZA, 22.5)
        s(1.5, 3.5, 2.0, 1.5, 1.0, ESCURA, 45.0)
    elif variant == 3:                                                    # alguém empilhou três
        s(-0.5, 0.5, 8.0, 7.0, 3.0, ESCURA, 22.5)
        s(0.25, 0.0, 5.5, 5.0, 2.5, PARDA, -22.5, y=3.0, topo=(-0.5, 0.0), veio=True)
        s(-0.25, 0.5, 3.5, 3.0, 2.0, CINZA, 22.5, y=5.5)
        s(5.5, -3.0, 3.5, 3.0, 1.5, CINZA, 45.0)
        s(-5.5, -3.5, 2.5, 2.0, 1.0, VERDE, -22.5)
        s(4.0, 5.0, 2.0, 2.0, 1.0, FERRUGEM, 0.0)
    else:                                                                 # laje chata e uma encostada
        s(1.0, 0.5, 9.0, 7.5, 2.0, VERDE, -22.5, topo=(0.5, 0.5))
        s(-4.0, 0.0, 5.5, 4.5, 2.0, CINZA, y=0.75, tomba=22.5, veio=True)
        s(5.0, -4.5, 3.5, 3.0, 2.0, PARDA, 22.5, mancha=True)
        s(-2.0, -5.0, 2.5, 2.0, 1.0, CINZA, 0.0)
        s(6.0, 5.0, 2.0, 2.0, 1.0, ESCURA, 45.0)
