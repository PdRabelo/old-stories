"""Katar de forja (família katar; ficha art/forge/fichas/item_armas_oficio.md). A linha do Gládio de forja numa
adaga de soco: lâmina larga triangular com a **crista grossa** que vai até a ponta reforçada (fura cota), carepa e
talho na base, presa numa barra de ferro com botões; atrás dela o **H**: duas barras laterais e duas pegas
atravessadas de couro, onde o punho fecha. As barras laterais são curtas porque a pose de espada do jogo envolve
o eixo da lâmina com a mão (a pega da katar é atravessada); a lâmina sai ~0,65 bloco da mão. O item é o
par: o jogo desenha uma em cada mão (`paired` na família)."""
import numpy as np

from forge.core import Model
from forge.pixel.core import Sprite
from forge.pixel.items import _oficio as O
from forge.pixel.items._oficio import IRON, SCALE, STEEL

META = dict(name="Katar de Forja", name_en="Forged Katar", kind="held3d", out="item/iron_katar.png",
            focus=(15, 16), compare=["iron_sword", "short_sword"],
            desc="Fecha-se o punho e soca-se. A crista grossa é para a ponta não dobrar na cota.")

# ---------------------------------------------------------------- lâmina (fileiras de 0,5 px, da barra à ponta)
Y0 = 1.0
# base larga que estreita rápido e a ponta reforçada, longa e fina (fura cota)
HALF = np.array([5, 5, 5, 4, 4, 3, 3, 3, 3, 2, 2, 2, 2, 2, 2, 2, 1, 1, 1, 1, 1, 1])
N = len(HALF)
LEN = N * 0.5                                        # 11 px
BODY = np.array([max(HALF[max(j - 2, 0)] - 1, 0) for j in range(N)])
SCALE_H = {1: (4, 5, 4, 5), -1: (5, 3, 5, 4)}
MARK = ((1, -2), (2, -1), (3, 0))


def blade_rgb(X, Y):
    i = np.floor(np.abs(X) * 2).astype(int)
    j = np.clip(np.floor((Y - Y0) * 2).astype(int), 0, N - 1)
    s = np.where(X > 0, 1, -1)
    lit = s > 0
    d = HALF[j] - 1 - i
    out = np.zeros(X.shape + (3,))
    glint = np.abs(j - 5 - i * s) <= 0
    out[:] = STEEL[np.clip(np.where(lit, 3, 2) + glint, 0, 7)]
    cham = d == 1
    out[cham] = STEEL[np.clip(np.where(lit, 5, 3) + glint, 0, 7)][cham]
    crest = (i == 0) & (j >= 2)
    out[crest] = STEEL[np.where(lit, 6, 1)][crest]
    edge = d <= 0
    nick = lit & (j == 12)
    out[edge] = STEEL[np.where(lit, 7, 5) - 2 * nick][edge]
    top = np.where(lit, np.choose(np.clip(d - 1, 0, 3), SCALE_H[1]), np.choose(np.clip(d - 1, 0, 3), SCALE_H[-1]))
    sc = (d >= 1) & (j < top) & (i >= 1)
    out[sc] = SCALE[np.where(lit, 2, 1)][sc]
    col = np.where(s > 0, i, -1 - i)
    for mj, mc in MARK:
        out[sc & (j == mj) & (col == mc)] = O.STEEL_MARK
    return out


def layer(prof, jmin=0, maxcol=99):
    def fn(X, Y, c):
        i = np.floor(np.abs(X) * 2).astype(int)
        j = np.clip(np.floor((Y - Y0) * 2).astype(int), 0, N - 1)
        a = (i < prof[j]) & (j >= jmin) & (i < maxcol) & (Y >= Y0) & (Y < Y0 + LEN)
        return blade_rgb(X, Y), a
    return O.plate(fn)


def model3d():
    """Alinhada ao +Y: a lâmina para cima; a mão fecha entre as duas pegas."""
    m = Model("iron_katar", texture=128, k=2, color="free")
    m.bone("root")
    main, light, dark = O.iron(2), O.iron(3), O.iron(1)
    O.sym(m, "sheet", 2.5, (Y0, Y0 + LEN), 0.25, layer(HALF))
    O.sym(m, "body", 2.0, (Y0, Y0 + LEN - 1.0), 0.5, layer(BODY))
    O.sym(m, "spine", 0.5, (Y0 + 1.0, Y0 + LEN), 0.75, layer(BODY + (np.arange(N) >= N - 5), jmin=2, maxcol=1))
    # barra da frente com botões
    O.sym(m, "bar", 3.0, (0.0, 1.0), 0.75, light)
    for sx, n in ((1, "r"), (-1, "l")):
        O.diamond(m, f"bar_bud_{n}", sx * 3.25, 0.5, 1.0, 0.75, O.iron(4), inflate=-0.02)
        # barras laterais e o botão do fim
        O.box(m, f"side_{n}", (sx * 2.0, sx * 3.0)[::sx], (-4.0, 0.0), (-0.5, 0.5), main, inflate=-0.01)
        O.diamond(m, f"side_bud_{n}", sx * 2.5, -4.25, 1.0, 0.5, light, inflate=-0.03)
    # as duas pegas atravessadas
    O.box(m, "grip_a", (-2.0, 2.0), (-2.0, -1.0), (-0.5, 0.5), O.leather_along("x"), inflate=-0.02)
    O.box(m, "grip_b", (-2.0, 2.0), (-3.5, -2.5), (-0.5, 0.5), O.leather_along("x", tilt=-0.4), inflate=-0.02)
    return dict(model=m, hold="blade", grip=(0, -2.25, 0), display=None)


# ---------------------------------------------------------------- ícone
ORIGIN = (13, 18)                         # meio da barra da frente
ICON_HALF = dict(zip(range(2, 27), [6, 6, 6, 5, 5, 4, 4, 3, 3, 3, 3, 3, 2, 2, 2, 2, 2, 2, 1, 1, 1, 1, 1, 1, 0]))
ICON_SCALE = {0: 6, -1: 6, 1: 7, -2: 5, 2: 6, -3: 6, 3: 5, -4: 5, 4: 6}


def icon_pixels():
    ic = O.Icon(ORIGIN)
    for x, y, a, b in ic.each():
        w = ICON_HALF.get(a)
        if w is not None and abs(b) <= w:
            lit, d = b < 0, w - abs(b)
            if d >= 1 and abs(b) >= 1 and a <= ICON_SCALE.get(b, 5):
                ic.put(x, y, STEEL[5] if (a, b) in ((3, 2), (4, 1), (5, 0)) else SCALE[3 if lit else 1], "blade")
            elif d <= 0 or a >= 25:
                ic.put(x, y, STEEL[(7 if b <= 0 and a < 20 else 6 if b <= 0 else 5) - (2 if lit and a == 12 else 0)],
                       "blade")
            elif b == 0:
                ic.put(x, y, STEEL[7 if 4 < a < 18 else 6], "blade")
            elif b == 1:
                ic.put(x, y, STEEL[1], "blade")
            else:
                glint = 1 if a - b == 9 else 0
                ic.put(x, y, STEEL[((5 if d == 1 else 3) if lit else (3 if d == 1 else 2)) + glint], "blade")
        # barra da frente com botões
        if 0 <= a <= 1 and abs(b) <= 8:
            ic.put(x, y, IRON[(4 if a == 1 else 2) + (1 if abs(b) == 8 and a == 1 else 0)], "iron")
        # barras laterais
        if -8 <= a <= -1 and 6 <= abs(b) <= 7:
            ic.put(x, y, IRON[(4 if b == -7 else 3) if b < 0 else (2 if b == 6 else 1)], "iron")
        if a in (-10, -9) and 6 <= abs(b) <= 7:
            ic.put(x, y, IRON[4 if b < 0 else 2], "iron")
        # pegas de couro
        if -6 <= a <= -3 and abs(b) <= 5:
            phase = (b // 2 + a) % 3
            ic.put(x, y, O.LEATHER[[1, 3, 2][phase] + (1 if a == -3 else -1 if a == -6 else 0)], "grip")
    return ic.outline(O.INK)


def build():
    return O.draw_icon(Sprite("iron_katar", size=32, color="free", focus=META["focus"], max_colors=32),
                       icon_pixels())
