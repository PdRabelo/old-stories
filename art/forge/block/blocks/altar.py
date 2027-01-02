"""Altar da Igreja da Chama: mesa de cantaria com arcada cega, toalha de linho com barra recortada e, sempre no meio da
fileira, o pano com a chama bordada e o livro aberto.

    layout 0 = o centro inteiro (fileira ímpar)     1 e 2 = as metades à esquerda e à direita da emenda (fileira par)
           3 = velas derretidas numa salva           4 = castiçal alto e cálice           5 = três castiçais em escada

A arcada é uma chapa vazada na frente do miolo: dois arcos por bloco e um pilar na emenda, então ela corre sem costura.
"""
import numpy as np

from forge.block import parts as P
from forge.core import Paint
from forge.elements import surface

META = dict(name="Altar de Pedra", name_en="Stone Altar", kind="connected", sound="stone",
            k=2, texture=256, light=11, row_layout="center", states=dict(layout=list("012345")),
            state_default=dict(layout="0"), max_colors=72, quantize="lab", collision_box=[0, 0, 1, 16, 13, 15],
            desc="Altar de cantaria com toalha da Igreja da Chama.")
STONE = [(58, 59, 66), (88, 89, 96), (120, 120, 124), (150, 149, 149), (182, 180, 175)]
LINEN = [(164, 152, 132), (196, 184, 162), (220, 210, 189), (236, 228, 210), (247, 242, 229)]
GOLD = [(78, 48, 20), (124, 84, 34), (172, 126, 52), (212, 172, 84), (244, 220, 148)]
RED = [(64, 18, 20), (98, 28, 28), (132, 40, 34), (162, 60, 46), (190, 92, 70)]
WAX = np.array([(188, 166, 132), (222, 204, 170), (240, 226, 196), (255, 236, 186), (255, 206, 112)], float)
FLAME = [(214, 92, 26), (246, 150, 44), (255, 204, 92), (255, 240, 178)]
TOP = 13.0                                                     # o tampo, com a toalha

# a chama da Igreja em meio pixel: g = ouro, r = brasa, l = luz
EMBLEM = ("......g......", "......gg.....", ".....ggg.....", "..g..grg..g..", "..gg.grg.gg..", ".ggg.grg.ggg.",
          ".grggrrrggrg.", ".grrgrlrgrrg.", "ggrrrrlrrrrgg", "grrrrlllrrrrg", "ggrrlllllrrgg", ".ggrrlllrrgg.",
          "..ggggggggg..", "....ggggg....")
INK = {"g": GOLD[2], "r": RED[2], "l": GOLD[4]}


def grid(c):
    return tuple(np.asarray(np.broadcast_to(c[a], np.shape(c["X"])), float) for a in ("wx", "wy", "wz"))


def lobes(x):
    """Altura da barra recortada em cada x: meias-luas de 4 px, que fecham na emenda dos blocos."""
    t = np.abs((x + 8) % 4 - 2)
    return np.where(t < 1, 10.0, np.where(t < 1.5, 10.5, 11.0))


def model(m, part):
    left, right = part in ("single", "left"), part in ("single", "right")
    layout = int(m.state["layout"])

    def masonry(c, field, lab):
        y = c["wy"]
        if abs(c["n"][1]) < .9:
            lab[..., 0] -= .07 * ((y > 8.4) & (y < 9.5)) + .04 * (y < .6)     # sombra da cornija, sujeira no pé
        return lab

    def deep(c, field, lab):
        lab[..., 0] -= .13 + .05 * (c["wy"] > 7)
        return lab
    stone = surface("stone", STONE, level=.74, clusters=.1, post=masonry)
    niche = surface("stone", STONE, level=.5, clusters=.1, post=deep)
    linen = surface("stone", LINEN, level=.72, clusters=.05)
    gold, goldy = P.iron(GOLD, marks=.1), P.iron(GOLD, axis="x", marks=.1)

    def b(name, lo, hi, paint, **kw):
        m.box("root", name, lo, hi, paint, **kw)

    def span(inset):
        return (-8 + inset) if left else -8, (8 - inset) if right else 8

    for name, y, Y, inset, z, paint in (("plinth", 0, 1.5, .5, 6, stone), ("step", 1.5, 2.5, 1.5, 5, stone),
                                        ("core", 2.5, 9.5, 2.5, 3.5, niche), ("cornice", 9.5, 10.5, 1.5, 5, stone),
                                        ("slab", 10.5, 12.5, .5, 6, stone)):
        x0, x1 = span(inset)
        b(name, (x0, y, -z), (x1, Y, z), paint)

    # arcada cega: chapa vazada na frente e atrás
    def arch(x, y, z):
        u = np.abs(np.abs(x) - 2.5)                             # dois arcos por bloco, em x = -2,5 e 2,5
        spring = 6.25
        tip = (u / 1.75) ** 1.6 + np.clip(y - spring, 0, 9) / 2.75 < 1
        return ~((y > 3.4) & (u < 1.75) & ((y < spring) | tip))

    def relief(c):
        base = stone(c)
        x, y, z = grid(c)
        if abs(c["n"][2]) < .9:
            return base
        rgb = np.asarray(base.rgb, float).copy()
        near = arch(x, y, z) & ~(arch(x + .5, y, z) & arch(x - .5, y, z) & arch(x, y - .5, z))
        rgb[near] = np.minimum(rgb[near] * 1.14, 255)           # a aresta do arco pega luz
        d = np.abs(8 - np.abs(x)) + np.abs(y - 6.25)            # losango talhado no pilar, metade em cada bloco
        rgb[(d < 2.6) & (d > 1.6)] *= .72
        rgb[(d <= 1.1)] *= .8
        return base._replace(rgb=rgb)
    relief._face = True
    x0, x1 = span(2.5)
    for s in (-1, 1):
        z0, z1 = sorted((s * 3.5, s * 4))
        b(f"arcade{s}", (x0, 2.5, z0), (x1, 9.5, z1), P.cutout(relief, arch))
    for s, end in ((-1, left), (1, right)):                     # colunelas nas quinas
        if end:
            a, c = sorted((s * 4.5, s * 6))
            for z in (-3.75, 3.75):
                b(f"shaft{s}{z}", (a, 3.5, z - .75), (c, 8.5, z + .75), stone)
                a2, c2 = sorted((s * 4, s * 6.5))
                for i, (y, h) in enumerate(((2.5, 1), (8.5, 1))):
                    b(f"cap{s}{z}{i}", (a2, y, z - 1), (c2, y + h, z + 1), stone, inflate=-.02)

    # toalha: o tampo inteiro e a barra que cai em meias-luas, com o fio de ouro
    def hem(along):
        def paint(c):
            base = linen(c)
            x, y, z = grid(c)
            t = x if along == "x" else z
            low = lobes(t)
            rgb = np.asarray(base.rgb, float).copy()
            if abs(c["n"][1]) > .9:
                return base
            rgb *= (1 - .07 * (np.abs((t + 8) % 4 - 2) > 1.5))[..., None]      # a dobra entre as meias-luas
            rgb[y < low + .5] = GOLD[2]
            rgb[(y > 11.9) & (y < 12.5)] = GOLD[3]
            return base._replace(rgb=rgb, alpha=np.where(y > low, 1.0, 0.0))
        paint._face = True
        return paint
    x0, x1 = (-7.5 if left else -8), (7.5 if right else 8)
    b("cloth", (x0, 12.5, -6), (x1, TOP, 6), linen)
    for s in (-1, 1):
        z0, z1 = sorted((s * 6, s * 6.5))
        b(f"drop{s}", (x0, 10, z0), (x1, TOP, z1), hem("x"))
    for s, end in ((-1, left), (1, right)):
        if end:
            a, c = sorted((s * 7.5, s * 8))
            b(f"side{s}", (a, 10, -6), (c, TOP, 6), hem("z"))

    if layout < 3:
        centre(m, b, (0, 8, -8)[layout], linen, gold)

    # ---------------------------------------------------------------- luzes e alfaias
    n = [0]

    def candle(x, z, y, h, w=.5, stump=False):
        n[0] += 1
        tag = f"{n[0]}"

        def wax(c):
            _, Y, _ = grid(c)
            t = (Y - y) / h
            lv = np.where(Y > y + h - .6, 3, np.where(Y > y + h - 1.2, 2, np.where(t < .25, 0, np.where(t < .5, 1, 2))))
            return Paint(rgb=WAX[lv])
        wax._face = True
        b("wax" + tag, (x - w, y, z - w), (x + w, y + h, z + w), wax, tags=("light:7",), inflate=-.02)
        if stump:                                               # cera que escorreu
            b("drip" + tag, (x - w - .5, y, z - .25), (x - w, y + h - 1, z + .25), wax, tags=("light:5",), inflate=-.03)
            b("run" + tag, (x - .25, y, z - w - .5), (x + .25, y + max(.5, h - 1.5), z - w), wax, tags=("light:5",), inflate=-.03)

        def fire(c):
            _, Y, _ = grid(c)
            t = Y - y - h - .5                                  # miolo claro, ponta laranja
            lv = np.where(t < 1, 3, np.where(t < 1.5, 2, 1))
            return Paint(rgb=np.array(FLAME, float)[lv], glow=np.ones(Y.shape, bool))
        fire._face = True
        y1 = y + h
        b("wick" + tag, (x - .25, y1, z - .25), (x + .25, y1 + .5, z + .25), P.iron(P.PAINT_DARK))
        b("fire" + tag, (x - .5, y1 + .5, z - .5), (x + .5, y1 + 2, z + .5), fire, tags=("glow", "noshade"))
        b("tip" + tag, (x - .25, y1 + 2, z - .25), (x + .25, y1 + 3, z + .25), fire, tags=("glow", "noshade"))

    def stick(x, z, h, wax=2.0):
        """Castiçal torneado: pé em dois degraus, haste com nó e prato."""
        i = f"{x}_{z}"
        b("foot" + i, (x - 1.25, TOP, z - 1.25), (x + 1.25, TOP + .5, z + 1.25), gold)
        b("ankle" + i, (x - .75, TOP + .5, z - .75), (x + .75, TOP + 1, z + .75), gold)
        b("stem" + i, (x - .25, TOP + 1, z - .25), (x + .25, TOP + h, z + .25), gold)
        if h >= 3:
            b("knot" + i, (x - .5, TOP + h * .5 // .5 * .5, z - .5), (x + .5, TOP + h * .5 // .5 * .5 + .5, z + .5), gold)
        b("dish" + i, (x - 1, TOP + h, z - 1), (x + 1, TOP + h + .5, z + 1), gold)
        candle(x, z, TOP + h + .5, wax)

    if layout == 0:
        stick(-6, 1.5, 2.5)
        stick(6, 1.5, 2.5)
    elif layout in (1, 2):                                      # candelabro de três braços, um de cada lado do livro
        s = -1 if layout == 1 else 1
        x = 2.5 * s
        b("cfoot", (x - 2, TOP, -.5), (x + 2, TOP + .5, 3.5), gold)
        b("cstep", (x - 1, TOP + .5, .5), (x + 1, TOP + 1.5, 2.5), gold)
        b("cstem", (x - .5, TOP + 1.5, 1), (x + .5, TOP + 5, 2), gold)
        b("cknot", (x - 1, TOP + 2.5, .5), (x + 1, TOP + 3, 2.5), gold)
        b("carm", (x - 3, TOP + 3.5, 1.25), (x + 3, TOP + 4, 1.75), goldy)
        b("cdish0", (x - 1, TOP + 5, .5), (x + 1, TOP + 5.5, 2.5), gold)
        candle(x, 1.5, TOP + 5.5, 2)
        for d in (-3, 3):
            b(f"cdish{d}", (x + d - 1, TOP + 4, .5), (x + d + 1, TOP + 4.5, 2.5), gold)
            candle(x + d, 1.5, TOP + 4.5, 1.5)
    elif layout == 3:
        P.round_solid(m, "root", "tray", TOP, TOP + .5, 4.5, gold, sides=16)
        puddle = surface("stone", [tuple(v) for v in WAX[:3].astype(int)], clusters=.1, level=.8)
        P.round_solid(m, "root", "puddle", TOP + .5, TOP + 1, 3.25, puddle)
        for x, z, h, w in ((0, 1, 5, 1), (-2, -.5, 3, .75), (1.75, -1, 2, 1), (2, 2, 3.5, .5), (-2, 2.75, 1.5, .75)):
            candle(x, z, TOP + .75, h + .5, w, stump=w >= .75 and h > 1.5)
    elif layout == 4:
        stick(-3.5, 1.5, 5, 2.5)
        candle(-.5, -1.5, TOP, 1.5, 1, stump=False)
        for i, (r, y, h) in enumerate(((1.5, 0, .5), (.5, .5, 1.5), (1, 2, .5), (1.75, 2.5, 2))):
            P.round_solid(m, "root", f"cup{i}", TOP + y, TOP + y + h, r, chalice, center=(3.5, .5))
    else:
        for x, z, h in ((-4.5, 1.5, 4.5), (-.5, 0, 3), (3.5, 1.5, 1.5)):
            stick(x, z, h)


def chalice(c):
    x, y, z = grid(c)
    g = np.array(GOLD, float)
    lv = np.where(x < 3, 3, 2) + (np.abs(y - TOP - 4.25) < .3)
    rgb = g[np.clip(lv, 0, 4)]
    if c["n"][1] > .9:
        rgb = np.where(((np.hypot(x - 3.5, z - .5) < 1.2) & (y > TOP + 4))[..., None], np.array(RED[1], float), g[4])
    return Paint(rgb=rgb)


chalice._face = True


def centre(m, b, cx, linen, gold):
    """Pano da chama e livro, centrados em cx; o que passa do bloco é desenhado pelo vizinho."""
    def clip(a, c):
        return max(-8, cx + a), min(8, cx + c)

    def frontal(c):
        base = linen(c)
        x, y, _ = grid(c)
        u = x - cx
        edge = np.minimum(4.5 - np.abs(u), 99)
        low = 3.0 + .5 * np.floor(np.abs(u) * .8)                # a ponta do pano em V raso
        rgb = np.asarray(base.rgb, float).copy()
        rgb[(edge > .5) & (edge < 1)] = GOLD[2]
        rgb[(y > low + 1) & (y < low + 1.5)] = GOLD[2]
        fringe = y < low + .9
        rgb[fringe] = np.where((np.floor(u[fringe] * 2) % 2 == 0)[..., None], GOLD[3], GOLD[1])
        h, w = len(EMBLEM), len(EMBLEM[0])
        # a câmera vê a frente (-Z) com +X à esquerda; cada texel do desenho vale meio pixel
        ix = np.floor((-u) * 2 + w / 2 + .01).astype(int)
        iy = np.floor((12.25 - y) * 2).astype(int)
        for j in range(h):
            for i in range(w):
                if EMBLEM[j][i] in INK:
                    rgb[(ix == i) & (iy == j)] = INK[EMBLEM[j][i]]
        keep = (y > low) & ~(fringe & (np.floor(u * 2) % 2 == 0) & (y < low + .5))
        return base._replace(rgb=rgb, alpha=np.where(keep, 1.0, 0.0))
    frontal._face = True
    x0, x1 = clip(-4.5, 4.5)
    b("frontal", (x0, 3, -7), (x1, TOP + .5, -6.5), frontal)
    b("runner", (x0, TOP, -6.5), (x1, TOP + .5, 5), linen)

    # livro: capa, dois blocos de folhas com o meio afundado, inclinado para quem reza à frente
    lift = dict(pivot=(cx, TOP + .5, -4.5), rot=(-22.5, 0, 0))
    y = TOP + .5

    def page(c):
        base = linen(c)
        if c["n"][1] < .7:
            x, Y, z = grid(c)
            return base._replace(rgb=np.asarray(base.rgb, float) * np.where(np.floor(Y * 2) % 2 == 0, .8, .92)[..., None])
        # a face é girada: as linhas saem da posição na própria face
        x, _, z = grid(c)
        rgb = np.asarray(base.rgb, float).copy()
        u, v = np.abs(x - cx), (z + 4.5) / np.cos(np.radians(22.5))
        text = (u > .9) & (u < 3.4) & (v > 1) & (v < 5) & (np.floor(v * 2) % 2 == 0)
        rgb[text] = (128, 104, 84)
        rgb[(x - cx > 2.4) & (x - cx < 3.4) & (v > 3.9) & (v < 5)] = RED[3]                # a capitular
        rgb[u < .6] *= .72
        return base._replace(rgb=rgb)
    page._face = True
    x0, x1 = clip(-4, 4)
    b("book", (x0, y, -4.5), (x1, y + .5, 1.5), P.iron(RED, marks=.1), **lift)
    for s in (-1, 1):
        for i, (p, q, h) in enumerate(((0, .5, .5), (.5, 3.5, 1))):
            a, c = sorted((s * p, s * q))
            a, c = clip(a, c)
            if c > a:
                b(f"page{s}{i}", (a, y + .5, -4), (c, y + .5 + h, 1), page, **lift)
    x0, x1 = clip(-3, 3)
    b("rest", (x0, y, -.5), (x1, y + 1.5, .5), P.wood(P.WOOD_DARK))
