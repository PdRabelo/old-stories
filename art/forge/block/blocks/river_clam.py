"""Mexilhão do Rio (Vau): o mexilhão de água doce que o rio engordou, do tamanho de um escudo.

A ideia: uma concha escura de anéis que se abre e mostra o nácar pálido; num só deles há uma pérola verde-água.

Desenhos (`look`): 0 grande entreaberto com a pérola, 1 fechado coberto de lodo, 2 cacho de quatro em pé, 3 valva solta
virada para cima, 4 dois abertos encostados.

Cada valva são tiras de 1 px com comprimento e altura de um bojo: a borda sai redonda. Os anéis de crescimento partem
do bico (o umbo), perto de uma ponta da dobradiça.
"""
import math

import numpy as np

from forge.block.blocks import _vau as V
from forge.core import Paint, hash01

META = dict(name="Mexilhão do Rio", name_en="River Clam", kind="shape", faces=["floor"], k=2, texture=256,
            looks=["entreaberto", "fechado", "cacho", "valva", "par"], waterlog=True, light=4, sound="stone",
            collision=False, outline="bounds", quantize="lab", max_colors=40,
            desc="Mexilhão antigo do fundo do rio. Dizem que alguns guardam um pouco de luz.")

CASCA = np.array([(42, 37, 33), (64, 53, 41), (86, 71, 50), (112, 93, 63), (140, 120, 84), (168, 152, 118)], float)
NACAR = np.array([(152, 146, 156), (180, 173, 178), (204, 197, 196), (220, 216, 207), (232, 231, 217)], float)
LODO = np.array([(36, 46, 32), (50, 64, 39), (68, 82, 46), (90, 102, 56)], float)

_ruido = np.vectorize(lambda a, b, s: hash01(int(a), int(b), 1, seed=int(s)), otypes=[float], excluded={2})


def casca(plano, bico, lodo=0.0, seed=0):
    """A face de fora. plano(c) -> (u, v) ao comprido e de través da valva; bico = (u, v) do umbo."""
    def fn(c):
        u, v = plano(c)
        r = np.hypot((u - bico[0]) * 0.72, v - bico[1]) + 0.3 * np.sin(u * 0.9 + v * 0.4 + seed)
        faixa = np.mod(r, 2.4)
        lv = np.where(faixa < 0.55, 1, np.where(faixa < 1.9, 2, 3))
        lv = lv + np.where(r > 7.5, -1, 0) + np.where(r < 2.6, 2, 0)          # a beira escura, o bico gasto e claro
        lv = lv + np.where(c["n"][1] > 0.5, 1, 0) - np.where(c["n"][1] < -0.5, 1, 0)
        rgb = CASCA[np.clip(lv, 0, 5)]
        if lodo:
            m = _ruido(np.floor(u / 2.0 + 20), np.floor(v / 2.0 + 20), 5 + seed) + 0.25 * _ruido(
                np.floor(u + 40), np.floor(v + 40), 9)
            cima = c["n"][1] > 0.5
            cobre = m < (lodo if cima else lodo * 0.35)
            tom = np.where(m < lodo * 0.4, 3, 2) if cima else np.full(u.shape, 1)
            rgb = np.where(cobre[..., None], LODO[tom], rgb)
        return Paint(rgb=rgb)
    fn._face = True
    return fn


def nacar(plano, meio, raio):
    """O lado de dentro: nácar em anéis largos, com um beiço escuro de casca em volta."""
    def fn(c):
        u, v = plano(c)
        d = np.hypot((u - meio[0]) / raio[0], (v - meio[1]) / raio[1])
        lv = np.where(d < 0.38, 2, np.where(d < 0.68, 3, 2))
        lv = lv + np.where(np.abs(np.sin((u + v) * 0.55)) > 0.93, 1, 0)
        rgb = NACAR[np.clip(lv, 0, 4)]
        furta = np.where((np.sin(u * 0.6 - v * 0.9) > 0.55)[..., None], np.array((0.97, 1.02, 0.99)),
                         np.where((np.sin(u * 0.6 - v * 0.9) < -0.55)[..., None], np.array((1.03, 0.97, 1.0)), 1.0))
        rgb = rgb * furta
        rgb = np.where((d > 0.78)[..., None], NACAR[0], rgb)
        rgb = np.where((d > 0.9)[..., None], CASCA[1], rgb)
        return Paint(rgb=np.clip(rgb, 0, 255))
    fn._face = True
    return fn


def meias(v):
    return max(0.5, round(v * 2) / 2)


def tiras(comp, larg, passo=1.0):
    """[(v0, v1, u0, u1, q)] de cada tira: v de través (0 a larg), u ao comprido (centro 0); q = 0..1 do bojo."""
    out = []
    n = int(round(larg / passo))
    for i in range(n):
        t = (i + 0.5) / n * 2 - 1                                     # -1 na borda livre, +1 na dobradiça
        q = math.sqrt(max(0.0, 1 - (abs(t) ** 2.2))) * 0.85 + 0.15
        metade = comp / 2 * q
        desvio = -0.06 * comp * t                                     # a amêndoa é torta: um lado mais cheio
        u0, u1 = round((desvio - metade) * 2) / 2, round((desvio + metade) * 2) / 2
        out.append((i * passo, (i + 1) * passo, u0, u1, q))
    return out


def valva(m, nome, cx, cz, comp, larg, alto, y, fora, dentro, ao_longo="x", virada="cima", passo=1.0, rot=(0, 0, 0),
          pivot=None, prato=False, inverte=False, tags=()):
    """Uma valva deitada. virada "cima": o bojo para cima e o nácar embaixo (a tampa). "prato": o nácar para cima."""
    lo = cz - larg / 2
    for i, (v0, v1, u0, u1, q) in enumerate(tiras(comp, larg, passo)):
        if inverte:
            u0, u1 = -u1, -u0

        def caixa(nm, y0, y1, uu0, uu1, cima, baixo):
            def fn(c, cima=cima, baixo=baixo):
                if c["n"][1] > 0.5:
                    return cima(c)
                if c["n"][1] < -0.5:
                    return baixo(c)
                return fora(c)
            fn._face = True
            if ao_longo == "x":
                a, b = (cx + uu0, y0, lo + v0), (cx + uu1, y1, lo + v1)
            else:
                a, b = (cz * 0 + cx - larg / 2 + v0, y0, cz + uu0), (cx - larg / 2 + v1, y1, cz + uu1)
            m.box("root", nm, a, b, fn, rot=rot, pivot=pivot or (cx, y, cz), tags=tags)

        h = meias(alto * q)
        if virada == "cima" and alto >= 4.5:                          # a concha fechada: três degraus de bojo
            h1, h2 = meias(h * 0.4), meias(h * 0.35)
            caixa(f"{nome}{i}", y, y + h1, u0, u1, fora, dentro)
            if u1 - u0 > 2.5:
                caixa(f"{nome}{i}m", y + h1, y + h1 + h2, u0 + 1.0, u1 - 1.0, fora, fora)
            if h - h1 - h2 >= 0.5 and u1 - u0 > 7.0 and q > 0.75:
                caixa(f"{nome}{i}t", y + h1 + h2, y + h, u0 + 3.0, u1 - 2.5, fora, fora)
        elif virada == "cima":
            base = meias(h * 0.55)
            caixa(f"{nome}{i}", y, y + base, u0, u1, fora, dentro)
            if h - base >= 0.5 and u1 - u0 > 3.5:
                caixa(f"{nome}{i}t", y + base, y + h, u0 + 1.5, u1 - 1.5, fora, fora)
        else:
            caixa(f"{nome}{i}", y, y + meias(alto * 0.55), u0, u1, dentro, fora)
            if i in (0, int(round(larg / passo)) - 1):                # o beiço que levanta na borda
                caixa(f"{nome}{i}b", y + meias(alto * 0.55), y + meias(alto), u0 + 0.5, u1 - 0.5, fora, fora)
            else:
                for j, (a, b) in enumerate(((u0, u0 + 1.0), (u1 - 1.0, u1))):
                    caixa(f"{nome}{i}b{j}", y + meias(alto * 0.55), y + meias(alto), a, b, fora, fora)


def perola(m, x, y, z, tam=2.5):
    def paint(c):
        Y = np.asarray(c["wy"], float)
        t = (Y - y) / tam
        i = np.where(t < 0.3, 2, np.where(t < 0.75, 3, 3))
        if c["n"][1] > 0.5:
            i = np.full(Y.shape, 4)
        return Paint(rgb=np.array(V.AQUA, float)[i])
    paint._face = True
    r = tam / 2
    m.box("root", "perola", (x - r, y, z - r), (x + r, y + tam, z + r), paint, tags=("glow", "noshade"))
    m.box("root", "perola_a", (x - r + 0.5, y + 0.25, z - r - 0.5), (x + r - 0.5, y + tam - 0.25, z + r + 0.5), paint,
          tags=("glow", "noshade"))
    m.box("root", "perola_b", (x - r - 0.5, y + 0.5, z - r + 0.5), (x + r + 0.5, y + tam - 0.5, z + r - 0.5), paint,
          tags=("glow", "noshade"))
    m.box("root", "perola_c", (x - r + 0.5, y + tam, z - r + 0.5), (x + r - 0.5, y + tam + 0.5, z + r - 0.5), paint,
          tags=("glow", "noshade"))


def limo(m, nome, x, z, y0, h, seed, ang=45.0):
    """Um tufo de fios de limo preso na casca."""
    def fn(c):
        X, Y = np.asarray(c["X"], float), np.asarray(c["Y"], float)
        on = np.zeros(X.shape, bool)
        t = np.clip((Y - y0) / h, 0, 1)
        for j, (dx, alto) in enumerate(((-2.0, 0.7), (0.0, 1.0), (1.5, 0.55))):
            cx = x + dx + 0.8 * np.sin(t * 3.5 + j * 2 + seed)
            on |= (np.abs(X - cx) < 0.4) & (t <= alto)
        return Paint(rgb=LODO[np.where(t > 0.55, 3, 2)], alpha=on.astype(float))
    fn._face = True
    m.card("root", nome, (x - 3, y0, z), (x + 3, y0 + h, z), fn, pivot=(x, y0, z), rot=(0, ang, 0))


def xz(c):
    return np.asarray(c["X"], float), np.asarray(c["Z"], float)


def zx(c):
    return np.asarray(c["Z"], float), np.asarray(c["X"], float)


def entreaberto(m, cx=0.0, cz=1.0, comp=14.0, larg=10.0, alto=3.5, com_perola=True, nome="g", seed=0):
    hz = cz + larg / 2
    bico = (cx - comp * 0.22, hz)
    plano = xz
    valva(m, f"{nome}b", cx, cz, comp, larg, 2.5, 0.0, casca(plano, bico, 0.12, seed),
          nacar(plano, (cx, cz), (comp / 2, larg / 2)), virada="prato")
    y = 2.5
    valva(m, f"{nome}t", cx, cz, comp, larg, alto, y, casca(plano, bico, 0.18, seed + 1),
          nacar(plano, (cx, cz), (comp / 2 * 0.95, larg / 2 * 0.95)), rot=(45, 0, 0), pivot=(cx, y, hz - 0.5))
    if com_perola:
        perola(m, cx + 0.5, 1.25, cz - 0.5)


def fechado(m):
    """Deitado e fechado: uma amêndoa de bico rombo, com a fenda escura no meio da altura e lodo numa ponta só."""
    bico = (-4.0, 2.5)
    limpo = casca(xz, bico, 0.0, 2)
    sujo = casca(xz, bico, 0.5, 2)

    def pele(c):
        p, q = limpo(c), sujo(c)
        x = np.asarray(c["X"], float)
        rgb = np.where((x > 2.0)[..., None], q.rgb, p.rgb)
        fenda = (np.abs(np.asarray(c["Y"], float) - 1.75) < 0.3) & (abs(c["n"][1]) < 0.5)
        return p._replace(rgb=np.where(fenda[..., None], np.array((18, 16, 15), float), rgb))
    pele._face = True
    larguras = (3.0, 5.5, 7.5, 9.0, 10.0, 10.5, 10.5, 10.0, 9.0, 8.0, 7.0, 5.5, 4.0, 2.5, 1.5)
    alturas = (2.5, 4.0, 5.0, 5.5, 5.5, 5.5, 5.0, 5.0, 4.5, 4.0, 3.5, 3.0, 2.5, 2.0, 1.5)
    kw = dict(pivot=(0, 0, 0), rot=(0, 22.5, 0))
    for i, (w, h) in enumerate(zip(larguras, alturas)):
        x = -7.5 + i
        zc = round((0.9 - abs(i - 6) * 0.15) * 2) / 2                   # a barriga torta da amêndoa
        camadas = [(0.0, meias(h * 0.55), w)]
        if h * 0.55 < h - 0.5:
            camadas.append((meias(h * 0.55), meias(h * 0.8), w - 2.0))
        if w >= 7.0:
            camadas.append((meias(h * 0.8), h, w - 5.0))
        for j, (y0, y1, larg) in enumerate(camadas):
            if y1 - y0 >= 0.5 and larg >= 1.0:
                m.box("root", f"f{i}_{j}", (x, y0, zc - larg / 2), (x + 1.0, y1, zc + larg / 2), pele, **kw)
    limo(m, "limo0", 2.5, 0.0, 3.5, 6.0, 1)
    limo(m, "limo1", 5.0, -1.5, 1.5, 4.5, 4, -22.5)


def em_pe(m, nome, cx, cz, comp, larg, grosso, eixo, ang, seed, lodo=0.2):
    """Um mexilhão fincado de ponta: comprimento para cima, torto."""
    def plano(c):
        return np.asarray(c["Y"], float), np.asarray(c["X" if eixo == "x" else "Z"], float)

    def pintura(c):
        u, v = plano(c)
        bico = (1.0, (cx if eixo == "x" else cz) + larg / 2)
        r = np.hypot((u - bico[0]) * 0.72, v - bico[1]) + 0.3 * np.sin(u * 0.9 + seed)
        faixa = np.mod(r, 2.4)
        lv = np.where(faixa < 0.55, 1, np.where(faixa < 1.9, 2, 3)) + np.where(u > comp - 1.5, -1, 0)
        lv = lv + np.where(c["n"][1] > 0.5, 1, 0)
        rgb = CASCA[np.clip(lv, 0, 5)]
        m_ = _ruido(np.floor(u / 2 + 20), np.floor(v / 2 + 20), seed)
        rgb = np.where(((u < comp * 0.35) & (m_ < lodo + 0.2))[..., None], LODO[1], rgb)
        return Paint(rgb=rgb)
    pintura._face = True
    n = int(round(larg))
    for i in range(n):
        t = (i + 0.5) / n * 2 - 1
        q = math.sqrt(max(0.0, 1 - abs(t) ** 2.2)) * 0.6 + 0.4
        h = meias(comp * q)
        g = meias(grosso * q)
        u = -larg / 2 + i
        pivot = (cx, 0.5, cz)
        if eixo == "x":
            m.box("root", f"{nome}{i}", (cx + u, 0.0, cz - g / 2), (cx + u + 1, h, cz + g / 2), pintura, pivot=pivot,
                  rot=(ang, 0, 0))
        else:
            m.box("root", f"{nome}{i}", (cx - g / 2, 0.0, cz + u), (cx + g / 2, h, cz + u + 1), pintura, pivot=pivot,
                  rot=(0, 0, ang))


def cacho(m):
    em_pe(m, "a", -2.5, -1.0, 12.0, 7.0, 3.5, "x", 22.5, 3, 0.05)
    em_pe(m, "b", 5.0, 1.0, 9.5, 6.0, 3.0, "z", -22.5, 7, 0.1)
    em_pe(m, "c", -0.5, 5.0, 7.5, 6.0, 3.0, "x", 45, 11, 0.25)
    em_pe(m, "d", -6.0, 3.0, 6.0, 5.0, 2.5, "z", 22.5, 13, 0.1)
    limo(m, "limo0", 1.5, -1.0, 0.0, 8.0, 2, -45)


def valva_solta(m):
    cx, cz = 0.0, 0.0
    bico = (-3.0, 5.0)
    valva(m, "v", cx, cz, 14.0, 10.0, 3.0, 0.0, casca(xz, bico, 0.1, 4), nacar(xz, (0, 0), (7.0, 5.0)), virada="prato",
          rot=(-22.5, 0, 0), pivot=(0.0, 0.0, -5.0))


def par(m):
    entreaberto(m, -4.5, 2.0, 11.0, 8.0, 3.0, False, "a", 5)
    # o segundo, atravessado: comprimento em z, a dobradiça a leste
    cx, cz, comp, larg = 5.0, -1.5, 10.0, 7.0
    bico = (cz - comp * 0.22, cx + larg / 2)
    valva(m, "cb", cx, cz, comp, larg, 2.0, 0.0, casca(zx, bico, 0.05, 8), nacar(zx, (cz, cx), (comp / 2, larg / 2)),
          ao_longo="z", virada="prato")
    valva(m, "ct", cx, cz, comp, larg, 2.5, 2.0, casca(zx, bico, 0.12, 9), nacar(zx, (cz, cx), (comp / 2, larg / 2)),
          ao_longo="z", rot=(0, 0, -45), pivot=(cx + larg / 2 - 0.5, 2.0, cz))


def model(m, face, look):
    (entreaberto, fechado, cacho, valva_solta, par)[look](m)
