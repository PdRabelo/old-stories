"""Junco: a touceira da margem do Vau, de 1 a 4 blocos, com o pé no rio.

Ponto focal: a taboa (espiga marrom, em caixas), só no topo e em alturas desencontradas. O resto é fundo: colmos finos e
folhas em fita que sobem, vergam e tombam na ponta.

Sete cards por bloco (CARDS), espalhados em volta do centro e cada um num giro próprio, sem X no meio. No topo, cards
inclinados (LEQUE) jogam folhas para fora: é o que dá volume a quem olha de cima.

A emenda. Cada fita cruza y = 0 e y = 16 no mesmo lugar do card e com a mesma inclinação, e em três cards uma folha
verga por cima da borda (desenhada em y e em y - 16). Isso é igual em toda variante e parte; entre as bordas, tudo é sorteado. Os
três colmos das taboas (COLMOS) também não mudam de lugar.
"""
import numpy as np

from forge.core import Paint

META = dict(name="Junco", name_en="River reed", kind="pillar", variants=3, collision=False, waterlog=True,
            sound="grass", k=2, texture=256)

FOLHA = np.array([(27, 44, 33), (42, 66, 43), (62, 90, 53), (86, 115, 65), (113, 140, 80), (142, 163, 99)], float)
SECA = np.array([(54, 54, 36), (76, 74, 47), (99, 95, 59), (121, 115, 73), (143, 136, 90)], float)
PE = np.array([(32, 38, 31), (44, 48, 35), (62, 62, 43), (84, 80, 55), (104, 102, 70)], float)      # bainha molhada
TABOA = np.array([(46, 31, 24), (66, 44, 32), (86, 58, 41), (107, 75, 53), (128, 94, 68)], float)

# x, z, plano, giro em y, fitas: (posição na borda, inclinação na borda, largura, tom)
CARDS = [
    (-3.6, -3.2, "z", 22.5, [(-2.2, -0.14, 1.0, 2.2), (1.2, 0.10, 0.5, 1.4)]),
    (3.4, -4.0, "z", -22.5, [(-1.6, -0.12, 1.0, 2.7), (1.5, 0.16, 1.0, 1.8)]),
    (-4.6, 2.0, "x", -22.5, [(-1.8, -0.16, 1.0, 1.7), (1.9, 0.12, 1.0, 2.6)]),
    (4.4, 1.6, "x", 22.5, [(-1.4, -0.12, 0.5, 1.5), (1.8, 0.16, 1.0, 2.9)]),
    (-1.0, 4.4, "z", -45.0, [(-1.4, -0.16, 1.0, 2.8), (1.8, 0.12, 0.5, 1.9)]),
    (1.5, 0.8, "z", 45.0, [(-2.0, -0.14, 1.0, 1.3), (1.0, 0.14, 1.0, 2.0)]),
    (-1.2, -0.8, "x", 0.0, [(-1.6, -0.12, 1.0, 2.1), (1.7, 0.10, 1.0, 1.2)]),
]
# colmos de taboa: x, z, e por variante (altura do colmo, comprimento da espiga ou 0)
COLMOS = [(-2.6, 1.6, [(10.5, 5.0), (4.0, 4.5), (5.5, 0)]),
          (2.2, -1.8, [(5.5, 0), (8.5, 5.0), (10.0, 5.5)]),
          (3.0, 3.6, [(6.5, 4.5), (6.0, 4.0), (6.0, 0)])]
PORTE = (1.0, 0.72, 0.86)          # altura da copa de cada variante: o topo do juncal não fica aparado
PARTES = {"middle": 0, "top": 1, "base": 2, "single": 3}


class Tela:
    """O desenho de um card numa grade de texels: colunas = largura, linhas = y de y0 para cima."""

    def __init__(self, k, w, h=16):
        self.k, self.w, self.h = k, w, h
        self.rgb = np.zeros((h * k, w * k, 3))
        self.a = np.zeros((h * k, w * k), bool)
        yy, xx = np.mgrid[0:h * k, 0:w * k]
        self.x, self.y = (xx + 0.5) / k - w / 2, (yy + 0.5) / k

    def fita(self, x, y, larg, tom, rampa=FOLHA, ponta=True, pe=False, raiz=True):
        """Folha em fita ao longo da curva (x, y): dobrada no meio (um lado mais claro), pé escuro e ponta fina."""
        n = len(x)
        t = np.linspace(0, 1, n)
        dx, dy = np.gradient(x), np.gradient(y)
        d2 = (self.x[..., None] - x - 0.01) ** 2 + (self.y[..., None] - y) ** 2
        j = d2.argmin(-1)
        d, tt = np.sqrt(d2.min(-1)), t[j]
        meia = np.full(tt.shape, larg * 0.5)
        if ponta:
            meia = np.where(tt > 0.8, 0.27, meia)
        meia = np.maximum(meia, 0.27)
        mask = d <= meia
        lado = (self.x - x[j]) * dy[j] - (self.y - y[j]) * dx[j]
        i = tom + np.where((lado > 0) & (larg > 0.6), 0.55, 0.0)
        if ponta:
            i = i + np.where(tt > 0.72, 0.7, 0.0) - np.where((tt < 0.2) & raiz, 0.6, 0.0)
        i = np.clip(np.round(i), 0, len(rampa) - 1).astype(int)
        self.rgb[mask] = rampa[i[mask]]
        if pe:                                              # bainha: o pé muda de cor, molhado e pardo
            corte = pe + 1.2 * np.sin(self.x * 5.1 + tom * 3)
            m2 = mask & (self.y < corte)
            q = np.clip(np.round(self.y / corte * 2.6 + (lado > 0) * 0.8 - 0.3), 0, len(PE) - 1).astype(int)
            self.rgb[m2] = PE[q[m2]]
        self.a |= mask


def _arco(x0, y0, alto, lado, vao, queda, n=110):
    """Curva larga: sobe quase a prumo de (x0, y0), verga até `alto` e acaba `queda` px abaixo, `vao` px para o lado."""
    t = np.linspace(0, 1, n)
    fim = alto - queda
    # altura do ponto de controle para o alto da curva cair em `alto`
    c = y0 + (alto - y0) + np.sqrt(max((alto - y0) * (alto - fim), 0.0))
    x = x0 + lado * vao * (0.24 * t * (1 - t) + t ** 2)
    y = (1 - t) ** 2 * y0 + 2 * t * (1 - t) * c + t ** 2 * fim
    return x, y


def _passa(u, s, meio, n=90, y0=0.0, u0=None):
    """Fita que atravessa o bloco: na borda, sempre o mesmo lugar e a mesma inclinação."""
    y = np.linspace(y0, 16, n)
    x = u + s * 16 / (2 * np.pi) * np.sin(2 * np.pi * y / 16) + meio * np.sin(np.pi * y / 16) ** 2
    if u0 is not None:                                      # na base, as fitas se juntam no pé
        x = u0 + (x - u0) * (0.35 + 0.65 * np.clip(y / 11, 0, 1) ** 0.8)
    return x, y


def _desenha(f, c, part, variant):
    x, z, eixo, giro, fitas = CARDS[c]
    topo, base = part in ("top", "single"), part in ("base", "single")
    r = np.random.default_rng([c, variant, PARTES[part], 23])
    fixo = np.random.default_rng([c, 77])
    lim = f.w / 2 - 0.4
    # a folha que verga por cima da borda
    s = 1 if c % 2 else -1
    u = fixo.uniform(-1.5, 1.5)
    fx, fy = _arco(u, 5.0, 20.5 + fixo.uniform(-1.5, 1.5), s, min(fixo.uniform(4.5, 6.5), lim - s * u), 5.5)
    tb = fixo.uniform(2.6, 3.3)
    cruza = c in (0, 3, 4)
    if cruza and not topo:
        f.fita(fx, fy, 1.0, tb)
    if cruza and not base:
        f.fita(fx, fy - 16, 1.0, tb)
    # folhas que nascem e tombam dentro do bloco, abertas para fora da touceira
    for _ in range(1 if topo else r.choice((0, 1, 1, 2))):
        u, si = r.uniform(-1.5, 1.5), -s if cruza else r.choice((-1, 1))
        f.fita(*_arco(u, 0.0 if base else r.uniform(1.5, 5.0), r.uniform(8, 15) * (PORTE[variant] if topo else 1), si, min(r.uniform(4, 6.5), lim - si * u),
                      r.uniform(2, 5)), 1.0, r.uniform(2.0, 3.0), SECA if topo and r.random() < 0.3 else FOLHA, pe=4.0 if base else False)
    for q, (u, incl, larg, tom) in enumerate(fitas):
        pe = r.uniform(4.5, 7.5) if base else False
        if topo:
            si = np.sign(incl)
            ereta = r.random() < 0.3
            vao = min(r.uniform(0.8, 1.8) if ereta else r.uniform(3.0, 6.5), lim - si * u)
            alto = r.uniform(11.0, 15.0) if ereta else r.uniform(6.0, 11.5)
            alto *= PORTE[variant]
            ax, ay = _arco(u, 0.0, alto, si, vao, 0.0 if ereta else r.uniform(1.5, 5.0))
            if not base:                                    # sai da borda no mesmo rumo do bloco de baixo
                solta = np.where(np.arange(len(ay)) > ay.argmax(), 1.0, np.clip((ay - 1.0) / 4.0, 0, 1))
                ax = ax * solta + (u + incl * 16 / (2 * np.pi) * np.sin(2 * np.pi * ay / 16)) * (1 - solta)
            if base:
                ax = u * 0.4 + (ax - u * 0.4) * (0.35 + 0.65 * np.clip(ay / 11, 0, 1) ** 0.8)
            f.fita(ax, ay, larg, tom, pe=pe, raiz=base)
        else:
            f.fita(*_passa(u, incl, r.uniform(-1.3, 1.3), u0=u * 0.2 if base else None), larg, tom, ponta=False, pe=pe)


def _tinta(f, eixo, y0=0.0):
    def fn(c):
        lo = c["cube"].frm[0 if eixo == "z" else 2]
        iu = np.floor((c["X" if eixo == "z" else "Z"] - lo) * f.k + 1e-6).astype(int)
        iy = np.floor((c["Y"] - y0) * f.k + 1e-6).astype(int)
        iu, iy = np.clip(iu, 0, f.a.shape[1] - 1), np.clip(iy, 0, f.a.shape[0] - 1)
        return Paint(rgb=f.rgb[iy, iu], alpha=f.a[iy, iu].astype(float))
    fn._face = True
    return fn


def _card(m, nome, x, z, eixo, w, y0, h, f, rot, py):
    a, b = ((x - w / 2, y0, z), (x + w / 2, y0 + h, z)) if eixo == "z" else ((x, y0, z - w / 2), (x, y0 + h, z + w / 2))
    m.box("root", nome, a, b, _tinta(f, eixo, y0), pivot=(x, py, z), rot=rot)


# cards inclinados do topo: x, z, plano, inclinação (graus, para fora), largura
LEQUE = [(-0.5, -3.0, "z", -1), (1.0, 3.2, "z", 1), (3.2, -0.5, "x", 1), (-3.2, 0.8, "x", -1)]


def _leque(m, variant, part):
    for q, (x, z, eixo, fora) in enumerate(LEQUE):
        r = np.random.default_rng([q, variant, PARTES[part], 41])
        ang = 45.0 if (q + variant) % 2 else 22.5
        h = 9 if ang == 45 else 11
        f = Tela(m.k, 9, h)
        for _ in range(3):
            u, si = r.uniform(-1.8, 1.8), r.choice((-1, 1))
            f.fita(*_arco(u, 0.0, r.uniform(h * 0.6, h - 0.5) * PORTE[variant], si, r.uniform(0.8, 2.6), r.uniform(0, 2)), 1.0,
                   r.uniform(1.8, 3.0))
        rot = (fora * ang, 0, 0) if eixo == "z" else (0, 0, -fora * ang)
        _card(m, f"leque{q}", x, z, eixo, 9, 3.5, h, f, rot, 3.5)


def _pe(m, variant, part):
    """O pé da touceira: bainhas velhas e brotos curtos que fecham o vão entre os colmos."""
    for q, (x, z, eixo, giro) in enumerate([(-1.5, -2.6, "z", 0.0), (1.8, 2.4, "z", 22.5), (0.6, -0.4, "x", -45.0)]):
        r = np.random.default_rng([q, variant, PARTES[part], 59])
        f = Tela(m.k, 10, 9)
        for u in np.arange(-3.0, 3.1, 1.0):
            si = np.sign(u + r.uniform(-1, 1)) or 1
            f.fita(*_arco(u * 0.8, 0.0, r.uniform(3.5, 8.5), si, min(r.uniform(0.6, 2.4), 4.6 - si * u * 0.8), r.uniform(0, 1.5)),
                   1.0, r.uniform(1.0, 2.6), SECA if r.random() < 0.3 else FOLHA, pe=r.uniform(2.0, 4.5))
        _card(m, f"pe{q}", x, z, eixo, 10, 0, 9, f, (0, giro, 0), 4)


def _liso(rampa, i, luz=0.0, pe=0.0):
    def fn(c):
        X, Y, n = np.asarray(c["X"], float), np.asarray(c["Y"], float), c["n"]
        v = i + luz * (np.sin(Y * 2.6 + X * 9 + c["Z"] * 7) > 0.55) + (0.5 if n[1] > 0.9 else 0) - (0.6 if n[0] < -0.5 else 0)
        rgb = rampa[np.clip(np.round(v), 0, len(rampa) - 1).astype(int)]
        if pe:
            m2 = Y < pe
            rgb = np.where(m2[..., None], PE[np.clip(np.round(Y / pe * 2.4), 0, 4).astype(int)], rgb)
        return Paint(rgb=rgb)
    fn._face = True
    return fn


def _caixa(m, nome, x, z, w, y0, h, tinta, giro=0.0):
    m.box("root", nome, (x - w / 2, y0, z - w / 2), (x + w / 2, y0 + h, z + w / 2), tinta, pivot=(x, 8, z), rot=(0, giro, 0))


def _taboa(m, q, x, z, y, comp):
    _caixa(m, f"espiga{q}", x, z, 1.5, y, comp, _liso(TABOA, 2.0, 0.8), 0.0)
    _caixa(m, f"espigab{q}", x, z, 1.5, y + 0.25, comp - 0.5, _liso(TABOA, 2.4, 0.8), 45.0)
    _caixa(m, f"ponta{q}", x, z, 0.5, y + comp, 1.5, _liso(SECA, 1.4), 0.0)


def model(m, part, variant):
    topo, base = part in ("top", "single"), part in ("base", "single")
    for c, (x, z, eixo, giro, _) in enumerate(CARDS):
        w = 14
        f = Tela(m.k, w)
        _desenha(f, c, part, variant)
        _card(m, f"folhas{c}", x, z, eixo, w, 0, 16, f, (0, giro, 0), 8)
    if topo:
        _leque(m, variant, part)
    if base:
        _pe(m, variant, part)
    for q, (x, z, alturas) in enumerate(COLMOS):
        alto, comp = alturas[variant] if topo else (16, 0)
        _caixa(m, f"colmo{q}", x, z, 0.5, 0, alto, _liso(FOLHA, 2.6, pe=6.0 if base else 0.0))
        if comp:
            _taboa(m, q, x, z, alto, comp)
