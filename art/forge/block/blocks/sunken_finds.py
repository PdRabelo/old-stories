"""Coisa Afundada (Vau): o que o rio guardou e ninguém ainda buscou. Parente do Achado do Rio, no fundo.

A ideia: um objeto de casa, inteiro o bastante para se reconhecer, assentado na lama, com limo embaixo e um fio de capim.

Desenhos (`look`): 0 baú de viagem, 1 balde de lado, 2 roda de carroça partida, 3 cabeça de estátua de barro,
4 sino rachado, 5 pratos e copo, 6 remo quebrado fincado, 7 berço virado.
"""
import math

import numpy as np

from forge.block.blocks import _vau as V
from forge.core import Paint, hash01

META = dict(name="Coisa Afundada", name_en="Sunken Finds", kind="shape", faces=["floor"], k=2, texture=256,
            looks=["baú", "balde", "roda", "cabeça", "sino", "pratos", "remo", "berço"], waterlog=True, sound="wood",
            collision=True, quantize="lab", max_colors=40,
            look_box={0: [1, 0, 2, 15, 8, 14], 1: [2, 0, 3, 14, 7, 13], 2: [1, 0, 5, 15, 8, 11],
                      3: [3, 0, 3, 13, 9, 13], 4: [3, 0, 3, 13, 9, 13], 5: [2, 0, 3, 14, 5, 13],
                      6: [5, 0, 5, 11, 8, 11], 7: [2, 0, 3, 14, 7, 13]},
            desc="Coisa de uma casa que já não se sabe qual é, assentada no leito do rio.")

MADEIRA = np.array([(42, 34, 28), (64, 51, 39), (90, 72, 52), (116, 95, 68), (142, 121, 90)], float)
BARRO = np.array([(92, 60, 46), (122, 82, 60), (150, 106, 76), (172, 128, 94), (192, 152, 116)], float)
BRONZE = np.array([(44, 48, 38), (68, 72, 48), (98, 92, 56), (128, 112, 66), (156, 138, 84)], float)
VERDETE = np.array([(54, 92, 82), (82, 124, 108), (112, 150, 130)], float)
LOUCA = np.array([(104, 108, 106), (134, 138, 132), (166, 168, 158), (192, 192, 178), (212, 209, 192)], float)
LAMA = np.array([(44, 40, 30), (60, 54, 38), (76, 70, 48)], float)
LIMO = np.array([(36, 50, 32), (54, 70, 38), (74, 90, 46), (102, 116, 60)], float)
FERRO = np.array(V.RUST, float)

_ruido = np.vectorize(lambda a, b, s: hash01(int(a), int(b), 1, seed=int(s)), otypes=[float], excluded={2})


def lodo(c, rgb, alto):
    """Lama na parte de baixo, com a linha torta; salpicos de limo logo acima."""
    x, y, z = (np.asarray(c[i], float) for i in ("wx", "wy", "wz"))
    linha = alto + 0.9 * np.sin(x * 0.7 + z * 0.5) + 0.6 * np.sin(z * 1.3 - x * 0.2)
    sujo = y < linha
    mancha = (~sujo) & (y < linha + 2.0) & (_ruido(np.floor(x + z) + 40, np.floor(y) + 9, 3) > 0.62)
    rgb = np.where(sujo[..., None], LAMA[np.where(y < linha - 1.0, 0, 2)], rgb)
    return np.where(mancha[..., None], LIMO[1], rgb)


def tabuas(ramp, eixo="x", larg=3.0, tom=2, alto=2.0, extra=None):
    """Madeira em tábuas: junta escura a cada `larg`, veio comprido, a face de cima um tom acima."""
    def fn(c):
        x, y, z = (np.asarray(c[i], float) for i in ("X", "Y", "Z"))
        n = c["n"]
        ao = {"x": x, "y": y, "z": z}[eixo]
        cruz = {"x": y if abs(n[1]) < 0.5 else z, "y": x if abs(n[2]) > 0.5 else z, "z": y if abs(n[1]) < 0.5 else x}[eixo]
        lv = np.full(x.shape, tom + (1 if n[1] > 0.5 else -1 if n[1] < -0.5 else 0))
        lv = lv - np.where(np.mod(cruz + 0.25, larg) < 0.5, 2, 0)
        veio = _ruido(np.floor(ao / 3.0) + 30, np.floor(cruz * 2) + 30, 11)
        lv = lv + np.where(veio > 0.8, 1, 0) - np.where(veio < 0.15, 1, 0)
        rgb = ramp[np.clip(lv, 0, len(ramp) - 1)]
        if extra:
            rgb = extra(c, rgb)
        return Paint(rgb=lodo(c, rgb, alto))
    fn._face = True
    return fn


def liso(ramp, tom=2, alto=1.5, extra=None, manchas=0.0, cor_mancha=None, seed=2):
    def fn(c):
        x, y, z = (np.asarray(c[i], float) for i in ("X", "Y", "Z"))
        n = c["n"]
        lv = np.full(x.shape, tom + (1 if n[1] > 0.5 else -1 if n[1] < -0.5 else 0))
        u = x + z if abs(n[1]) < 0.5 else x
        v = y if abs(n[1]) < 0.5 else z
        r = _ruido(np.floor(u / 2.0) + 30, np.floor(v / 2.0) + 30, seed)
        lv = lv + np.where(r > 0.84, 1, 0) - np.where(r < 0.14, 1, 0)
        rgb = ramp[np.clip(lv, 0, len(ramp) - 1)]
        if manchas:
            rgb = np.where((_ruido(np.floor(u / 2.5) + 5, np.floor(v / 2.0) + 5, seed + 4) < manchas)[..., None],
                           cor_mancha, rgb)
        if extra:
            rgb = extra(c, rgb)
        return Paint(rgb=lodo(c, rgb, alto))
    fn._face = True
    return fn


def cor(rgb_):
    def fn(c):
        return Paint(rgb=np.broadcast_to(np.asarray(rgb_, float), np.shape(c["X"]) + (3,)))
    fn._face = True
    return fn


def cx(m, nome, a, b, paint, rot=(0, 0, 0), pivot=None, **kw):
    return m.box("root", nome, a, b, paint, rot=rot, pivot=pivot, **kw)


def capim(m, x, z, h, ang, seed=0, nome="capim"):
    """O fio de capim de cada um: três lâminas finas que a corrente deita para um lado."""
    def fn(c):
        X, Y = np.asarray(c["X"], float), np.asarray(c["Y"], float)
        on = np.zeros(X.shape, bool)
        t = np.clip(Y / h, 0, 1)
        for j, (dx, alto, curva) in enumerate(((-1.5, 0.65, -1.5), (0.0, 1.0, 2.2), (1.25, 0.45, 1.0))):
            on |= (np.abs(X - (x + dx + curva * t * t + 0.3 * np.sin(j + seed))) < 0.4) & (t <= alto)
        return Paint(rgb=LIMO[np.where(t > 0.55, 3, 2)], alpha=on.astype(float))
    fn._face = True
    m.card("root", nome, (x - 4, 0.0, z), (x + 4, h, z), fn, pivot=(x, 0, z), rot=(0, ang, 0))


def monte(m, x0, z0, x1, z1, h=1.0, nome="lama", seed=0):
    """A lama que juntou em volta: uma placa baixa de borda roída."""
    h = max(1.0, float(math.floor(h)))

    def fn(c):
        x, z = np.asarray(c["X"], float), np.asarray(c["Z"], float)
        mx, mz, rx, rz = (x0 + x1) / 2, (z0 + z1) / 2, (x1 - x0) / 2, (z1 - z0) / 2
        a = np.arctan2(z - mz, x - mx)
        r = np.hypot((x - mx) / rx, (z - mz) / rz)
        borda = 0.9 + 0.12 * np.sin(a * 3 + seed) + 0.08 * np.sin(a * 7 + seed)
        tom = np.where(_ruido(np.floor(x) + 30, np.floor(z) + 30, seed) > 0.78, 2, 1)
        return Paint(rgb=LAMA[tom], alpha=(r <= borda).astype(float))
    fn._face = True
    m.card("root", nome, (x0, h / 2, z0), (x1, h / 2, z1), fn)
    m.box("root", nome + "_apoio", (-1.0, 0.0, -1.0), (1.0, h / 2, 1.0), cor(LAMA[1]))


def bau(m):
    monte(m, -8.0, -7.0, 8.0, 7.0, 1.0, seed=1)
    kw = dict(pivot=(0, 0, 0), rot=(0, 0, 22.5))

    def ferragem(c, rgb):
        x = np.asarray(c["X"], float)
        fita = (np.abs(np.abs(x) - 4.0) < 0.8)
        cravo = fita & (np.mod(np.asarray(c["Y"], float), 2.5) < 0.6)
        rgb = np.where(fita[..., None], FERRO[1], rgb)
        return np.where(cravo[..., None], FERRO[3], rgb)
    madeira = tabuas(MADEIRA, "x", 2.5, 2, 2.0, ferragem)
    # caixa aberta: quatro paredes e o escuro dentro
    cx(m, "frente", (-6.5, -0.5, -4.5), (6.5, 5.5, -3.5), madeira, **kw)
    cx(m, "fundo_t", (-6.5, -0.5, 3.5), (6.5, 5.5, 4.5), madeira, **kw)
    cx(m, "lado_w", (-6.5, -0.5, -3.5), (-5.5, 5.5, 3.5), madeira, **kw)
    cx(m, "lado_e", (5.5, -0.5, -3.5), (6.5, 5.5, 3.5), madeira, **kw)
    cx(m, "dentro", (-5.5, -0.5, -3.5), (5.5, 2.5, 3.5), cor((30, 26, 22)), **kw)
    cx(m, "pano", (-3.0, 2.5, -2.5), (2.5, 4.0, 1.5), liso(np.array([(80, 60, 60), (110, 82, 78), (134, 104, 96),
                                                                      (154, 126, 114)], float), 1), **kw)
    # a tampa: presa atrás, caída para trás, com um pedaço arrancado
    for i, (x0, x1, prof) in enumerate(((-6.5, -2.5, 8.0), (-2.5, 1.0, 5.0), (1.0, 2.5, 6.5), (2.5, 4.0, 2.5))):
        cx(m, f"tampa{i}", (x0, 5.5, 4.5 - prof + 0.0), (x1, 6.5, 4.5), madeira, rot=(-45, 0, 0), pivot=(0, 5.5, 4.5),
           inflate=i / 128)
    cx(m, "lasca", (-1.0, 0.5, -8.0), (5.0, 1.5, -6.0), madeira, rot=(0, 22.5, 0), pivot=(2, 0.5, -7))
    capim(m, -6.0, -5.5, 9.0, 22.5, 1)


def balde(m):
    monte(m, -7.0, -6.0, 7.5, 6.0, 1.0, seed=2)
    aro = liso(FERRO, 1, 1.0)
    aduela = tabuas(MADEIRA, "x", 2.0, 2, 1.5)
    # deitado, boca para o oeste: um oitavado ao comprido do x
    y = 3.5
    for i, (h, w, a) in enumerate(((7.0, 3.0, 0), (7.0, 3.0, 90), (7.0, 3.0, 45), (7.0, 3.0, -45))):
        for j, (x0, x1, f) in enumerate(((-5.0, -0.5, 1.0), (-0.5, 4.5, 0.86))):
            hh = round(h * f * 2) / 2
            ww = round(w * f * 2) / 2
            # a casca: duas tábuas opostas (o balde é oco)
            for s in (-1, 1):
                z0, z1 = sorted((s * hh / 2, s * (hh / 2 - 1.0)))
                cx(m, f"ad{i}{j}{s}", (x0, y - ww / 2, z0), (x1, y + ww / 2, z1), aduela, rot=(a if a != 90 else 0, 0, 0),
                   pivot=(0, y, 0), inflate=i / 160 + j / 320) if a != 90 else cx(
                    m, f"ad{i}{j}{s}", (x0, y + min(s * hh / 2, s * (hh / 2 - 1.0)), -ww / 2),
                    (x1, y + max(s * hh / 2, s * (hh / 2 - 1.0)), ww / 2), aduela, inflate=i / 160 + j / 320)
    for k_, (x, r) in enumerate(((-4.0, 7.5), (2.5, 6.5))):
        for i, a in enumerate((0, 90, 45, -45)):
            for s in (-1, 1):
                w = 3.5
                if a == 90:
                    y0, y1 = sorted((y + s * r / 2, y + s * (r / 2 - 1.0)))
                    cx(m, f"aro{k_}{i}{s}", (x, y0, -w / 2), (x + 1.0, y1, w / 2), aro, inflate=0.05 + i / 160)
                else:
                    z0, z1 = sorted((s * r / 2, s * (r / 2 - 1.0)))
                    cx(m, f"aro{k_}{i}{s}", (x, y - w / 2, z0), (x + 1.0, y + w / 2, z1), aro, rot=(a, 0, 0),
                       pivot=(0, y, 0), inflate=0.05 + i / 160)
    cx(m, "fundo", (3.5, 1.5, -2.0), (4.5, 5.5, 2.0), tabuas(MADEIRA, "y", 2.0, 1, 1.5))
    cx(m, "borra", (-2.0, 0.0, -2.0), (3.0, 1.0, 2.0), cor(LAMA[0]), inflate=0.02)
    # a alça caída na lama
    for i, (a, b, ang) in enumerate((((-7.5, 0.5, -4.5), (-6.5, 1.5, 3.0), 22.5), ((-7.0, 0.5, 3.0), (-3.0, 1.5, 4.0), 22.5),
                                     ((-8.0, 0.5, -5.5), (-4.5, 1.5, -4.5), -22.5))):
        cx(m, f"alca{i}", a, b, liso(FERRO, 2, 0.0), rot=(0, ang, 0), pivot=(-7.0, 1.0, 0), inflate=i / 128)
    capim(m, 3.0, 5.0, 8.0, -22.5, 2)


def roda(m):
    monte(m, -8.0, -4.5, 8.0, 4.5, 2.0, seed=3)
    madeira = tabuas(MADEIRA, "x", 4.0, 2, 2.0)
    ferro = liso(FERRO, 2, 2.0)
    # o arco que sobra acima da lama: cambas de madeira com a chapa de ferro por fora
    cubo_y = 0.5

    def camba(nome, ang, comp=6.0, i=0):
        r = 8.0
        cx(m, nome, (-comp / 2, cubo_y + r - 1.5, -1.25), (comp / 2, cubo_y + r, 1.25), madeira, rot=(0, 0, ang),
           pivot=(0, cubo_y, 0), inflate=i / 128)
        cx(m, nome + "f", (-comp / 2, cubo_y + r, -1.0), (comp / 2, cubo_y + r + 0.5, 1.0), ferro, rot=(0, 0, ang),
           pivot=(0, cubo_y, 0), inflate=i / 128)
    for i, ang in enumerate((-22.5, 0, 22.5, 45)):                 # o aro inteiro até onde quebrou
        camba(f"c{i}", ang, 4.0, i)
    # a camba de baixo, em pé, junto da lama
    cx(m, "c3", (-8.0, 0.0, -1.25), (-6.5, 4.5, 1.25), madeira)
    cx(m, "c3f", (-8.5, 0.0, -1.0), (-8.0, 4.5, 1.0), ferro)
    cx(m, "c4", (-8.0, cubo_y - 2.0, -1.25), (-6.5, cubo_y + 2.0, 1.25), madeira, rot=(0, 0, -22.5), pivot=(0, cubo_y, 0))
    cx(m, "c4f", (-8.5, cubo_y - 2.0, -1.0), (-8.0, cubo_y + 2.0, 1.0), ferro, rot=(0, 0, -22.5), pivot=(0, cubo_y, 0))
    for i, (ang, comp) in enumerate(((0, 6.5), (45, 6.5), (-22.5, 6.5), (22.5, 3.0))):
        cx(m, f"raio{i}", (-0.75, cubo_y, -0.75), (0.75, cubo_y + comp, 0.75), tabuas(MADEIRA, "y", 4.0, 3, 2.0),
           rot=(0, 0, ang), pivot=(0, cubo_y, 0), inflate=i / 128)
    cx(m, "cubo", (-2.0, 0.0, -2.0), (2.0, 2.5, 2.0), tabuas(MADEIRA, "z", 4.0, 1, 1.0))
    cx(m, "eixo", (-1.0, 0.5, -2.5), (1.0, 2.0, 2.5), ferro)
    # o pedaço partido, deitado
    cx(m, "solta", (3.0, 1.0, -6.0), (8.0, 2.5, -4.0), madeira, rot=(0, -22.5, 0), pivot=(5, 1, -5))
    cx(m, "solta_apoio", (4.5, 0.0, -5.5), (6.0, 1.0, -4.5), cor(LAMA[1]))
    capim(m, -4.5, -3.0, 10.0, 0, 3)


def cabeca(m):
    monte(m, -7.0, -7.0, 7.0, 7.0, 1.0, seed=4)
    kw = dict(pivot=(0, 0, 0), rot=(0, 0, -22.5))

    def rosto(c, rgb):
        if c["n"][2] > -0.5:
            return rgb
        x, y = np.asarray(c["X"], float), np.asarray(c["Y"], float)
        orbita = (np.abs(np.abs(x) - 2.25) < 1.75) & (np.abs(y - 5.0) < 1.25)
        boca = (np.abs(x) < 2.0) & (np.abs(y - 1.75) < 0.5)
        rgb = np.where(orbita[..., None], BARRO[0], rgb)
        rgb = np.where(boca[..., None], BARRO[0] * 0.75, rgb)
        gasto = (np.hypot(x + 2.5, y - 3.0) < 1.6)                                # a face comida pela água
        return np.where(gasto[..., None], BARRO[4], rgb)
    pele = liso(BARRO, 2, 2.0, rosto, manchas=0.03, cor_mancha=LIMO[2])
    cx(m, "rosto", (-4.0, 0.0, -3.5), (4.0, 8.0, 3.0), pele, **kw)
    cx(m, "testa", (-4.5, 6.5, -4.0), (4.5, 7.5, 3.5), liso(BARRO, 2, 2.0, manchas=0.1, cor_mancha=LIMO[2]), **kw)
    cx(m, "nariz", (-0.75, 2.75, -5.0), (0.75, 6.25, -3.5), liso(BARRO, 3, 1.0), **kw)

    def palpebra(c):                                               # de olhos fechados: a pálpebra e o risco
        y = np.asarray(c["Y"], float)
        rgb = np.where((y < 4.75)[..., None], BARRO[0] * 0.7, BARRO[4])
        return Paint(rgb=rgb)
    palpebra._face = True
    for s_ in (-1, 1):
        x0, x1 = sorted((s_ * 1.25, s_ * 3.25))
        cx(m, f"olho{s_}", (x0, 4.25, -4.0), (x1, 5.25, -3.5), palpebra, **kw)
        x0, x1 = sorted((s_ * 0.75, s_ * 3.75))
        cx(m, f"sobr{s_}", (x0, 5.75, -4.5), (x1, 6.25, -3.5), liso(BARRO, 3, 0.5), **kw)
    cx(m, "labio", (-1.5, 2.0, -4.0), (1.5, 2.5, -3.5), liso(BARRO, 3, 0.5), **kw)
    cabelo = liso(BARRO, 1, 2.0, manchas=0.12, cor_mancha=LIMO[1], seed=6)
    cx(m, "coroa", (-3.5, 8.0, -3.0), (3.0, 9.5, 3.0), cabelo, **kw)
    cx(m, "nuca", (-4.5, 2.0, 2.5), (4.5, 8.5, 4.5), cabelo, **kw)
    for s in (-1, 1):
        x0, x1 = sorted((s * 4.0, s * 5.0))
        cx(m, f"orelha{s}", (x0, 2.5, -1.0), (x1, 5.5, 1.5), pele, inflate=s / 256, **kw)
    cx(m, "queixo", (-2.0, 0.0, -4.0), (2.0, 1.5, -3.0), pele, **kw)
    cx(m, "caco", (3.5, 0.5, -7.0), (6.0, 2.0, -5.0), liso(BARRO, 2, 0.5), rot=(0, 22.5, 0), pivot=(4.5, 0.5, -6))
    capim(m, -6.0, 1.0, 10.0, 45, 4)


def sino(m):
    monte(m, -7.0, -7.0, 7.0, 7.0, 1.0, seed=5)
    kw = dict(pivot=(0, 0, 0), rot=(0, 0, 22.5))

    def racha(c, rgb):
        x, y = np.asarray(c["X"], float), np.asarray(c["Y"], float)
        if c["n"][2] < -0.5:
            corte = np.abs(x - 0.6 - 1.2 * np.sin(y * 1.4)) < 0.35 + 0.25 * (y < 3)
            corte &= y < 6.0
            rgb = np.where(corte[..., None], np.array((24, 22, 20), float), rgb)
        risca = np.abs(y - 2.25) < 0.3
        return np.where(risca[..., None], BRONZE[4], rgb)
    p = liso(BRONZE, 2, 1.5, racha, manchas=0.2, cor_mancha=VERDETE[1], seed=8)
    for i, (y0, y1, r) in enumerate(((0.0, 1.5, 5.5), (1.5, 3.0, 4.5), (3.0, 6.5, 3.5), (6.5, 8.0, 3.0), (8.0, 9.0, 2.0))):
        cx(m, f"s{i}a", (-r, y0, -r + 1.0), (r, y1, r - 1.0), p, **kw)
        cx(m, f"s{i}b", (-r + 1.0, y0, -r), (r - 1.0, y1, r), p, inflate=1 / 64, **kw)
    for i, (a, b) in enumerate((((-2.0, 9.0, -0.75), (-1.0, 11.0, 0.75)), ((1.0, 9.0, -0.75), (2.0, 11.0, 0.75)),
                                ((-2.0, 11.0, -1.0), (2.0, 12.0, 1.0)))):
        cx(m, f"orelha{i}", a, b, liso(BRONZE, 1, 0.0), inflate=i / 128, **kw)
    capim(m, 5.5, -4.5, 9.0, -45, 5)


def pratos(m):
    monte(m, -7.5, -7.0, 7.5, 7.0, 1.0, seed=6)

    def prato(nome, x, y, z, r, i, tom=3, rot=(0, 0, 0)):
        def aro(c, rgb):
            if c["n"][1] < 0.5:
                return rgb
            d = np.hypot(np.asarray(c["X"], float) - x, np.asarray(c["Z"], float) - z)
            rgb = np.where((np.abs(d - (r - 1.25)) < 0.35)[..., None], np.array((88, 112, 128), float), rgb)
            return np.where((d < r - 2.5)[..., None], np.asarray(rgb) * 0.9, rgb)
        p = liso(LOUCA, tom, 1.0, aro, manchas=0.035, cor_mancha=LAMA[2], seed=i + 9)
        kw = dict(pivot=(x, y, z), rot=rot)
        cx(m, f"{nome}a", (x - r, y, z - r + 1.5), (x + r, y + 0.5, z + r - 1.5), p, **kw)
        cx(m, f"{nome}b", (x - r + 1.5, y, z - r), (x + r - 1.5, y + 0.5, z + r), p, inflate=1 / 128, **kw)
        cx(m, f"{nome}c", (x - r + 0.5, y, z - r + 0.5), (x + r - 0.5, y + 0.5, z + r - 0.5), p, inflate=1 / 64, **kw)
    # a pilha torta: cada um escorregou um pouco
    for i, (x, z, ang) in enumerate(((-1.5, 0.5, 0), (-2.25, 0.0, 22.5), (-1.0, 1.0, -22.5), (-2.0, 1.25, 45))):
        prato(f"p{i}", x, 0.5 + i * 1.0, z, 5.0, i, 3 - (i % 2 == 0), (0, ang, 0))
    prato("solto", 4.5, 1.0, -3.0, 3.5, 5, 3, (0, 0, 22.5))
    barro = liso(BARRO, 2, 1.0)
    kw = dict(pivot=(4.5, 0.5, 3.5), rot=(0, 0, -22.5))
    for j, (a, b) in enumerate((((3.0, 0.5, 2.0), (6.0, 4.5, 2.5)), ((3.0, 0.5, 4.5), (6.0, 4.5, 5.0)),
                                ((3.0, 0.5, 2.5), (3.5, 4.5, 4.5)), ((5.5, 0.5, 2.5), (6.0, 4.5, 4.5)))):
        cx(m, f"copo{j}", a, b, barro, inflate=j / 256, **kw)
    cx(m, "copo_f", (3.5, 0.5, 2.5), (5.5, 2.0, 4.5), cor((48, 34, 28)), **kw)
    for j, (a, b) in enumerate((((6.0, 3.0, 3.0), (7.5, 3.5, 4.0)), ((7.0, 1.5, 3.0), (7.5, 3.0, 4.0)),
                                ((6.0, 1.0, 3.0), (7.5, 1.5, 4.0)))):
        cx(m, f"asa{j}", a, b, barro, inflate=j / 200, **kw)
    capim(m, 1.0, 6.0, 8.0, 22.5, 6)


def remo(m):
    monte(m, -5.5, -5.5, 5.5, 5.5, 1.5, seed=7)
    haste = tabuas(MADEIRA, "y", 4.0, 3, 2.5)

    def faixa(c, rgb):
        y = np.asarray(c["Y"], float)
        return np.where(((y > 11.0) & (y < 12.5))[..., None], np.array((116, 58, 46), float), rgb)
    pa = tabuas(MADEIRA, "y", 2.5, 2, 2.5, faixa)
    kw = dict(pivot=(0, 0, 0), rot=(0, 0, 22.5))
    # a pá para cima, quebrada em bico; o cabo sumiu na lama
    cx(m, "haste", (-1.0, 0.0, -0.75), (1.0, 8.0, 0.75), haste, **kw)
    cx(m, "ombro", (-1.75, 7.5, -0.5), (1.75, 10.0, 0.5), pa, **kw)
    cx(m, "pa", (-2.75, 9.5, -0.5), (2.25, 14.0, 0.5), pa, inflate=1 / 64, **kw)
    for i, (x0, x1, y1) in enumerate(((-2.75, -1.25, 17.5), (-1.25, 0.25, 15.0), (0.25, 1.25, 16.0))):
        cx(m, f"farpa{i}", (x0, 14.0, -0.5), (x1, y1, 0.5), pa, inflate=i / 160, **kw)
    # o pedaço que partiu, deitado ao lado
    cx(m, "caco", (-1.0, 1.0, -6.0), (6.0, 2.0, -3.0), tabuas(MADEIRA, "x", 2.5, 2, 1.0), rot=(0, -22.5, 0),
       pivot=(2.5, 1.5, -4.5))
    cx(m, "caco_apoio", (1.5, 0.0, -5.0), (3.5, 1.0, -4.0), cor(LAMA[1]))
    capim(m, 2.5, 1.5, 11.0, -22.5, 7)
    capim(m, -2.5, -2.0, 6.0, 45, 2, "capim2")


def berco(m):
    monte(m, -7.5, -7.0, 7.5, 7.0, 1.0, seed=8)
    madeira = tabuas(MADEIRA, "x", 2.5, 3, 1.5)
    lado = tabuas(MADEIRA, "x", 2.0, 2, 1.5)
    # de borco: o fundo (três ripas) no alto, as laterais abaixo, a cabeceira mais alta toca a lama
    for i, z in enumerate((-4.0, -1.25, 1.75)):
        cx(m, f"ripa{i}", (-5.5, 4.5 if i != 1 else 4.25, z), (5.5, 5.5 if i != 1 else 5.25, z + 2.5), madeira,
           inflate=i / 128)
    for s, z in ((-1, -4.75), (1, 3.75)):
        cx(m, f"lat{s}", (-5.5, 0.5, z), (5.5, 4.5, z + 1.0), lado)
    for s, x in ((-1, -6.5), (1, 5.5)):
        cx(m, f"cab{s}", (x, 0.0, -5.0), (x + 1.0, 5.0 if s > 0 else 6.0, 5.0), tabuas(MADEIRA, "z", 2.5, 2, 1.5))
        # o embalo: a travessa curva que agora aponta para cima
        yb = 5.0 if s > 0 else 6.0
        cx(m, f"emb{s}m", (x - 0.25, yb, -3.0), (x + 1.25, yb + 2.0, 3.0), madeira, inflate=1 / 64)
        for t in (-1, 1):
            z0, z1 = sorted((t * 3.0, t * 7.0))
            cx(m, f"emb{s}{t}", (x - 0.25, yb, z0), (x + 1.25, yb + 1.5, z1), madeira, rot=(22.5 * t, 0, 0),
               pivot=(x, yb + 0.5, t * 3.0))

    def pano(c):
        x, y = np.asarray(c["X"], float), np.asarray(c["Y"], float)
        dobra = np.sin(x * 1.5 + y * 0.4)
        tom = np.array([(104, 104, 110), (134, 132, 132), (164, 158, 150)], float)[np.where(dobra > 0.4, 2, np.where(
            dobra < -0.5, 0, 1))]
        fim = 0.4 + 1.4 * np.abs(np.sin(x * 2.1))
        return Paint(rgb=lodo(c, tom, 1.0), alpha=(y > fim).astype(float))
    pano._face = True
    m.card("root", "pano", (-2.0, 0.0, -4.75), (3.5, 4.5, -4.75), pano, pivot=(0, 4.5, -4.75), rot=(22.5, 0, 0))
    capim(m, 6.5, -5.5, 8.0, 45, 8)


def model(m, face, look):
    (bau, balde, roda, cabeca, sino, pratos, remo, berco)[look](m)
    for i, cube in enumerate(m.cubes):                              # peças que se atravessam: nenhum plano repetido
        if cube.size[0] and cube.size[1] and cube.size[2]:
            cube.inflate += (i % 19) / 320
