"""Lança de folha (família spear; ficha art/forge/fichas/item_armas_oficio.md). A linha do Gládio de forja numa
lança de guerra: ponta em **folha** (a lâmina do gládio em pequeno: barriga a um terço, crista, carepa e talho na
base), alvado de ferro com anel e rebite, duas **asas** curtas abaixo dele (seguram o golpe para a ponta não entrar
demais), haste longa de freixo, couro onde a mão pega e ponteira de ferro. O punho fica a um terço da haste; a ponta
a 30 px da mão e a ponteira a 17,5 (o limite do formato). Na mão em escala 1,0."""
import numpy as np

from forge.core import Model
from forge.pixel.core import Sprite
from forge.pixel.items import _oficio as O
from forge.pixel.items._oficio import ASH, IRON, SCALE, STEEL

META = dict(name="Lança de Folha", name_en="Leaf Spear", kind="held3d", out="item/iron_spear.png",
            focus=(21, 10), compare=["trident", "short_sword"],
            desc="Freixo e uma folha de ferro. As asas param a ponta antes que ela entre demais.")

# ---------------------------------------------------------------- a folha (fileiras de 0,5 px, da base à ponta)
Y0 = 18.5
HALF = np.array([2, 3, 3, 4, 4, 5, 5, 5, 4, 4, 4, 4, 3, 3, 3, 2, 2, 2, 1, 1, 1, 1, 1])
N = len(HALF)
LEN = N * 0.5                                        # 11,5 px: a ponta em y = 30
BODY = np.array([max(HALF[max(j - 2, 0)] - 1, 0) for j in range(N)])
SCALE_H = {1: (4, 5, 4), -1: (5, 4, 5)}
MARK = ((2, -1), (3, 0))


def leaf_rgb(X, Y):
    i = np.floor(np.abs(X) * 2).astype(int)
    j = np.clip(np.floor((Y - Y0) * 2).astype(int), 0, N - 1)
    s = np.where(X > 0, 1, -1)
    lit = s > 0
    d = HALF[j] - 1 - i
    out = np.zeros(X.shape + (3,))
    glint = np.abs(j - 11 - i * s) <= 0
    out[:] = STEEL[np.clip(np.where(lit, 3, 2) + glint, 0, 7)]
    cham = d == 1
    out[cham] = STEEL[np.clip(np.where(lit, 5, 3) + glint, 0, 7)][cham]
    crest = (i == 0) & (j >= 3) & (j <= N - 3)
    out[crest] = STEEL[np.where(lit, 6, 1)][crest]
    edge = d <= 0
    out[edge] = STEEL[np.where(lit, 7, 5)][edge]
    top = np.where(lit, np.choose(np.clip(d - 1, 0, 2), SCALE_H[1]), np.choose(np.clip(d - 1, 0, 2), SCALE_H[-1]))
    sc = (d >= 1) & (j < top)
    out[sc] = SCALE[np.where(lit, 2, 1)][sc]
    col = np.where(s > 0, i, -1 - i)
    for mj, mc in MARK:
        out[sc & (j == mj) & (col == mc)] = O.STEEL_MARK
    return out


def leaf(prof, jmin=0, jmax=N, maxcol=99):
    def fn(X, Y, c):
        i = np.floor(np.abs(X) * 2).astype(int)
        j = np.clip(np.floor((Y - Y0) * 2).astype(int), 0, N - 1)
        a = (i < prof[j]) & (j >= jmin) & (j < jmax) & (i < maxcol) & (Y >= Y0) & (Y < Y0 + LEN)
        return leaf_rgb(X, Y), a
    return O.plate(fn)


def model3d():
    """Alinhada ao +Y: a ponta em cima; a mão em y = 0, a um terço da haste."""
    m = Model("iron_spear", texture=128, k=2, color="free")
    m.bone("root")
    main, light, dark = O.iron(2), O.iron(3), O.iron(1)
    O.sym(m, "leaf_sheet", 2.5, (Y0, Y0 + LEN), 0.25, leaf(HALF))
    O.sym(m, "leaf_body", 2.0, (Y0, Y0 + LEN - 0.5), 0.5, leaf(BODY))
    O.sym(m, "leaf_spine", 0.5, (Y0 + 1.5, Y0 + LEN - 1.5), 0.75, leaf(BODY, jmin=3, jmax=N - 3, maxcol=1))
    # alvado, anel, rebite e asas
    O.octo(m, "socket_t", 0.75, (16.5, Y0), main)
    O.octo(m, "socket_b", 1.0, (14.5, 16.5), main, inflate=-0.01)
    O.octo(m, "socket_ring", 1.25, (14.0, 14.5), light, inflate=-0.02)
    O.sym(m, "socket_rivet", 0.25, (15.5, 16.0), 1.25, O.iron(4))
    for sx, n in ((1, "r"), (-1, "l")):
        O.box(m, f"wing_{n}", (sx * 1.0, sx * 3.0)[::sx], (13.0, 14.0), (-0.25, 0.25), light,
              pivot=(sx * 1.0, 13.5, 0), rot=(0, 0, -sx * 22.5), inflate=-0.01)
        O.diamond(m, f"wing_bud_{n}", sx * 2.75, 12.75, 1.0, 0.5, O.iron(4), inflate=-0.02)
    # haste, couro e ponteira
    O.sym(m, "shaft", 0.5, (-16.0, 14.5), 0.5, O.ash_along("y", seed=5))
    O.octo(m, "ferrule_t", 1.0, (3.5, 4.0), light, inflate=-0.01)
    O.octo(m, "grip", 0.75, (-3.5, 3.5), O.leather)
    O.octo(m, "ferrule_b", 1.0, (-4.0, -3.5), light, inflate=-0.02)
    O.octo(m, "butt", 0.75, (-17.0, -15.5), main, inflate=-0.01)
    O.diamond(m, "butt_tip", 0, -17.0, 1.0, 0.5, dark, inflate=-0.02)
    return dict(model=m, hold="blade", grip=(0, 0.0, 0), display=O.display_scaled(third=1.0, first=0.7))


# ---------------------------------------------------------------- ícone
ORIGIN = (15, 16)                         # a mão
LA0 = 11                                  # onde a folha começa no ícone
ICON_HALF = dict(zip(range(LA0, LA0 + 17), [2, 2, 3, 3, 3, 3, 3, 3, 2, 2, 2, 2, 2, 1, 1, 1, 0]))
ICON_SCALE = {0: LA0 + 3, -1: LA0 + 2, 1: LA0 + 3, -2: LA0 + 2, 2: LA0 + 3}


def icon_pixels():
    ic = O.Icon(ORIGIN)
    for x, y, a, b in ic.each():
        # haste de freixo
        if -23 <= a <= LA0 - 4 and abs(b) <= 1:
            v = {-1: 4, 0: 3, 1: 2}[b] - (1 if (a * 5 + b) % 13 == 0 else 0)
            ic.put(x, y, ASH[v], "wood")
        # couro e virolas
        if -5 <= a <= 5 and abs(b) <= 2:
            if a in (-5, 5):
                ic.put(x, y, IRON[4 if b < 0 else 2], "iron")
            else:
                phase = (a + (b + 2) // 2) % 3
                ic.put(x, y, O.LEATHER[[1, 3, 2][phase] + (1 if b < -1 else 0) - (1 if b > 1 else 0)], "grip")
        # ponteira
        if -26 <= a <= -23 and abs(b) <= (1 if a > -26 else 0):
            ic.put(x, y, IRON[3 if b <= 0 else 1], "iron")
        # alvado, anel e asas
        if LA0 - 4 <= a <= LA0 - 1 and abs(b) <= (2 if a == LA0 - 4 else 1):
            ic.put(x, y, IRON[(5 if a == LA0 - 4 else 4) if b < 0 else 2], "iron")
        if a in (LA0 - 6, LA0 - 5) and 2 <= abs(b) <= 4:
            ic.put(x, y, IRON[(4 if a == LA0 - 5 else 3) if b < 0 else 2], "iron")
        # folha
        w = ICON_HALF.get(a)
        if w is not None and abs(b) <= w:
            lit, d = b < 0, w - abs(b)
            if d >= 1 and a <= ICON_SCALE.get(b, LA0 + 1):
                ic.put(x, y, STEEL[5] if (a, b) in ((LA0 + 1, -1), (LA0 + 2, 0)) else SCALE[3 if lit else 1], "blade")
            elif d <= 0 or a >= LA0 + 15:
                ic.put(x, y, STEEL[7 if b <= 0 and a < LA0 + 15 else 6 if b <= 0 else 5], "blade")
            elif b == 0:
                ic.put(x, y, STEEL[6], "blade")
            elif b == 1:
                ic.put(x, y, STEEL[1], "blade")
            else:
                glint = 1 if a - b == LA0 + 8 else 0
                ic.put(x, y, STEEL[((5 if d == 1 else 3) if lit else (3 if d == 1 else 2)) + glint], "blade")
    return ic.outline(O.INK)


def build():
    return O.draw_icon(Sprite("iron_spear", size=32, color="free", focus=META["focus"], max_colors=32),
                       icon_pixels())
