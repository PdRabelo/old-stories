"""Esponja do Rio (Vau): a cor do fundo. Esponjas e ramos de água doce do tamanho de arbustos.

A ideia: seis bichos-planta de silhueta bem diferente, cada um de uma cor apagada e molhada, com os poros escuros.

Desenhos (`look`): 0 candelabro ocre, 1 leque musgo, 2 tubos rosados, 3 almofada de bolhas ferrugem, 4 ramos finos
verde-azulados, 5 taça larga cor de osso.
"""
import math

import numpy as np

from forge.block.blocks import _plantas_agua as P
from forge.core import Paint, hash01

META = dict(name="Esponja do Rio", name_en="River Sponge", kind="shape", faces=["floor"], k=2, texture=256,
            looks=["candelabro", "leque", "tubos", "almofada", "ramos", "taça"], waterlog=True, sound="grass",
            collision=False, outline="bounds", quantize="lab", max_colors=40,
            desc="Esponja de água doce que cresce devagar no leito do rio, mole e cheia de furos.")

OCRE = np.array([(82, 58, 34), (114, 82, 42), (146, 110, 55), (174, 138, 72), (198, 166, 100)], float)
MUSGO = np.array([(34, 48, 30), (52, 70, 38), (76, 94, 48), (102, 118, 62), (130, 142, 82)], float)
ROSA = np.array([(84, 46, 48), (118, 68, 68), (150, 94, 90), (176, 122, 112), (198, 152, 138)], float)
FERRUGEM = np.array([(70, 36, 28), (102, 52, 34), (134, 72, 42), (160, 96, 54), (184, 124, 76)], float)
AZUL = np.array([(30, 60, 62), (44, 86, 86), (64, 112, 108), (92, 140, 130), (128, 166, 150)], float)
OSSO = np.array([(110, 98, 80), (142, 130, 108), (172, 160, 136), (196, 186, 160), (214, 206, 182)], float)

_ruido = np.vectorize(lambda a, b: hash01(int(a), int(b), 1, seed=17), otypes=[float])


def carne(ramp, alto=16.0, poros=0.12, seed=0, anel=0.0):
    """A carne da esponja: escura no pé, clara no alto, com poros de 1 px de sombra. anel: riscas de crescimento."""
    def fn(c):
        x, y, z = (np.asarray(c[i], float) for i in ("X", "Y", "Z"))
        ny = c["n"][1]
        lv = np.where(y < alto * 0.28, 1, np.where(y < alto * 0.7, 2, 3))
        if ny > 0.5:
            lv = lv + 1
        elif ny < -0.5:
            lv = lv - 1
        a, b = (x, z) if abs(ny) > 0.5 else ((x if abs(c["n"][2]) > 0.5 else z), y)
        r = _ruido(np.floor(a) + 40 + seed, np.floor(b) + 40)
        r2 = _ruido(np.floor(a / 2.0) + 90, np.floor(b / 2.0) + 7 + seed)
        lv = lv - np.where(r < poros, 2, 0) + np.where(r2 > 0.82, 1, 0)
        if anel:
            lv = lv - np.where(np.mod(y, anel) < 0.6, 1, 0)
        return Paint(rgb=ramp[np.clip(lv, 0, len(ramp) - 1)])
    fn._face = True
    return fn


def boca(ramp, cx, cz, r, base):
    """O topo de um tubo ou bolha: um anel claro em volta do furo escuro."""
    def fn(c):
        if c["n"][1] < 0.5:
            return base(c)
        x, z = np.asarray(c["X"], float), np.asarray(c["Z"], float)
        d = np.maximum(np.abs(x - cx), np.abs(z - cz))
        lv = np.where(d < r - 0.5, 0, np.where(d < r, 1, 4))
        return Paint(rgb=ramp[lv])
    fn._face = True
    return fn


def ramo(m, nome, x, y, z, larg, comp, paint, rx=0, rz=0, topo=None, inflate=0.0):
    """Um trecho redondo (duas caixas cruzadas) que sai de (x, y, z) para cima, inclinado rx ou rz graus.
    -> o ponto onde acaba."""
    w, t = larg, max(1.0, larg - 1.0)
    kw = dict(pivot=(x, y, z), rot=(rx, 0, rz))
    p = topo or paint
    m.box("root", nome, (x - w / 2, y, z - t / 2), (x + w / 2, y + comp, z + t / 2), p, inflate=inflate, **kw)
    if larg >= 2:
        m.box("root", nome + "x", (x - t / 2, y, z - w / 2), (x + t / 2, y + comp - 0.5, z + w / 2), paint,
              inflate=inflate, **kw)
    d = comp - 0.75
    return (x - d * math.sin(math.radians(rz)), y + d * math.cos(math.radians(rz)), z + d * math.sin(math.radians(rx)))


def candelabro(m):
    """Braços que se abrem inclinados e vão afinando: nada de dobra em ângulo reto (vira cacto)."""
    p = carne(OCRE, 21.0, 0.16)

    def tip(x, z):
        return boca(OCRE, x, z, 0.75, p)
    m.box("root", "pe", (-4.0, 0.0, -2.5), (3.5, 1.5, 3.0), p)
    no = ramo(m, "tronco", 0, 0.5, 0, 4.0, 5.5, p)
    # (inclinação x, z, grossura, comprimento) do braço, depois o do galho que sai da ponta dele
    bracos = (((0, 45), 3.0, 8.0, (0, 22.5), 7.5), ((0, -45), 3.0, 6.5, (0, -22.5), 7.0),
              ((22.5, 0), 2.5, 7.0, (0, 22.5), 5.0), ((-22.5, 0), 2.5, 6.0, (-45, 0), 5.0))
    for i, ((rx, rz), larg, comp, (rx2, rz2), comp2) in enumerate(bracos):
        a = ramo(m, f"b{i}", no[0], no[1] - 1.0 + i * 0.25, no[2], larg, comp, p, rx=rx, rz=rz)
        b = ramo(m, f"c{i}", a[0], a[1] - 0.5, a[2], 2.0, comp2, p, rx=rx2, rz=rz2, topo=p)
        m.box("root", f"n{i}", (b[0] - 1.5, b[1] - 0.75, b[2] - 1.5), (b[0] + 1.5, b[1] + 1.25, b[2] + 1.5), tip(b[0], b[2]))
    a = ramo(m, "meio", no[0], no[1] - 0.5, no[2], 3.0, 7.0, p, rz=-22.5)
    b = ramo(m, "alto", a[0], a[1] - 0.5, a[2], 2.0, 7.0, p, rz=22.5)
    m.box("root", "n_alto", (b[0] - 1.5, b[1] - 0.75, b[2] - 1.5), (b[0] + 1.5, b[1] + 1.25, b[2] + 1.5), tip(b[0], b[2]))


def leque(m):
    base = carne(MUSGO, 14.0, 0.1)
    m.box("root", "pe", (-3.0, 0.0, -2.0), (3.0, 1.5, 2.5), base)
    m.box("root", "talo", (-1.5, 1.0, -1.0), (1.0, 5.0, 1.0), base, inflate=1 / 64)

    def desenho(w, h, raio, seed, tom):
        tela = P.Tela(m.k, w, h)
        r = np.random.default_rng(seed)
        nervos = []
        n = 9
        for i in range(n):
            a = math.radians(-74 + 148 * i / (n - 1) + r.uniform(-5, 5))
            comp = raio * (1.0 - 0.18 * abs(i / (n - 1) - 0.45) * 2) * r.uniform(0.86, 1.04)
            t = np.linspace(0, 1, 60)
            xs = math.sin(a) * comp * t ** 0.9 + 0.7 * np.sin(t * 7 + i)
            ys = 1.0 + math.cos(a) * comp * t
            nervos.append((xs, ys))
        for i, (xs, ys) in enumerate(nervos):
            tela.linha(xs, ys, lambda tt: 0.85 - 0.3 * tt,
                       lambda tt, lado: MUSGO[np.clip(np.where(tt < 0.35, 1, np.where(tt < 0.75, 2, 3)) + tom, 0, 4)])
        for f in (0.42, 0.63, 0.83):                                   # a renda que liga os nervos
            xs = np.array([nervos[i][0][int(59 * f)] for i in range(n)])
            ys = np.array([nervos[i][1][int(59 * f)] for i in range(n)])
            s = np.linspace(0, n - 1, 90)
            tela.linha(np.interp(s, range(n), xs), np.interp(s, range(n), ys) + 0.5 * np.sin(s * math.pi),
                       lambda tt: 0.45 + 0 * tt,
                       lambda tt, lado: np.broadcast_to(MUSGO[max(0, 2 + tom)], tt.shape + (3,)))
        return tela

    P.chapa(m, "leque", desenho(20, 20, 16.0, 4, 0), 0.0, 0.0, 0.0, y0=3.0)
    P.chapa(m, "leque2", desenho(14, 15, 11.0, 9, -1), -1.0, 0.75, 22.5, y0=2.0)
    P.chapa(m, "leque3", desenho(12, 12, 9.0, 12, 1), 2.0, -1.0, -22.5, y0=1.0)


def tubo(m, nome, x, z, w, h, rx=0, rz=0):
    """Um tubo oco: quatro paredes de 1 px e um fundo escuro lá dentro; a boca é um anel claro e torto."""
    p = carne(ROSA, h + 1, 0.08, seed=int(x * 3 + z), anel=4.0)

    def parede(c):
        q = p(c)
        y = np.asarray(c["Y"], float)
        rgb = np.where((y > h - 1.0)[..., None], ROSA[4], np.asarray(q.rgb, float))
        return q._replace(rgb=rgb)
    parede._face = True

    def dentro(c):
        return Paint(rgb=np.broadcast_to(ROSA[0] * 0.75, np.shape(c["X"]) + (3,)))
    dentro._face = True
    kw = dict(pivot=(x, 0.0, z), rot=(rx, 0, rz))
    r = w / 2
    m.box("root", f"{nome}n", (x - r, 0.0, z - r), (x + r - 1, h, z - r + 1), parede, **kw)
    m.box("root", f"{nome}e", (x + r - 1, 0.0, z - r), (x + r, h - 0.5, z + r - 1), parede, **kw)
    m.box("root", f"{nome}s", (x - r + 1, 0.0, z + r - 1), (x + r, h + 0.5, z + r), parede, **kw)
    m.box("root", f"{nome}w", (x - r, 0.0, z - r + 1), (x - r + 1, h - 1.0, z + r), parede, **kw)
    m.box("root", f"{nome}f", (x - r + 1, h - 3.5, z - r + 1), (x + r - 1, h - 3.0, z + r - 1), dentro, **kw)


def tubos(m):
    p = carne(ROSA, 12.0, 0.1)
    m.box("root", "pe", (-7.0, 0.0, -5.5), (6.5, 1.5, 5.5), p)
    tubo(m, "a", -1.5, 1.0, 5.0, 19.0, rz=0)
    tubo(m, "b", 4.5, -1.0, 4.0, 13.0, rz=-22.5)
    tubo(m, "c", -5.5, -1.5, 4.0, 10.0, rz=22.5)
    tubo(m, "d", 1.5, -4.0, 3.5, 7.5, rx=-22.5)
    tubo(m, "e", 3.0, 3.5, 3.0, 9.0, rx=22.5)


def bolha(m, nome, x, z, w, h, y=0.0, seed=0, furo=True):
    p = carne(FERRUGEM, y + h + 2, 0.09, seed=seed)
    r = w / 2
    m.box("root", f"{nome}a", (x - r, y, z - r + 1), (x + r, y + h - 1.5, z + r - 1), p)
    m.box("root", f"{nome}b", (x - r + 1, y, z - r), (x + r - 1, y + h - 1.0, z + r), p, inflate=1 / 64)
    m.box("root", f"{nome}c", (x - r + 1, y + h - 1.5, z - r + 1), (x + r - 1, y + h, z + r - 1),
          boca(FERRUGEM, x, z, 1.0, p) if furo else p, inflate=1 / 32)


def almofada(m):
    bolha(m, "a", -1.0, 0.0, 10.0, 8.5, seed=1)
    bolha(m, "b", 6.0, -2.0, 7.0, 6.0, seed=3)
    bolha(m, "c", -6.5, 3.0, 7.0, 4.5, seed=5, furo=False)
    bolha(m, "d", 2.5, 5.5, 6.0, 5.0, seed=7)
    bolha(m, "e", -4.0, -5.0, 5.0, 3.5, seed=9)
    bolha(m, "f", 1.5, -1.0, 5.0, 4.0, y=7.0, seed=11)
    bolha(m, "g", 6.5, 3.5, 4.0, 2.5, seed=13, furo=False)


def ramos(m):
    p = carne(AZUL, 20.0, 0.07)

    def ponta(c):
        q = p(c)
        return q._replace(rgb=AZUL[4] * 0.5 + np.asarray(q.rgb, float) * 0.5)
    ponta._face = True
    m.box("root", "pe", (-3.0, 0.0, -2.5), (3.0, 1.5, 2.5), p)
    # cada tronco: um trecho inclinado, outro que endireita e galhos curtos que abrem
    for i, (x, z, eixo, ang, c1, c2) in enumerate(((-1.5, 0.0, "z", 22.5, 9.0, 8.0), (1.5, -0.5, "z", -22.5, 8.0, 8.5),
                                                   (0.0, 1.0, "x", 22.5, 10.0, 9.0), (0.0, -1.5, "x", -22.5, 7.0, 6.0))):
        rx, rz = (ang, 0) if eixo == "x" else (0, ang)
        a = ramo(m, f"t{i}", x, 0.5 + i / 16, z, 2.0, c1, p, rx=rx, rz=rz)
        b = ramo(m, f"u{i}", a[0], a[1] - 0.25, a[2], 1.5, c2, p, topo=ponta if i % 2 else None,
                 inflate=i / 64)
        o = (0, -45) if eixo == "x" else (-45, 0)
        ramo(m, f"v{i}", a[0], a[1] - 0.75, a[2], 1.0, 5.5, ponta, rx=o[0] if i % 2 else -o[0],
             rz=o[1] if i % 2 else -o[1], inflate=i / 96)
        meio = [(q + r) / 2 for q, r in zip((x, 0.5, z), a)]
        ramo(m, f"w{i}", meio[0], meio[1], meio[2], 1.0, 4.5, ponta, rx=(45 if i % 2 else -45) if eixo == "z" else 0,
             rz=(45 if i % 2 else -45) if eixo == "x" else 0, inflate=i / 80 + 1 / 128)
        m.box("root", f"n{i}", (b[0] - 1.0, b[1] - 0.5, b[2] - 1.0), (b[0] + 1.0, b[1] + 1.0, b[2] + 1.0), ponta,
              inflate=i / 128 - 0.1)


def taca(m):
    fora = carne(OSSO, 14.0, 0.15)

    def dentro(base):
        def fn(c):
            q = base(c)
            if c["n"][1] < 0.5:
                return q
            x, z = np.asarray(c["X"], float), np.asarray(c["Z"], float)
            d = np.hypot(x, z)
            lv = np.where(d < 2.5, 0, np.where(d < 4.5, 1, 2))
            return q._replace(rgb=OSSO[lv])
        fn._face = True
        return fn

    m.box("root", "pe", (-3.5, 0.0, -3.5), (3.5, 1.5, 3.5), fora)
    m.box("root", "haste", (-2.0, 1.0, -2.0), (2.0, 4.5, 2.0), fora, inflate=1 / 64)
    m.box("root", "fundo", (-4.5, 4.0, -4.5), (4.5, 5.5, 4.5), dentro(fora))

    def anel(i, y0, y1, r, baixa=(0, 0, 0, 0)):
        """Um andar da taça: um anel oitavado de paredes de 1,5 px (r = raio de fora)."""
        c = round(r * 0.55 * 2) / 2                                    # meia largura dos lados retos
        borda = fora

        def labio(cc):
            q = fora(cc)
            return q._replace(rgb=np.broadcast_to(OSSO[4], np.shape(cc["X"]) + (3,))) if cc["n"][1] > 0.5 else q
        labio._face = True
        if i >= 2:
            borda = labio
        for j, (a, b) in enumerate((((-c, -r), (c, -r + 1.5)), ((r - 1.5, -c), (r, c)), ((-c, r - 1.5), (c, r)),
                                    ((-r, -c), (-r + 1.5, c)))):
            m.box("root", f"a{i}_{j}", (a[0], y0, a[1]), (b[0], y1 + baixa[j], b[1]), borda, inflate=j / 128)
        q = round((r - c) * 2) / 2                                     # os cantos: um degrau para dentro
        for j, (sx, sz) in enumerate(((1, 1), (1, -1), (-1, 1), (-1, -1))):
            e = c + round((q * 0.5 + 0.5) * 2) / 2
            x0, x1 = sorted((sx * c, sx * e))
            z0, z1 = sorted((sz * c, sz * e))
            m.box("root", f"a{i}_c{j}", (x0, y0, z0), (x1, y1 + (baixa[0] if sz < 0 else baixa[2]), z1), borda, inflate=j / 128 + 1 / 32)

    anel(0, 5.0, 7.5, 6.0)
    anel(1, 7.0, 10.0, 7.5)
    anel(2, 9.5, 12.5, 9.0, (0.5, 0.0, 1.5, -0.5))
    # os lobos da borda: a boca não é um aro certo
    for j, (x0, z0, x1, z1, y1) in enumerate(((-9.5, -1.0, -8.0, 4.0, 14.5), (2.0, 8.0, 5.0, 9.5, 15.5),
                                              (8.0, -4.0, 9.5, 1.0, 13.5), (-4.0, -9.5, -1.0, -8.0, 13.0))):
        m.box("root", f"lobo{j}", (x0, 11.5, z0), (x1, y1, z1), fora, inflate=j / 128 - 1 / 16)


def model(m, face, look):
    (candelabro, leque, tubos, almofada, ramos, taca)[look](m)
    for i, cube in enumerate(m.cubes):                              # massas que se interpenetram: nenhum plano repetido
        if cube.size[0] and cube.size[1] and cube.size[2]:
            cube.inflate += (i % 23) / 256
