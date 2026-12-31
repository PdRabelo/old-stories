"""Machado barbado (família axe; ficha art/forge/fichas/item_armas_oficio.md). A linha do Gládio de forja num
machado de guerra: cabeça com **barba** longa que desce em gancho, fio em meia-lua claro e amolado, carepa com o
talho do ferreiro junto do alvado, nuca curta de martelo do outro lado; o alvado preso por **tiras de ferro** que
descem pelo cabo de freixo; couro onde a mão pega e ponteira de ferro. A cabeça é placa recortada (como a lâmina
do gládio), com o pescoço maciço junto do cabo. O fio fica em +X (o lado da luz, como o machado vanilla)."""
import numpy as np

from forge.core import Model
from forge.elements import EDGE_DOWN
from forge.pixel.core import Sprite
from forge.pixel.items import _oficio as O
from forge.pixel.items._oficio import ASH, IRON, SCALE, STEEL

META = dict(name="Machado Barbado", name_en="Bearded War Axe", kind="held3d", out="item/iron_war_axe.png",
            focus=(12, 11), compare=["iron_axe", "short_sword"],
            desc="A barba engancha escudo e perna. O ferreiro deixou a marca dele no pescoço.")

# ---------------------------------------------------------------- cabeça (no plano XY, fio em +X)
HY0, HY1 = 5.0, 19.5                     # da ponta da barba até o chifre de cima
NECK = (12.0, 17.0)                      # o pescoço: só aqui a cabeça encosta no alvado
NECK_Y = NECK[0]


def x_edge(Y):
    """O fio: meia-lua longa que estufa no meio."""
    return np.round((7.0 + 1.5 * np.sin(np.pi * np.clip((Y - HY0) / (HY1 - HY0), 0, 1))) * 2) / 2


def x_inner(Y):
    """O lado de dentro: encosta no alvado só no pescoço; embaixo, a barba se afasta do cabo e desce em gancho até a
    ponta; em cima, o chifre se afasta menos."""
    lo = np.clip((NECK[0] - Y) / (NECK[0] - HY0), 0, 1)
    hi = np.clip((Y - NECK[1]) / (HY1 - NECK[1]), 0, 1)
    return np.round((1.0 + 5.5 * lo ** 0.5 + 4.0 * hi ** 0.6) * 2) / 2


def head_rgb(X, Y):
    xe, xi = x_edge(Y), x_inner(Y)
    de = xe - X                                          # distância ao fio
    out = np.zeros(X.shape + (3,))
    v = np.where(Y > HY1 - 1.0, 4, 3) + (np.abs((Y - 13.0) - (X - 5.0) * 0.8) < 0.6)   # face + um reflexo
    out[:] = STEEL[np.clip(v, 0, 7)]
    bev = de < 1.5
    out[bev] = STEEL[5][None]
    edge = de < 0.6
    nick = edge & ((np.abs(Y - 14.25) < 0.3) | (np.abs(Y - 8.75) < 0.3))
    out[edge] = STEEL[7][None]
    out[nick] = STEEL[5][None]
    under = (Y < NECK_Y) & (X - xi < 0.6)                # o lado de baixo da barba, na sombra
    out[under] = STEEL[2][None]
    top = (Y > NECK[1]) & (X - xi < 0.6)                 # o lado de cima do chifre, na luz
    out[top & ~edge] = STEEL[5][None]
    # carepa junto do alvado, de borda irregular, com o talho
    lim = 3.5 + 0.5 * (np.floor(Y * 2) % 3 == 0) - 0.5 * (np.floor(Y * 2) % 4 == 1)
    sc = (X < lim) & (Y > NECK[0] - 0.6) & (Y < NECK[1] + 0.6)
    out[sc] = SCALE[np.where(Y > 16.0, 3, 2)][sc]
    for mx, my in ((2.25, 13.75), (2.75, 14.25), (3.25, 14.75)):
        mk = sc & (np.abs(X - mx) < 0.26) & (np.abs(Y - my) < 0.26)
        out[mk] = O.STEEL_MARK
    return out


def head_layer(inset_edge, inset_in):
    def fn(X, Y, c):
        a = (X >= x_inner(Y) + inset_in) & (X < x_edge(Y) - inset_edge) & (Y >= HY0) & (Y < HY1)
        return head_rgb(X, Y), a
    return O.plate(fn)


def model3d():
    """Alinhado ao +Y: o cabo em pé, a cabeça em cima, o fio em +X."""
    m = Model("iron_war_axe", texture=128, k=2, color="free")
    m.bone("root")
    main, light, dark = O.iron(2), O.iron(3), O.iron(1)
    O.box(m, "head_sheet", (1.0, 8.5), (HY0, HY1), (-0.25, 0.25), head_layer(0, 0))
    O.box(m, "head_body", (1.0, 7.5), (HY0, HY1), (-0.5, 0.5), head_layer(1.0, 0.5))
    O.box(m, "head_neck", (1.0, 3.0), NECK, (-0.75, 0.75), O.solid(lambda X, Y, Z, c: head_rgb(X, Y)))
    # alvado, nuca e tiras
    O.sym(m, "socket", 1.25, (12.5, 19.5), 1.0, main)
    O.box(m, "poll", (-3.0, -1.0), (14.0, 18.0), (-1.0, 1.0), light, inflate=-0.02)
    O.box(m, "poll_face", (-3.5, -3.0), (14.5, 17.5), (-0.75, 0.75), O.iron(4), inflate=-0.03)
    for sz, n in ((1, "f"), (-1, "b")):
        O.box(m, f"langet_{n}", (-0.5, 0.5), (8.0, 12.5), (sz * 0.75, sz * 1.25)[::sz], light, inflate=-0.01)
        O.box(m, f"rivet_{n}", (-0.25, 0.25), (9.0, 9.5), (sz * 1.0, sz * 1.5)[::sz], O.iron(4), inflate=-0.02)
    O.sym(m, "cap", 1.0, (19.5, 20.0), 1.0, light, inflate=-0.02)
    # cabo de freixo, couro e ponteira
    O.sym(m, "haft", 0.75, (-10.5, 19.5), 0.75, O.ash_along("y", seed=3))
    O.octo(m, "grip", 1.0, (-10.0, -3.0), O.leather, inflate=-0.01)
    O.octo(m, "butt", 1.0, (-11.0, -10.0), light, inflate=-0.02)
    O.sym(m, "butt_peen", 0.5, (-11.5, -11.0), 0.5, dark)
    return dict(model=m, hold="blade", grip=(0, -6.0, 0), display=EDGE_DOWN)


# ---------------------------------------------------------------- ícone
ORIGIN = (13, 19)                         # o cabo na altura do punho
IA0, IA1, INECK = 2, 24, (13, 20)


def icon_edge(a):
    return -10 - int(round(2 * np.sin(np.pi * np.clip((a - IA0) / (IA1 - IA0), 0, 1))))


def icon_inner(a):
    lo = np.clip((INECK[0] - a) / (INECK[0] - IA0), 0, 1)
    hi = np.clip((a - INECK[1]) / (IA1 - INECK[1]), 0, 1)
    return -2 - int(round(8 * lo ** 0.5 + 5 * hi ** 0.6))


def icon_pixels():
    ic = O.Icon(ORIGIN)
    for x, y, a, b in ic.each():
        # cabo de freixo (por baixo de tudo)
        if -14 <= a <= 25 and abs(b) <= 1:
            v = {-1: 4, 0: 3, 1: 2}[b] - (1 if (a * 7 + b * 3) % 11 == 0 else 0)
            ic.put(x, y, ASH[v], "wood")
        # couro e ponteira
        if -13 <= a <= -5 and abs(b) <= 2:
            phase = (a + (b + 2) // 2) % 3
            ic.put(x, y, O.LEATHER[[1, 3, 2][phase] + (1 if b < -1 else 0) - (1 if b > 1 else 0)], "grip")
        if -16 <= a <= -14 and abs(b) <= 2:
            ic.put(x, y, IRON[4 if b < 0 else 2] if a > -16 else IRON[1], "iron")
        # cabeça
        if IA0 <= a <= IA1:
            be, bi = icon_edge(a), icon_inner(a)
            if be <= b <= bi:
                de = b - be                                     # 0 = fio
                if de == 0:
                    rgb = STEEL[7] if a not in (15, 7) else STEEL[5]
                elif de == 1:
                    rgb = STEEL[5]
                elif a < INECK[0] and b >= bi - 1:
                    rgb = STEEL[2]                              # o lado de baixo da barba
                elif a > INECK[1] and b >= bi - 1:
                    rgb = STEEL[5]                              # o lado de cima do chifre
                elif INECK[0] <= a <= INECK[1] and b >= -5 - (a % 3 == 0):
                    rgb = STEEL[5] if (a, b) in ((17, -3), (18, -4), (19, -5)) else SCALE[3 if b < -3 else 2]
                else:
                    glint = 1 if abs((a - 16) + (b + 7)) <= 0 else 0
                    rgb = STEEL[3 + glint + (1 if a >= 20 else 0)]
                ic.put(x, y, rgb, "blade")
        # alvado e tiras
        if 12 <= a <= 25 and abs(b) <= 2:
            ic.put(x, y, IRON[(4 if b < 0 else 2) + (1 if a == 25 else 0)], "iron")
        if 6 <= a <= 11 and b in (-2, 2):
            ic.put(x, y, IRON[3 if b < 0 else 2] if a != 8 else IRON[5], "iron")
        # nuca
        if 16 <= a <= 21 and 3 <= b <= 6:
            ic.put(x, y, IRON[(3 if a >= 19 else 2) + (1 if b == 6 else 0)], "iron")
    return ic.outline(O.INK)


def build():
    return O.draw_icon(Sprite("iron_war_axe", size=32, color="free", focus=META["focus"], max_colors=32),
                       icon_pixels())
