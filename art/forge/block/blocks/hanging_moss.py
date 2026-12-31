"""Musgo pendente: a barba de musgo dos galhos do salgueiro e dos beirais de telhado de musgo do Vau.

Ponto focal: a borda de baixo, rasgada em mechas que afinam. É MASSA fosca: cada véu é um pano feito de mechas largas e
encostadas, de tom chapado, com um lado na luz e outro na sombra. A cortina de salgueiro é folha separada; a raiz, madeira.

Seis véus (VEUS), cada um num giro e numa profundidade: cinco em volta e um só, escuro, por dentro. A emenda: o fundo de
cada véu (`longa`) cruza y = 0 e y = 16 com a mesma largura, lugar e tom, e duas mechas (`_borda`) atravessam a borda iguais
em toda variante e parte, desenhadas em y e em y + 16. As mechas do miolo são sorteadas.
`top` e `single` têm a saia curta e larga e, por trás dela, o tufo em caixas junto do teto, que é o que se vê de baixo.
"""
import numpy as np

from forge.core import Paint, hash01 as _hash01

META = dict(name="Musgo Pendente", name_en="Hanging Moss", kind="pillar", variants=3, collision=False, sound="grass",
            k=2, texture=128)

# verde-oliva acinzentado e fosco, do fundo da massa à ponta seca
MUSGO = np.array([(41, 48, 31), (58, 67, 41), (78, 88, 53), (100, 110, 67), (124, 132, 85), (149, 153, 107)], float)
hash01 = np.vectorize(_hash01, otypes=[float], excluded={"seed"})
K = 2

# x, z, plano, giro, largura do card, mecha comprida: (posição no card, largura na borda, tom)
VEUS = [
    (-3.7, -4.5, "z", 22.5, 10, (-0.5, 3.5, 3.0)),
    (3.7, -4.0, "z", -22.5, 10, (0.5, 3.0, 2.4)),
    (-5.0, 2.5, "x", 22.5, 10, (0.5, 3.0, 2.0)),
    (5.0, 3.0, "x", -22.5, 10, (-0.5, 3.5, 2.8)),
    (0.0, 5.0, "z", 0.0, 12, (1.0, 3.0, 2.4)),
    (0.5, -0.5, "z", 45.0, 8, (-1.5, 2.5, 1.4)),
]
# onde a mecha comprida de cada véu acaba, por variante
PONTAS = [(1.0, 6.5, 4.0, 8.0, 2.5, 5.0), (7.0, 2.0, 8.5, 0.5, 5.5, 3.0), (4.5, 8.0, 1.5, 5.0, 0.5, 7.0)]


class Veu:
    """Um card numa grade de texels (linha 0 = y 0). As mechas pintam de trás para a frente."""

    def __init__(self, w, h=16):
        self.rgb = np.zeros((h * K, w * K, 3))
        self.a = np.zeros((h * K, w * K), bool)
        yy, xx = np.mgrid[0:h * K, 0:w * K]
        self.x, self.y = (xx + 0.5) / K - w / 2, (yy + 0.5) / K

    def pinta(self, d, meia, tom, luz):
        """d: distância com sinal ao meio da mecha; meia: meia largura em cada altura."""
        on = np.abs(d) <= meia
        i = tom - np.where((d * luz < 0.45 - meia) & (meia > 0.7), 0.9, 0.0)       # um texel de sombra num lado só
        self.rgb[on] = MUSGO[np.clip(np.round(i), 0, 5).astype(int)][on]
        self.a |= on

    def mecha(self, cx, topo, fim, w, tom, curva=0.0, luz=1):
        """Mecha em gota comprida: nasce estreita e escura debaixo da de cima, engrossa e afina até 1 texel claro."""
        t = np.clip((topo - self.y) / max(topo - fim, 0.1), 0, 1)
        meia = w / 2 * (0.5 + 0.5 * np.clip(t / 0.3, 0, 1)) * (1 - t ** 1.5) + 0.26 * (t > 0.4)
        meia = np.where((self.y > topo) | (self.y < fim), -1, meia)
        c = cx + curva * np.sin(t * 2.6)
        self.pinta(self.x - c, meia, tom + np.where(t > 0.75, 0.6, np.where(t < 0.18, -0.8, 0)), luz)

    def longa(self, cx, w, tom, fim, amp):
        """O fundo que cruza o bloco e segura as mechas. fim: None (segue) ou a altura da ponta."""
        y = self.y
        meio = np.sin(np.pi * np.clip((y - 2) / 12, 0, 1)) ** 2
        meia = w / 2 - 0.3 * meio
        if fim is not None:
            t = np.clip((16 - y) / (16 - fim), 0, 1)
            meia = np.where(y < fim, -1, meia * (1 - np.clip((t - 0.2) / 0.8, 0, 1) ** 1.4) + 0.26)
        self.pinta(self.x - cx - amp * meio, meia, tom + 0 * y, 0)


def _borda(q):
    """As mechas do véu q que atravessam a borda: (posição, topo, fim, largura, tom, curva)."""
    u, w, tom = VEUS[q][5]
    s = 1 if q % 2 else -1
    j = q * 0.37 % 1
    return [(u + s * 0.9, 4.6 - 2 * j, -3.0 - 2 * j, 2.4, tom, s * 0.5), (u - s * 0.8, 1.6 - j, -6.5 + j, 2.2, tom + 0.4, -s * 0.4)]


def _veu(q, part, variant):
    x, z, eixo, giro, w, (u, lw, tom) = VEUS[q]
    r = np.random.default_rng([q, variant, {"middle": 0, "top": 1, "base": 2, "single": 3}[part], 23])
    v = Veu(w)
    alto, baixo = part in ("top", "single"), part in ("base", "single")
    luz = 1 if q % 2 else -1
    fim = PONTAS[variant][q] if baixo else None
    if alto:                                                    # a saia de trás, escura e larga
        for cx in np.arange(-w / 2 + 1.2, w / 2 - 0.6, 1.9):
            v.mecha(cx + r.uniform(-0.3, 0.3), 17.5, 5.5 + abs(cx - u) * 0.9 + r.uniform(0, 3.0), 2.6, tom - 1.0, r.uniform(-0.4, 0.4), luz)
    v.longa(u, lw - 1.0, tom - 1.0, fim + 2.5 if baixo else None, r.uniform(-0.5, 0.5))
    lista = [] if baixo else _borda(q)
    if not alto:
        lista += [(c, a + 16, b + 16, *resto) for c, a, b, *resto in _borda(q)]
    if baixo:                                                   # a mecha que chega mais embaixo
        lista.append((u, min(15.0, fim + 9.5), fim, 2.2, tom + 0.2, r.uniform(-0.5, 0.5)))
    y, s = r.uniform(13.5, 15.5), r.choice((-1, 1))
    while y > (fim + 4 if baixo else 6.0):                      # as do miolo, uma de cada lado, nunca iguais
        chao = fim if baixo else 0.3
        comp = r.uniform(7.5, 12.0)
        fino = min(1.0, 0.55 + (y - fim) * 0.05) if baixo else 1.0
        lista.append((u + s * r.uniform(0.3, 1.5) * fino, y, max(chao + (r.uniform(0.5, 4.0) if baixo else 0), y - comp),
                      r.uniform(1.8, 2.6) * fino, tom + r.choice((-0.4, 0.1, 0.5)),
                      s * r.uniform(0.0, 0.7)))
        y, s = y - r.uniform(2.0, 3.4), -s
    for a in sorted(lista, key=lambda a: a[1]):                 # a de cima cobre o pé da de baixo
        v.mecha(*a, luz)
    if alto:                                                    # a saia da frente: comprimentos bem diferentes
        for cx in np.arange(-w / 2 + 1.4, w / 2 - 0.8, 2.3):
            v.mecha(cx + r.uniform(-0.5, 0.5), 17.5, 3.5 + abs(cx - u) * 0.9 + r.uniform(0, 5.0), r.uniform(1.9, 2.7), tom + r.choice((-0.3, 0.1, 0.5)),
                    r.uniform(-0.6, 0.6), luz)
    return v


def _tinta(v, eixo):
    def fn(c):
        lo = c["cube"].frm
        iu = np.floor((c["X" if eixo == "z" else "Z"] - lo[0 if eixo == "z" else 2]) * K + 1e-6).astype(int)
        iy = np.floor(c["Y"] * K + 1e-6).astype(int)
        iu, iy = np.clip(iu, 0, v.a.shape[1] - 1), np.clip(iy, 0, v.a.shape[0] - 1)
        return Paint(rgb=v.rgb[iy, iu], alpha=v.a[iy, iu].astype(float))
    fn._face = True
    return fn


def almofada(seed, tom):
    """O tufo: mechas curtas de tom chapado; o fundo, que se vê de baixo, perde os cantos."""
    def fn(c):
        X, Y, Z = (np.asarray(c[i], float) for i in "XYZ")
        lo, hi = c["cube"].frm, c["cube"].to
        f = c["face"]
        if f in ("up", "down"):
            g = hash01(np.floor((X + 0.5 * np.floor(Z)) / 1.5), np.floor(Z / 1.5), seed)
            dx, dz = np.minimum(X - lo[0], hi[0] - X), np.minimum(Z - lo[2], hi[2] - Z)
            r = hash01(np.floor(X * 2), np.floor(Z * 2), seed + 1)
            al = (dx + dz > 1.3) & ((np.minimum(dx, dz) > 0.5) | (r > 0.45))
            i = tom - 0.5 + np.where(g < 0.3, -0.9, np.where(g > 0.7, 0.9, 0.0))
        else:
            a = X if f in ("north", "south") else Z
            g = hash01(np.floor(a), "nsew".index(f[0]), seed)
            al = np.ones(a.shape)
            i = tom + np.where(g < 0.3, -0.9, np.where(g > 0.7, 0.8, 0.0)) - np.where(Y > 15.2, 0.7, 0)
        return Paint(rgb=MUSGO[np.clip(np.round(i), 0, 5).astype(int)], alpha=np.asarray(al, float))
    fn._face = True
    return fn


# x, z, largura x, altura, largura z, giro em y, tom
TUFOS = [(-3.0, -2.5, 4.0, 2.5, 3.0, 22.5, 2.4), (0.5, -2.5, 3.5, 1.5, 3.0, 45.0, 2.0), (3.5, -1.5, 3.5, 3.0, 3.0, -22.5, 2.2),
         (-3.0, 1.0, 3.0, 3.0, 4.0, -22.5, 2.0), (0.0, 0.0, 4.0, 4.0, 3.5, 22.5, 1.6), (3.0, 2.5, 3.0, 2.0, 4.0, 22.5, 2.4),
         (-1.0, 3.0, 4.0, 2.5, 3.0, -22.5, 2.2), (0.5, 0.5, 2.5, 5.5, 2.0, 0.0, 1.8)]


def model(m, part, variant):
    for q, (x, z, eixo, giro, w, _) in enumerate(VEUS):
        v = _veu(q, part, variant)
        y0 = np.floor(np.argmax(v.a.any(1)) / K)
        a, b = ((x - w / 2, y0, z), (x + w / 2, 16, z)) if eixo == "z" else ((x, y0, z - w / 2), (x, 16, z + w / 2))
        m.box("root", f"veu{q}", a, b, _tinta(v, eixo), pivot=(x, 8, z), rot=(0, giro, 0))
    if part in ("top", "single"):
        for i, (x, z, w, h, d, giro, tom) in enumerate(TUFOS):
            m.box("root", f"tufo{i}", (x - w / 2, 16 - h, z - d / 2), (x + w / 2, 16, z + d / 2), almofada(i + 7 * variant, tom),
                  pivot=(x, 16, z), rot=(0, giro, 0))
