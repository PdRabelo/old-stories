"""Adaga de rondel (família dagger; ficha art/forge/fichas/item_armas_oficio.md). A linha do Gládio de forja:
lâmina triangular de seção em losango (crista inteira), carepa na base com o talho do ferreiro, e os dois
**rondéis**: disco de guarda e disco de pomo, de ferro, perpendiculares à lâmina; cabo curto de couro entre eles.
~17 px do punho à ponta (0,6 da short_sword), k=2. Adagas duplas: uma em cada mão."""
import numpy as np

from forge.core import Model
from forge.pixel.core import Sprite
from forge.pixel.items import _oficio as O
from forge.pixel.items._oficio import IRON, SCALE, STEEL

META = dict(name="Adaga de rondel", name_en="Rondel Dagger", kind="held3d", out="item/iron_dagger.png",
            focus=(12, 18), compare=["iron_sword", "short_sword"],
            desc="Dois discos de ferro prendem a mão no lugar. Feita para entrar, não para cortar.")

# ---------------------------------------------------------------- lâmina (fileiras de 0,5 px, da base à ponta)
HALF = np.array([4] * 10 + [3] * 8 + [2] * 7 + [1] * 5)
# o corpo (a camada recuada) tem os degraus 4 fileiras depois dos da folha: os dois contornos se desencontram e a
# lâmina afina em chanfro, não em antena de encaixe
BODY = np.array([HALF[max(j - 4, 0)] - 1 for j in range(len(HALF))])
N = len(HALF)
LEN = N * 0.5                                        # 15 px
SCALE_H = {1: (6, 8, 7), -1: (7, 6, 8)}              # altura da carepa por distância ao fio, em cada face
MARK = ((2, -1), (3, 0), (4, 1))                     # o talho: fileira, coluna com sinal


def blade_rgb(X, Y):
    """Vetorizado: (h, w, 3)."""
    i = np.floor(np.abs(X) * 2).astype(int)
    j = np.clip(np.floor(Y * 2).astype(int), 0, N - 1)
    s = np.where(X > 0, 1, -1)
    lit = s > 0
    d = HALF[j] - 1 - i
    out = np.zeros(X.shape + (3,))
    glint = (np.abs(j - 16 - i * s) <= 1)
    v = np.where(lit, 3, 2) + (j > 18) + glint
    out[:] = STEEL[np.clip(v, 0, 7)]
    cham = d == 1
    out[cham] = STEEL[np.clip(np.where(lit, 5, 3) + glint, 0, 7)][cham]
    crest = (i == 0) & (j >= 2) & (j <= N - 3)
    out[crest] = STEEL[np.where(lit, 6, 1)][crest]
    edge = d <= 0
    nick = (lit & (j == 12)) | (~lit & (j == 19))
    out[edge] = STEEL[np.where(lit, 7, 5) - 2 * nick][edge]
    top = np.where(lit, np.choose(np.clip(d - 1, 0, 2), SCALE_H[1]), np.choose(np.clip(d - 1, 0, 2), SCALE_H[-1]))
    sc = (d >= 1) & (j < top)
    v = np.where(lit, 2, 1) - (j == 0)
    out[sc] = SCALE[v][sc]
    col = np.where(s > 0, i, -1 - i)
    for (mj, mc) in MARK:
        mk = sc & (j == mj) & (col == mc)
        out[mk] = O.STEEL_MARK
    return out


def layer(prof, jmin=0, jmax=N, maxcol=99):
    def fn(X, Y, c):
        i = np.floor(np.abs(X) * 2).astype(int)
        j = np.clip(np.floor(Y * 2).astype(int), 0, N - 1)
        a = (i < prof[j]) & (j >= jmin) & (j < jmax) & (i < maxcol) & (Y >= 0) & (Y < LEN)
        return blade_rgb(X, Y), a
    return O.plate(fn)


def model3d():
    """Alinhada ao +Y: lâmina para cima, a face de cima do disco de guarda em y=0."""
    m = Model("iron_dagger", texture=128, k=2, color="free")
    m.bone("root")
    O.sym(m, "sheet", 2.0, (0, LEN), 0.25, layer(HALF))
    O.sym(m, "body", 1.5, (0, LEN - 0.5), 0.5, layer(BODY))
    O.sym(m, "spine", 0.5, (1.0, LEN - 1.5), 0.75, layer(BODY, jmin=2, jmax=N - 3, maxcol=1))
    main, light = O.iron(2), O.iron(3)
    O.octo(m, "guard", 2.0, (-0.5, 0.0), main)
    O.octo(m, "ferrule_t", 1.0, (-1.0, -0.5), light, inflate=-0.01)
    O.octo(m, "grip", 0.75, (-5.0, -1.0), O.leather)
    O.octo(m, "ferrule_b", 1.0, (-5.5, -5.0), light, inflate=-0.01)
    O.octo(m, "pommel", 1.5, (-6.0, -5.5), main, inflate=-0.03)
    O.sym(m, "peen", 0.5, (-6.5, -6.0), 0.5, O.iron(4))
    return dict(model=m, hold="blade", grip=(0, -3.0, 0), display=None)


# ---------------------------------------------------------------- ícone
ORIGIN = (12, 19)                                    # meio do disco de guarda
ICON_HALF = {a: 4 if a <= 9 else 3 if a <= 17 else 2 if a <= 24 else 1 if a <= 29 else 0 for a in range(2, 31)}
ICON_SCALE = {0: 7, -1: 6, 1: 8, -2: 6, 2: 7, -3: 5, 3: 7}
ICON_MARK = ((3, 1), (4, 0), (5, -1))


def icon_pixels():
    ic = O.Icon(ORIGIN)
    for x, y, a, b in ic.each():
        w = ICON_HALF.get(a)
        if w is not None and abs(b) <= w:
            lit, d = b < 0, w - abs(b)
            if d >= 1 and a <= ICON_SCALE.get(b, 5):
                ic.put(x, y, STEEL[5] if (a, b) in ICON_MARK else SCALE[3 if lit else 1], "blade")
            elif d <= 0 or a >= 29:
                nick = (lit and a == 14) or (not lit and a == 20)
                ic.put(x, y, STEEL[(7 if b <= 0 and a < 27 else 6 if b <= 0 else 5) - (2 if nick else 0)], "blade")
            elif b == 0:
                ic.put(x, y, STEEL[6], "blade")
            elif b == 1:
                ic.put(x, y, STEEL[1], "blade")
            else:
                glint = 1 if 16 <= a - b <= 18 else 0
                v = (5 if d == 1 else 3) if lit else (3 if d == 1 else 2)
                ic.put(x, y, STEEL[v + glint], "blade")
        # disco de guarda: visto de quina, uma barra atravessada com a face de cima clara
        if -1 <= a <= 1 and abs(b) <= 7 - (a == 1) * 2:
            v = 5 if a == 1 else 3 if a == 0 else 2
            v += -1 if b > 3 else 0
            v = 1 if abs(b) == 7 - (a == 1) * 2 and a != 1 else v
            ic.put(x, y, IRON[np.clip(v, 1, 5)], "iron")
        # cabo
        if -10 <= a <= -2 and abs(b) <= 2:
            if a in (-2, -10):
                ic.put(x, y, IRON[4 if b < 0 else 2], "iron")
            else:
                phase = (a + (b + 2) // 2) % 3
                ic.put(x, y, O.LEATHER[[1, 3, 2][phase] + (1 if b < -1 else 0) - (1 if b > 1 else 0)], "grip")
        # disco do pomo e o botão da espiga
        if -12 <= a <= -11 and abs(b) <= 5:
            v = 4 if a == -11 else 2
            v += 1 if b < -1 else -1 if b > 2 else 0
            ic.put(x, y, IRON[np.clip(v, 0, 5)], "iron")
        if -14 <= a <= -13 and abs(b) <= 1:
            ic.put(x, y, IRON[4 if b < 0 else 2], "iron")
    return ic.outline(O.INK)


def build():
    return O.draw_icon(Sprite("iron_dagger", size=32, color="free", focus=META["focus"], max_colors=32),
                       icon_pixels())
