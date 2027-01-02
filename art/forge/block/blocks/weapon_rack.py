"""Cabide de armas: cavalete de carvalho em que cada vão da fileira guarda um conjunto diferente.

    0 espada, lança e machado     3 maça e martelo de guerra
    1 escudo redondo e lança      4 arco e aljava
    2 três armas de haste         5 montante e machado

A lâmina é chapa recortada no contorno (fio de 0,5 px) com um corpo mais estreito de 1 px por dentro: dá para ter
barriga, barba e ponta sem escada de caixas. Cada arma cabe entre x = -7 e 7 (o montante da ponta fica em 6 a 8).
"""
import numpy as np

from forge.block import parts as P
from forge.core import Paint

META = dict(name="Cabide de Armas", name_en="Weapon Rack", kind="connected", sound="wood",
            k=2, texture=128, row_layout="cycle", states=dict(layout=list("012345")), state_default=dict(layout="0"),
            max_colors=64, quantize="lab", collision_box=[0, 0, 2, 16, 14, 13],
            desc="Cavalete de carvalho para as armas da guarda.")
OAK = [(40, 26, 17), (64, 42, 27), (92, 62, 39), (122, 86, 55), (154, 114, 76)]
ASH = [(84, 62, 42), (116, 88, 60), (148, 116, 80), (178, 146, 104), (204, 176, 132)]
IRON = [(20, 20, 28), (36, 37, 48), (58, 60, 74), (92, 95, 110), (146, 149, 162)]
BRASS = [(78, 48, 20), (124, 84, 34), (172, 126, 52), (212, 172, 84), (244, 220, 148)]
STEEL = np.array([(62, 68, 84), (96, 104, 122), (132, 142, 158), (166, 176, 190), (198, 207, 217), (232, 238, 243)], float)
LEATHER = np.array([(52, 30, 22), (80, 46, 32), (112, 66, 44), (142, 90, 60)], float)
RED = [(70, 20, 20), (104, 30, 28), (138, 44, 38), (168, 64, 52), (194, 96, 78)]
CREAM = np.array((206, 194, 166), float)
Z = -2.0                                                      # o plano em que as armas ficam


def grid(c):
    return tuple(np.asarray(np.broadcast_to(c[a], np.shape(c["X"])), float) for a in ("wx", "wy", "wz"))


def steel(m, name, x0, x1, y0, y1, edge, fuller=None):
    """Lâmina: edge(x, y) = distância para dentro do contorno (px; negativa fora). Fio claro, corpo médio."""
    def paint(inset):
        def fn(c):
            x, y, _ = grid(c)
            d = edge(x, y)
            lv = np.where(d < .5, 5, 3)
            lv = np.where((d >= .5) & (d < 1.0), 4, lv)
            lv = np.where(((x * .8 + y) % 5.5 < .7) & (d >= 1), 4, lv)
            if fuller is not None:
                lv = np.where(fuller(x, y), 1, lv)
            return Paint(rgb=STEEL[lv], alpha=np.where(d > inset, 1.0, 0.0))
        fn._face = True
        return fn
    m.box("root", f"{name}_edge", (x0, y0, Z - .25), (x1, y1, Z + .25), paint(0))
    if x1 - x0 > 1.5:
        m.box("root", f"{name}_body", (x0 + .5, y0 + .5, Z - .5), (x1 - .5, y1 - .5, Z + .5), paint(.5))


def leather(c):
    x, y, _ = grid(c)
    return Paint(rgb=LEATHER[np.where((np.floor((y + x * .5) * 2) % 3) == 0, 0, np.where(c["n"][0] < -.5, 3, 2))])


leather._face = True


def fletching(c):
    _, y, _ = grid(c)
    return Paint(rgb=np.where((np.floor(y * 2) % 3 == 0)[..., None], np.array(RED[2], float), CREAM))


fletching._face = True


def model(m, part):
    left, right = part in ("single", "left"), part in ("single", "right")
    oak_x, oak_y, oak_z = (P.wood(OAK, a, wear=.3) for a in "xyz")
    dark_y = P.wood(P.WOOD_DARK, "y", wear=.25)
    iron, brass, ash = P.iron(IRON, marks=.25), P.iron(BRASS, marks=.1), P.wood(ASH, "y", wear=.1)
    layout = int(m.state["layout"])

    def b(name, lo, hi, paint, inflate=0.0):
        m.box("root", name, lo, hi, paint, inflate=inflate)

    # cavalete
    for s, end in ((-1, left), (1, right)):
        def span(a, c):
            return tuple(sorted((s * a, s * c)))
        if end:
            (a, c), (fa, fc) = span(6, 8), span(5.5, 8)
            b(f"foot{s}", (fa, 0, -5), (fc, 1.5, 5), oak_z)
            b(f"heel{s}", (a, 1.5, -2.5), (c, 2.5, 3.5), oak_z)
            b(f"post{s}", (a, 2.5, -.5), (c, 13.5, 1.5), dark_y)
            b(f"cap{s}", (fa, 13.5, -1), (fc, 14.5, 2), oak_x)
            b(f"knob{s}", (a, 14.5, 0), (c, 15, 1), iron)
            b(f"plate{s}", (a, 9.5, -1), (c, 11.5, -.5), iron)
            b(f"nail{s}", (a + .5, 10, -1.5), (c - .5, 11, -1), brass)
        else:                                                 # meio montante: a outra metade é do vizinho
            a, c = span(7.5, 8)
            b(f"half{s}", (a, 2.5, .5), (c, 9, 1.5), dark_y)
            b(f"clip{s}", (a, 8.5, -1), (c, 12, -.5), iron)
            b(f"halffoot{s}", (a, 0, -4), (c, 1, 4), oak_z)
    x0, x1 = (-6 if left else -8), (6 if right else 8)
    b("rail", (x0, 9, -.5), (x1, 11.5, 1), oak_x)
    b("lower", (max(x0, -7.5), 3.5, 0), (min(x1, 7.5), 5, 1), oak_x)
    b("tray", (x0, 1, -3.5), (x1, 2, 2), oak_x)
    b("lip", (x0, 1, -4), (x1, 2.5, -3.5), oak_x)

    def hold(n, x, w, y=10):
        """Dois ganchos de ferro saem da travessa e abraçam a arma."""
        for s in (-1, 1):
            a, c = sorted((s * w, s * (w + .5)))
            b(f"hook{n}{s}", (x + a, y, -3), (x + c, y + .5, -.5), iron)
            b(f"tip{n}{s}", (x + a, y + .5, -3), (x + c, y + 1, -2.5), iron)

    def sword(n, x, guard, w, grip):
        y0 = 2.0
        steel(m, f"blade{n}", x - w, x + w, y0, guard,
              lambda X, Y: np.minimum(w - np.abs(X - x), (Y - y0) * .55 + .3 - np.abs(X - x)),
              lambda X, Y: (np.abs(X - x) < .3) & (Y > guard - 7))
        b(f"guard{n}", (x - w - 1, guard, Z - .75), (x + w + 1, guard + 1, Z + .75), brass)
        for s in (-1, 1):
            a, c = sorted((s * (w + .5), s * (w + 1.5)))
            b(f"quillon{n}{s}", (x + a, guard - .5, Z - .5), (x + c, guard + .5, Z + .5), brass)
        b(f"grip{n}", (x - .5, guard + 1, Z - .5), (x + .5, guard + 1 + grip, Z + .5), leather)
        b(f"pommel{n}", (x - 1, guard + 1 + grip, Z - .75), (x + 1, guard + 2.5 + grip, Z + .75), brass)
        hold(n, x, w)

    def haft(n, x, top, paint=ash):
        b(f"haft{n}", (x - .5, 2, Z - .5), (x + .5, top, Z + .5), paint)
        hold(n, x, .5, 9)

    def socket(n, x, y, h=1.5):
        b(f"socket{n}", (x - .75, y, Z - .75), (x + .75, y + h, Z + .75), iron)

    def spear(n, x, top, width=1.75, length=5.0, wings=False, tassel=False):
        haft(n, x, top)
        socket(n, x, top)
        y0 = top + 1.5

        def leaf(X, Y):
            t = np.clip((Y - y0) / length, 0, 1)
            return width * np.where(t < .3, .45 + t / .3 * .55, (1 - t) / .7) + .1 - np.abs(X - x)
        steel(m, f"leaf{n}", x - 2, x + 2, y0, y0 + length, leaf, lambda X, Y: (np.abs(X - x) < .3) & (Y < y0 + 3))
        if wings:
            b(f"wings{n}", (x - 2, top + .5, Z - .25), (x + 2, top + 1, Z + .25), iron)
        if tassel:
            b(f"tassel{n}", (x - .75, top - 2, Z - .75), (x + .75, top - .5, Z + .75), P.wood(RED, "y", wear=.1))

    def glaive(n, x, top):
        haft(n, x, top)
        socket(n, x, top)
        y0 = top + 1.5

        def curve(X, Y):
            t = np.clip((Y - y0) / 6.0, 0, 1)
            back = x - .8 + 2.2 * t ** 2
            front = x + .8 + 1.6 * np.sin(np.pi * np.clip(t * .8 + .1, 0, 1)) * (1 - t ** 4)
            return np.minimum(X - back, front - X) + .1
        steel(m, f"curve{n}", x - 1, x + 3, y0, y0 + 6, curve)

    def axe(n, x, top, s=1, size=1.0):
        haft(n, x, top)
        h = 3.25 * size

        def bit(X, Y):
            u, v = (X - x) * s, Y - (top - 2.5)
            edge = 4.6 * size - .09 / size * v ** 2
            lo = np.where(v < 0, -(.9 + .55 * np.clip(u - .5, 0, 9) ** 1.05), 0)
            hi = .9 + .32 * np.clip(u - .5, 0, 9)
            return np.minimum(np.minimum(edge - u, v - lo), hi - v) + .05
        a, c = sorted((s * 1, s * 5 * size))
        a, c = round(a * 2) / 2, round(c * 2) / 2
        steel(m, f"bit{n}", x + a, x + c, top - 2.5 - round(h * 2) / 2, top - .5 + round(size) * .5, bit)
        b(f"eye{n}", (x - 1, top - 4, Z - 1), (x + 1, top - 1.5, Z + 1), iron)
        a, c = sorted((s * -1, s * -2))
        b(f"poll{n}", (x + a, top - 3.5, Z - .5), (x + c, top - 2, Z + .5), iron)

    def mace(n, x, top):
        haft(n, x, top, leather)
        socket(n, x, top, 1)
        b(f"core{n}", (x - 1, top + 1, Z - 1), (x + 1, top + 5, Z + 1), iron)
        light = P.iron([tuple(v) for v in STEEL[:5].astype(int)], marks=.1)
        for i, (w, y0, y1) in enumerate(((1.5, 1.5, 2), (2.5, 2, 4), (1.5, 4, 4.5))):
            b(f"fx{n}{i}", (x - w, top + y0, Z - .25), (x + w, top + y1, Z + .25), light)
            b(f"fz{n}{i}", (x - .25, top + y0, Z - w), (x + .25, top + y1, Z + w), light, -.02)
        b(f"spike{n}", (x - .5, top + 5, Z - .5), (x + .5, top + 6, Z + .5), light)

    def hammer(n, x, top):
        haft(n, x, top)
        light = P.iron([tuple(v) for v in STEEL[:5].astype(int)], marks=.1)
        b(f"eye{n}", (x - 1, top, Z - 1), (x + 1, top + 2.5, Z + 1), iron)
        b(f"neck{n}", (x + 1, top + .5, Z - .75), (x + 2, top + 2, Z + .75), iron)
        b(f"face{n}", (x + 2, top, Z - 1.25), (x + 3.5, top + 2.5, Z + 1.25), light)
        for i, (p, q, h0, h1) in enumerate(((1, 2, .5, 2), (2, 3, .5, 1.5), (3, 4, 0, 1))):
            b(f"beak{n}{i}", (x - q, top + h0, Z - .5), (x - p, top + h1, Z + .5), light)
        b(f"crest{n}", (x - .5, top + 2.5, Z - .5), (x + .5, top + 4, Z + .5), light)

    def shield(x, y, r):
        def field(c):
            X, Y, _ = grid(c)
            u, v = X - x, Y - y
            d = np.hypot(u, v)
            red = P.wood(RED, "y", wear=.1)(c)
            rgb = np.array(red.rgb, float)
            pale = (u * v) > 0
            rgb[pale] = CREAM * (.94 + .06 * (np.floor(X[pale] * 2) % 4 > 0)[..., None])
            rgb[(np.floor(X * 2) % 6 == 0) & (d < r - 1)] *= .84          # a junta das tábuas
            return red._replace(rgb=rgb)
        field._face = True
        b("strap", (x - 1, 9, -1.5), (x + 1, 10.5, -.5), leather)
        P.round_solid(m, "root", "shield", -2.5, -1.5, r - .5, field, "z", (x, y), 16)
        P.round_ring(m, "root", "rim", -3, -1, r, r - .5, P.iron(IRON, wear=0.0, marks=.2), "z", (x, y))
        P.round_solid(m, "root", "boss0", -3, -2.5, 1.5, iron, "z", (x, y))
        P.round_solid(m, "root", "boss1", -4, -3, 1, brass, "z", (x, y))

    def bow(n, x):
        y0, y1 = 2.0, 20.0
        mid = (y0 + y1) / 2

        def limb(c):
            X, Y, _ = grid(c)
            t = np.abs(Y - mid) / (mid - y0)
            arc = x + 3.0 - 4.2 * t ** 2 + 1.0 * np.clip(t - .8, 0, 1) * 5
            d = X - arc
            on = (d > -.05) & (d < 1.0)
            rgb = np.where((d < .5)[..., None], np.array(ASH[3], float), np.array(OAK[2], float))
            rgb = np.where((t < .17)[..., None], LEATHER[2], rgb)
            rgb = np.where(((t > .72) & (t < .78))[..., None], np.array(RED[2], float), rgb)
            cord = (np.abs(X - x - .25) < .2) & ~on                       # a corda esticada
            rgb = np.where(cord[..., None], CREAM * .8, rgb)
            return Paint(rgb=rgb, alpha=np.where(on | cord, 1.0, 0.0))
        limb._face = True
        b(f"bow{n}", (x - 2, y0, Z - .25), (x + 4.5, y1, Z + .25), limb)
        b(f"bowgrip{n}", (x + 3, mid - 1.5, Z - .5), (x + 4, mid + 1.5, Z + .5), leather)
        hold(n, x + 3.25, 1, 9.5)

    def quiver(n, x):
        b(f"quiver{n}", (x - 1.5, 2, Z - 1), (x + 1.5, 11, Z + 1), P.wood([tuple(v) for v in LEATHER.astype(int)], "y", wear=.2))
        for i, y in enumerate((3, 9.5)):
            b(f"band{n}{i}", (x - 2, y, Z - 1.5), (x + 2, y + 1, Z + 1.5), brass if i else iron)
        for i, (dx, dz, top) in enumerate(((-1, -.5, 15), (.25, -.25, 16), (1, .5, 14.5), (-.5, .5, 14))):
            b(f"shaft{n}{i}", (x + dx - .25, 11, Z + dz - .25), (x + dx + .25, top, Z + dz + .25), ash)
            b(f"feather{n}{i}", (x + dx - .5, top - 2, Z + dz - .5), (x + dx + .5, top - .5, Z + dz + .5), fletching)

    if layout == 0:
        sword(0, -3.5, 12, 1.5, 3)
        spear(1, .5, 14.5, tassel=True)
        axe(2, 3, 14.5)
    elif layout == 1:
        spear(0, 4.5, 14)
        shield(-2, 8, 5)
    elif layout == 2:
        spear(0, -4.5, 13.5, wings=True)
        glaive(1, 0, 14)
        spear(2, 5, 12.5, 1.5, 4.5)
    elif layout == 3:
        mace(0, -4.5, 11)
        hammer(1, 2.5, 13)
    elif layout == 4:
        bow(0, -5)
        quiver(1, 3.5)
    else:
        sword(0, -4, 14.5, 1.5, 4.5)
        axe(1, 4.5, 14.5, -1)
