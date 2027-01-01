"""Persiana de ripa (`river_shutter`, ficha art/forge/fichas/item_river_shutter.md): a folha de janela aberta, encostada
na parede ao lado do vão. Tinta verde-água fosca e gasta, ripas tortas, dobradiça de couro.

Ponto focal: a ripa que falta (ali se vê a parede) e a que ficou pendurada por um prego.

Oito desenhos (`look`). "Esquerda" é a folha à esquerda da janela, de quem olha: a dobradiça fica na borda direita dela,
junto do vão. "De baixo" + "de cima" fazem a folha de dois blocos (a travessa do meio esconde a emenda).
    0 esquerda   1 direita   2 esquerda de baixo   3 esquerda de cima   4 direita de baixo   5 direita de cima
    6 esquerda entreaberta   7 direita entreaberta
"""
import numpy as np

from forge.core import Paint, noise3

from ._madeira import TIMBER, flat, iron, local, pick

META = dict(name="Persiana de Ripa", name_en="Slat Shutter", kind="shape", faces=["wall"], k=2, sound="wood",
            looks=["esquerda", "direita", "esquerda de baixo", "esquerda de cima", "direita de baixo",
                   "direita de cima", "esquerda entreaberta", "direita entreaberta"],
            collision=False, outline="bounds", quantize="lab", texture=128, max_colors=40,
            desc="Folha de janela de ripas, com a tinta que o vapor do rio vai levando.")

PAINT = [(48, 74, 72), (66, 100, 92), (90, 126, 112), (116, 150, 130), (150, 176, 154)]      # verde-água fosco
BARE = [(58, 46, 40), (88, 70, 54), (120, 98, 74), (150, 128, 98), (180, 160, 128)]          # madeira que aparece
LEATHER = [(40, 30, 26), (60, 44, 34), (84, 62, 46), (110, 86, 64), (144, 118, 90)]
GAP = (52, 48, 48)

X0, X1 = -8.0, 5.5               # a folha esquerda, do vão (X0) para fora; a direita é o espelho


def paint(tone, axis, seed, wear=0.28, foot=False, shade=False):
    """Tinta gasta sobre madeira: manchas grandes ao longo da fibra (axis 0 ou 1), mais falhas na quina, e a sombra da
    ripa de cima na primeira fileira (shade)."""
    def fn(c):
        P = local(c)
        n = c["n"]
        q = [P[i] * (0.16 if i == axis else 0.55) for i in range(3)]
        g = noise3(*q, 1.0, seed + 5)
        e = np.asarray(c["edge"])
        w = np.full(g.shape, wear)
        if min(c["h"], c["w"]) > 2:
            w = np.where(e < 1, w + 0.08, w)
        if foot:
            w = w + np.clip(5.0 - np.asarray(c["wy"], float), 0, 5) * 0.035
        bare = g > 1.0 - w
        t = tone + (noise3(*[v * 0.6 for v in q], 1.0, seed + 9) - 0.5) * 1.4
        b = 2.4 + (noise3(*[P[i] * (0.3 if i == axis else 2.0) for i in range(3)], 1.0, seed + 2) - 0.5) * 1.6
        if n[1] > 0.5:
            t, b = t + 0.8, b + 0.8
        elif n[1] < -0.5:
            t, b = t - 1.2, b - 1.0
        elif c["face"] not in ("up", "down"):
            py = np.asarray(c["py"])
            if shade:
                t, b = np.where(py == 0, t - 1.2, t), np.where(py == 0, b - 1.2, b)
                t, b = np.where(py == c["h"] - 1, t + 0.7, t), np.where(py == c["h"] - 1, b + 0.7, b)
            elif c["h"] > 2:
                t, b = np.where(py == 0, t + 0.7, t), np.where(py == 0, b + 0.7, b)
        return Paint(rgb=np.where(bare[..., None], pick(BARE, b), pick(PAINT, t)))
    fn._face = True
    return fn


def strap(c):
    """Couro da dobradiça: escuro, com a costura clara e o prego."""
    px, py = np.asarray(c["px"]), np.asarray(c["py"])
    X, Y, Z = local(c)
    t = 2.0 + (noise3(X, Y, Z, 0.8, 3) - 0.5) * 1.2
    t = np.where(py == 0, t + 1.0, t)
    t = np.where(py == c["h"] - 1, t - 0.8, t)
    rgb = pick(LEATHER, t)
    if abs(c["n"][2]) > 0.5 and c["w"] >= 6:
        rgb[(py == c["h"] // 2) & (px % 3 == 1) & (px > 1) & (px < c["w"] - 2)] = LEATHER[4]
    return Paint(rgb=rgb)


strap._face = True


class Leaf:
    def __init__(self, m, side, ajar=False):
        """side: +1 esquerda (dobradiça em -X), -1 direita. ajar: a folha a 45 graus da parede, girando na dobradiça."""
        self.m, self.side, self.ajar = m, side, ajar

    def box(self, name, x0, x1, y0, y1, z0, z1, paint_, rot_z=0.0, piv=None, card=False):
        s = self.side
        a, b = (x0, x1) if s > 0 else (-x1, -x0)
        kw = {}
        if self.ajar:
            kw = dict(pivot=(s * X0, 0.0, 8.0), rot=(0, 45.0 * s, 0))
        elif rot_z:
            kw = dict(pivot=(s * piv[0], piv[1], z0), rot=(0, 0, rot_z * s))
        fn = self.m.card if card else self.m.box
        return fn("root", name, (a, y0, z0), (b, y1, z1), paint_, **kw)


def leaf(m, side, y0=0.5, y1=15.5, slats=(), missing=None, loose=False, hinges=(), rail_lo=2.0, rail_hi=2.0,
         ajar=False, seed=0, foot=True, sill=True):
    """y0..y1: de onde a onde a folha vai no bloco. slats: base de cada ripa. missing: a que caiu."""
    lf = Leaf(m, side, ajar)
    stile = paint(2.6, 1, seed + 1, wear=0.28, foot=foot)
    rail = paint(2.3, 0, seed + 4, wear=0.32, foot=foot)
    lf.box("stile_in", X0, X0 + 2.0, y0, y1, 6.5, 8.0, stile)
    lf.box("stile_out", X1 - 2.0, X1, y0 + (0.5 if sill else 0.0), y1, 6.5, 8.0, paint(2.9, 1, seed + 2, wear=0.30, foot=foot))
    lf.box("rail_lo", X0 + 2.0, X1 - 2.0, y0, y0 + rail_lo, 6.75, 7.75, rail)
    lf.box("rail_hi", X0 + 2.0, X1 - 2.0, y1 - rail_hi, y1, 6.75, 7.75, paint(2.3, 0, seed + 7, wear=0.26))
    xa, xb = X0 + 2.0, X1 - 2.0
    # quanto cada ripa entorta: (onde quebra, quanto cai cada metade)
    bends = ((4.0, 0.0, 0.0), (3.0, 0.0, -0.5), (6.0, 0.25, 0.0), (5.0, 0.0, 0.0), (4.5, -0.25, 0.25), (2.5, 0.0, 0.0),
             (6.5, 0.0, -0.25))
    for i, sy in enumerate(slats):
        if i == missing:
            continue
        cut, d0, d1 = bends[(i + seed) % len(bends)]
        tone = (2.4, 2.8, 2.5, 2.9, 2.4, 2.7, 2.3)[(i * 3 + seed) % 7]
        p = paint(tone, 0, seed + 11 * i, wear=(0.40 if (i + seed) % 5 == 1 else 0.17), foot=foot, shade=True)
        lf.box(f"slat{i}a", xa, xa + cut, sy + d0, sy + d0 + 2.0, 7.0, 7.5, p)
        lf.box(f"slat{i}b", xa + cut, xb, sy + d1, sy + d1 + 2.0, 6.9, 7.4, p)
    # a sombra do miolo, menos no vão da ripa que falta

    hole = None if missing is None else (slats[missing] - 0.25, slats[missing] + 2.25)

    def back(c):
        Y = np.asarray(c["wy"], float)
        keep = np.ones((c["h"], c["w"]))
        if hole:
            keep = np.where((Y > hole[0]) & (Y < hole[1]), 0.0, 1.0)
        return Paint(rgb=np.broadcast_to(np.array(GAP, float), (c["h"], c["w"], 3)), alpha=keep)
    back._face = True
    lf.box("back", xa, xb, y0 + rail_lo, y1 - rail_hi, 7.75, 7.75, back, card=True)
    if loose and missing is not None:
        sy = slats[missing]
        p = paint(3.0, 0, seed + 40, wear=0.55)
        if ajar:
            lf.box("loose", xa, xa + 5.0, sy - 0.5, sy + 0.5, 6.25, 6.75, p)
        else:                                    # presa só do lado do vão, caída
            lf.box("loose", xa - 0.5, xa + 7.0, sy, sy + 1.5, 6.0, 6.5, p, rot_z=-22.5, piv=(xa + 0.5, sy + 0.75))
        lf.box("loose_nail", xa - 0.5, xa + 0.5, sy + 0.25, sy + 1.25, 5.5 if not ajar else 6.0, 7.0,
               iron(2.2, seed=2, rust=0.3))
    for j, (hy, length) in enumerate(hinges):
        lf.box(f"hinge{j}", X0, X0 + length, hy, hy + 2.0, 6.0, 6.5, strap)
        lf.box(f"knuckle{j}", X0 - 0.5, X0 + 0.5, hy - 0.25, hy + 2.25, 6.25, 7.25, strap)
        lf.box(f"nail{j}", X0 + length - 1.5, X0 + length - 0.5, hy + 0.5, hy + 1.5, 5.5, 6.0, iron(2.6, seed=j, rust=0.2))


ONE = (3.0, 5.5, 8.0, 10.5)
LOWER = (3.0, 5.5, 8.0, 10.5, 13.0)
UPPER = (1.0, 3.5, 6.0, 8.5, 11.0)


def single(m, side, ajar=False, seed=0):
    leaf(m, side, slats=ONE, missing=1 if side > 0 else 2, loose=side > 0, hinges=((2.5, 6.0), (11.0, 5.0)), ajar=ajar,
         seed=seed)


def lower(m, side, seed):
    leaf(m, side, 0.5, 16.0, slats=LOWER, missing=2 if side > 0 else None, loose=side > 0, hinges=((3.0, 6.0),),
         rail_hi=1.0, seed=seed)


def upper(m, side, seed):
    leaf(m, side, 0.0, 15.5, slats=UPPER, missing=None if side > 0 else 3, loose=side < 0, hinges=((10.0, 5.0),),
         rail_lo=1.0, seed=seed, foot=False, sill=False)


DESIGNS = (lambda m: single(m, 1, seed=0), lambda m: single(m, -1, seed=3),
           lambda m: lower(m, 1, 1), lambda m: upper(m, 1, 2),
           lambda m: lower(m, -1, 4), lambda m: upper(m, -1, 5),
           lambda m: single(m, 1, True, seed=0), lambda m: single(m, -1, True, seed=3))


def model(m, face, variant):
    DESIGNS[variant](m)
