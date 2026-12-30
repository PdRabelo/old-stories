"""As oito peças do achado do rio (`river_keepsake.py`): pintura gasta, nó, etiqueta e uma função por objeto.

Referencial de parts.py (px do bloco, origem no centro do chão, frente para o norte). O osso `obj` inclina o objeto
inteiro quando ele pende torto (bota, sapato): as caixas são desenhadas a prumo e o osso gira tudo num eixo só (Z).
"""
import numpy as np

from forge.block import parts as P
from forge.core import Paint, cell_rand, noise3

from ._vau import CORD, PAPER, RUST, WET_WOOD, cord, cord_paint, tag

LEATHER = [(38, 27, 22), (64, 44, 33), (96, 67, 48), (128, 94, 68), (160, 126, 94)]        # bota encharcada
SOLE = [(58, 44, 34), (88, 68, 50), (120, 97, 72), (150, 126, 96), (176, 154, 122)]
KID = [(68, 44, 34), (104, 68, 50), (140, 96, 72), (172, 126, 98), (202, 160, 130)]        # couro do sapatinho, já rosado
BRASS_OLD = [(46, 38, 28), (78, 63, 40), (112, 92, 56), (146, 124, 80), (178, 158, 112)]   # latão sem polimento
ENAMEL = [(34, 45, 56), (50, 67, 82), (72, 93, 108), (102, 122, 132), (142, 156, 158)]  # esmalte azul lavado
LINEN = [(104, 92, 74), (138, 124, 100), (170, 156, 128), (194, 182, 154), (212, 202, 178)]
DRESS = [(56, 62, 76), (82, 90, 104), (108, 116, 128), (134, 140, 148), (158, 162, 164)]
YARN = [(50, 34, 26), (78, 54, 38), (106, 76, 52), (134, 100, 70), (160, 126, 92)]
ROSE = [(96, 48, 46), (130, 70, 64), (160, 96, 86), (182, 124, 110)]
WICKER = [(66, 52, 36), (98, 78, 52), (132, 108, 74), (164, 140, 100), (192, 170, 130)]
MOSS = [(48, 60, 34), (70, 84, 44), (94, 108, 58)]
BLUE = [(58, 76, 90), (80, 102, 116), (106, 128, 138), (134, 152, 156)]
INK = (52, 42, 38)


# ============================================================================ pintura

def pick(ramp, t):
    """Cor da rampa no índice t (0 = mais escuro), em meios passos: poucos tons, em manchas limpas."""
    R = np.array(ramp, float)
    t = np.clip(np.round(np.asarray(t, float) * 2) / 2, 0, len(R) - 1)
    i = np.floor(t).astype(int)
    j = np.minimum(i + 1, len(R) - 1)
    f = (t - i)[..., None]
    return R[i] * (1 - f) + R[j] * f


def worn(ramp, base=2.0, patch=1.6, freq=0.35, edge=0.6, streak=None, moss=0.0, low=0.0, seed=0, post=None):
    """Material que ficou no rio: manchas grandes, quina gasta, veio (streak = eixo local 0/1/2), limo no que é
    baixo (moss 0..1) e o pé mais escuro (low). A face de baixo é clareada: a peça se vê de baixo e o jogo já a
    escurece. post(c, t, rgb) -> rgb: marcas próprias do objeto, em coordenadas locais (X, Y, Z)."""
    def fn(c):
        X, Y, Z = (np.broadcast_to(np.asarray(c[a], float), (c["h"], c["w"])) for a in "XYZ")
        s = seed + sum(map(ord, c["cube"].name))
        n = c["n"]
        q = [X, Y, Z]
        if streak is not None:
            q = [a * (0.35 if i == streak else 2.6) for i, a in enumerate(q)]
        t = base + (noise3(*q, freq, seed + 3) - 0.5) * patch
        t = t + (0.35 if n[1] > 0.5 else 0.45 if n[1] < -0.5 else -0.1 if n[2] > 0.5 else 0.1)
        r = cell_rand(X, Y, Z, 0.5, s)
        t = np.where((np.asarray(c["edge"]) < 1) & (r > 0.45) & (min(c["h"], c["w"]) > 2), t + edge, t)
        fy = np.broadcast_to(np.asarray(c["fy"], float), t.shape)
        t = t - low * (1 - fy)
        rgb = pick(ramp, t)
        if moss:
            g = noise3(X, Y * 0.7, Z, 0.45, seed + 41) + 0.25 * (0.5 - fy) + 0.1 * (r - 0.5)
            m = g > 1.0 - 0.6 * moss
            rgb[m] = pick(MOSS, 1.0 + 1.6 * (g - 0.7) + 0.6 * r)[m]
        if post:
            rgb = post(dict(c, X=X, Y=Y, Z=Z, r=r), t, rgb)
        return Paint(rgb=rgb)
    fn._face = True
    return fn


def mouth(side, dark, rim=0.75):
    """Boca de cano ou de sapato pintada na face de cima: aro claro e o fundo escuro."""
    def fn(c):
        p = side(c)
        if c["n"][1] < 0.5:
            return p
        rgb = np.array(p.rgb, float)
        rgb[np.asarray(c["edge"]) >= rim * c["k"] - 0.5] = dark
        return p._replace(rgb=rgb)
    fn._face = True
    return fn


def cut(paint, keep):
    """Recorte por alfa: keep(c) -> máscara do que fica (arame, vime)."""
    def fn(c):
        return paint(c)._replace(alpha=np.where(keep(c), 1.0, 0.0))
    fn._face = True
    return fn


# ============================================================================ amarração

def knot(m, name, x, y, z=0.0, w=2.0, h=1.5, ramp=CORD, tail=2.0):
    """Nó com uma ponta solta. y = embaixo do nó."""
    m.box("root", name, (x - w / 2, y, z - w / 2), (x + w / 2, y + h, z + w / 2), cord_paint("x", ramp, pitch=2.0))
    if tail:
        m.box("root", f"{name}_tail", (x - w / 2 - 0.5, y - tail + 0.5, z - 0.25), (x - w / 2, y + 0.5, z + 0.25),
              cord_paint("y", ramp))


def label(m, x, y, z=0.0, side=1, turn=0.0, w=3.0, h=3.5):
    """Etiqueta num fio que sai em diagonal de (x, y, z), para o lado `side`; turn = giro em Y (0 ou ±22,5)."""
    L = 2.5
    d = L * 0.7071
    m.box("root", "tag_thread", (x - 0.25, y - L, z - 0.25), (x + 0.25, y, z + 0.25), cord_paint("y", PAPER[:3]),
          pivot=(x, y, z), rot=(0, 0, 45 * side))
    c = tag(m, "tag", x + side * d, y - d + 0.25, z, w, h)
    if turn:
        c.pivot, c.rot = (x + side * d, y, z), (0, turn, 0)
    return c


def shift(m, dx):
    """Leva o objeto inteiro para o lado (o inclinado sai do centro do bloco depois de girar)."""
    mv = lambda p: (p[0] + dx,) + tuple(p[1:])
    for c in m.cubes:
        c.frm, c.to = mv(c.frm), mv(c.to)
        c.pivot = mv(c.pivot) if c.pivot else None
        paint = c.paint                                     # a pintura continua no referencial do desenho
        c.paint = _unshift(paint, dx)
    for b in m.bones.values():
        b.pivot = mv(b.pivot)


def _unshift(paint, dx):
    def fn(c):
        return paint(dict(c, X=np.asarray(c["X"]) - dx, wx=np.asarray(c["wx"]) - dx))
    fn._face = True
    return fn


# ============================================================================ os objetos

def boot(m):
    m.bone("obj", pivot=(1.5, 9.5, 0.0), rot=(0, 0, 22.5))
    b = lambda n, a, z, p, **k: m.box("obj", n, a, z, p, **k)

    def creases(c, t, rgb):                                 # vincos do tornozelo
        if abs(c["n"][1]) < 0.5:
            f = (c["Y"] + 0.35 * c["X"] * (abs(c["n"][2]) > 0.5)) % 2.5
            m1 = (f < 0.5) & (c["Y"] < 3.5) & (c["Y"] > -2)
            rgb[m1] = rgb[m1] * 0.72
        return rgb
    hide = worn(LEATHER, 2.0, seed=2, moss=0.45, post=creases)
    toe = worn(LEATHER, 2.4, seed=5, edge=0.9)
    cuff = mouth(worn(LEATHER, 2.9, seed=7), (20, 15, 13))
    sole = worn(SOLE, 2.0, streak=0, seed=4)
    b("shaft", (-1.5, 0.5, -2.5), (4.5, 8.5, 2.5), hide)
    b("cuff", (-2, 7.5, -3), (5, 10, 3), cuff)
    b("ankle", (-3, -2.5, -2.5), (4, 0.5, 2.5), hide)
    b("heel_cup", (-1, -5, -3), (4.5, -2.5, 3), toe)
    b("instep", (-7, -3, -2), (-2, -1, 2), toe, pivot=(-2, -1, 0), rot=(0, 0, 22.5))
    b("foot", (-7.5, -5, -3), (-1, -3, 3), hide)
    b("toe", (-8.5, -5, -2), (-7.5, -3.5, 2), toe)
    b("sole", (-2.5, -6, -3), (4.5, -5, 3), sole)
    b("heel", (1.5, -7.5, -2.5), (4.5, -6, 2.5), worn(SOLE, 1.0, seed=9))
    # a sola solta da ponta, aberta como dobradiça, e o forro escuro que aparece no vão
    b("sole_loose", (-8.5, -6, -2.5), (-2.5, -5, 2.5), worn(SOLE, 2.8, streak=0, seed=4), pivot=(-2.5, -5, 0), rot=(0, 0, 22.5))
    # correia com fivela no tornozelo e o puxador onde o cordão passa
    b("strap", (-2.5, 1.5, -3), (5, 3, 3), worn(LEATHER, 0.8, seed=11, edge=0.3))
    b("buckle", (0, 1, -3.5), (2.5, 3.5, -3), worn(BRASS_OLD, 2.8, seed=3))
    b("buckle_hole", (0.5, 1.5, -4), (1, 3, -3.5), worn(BRASS_OLD, 1.2, seed=3))
    # o cordão: laço em volta do cano
    b("noose", (-2.5, 6, -3.5), (5.5, 7, 3.5), cord_paint("x", pitch=2.0))
    cord(m, "cord", 2, 0, 8.5, 16)
    knot(m, "knot", 2, 10.5, tail=0)
    label(m, 2.5, 11.5, -0.5, side=1, turn=22.5)
    shift(m, -4.0)


def child_shoe(m):
    m.bone("obj", pivot=(0.0, 5.0, 0.0), rot=(0, 0, 22.5))
    b = lambda n, a, z, p, **k: m.box("obj", n, a, z, p, **k)

    def mend(c, t, rgb):                                    # o bico já foi remendado: pontos de linha clara
        if abs(c["n"][2]) > 0.5:
            on = (np.abs(c["X"] + 3.75) < 0.3) & (np.floor(c["Y"] * 2) % 2 == 0)
            rgb[on] = PAPER[2]
        return rgb
    hide = worn(KID, 2.0, seed=1, moss=0.2, low=0.3)
    toe = worn(KID, 2.6, seed=6, edge=0.9, post=mend)
    sole = worn(SOLE, 1.0, streak=0, seed=2)
    dark = (40, 26, 24)
    b("heel_cup", (3, -1, -2), (5, 3, 2), hide)                              # calcanhar alto
    b("side_n", (-2, -1, -2), (3, 0.5, -1.5), hide)                          # laterais baixas: a boca do sapato
    b("side_s", (-2, -1, 1.5), (3, 0.5, 2), hide)
    b("insole", (-2, -1, -1.5), (3, -0.5, 1.5), worn([dark, (58, 40, 36)], 0.4))
    b("toe", (-5.5, -1, -2), (-2, 0.5, 2), toe)
    b("toe_tip", (-6.5, -1, -1.5), (-5.5, 0, 1.5), toe)
    b("instep", (-5.5, 1, -1.5), (-1, 2.5, 1.5), toe, pivot=(-1, 2.5, 0), rot=(0, 0, 22.5))
    # a sola tem o desenho de um pé: bico redondo, cintura e salto (é o que se vê de baixo)
    b("sole", (-5.5, -1.5, -2.5), (-1, -1, 2.5), sole)
    b("sole_tip", (-6.5, -1.5, -1.5), (-5.5, -1, 1.5), sole)
    b("sole_waist", (-1, -1.5, -1.5), (2.5, -1, 1.5), sole)
    b("heel", (2.5, -2, -2.5), (5.5, -1, 2.5), sole)
    # tira com botão, em arco por cima da boca: por baixo dela se vê o outro lado
    strap = worn(KID, 1.3, seed=8, edge=0.3)
    b("strap_n", (0.5, -1, -2.5), (1.5, 2.5, -2), strap)
    b("strap_s", (0.5, -1, 2), (1.5, 2.5, 2.5), strap)
    b("strap_top", (0.5, 2.5, -2.5), (1.5, 3, 2.5), strap)
    b("button", (0.5, 0, -3), (1.5, 1, -2.5), worn(PAPER, 0.8))
    # o cordão já foi trocado: dois nós, e o de baixo velho e esverdeado
    old = [(48, 46, 32), (70, 68, 44), (98, 92, 62), (126, 118, 82), (150, 142, 104)]
    cord(m, "cord_old", 1.75, 0, 3, 9, ramp=old)
    knot(m, "knot_old", 1.75, 3.5, w=1.5, h=1.0, ramp=old, tail=0)
    knot(m, "knot", 1.75, 9, tail=2.0)
    cord(m, "cord", 1.75, 0, 10.5, 16)
    t = label(m, 2.25, 11, -0.5, side=1, turn=-22.5)
    ink = t.paint

    def aged(c):                                            # a etiqueta mais velha da árvore: a tinta quase saiu
        rgb = np.array(ink(c).rgb, float)
        return Paint(rgb=rgb * 0.45 + np.array((158, 136, 100), float) * 0.5)
    aged._face = True
    t.paint = aged
    shift(m, -2.0)


def watch(m):
    case = worn(BRASS_OLD, 2.3, seed=3, edge=0.8, moss=0.15)
    cx, cy, r = -3.5, 1.0, 4.5

    def dial(c):
        X, Y = np.asarray(c["wx"], float) - cx, np.asarray(c["wy"], float) - cy
        rgb = pick(PAPER, 2.9 - 1.5 * (noise3(X, Y, X * 0, 0.45, 8) > 0.62) - 0.5 * (np.hypot(X, Y) > 3.2))
        rr, a = np.hypot(X, Y), np.degrees(np.arctan2(Y, X)) % 90
        rgb[(rr > 2.6) & (rr < 3.4) & ((np.abs(X) < 0.5) | (np.abs(Y) < 0.5))] = INK
        rgb[(rr > 2.7) & (rr < 3.2) & ((np.abs(a - 30) < 7) | (np.abs(a - 60) < 7))] = (124, 106, 84)
        # parado às dez e vinte e pouco: um ponteiro sobe para a direita de quem olha, outro desce
        for (ex, ey), ln in (((0.45, 0.9), 2.6), ((-0.9, -0.35), 1.9)):
            u = X * ex + Y * ey
            v = np.abs(X * ey - Y * ex)
            rgb[(u > -0.3) & (u < ln) & (v < 0.42)] = INK
        return Paint(rgb=rgb)
    dial._face = True
    P.ring(m, "root", "rim", "z", -1.5, 1.5, r, 1.0, (cx, cy), case)
    P.disc(m, "root", "dial", dial, "z", -0.5, 3.5, 0.5, (cx, cy), toward=-1)
    P.disc(m, "root", "back", worn(BRASS_OLD, 1.8, seed=5), "z", 1.0, 3.5, 0.5, (cx, cy), toward=1)

    # a tampa aberta: disco preso na dobradiça de +X, para fora e para a frente
    def inside(c, t, rgb):
        if abs(c["n"][2]) > 0.5 or abs(c["n"][0]) > 0.5:
            d = np.hypot(c["X"] - (cx + 9), c["Y"] - cy)
            rgb[(d > 3.0) & (d < 3.6)] = BRASS_OLD[1]
        return rgb
    lid = P.disc(m, "root", "lid", worn(BRASS_OLD, 3.0, seed=9, post=inside), "z", -1.0, 4.5, 0.5, (cx + 9, cy), toward=-1)
    for c in lid:
        c.pivot, c.rot = (cx + r, cy, -1.0), (0, 45, 0)
    # coroa, argola e a corrente curta
    m.box("root", "crown", (cx - 1, cy + r, -1), (cx + 1, cy + r + 1.5, 1), worn(BRASS_OLD, 1.4, seed=2))
    y = cy + r + 1
    m.box("root", "bow_l", (cx - 2, y, -0.5), (cx - 1, y + 2.5, 0.5), case)
    m.box("root", "bow_r", (cx + 1, y, -0.5), (cx + 2, y + 2.5, 0.5), case)
    m.box("root", "bow_t", (cx - 1.5, y + 2.5, -0.5), (cx + 1.5, y + 3.5, 0.5), case)
    link = worn(BRASS_OLD, 2.0, seed=6)
    m.box("root", "link0", (cx - 0.25, y + 2, -1), (cx + 0.25, y + 4, 1), link)
    m.box("root", "link1", (cx - 0.75, y + 3.5, -0.25), (cx + 0.75, y + 5.5, 0.25), link)
    cord(m, "cord", cx, 0, 12.5, 16)
    knot(m, "knot", cx, 11.5, w=2.0, h=1.5, tail=0)
    label(m, cx - 0.5, 14, -0.5, side=-1, turn=22.5)


def birdcage(m):
    wire = worn(WICKER, 2.6, patch=1.2, seed=4, edge=0.0)
    R, y0, ys = 5.5, -7.0, 1.0                              # raio, piso, onde a cúpula começa
    H = 6.0                                                 # altura da cúpula

    def arch(thick, hole):
        def keep(c):
            along = np.asarray(c["X"] if abs(c["cube"].size[0]) > 0 else c["Z"], float)
            Y = np.asarray(c["Y"], float)
            d = np.where(Y < ys, np.abs(along), R * np.hypot(along / R, (Y - ys) / H))
            k = (d <= R) & (d > R - thick)
            if hole:
                k &= ~((along < 0) & (Y > -4.5) & (Y < 1.0))
            return k
        return cut(wire, keep)
    top = ys + H
    m.card("root", "wire_x", (-R, y0, 0), (R, top, 0), arch(1.0, False))
    m.card("root", "wire_z", (0, y0, -R), (0, top, R), arch(1.0, True))
    for i, a in enumerate((45, -45, 22.5, -22.5)):
        m.card("root", f"wire_a{i}", (-R, y0, 0), (R, top, 0), arch(1.0, False), pivot=(0, 0, 0), rot=(0, a, 0))
    for i, a in enumerate((22.5, -22.5)):
        m.card("root", f"wire_b{i}", (0, y0, -R), (0, top, R), arch(1.0, False), pivot=(0, 0, 0), rot=(0, a, 0))
    base = worn(WICKER, 1.5, streak=0, seed=8, moss=0.5)
    P.disc(m, "root", "tray", base, "y", y0, 6.0, 1.5, (0, 0), toward=1)
    P.ring(m, "root", "hoop", "y", ys - 0.5, ys + 0.5, R + 0.5, 0.5, (0, 0), worn(WICKER, 1.8, seed=2))
    # porta aberta para a frente, presa na esquerda de quem olha
    grid = lambda c: (np.asarray(c["edge"]) < 1) | (np.floor((c["X"] - 1.5) * 2 + 1e-6) % 3 == 0)
    m.box("root", "door", (2, -4.5, -5.5), (6, 1, -5), cut(worn(WICKER, 3.0, seed=6), grid), pivot=(2, 0, -5), rot=(0, 45, 0))
    m.box("root", "sill", (-2, -5, -5.5), (2, -4.5, -5), wire)
    m.box("root", "perch", (-4.5, -2, -0.5), (4.5, -1, 0.5), worn(WET_WOOD, 2.0, streak=0))
    # sobrou uma pena
    m.box("root", "feather", (-3.5, -7, -3), (-0.5, -6.5, -2), worn(BLUE, 2.5))
    m.box("root", "cap", (-1, top - 0.5, -1), (1, top + 1, 1), base)
    cord(m, "cord", 0, 0, top + 1, 16)
    knot(m, "knot", 0, top + 2, tail=0)
    label(m, 0.5, top + 3, -0.5, side=1, turn=22.5)


def oar(m):
    """Pende torto, amarrado pela haste: na diagonal cabe mais haste, e em pé ele lia como garrafa."""
    m.bone("obj", pivot=(0.0, 2.0, 0.0), rot=(0, 0, 22.5))
    b = lambda n, a, z, p, **k: m.box("obj", n, a, z, p, **k)

    def marks(c, t, rgb):
        x, y = c["X"], c["Y"]
        if abs(c["n"][2]) > 0.5:
            rgb[(np.abs(x - 2.25 + 0.5 * (np.floor(y) % 3 == 0)) < 0.3) & (y < -5)] = WET_WOOD[0]     # rachadura
            worn_off = noise3(x, y, c["Z"], 0.9, 5) < 0.55
            rgb[(np.abs(y + 8.6 - 0.15 * x) < 0.5) & worn_off] = pick(BLUE, t - 1.0)[(np.abs(y + 8.6 - 0.15 * x) < 0.5) & worn_off]
        return rgb
    blade = worn(WET_WOOD, 2.9, streak=1, seed=3, edge=0.6, moss=0.25, post=marks)
    shaft = worn(WET_WOOD, 2.3, streak=1, seed=6, edge=0.4)
    raw = worn(WICKER, 3.8, streak=1, seed=8, edge=0.3)       # madeira clara de dentro, onde partiu
    # pá chata de lados paralelos, ponta redonda e ombro curto
    for i, (w, y0, y1) in enumerate(((2, -10.5, -10), (3, -10, -9), (3.5, -9, -1.5), (3, -1.5, -0.5), (2, -0.5, 0.5))):
        b(f"blade{i}", (-w, y0, -0.5), (w, y1, 0.5), blade)
    b("rib", (-0.5, -7.5, -1), (0.5, -1, 1), shaft)
    b("shaft", (-1, -1, -1), (1, 12, 1), shaft)
    # a haste partida: lascas compridas, de alturas diferentes, duas delas tortas
    b("spl0", (-1, 12, -0.5), (0, 16, 0.5), raw)
    b("spl1", (0, 12, -1), (1, 13.5, 0), raw)
    b("spl2", (0, 11, -0.25), (0.5, 15.5, 0.75), raw, pivot=(0.5, 11, 0), rot=(0, 0, -22.5))
    b("spl3", (-1.5, 9.5, -0.5), (-1, 12.5, 0.5), raw)
    b("lash", (-1.5, 5, -1.5), (1.5, 6.5, 1.5), cord_paint("x", pitch=2.0))
    cord(m, "cord", -1.5, 0, 5.5, 16)
    knot(m, "knot", -1.5, 10, tail=0)
    label(m, -1, 11, -0.5, side=1, turn=-22.5)
    shift(m, -0.75)


def key(m):
    rust = worn(RUST, 2.2, patch=2.2, freq=0.5, edge=0.8, seed=5, moss=0.15)
    dark = worn(RUST, 1.3, patch=1.8, freq=0.5, edge=0.7, seed=9)
    y = 6.5
    P.ring(m, "root", "bow", "z", -0.75, 0.75, 4.0, 1.5, (0, y), rust)
    m.box("root", "collar", (-1.5, 1.5, -1.5), (1.5, 2.5, 1.5), dark)
    m.box("root", "stem", (-1, -9, -1), (1, 1.5, 1), rust)
    m.box("root", "collar2", (-1.5, -1, -1.5), (1.5, 0, 1.5), dark)
    # palhetão: chapa com dois dentes e um vão
    m.box("root", "bit", (-3.5, -8, -0.5), (-1, -3, 0.5), rust)
    m.box("root", "tooth0", (-5.5, -5, -0.5), (-3.5, -3, 0.5), rust)
    m.box("root", "tooth1", (-5.5, -8, -0.5), (-3.5, -6.5, 0.5), rust)
    # fio de lã apagado que alguém amarrou para reconhecer a chave
    wool = worn(ROSE, 1.6, seed=2)
    m.box("root", "wool", (2, y - 0.5, -1.25), (4.5, y + 0.5, 1.25), wool)
    m.box("root", "wool_end", (3, y - 3.5, -1.25), (3.5, y - 0.5, -0.75), wool)
    m.box("root", "loop", (-0.5, y + 2, -1.25), (0.5, y + 4.5, 1.25), cord_paint("y"))
    cord(m, "cord", 0, 0, y + 4.5, 16)
    knot(m, "knot", 0, y + 5, tail=0)
    label(m, -0.5, y + 6, -1, side=-1, turn=22.5)


def rag_doll(m):
    m.bone("head", pivot=(-1.5, 3.5, 0), rot=(0, 0, 22.5))
    cloth = worn(LINEN, 2.3, patch=1.4, seed=2, edge=0.2, moss=0.15)

    def washed(c, t, rgb):                                  # onde era o rosto, uma mancha de tinta escorrida
        if c["n"][2] < -0.5:
            d = np.hypot((c["X"] + 1.8) / 1.7, (c["Y"] - 5.9) / 1.1) + 0.5 * (noise3(c["X"], c["Y"], 0 * c["X"], 0.9, 3) - 0.5)
            rgb[d < 1.0] = rgb[d < 1.0] * 0.93
        return rgb
    skin = worn(LINEN, 2.9, patch=0.9, seed=12, edge=0.0, post=washed)

    def hem(c, t, rgb):
        if abs(c["n"][1]) < 0.5:
            rgb[(c["Y"] > -4.1) & (c["Y"] < -3.5) & (np.floor(c["X"] + c["Z"]) % 2 == 0)] = DRESS[3]
        return rgb
    dress = worn(DRESS, 2.0, patch=1.6, seed=4, edge=0.4, low=0.3, post=hem)
    yarn = worn(YARN, 2.0, patch=2.2, streak=1, seed=7, edge=0.2)
    # presa pela mão, como era levada: o peso puxa o ombro para cima e a cabeça cai para o outro lado
    m.box("root", "hand", (-1.25, 9, -1.25), (1.25, 12, 1.25), cloth)
    m.box("root", "arm_up", (-1, 2.5, -1), (1, 10.5, 1), cloth, pivot=(0, 10.5, 0), rot=(0, 0, 22.5))
    m.box("root", "bodice", (-2.5, -1, -2), (2.5, 3.5, 2), dress)
    m.box("root", "shoulder", (2.5, 1.5, -1.5), (3.5, 3.5, 1.5), dress)
    m.box("root", "skirt0", (-3, -3, -2.5), (3, -1, 2.5), dress)
    m.box("root", "skirt1", (-4, -5.5, -3), (4, -3, 3), dress)
    m.box("root", "patch", (0.5, -4.5, -3.5), (2.5, -2.5, -3), worn(PAPER, 1.2))
    m.box("root", "arm_down", (-4, -3.5, -1), (-2.5, 3, 1), cloth, pivot=(-2.5, 3, 0), rot=(0, 0, -22.5))
    m.box("root", "leg_l", (-3, -10, -1), (-1, -5.5, 1), cloth)
    m.box("root", "leg_r", (0.5, -9.5, -1), (2.5, -5, 1), cloth, pivot=(1.5, -5, 0), rot=(22.5, 0, 0))
    m.box("head", "head", (-4.5, 3.5, -2.5), (0.5, 8, 2.5), skin)
    m.box("head", "hair_top", (-5, 7.5, -3), (1, 9, 3), yarn)
    m.box("head", "hair_back", (-5, 3, 1.5), (1, 7.5, 3), yarn)
    m.box("head", "fringe", (-5, 5, -3), (-4, 7.5, 1.5), yarn)
    m.box("head", "lock_l", (-4, 6.5, -3), (-2.5, 7.5, -2.5), yarn)
    m.box("head", "lock_r", (0, 5.5, -3), (1, 7.5, 1.5), yarn)
    m.box("head", "braid", (-5.5, 1, -2), (-4.5, 6, -0.5), yarn)
    m.box("head", "ribbon", (-6, 1.5, -2.5), (-4, 2.5, 0), worn(ROSE, 2.0))
    m.box("root", "wrist", (-1.5, 9.5, -1.75), (1.5, 10.5, 1.75), cord_paint("x", pitch=2.0))
    cord(m, "cord", 0, 0, 12, 16)
    knot(m, "knot", 0, 12.5, tail=0)
    label(m, 0.5, 13.5, -0.5, side=1, turn=-22.5)


def kettle(m):
    x = 1.5

    def chips(c, t, rgb):                                   # esmalte lascado só nas quinas: ferro com aro de ferrugem
        e = np.asarray(c["edge"], float)
        g = noise3(c["X"], c["Y"], c["Z"], 0.4, 31) - 0.16 * e
        rgb[g > 0.52] = RUST[2]
        rgb[g > 0.62] = RUST[1]
        return rgb

    def dent(c, t, rgb):                                    # a pancada: meia-lua escura com o lábio claro embaixo
        rgb = chips(c, t, rgb)
        if c["n"][2] < -0.5:
            d = np.hypot((c["X"] - x - 1) / 1.8, (c["Y"] + 3.5) / 1.4)
            rgb[(d < 1) & (c["Y"] > -3.6)] *= 0.74
            rgb[(d < 1) & (c["Y"] <= -3.6)] *= 0.9
            rgb[(d >= 1) & (d < 1.35) & (c["Y"] < -4)] = ENAMEL[3]
        return rgb
    en = worn(ENAMEL, 2.3, patch=1.2, seed=3, edge=0.5, moss=0.3, post=chips)
    side = worn(ENAMEL, 2.3, patch=1.2, seed=3, edge=0.5, moss=0.3, post=dent)
    soot = worn(RUST, 1.0, patch=1.6, seed=5, moss=0.5)
    iron = worn(RUST, 2.0, patch=1.6, seed=8)
    D = lambda n, p, top, r, h: P.disc(m, "root", n, p, "y", top, r, h, (x, 0), toward=1)
    D("base", soot, -6.5, 4.0, 1.0)
    D("belly", side, -1.5, 5.0, 5.0)
    D("shoulder", en, 0.0, 4.0, 1.5)
    D("lid", worn(ENAMEL, 3.0, seed=6, edge=0.6), 1.0, 2.5, 1.0)
    m.box("root", "lid_knob", (x - 1, 1, -1), (x + 1, 2.5, 1), iron)
    # bico: sai de baixo da barriga em diagonal e termina em pé
    m.box("root", "spout0", (-4, -5.5, -1), (-2, 0.5, 1), en, pivot=(-3, -5.5, 0), rot=(0, 0, 45))
    m.box("root", "spout1", (-8, -2, -1.5), (-6.5, 1.5, 1.5), en)
    # alça de arco
    for s, n in ((-1, "l"), (1, "r")):
        a = x + s * 4.5
        lo, hi = (a, a + 1) if s < 0 else (a - 1, a)
        m.box("root", f"bail_{n}", (lo, -2, -0.5), (hi, 5, 0.5), iron)
        m.box("root", f"bail_d{n}", (lo, 5, -0.45), (hi, 8.5, 0.55), iron, pivot=(a, 5, 0), rot=(0, 0, 45 * s))
    m.box("root", "bail_t", (x - 2.5, 6.5, -0.5), (x + 2.5, 7.5, 0.5), iron)
    m.box("root", "loop", (x - 1, 6, -1), (x + 1, 8, 1), cord_paint("x", pitch=2.0))
    cord(m, "cord", x, 0, 8, 16)
    knot(m, "knot", x, 10, tail=2.0)
    label(m, x + 0.5, 11, -0.5, side=1, turn=22.5)


ALL = (boot, child_shoe, watch, birdcage, oar, key, rag_doll, kettle)
