"""Maça de aletas (família mace; ficha art/forge/fichas/item_armas_oficio.md). A linha do Gládio de forja numa maça
de cavaleiro pobre: cabeça de **oito aletas** de aço (quatro placas finas que se cruzam no eixo, a 0, 45, 90 e -45
graus), cada uma com perfil de folha pontuda e o fio claro, em volta de um núcleo de ferro escuro com carepa e o
talho do ferreiro; botão no topo; haste de ferro com anel; couro onde a mão pega e o pomo em roda do gládio."""
import numpy as np

from forge.core import Model
from forge.pixel.core import Sprite
from forge.pixel.items import _oficio as O
from forge.pixel.items._oficio import IRON, SCALE, STEEL

META = dict(name="Maça de aletas", name_en="Flanged Mace", kind="held3d", out="item/iron_mace.png",
            focus=(20, 10), compare=["mace", "short_sword"],
            desc="Oito aletas de aço que acham a fresta da armadura. Não corta: amassa.")

HY0, HY1 = 8.5, 17.5                    # a altura das aletas
CORE = 1.25                              # raio do núcleo


def flange_r(Y):
    """O quanto a aleta sai do eixo em cada altura: sobe até a ponta (a 70%) e desce rápido até o topo."""
    t = np.clip((Y - HY0) / (HY1 - HY0), 0, 1)
    sh = np.where(t < 0.7, t / 0.7, (1 - t) / 0.3)
    return np.round((CORE + 0.25 + 3.0 * sh) * 2) / 2


def flange_rgb(U, Y, lit_side):
    r = np.abs(U)
    R = flange_r(Y)
    out = np.zeros(U.shape + (3,))
    out[:] = STEEL[3 + lit_side][None]
    out[(R - r) < 1.0] = STEEL[5 + lit_side][None]
    out[(R - r) < 0.5] = STEEL[6 + lit_side][None]                  # o fio da aleta
    out[(Y - HY0) < 0.6] = STEEL[2][None]                           # a base, na sombra do núcleo
    return out


def flange(lit_side, u="X", faces=("north", "south")):
    def fn(U, Y, c):
        a = (np.abs(U) < flange_r(Y)) & (Y >= HY0) & (Y < HY1)
        return flange_rgb(U, Y, lit_side), a
    return O.plate_local(fn, faces=faces, u=u)


def core_rgb(X, Y, Z, c):
    base = O.iron_rgb(c, X.shape, 1)
    if c["face"] in ("north", "south", "east", "west"):
        lim = 12.0 + 0.5 * (np.floor((X + Z) * 2) % 3 == 0)
        sc = Y < lim
        base = np.where(sc[..., None], SCALE[np.where(c["face"] in ("north", "east"), 3, 2)][None, None], base)
    return base


def model3d():
    """Alinhada ao +Y: a cabeça em cima, a mão no couro."""
    m = Model("iron_mace", texture=128, k=2, color="free")
    m.bone("root")
    main, light, dark = O.iron(2), O.iron(3), O.iron(1)
    # cabeça: núcleo, quatro placas de aleta e o botão
    O.octo(m, "core", CORE, (HY0 - 0.5, HY1), O.solid(core_rgb))
    O.sym(m, "fl_0", 4.5, (HY0, HY1), 0.25, flange(1))
    O.sym(m, "fl_90", 0.25, (HY0, HY1), 4.5, flange(0, u="Z", faces=("east", "west")))
    O.sym(m, "fl_45", 4.5, (HY0, HY1), 0.25, flange(0), pivot=(0, HY0, 0), rot=(0, 45, 0), inflate=-0.01)
    O.sym(m, "fl_m45", 4.5, (HY0, HY1), 0.25, flange(0), pivot=(0, HY0, 0), rot=(0, -45, 0), inflate=-0.02)
    O.octo(m, "knob_base", 1.0, (HY1, HY1 + 0.5), light, inflate=-0.01)
    O.diamond(m, "knob", 0, HY1 + 1.0, 1.0, 0.75, O.iron(4), inflate=-0.02)
    O.octo(m, "collar", 1.0, (HY0 - 1.0, HY0 - 0.5), light, inflate=-0.02)
    # haste de ferro com anel, couro e pomo
    O.octo(m, "shaft", 0.75, (-0.5, HY0 - 1.0), main)
    O.octo(m, "ring", 1.0, (3.0, 4.0), light, inflate=-0.01)
    O.octo(m, "ferrule_t", 1.0, (-1.0, -0.5), light, inflate=-0.02)
    O.octo(m, "grip", 0.75, (-6.0, -1.0), O.leather)
    O.octo(m, "ferrule_b", 1.0, (-6.5, -6.0), light, inflate=-0.01)
    O.wheel_pommel(m, -8.25, light)
    return dict(model=m, hold="blade", grip=(0, -3.5, 0), display=None)


# ---------------------------------------------------------------- ícone
ORIGIN = (12, 19)
IA0, IA1 = 12, 27                        # a altura das aletas no ícone


def icon_r(a):
    t = np.clip((a - IA0) / (IA1 - IA0), 0, 1)
    return 2 + int(round(6 * (t / 0.7 if t < 0.7 else (1 - t) / 0.3)))


def icon_pixels():
    ic = O.Icon(ORIGIN)
    for x, y, a, b in ic.each():
        # haste de ferro
        if -2 <= a <= IA0 and abs(b) <= 1:
            ic.put(x, y, IRON[{-1: 4, 0: 3, 1: 2}[b]], "iron")
        if a in (4, 5) and abs(b) <= 2:
            ic.put(x, y, IRON[5 if a == 5 else 3] if b < 1 else IRON[2], "iron")
        # aletas: as de perfil (para os dois lados), a da frente (crista no meio) e as de 45 (cristas escuras)
        if IA0 <= a <= IA1:
            r = icon_r(a)
            gap = abs(b) == 4 and IA0 + 3 <= a <= IA1 - 3 and r >= 6       # o vão entre as aletas
            if abs(b) <= r and not gap:
                d = r - abs(b)
                lit = b < 0
                if d == 0:
                    rgb = STEEL[6 if lit else 4]
                elif d == 1:
                    rgb = STEEL[5 if lit else 3]
                elif b == 0:
                    rgb = STEEL[7] if a > IA0 + 1 else STEEL[4]
                elif abs(b) <= 3:
                    rgb = SCALE[3 if lit else 1] if a <= IA0 + 3 else STEEL[4 if lit else 2]
                else:
                    rgb = STEEL[3 if lit else 2]
                if (a, b) in ((IA0 + 1, -1), (IA0 + 2, 0), (IA0 + 3, 1)):
                    rgb = STEEL[5]                                  # o talho no núcleo
                ic.put(x, y, rgb, "blade")
        if a in (IA1 + 1, IA1 + 2) and abs(b) <= (1 if a == IA1 + 1 else 0):
            ic.put(x, y, IRON[4 if b <= 0 else 2], "iron")
        if a == IA0 - 1 and abs(b) <= 2:
            ic.put(x, y, IRON[4 if b < 0 else 2], "iron")
    O.grip_icon(ic, -11, -3, ferrules=(-3, -11))
    O.wheel_icon(ic, ORIGIN[0] - 8, ORIGIN[1] + 8)
    return ic.outline(O.INK)


def build():
    return O.draw_icon(Sprite("iron_mace", size=32, color="free", focus=META["focus"], max_colors=32),
                       icon_pixels())
