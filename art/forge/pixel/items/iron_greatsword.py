"""Espadão de forja (família greatsword; ficha art/forge/fichas/item_armas_oficio.md). A linha do Gládio de forja em
duas mãos: lâmina longa de fios paralelos com **sulco** de verdade (a camada do corpo abre no meio e deixa ver a
folha fina, escura), ponta em ogiva curta; **ricasso** sem fio, todo na carepa, com o talho do ferreiro; dois
**ganchos** logo acima dele (para a mão que sobe na lâmina); guarda reta e larga de ferro com botões; cabo longo de
couro com um **anel** no meio (as duas mãos) e o pomo em roda. 27 px de lâmina; a pose na mão sobe a escala (1,1)
para ler como espadão sem passar do limite do formato."""
import numpy as np

from forge.core import Model
from forge.pixel.core import Sprite
from forge.pixel.items import _oficio as O
from forge.pixel.items._oficio import IRON, SCALE, STEEL

META = dict(name="Espadão de forja", name_en="Forged Greatsword", kind="held3d", out="item/iron_greatsword.png",
            focus=(13, 16), compare=["iron_sword", "short_sword"],
            desc="Duas mãos de ferro. Os ganchos acima da guarda são para quem sobe a mão na lâmina.")

# ---------------------------------------------------------------- lâmina (fileiras de 0,5 px, da guarda à ponta)
RIC = 12                                             # fileiras do ricasso (os ganchos são caixas, no topo dele)
HALF = np.array([3] * RIC + [5] * 34 + [5, 4, 4, 3, 3, 2, 2, 1])
N = len(HALF)                                        # 54
LEN = N * 0.5                                        # 27 px
# o corpo: recuado 1 e com os degraus da ponta 2 fileiras depois (chanfro); nos ganchos fica no tamanho do ricasso
BODY = np.array([2] * RIC + [4] * 34 + [HALF[max(j - 2, 0)] - 1 for j in range(46, N)])
FULLER = (15, 40)                                    # o sulco: fileiras (a camada do corpo abre no meio)
SCALE_TOP = {1: (9, 10, 8), -1: (10, 8, 9)}          # a carepa sobe um pouco do ricasso para a lâmina, irregular
MARK = ((3, -1), (4, 0), (5, 1), (6, 2))


def blade_rgb(X, Y):
    i = np.floor(np.abs(X) * 2).astype(int)
    j = np.clip(np.floor(Y * 2).astype(int), 0, N - 1)
    s = np.where(X > 0, 1, -1)
    lit = s > 0
    d = HALF[j] - 1 - i
    out = np.zeros(X.shape + (3,))
    glint = np.abs(j - 30 - i * s) <= 1
    glint2 = np.abs(j - 20 - i * s) == 0
    v = np.where(lit, 3, 2) + (j > 44) + glint + glint2
    out[:] = STEEL[np.clip(v, 0, 7)]
    cham = d == 1
    out[cham] = STEEL[np.clip(np.where(lit, 5, 3) + glint, 0, 7)][cham]
    full = (i == 0) & (j >= FULLER[0]) & (j <= FULLER[1])
    out[full] = STEEL[np.where(lit, 1, 0)][full]
    lip = (i == 1) & (j >= FULLER[0]) & (j <= FULLER[1])          # a borda do sulco: luz de um lado, sombra do outro
    out[lip] = STEEL[np.where(lit, 2, 5)][lip]
    edge = (d <= 0) & (j >= RIC)
    nick = (lit & np.isin(j, (24, 25))) | (~lit & np.isin(j, (33,)))
    out[edge] = STEEL[np.where(lit, 7, 5) - 2 * nick][edge]
    # ricasso e o começo da lâmina: carepa, sem fio; o contorno do ricasso um tom acima
    top = np.where(lit, np.choose(np.clip(d - 1, 0, 2), SCALE_TOP[1]), np.choose(np.clip(d - 1, 0, 2), SCALE_TOP[-1]))
    sc = ((j < RIC) | ((j >= RIC) & (d >= 1) & (j < top + RIC - 2)))
    out[sc] = SCALE[np.where(lit, 2, 1) + ((d <= 0) & (j < RIC))][sc]
    col = np.where(s > 0, i, -1 - i)
    for mj, mc in MARK:
        mk = (j == mj) & (col == mc)
        out[mk] = O.STEEL_MARK
    return out


def layer(prof, hole=False):
    def fn(X, Y, c):
        i = np.floor(np.abs(X) * 2).astype(int)
        j = np.clip(np.floor(Y * 2).astype(int), 0, N - 1)
        a = (i < prof[j]) & (Y >= 0) & (Y < LEN)
        if hole:
            a &= ~((i == 0) & (j >= FULLER[0]) & (j <= FULLER[1]))
        return blade_rgb(X, Y), a
    return O.plate(fn)


def model3d():
    """Alinhado ao +Y: lâmina para cima, a face de cima da guarda em y=0; a mão de cima logo abaixo da guarda."""
    m = Model("iron_greatsword", texture=128, k=2, color="free")
    m.bone("root")
    O.sym(m, "sheet", 4.0, (0, LEN), 0.25, layer(HALF))
    O.sym(m, "body", 2.0, (0, LEN - 0.5), 0.5, layer(BODY, hole=True))
    main, light, dark = O.iron(2), O.iron(3), O.iron(1)
    # guarda reta e larga, com o bloco do meio cobrindo a raiz da lâmina e botões nas pontas
    O.sym(m, "g_bar", 6.0, (-1.0, 0.0), 0.75, main, inflate=-0.01)
    O.sym(m, "g_block", 2.0, (-1.5, 0.0), 1.0, light, inflate=-0.02)
    O.sym(m, "g_lip", 2.0, (0.0, 0.5), 0.75, dark, inflate=-0.03)
    for sx, n in ((1, "r"), (-1, "l")):
        O.box(m, f"g_flare_{n}", (sx * 5.0, sx * 6.5)[::sx], (-1.5, 0.0), (-0.75, 0.75), light,
              pivot=(sx * 5.0, -0.75, 0), rot=(0, 0, -sx * 22.5), inflate=-0.04)
        O.diamond(m, f"g_bud_{n}", sx * 7.0, -1.0, 1.0, 0.75, light, inflate=-0.05)
    O.sym(m, "g_rivet", 0.25, (-1.0, -0.5), 1.25, O.iron(4))
    # ganchos no topo do ricasso: esporões de ferro claro, apontando para fora e para a guarda
    for sx, n in ((1, "r"), (-1, "l")):
        O.box(m, f"lug_{n}", (sx * 1.0, sx * 4.0)[::sx], (5.0, 6.0), (-0.5, 0.5), light,
              pivot=(sx * 1.0, 5.5, 0), rot=(0, 0, -sx * 22.5), inflate=-0.02)
        O.diamond(m, f"lug_bud_{n}", sx * 3.75, 4.5, 1.0, 0.5, O.iron(4), inflate=-0.03)
    # cabo de duas mãos
    O.octo(m, "ferrule_t", 1.0, (-2.0, -1.5), light)
    O.octo(m, "grip_t", 0.75, (-6.0, -2.0), O.leather)
    O.octo(m, "ring", 1.0, (-7.0, -6.0), light, inflate=-0.01)
    O.octo(m, "grip_b", 0.75, (-11.0, -7.0), O.leather_along("y", tilt=-0.4))
    O.octo(m, "ferrule_b", 1.0, (-11.5, -11.0), light, inflate=-0.02)
    O.wheel_pommel(m, -13.25, light)
    return dict(model=m, hold="blade", grip=(0, -3.0, 0), display=O.display_scaled(third=0.95, first=0.75))


# ---------------------------------------------------------------- ícone
ORIGIN = (13, 18)                                    # meio da guarda
ICON_HALF = {**{a: 3 for a in range(2, 8)}, 8: 6, 9: 5, **{a: 4 for a in range(10, 29)},
             29: 3, 30: 3, 31: 2, 32: 1, 33: 0}
ICON_SCALE = {0: 10, -1: 9, 1: 11, -2: 10, 2: 9, -3: 8, 3: 10}   # a carepa: ricasso inteiro e um pouco da lâmina
ICON_MARK = ((3, 1), (4, 0), (5, -1), (6, -2))


def icon_pixels():
    ic = O.Icon(ORIGIN)
    for x, y, a, b in ic.each():
        w = ICON_HALF.get(a)
        if w is not None and abs(b) <= w:
            lit, d = b < 0, w - abs(b)
            if a in (8, 9):                                        # ganchos
                ic.put(x, y, IRON[(5 if a == 9 else 3) + (0 if lit else -1)], "iron")
            elif a <= 7 or (d >= 1 and a <= ICON_SCALE.get(b, 8)):
                mark = (a, b) in ICON_MARK
                ic.put(x, y, STEEL[5] if mark else SCALE[(3 if lit else 1) + (0 if d >= 1 or a > 7 else -1)],
                       "blade")
            elif d <= 0 or a >= 32:
                nick = (lit and a == 17) or (not lit and a == 24)
                ic.put(x, y, STEEL[(7 if b <= 0 and a < 31 else 6 if b <= 0 else 5) - (2 if nick else 0)], "blade")
            elif 12 <= a <= 27 and b in (0, 1):                    # sulco
                ic.put(x, y, STEEL[1 if b == 0 else 0], "blade")
            elif 12 <= a <= 27 and b == -1:
                ic.put(x, y, STEEL[2], "blade")
            elif 12 <= a <= 27 and b == 2:
                ic.put(x, y, STEEL[4], "blade")
            else:
                glint = 1 if 24 <= a - b <= 27 else 0
                v = (5 if d == 1 else 3) if lit else (3 if d == 1 else 2)
                ic.put(x, y, STEEL[v + glint], "blade")
        # guarda reta, com as pontas viradas para o cabo
        if -1 <= a <= 0 and abs(b) <= 9:
            top = a == 0
            ic.put(x, y, IRON[(4 if top else 2) + (1 if b < -2 else 0) - (1 if b > 4 else 0)], "iron")
        if abs(b) in (9, 10) and -3 <= a <= -1:
            ic.put(x, y, IRON[4 if b < 0 else 2], "iron")
        # cabo de duas mãos com anel
        if -14 <= a <= -2 and abs(b) <= 2:
            if a in (-2, -8, -14):
                ic.put(x, y, IRON[4 if b < 0 else 2], "iron")
            else:
                phase = (a + (b + 2) // 2) % 3 if a > -8 else (a - (b + 2) // 2) % 3
                ic.put(x, y, O.LEATHER[[1, 3, 2][phase] + (1 if b < -1 else 0) - (1 if b > 1 else 0)], "grip")
    O.wheel_icon(ic, ORIGIN[0] - 9, ORIGIN[1] + 9)
    return ic.outline(O.INK)


def build():
    return O.draw_icon(Sprite("iron_greatsword", size=32, color="free", focus=META["focus"], max_colors=32),
                       icon_pixels())
