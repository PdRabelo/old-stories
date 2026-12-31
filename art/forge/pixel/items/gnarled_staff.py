"""Galho Retorcido (família staff, tier 1; ficha art/forge/fichas/item_gnarled_staff.md). O primeiro cajado do mago: um galho
que o rio trouxe, sem trabalho de ninguém. Dois ramos cresceram enrolados um no outro; um quebrou, o outro ainda tem folha. Está
morto há anos e não apodrece. Nenhum metal, corda ou cristal. Ponto focal: as folhas verdes, a única cor viva."""
import numpy as np

from forge.core import Model
from forge.pixel.items import _cajado as C
from forge.pixel.items import _oficio as O
from forge.pixel.items import _vau as V
from forge.pixel.items._oficio import cols

META = dict(name="Galho Retorcido", name_en="Gnarled Branch", kind="held3d", out="item/gnarled_staff.png",
            focus=(24, 6), compare=["ford_spear", "ford_mace"],
            desc="O rio trouxe. Está morto há anos e não apodrece.")

BARK = cols("211d1a", "3a332c", "564b3f", "726453", "8f806a", "ac9c82")       # casca cinzenta, lavada
BARE = cols("4a3a2b", "745c44", "9a7f5f", "bba07b", "d6bf98", "e9d7b4")       # onde a casca saiu e a mão alisou
LEAF = cols("1f3a22", "33602f", "4f8a3c", "7db552", "b4d977")


def bark(seed, base=3, axis="y"):
    def post(X, Y, Z, c, out):
        # manchas compridas sem casca, só na altura da mão
        u, w = (Y, X + Z) if axis == "y" else (X, Y + Z)
        col = np.floor(w * 2).astype(int)
        m = (Y > -4.5 + V._hash(col, 1, seed) * 2) & (Y < 3.5 - V._hash(col, 2, seed) * 2.5)
        v = 3 + V.grain(col, u * 2, seed + 5) + {"east": 1, "up": 1, "west": -1}.get(c["face"], 0)
        out[m] = BARE[np.clip(v, 1, 5).astype(int)][m]
        return out
    return V.wood(BARK, base=base, seed=seed, axis=axis, post=post)


def leaf():
    def fn(X, Y, Z, c):
        mid = np.abs(X - X.mean()) < 0.3
        lit = {"east": 1, "up": 1, "west": -1, "down": -1}.get(c["face"], 0)
        return LEAF[np.clip(np.where(mid, 3, 2) + lit, 0, 4)]
    return V.local(fn)


#        ângulo, comprimento, meia largura, meia espessura
STEM = [(-22.5, 3.5, 0.75, 0.75), (0, 5.5, 0.75, 0.75), (22.5, 2.0, 0.75, 0.75), (0, 6.0, 0.75, 0.75), (-22.5, 3.5, 1.0, 1.0),
        (0, 2.5, 1.25, 1.25)]
LONG = [(-45, 2.5, 1.0, 0.75), (0, 2.0, 1.0, 0.75), (45, 4.0, 0.75, 0.75), (22.5, 2.5, 0.75, 0.75), (-22.5, 2.5, 0.75, 0.5),
        (-45, 2.0, 0.5, 0.5)]
SHORT = [(45, 2.5, 1.0, 0.75), (0, 1.5, 0.75, 0.75), (-45, 4.0, 0.75, 0.75), (-22.5, 1.5, 0.75, 0.5)]


def _chain(m, name, p, rows, seed, z=0.0):
    pts = [p]
    for n, (ang, L, hw, hz) in enumerate(rows):
        p = C.limb(m, f"{name}{n}", p, ang, L, hw, hz, lambda ax, n=n: bark(seed + n, axis=ax), over=0.5,
                   inflate=-0.03 * (n % 3), z=z)
        pts.append(p)
    return pts


def model3d():
    m = Model("gnarled_staff", texture=128, k=2, color="free")
    m.bone("root")
    stem = _chain(m, "stem", (1.0, -14.5), STEM, 210)
    x, y = stem[-1]
    long, short = _chain(m, "long", (x, y - 0.5), LONG, 230, z=0.75), _chain(m, "short", (x, y - 0.5), SHORT, 250, z=-0.75)
    # a quebra do ramo curto, clara por dentro e já gasta
    sx, sy = short[-1]
    O.box(m, "break", (sx - 0.5, sx + 0.5), (sy, sy + 1.0), (-1.25, -0.25),
          V.local(lambda X, Y, Z, c: np.broadcast_to(V.CUT[1 if c["face"] == "west" else 2], X.shape + (3,))),
          pivot=(sx, sy, -0.75), rot=(0, 0, 22.5))
    # nós: onde havia galho
    for n, (nx, ny, nz, r) in enumerate(((-0.4, -5.5, 0.4, 0.75), (0.7, 4.5, -0.5, 0.75), (x + 0.9, y - 1.6, 0.6, 0.75))):
        O.box(m, f"knot{n}", (nx - r, nx + r), (ny - r, ny + r), (nz - r, nz + r), bark(270 + n, base=2), pivot=(nx, ny, nz),
              rot=(0, 45, 0))
    # um toco seco nas costas
    C.limb(m, "twig", stem[4], -45, 2.5, 0.5, 0.5, lambda ax: bark(280, base=2, axis=ax))
    # as folhas na ponta: três, uma maior que as outras
    lx, ly = long[-1]
    soft = ("light:7",)
    for n, (dx, dy, w, h, ang) in enumerate(((-0.4, 0.2, 1.0, 3.0, 22.5), (0.6, -0.6, 0.75, 2.0, -45), (-0.8, -1.0, 0.75, 2.0, 45))):
        px, py = lx + dx, ly + dy
        kw = dict(pivot=(px, py, 0.75), rot=(0, 0, ang), tags=soft)
        O.box(m, f"leaf{n}", (px - w, px + w), (py + 0.5, py + h), (0.5 + 0.02 * n, 1.0 + 0.02 * n), leaf(), **kw)
        O.box(m, f"leaf{n}_t", (px - 0.5, px + 0.5), (py, py + h + 1.0), (0.5 + 0.02 * n, 1.0 + 0.02 * n), leaf(), inflate=-0.05, **kw)
    return dict(model=m, hold="staff", grip=(0, 0.0, 0), display=C.POSE)


# ---------------------------------------------------------------- ícone, em (a, b): a = para a ponta, b < 0 = luz (+X)
STEM_I = C.Trace([(-24, 1.5), (-19, 0), (-9, 0), (-5, -1.2), (3, -1.2), (8, 0.6)], [1.3, 1.4, 1.4, 1.5, 1.6, 2.0])
SHORT_I = C.Trace([(7, 0.6), (11, -3.4), (14, -3.4), (20, 2.6)], [1.8, 1.5, 1.4, 1.2])
LONG_I = C.Trace([(7, 0.6), (11, 3.8), (14, 3.6), (20, -2.4), (24, -2.8), (27, -0.5)], [1.8, 1.6, 1.4, 1.4, 1.2, 0.8])


def build():
    ic = O.Icon((14, 17))
    for x, y, a, b in ic.each():
        for tr, off in ((STEM_I, 0), (SHORT_I, 30), (LONG_I, 60)):
            ok, u, n, r = tr.at(a, b)
            if not ok:
                continue
            v = 3 + C.light(n, r) + int(V.grain(np.array(round(n[1])), np.array(u + off), 64))
            if tr is not STEM_I and u < 8:
                v -= tr is SHORT_I
            grip = tr is STEM_I and -8 + (b % 2) * 2 <= a <= 1 - (b % 3)
            ic.put(x, y, (BARE if grip else BARK)[int(np.clip(v, 1, 5))], "wood")
        if SHORT_I.at(a, b)[0] and a > 18.5 and b > 1:
            ic.put(x, y, V.CUT[2], "cut")
    for ca, cb, L, th in ((26, -4.5, 3.0, -35), (28.5, 0.0, 2.6, 10), (24, 2.2, 2.6, 65)):
        t = np.radians(th)
        for x, y, a, b in ic.each():
            p, q = (a - ca) * np.cos(t) + (b - cb) * np.sin(t), -(a - ca) * np.sin(t) + (b - cb) * np.cos(t)
            if abs(p) / L + abs(q) / 1.7 <= 1:
                ic.put(x, y, LEAF[3 if q < -0.4 else 2 if q < 0.8 else 1], "leaf")
    ink = dict(V.INK, wood=(BARK[0], BARK[0]), leaf=(LEAF[0], LEAF[0]))
    for q in [q for q in ic.px if not (2 <= q[0] <= 29 and 2 <= q[1] <= 29)]:
        del ic.px[q], ic.parts[q]
    return O.draw_icon(V.Sprite("gnarled_staff", size=32, color="free", focus=META["focus"], max_colors=32), ic.outline(ink))
