"""Prateleira de garrafas (ficha art/forge/fichas/item_bottle_shelf.md): a estante de parede atrás do balcão da
taverna. `connected` apoiado na parede: fundo, prateleiras e coroa contínuos; a lateral recortada só onde a
fileira acaba. Três arranjos sorteados por posição (cheio, folgado com garrafão, a garrafa tombada).

Referencial: x -8..8 (left = ponta -X, à DIREITA de quem olha de frente), parede em z = 8, frente em -Z.

    y 15..16  cornija saliente          y 6..7   a prateleira (uma só: garrafas de até 7 px)
    y 14..15  friso                     y 0..6   canecas penduradas de lado pela asa
"""
import numpy as np

from forge.block import parts as P
from forge.block.pieces import caps
from forge.core import Paint
from forge.elements import surface

META = dict(name="Prateleira de garrafas", name_en="Bottle shelf", kind="connected", support="wall", k=2,
            sound="wood", collision=True, outline="bounds", variants=3, weights=[2, 2, 1], max_colors=72,
            backdrop="wall",
            desc="Estante de parede com garrafas e canecas. Emendada vira o fundo do bar.")

FRAME = [(34, 21, 14), (52, 33, 21), (74, 48, 30), (98, 66, 42), (124, 88, 58)]
BACK = [(26, 17, 12), (36, 23, 16), (47, 31, 21), (60, 40, 27), (72, 49, 33)]
LIP = [(86, 58, 36), (116, 82, 52), (146, 108, 70), (174, 134, 90), (200, 162, 114)]
GREEN = [(20, 46, 30), (34, 76, 44), (52, 108, 58), (88, 146, 76), (196, 228, 168)]
AMBER = [(72, 32, 12), (118, 56, 14), (166, 88, 22), (208, 128, 36), (250, 210, 130)]
CORK = [(112, 78, 48), (146, 108, 68), (176, 138, 92), (200, 166, 118), (220, 190, 146)]
WAX = [(76, 18, 16), (110, 28, 22), (142, 40, 30), (172, 62, 44), (204, 100, 76)]
LABEL = [(150, 128, 94), (178, 158, 120), (204, 186, 148), (222, 208, 174), (236, 226, 198)]
WOOD_MUG = [(60, 38, 22), (92, 60, 34), (124, 84, 48), (156, 112, 68), (190, 148, 100)]
HOOP = [(30, 28, 30), (48, 44, 46), (70, 66, 66), (96, 90, 88), (128, 122, 116)]
PEWTER = [(54, 52, 52), (84, 82, 80), (118, 116, 110), (156, 152, 144), (204, 200, 188)]
CLAY = [(86, 46, 28), (122, 68, 40), (156, 92, 54), (186, 120, 74), (216, 160, 110)]


# ------------------------------------------------------------------ pinturas

def shiny(ramp):
    """Vidro/estanho opaco, igual em qualquer face: corpo no tom médio, risco de reflexo na segunda coluna da
    esquerda de quem olha, coluna direita na sombra, base escura e a borda de cima um tom acima."""
    R = np.asarray(ramp, float)

    def fn(c):
        base = surface("plain", ramp)(c)
        n = np.asarray(c["n"], float)
        x, y, z = (np.asarray(c[k], float) for k in ("wx", "wy", "wz"))
        idx = np.full(x.shape, 2, int)
        if abs(n[1]) > 0.5:                                          # topo e fundo
            idx[:] = 3 if n[1] > 0 else 0
        else:
            right = np.array([n[2], 0.0, -n[0]])                     # direita de quem olha a face de fora
            u = x * right[0] + z * right[2]
            step = 0.5
            col = np.round((u - u.min()) / step).astype(int)
            last = col.max()
            row = np.round((y - y.min()) / step).astype(int)
            if last >= 1:
                idx[col == last] = 1
                idx[col == 0] = 3 if last >= 3 else 2
            if last >= 2:
                idx[(col == 1) & (row >= 1)] = 3
                top = row.max()
                idx[(col == 1) & (row >= max(1, top - 2)) & (row <= max(1, top - 1))] = 4
            if row.max() >= 2:
                idx[row == 0] = np.minimum(idx[row == 0], 1)
        return base._replace(rgb=R[idx])
    fn._face = True
    return fn


def flat(ramp, i):
    col = np.asarray(ramp[i], float)

    def fn(c):
        base = surface("plain", ramp)(c)
        return base._replace(rgb=np.broadcast_to(col, np.asarray(base.rgb).shape).copy())
    fn._face = True
    return fn


def backboards():
    """Fundo de tábuas em pé, 4 px cada, junta escura (o período fecha em 16: contínuo entre blocos)."""
    wood = P.wood(BACK, "y", wear=0.0, contrast=0.2)

    def fn(c):
        base = wood(c)
        x = np.asarray(c["wx"], float)
        rgb = np.asarray(base.rgb, float).copy()
        joint = np.floor((x + 8.0) * 2).astype(int) % 8 == 7
        rgb[joint] = BACK[0]
        return base._replace(rgb=rgb)
    fn._face = True
    return fn


def labelled(body, y0, y1):
    """Rótulo claro em volta do bojo, de y0 a y1."""
    paper = flat(LABEL, 2)

    def fn(c):
        a, b = body(c), paper(c)
        y = np.asarray(c["wy"], float)
        rgb = np.asarray(a.rgb, float).copy()
        m = (y > y0) & (y < y1) & (abs(np.asarray(c["n"], float)[1]) < 0.5)
        rgb[m] = np.asarray(b.rgb, float)[m]
        n = np.asarray(c["n"], float)
        if n[2] < -0.9:                                          # a marca: um selo vermelho no meio
            u = np.asarray(c["wx"], float)
            mid = (u.min() + u.max()) / 2
            h = (y0 + y1) / 2
            seal = m & (np.abs(u - mid) < 0.55) & (np.abs(y - h) < 0.55)
            rgb[seal] = WAX[2]
        return a._replace(rgb=rgb)
    fn._face = True
    return fn


# ------------------------------------------------------------------ garrafas
# Bebida, não frasco: corpo alto, ombro em degrau, gargalo comprido, rolha ou lacre e rótulo. 5,5 a 7 px.

def cube(m, name, cx, cz, y0, w, h, paint, d=None):
    d = w if d is None else d
    m.box("root", name, (cx - w / 2, y0, cz - d / 2), (cx + w / 2, y0 + h, cz + d / 2), paint)
    return y0 + h


def wine(m, n, x, z, glass, seal=None):
    """Vinho, 7 px: corpo reto, ombro caído em dois degraus, gargalo longo; rótulo grande. `seal` = lacre."""
    p = shiny(glass)
    top = cube(m, f"{n}_body", x, z, SHELF, 3.0, 3.0, labelled(p, SHELF + 0.5, SHELF + 2.0))
    top = cube(m, f"{n}_shoulder", x, z, top, 2.0, 0.5, p)
    top = cube(m, f"{n}_neck", x, z, top, 1.0, 2.5, p)
    if seal:
        cube(m, f"{n}_wax", x, z, top, 1.5, 1.0, flat(WAX, 2))
    else:
        top = cube(m, f"{n}_mouth", x, z, top, 1.5, 0.5, p)
        cube(m, f"{n}_cork", x, z, top, 1.0, 0.5, flat(CORK, 3))


def stout(m, n, x, z, glass):
    """Cerveja, 6 px: corpo mais baixo, ombro alto e gargalo curto com tampa de cera."""
    p = shiny(glass)
    top = cube(m, f"{n}_body", x, z, SHELF, 3.0, 3.0, labelled(p, SHELF + 1.0, SHELF + 2.0))
    top = cube(m, f"{n}_shoulder", x, z, top, 2.5, 0.5, p)
    top = cube(m, f"{n}_shoulder2", x, z, top, 1.5, 0.5, p)
    top = cube(m, f"{n}_neck", x, z, top, 1.0, 1.5, p)
    cube(m, f"{n}_wax", x, z, top, 1.5, 0.5, flat(WAX, 3))


def brandy(m, n, x, z, glass):
    """Aguardente, 6 px: bojo largo e achatado, gargalo fino e rolha grossa."""
    p = shiny(glass)
    top = cube(m, f"{n}_foot", x, z, SHELF, 3.0, 0.5, p, d=2.0)
    top = cube(m, f"{n}_body", x, z, top, 4.0, 2.0, labelled(p, top + 0.5, top + 1.5), d=3.0)
    top = cube(m, f"{n}_shoulder", x, z, top, 3.0, 0.5, p, d=2.0)
    top = cube(m, f"{n}_neck", x, z, top, 1.0, 2.0, p)
    cube(m, f"{n}_cork", x, z, top, 1.5, 1.0, flat(CORK, 2))


def jug(m, n, x, z, glass):
    """Garrafão, 6,5 px: o maior bojo da estante, com alça no gargalo."""
    p = shiny(glass)
    top = cube(m, f"{n}_body", x, z, SHELF, 5.0, 3.5, labelled(p, SHELF + 1.0, SHELF + 2.5), d=4.0)
    top = cube(m, f"{n}_shoulder", x, z, top, 3.5, 0.5, p, d=3.0)
    top = cube(m, f"{n}_neck", x, z, top, 1.5, 1.5, p)
    cube(m, f"{n}_cork", x, z, top, 2.0, 1.0, flat(CORK, 2))
    m.box("root", f"{n}_ear", (x + 0.75, top - 0.5, z - 0.25), (x + 2.25, top, z + 0.25), p)
    m.box("root", f"{n}_ear_side", (x + 1.75, top - 1.5, z - 0.25), (x + 2.25, top - 0.5, z + 0.25), p)


def fallen(m, n, x, z, glass):
    """Garrafa de vinho deitada, gargalo para -X, a rolha solta na frente; x = o fundo da garrafa (+X)."""
    p = shiny(glass)
    paper = flat(LABEL, 2)

    def band(c):                                                     # a cinta do rótulo dá a volta no bojo
        a, b = p(c), paper(c)
        u = np.asarray(c["wx"], float)
        rgb = np.asarray(a.rgb, float).copy()
        on = (u > x - 3.5) & (u < x - 1.5)
        rgb[on] = np.asarray(b.rgb, float)[on]
        return a._replace(rgb=rgb)
    band._face = True
    y = SHELF
    m.box("root", f"{n}_base", (x - 0.5, y, z - 1.25), (x, y + 2.5, z + 1.25), flat(glass, 0))
    m.box("root", f"{n}_body", (x - 4.5, y, z - 1.5), (x - 0.5, y + 3.0, z + 1.5), band)
    m.box("root", f"{n}_shoulder", (x - 5.5, y, z - 1.0), (x - 4.5, y + 2.0, z + 1.0), p)
    m.box("root", f"{n}_neck", (x - 8.0, y, z - 0.5), (x - 5.5, y + 1.0, z + 0.5), p)
    m.box("root", f"{n}_mouth", (x - 8.5, y, z - 0.75), (x - 8.0, y + 1.5, z + 0.75), flat(glass, 1))
    m.box("root", f"{n}_cork", (x - 9.0, y, z - 2.5), (x - 7.5, y + 1.0, z - 1.5), flat(CORK, 3))


# ------------------------------------------------------------------ canecas

TILT = 22.5


def tankard(ramp, x, side):
    """O copo da caneca pintado no referencial dele (desfaz a inclinação): luz do lado esquerdo de quem olha,
    sombra no direito, dois aros retos, aduelas e a boca escura."""
    R = np.asarray(ramp, float)
    H = np.asarray(HOOP, float)

    def fn(c):
        base = surface("plain", ramp)(c)
        a = -np.radians(side * TILT)
        dx, dy = np.asarray(c["wx"], float) - x, np.asarray(c["wy"], float) - MUG_Y
        u = (dx * np.cos(a) - dy * np.sin(a)) * side             # -4,5..-1 ao longo do copo
        v = dx * np.sin(a) + dy * np.cos(a)                      # -4..0 da base à boca
        n = np.asarray(c["n"], float)
        nv = n[0] * np.sin(a) + n[1] * np.cos(a)
        if nv > 0.7:                                             # a boca: aro claro e o escuro de dentro
            rim = (u < -4.0) | (u > -1.5) | (np.abs(np.asarray(c["wz"], float) - 3.5) > 1.0)
            return base._replace(rgb=np.where(rim[..., None], R[3], R[0]))
        t = (u + 4.5) / 3.5 if side > 0 else 1.0 - (u + 4.5) / 3.5     # 0 = esquerda de quem olha de frente
        idx = np.select([t > 0.82, t > 0.62, t > 0.34, t > 0.16], [3 - 2, 2, 2, 4], 3)
        idx = idx if np.ndim(idx) else np.full(u.shape, int(idx))
        idx = np.where((np.floor((u + 4.5) * 2) % 3 == 2) & (idx > 1), idx - 1, idx)
        if nv < -0.7:
            idx = np.zeros(u.shape, int)
        rgb = R[idx]
        hoop = ((v > -3.5) & (v < -3.0)) | ((v > -1.0) & (v < -0.5))
        rgb = np.where(hoop[..., None], H[np.clip(idx - 1 + 1, 0, 4)], rgb)
        return base._replace(rgb=rgb)
    fn._face = True
    return fn


def mug(m, n, x, ramp, side=1, z=3.5):
    """Caneca grande pendurada de lado pela asa: o copo cai para o lado e a asa fica no prego. (x, MUG_Y) é o
    topo da asa, o ponto em que ela gira; side = +1 asa para +X (o copo pende para -X), -1 o espelho."""
    p = shiny(ramp)
    cup = tankard(ramp, x, side)

    def box(name, a, b, paint):
        (ax, ay, az), (bx, by, bz) = a, b
        xa, xb = sorted((x + side * ax, x + side * bx))
        m.box("root", f"{n}_{name}", (xa, MUG_Y + ay, z + az), (xb, MUG_Y + by, z + bz), paint,
              pivot=(x, MUG_Y, z), rot=(0, 0, side * TILT))
    box("cup", (-4.5, -4.0, -1.5), (-1.0, 0.0, 1.5), cup)
    box("ear_top", (-1.0, -1.0, -0.5), (0.5, 0.0, 0.5), p)
    box("ear_side", (-0.5, -3.0, -0.5), (0.5, -1.0, 0.5), p)
    box("ear_low", (-1.0, -3.0, -0.5), (-0.5, -2.0, 0.5), p)
    m.box("root", f"{n}_hook", (x - 0.25, MUG_Y - 0.5, z - 0.25), (x + 0.25, BOARD, z + 0.25),
          P.iron(P.IRON, "y", marks=0.0))


BOARD = 6.0                 # face de baixo da prateleira
SHELF = BOARD + 1.0         # tampo: sobra 7 px até o friso
MUG_Y = 5.5                 # topo da asa
FRONT, MID, REAR = 4.25, 4.75, 5.25       # profundidades das garrafas


def arrangement(m, v):
    if v == 0:                                                       # cheio
        wine(m, "a", -4.25, MID, GREEN)
        brandy(m, "b", 0.0, FRONT + 0.25, AMBER)
        wine(m, "c", 4.25, REAR, GREEN, seal=True)
        mug(m, "m0", -2.0, PEWTER)
        mug(m, "m1", 4.0, WOOD_MUG)
    elif v == 1:                                                     # com o garrafão
        jug(m, "a", -3.25, MID, GREEN)
        stout(m, "b", 1.25, FRONT, AMBER)
        wine(m, "c", 4.75, REAR, AMBER, seal=True)
        mug(m, "m0", -2.0, CLAY)
        mug(m, "m1", 2.0, PEWTER, side=-1)
    else:                                                            # a tombada
        fallen(m, "b", 3.0, 4.25, GREEN)
        stout(m, "c", 4.5, REAR + 0.25, AMBER)
        mug(m, "m0", 2.0, CLAY)


# ------------------------------------------------------------------ móvel

# perfil da lateral: (y0, y1, z da frente). De baixo para cima: gota, apoio da prateleira, barriga e encontro com
# o friso
SIDE = ((3.0, 4.0, 6.5), (4.0, 5.0, 5.0), (5.0, 6.0, 3.0), (6.0, 7.0, 2.0), (7.0, 8.5, 3.0), (8.5, 11.0, 4.5),
        (11.0, 12.0, 3.5), (12.0, 13.0, 4.0), (13.0, 14.0, 2.5))

# pontas que saem para fora da lateral (o recorte visto de frente): (y0, y1, quanto sai, z da frente)
KNOBS = ((6.0, 7.0, 1.0, 3.0), (5.0, 6.0, 0.5, 4.0), (14.0, 15.0, 0.5, 3.0), (13.0, 14.0, 0.5, 5.0))


def carcass(m, part):
    left = part in ("single", "left")
    right = part in ("single", "right")
    x0 = -6.5 if left else -8.0
    x1 = 6.5 if right else 8.0
    frame = P.wood(FRAME, "x", wear=0.2)
    upright = P.wood(FRAME, "y", wear=0.25)
    lip = P.wood(LIP, "x", wear=0.35)
    m.box("root", "back", (x0, BOARD, 7.0), (x1, 14.0, 8.0), backboards())
    m.box("root", "board", (x0, BOARD, 2.5), (x1, SHELF, 7.0), frame)
    m.box("root", "board_lip", (x0, BOARD, 2.0), (x1, SHELF, 2.5), lip)
    f0 = -7.5 if left else -8.0
    f1 = 7.5 if right else 8.0
    m.box("root", "frieze", (f0, 14.0, 2.5), (f1, 15.0, 8.0), frame)
    m.box("root", "cornice", (-8.0, 15.0, 2.0), (8.0, 15.5, 8.0), frame)
    m.box("root", "cornice_lip", (-8.0, 15.5, 1.5), (8.0, 16.0, 8.0), lip)
    for tag, on, a in (("a", left, -7.5), ("b", right, 6.5)):
        if not on:
            continue
        for i, (y0, y1, z) in enumerate(SIDE):
            m.box("root", f"side_{tag}{i}", (a, y0, z), (a + 1.0, y1, 8.0), upright)
        out = -1.0 if a < 0 else 1.0
        for i, (y0, y1, reach, z) in enumerate(KNOBS):
            e = a if out < 0 else a + 1.0                            # face de fora da lateral
            reach = min(reach, 8.0 - abs(e))
            if reach <= 0:
                continue
            xa, xb = sorted((e, e + out * reach))
            m.box("root", f"knob_{tag}{i}", (xa, y0, z), (xb, y1, 8.0), lip if y1 - y0 >= 1.0 and z < 3.5 else frame)


def model(m, part, variant):
    carcass(m, part)
    arrangement(m, variant)
