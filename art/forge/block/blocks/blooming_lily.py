"""Nenúfar com flor (Vau): o filhote da folha gigante, com folhas redondas pousadas na água e uma flor de lótus pálida.

Ponto focal: o miolo verde-água no fundo de uma taça de pétalas de pérola. Só o miolo e o pé das pétalas de dentro acendem.

Como a flor é feita (o modelo só gira num eixo, em passos de 22,5):
  pétala nos eixos (N, L, S, O)   trechos inclinados de verdade, que se curvam para cima
  pétala nas diagonais            a mesma pétala girada no plano, subindo em degraus de meio pixel
  anéis                           o de fora cai nos vãos do de dentro (22,5 graus de diferença), como no lótus
A forma da pétala e da folha é recortada por alfa; cada pétala tem a sua altura (LIFT), senão as de cima se sobrepõem no
mesmo plano e tremem.

Desenhos (`look`): 0 aberta, 1 botão, 2 par (uma aberta e outra a meio), 3 grande (a do ponto focal).
y = 0 é o bloco acima da água; a água para em -1,78, então a folha vai de -2 a -1,5.
"""
import math

import numpy as np

from forge.block.blocks import giant_lily_pad as G
from forge.block.blocks import _vau as V
from forge.block.blocks._pitcher import ramp
from forge.core import Paint

META = dict(name="Nenúfar com flor", name_en="Blooming lily", kind="shape", faces=["floor"], k=2,
            looks=["aberta", "botão", "par", "grande"], on_water=True, sound="grass", light=7, collision=False,
            outline="bounds", quantize="lab", max_colors=48, texture=128,
            desc="Folhas redondas na água com uma flor pálida de miolo aceso.")

mix = G.mix
WATER = -2.0
LIFT = 1 / 48

# do pé à ponta da pétala: verde do cálice, pérola fria, rosa na ponta
PEARL = [(134, 166, 142), (186, 204, 190), (222, 224, 226), (234, 226, 234), (228, 196, 214), (206, 146, 178)]
BACK = [(104, 134, 108), (150, 168, 150), (188, 184, 194), (196, 176, 194), (200, 160, 184), (196, 142, 174)]
FOOT = [mix(V.AQUA[2], PEARL[0], 0.35), mix(V.AQUA[3], PEARL[1], 0.45), mix(V.AQUA[3], PEARL[2], 0.75), PEARL[2], PEARL[3], PEARL[4]]      # pé aceso (anéis de dentro)
SEPAL = [V.LEAF[1], V.LEAF[2], mix(V.LEAF[2], V.LEAF_YOUNG[2], 0.5), V.LEAF_YOUNG[2], mix(V.LEAF_YOUNG[3], BACK[3], 0.3)]


# ============================================================================ peças em volta de um centro

def _place(q, cx, cz, rho, a):
    """(para fora, para o lado) -> (x, z); q = 0 norte, 1 leste, 2 sul, 3 oeste."""
    return ((cx + a, cz - rho), (cx + rho, cz + a), (cx - a, cz + rho), (cx - rho, cz - a))[q]


def _local(q, cx, cz, X, Z):
    dx, dz = X - cx, Z - cz
    return ((-dz, dx), (dx, dz), (dz, -dx), (-dx, -dz))[q]


def plate(m, name, at, step, rho, y, length, width, elev, paint, tags=(), thick=0.5, inflate=0.0):
    """Uma chapa grossa que sai de `at` = (x, z) na direção `step` (passos de 22,5, no relógio a partir do norte), da
    distância rho e altura y, com `elev` graus de subida (0 deitada, 90 em pé). Só as direções dos eixos aceitam subida
    no meio do caminho. paint(s, a, up, c): s = px ao longo, a = px para o lado, up = +1 na face de dentro."""
    q = ((step + 2) // 4) % 4
    yaw = (step - 4 * ((step + 2) // 4)) * 22.5
    cx, cz = at
    upright = elev > 45
    if upright:
        r0, r1, y0, y1 = rho - thick / 2, rho + thick / 2, y, y + length
    else:
        r0, r1, y0, y1 = rho, rho + length, y, y + thick
    p, s = _place(q, cx, cz, r0, -width / 2), _place(q, cx, cz, r1, width / 2)
    lo = (min(p[0], s[0]), y0, min(p[1], s[1]))
    hi = (max(p[0], s[0]), y1, max(p[1], s[1]))
    kw = {}
    tilt = (elev - 90) if upright else elev
    if yaw:
        assert not tilt, f"{name}: na diagonal a chapa só fica deitada ou em pé"
        kw = dict(pivot=(cx, 0.0, cz), rot=(0.0, -yaw, 0.0))
    elif tilt:
        px, pz = _place(q, cx, cz, rho, 0.0)
        kw = dict(pivot=(px, y, pz), rot=((tilt, 0, 0), (0, 0, tilt), (-tilt, 0, 0), (0, 0, -tilt))[q])

    def fn(c):
        out, a = _local(q, cx, cz, np.asarray(c["X"], float), np.asarray(c["Z"], float))
        Y = np.asarray(c["Y"], float)
        s = np.clip(Y - y if upright else out - rho, 0.01, length - 0.01)
        a = np.clip(a, -width / 2 + 0.24, width / 2 - 0.24)
        if not thick:                                                # card: os dois lados são a face de dentro
            return paint(s, a, 1.0, c)
        d = (rho - out) if upright else (Y - y - thick / 2)
        side = float(np.mean(d)) if np.ptp(d) < 1e-6 else 0.0        # nas faces finas d varia: lado neutro
        return paint(s, a, np.sign(side) if abs(side) > thick * 0.4 else 0.0, c)
    fn._face = True
    return m.box("root", name, lo, hi, fn, tags=tags, inflate=inflate, **kw)


# ============================================================================ pétala

def outline(t, blunt):
    """Meia largura da pétala (0..1) em t (0 no pé, 1 na ponta): larga no meio e afinando em degraus de um texel."""
    return np.interp(t, (0, 0.2, 0.42, 0.7, 1.0), (0.55, 0.85, 1.0, 0.6, blunt))


def petal(m, name, at, step, rho, y, path, width, colors=PEARL, back=BACK, tone=0.0, lit=0, span=(0.0, 1.0), blunt=0.1, glow=8):
    """path = [(subida, comprimento[, degrau[, grossura]])]; a ponta vai em card (grossura 0): recortada, não fica oca de lado. lit = quantos trechos do pé acendem. span = parte da rampa usada."""
    total = sum(p[1] for p in path)
    s0 = 0.0
    for i, p in enumerate(path):
        e, length = p[0], p[1]
        y += p[2] if len(p) > 2 else 0.0
        t0, t1 = s0 / total, (s0 + length) / total
        widest = max(float(outline(t, blunt)) for t in np.linspace(t0, t1, 9))
        w = round(width * widest - 0.5) + 0.5                                  # texels ímpares: bico de 1

        def paint(s, a, up, c, s0=s0):
            t = (s + s0) / total
            half = outline(t, blunt) * width / 2
            u = span[0] + (span[1] - span[0]) * t
            fold = np.abs(a) / np.maximum(half, 0.3)
            if up >= 0:                                           # a borda tem a cor da frente: não risca a flor
                rgb = ramp(colors, u, 8) * (1.0 + tone)
                rim = (fold > 0.7) & (t < 0.56)                   # a beirada escurece: separa uma pétala da outra
                rgb = np.where(rim[..., None], rgb * np.array((0.92, 0.90, 0.93)), rgb)
            else:
                rgb = ramp(back, u, 5)
                if c["n"][1] < -0.5:
                    rgb = np.broadcast_to(np.array(BACK[2], float) * 0.85, rgb.shape)
            return Paint(rgb=np.clip(rgb, 0, 255), alpha=np.where(np.abs(a) <= np.maximum(half, 0.26), 1.0, 0.0))
        plate(m, f"{name}{i}", at, step, rho, y, length, w, e, paint, thick=p[3] if len(p) > 3 else 0.5, tags=("noshade",) + ((f"light:{glow}",) if i < lit else ()))
        a = math.radians(e)
        rho += math.cos(a) * length
        y += math.sin(a) * length
        s0 += length


# ============================================================================ miolo e haste

def octagon(m, name, at, y, r, h, paint, tags=()):
    """Prisma de oito lados de verdade: quatro barras cruzadas da largura do lado."""
    x, z = at
    w = max(0.5, round(r * 0.83 * 2) / 2)
    for j, (a, b, yaw) in enumerate(((r, w / 2, 0), (w / 2, r, 0), (r, w / 2, 45), (w / 2, r, 45))):
        m.box("root", f"{name}{j}", (x - a, y - LIFT * j, z - b), (x + a, y + h - LIFT * j, z + b), paint, pivot=(x, 0, z),
              rot=(0, yaw, 0), tags=tags)


CALM = [mix(V.AQUA[2], V.AQUA[3], 0.4), V.AQUA[3]]              # receptáculo: dois tons vizinhos
STAMEN = [mix(V.AQUA[3], PEARL[1], 0.5), mix(V.AQUA[4], (236, 230, 226), 0.65)]        # filete e antera


def core(m, name, at, y, h, crown=True):
    """Receptáculo pequeno e calmo, claro no meio, com uma coroa de estames pálidos que abre em volta."""
    x, z = at

    def paint(c):
        i = 1 if c["n"][1] > 0.5 and not c["cube"].rot[1] else 0       # nada de desenho no meio: em cruz, vira símbolo
        return Paint(rgb=np.broadcast_to(np.array(CALM[i], float), np.shape(c["X"]) + (3,)))
    paint._face = True
    for j, yaw in enumerate((0, 45)):
        m.box("root", f"{name}{j}", (x - 0.75, y - LIFT * j, z - 0.75), (x + 0.75, y + h - LIFT * j, z + 0.75), paint,
              pivot=(x, 0, z), rot=(0, yaw, 0), tags=("light:13", "noshade"))

    def comb(s, a, up, c):
        k = np.rint(np.abs(a) * 2).astype(int)                                # colunas de meio pixel: 0, 1, 2
        tall = np.where(k == 0, 1.5, 1.0)
        return Paint(rgb=np.array(STAMEN, float)[np.where(s > tall - 0.5, 1, 0)],
                     alpha=np.where((k % 2 == 0) & (s < tall), 1.0, 0.0))
    for i, st in enumerate(AXES if crown else ()):
        plate(m, f"{name}_st{i}", at, st, 0.7, y + h - 0.4 + LIFT * i, 1.5, 2.5, 45, comb, tags=("light:9", "noshade"),
              thick=0.0)


def stalk(m, name, at, y1, w=1.0, y0=-2.5):
    x, z = at
    y1 = y0 + round((y1 - y0) * 2) / 2

    def paint(c):
        i = np.where(np.asarray(c["wy"], float) > y1 - 1, 2, 1) + (1 if c["n"][0] < -0.5 or c["n"][2] < -0.5 else 0)
        return Paint(rgb=np.array(V.STEM, float)[i])
    paint._face = True
    m.box("root", name, (x - w / 2, y0, z - w / 2), (x + w / 2, y1, z + w / 2), paint)


# ============================================================================ folha

def leaf(m, name, at, r, y, notch, turn=0, rim=(), seed=0):
    """Folha redonda de raio r. notch = direção da fenda (passos de 22,5). rim = [(direção, altura)]: pedaços da
    beirada que viram para cima, vinho por fora."""
    x, z = at
    na = math.radians(notch * 22.5)
    nx, nz = math.sin(na), -math.cos(na)
    v = seed % 3

    def paint(c):
        X, Z = np.asarray(c["wx"], float) - x, np.asarray(c["wz"], float) - z
        n = c["n"]
        d = np.hypot(X, Z)
        ang = np.arctan2(Z, X)
        lim = r * (0.965 + 0.035 * np.cos(5 * ang + seed)) - 0.05
        along, off = X * nx + Z * nz, np.abs(X * nz - Z * nx)
        slit = (along > r * 0.12) & (off < 0.30 + 0.24 * (along - r * 0.12))
        alpha = np.where((d <= lim) & ~slit, 1.0, 0.0)
        if n[1] > 0.5:
            edge, lit, _ = G.cells(X * 1.5 + 5 * seed, Z * 1.5 + 3 * seed, v)
            i = np.where(lit > 0.35, 3, np.where(lit < -0.5, 1, 2))
            rgb = G.TISSUE[i].copy()
            # nervuras claras que abrem do pé da fenda, sem luz
            k = 7
            da = (ang - na + math.pi / 2) / (2 * math.pi / k)
            gap = np.abs(da - np.floor(da) - 0.5) * (2 * math.pi / k) * d
            rgb[(gap < 0.27) & (d > 0.5) & (d < r * 0.8)] = mix(V.LEAF[2], V.LEAF_YOUNG[2], 0.45)
            rgb[d < 0.6] = mix(V.LEAF[2], V.LEAF_YOUNG[2], 0.6)
            near = lim - d
            for w, t in ((1.2, 0.22), (0.6, 0.5)):
                rgb = np.where((near < w)[..., None], rgb * (1 - t) + np.array(V.LEAF_YOUNG[2], float) * t, rgb)
        elif n[1] < -0.5:
            rgb = np.broadcast_to(np.array(G.BELLY[1], float), X.shape + (3,))
        else:
            rgb = np.broadcast_to(np.array(G.OUT[2], float), X.shape + (3,))
        return Paint(rgb=np.rint(rgb), alpha=alpha)
    paint._face = True
    R2 = round(r * 2) / 2
    m.box("root", name, (x - R2, y, z - R2), (x + R2, y + 0.5, z + R2), paint, pivot=(x, 0, z), rot=(0, turn, 0))

    for i, (step, h) in enumerate(rim):
        w = round(r * 0.83 * 2) / 2

        def lip(s, a, up, c, h=h, w=w):
            top = h - s
            cap = c["n"][1] > 0.5
            if up > 0:
                rgb = np.where((top < 0.5)[..., None], np.array(G.IN[3], float), np.array(G.IN[1], float))
            elif cap:
                rgb = np.broadcast_to(np.array(mix(G.CREST, G.IN[1], 0.45), float), s.shape + (3,))
            else:
                rgb = np.where((top < 0.5)[..., None], np.array(G.OUT[4], float), np.array(G.OUT[2], float))
            low = (np.abs(a) > w / 2 - 0.5) & (top < 0.5) & (h > 0.9) & (not cap)      # as pontas baixam: onda
            return Paint(rgb=rgb, alpha=np.where(low | (cap & (h > 0.9) & (np.abs(a) > w / 2 - 0.5)), 0.0, 1.0))
        plate(m, f"{name}_rim{i}", at, step, r * 0.93, y + 0.02 + 0.01 * i, h, w, 90, lip)


# ============================================================================ flores

EVEN, ODD, AXES, DIAG = range(0, 16, 2), range(1, 16, 2), range(0, 16, 4), range(2, 16, 4)


# quanto cada pétala de fora cresce ou encolhe (px): o contorno não pode ser uma roda
UNEVEN = (0.5, -0.5, 0.0, 0.5, -0.5, 0.5, 0.0, -0.5)


def bloom(m, name, at, y, size=1.0, cup=False):
    """Flor aberta. size = 1 dá uns 9 px de ponta a ponta. cup: mais um anel, a taça de dentro."""
    z = lambda v: max(0.5, round(v * size * 2) / 2)
    f = lambda v: v * size
    for i, st in enumerate(ODD):                            # anel de fora: deitado, ponta que levanta
        path = [(0, z(1.8)), (0, z(1.9) + UNEVEN[i], 0.5, 0.0)]
        petal(m, f"{name}_o{i}", at, st, f(0.8) - 0.1 * (i % 3), y + LIFT * i, path, 3.1 * size, tone=-0.03 - 0.06 * (i % 2),
              span=(0.3, 1.0))
    for i, st in enumerate(AXES):                           # anel do meio, nos eixos: curva de verdade
        petal(m, f"{name}_a{i}", at, st, f(0.7), y + 0.6 + LIFT * i, [(22.5, z(1.2)), (45, z(1.6) + 0.5 * (i % 2), 0.4, 0.0)],
              2.6 * size, colors=FOOT, tone=0.02, lit=1, span=(0.0, 0.92))
    for i, st in enumerate(DIAG):                           # anel do meio, nas diagonais: degraus
        petal(m, f"{name}_d{i}", at, st, f(0.7), y + 0.75 + LIFT * i,
              [(0, z(1.2)), (0, z(1.5) + 0.5 * (i % 2), 0.5, 0.0)], 2.6 * size, colors=FOOT, tone=-0.03, lit=1, span=(0.0, 0.92))
    for i, st in enumerate(AXES if cup else ()):
        petal(m, f"{name}_i{i}", at, st, f(1.15), y + 1.0 + LIFT * i, [(67.5, 2.0 + 0.5 * (i % 2), 0.0, 0.0)], 2.0, colors=FOOT,
              tone=0.02, lit=1, span=(0.1, 0.9), glow=5)
    core(m, f"{name}_core", at, y + 0.2, 1.5)


def half_open(m, name, at, y):
    """Flor a meio: cálice fechado de oito lados e a taça de pétalas que sai da beirada dele."""
    def cup(c):
        t = np.clip((np.asarray(c["wy"], float) - y) / 1.0, 0, 1)
        return Paint(rgb=np.where((t > 0.5)[..., None], np.array(BACK[1], float), np.array(SEPAL[2], float)))
    cup._face = True
    octagon(m, f"{name}_c", at, y, 1.25, 1.0, cup)
    for i, st in enumerate(AXES):
        petal(m, f"{name}_a{i}", at, st, 1.2, y + 0.4 + LIFT * i, [(67.5, 3.0 + 0.5 * (i % 2), 0.0, 0.0)], 2.7, tone=-0.05,
              span=(0.1, 1.0), blunt=0.2)
    for i, st in enumerate(DIAG):
        petal(m, f"{name}_d{i}", at, st, 1.3, y + 0.3 + LIFT * i, [(90, 3.0, 0.0, 0.0)], 2.7, tone=0.02, span=(0.1, 0.95))
    core(m, f"{name}_core", at, y + 0.4, 1.0, crown=False)


def bud(m, name, at, y):
    """Botão fechado: oito lados que afinam em bico, abraçados por quatro sépalas; entre elas, frestas finas de luz."""
    x, z = at

    def paint(c):
        t = np.clip((np.asarray(c["wy"], float) - y) / 4.0, 0, 1)
        rgb = ramp(BACK if c["cube"].rot[1] else PEARL, 0.2 + 0.8 * t, 8) * 0.97
        return Paint(rgb=np.clip(rgb, 0, 255))
    paint._face = True
    octagon(m, f"{name}_b", at, y, 1.25, 2.5, paint, ("noshade",))
    octagon(m, f"{name}_t", at, y + 2.51, 1.0, 0.5, paint, ("noshade",))
    m.box("root", f"{name}_n", (x - 0.5, y + 3.02, z - 0.5), (x + 0.5, y + 3.52, z + 0.5), paint, tags=("noshade",))
    m.box("root", f"{name}_p", (x - 0.25, y + 3.53, z - 0.25), (x + 0.25, y + 4.03, z + 0.25), paint, tags=("noshade",))

    def slit(s, a, up, c):
        return Paint(rgb=np.array((V.AQUA[2], V.AQUA[3]), float)[np.where((s > 0.5) & (s < 1.5), 1, 0)])
    for i, (st, y0, h) in enumerate(zip((2, 10), (0.3, 0.6), (2.0, 1.5))):      # lados opostos: duas à vista viram olhos
        plate(m, f"{name}_g{i}", at, st, 1.28, y + y0, h, 0.5, 90, slit,
              tags=("light:13", "noshade"), inflate=-0.12)      # um quarto de pixel de largura
    for i, st in enumerate(AXES):
        petal(m, f"{name}_s{i}", at, st, 1.5, y - 0.42 + LIFT * i, [(90, 1.0), (90, 1.5 + 0.5 * (i % 2), 0.0, 0.0)], 2.2,
              colors=SEPAL, back=SEPAL)


# ============================================================================ desenhos

def opened(m):
    leaf(m, "la", (3.4, 3.0), 4.4, WATER, 13, 22.5, [(2, 0.5), (4, 1.0), (6, 1.0), (8, 0.5)], 1)
    leaf(m, "lb", (-4.2, 3.6), 3.4, WATER + 0.09, 3, 0, [(9, 1.0), (11, 0.5)], 2)
    leaf(m, "lc", (3.6, -4.6), 3.0, WATER + 0.17, 11, -22.5, [(1, 0.5), (3, 1.0)], 4)
    at = (-1.6, -1.6)
    stalk(m, "st", at, -1.5)
    bloom(m, "f", at, -1.25)


def closed(m):
    leaf(m, "la", (-2.8, 2.6), 4.5, WATER, 2, 22.5, [(8, 0.5), (10, 1.0), (12, 1.0), (14, 0.5)], 3)
    leaf(m, "lb", (4.2, -3.2), 3.4, WATER + 0.09, 11, 0, [(2, 1.0), (4, 0.5), (0, 0.5)], 5)
    at = (0.6, -1.6)
    stalk(m, "st", at, 0.53, y0=-2.47)
    bud(m, "f", at, 0.6)


def pair(m):
    leaf(m, "la", (3.2, 3.4), 4.2, WATER, 14, 22.5, [(4, 1.0)], 2)
    leaf(m, "lb", (-4.4, -4.0), 3.2, WATER + 0.09, 6, 0, [], 1)
    a, b = (-2.6, 1.6), (3.6, -3.8)
    stalk(m, "sa", a, -1.5)
    stalk(m, "sb", b, -0.06, y0=-2.56)
    bloom(m, "f", a, -1.25)
    half_open(m, "g", b, 0.0)


def large(m):
    leaf(m, "la", (3.6, 3.4), 4.4, WATER, 14, 22.5, [(4, 1.0), (6, 1.0), (8, 0.5)], 1)
    leaf(m, "lb", (-4.3, -3.6), 3.6, WATER + 0.09, 6, 0, [(12, 1.0), (14, 0.5)], 2)
    at = (-0.4, -0.2)
    stalk(m, "st", at, -1.0, 1.5)
    bloom(m, "f", at, -0.75, 1.28, cup=True)


def model(m, face, variant):
    (opened, closed, pair, large)[variant](m)
